"""基础图分析器抽象类

所有图分析器需继承此类并实现核心方法。
"""

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Tuple

import networkx as nx


class BaseGraphAnalyzer(ABC):
    """图分析器基类

    定义图分析的通用接口，各子类实现具体分析逻辑。
    """

    @abstractmethod
    def analyze(self, graph: nx.DiGraph, **kwargs) -> Dict[str, Any]:
        """执行图分析

        Args:
            graph: 加权有向图
            **kwargs: 子类特定参数

        Returns:
            分析结果字典
        """
        pass

    @abstractmethod
    def get_visualization_data(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """获取可视化所需数据格式

        Args:
            result: analyze() 返回的结果

        Returns:
            适合可视化的精简数据结构
        """
        pass

    def validate_graph(self, graph: nx.DiGraph) -> Tuple[bool, str]:
        """验证图结构有效性

        Args:
            graph: 待验证的图

        Returns:
            (是否有效, 错误信息)
        """
        if not isinstance(graph, nx.DiGraph):
            return False, "图必须是 networkx.DiGraph 类型"

        if graph.number_of_nodes() == 0:
            return False, "图不能为空"

        return True, ""
