"""
缺口检测器

对比当前月与基线，计算每条边的「缺口率 = (当前权重 - 基线均值) / 基线均值」，
识别下降超过阈值的科室对。
"""
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx


class GapDetector:
    """
    缺口检测器

    对比当前图与历史基线，检测科室协作网络中权重显著下降的边，
    识别潜在的协作缺口。
    """

    def __init__(self, threshold_pct: float = 0.3):
        """
        初始化缺口检测器

        Args:
            threshold_pct: 缺口触发阈值（默认0.3，表示下降30%以上触发告警）
        """
        self._threshold_pct = threshold_pct
        self._baseline_stats: Dict[str, Dict[str, Any]] = {}
        self._current_graph: Optional[nx.DiGraph] = None
        self._gaps: List[Dict[str, Any]] = []
        self._new_connections: List[Dict[str, Any]] = []

    def detect_gaps(
        self,
        current_graph: nx.DiGraph,
        baseline_stats: Dict[str, Dict[str, Any]],
        threshold_pct: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        检测当前图中的协作缺口

        Args:
            current_graph: 当前月份的加权有向图
            baseline_stats: 基线统计字典，来自 BaselineComputer.compute_baseline()
            threshold_pct: 缺口阈值（默认使用初始化时的值）

        Returns:
            List[Dict]: [{
                dept_a: str,        # 源科室
                dept_b: str,        # 目标科室
                gap_score: float,  # -1到0之间，0=无缺口，-1=完全断联
                current_weight: float,
                baseline_weight: float,
                drop_pct: float,    # 下降百分比（正数）
                trend: str,         # "gap" | "new" | "stable"
            }]
        """
        if threshold_pct is None:
            threshold_pct = self._threshold_pct

        self._baseline_stats = baseline_stats
        self._current_graph = current_graph
        self._gaps = []
        self._new_connections = []

        # 获取当前图中的所有边
        current_edges: Dict[Tuple[str, str], float] = {}
        for u, v, data in current_graph.edges(data=True):
            edge_key = (u, v)
            current_edges[edge_key] = data.get("weight", 0.0)

        # 检查每条基线边是否当前有缺口
        for edge_key, stats in baseline_stats.items():
            baseline_weight = stats["avg_weight"]
            current_weight = current_edges.get(edge_key, 0.0)

            # 计算缺口率
            if baseline_weight > 0:
                drop_pct = (baseline_weight - current_weight) / baseline_weight
            else:
                drop_pct = 0.0

            gap_score = self._compute_gap_score(baseline_weight, current_weight)

            # 判断趋势
            if current_weight == 0 and baseline_weight > 0:
                trend = "gap"  # 完全断联
            elif drop_pct >= threshold_pct:
                trend = "gap"  # 显著下降
            elif current_weight > baseline_weight * 1.2:
                trend = "new"  # 显著增长（正向信号）
            else:
                trend = "stable"

            gap_info = {
                "dept_a": edge_key[0],
                "dept_b": edge_key[1],
                "gap_score": round(gap_score, 4),
                "current_weight": round(current_weight, 4),
                "baseline_weight": round(baseline_weight, 4),
                "drop_pct": round(drop_pct, 4),
                "trend": trend,
            }

            if trend == "gap":
                self._gaps.append(gap_info)
            elif trend == "new":
                self._new_connections.append(gap_info)

        # 检查当前图中是否有新增边（不在基线中）
        baseline_edge_keys = set(baseline_stats.keys())
        for edge_key, current_weight in current_edges.items():
            if edge_key not in baseline_edge_keys and current_weight > 0:
                # 新增的协作边
                new_info = {
                    "dept_a": edge_key[0],
                    "dept_b": edge_key[1],
                    "gap_score": 0.0,
                    "current_weight": round(current_weight, 4),
                    "baseline_weight": 0.0,
                    "drop_pct": 0.0,
                    "trend": "new",
                }
                self._new_connections.append(new_info)

        # 按缺口分数排序（最严重的在前）
        self._gaps.sort(key=lambda x: x["gap_score"])

        return self._gaps

    def _compute_gap_score(self, baseline_weight: float, current_weight: float) -> float:
        """
        计算缺口分数

        Args:
            baseline_weight: 基线权重
            current_weight: 当前权重

        Returns:
            float: -1 到 0 之间的分数
                   0 = 无缺口（当前权重 >= 基线）
                   -1 = 完全断联（当前权重 = 0）
        """
        if baseline_weight <= 0:
            return 0.0

        # 完全断联（当前权重为0）返回 -1.0
        if current_weight == 0:
            return -1.0

        if current_weight >= baseline_weight:
            return 0.0

        # 缺口分数 = -(current_weight / baseline_weight)
        # 范围: -1 (完全断联) 到 0 (无缺口)
        gap_score = -(current_weight / baseline_weight)

        return max(-1.0, min(0.0, gap_score))

    def get_gap_score(self, dept_pair: Tuple[str, str]) -> float:
        """
        返回指定科室对的缺口分数

        Args:
            dept_pair: (source_dept, target_dept) 元组

        Returns:
            float: -1 到 0 之间的缺口分数，不存在则返回 0.0
        """
        # 支持传入 "dept_a|dept_b" 格式的字符串
        if isinstance(dept_pair, str):
            parts = dept_pair.split("|")
            if len(parts) == 2:
                dept_pair = (parts[0], parts[1])

        for gap in self._gaps:
            if gap["dept_a"] == dept_pair[0] and gap["dept_b"] == dept_pair[1]:
                return gap["gap_score"]

        return 0.0

    def get_top_gaps(self, n: int = 10) -> List[Dict[str, Any]]:
        """
        返回 TOP N 最严重的缺口科室对

        Args:
            n: 返回数量（默认10）

        Returns:
            List[Dict]: 按 gap_score 升序排列的缺口列表
        """
        return self._gaps[:n]

    def get_new_connections(
        self,
        current_graph: Optional[nx.DiGraph] = None,
        baseline_stats: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """
        识别相比基线新增的协作边（正向信号）

        Args:
            current_graph: 当前图（如果之前未传入）
            baseline_stats: 基线统计（如果之前未传入）

        Returns:
            List[Dict]: 新增协作边列表
        """
        # 如果没有提供参数，使用之前存储的值
        if current_graph is None:
            current_graph = self._current_graph
        if baseline_stats is None:
            baseline_stats = self._baseline_stats

        if current_graph is None or baseline_stats is None:
            return []

        # 重新检测（如果需要）
        if not self._gaps and not self._new_connections:
            self.detect_gaps(current_graph, baseline_stats)

        return self._new_connections

    def get_all_gaps(self) -> List[Dict[str, Any]]:
        """获取所有检测到的缺口"""
        return self._gaps

    def get_summary(self) -> Dict[str, Any]:
        """
        获取缺口检测摘要

        Returns:
            Dict: {
                total_gaps: int,
                total_new: int,
                avg_gap_score: float,
                max_gap_score: float,
                complete_disconnects: int,  # 完全断联的边数
            }
        """
        if not self._gaps:
            return {
                "total_gaps": 0,
                "total_new": len(self._new_connections),
                "avg_gap_score": 0.0,
                "max_gap_score": 0.0,
                "complete_disconnects": 0,
            }

        complete_disconnects = sum(
            1 for g in self._gaps if g["current_weight"] == 0
        )

        return {
            "total_gaps": len(self._gaps),
            "total_new": len(self._new_connections),
            "avg_gap_score": round(
                sum(g["gap_score"] for g in self._gaps) / len(self._gaps), 4
            ),
            "max_gap_score": self._gaps[0]["gap_score"] if self._gaps else 0.0,
            "complete_disconnects": complete_disconnects,
        }

    @property
    def threshold_pct(self) -> float:
        """获取缺口阈值"""
        return self._threshold_pct


if __name__ == "__main__":
    # 快速验证
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

    from data.unified_loader import UnifiedLoader
    from graph.graph_builder import GraphBuilder
    from graph.baseline_computer import BaselineComputer

    loader = UnifiedLoader()
    edges = loader.get_edge_list()

    builder = GraphBuilder()
    monthly_graphs = builder.build_monthly_graphs(edges)

    # 计算基线（使用前11个月）
    baseline = BaselineComputer(window_months=3)
    baseline_months = sorted(monthly_graphs.keys())[:-1]
    subset = {k: monthly_graphs[k] for k in baseline_months if k in monthly_graphs}
    stats = baseline.compute_baseline(subset)

    # 获取当前月（最后一个月）
    current_month = sorted(monthly_graphs.keys())[-1]
    current_graph = monthly_graphs[current_month]

    # 检测缺口
    detector = GapDetector(threshold_pct=0.3)
    gaps = detector.detect_gaps(current_graph, stats)

    print(f"当前月: {current_month}")
    print(f"基线月份: {baseline.get_baseline_months()}")
    print(f"检测到缺口数: {len(gaps)}")
    print(f"新增协作数: {len(detector.get_new_connections())}")
    print(f"摘要: {detector.get_summary()}")

    print("\nTOP 5 缺口:")
    for gap in detector.get_top_gaps(5):
        print(f"  {gap['dept_a']} -> {gap['dept_b']}: score={gap['gap_score']:.4f}, "
              f"drop={gap['drop_pct']:.2%}, current={gap['current_weight']:.2f}, "
              f"baseline={gap['baseline_weight']:.2f}")
