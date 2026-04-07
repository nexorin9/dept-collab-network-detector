"""
分析结果导出器

将图分析结果（社区划分、缺口列表、基线统计）导出为 JSON 和 CSV 格式，
供 CLI 和 Web 使用。
"""
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union


class ResultExporter:
    """
    分析结果导出器

    支持导出：
    - 完整分析结果为 JSON
    - 缺口列表为 CSV
    - 科室社区映射为 CSV
    - Web 可视化专用的精简 JSON
    """

    def __init__(self, output_dir: str = "output"):
        """
        初始化导出器

        Args:
            output_dir: 默认输出目录
        """
        self._output_dir = Path(output_dir)
        self._last_result: Optional[Dict[str, Any]] = None

    def _serialize_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        序列化结果，确保所有键都是 JSON 可序列化的类型

        Args:
            result: 原始结果字典

        Returns:
            Dict: 序列化后的结果
        """
        serialized = {}
        for key, value in result.items():
            if isinstance(value, dict):
                # 处理 baseline_stats 等使用元组键的字典
                new_dict = {}
                for k, v in value.items():
                    if isinstance(k, tuple):
                        # 将元组键转为字符串 "dept_a|dept_b"
                        new_key = f"{k[0]}|{k[1]}"
                    else:
                        new_key = k
                    new_dict[new_key] = v
                serialized[key] = new_dict
            elif isinstance(value, list):
                serialized[key] = value
            else:
                serialized[key] = value
        return serialized

    def export_json(
        self,
        result: Dict[str, Any],
        path: Optional[Union[str, Path]] = None,
    ) -> str:
        """
        导出完整分析结果为 JSON

        Args:
            result: 完整分析结果字典
            path: 输出文件路径（如果为 None，使用默认路径 output/analysis_result.json）

        Returns:
            str: 实际输出的文件路径
        """
        if path is None:
            output_path = self._output_dir / "analysis_result.json"
        else:
            output_path = Path(path)

        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 保存最后的结果（供 build_web_json 使用）
        self._last_result = result

        # 序列化结果以处理元组键等问题
        serialized_result = self._serialize_result(result)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(serialized_result, f, ensure_ascii=False, indent=2)

        return str(output_path)

    def export_gaps_csv(
        self,
        gaps: List[Dict[str, Any]],
        path: Optional[Union[str, Path]] = None,
    ) -> str:
        """
        导出缺口列表为 CSV

        Args:
            gaps: 缺口列表，每个元素包含 dept_a, dept_b, gap_score, current_weight, baseline_weight, trend
            path: 输出文件路径（如果为 None，使用默认路径 output/gaps.csv）

        Returns:
            str: 实际输出的文件路径
        """
        if path is None:
            output_path = self._output_dir / "gaps.csv"
        else:
            output_path = Path(path)

        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            "dept_a",
            "dept_b",
            "gap_score",
            "current_weight",
            "baseline_weight",
            "drop_pct",
            "trend",
        ]

        with open(output_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for gap in gaps:
                writer.writerow({k: gap.get(k, "") for k in fieldnames})

        return str(output_path)

    def export_communities_csv(
        self,
        community_mapping: Dict[str, int],
        path: Optional[Union[str, Path]] = None,
    ) -> str:
        """
        导出科室社区映射为 CSV

        Args:
            community_mapping: {科室名称: 社区ID} 的映射
            path: 输出文件路径（如果为 None，使用默认路径 output/communities.csv）

        Returns:
            str: 实际输出的文件路径
        """
        if path is None:
            output_path = self._output_dir / "communities.csv"
        else:
            output_path = Path(path)

        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["dept_name", "community_id"])
            for dept_name in sorted(community_mapping.keys()):
                writer.writerow([dept_name, community_mapping[dept_name]])

        return str(output_path)

    def build_web_json(
        self,
        result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """
        构建适合 Web 可视化的精简 JSON 结构

        Args:
            result: 分析结果（如果为 None，使用上次 export_json 的结果）

        Returns:
            Dict: {
                nodes: [{id, name, community, degree}],
                edges: [{source, target, weight, is_gap, gap_score}],
                communities: [{id, name, size}],
                summary: {node_count, edge_count, community_count, gap_count},
            }
        """
        if result is None:
            result = self._last_result

        if result is None:
            return {
                "nodes": [],
                "edges": [],
                "communities": [],
                "summary": {
                    "node_count": 0,
                    "edge_count": 0,
                    "community_count": 0,
                    "gap_count": 0,
                },
            }

        # 构建节点列表
        nodes = []
        node_ids = set()

        # 从 edges 提取节点信息
        for edge in result.get("edges", []):
            source = edge.get("source") or edge.get("dept_a")
            target = edge.get("target") or edge.get("dept_b")
            if source:
                node_ids.add(source)
            if target:
                node_ids.add(target)

        # 从 community_mapping 获取社区信息
        community_mapping = result.get("community_mapping", {})
        community_stats = result.get("community_stats", {})

        for node_id in sorted(node_ids):
            community_id = community_mapping.get(node_id, -1)
            nodes.append({
                "id": node_id,
                "name": node_id,
                "community": community_id,
                "degree": 0,  # 后续由 Web 端计算
            })

        # 构建边列表
        edges = []
        gaps = result.get("gaps", [])
        gap_pairs = set()
        for gap in gaps:
            key = (gap.get("dept_a"), gap.get("dept_b"))
            gap_pairs.add(key)

        for edge in result.get("edges", []):
            source = edge.get("source") or edge.get("dept_a")
            target = edge.get("target") or edge.get("dept_b")
            weight = edge.get("weight", 0.0)

            is_gap = (source, target) in gap_pairs

            gap_score = 0.0
            for gap in gaps:
                if gap.get("dept_a") == source and gap.get("dept_b") == target:
                    gap_score = gap.get("gap_score", 0.0)
                    break

            edges.append({
                "source": source,
                "target": target,
                "weight": weight,
                "is_gap": is_gap,
                "gap_score": gap_score,
            })

        # 构建社区列表
        communities = []
        if community_stats:
            num_communities = community_stats.get("num_communities", 0)
            for comm_id in range(num_communities):
                communities.append({
                    "id": comm_id,
                    "name": f"社区 {comm_id}",
                    "size": community_stats.get("community_sizes", [0])[comm_id]
                    if comm_id < len(community_stats.get("community_sizes", []))
                    else 0,
                })

        # 构建摘要
        summary = result.get("summary", {})
        web_summary = {
            "node_count": summary.get("node_count", len(nodes)),
            "edge_count": summary.get("edge_count", len(edges)),
            "community_count": summary.get("community_count", len(communities)),
            "gap_count": summary.get("gap_count", len(gaps)),
        }

        return {
            "nodes": nodes,
            "edges": edges,
            "communities": communities,
            "summary": web_summary,
        }

    def export_web_json(
        self,
        result: Optional[Dict[str, Any]] = None,
        path: Optional[Union[str, Path]] = None,
    ) -> str:
        """
        导出 Web 可视化专用的精简 JSON

        Args:
            result: 分析结果（如果为 None，使用上次 export_json 的结果）
            path: 输出文件路径（如果为 None，使用默认路径 output/web_graph.json）

        Returns:
            str: 实际输出的文件路径
        """
        if path is None:
            output_path = self._output_dir / "web_graph.json"
        else:
            output_path = Path(path)

        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

        web_data = self.build_web_json(result)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(web_data, f, ensure_ascii=False, indent=2)

        return str(output_path)

    def export_baseline_csv(
        self,
        baseline_stats: Dict[str, Dict[str, Any]],
        path: Optional[Union[str, Path]] = None,
    ) -> str:
        """
        导出基线统计为 CSV

        Args:
            baseline_stats: 基线统计数据字典
            path: 输出文件路径（如果为 None，使用默认路径 output/baseline.csv）

        Returns:
            str: 实际输出的文件路径
        """
        if path is None:
            output_path = self._output_dir / "baseline.csv"
        else:
            output_path = Path(path)

        # 确保输出目录存在
        output_path.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            "dept_a",
            "dept_b",
            "avg_weight",
            "std_weight",
            "lower_bound",
            "upper_bound",
            "baseline_months",
        ]

        with open(output_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()

            for edge_key, stats in baseline_stats.items():
                dept_a, dept_b = edge_key
                avg = stats.get("avg_weight", 0.0)
                std = stats.get("std_weight", 0.0)
                lower_bound = max(0.0, avg - 2 * std)
                upper_bound = avg + 2 * std

                writer.writerow({
                    "dept_a": dept_a,
                    "dept_b": dept_b,
                    "avg_weight": round(avg, 4),
                    "std_weight": round(std, 4),
                    "lower_bound": round(lower_bound, 4),
                    "upper_bound": round(upper_bound, 4),
                    "baseline_months": ",".join(stats.get("baseline_months", [])),
                })

        return str(output_path)

    @property
    def output_dir(self) -> Path:
        """获取输出目录"""
        return self._output_dir


if __name__ == "__main__":
    # 快速验证
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

    from data.unified_loader import UnifiedLoader
    from graph.graph_builder import GraphBuilder
    from graph.community_detector import CommunityDetector
    from graph.baseline_computer import BaselineComputer
    from graph.gap_detector import GapDetector

    # 加载数据
    loader = UnifiedLoader()
    edges = loader.get_edge_list()

    # 构建图
    builder = GraphBuilder()
    G = builder.build_graph(edges)
    monthly_graphs = builder.build_monthly_graphs(edges)

    # 社区检测
    detector = CommunityDetector()
    communities = detector.detect_communities(G)
    community_mapping = detector.get_community_mapping(G)
    community_stats = detector.get_community_stats(G)

    # 基线计算
    baseline = BaselineComputer(window_months=3)
    baseline_months = sorted(monthly_graphs.keys())[:-1]
    subset = {k: monthly_graphs[k] for k in baseline_months if k in monthly_graphs}
    stats = baseline.compute_baseline(subset)

    # 缺口检测
    current_month = sorted(monthly_graphs.keys())[-1]
    current_graph = monthly_graphs[current_month]
    gap_detector = GapDetector(threshold_pct=0.3)
    gaps = gap_detector.detect_gaps(current_graph, stats)

    # 构建结果
    result = {
        "analysis_month": current_month,
        "baseline_months": baseline.get_baseline_months(),
        "community_mapping": community_mapping,
        "community_stats": community_stats,
        "baseline_stats": stats,
        "gaps": gaps,
        "edges": [
            {"source": u, "target": v, "weight": d.get("weight", 0.0)}
            for u, v, d in G.edges(data=True)
        ],
        "summary": {
            "node_count": G.number_of_nodes(),
            "edge_count": G.number_of_edges(),
            "community_count": community_stats.get("num_communities", 0),
            "gap_count": len(gaps),
        },
    }

    # 导出测试
    exporter = ResultExporter(output_dir="output")

    json_path = exporter.export_json(result)
    print(f"导出 JSON: {json_path}")

    gaps_csv_path = exporter.export_gaps_csv(gaps)
    print(f"导出缺口 CSV: {gaps_csv_path}")

    communities_csv_path = exporter.export_communities_csv(community_mapping)
    print(f"导出社区 CSV: {communities_csv_path}")

    web_json_path = exporter.export_web_json(result)
    print(f"导出 Web JSON: {web_json_path}")

    baseline_csv_path = exporter.export_baseline_csv(stats)
    print(f"导出基线 CSV: {baseline_csv_path}")

    print("\n验证 Web JSON 结构:")
    web_data = exporter.build_web_json(result)
    print(f"  节点数: {len(web_data['nodes'])}")
    print(f"  边数: {len(web_data['edges'])}")
    print(f"  社区数: {len(web_data['communities'])}")
    print(f"  摘要: {web_data['summary']}")