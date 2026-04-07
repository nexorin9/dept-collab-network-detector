"""
基线计算器单元测试
"""
import pytest
import networkx as nx
import numpy as np

from src.graph.baseline_computer import BaselineComputer


class TestBaselineComputer:
    """BaselineComputer 测试套件"""

    @pytest.fixture
    def monthly_graphs(self):
        """创建月度图 fixture"""
        graphs = {}

        # 2025-01: 心内科->呼吸内科 权重5
        G1 = nx.DiGraph()
        G1.add_edge("心内科", "呼吸内科", weight=5.0)
        graphs["2025-01"] = G1

        # 2025-02: 心内科->呼吸内科 权重6
        G2 = nx.DiGraph()
        G2.add_edge("心内科", "呼吸内科", weight=6.0)
        graphs["2025-02"] = G2

        # 2025-03: 心内科->呼吸内科 权重4
        G3 = nx.DiGraph()
        G3.add_edge("心内科", "呼吸内科", weight=4.0)
        graphs["2025-03"] = G3

        # 2025-04: 心内科->呼吸内科 权重7
        G4 = nx.DiGraph()
        G4.add_edge("心内科", "呼吸内科", weight=7.0)
        graphs["2025-04"] = G4

        # 添加另一条边用于测试多边场景
        G1.add_edge("骨科", "心内科", weight=3.0)
        G2.add_edge("骨科", "心内科", weight=3.0)
        G3.add_edge("骨科", "心内科", weight=3.0)
        G4.add_edge("骨科", "心内科", weight=3.0)

        return graphs

    @pytest.fixture
    def baseline_computer(self):
        """BaselineComputer 实例 fixture"""
        return BaselineComputer(window_months=3)

    def test_compute_baseline_basic(self, baseline_computer, monthly_graphs):
        """测试 compute_baseline 基本功能"""
        stats = baseline_computer.compute_baseline(monthly_graphs)

        assert len(stats) > 0
        assert ("心内科", "呼吸内科") in stats

    def test_compute_baseline_avg_weight(self, baseline_computer, monthly_graphs):
        """测试均值计算"""
        stats = baseline_computer.compute_baseline(monthly_graphs)

        # 心内科->呼吸内科: (5+6+4)/3 = 5.0 (最近3个月)
        heart_lung_stats = stats[("心内科", "呼吸内科")]
        expected_avg = (4.0 + 6.0 + 7.0) / 3  # 最近3个月: 02,03,04
        assert abs(heart_lung_stats["avg_weight"] - expected_avg) < 0.01

    def test_compute_baseline_std_weight(self, baseline_computer, monthly_graphs):
        """测试标准差计算"""
        stats = baseline_computer.compute_baseline(monthly_graphs)

        heart_lung_stats = stats[("心内科", "呼吸内科")]
        # 最近3个月: 4, 6, 7
        expected_weights = [4.0, 6.0, 7.0]
        expected_std = np.std(expected_weights, ddof=0)
        assert abs(heart_lung_stats["std_weight"] - expected_std) < 0.01

    def test_compute_baseline_window_months(self, monthly_graphs):
        """测试窗口月数限制"""
        # 只取最近2个月
        baseline = BaselineComputer(window_months=2)
        stats = baseline.compute_baseline(monthly_graphs)

        heart_lung_stats = stats[("心内科", "呼吸内科")]
        # 最近2个月: 03, 04
        expected_avg = (4.0 + 7.0) / 2
        assert abs(heart_lung_stats["avg_weight"] - expected_avg) < 0.01
        assert len(heart_lung_stats["baseline_months"]) == 2

    def test_compute_baseline_insufficient_data(self):
        """测试数据不足时的处理"""
        graphs = {}
        G1 = nx.DiGraph()
        G1.add_edge("A", "B", weight=5.0)
        graphs["2025-01"] = G1

        baseline = BaselineComputer(window_months=3)
        stats = baseline.compute_baseline(graphs)

        # 数据不足3个月，应该用所有可用数据
        assert len(stats) == 1
        assert stats[("A", "B")]["avg_weight"] == 5.0

    def test_get_baseline_stats(self, baseline_computer, monthly_graphs):
        """测试 get_baseline_stats"""
        baseline_computer.compute_baseline(monthly_graphs)

        stats = baseline_computer.get_baseline_stats(("心内科", "呼吸内科"))
        assert stats is not None
        assert "avg_weight" in stats
        assert "std_weight" in stats
        assert "baseline_months" in stats
        assert "monthly_weights" in stats

    def test_get_baseline_stats_nonexistent(self, baseline_computer, monthly_graphs):
        """测试不存在的科室对"""
        baseline_computer.compute_baseline(monthly_graphs)

        stats = baseline_computer.get_baseline_stats(("不存在科", "科室B"))
        assert stats is None

    def test_get_baseline_stats_string_key(self, baseline_computer, monthly_graphs):
        """测试字符串格式的科室对"""
        baseline_computer.compute_baseline(monthly_graphs)

        stats = baseline_computer.get_baseline_stats("心内科|呼吸内科")
        assert stats is not None
        assert "avg_weight" in stats

    def test_get_normal_range(self, baseline_computer, monthly_graphs):
        """测试正常波动范围计算"""
        baseline_computer.compute_baseline(monthly_graphs)

        # 已知最近3个月权重: 4, 6, 7
        # avg = 17/3 ≈ 5.67
        # std = sqrt(((4-5.67)^2 + (6-5.67)^2 + (7-5.67)^2)/3) ≈ 1.25
        # lower = 5.67 - 2*1.25 ≈ 3.17
        # upper = 5.67 + 2*1.25 ≈ 8.17

        lower, upper = baseline_computer.get_normal_range(("心内科", "呼吸内科"))
        assert lower is not None
        assert upper is not None
        assert lower < upper
        # 下界不能为负
        assert lower >= 0

    def test_get_normal_range_nonexistent(self, baseline_computer, monthly_graphs):
        """测试不存在科室对的正常范围"""
        baseline_computer.compute_baseline(monthly_graphs)

        lower, upper = baseline_computer.get_normal_range(("不存在", "科室"))
        assert lower is None
        assert upper is None

    def test_get_normal_range_zero_std(self):
        """测试标准差为0时的处理（所有权重相同）"""
        graphs = {}
        G1 = nx.DiGraph()
        G1.add_edge("A", "B", weight=5.0)
        G2 = nx.DiGraph()
        G2.add_edge("A", "B", weight=5.0)
        G3 = nx.DiGraph()
        G3.add_edge("A", "B", weight=5.0)
        graphs["2025-01"] = G1
        graphs["2025-02"] = G2
        graphs["2025-03"] = G3

        baseline = BaselineComputer(window_months=3)
        baseline.compute_baseline(graphs)

        stats = baseline.get_baseline_stats(("A", "B"))
        # 标准差为0时应被替换为很小值
        assert stats["std_weight"] > 0
        assert stats["std_weight"] < 1e-5

        lower, upper = baseline.get_normal_range(("A", "B"))
        assert lower is not None
        assert upper is not None

    def test_get_baseline_months(self, baseline_computer, monthly_graphs):
        """测试获取基线月份列表"""
        baseline_computer.compute_baseline(monthly_graphs)

        months = baseline_computer.get_baseline_months()
        assert len(months) == 3
        assert months == ["2025-02", "2025-03", "2025-04"]

    def test_get_all_baseline_edges(self, baseline_computer, monthly_graphs):
        """测试获取所有有基线的边"""
        baseline_computer.compute_baseline(monthly_graphs)

        edges = baseline_computer.get_all_baseline_edges()
        assert ("心内科", "呼吸内科") in edges
        assert ("骨科", "心内科") in edges

    def test_window_months_property(self, baseline_computer):
        """测试 window_months 属性"""
        assert baseline_computer.window_months == 3

    def test_constant_weight_edge(self, monthly_graphs):
        """测试权重恒定的边"""
        baseline = BaselineComputer(window_months=4)
        stats = baseline.compute_baseline(monthly_graphs)

        # 骨科->心内科: 所有月份权重都是3.0
        bone_heart_stats = stats[("骨科", "心内科")]
        assert bone_heart_stats["avg_weight"] == 3.0
        # 标准差为0时应被替换为很小值(1e-6)以避免除零
        assert bone_heart_stats["std_weight"] < 1e-5

    def test_monthly_weights_tracking(self, baseline_computer, monthly_graphs):
        """测试月度权重追踪"""
        baseline_computer.compute_baseline(monthly_graphs)

        heart_lung_stats = baseline_computer.get_baseline_stats(("心内科", "呼吸内科"))
        # 最近3个月: 2025-02(6), 2025-03(4), 2025-04(7)
        assert heart_lung_stats["monthly_weights"] == [6.0, 4.0, 7.0]
        assert heart_lung_stats["baseline_months"] == ["2025-02", "2025-03", "2025-04"]

    def test_empty_monthly_graphs(self):
        """测试空月度图字典"""
        baseline = BaselineComputer(window_months=3)
        stats = baseline.compute_baseline({})

        assert len(stats) == 0
        assert baseline.get_baseline_months() == []