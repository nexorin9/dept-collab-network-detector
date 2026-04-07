"""图分析引擎模块

包含：
- config: Louvain参数、基线窗口、缺口阈值配置
- base_analyzer: 基础分析器抽象类
- graph_builder: 加权有向图构建器
- community_detector: Louvain社区检测器
- baseline_computer: 基线计算器
- gap_detector: 缺口检测器
- result_exporter: 结果导出器
- analyzer: 主分析引擎
"""

from .base_analyzer import BaseGraphAnalyzer

__all__ = ["BaseGraphAnalyzer"]