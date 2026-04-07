"""图分析引擎配置

配置项：
- Louvain社区检测参数
- 基线计算窗口月数
- 缺口检测阈值（下降百分比）
"""

from dataclasses import dataclass


@dataclass
class GraphAnalyzerConfig:
    """图分析引擎配置"""

    # Louvain社区检测参数
    # resolution > 1: 倾向产生更多、更小的社区
    # resolution < 1: 倾向产生更少、更大的社区
    louvain_resolution: float = 1.0

    # 基线计算窗口月数（用于计算历史均值和标准差）
    baseline_window_months: int = 3

    # 缺口检测阈值（下降百分比）
    # e.g., 0.3 表示下降30%以上触发告警
    gap_threshold_pct: float = 0.3

    # 新增连接检测阈值（增长百分比）
    # e.g., 0.5 表示增长50%以上视为新增连接
    new_connection_threshold_pct: float = 0.5

    # 最小边权重阈值（小于此值的边忽略）
    min_edge_weight: float = 0.0

    # 缺口分数下限（完全断联为-1.0）
    min_gap_score: float = -1.0

    # 缺口分数上限（无缺口为0.0）
    max_gap_score: float = 0.0


# 默认配置实例
DEFAULT_CONFIG = GraphAnalyzerConfig()
