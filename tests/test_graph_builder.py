"""
图构建器单元测试
"""
import pytest
import networkx as nx

from src.graph.graph_builder import GraphBuilder


class TestGraphBuilder:
    """GraphBuilder 测试套件"""

    @pytest.fixture
    def sample_edge_list(self):
        """标准化的边列表 fixture"""
        return [
            {
                "source": "心内科",
                "target": "呼吸内科",
                "weight": 5.0,
                "months": ["2025-01", "2025-02", "2025-03"],
                "edge_types": ["consultation"],
            },
            {
                "source": "呼吸内科",
                "target": "消化内科",
                "weight": 3.0,
                "months": ["2025-01", "2025-02"],
                "edge_types": ["referral"],
            },
            {
                "source": "心内科",
                "target": "神经内科",
                "weight": 2.0,
                "months": ["2025-02"],
                "edge_types": ["consultation"],
            },
            {
                "source": "骨科",
                "target": "心内科",
                "weight": 4.0,
                "months": ["2025-03"],
                "edge_types": ["lending"],
            },
            {
                "source": "消化内科",
                "target": "神经内科",
                "weight": 1.0,
                "months": ["2025-03"],
                "edge_types": ["consultation", "referral"],
            },
        ]

    @pytest.fixture
    def graph_builder(self):
        """GraphBuilder 实例 fixture"""
        return GraphBuilder()

    def test_build_graph_creates_digraph(self, graph_builder, sample_edge_list):
        """测试 build_graph 返回 DiGraph 类型"""
        G = graph_builder.build_graph(sample_edge_list)
        assert isinstance(G, nx.DiGraph)

    def test_build_graph_node_count(self, graph_builder, sample_edge_list):
        """测试节点数量正确"""
        G = graph_builder.build_graph(sample_edge_list)
        assert G.number_of_nodes() == 5  # 心内、呼吸、消化、神内、骨科

    def test_build_graph_edge_count(self, graph_builder, sample_edge_list):
        """测试边数量正确"""
        G = graph_builder.build_graph(sample_edge_list)
        assert G.number_of_edges() == 5

    def test_build_graph_weighted_edges(self, graph_builder, sample_edge_list):
        """测试边权重正确"""
        G = graph_builder.build_graph(sample_edge_list)
        assert G["心内科"]["呼吸内科"]["weight"] == 5.0
        assert G["呼吸内科"]["消化内科"]["weight"] == 3.0

    def test_build_graph_aggregates_duplicate_edges(self, graph_builder):
        """测试重复边（相同source-target）会被聚合"""
        edges = [
            {"source": "A", "target": "B", "weight": 2.0, "months": ["2025-01"], "edge_types": ["consultation"]},
            {"source": "A", "target": "B", "weight": 3.0, "months": ["2025-02"], "edge_types": ["referral"]},
        ]
        G = graph_builder.build_graph(edges)
        assert G.number_of_edges() == 1
        assert G["A"]["B"]["weight"] == 5.0  # 2.0 + 3.0
        assert "consultation" in G["A"]["B"]["edge_types"]
        assert "referral" in G["A"]["B"]["edge_types"]
        assert "2025-01" in G["A"]["B"]["months"]
        assert "2025-02" in G["A"]["B"]["months"]

    def test_build_graph_node_attributes(self, graph_builder, sample_edge_list):
        """测试节点属性 dept_name 被设置"""
        G = graph_builder.build_graph(sample_edge_list)
        assert G.nodes["心内科"]["dept_name"] == "心内科"

    def test_build_graph_empty_list(self, graph_builder):
        """测试空边列表"""
        G = graph_builder.build_graph([])
        assert G.number_of_nodes() == 0
        assert G.number_of_edges() == 0

    def test_get_graph_stats_basic(self, graph_builder, sample_edge_list):
        """测试 get_graph_stats 基本统计"""
        G = graph_builder.build_graph(sample_edge_list)
        stats = graph_builder.get_graph_stats(G)

        assert stats["node_count"] == 5
        assert stats["edge_count"] == 5
        assert stats["total_weight"] == 15.0  # 5+3+2+4+1
        assert stats["avg_weight"] == 3.0  # 15/5
        assert stats["isolated_nodes"] == 0
        assert 0.0 <= stats["density"] <= 1.0

    def test_get_graph_stats_empty_graph(self, graph_builder):
        """测试空图的统计"""
        stats = graph_builder.get_graph_stats(nx.DiGraph())
        assert stats["node_count"] == 0
        assert stats["edge_count"] == 0
        assert stats["avg_weight"] == 0.0
        assert stats["density"] == 0.0

    def test_build_monthly_graphs(self, graph_builder, sample_edge_list):
        """测试按月切片构建子图"""
        monthly = graph_builder.build_monthly_graphs(sample_edge_list)

        assert len(monthly) == 3  # 2025-01, 2025-02, 2025-03

        # 2025-01: 心内->呼吸(5/3), 呼吸->消化(3/2)
        assert monthly["2025-01"].number_of_edges() == 2
        assert monthly["2025-01"]["心内科"]["呼吸内科"]["weight"] == pytest.approx(5.0 / 3, rel=1e-2)

        # 2025-02: 心内->呼吸, 呼吸->消化, 心内->神内
        assert monthly["2025-02"].number_of_edges() == 3

        # 2025-03: 心内->呼吸, 骨科->心内, 消化->神内
        assert monthly["2025-03"].number_of_edges() == 3

    def test_build_monthly_graphs_empty(self, graph_builder):
        """测试无月份边列表"""
        edges = [{"source": "A", "target": "B", "weight": 1.0, "edge_types": []}]
        monthly = graph_builder.build_monthly_graphs(edges)
        assert len(monthly) == 0

    def test_get_degree_stats(self, graph_builder, sample_edge_list):
        """测试度统计"""
        G = graph_builder.build_graph(sample_edge_list)
        stats = graph_builder.get_degree_stats(G)

        assert stats["avg_in_degree"] == 1.0  # 5 nodes, 5 edges total -> avg in/out = 1.0
        assert stats["avg_out_degree"] == 1.0
        assert stats["max_in_degree"] == 2  # 心内科有 2 条入边（从骨科和神内来）

    def test_to_d3_force_format(self, graph_builder, sample_edge_list):
        """测试 D3 力导向图格式转换"""
        G = graph_builder.build_graph(sample_edge_list)
        d3_data = graph_builder.to_d3_force_format(G)

        assert len(d3_data["nodes"]) == 5
        assert len(d3_data["links"]) == 5

        # 检查节点格式
        node_ids = [n["id"] for n in d3_data["nodes"]]
        assert "心内科" in node_ids

        # 检查边格式
        link_sources = [l["source"] for l in d3_data["links"]]
        link_targets = [l["target"] for l in d3_data["links"]]
        assert "心内科" in link_sources
        assert "呼吸内科" in link_targets

    def test_to_d3_force_format_empty(self, graph_builder):
        """测试空图的 D3 格式"""
        d3_data = graph_builder.to_d3_force_format(nx.DiGraph())
        assert d3_data["nodes"] == []
        assert d3_data["links"] == []

    def test_monthly_graphs_property(self, graph_builder, sample_edge_list):
        """测试 monthly_graphs 属性"""
        graph_builder.build_monthly_graphs(sample_edge_list)
        assert len(graph_builder.monthly_graphs) == 3
        assert graph_builder.months == ["2025-01", "2025-02", "2025-03"]

    def test_graph_property(self, graph_builder, sample_edge_list):
        """测试 graph 属性"""
        G = graph_builder.build_graph(sample_edge_list)
        assert graph_builder.graph is G
