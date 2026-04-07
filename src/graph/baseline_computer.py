"""
基线计算器

对历史边权重计算月度均值和标准差，构建「正常波动范围」，
用于后续缺口检测的基准参考。
"""
from typing import Any, Dict, List, Optional, Tuple

import networkx as nx
import numpy as np


class BaselineComputer:
    """
    基线计算器

    对最近 N 个月的历史数据计算均值和标准差，
    构建科室对协作的正常波动范围。
    """

    def __init__(self, window_months: int = 3):
        """
        初始化基线计算器

        Args:
            window_months: 基线计算的窗口月数（默认3个月）
        """
        self._window_months = window_months
        self._baseline_stats: Dict[str, Dict[str, Any]] = {}  # {(dept_a, dept_b): stats}
        self._monthly_weights: Dict[str, Dict[str, List[float]]] = {}  # {(dept_a, dept_b): [weights per month]}
        self._baseline_months: List[str] = []

    def compute_baseline(
        self,
        monthly_graphs: Dict[str, nx.DiGraph],
        window_months: Optional[int] = None,
    ) -> Dict[str, Dict[str, Any]]:
        """
        对最近 N 个月计算均值和标准差

        Args:
            monthly_graphs: 按月构建的子图字典，key 为 "YYYY-MM"
            window_months: 覆盖最近 N 个月，默认为 self._window_months

        Returns:
            Dict: {
                (dept_a, dept_b): {
                    avg_weight: float,
                    std_weight: float,
                    baseline_months: List[str],
                    monthly_weights: List[float],
                }
            }
        """
        if window_months is None:
            window_months = self._window_months

        # 获取最近 N 个月的图
        sorted_months = sorted(monthly_graphs.keys())
        if len(sorted_months) < window_months:
            # 数据不足，取所有可用月份
            recent_months = sorted_months
        else:
            recent_months = sorted_months[-window_months:]

        self._baseline_months = recent_months

        # 收集每条边在每个月的权重
        edge_monthly_weights: Dict[Tuple[str, str], Dict[str, float]] = {}

        for month in recent_months:
            G = monthly_graphs[month]
            for u, v, data in G.edges(data=True):
                edge_key = (u, v)
                weight = data.get("weight", 0.0)

                if edge_key not in edge_monthly_weights:
                    edge_monthly_weights[edge_key] = {}

                edge_monthly_weights[edge_key][month] = weight

        # 计算每条边的统计值
        self._baseline_stats = {}
        self._monthly_weights = {}

        for edge_key, month_weights in edge_monthly_weights.items():
            # 提取该边在基线窗口内的所有月度权重（按月份顺序）
            weights = []
            valid_months = []
            for m in recent_months:
                if m in month_weights:
                    weights.append(month_weights[m])
                    valid_months.append(m)

            if len(weights) == 0:
                continue

            weights_array = np.array(weights)

            stats = {
                "avg_weight": float(np.mean(weights_array)),
                "std_weight": float(np.std(weights_array, ddof=0)),  # 总体标准差
                "baseline_months": valid_months,
                "monthly_weights": [float(w) for w in weights_array],
                "edge_key": edge_key,
            }

            # 处理标准差为0的情况（所有值相同）
            if stats["std_weight"] == 0.0:
                # 设置一个很小的标准差避免除零
                stats["std_weight"] = 1e-6

            self._baseline_stats[edge_key] = stats
            self._monthly_weights[edge_key] = [float(w) for w in weights_array]

        return self._baseline_stats

    def get_baseline_stats(self, dept_pair: Tuple[str, str]) -> Optional[Dict[str, Any]]:
        """
        返回指定科室对的基线统计

        Args:
            dept_pair: (source_dept, target_dept) 元组

        Returns:
            {
                avg_weight: float,
                std_weight: float,
                baseline_months: List[str],
                monthly_weights: List[float],
            }
            如果不存在该科室对则返回 None
        """
        # 支持传入 "dept_a|dept_b" 格式的字符串
        if isinstance(dept_pair, str):
            parts = dept_pair.split("|")
            if len(parts) == 2:
                dept_pair = (parts[0], parts[1])

        return self._baseline_stats.get(dept_pair)

    def get_normal_range(
        self, dept_pair: Tuple[str, str]
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        返回指定科室对的正常波动范围

        使用 avg ± 2*std 作为正常范围（覆盖约95%的正常波动）

        Args:
            dept_pair: (source_dept, target_dept) 元组

        Returns:
            (lower_bound, upper_bound)：
            - lower_bound = avg - 2*std
            - upper_bound = avg + 2*std
            如果不存在该科室对则返回 (None, None)
        """
        stats = self.get_baseline_stats(dept_pair)
        if stats is None:
            return None, None

        avg = stats["avg_weight"]
        std = stats["std_weight"]

        lower_bound = avg - 2 * std
        upper_bound = avg + 2 * std

        # 下界不能为负（权重最小为0）
        lower_bound = max(0.0, lower_bound)

        return round(lower_bound, 4), round(upper_bound, 4)

    def get_baseline_months(self) -> List[str]:
        """获取基线计算的月份列表"""
        return self._baseline_months

    def get_all_baseline_edges(self) -> List[Tuple[str, str]]:
        """获取所有有基线统计的边"""
        return list(self._baseline_stats.keys())

    @property
    def window_months(self) -> int:
        """获取窗口月数"""
        return self._window_months


if __name__ == "__main__":
    # 快速验证
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

    from data.unified_loader import UnifiedLoader
    from graph.graph_builder import GraphBuilder

    loader = UnifiedLoader()
    edges = loader.get_edge_list()

    builder = GraphBuilder()
    monthly_graphs = builder.build_monthly_graphs(edges)

    baseline = BaselineComputer(window_months=3)
    stats = baseline.compute_baseline(monthly_graphs)

    print(f"基线月份: {baseline.get_baseline_months()}")
    print(f"基线边数: {len(stats)}")

    for edge, s in list(stats.items())[:5]:
        lower, upper = baseline.get_normal_range(edge)
        print(f"  {edge[0]} -> {edge[1]}: avg={s['avg_weight']:.2f}, std={s['std_weight']:.2f}, range=[{lower}, {upper}]")