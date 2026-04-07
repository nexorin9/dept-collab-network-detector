"""
图构建器

使用 networkx 构建加权有向图，将统一边列表转为 DiGraph，
支持多时间窗口（月度）图构建，并提供图统计信息计算。
"""
from collections import defaultdict
from typing import Any, Dict, List, Optional

import networkx as nx


class GraphBuilder:
    """
    图构建器

    将统一边列表构建为 networkx 加权有向图（DiGraph），
    支持按月切片构建多个子图用于时间序列分析。
    """

    def __init__(self):
        """初始化图构建器"""
        self._graph: Optional[nx.DiGraph] = None
        self._monthly_graphs: Dict[str, nx.DiGraph] = {}
        self._edge_list: List[Dict[str, Any]] = []

    def build_graph(self, edge_list: List[Dict[str, Any]]) -> nx.DiGraph:
        """
        使用 networkx.DiGraph() 构建加权有向图

        Args:
            edge_list: 统一边列表 [{source, target, weight, months, edge_types}]

        Returns:
            nx.DiGraph: 加权有向图
                            - 节点属性: dept_name
                            - 边属性: weight, edge_types, months
        """
        self._edge_list = edge_list
        G = nx.DiGraph()

        for edge in edge_list:
            source = edge["source"]
            target = edge["target"]
            weight = edge.get("weight", 1.0)
            edge_types = edge.get("edge_types", [])
            months = edge.get("months", [])

            # 聚合权重（同一科室对可能有多条记录，取总和）
            if G.has_edge(source, target):
                existing = G[source][target]
                existing["weight"] += weight
                # 合并 edge_types（去重）
                for et in edge_types:
                    if et not in existing["edge_types"]:
                        existing["edge_types"].append(et)
                # 合并 months（去重并排序）
                for m in months:
                    if m not in existing["months"]:
                        existing["months"].append(m)
                existing["months"] = sorted(existing["months"])
            else:
                G.add_edge(
                    source,
                    target,
                    weight=weight,
                    edge_types=list(edge_types),
                    months=sorted(months) if months else [],
                )

        # 设置节点属性
        for node in G.nodes():
            G.nodes[node]["dept_name"] = node

        self._graph = G
        return G

    def build_monthly_graphs(
        self, edge_list: List[Dict[str, Any]]
    ) -> Dict[str, nx.DiGraph]:
        """
        按月切片，构建多个子图（用于时间序列分析）

        Args:
            edge_list: 统一边列表（每条边包含 months 字段）

        Returns:
            Dict[str, nx.DiGraph]: key 为 "YYYY-MM"，value 为该月的子图
        """
        # 按月收集边
        monthly_edges: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

        for edge in edge_list:
            months = edge.get("months", [])
            source = edge["source"]
            target = edge["target"]
            weight = edge.get("weight", 1.0)
            edge_types = edge.get("edge_types", [])

            if not months:
                continue

            # 将总权重按月均分（简化处理：每月的权重按出现次数平均）
            per_month_weight = weight / len(months)

            for month in months:
                monthly_edges[month].append({
                    "source": source,
                    "target": target,
                    "weight": per_month_weight,
                    "edge_types": edge_types,
                })

        # 构建每月的子图
        self._monthly_graphs = {}
        for month, month_edges in sorted(monthly_edges.items()):
            G = nx.DiGraph()
            for e in month_edges:
                if G.has_edge(e["source"], e["target"]):
                    G[e["source"]][e["target"]]["weight"] += e["weight"]
                    for et in e["edge_types"]:
                        if et not in G[e["source"]][e["target"]]["edge_types"]:
                            G[e["source"]][e["target"]]["edge_types"].append(et)
                else:
                    G.add_edge(
                        e["source"],
                        e["target"],
                        weight=e["weight"],
                        edge_types=list(e["edge_types"]),
                    )

            for node in G.nodes():
                G.nodes[node]["dept_name"] = node

            self._monthly_graphs[month] = G

        return self._monthly_graphs

    def get_graph_stats(self, graph: Optional[nx.DiGraph] = None) -> Dict[str, Any]:
        """
        计算图的节点数、边数、平均权重、网络密度

        Args:
            graph: 待分析的图，默认为 self._graph

        Returns:
            Dict: {
                node_count: 节点数,
                edge_count: 边数,
                avg_weight: 平均边权重,
                density: 网络密度,
                total_weight: 总权重,
                isolated_nodes: 孤立节点数（无入边也无出边）,
            }
        """
        G = graph or self._graph
        if G is None or G.number_of_nodes() == 0:
            return {
                "node_count": 0,
                "edge_count": 0,
                "avg_weight": 0.0,
                "density": 0.0,
                "total_weight": 0.0,
                "isolated_nodes": 0,
            }

        num_nodes = G.number_of_nodes()
        num_edges = G.number_of_edges()

        # 计算总权重和平均权重
        total_weight = 0.0
        for _, _, data in G.edges(data=True):
            total_weight += data.get("weight", 0.0)

        avg_weight = total_weight / num_edges if num_edges > 0 else 0.0

        # 计算密度（有向图密度公式）
        if num_nodes > 1:
            density = num_edges / (num_nodes * (num_nodes - 1))
        else:
            density = 0.0

        # 统计孤立节点（无入边也无出边）
        isolated = sum(1 for n in G.nodes() if G.in_degree(n) == 0 and G.out_degree(n) == 0)

        return {
            "node_count": num_nodes,
            "edge_count": num_edges,
            "avg_weight": round(avg_weight, 4),
            "density": round(density, 6),
            "total_weight": round(total_weight, 4),
            "isolated_nodes": isolated,
        }

    def get_degree_stats(self, graph: Optional[nx.DiGraph] = None) -> Dict[str, Any]:
        """
        计算节点的度统计（入度、出度、加权度）

        Args:
            graph: 待分析的图，默认为 self._graph

        Returns:
            Dict: {
                avg_in_degree: 平均入度,
                avg_out_degree: 平均出度,
                max_in_degree: 最大入度,
                max_out_degree: 最大出度,
                top_by_weight: 按加权度排序的节点列表,
            }
        """
        G = graph or self._graph
        if G is None or G.number_of_nodes() == 0:
            return {}

        in_degrees = dict(G.in_degree())
        out_degrees = dict(G.out_degree())

        # 加权度（入边权重和 + 出边权重和）
        weighted_degrees: Dict[str, float] = defaultdict(float)
        for u, v, data in G.edges(data=True):
            w = data.get("weight", 0.0)
            weighted_degrees[u] += w
            weighted_degrees[v] += w

        top_nodes = sorted(
            weighted_degrees.items(), key=lambda x: x[1], reverse=True
        )[:10]

        return {
            "avg_in_degree": round(sum(in_degrees.values()) / len(in_degrees), 2),
            "avg_out_degree": round(sum(out_degrees.values()) / len(out_degrees), 2),
            "max_in_degree": max(in_degrees.values()),
            "max_out_degree": max(out_degrees.values()),
            "top_by_weight": [(n, round(w, 4)) for n, w in top_nodes],
        }

    def to_d3_force_format(self, graph: Optional[nx.DiGraph] = None) -> Dict[str, Any]:
        """
        转换为 D3.js 力导向图所需格式

        Args:
            graph: 待转换的图，默认为 self._graph

        Returns:
            Dict: {
                nodes: [{id, dept_name, degree}],
                links: [{source, target, weight, edge_types}],
            }
        """
        G = graph or self._graph
        if G is None:
            return {"nodes": [], "links": []}

        nodes = [
            {
                "id": n,
                "dept_name": G.nodes[n].get("dept_name", n),
                "degree": G.in_degree(n) + G.out_degree(n),
            }
            for n in G.nodes()
        ]

        links = [
            {
                "source": u,
                "target": v,
                "weight": round(data.get("weight", 1.0), 4),
                "edge_types": data.get("edge_types", []),
            }
            for u, v, data in G.edges(data=True)
        ]

        return {"nodes": nodes, "links": links}

    @property
    def graph(self) -> Optional[nx.DiGraph]:
        """获取当前构建的图"""
        return self._graph

    @property
    def monthly_graphs(self) -> Dict[str, nx.DiGraph]:
        """获取按月构建的子图字典"""
        return self._monthly_graphs

    @property
    def months(self) -> List[str]:
        """获取图中所有出现的月份（排序）"""
        return sorted(self._monthly_graphs.keys())


if __name__ == "__main__":
    # 快速验证：用 UnifiedLoader 构建图
    import sys
    sys.path.insert(0, str(__file__).rsplit("/", 2)[0])

    from src.data.unified_loader import UnifiedLoader

    loader = UnifiedLoader()
    edges = loader.get_edge_list()

    builder = GraphBuilder()
    G = builder.build_graph(edges)

    print(f"图统计: {builder.get_graph_stats(G)}")
    print(f"月度图: {builder.months}")

    for month, mg in builder.monthly_graphs.items():
        print(f"  {month}: 节点={mg.number_of_nodes()}, 边={mg.number_of_edges()}")
