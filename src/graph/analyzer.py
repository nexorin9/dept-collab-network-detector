"""
主分析引擎

整合数据加载、图构建、社区检测、基线计算、缺口检测全流程，
提供 run_analysis(data_dir, output_dir) 单一入口。
"""
from pathlib import Path
from typing import Any, Dict, List, Optional

import networkx as nx

from ..data.unified_loader import UnifiedLoader
from .config import GraphAnalyzerConfig, DEFAULT_CONFIG
from .graph_builder import GraphBuilder
from .community_detector import CommunityDetector
from .baseline_computer import BaselineComputer
from .gap_detector import GapDetector
from .result_exporter import ResultExporter


class DeptCollabAnalyzer:
    """
    科室协作网络分析引擎

    整合数据加载、图构建、Louvain社区检测、基线计算、缺口检测全流程。
    提供单一入口 run_analysis()，输出完整分析结果。
    """

    def __init__(
        self,
        config: Optional[GraphAnalyzerConfig] = None,
        data_dir: Optional[Path] = None,
        output_dir: Optional[Path] = None,
    ):
        """
        初始化分析引擎

        Args:
            config: 分析配置（默认使用 DEFAULT_CONFIG）
            data_dir: 数据目录路径
            output_dir: 输出目录路径
        """
        self.config = config or DEFAULT_CONFIG
        self.data_dir = Path(data_dir) if data_dir else Path("data/sample")
        self.output_dir = Path(output_dir) if output_dir else Path("output")

        # 初始化所有子模块
        self._loader = UnifiedLoader(data_dir=self.data_dir)
        self._graph_builder = GraphBuilder()
        self._community_detector = CommunityDetector(
            resolution=self.config.louvain_resolution
        )
        self._baseline_computer = BaselineComputer(
            window_months=self.config.baseline_window_months
        )
        self._gap_detector = GapDetector(
            threshold_pct=self.config.gap_threshold_pct
        )
        self._exporter = ResultExporter(output_dir=self.output_dir)

        # 分析结果缓存
        self._last_result: Optional[Dict[str, Any]] = None
        self._last_graph: Optional[nx.DiGraph] = None
        self._last_monthly_graphs: Optional[Dict[str, nx.DiGraph]] = None
        self._last_current_month: Optional[str] = None

    def run_analysis(
        self,
        data_dir: Optional[Path] = None,
        output_dir: Optional[Path] = None,
        export: bool = True,
    ) -> Dict[str, Any]:
        """
        运行完整分析流程

        Args:
            data_dir: 数据目录（覆盖初始化时的设置）
            output_dir: 输出目录（覆盖初始化时的设置）
            export: 是否导出结果文件（默认 True）

        Returns:
            Dict: 完整分析结果 {
                analysis_month: str,          # 当前分析月份
                baseline_months: List[str],   # 基线月份列表
                graph_stats: Dict,             # 图统计信息
                community_mapping: Dict,       # 科室-社区映射
                community_stats: Dict,         # 社区统计
                baseline_stats: Dict,          # 基线统计
                gaps: List[Dict],              # 缺口列表
                new_connections: List[Dict],  # 新增连接
                edges: List[Dict],            # 所有边
                summary: Dict,                 # 摘要
            }
        """
        # 更新目录设置
        if data_dir:
            self.data_dir = Path(data_dir)
            self._loader = UnifiedLoader(data_dir=self.data_dir)
        if output_dir:
            self.output_dir = Path(output_dir)
            self._exporter = ResultExporter(output_dir=self.output_dir)

        # Step 1: 加载数据并构建边列表
        edge_list = self._loader.get_edge_list()
        if not edge_list:
            raise ValueError(f"数据为空，请检查数据目录: {self.data_dir}")

        # Step 2: 构建图
        self._last_graph = self._graph_builder.build_graph(edge_list)
        self._last_monthly_graphs = self._graph_builder.build_monthly_graphs(edge_list)

        # 获取月份列表
        sorted_months = sorted(self._last_monthly_graphs.keys())
        if len(sorted_months) < 2:
            raise ValueError(f"数据月份不足（需要至少2个月），当前: {sorted_months}")

        # Step 3: 分离基线月份和当前月份
        # 使用除最后一个月的所有月份作为基线
        self._last_current_month = sorted_months[-1]
        baseline_months_list = sorted_months[:-1]

        # 如果基线月份数超过配置窗口，只取最近 N 个月
        if len(baseline_months_list) > self.config.baseline_window_months:
            baseline_months_list = baseline_months_list[
                -self.config.baseline_window_months:
            ]

        baseline_graphs = {
            m: self._last_monthly_graphs[m]
            for m in baseline_months_list
            if m in self._last_monthly_graphs
        }

        # Step 4: 社区检测（使用完整图）
        communities = self._community_detector.detect_communities(self._last_graph)
        community_mapping = self._community_detector.get_community_mapping()
        community_stats = self._community_detector.get_community_stats()

        # Step 5: 计算基线
        baseline_stats = self._baseline_computer.compute_baseline(baseline_graphs)

        # Step 6: 缺口检测
        current_graph = self._last_monthly_graphs[self._last_current_month]
        gaps = self._gap_detector.detect_gaps(
            current_graph, baseline_stats
        )
        new_connections = self._gap_detector.get_new_connections()

        # Step 7: 构建边列表（用于导出）
        edges = [
            {
                "source": u,
                "target": v,
                "weight": round(data.get("weight", 0.0), 4),
                "edge_types": data.get("edge_types", []),
            }
            for u, v, data in self._last_graph.edges(data=True)
        ]

        # Step 8: 构建完整结果
        self._last_result = {
            "analysis_month": self._last_current_month,
            "baseline_months": baseline_months_list,
            "graph_stats": self._graph_builder.get_graph_stats(self._last_graph),
            "community_mapping": community_mapping,
            "community_stats": community_stats,
            "baseline_stats": baseline_stats,
            "gaps": gaps,
            "new_connections": new_connections,
            "edges": edges,
            "summary": self.get_summary(),
        }

        # Step 9: 导出结果文件
        if export:
            self._export_results()

        return self._last_result

    def _export_results(self) -> None:
        """导出分析结果到文件"""
        if self._last_result is None:
            return

        # 导出完整 JSON
        self._exporter.export_json(self._last_result)

        # 导出缺口 CSV
        self._exporter.export_gaps_csv(self._last_result["gaps"])

        # 导出社区映射 CSV
        self._exporter.export_communities_csv(self._last_result["community_mapping"])

        # 导出 Web 可视化 JSON
        self._exporter.export_web_json(self._last_result)

        # 导出基线 CSV
        self._exporter.export_baseline_csv(self._last_result["baseline_stats"])

    def get_summary(self) -> Dict[str, Any]:
        """
        返回分析摘要

        Returns:
            Dict: {
                node_count: 节点数（科室数）,
                edge_count: 边数（协作关系数）,
                community_count: 社区数,
                gap_count: 缺口数,
                new_connection_count: 新增连接数,
                analysis_month: 当前分析月份,
                baseline_months: 基线月份列表,
                modularity: 模块度,
                graph_density: 网络密度,
            }
        """
        if self._last_result is None:
            return {
                "node_count": 0,
                "edge_count": 0,
                "community_count": 0,
                "gap_count": 0,
                "new_connection_count": 0,
                "analysis_month": "",
                "baseline_months": [],
                "modularity": 0.0,
                "graph_density": 0.0,
            }

        result = self._last_result
        graph_stats = result.get("graph_stats", {})
        community_stats = result.get("community_stats", {})
        gap_summary = self._gap_detector.get_summary()

        return {
            "node_count": graph_stats.get("node_count", 0),
            "edge_count": graph_stats.get("edge_count", 0),
            "community_count": community_stats.get("num_communities", 0),
            "gap_count": len(result.get("gaps", [])),
            "new_connection_count": len(result.get("new_connections", [])),
            "analysis_month": result.get("analysis_month", ""),
            "baseline_months": result.get("baseline_months", []),
            "modularity": community_stats.get("modularity", 0.0),
            "graph_density": graph_stats.get("density", 0.0),
            "total_weight": graph_stats.get("total_weight", 0.0),
            "avg_weight": graph_stats.get("avg_weight", 0.0),
            "isolated_nodes": graph_stats.get("isolated_nodes", 0),
        }

    def get_gap_summary(self) -> Dict[str, Any]:
        """
        返回缺口检测摘要

        Returns:
            Dict: {
                total_gaps: int,
                total_new: int,
                avg_gap_score: float,
                max_gap_score: float,
                complete_disconnects: int,
            }
        """
        return self._gap_detector.get_summary()

    def get_top_gaps(self, n: int = 10) -> List[Dict[str, Any]]:
        """
        返回 TOP N 最严重的缺口科室对

        Args:
            n: 返回数量（默认10）

        Returns:
            List[Dict]: 缺口列表
        """
        return self._gap_detector.get_top_gaps(n)

    def get_community_details(self) -> List[Dict[str, Any]]:
        """
        获取所有社区的详细信息

        Returns:
            List[Dict]: 各社区详情列表
        """
        if self._last_result is None:
            return []

        community_stats = self._last_result.get("community_stats", {})
        num_communities = community_stats.get("num_communities", 0)

        details = []
        for comm_id in range(num_communities):
            detail = self._community_detector.get_community_detail(comm_id)
            if detail:
                details.append(detail)

        return details

    @property
    def graph(self) -> Optional[nx.DiGraph]:
        """获取当前构建的图"""
        return self._last_graph

    @property
    def monthly_graphs(self) -> Optional[Dict[str, nx.DiGraph]]:
        """获取按月构建的子图字典"""
        return self._last_monthly_graphs

    @property
    def current_month(self) -> Optional[str]:
        """获取当前（最近）分析月份"""
        return self._last_current_month

    @property
    def result(self) -> Optional[Dict[str, Any]]:
        """获取最后一次分析的结果"""
        return self._last_result


if __name__ == "__main__":
    # 快速验证
    import sys

    # 将 src 目录加入路径
    sys.path.insert(0, str(Path(__file__).parent.parent.parent))

    # 创建分析器
    analyzer = DeptCollabAnalyzer(
        data_dir=Path("data/sample"),
        output_dir=Path("output"),
    )

    # 运行分析
    result = analyzer.run_analysis()

    # 打印摘要
    summary = analyzer.get_summary()
    print("\n========== 分析摘要 ==========")
    print(f"分析月份: {summary['analysis_month']}")
    print(f"基线月份: {summary['baseline_months']}")
    print(f"科室数（节点）: {summary['node_count']}")
    print(f"协作关系数（边）: {summary['edge_count']}")
    print(f"社区数: {summary['community_count']}")
    print(f"模块度: {summary['modularity']:.4f}")
    print(f"网络密度: {summary['graph_density']:.6f}")
    print(f"总权重: {summary['total_weight']:.2f}")
    print(f"平均权重: {summary['avg_weight']:.4f}")
    print(f"孤立节点: {summary['isolated_nodes']}")

    gap_summary = analyzer.get_gap_summary()
    print(f"\n========== 缺口检测 ==========")
    print(f"检测到缺口数: {gap_summary['total_gaps']}")
    print(f"新增连接数: {gap_summary['total_new']}")
    print(f"平均缺口分数: {gap_summary['avg_gap_score']:.4f}")
    print(f"最严重缺口分数: {gap_summary['max_gap_score']:.4f}")
    print(f"完全断联边数: {gap_summary['complete_disconnects']}")

    print(f"\n========== TOP 10 缺口 ==========")
    for i, gap in enumerate(analyzer.get_top_gaps(10), 1):
        print(f"  {i}. {gap['dept_a']} -> {gap['dept_b']}: "
              f"score={gap['gap_score']:.4f}, "
              f"下降={gap['drop_pct']:.2%}, "
              f"当前={gap['current_weight']:.2f}, "
              f"基线={gap['baseline_weight']:.2f}")

    print(f"\n结果已导出到: output/")