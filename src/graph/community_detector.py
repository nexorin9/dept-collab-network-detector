"""
Louvain 社区检测器

使用 python-louvain 对加权图进行社区检测，
返回每个节点所属社区ID和社区间的边。
"""
from typing import Any, Dict, List, Optional, Set, Tuple

import networkx as nx

try:
    import community as community_louvain
except ImportError:
    raise ImportError("python-louvain is required: pip install python-louvain")


class CommunityDetector:
    """
    Louvain 社区检测器

    使用 Louvain 算法对图进行社区检测，支持：
    - 可调 resolution 参数
    - 社区内/跨社区边分析
    - 社区结构指标计算
    """

    def __init__(self, resolution: float = 1.0):
        """
        初始化社区检测器

        Args:
            resolution: Louvain 算法的 resolution 参数。
                      > 1 会产生更多、较小的社区
                      < 1 会产生较少、较大的社区
        """
        self._resolution = resolution
        self._last_graph: Optional[nx.DiGraph] = None
        self._partition: Optional[Dict[str, int]] = None
        self._communities: Optional[List[Set[str]]] = None

    def detect_communities(self, G: nx.DiGraph) -> List[Set[str]]:
        """
        使用 Louvain 算法检测社区

        Args:
            G: networkx 加权图（可以是 DiGraph，算法会自动转换为无向图处理）

        Returns:
            List[Set[str]]: 社区列表，每个社区是一个节点 ID 的集合
        """
        # Louvain 算法需要无向图，但权重会保留
        # 对于有向图，转为无向图进行社区检测
        if isinstance(G, nx.DiGraph):
            # 转为无向图：多重边取权重和
            G_undirected = G.to_undirected(reciprocal=False, as_view=False)
        else:
            G_undirected = G

        # 确保权重是数值类型
        for u, v, data in G_undirected.edges(data=True):
            if "weight" not in data:
                data["weight"] = 1.0
            elif not isinstance(data["weight"], (int, float)):
                try:
                    data["weight"] = float(data["weight"])
                except (ValueError, TypeError):
                    data["weight"] = 1.0

        # Louvain 社区检测
        partition = community_louvain.best_partition(
            G_undirected, weight="weight", resolution=self._resolution
        )

        # 将 partition 转换为社区列表
        communities_dict: Dict[int, Set[str]] = {}
        for node, comm_id in partition.items():
            if comm_id not in communities_dict:
                communities_dict[comm_id] = set()
            communities_dict[comm_id].add(node)

        communities = list(communities_dict.values())

        # 排序以保证一致性（按社区内节点名称排序）
        communities.sort(key=lambda c: sorted(c)[0] if c else "")

        self._last_graph = G
        self._partition = partition
        self._communities = communities

        return communities

    def get_community_mapping(self, G: Optional[nx.DiGraph] = None) -> Dict[str, int]:
        """
        获取节点 -> 社区 ID 的映射

        Args:
            G: 如果传入图，会先执行 detect_communities

        Returns:
            Dict[str, int]: {节点名称: 社区ID}
        """
        if G is not None:
            self.detect_communities(G)

        if self._partition is None:
            return {}

        return self._partition.copy()

    def get_inter_community_edges(self, G: Optional[nx.DiGraph] = None) -> List[Dict[str, Any]]:
        """
        获取跨社区的边列表

        Args:
            G: 如果传入图，会先执行 detect_communities

        Returns:
            List[Dict]: [{
                source: 节点A,
                target: 节点B,
                weight: 权重,
                source_community: 社区ID,
                target_community: 社区ID,
            }]
        """
        if G is not None:
            self.detect_communities(G)

        if self._last_graph is None or self._partition is None:
            return []

        inter_edges = []
        for u, v, data in self._last_graph.edges(data=True):
            u_comm = self._partition.get(u, -1)
            v_comm = self._partition.get(v, -1)

            if u_comm != v_comm:
                inter_edges.append({
                    "source": u,
                    "target": v,
                    "weight": data.get("weight", 1.0),
                    "source_community": u_comm,
                    "target_community": v_comm,
                })

        # 按权重降序排序
        inter_edges.sort(key=lambda x: x["weight"], reverse=True)
        return inter_edges

    def get_intra_community_edges(self, G: Optional[nx.DiGraph] = None) -> List[Dict[str, Any]]:
        """
        获取社区内部的边列表

        Args:
            G: 如果传入图，会先执行 detect_communities

        Returns:
            List[Dict]: [{
                source: 节点A,
                target: 节点B,
                weight: 权重,
                community_id: 社区ID,
            }]
        """
        if G is not None:
            self.detect_communities(G)

        if self._last_graph is None or self._partition is None:
            return []

        intra_edges = []
        for u, v, data in self._last_graph.edges(data=True):
            u_comm = self._partition.get(u, -1)
            v_comm = self._partition.get(v, -1)

            if u_comm == v_comm:
                intra_edges.append({
                    "source": u,
                    "target": v,
                    "weight": data.get("weight", 1.0),
                    "community_id": u_comm,
                })

        # 按社区ID和权重排序
        intra_edges.sort(key=lambda x: (x["community_id"], -x["weight"]))
        return intra_edges

    def get_community_stats(self, G: Optional[nx.DiGraph] = None) -> Dict[str, Any]:
        """
        获取社区结构统计信息

        Args:
            G: 如果传入图，会先执行 detect_communities

        Returns:
            Dict: {
                num_communities: 社区数量,
                community_sizes: [size1, size2, ...],
                modularity: 模块度,
                avg_community_size: 平均社区大小,
                largest_community: 最大社区节点数,
                smallest_community: 最小社区节点数,
            }
        """
        if G is not None:
            self.detect_communities(G)

        if self._communities is None or self._last_graph is None:
            return {
                "num_communities": 0,
                "community_sizes": [],
                "modularity": 0.0,
                "avg_community_size": 0.0,
                "largest_community": 0,
                "smallest_community": 0,
            }

        # 计算模块度
        if isinstance(self._last_graph, nx.DiGraph):
            G_undirected = self._last_graph.to_undirected(reciprocal=False, as_view=False)
        else:
            G_undirected = self._last_graph

        for u, v, data in G_undirected.edges(data=True):
            if "weight" not in data:
                data["weight"] = 1.0

        modularity = community_louvain.modularity(
            self._partition, G_undirected, weight="weight"
        )

        sizes = [len(c) for c in self._communities]

        return {
            "num_communities": len(self._communities),
            "community_sizes": sizes,
            "modularity": round(modularity, 6),
            "avg_community_size": round(sum(sizes) / len(sizes), 2) if sizes else 0.0,
            "largest_community": max(sizes) if sizes else 0,
            "smallest_community": min(sizes) if sizes else 0,
        }

    def get_community_detail(self, community_id: int) -> Dict[str, Any]:
        """
        获取指定社区的详细信息

        Args:
            community_id: 社区 ID

        Returns:
            Dict: {
                community_id: 社区ID,
                nodes: [节点列表],
                size: 节点数量,
                edges: 社区内边列表,
                total_weight: 社区内总权重,
                internal_density: 内部密度,
            }
        """
        if self._communities is None or self._last_graph is None:
            return {}

        # 找到该社区
        target_community = None
        for comm in self._communities:
            if community_id in [self._partition.get(n, -1) for n in comm]:
                # 找到包含这个 community_id 的社区
                if any(self._partition.get(n, -1) == community_id for n in comm):
                    target_community = comm
                    break

        if target_community is None:
            return {}

        # 获取社区内边
        intra_edges = self.get_intra_community_edges()
        community_edges = [e for e in intra_edges if e["community_id"] == community_id]

        # 计算总权重
        total_weight = sum(e["weight"] for e in community_edges)

        # 计算内部密度
        n = len(target_community)
        max_edges = n * (n - 1) if n > 1 else 1
        internal_density = len(community_edges) / max_edges if max_edges > 0 else 0.0

        return {
            "community_id": community_id,
            "nodes": sorted(list(target_community)),
            "size": n,
            "edges": community_edges,
            "total_weight": round(total_weight, 4),
            "internal_density": round(internal_density, 6),
        }

    @property
    def resolution(self) -> float:
        """获取 resolution 参数"""
        return self._resolution

    @property
    def communities(self) -> Optional[List[Set[str]]]:
        """获取最后检测的社区列表"""
        return self._communities

    @property
    def partition(self) -> Optional[Dict[str, int]]:
        """获取最后检测的分区映射"""
        return self._partition


if __name__ == "__main__":
    # 快速验证
    import sys
    sys.path.insert(0, str(__file__).rsplit("/", 2)[0])

    from src.data.unified_loader import UnifiedLoader
    from src.graph.graph_builder import GraphBuilder

    # 加载数据
    loader = UnifiedLoader()
    edges = loader.get_edge_list()

    # 构建图
    builder = GraphBuilder()
    G = builder.build_graph(edges)

    # 检测社区
    detector = CommunityDetector(resolution=1.0)
    communities = detector.detect_communities(G)

    print(f"检测到 {len(communities)} 个社区:")
    for i, comm in enumerate(communities):
        print(f"  社区 {i}: {sorted(comm)}")

    print(f"\n社区映射: {detector.get_community_mapping(G)}")
    print(f"\n社区统计: {detector.get_community_stats(G)}")
    print(f"\n跨社区边数: {len(detector.get_inter_community_edges())}")
    print(f"社区内边数: {len(detector.get_intra_community_edges())}")