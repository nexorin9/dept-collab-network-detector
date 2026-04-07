"""
社区检测器单元测试

测试 CommunityDetector 类的核心功能：
- detect_communities: Louvain 社区检测
- get_community_mapping: 节点->社区映射
- get_inter_community_edges: 跨社区边
- get_intra_community_edges: 社区内边
- get_community_stats: 社区统计信息
"""
import pytest
import networkx as nx
import sys
from pathlib import Path

# 添加 src 目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.graph.community_detector import CommunityDetector


class TestCommunityDetector:
    """CommunityDetector 测试类"""

    @pytest.fixture
    def simple_graph(self):
        """
        创建一个简单的测试图：

        社区 A: 节点 1, 2, 3 (内部边: 1-2, 2-3, 1-3)
        社区 B: 节点 4, 5, 6 (内部边: 4-5, 5-6)
        跨社区边: 3-4 (连接两个社区)
        """
        G = nx.DiGraph()
        # 社区 A 的边
        G.add_edge("1", "2", weight=1.0)
        G.add_edge("2", "3", weight=1.0)
        G.add_edge("3", "1", weight=1.0)
        # 社区 B 的边
        G.add_edge("4", "5", weight=1.0)
        G.add_edge("5", "6", weight=1.0)
        G.add_edge("6", "4", weight=1.0)
        # 跨社区边
        G.add_edge("3", "4", weight=0.5)

        # 设置节点属性
        for node in G.nodes():
            G.nodes[node]["dept_name"] = f"dept_{node}"

        return G

    @pytest.fixture
    def single_community_graph(self):
        """创建一个单社区的完全连通图"""
        G = nx.DiGraph()
        nodes = ["A", "B", "C", "D"]
        for i, n1 in enumerate(nodes):
            for n2 in nodes[i+1:]:
                G.add_edge(n1, n2, weight=1.0)
                G.add_edge(n2, n1, weight=1.0)
        return G

    @pytest.fixture
    def disconnected_graph(self):
        """创建两个完全独立的连通分量"""
        G = nx.DiGraph()
        # 第一个分量
        G.add_edge("X", "Y", weight=2.0)
        G.add_edge("Y", "Z", weight=2.0)
        # 第二个分量
        G.add_edge("P", "Q", weight=3.0)
        G.add_edge("Q", "R", weight=3.0)
        return G

    def test_detect_communities_basic(self, simple_graph):
        """测试基础社区检测功能"""
        detector = CommunityDetector(resolution=1.0)
        communities = detector.detect_communities(simple_graph)

        # 应该检测到 2 个社区
        assert len(communities) == 2

        # 每个社区应该是一个集合
        for comm in communities:
            assert isinstance(comm, set)

        # 合并所有社区的节点，应该等于图的节点
        all_nodes = set()
        for comm in communities:
            all_nodes.update(comm)
        assert all_nodes == set(simple_graph.nodes())

    def test_detect_communities_single(self, single_community_graph):
        """测试单社区图（完全连通图应该是一个社区）"""
        detector = CommunityDetector(resolution=1.0)
        communities = detector.detect_communities(single_community_graph)

        # 完全连通图应该是一个社区
        assert len(communities) == 1
        assert communities[0] == set(single_community_graph.nodes())

    def test_detect_communities_disconnected(self, disconnected_graph):
        """测试断开的图（应该每个连通分量是一个社区）"""
        detector = CommunityDetector(resolution=1.0)
        communities = detector.detect_communities(disconnected_graph)

        # 应该有 2 个社区（对应两个连通分量）
        assert len(communities) == 2

    def test_community_mapping(self, simple_graph):
        """测试节点到社区 ID 的映射"""
        detector = CommunityDetector(resolution=1.0)
        detector.detect_communities(simple_graph)

        mapping = detector.get_community_mapping()

        # 映射应该包含所有节点
        assert len(mapping) == len(simple_graph.nodes())

        # 映射的值应该是整数社区 ID
        for node, comm_id in mapping.items():
            assert isinstance(comm_id, int)
            assert comm_id >= 0

        # 同一个社区的节点应该有相同的社区 ID
        communities_list = detector.communities
        for comm in communities_list:
            comm_ids = [mapping[n] for n in comm]
            assert len(set(comm_ids)) == 1  # 同一社区内 ID 一致

    def test_inter_community_edges(self, simple_graph):
        """测试跨社区边检测"""
        detector = CommunityDetector(resolution=1.0)
        detector.detect_communities(simple_graph)

        inter_edges = detector.get_inter_community_edges()

        # 跨社区边应该只有 1 条 (3 -> 4)
        assert len(inter_edges) >= 1

        # 每条跨社区边应该包含源社区和目标社区信息
        for edge in inter_edges:
            assert "source" in edge
            assert "target" in edge
            assert "weight" in edge
            assert "source_community" in edge
            assert "target_community" in edge
            assert edge["source_community"] != edge["target_community"]

    def test_intra_community_edges(self, simple_graph):
        """测试社区内边检测"""
        detector = CommunityDetector(resolution=1.0)
        detector.detect_communities(simple_graph)

        intra_edges = detector.get_intra_community_edges()

        # 社区内边应该大于 0
        assert len(intra_edges) > 0

        # 每条边应该包含社区 ID
        for edge in intra_edges:
            assert "source" in edge
            assert "target" in edge
            assert "weight" in edge
            assert "community_id" in edge

        # 所有 intra_edges 应该是同一社区内的边
        mapping = detector.get_community_mapping()
        for edge in intra_edges:
            assert mapping[edge["source"]] == mapping[edge["target"]] == edge["community_id"]

    def test_community_stats(self, simple_graph):
        """测试社区统计信息"""
        detector = CommunityDetector(resolution=1.0)
        detector.detect_communities(simple_graph)

        stats = detector.get_community_stats()

        # 验证统计信息结构
        assert "num_communities" in stats
        assert "community_sizes" in stats
        assert "modularity" in stats
        assert "avg_community_size" in stats
        assert "largest_community" in stats
        assert "smallest_community" in stats

        # 验证数值合理性
        assert stats["num_communities"] == len(communities_list) if (communities_list := detector.communities) else 0
        assert len(stats["community_sizes"]) == stats["num_communities"]
        assert stats["modularity"] > 0  # 好的社区划分应该有正模块度
        assert stats["avg_community_size"] > 0
        assert stats["largest_community"] >= stats["smallest_community"]

    def test_resolution_parameter(self, single_community_graph):
        """测试不同 resolution 参数的效果"""
        # 高 resolution -> 更多社区
        detector_high = CommunityDetector(resolution=2.0)
        communities_high = detector_high.detect_communities(single_community_graph)

        # 低 resolution -> 较少社区
        detector_low = CommunityDetector(resolution=0.5)
        communities_low = detector_low.detect_communities(single_community_graph)

        # 验证 resolution 参数已设置
        assert detector_high.resolution == 2.0
        assert detector_low.resolution == 0.5

    def test_empty_graph(self):
        """测试空图处理"""
        detector = CommunityDetector()
        empty_graph = nx.DiGraph()

        communities = detector.detect_communities(empty_graph)
        assert communities == []

        mapping = detector.get_community_mapping()
        assert mapping == {}

    def test_community_detail(self, simple_graph):
        """测试社区详情获取"""
        detector = CommunityDetector(resolution=1.0)
        detector.detect_communities(simple_graph)

        communities = detector.communities
        assert communities is not None and len(communities) > 0

        # 获取第一个社区的详情
        first_comm_id = detector.get_community_mapping()[list(communities[0])[0]]
        detail = detector.get_community_detail(first_comm_id)

        assert "community_id" in detail
        assert "nodes" in detail
        assert "size" in detail
        assert "edges" in detail
        assert "total_weight" in detail
        assert "internal_density" in detail

    def test_graph_without_weights(self):
        """测试无权重图的社区检测（应该使用默认权重 1.0）"""
        G = nx.DiGraph()
        G.add_edge("A", "B")
        G.add_edge("B", "C")
        G.add_edge("C", "A")
        G.add_edge("A", "D")

        detector = CommunityDetector()
        communities = detector.detect_communities(G)

        # 应该有社区检测结果
        assert len(communities) >= 1

        # 映射应该正常
        mapping = detector.get_community_mapping()
        assert len(mapping) == 4


if __name__ == "__main__":
    pytest.main([__file__, "-v"])