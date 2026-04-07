"""
缺口检测器单元测试
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

import networkx as nx
import pytest
from graph.gap_detector import GapDetector


class TestGapDetector:
    """测试 GapDetector 类"""

    def test_compute_gap_score_no_gap(self):
        """测试无缺口情况"""
        detector = GapDetector(threshold_pct=0.3)
        score = detector._compute_gap_score(baseline_weight=10.0, current_weight=12.0)
        assert score == 0.0

    def test_compute_gap_score_partial_drop(self):
        """测试部分下降"""
        detector = GapDetector(threshold_pct=0.3)
        score = detector._compute_gap_score(baseline_weight=10.0, current_weight=5.0)
        assert score == -0.5

    def test_compute_gap_score_complete_disconnect(self):
        """测试完全断联"""
        detector = GapDetector(threshold_pct=0.3)
        score = detector._compute_gap_score(baseline_weight=10.0, current_weight=0.0)
        assert score == -1.0

    def test_compute_gap_score_zero_baseline(self):
        """测试基线权重为0"""
        detector = GapDetector(threshold_pct=0.3)
        score = detector._compute_gap_score(baseline_weight=0.0, current_weight=0.0)
        assert score == 0.0

    def test_detect_gaps_basic(self):
        """测试基本缺口检测"""
        # 创建当前图
        current_graph = nx.DiGraph()
        current_graph.add_edge("内科", "外科", weight=2.0)
        current_graph.add_edge("内科", "儿科", weight=8.0)
        current_graph.add_edge("儿科", "外科", weight=5.0)

        # 创建基线统计
        baseline_stats = {
            ("内科", "外科"): {
                "avg_weight": 10.0,
                "std_weight": 2.0,
                "baseline_months": ["2024-01", "2024-02", "2024-03"],
                "monthly_weights": [10.0, 10.0, 10.0],
            },
            ("内科", "儿科"): {
                "avg_weight": 8.0,
                "std_weight": 1.0,
                "baseline_months": ["2024-01", "2024-02", "2024-03"],
                "monthly_weights": [8.0, 8.0, 8.0],
            },
            ("儿科", "外科"): {
                "avg_weight": 3.0,
                "std_weight": 1.0,
                "baseline_months": ["2024-01", "2024-02", "2024-03"],
                "monthly_weights": [3.0, 3.0, 3.0],
            },
        }

        detector = GapDetector(threshold_pct=0.3)
        gaps = detector.detect_gaps(current_graph, baseline_stats)

        # 应该有1个缺口（内科->外科下降80%）
        assert len(gaps) == 1
        assert gaps[0]["dept_a"] == "内科"
        assert gaps[0]["dept_b"] == "外科"
        assert gaps[0]["gap_score"] == -0.2
        assert gaps[0]["drop_pct"] == 0.8

    def test_detect_gaps_complete_disconnect(self):
        """测试完全断联检测"""
        current_graph = nx.DiGraph()
        current_graph.add_edge("内科", "外科", weight=0.0)  # 完全断联

        baseline_stats = {
            ("内科", "外科"): {
                "avg_weight": 10.0,
                "std_weight": 2.0,
                "baseline_months": ["2024-01", "2024-02", "2024-03"],
                "monthly_weights": [10.0, 10.0, 10.0],
            },
        }

        detector = GapDetector(threshold_pct=0.3)
        gaps = detector.detect_gaps(current_graph, baseline_stats)

        assert len(gaps) == 1
        assert gaps[0]["gap_score"] == -1.0
        assert gaps[0]["trend"] == "gap"

    def test_detect_gaps_new_connection(self):
        """测试新增协作边检测"""
        current_graph = nx.DiGraph()
        # 有一条新边（不在基线中）
        current_graph.add_edge("内科", "放射科", weight=5.0)
        current_graph.add_edge("内科", "外科", weight=8.0)  # 稳定边

        baseline_stats = {
            ("内科", "外科"): {
                "avg_weight": 8.0,
                "std_weight": 1.0,
                "baseline_months": ["2024-01", "2024-02", "2024-03"],
                "monthly_weights": [8.0, 8.0, 8.0],
            },
        }

        detector = GapDetector(threshold_pct=0.3)
        gaps = detector.detect_gaps(current_graph, baseline_stats)

        # 应该检测到新增协作边
        new_conns = detector.get_new_connections()
        assert len(new_conns) == 1
        assert new_conns[0]["dept_a"] == "内科"
        assert new_conns[0]["dept_b"] == "放射科"

    def test_get_top_gaps(self):
        """测试获取TOP N缺口"""
        current_graph = nx.DiGraph()
        current_graph.add_edge("内科", "外科", weight=1.0)   # 下降90%
        current_graph.add_edge("内科", "儿科", weight=3.0)     # 下降70%
        current_graph.add_edge("内科", "放射科", weight=4.0)  # 下降60%
        current_graph.add_edge("内科", "急诊科", weight=0.0)   # 完全断联

        baseline_stats = {
            ("内科", "外科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
            ("内科", "儿科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
            ("内科", "放射科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
            ("内科", "急诊科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
        }

        detector = GapDetector(threshold_pct=0.3)
        detector.detect_gaps(current_graph, baseline_stats)

        top3 = detector.get_top_gaps(n=3)
        assert len(top3) == 3
        # 最严重的应该在最前面（gap_score越小越严重）
        assert top3[0]["gap_score"] <= top3[1]["gap_score"]
        assert top3[1]["gap_score"] <= top3[2]["gap_score"]

    def test_get_gap_score(self):
        """测试获取特定科室对的缺口分数"""
        current_graph = nx.DiGraph()
        current_graph.add_edge("内科", "外科", weight=5.0)

        baseline_stats = {
            ("内科", "外科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
        }

        detector = GapDetector(threshold_pct=0.3)
        detector.detect_gaps(current_graph, baseline_stats)

        score = detector.get_gap_score(("内科", "外科"))
        assert score == -0.5

    def test_get_gap_score_string_key(self):
        """测试使用字符串格式获取缺口分数"""
        current_graph = nx.DiGraph()
        current_graph.add_edge("内科", "外科", weight=5.0)

        baseline_stats = {
            ("内科", "外科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
        }

        detector = GapDetector(threshold_pct=0.3)
        detector.detect_gaps(current_graph, baseline_stats)

        score = detector.get_gap_score("内科|外科")
        assert score == -0.5

    def test_get_gap_score_nonexistent(self):
        """测试获取不存在的科室对"""
        detector = GapDetector(threshold_pct=0.3)
        score = detector.get_gap_score(("不存在的科室", "另一个"))
        assert score == 0.0

    def test_get_summary(self):
        """测试获取缺口摘要"""
        current_graph = nx.DiGraph()
        current_graph.add_edge("内科", "外科", weight=0.0)   # 完全断联
        current_graph.add_edge("内科", "儿科", weight=5.0)     # 下降50%
        current_graph.add_edge("内科", "放射科", weight=9.0)  # 下降10%（不触发）

        baseline_stats = {
            ("内科", "外科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
            ("内科", "儿科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
            ("内科", "放射科"): {"avg_weight": 10.0, "std_weight": 1.0, "baseline_months": [], "monthly_weights": []},
        }

        detector = GapDetector(threshold_pct=0.3)
        detector.detect_gaps(current_graph, baseline_stats)

        summary = detector.get_summary()
        assert summary["total_gaps"] == 2
        assert summary["complete_disconnects"] == 1
        assert summary["max_gap_score"] == -1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
