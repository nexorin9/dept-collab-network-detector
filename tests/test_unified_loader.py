"""
统一数据加载器单元测试
"""
import sys
from pathlib import Path

# 添加 src 目录到 Python 路径
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from data.unified_loader import UnifiedLoader


def test_unified_loader_init():
    """测试 UnifiedLoader 初始化"""
    loader = UnifiedLoader()
    assert loader.consultation_loader is not None
    assert loader.referral_loader is not None
    assert loader.lending_loader is not None


def test_normalize_consultation():
    """测试会诊记录标准化"""
    loader = UnifiedLoader()
    records = [
        {"from_dept": "心内科", "to_dept": "呼吸内科", "date": "2024-01", "weight": 2},
    ]
    normalized = loader._normalize_consultation(records)
    assert len(normalized) == 1
    assert normalized[0]["source"] == "心内科"
    assert normalized[0]["target"] == "呼吸内科"
    assert normalized[0]["edge_type"] == "consultation"


def test_normalize_referral():
    """测试转诊记录标准化"""
    loader = UnifiedLoader()
    records = [
        {"from_dept": "骨科", "to_dept": "普外科", "date": "2024-01", "weight": 1},
    ]
    normalized = loader._normalize_referral(records)
    assert len(normalized) == 1
    assert normalized[0]["source"] == "骨科"
    assert normalized[0]["target"] == "普外科"
    assert normalized[0]["edge_type"] == "referral"


def test_normalize_lending():
    """测试借药记录标准化"""
    loader = UnifiedLoader()
    records = [
        {"lending_dept": "急诊科", "borrowing_dept": "ICU", "date": "2024-01", "weight": 3},
    ]
    normalized = loader._normalize_lending(records)
    assert len(normalized) == 1
    assert normalized[0]["source"] == "急诊科"
    assert normalized[0]["target"] == "ICU"
    assert normalized[0]["edge_type"] == "lending"


def test_merge_edges():
    """测试边合并逻辑"""
    loader = UnifiedLoader()
    edges = [
        {"source": "心内科", "target": "呼吸内科", "date": "2024-01", "weight": 2.0, "edge_type": "consultation"},
        {"source": "心内科", "target": "呼吸内科", "date": "2024-01", "weight": 1.0, "edge_type": "referral"},
        {"source": "骨科", "target": "普外科", "date": "2024-01", "weight": 3.0, "edge_type": "lending"},
        {"source": "心内科", "target": "呼吸内科", "date": "2024-02", "weight": 1.5, "edge_type": "consultation"},
    ]
    merged = loader.merge_edges(edges)
    assert len(merged) == 3  # 3 unique (source, target, date) combinations

    # 心内科-呼吸内科 2024-01 应该被合并
    cardio_pulmo_jan = next((e for e in merged if e["source"] == "心内科" and e["target"] == "呼吸内科" and e["date"] == "2024-01"), None)
    assert cardio_pulmo_jan is not None
    assert cardio_pulmo_jan["weight"] == 3.0  # 2.0 + 1.0
    assert "consultation" in cardio_pulmo_jan["edge_types"]
    assert "referral" in cardio_pulmo_jan["edge_types"]


def test_get_all_edges():
    """测试获取所有边"""
    loader = UnifiedLoader()
    edges = loader.get_all_edges()
    assert isinstance(edges, list)
    # 验证边格式
    for edge in edges:
        assert "source" in edge
        assert "target" in edge
        assert "weight" in edge
        assert "date" in edge
        assert "edge_type" in edge


def test_get_merged_edges():
    """测试获取合并后的边"""
    loader = UnifiedLoader()
    merged = loader.get_merged_edges()
    assert isinstance(merged, list)
    for edge in merged:
        assert "weight" in edge
        assert "edge_types" in edge


def test_get_dept_list():
    """测试获取科室列表"""
    loader = UnifiedLoader()
    depts = loader.get_dept_list()
    assert isinstance(depts, list)
    assert len(depts) > 0
    # 验证去重且有序
    assert depts == sorted(set(depts))


def test_get_stats():
    """测试获取统计信息"""
    loader = UnifiedLoader()
    stats = loader.get_stats()
    assert "consultation_count" in stats
    assert "referral_count" in stats
    assert "lending_count" in stats
    assert "total_raw_edges" in stats
    assert "merged_edges" in stats
    assert "unique_depts" in stats


def test_edge_types_preserved():
    """测试边类型在合并时被保留"""
    loader = UnifiedLoader()
    edges = [
        {"source": "A", "target": "B", "date": "2024-01", "weight": 1.0, "edge_type": "consultation"},
        {"source": "A", "target": "B", "date": "2024-01", "weight": 2.0, "edge_type": "referral"},
        {"source": "A", "target": "B", "date": "2024-01", "weight": 0.5, "edge_type": "lending"},
    ]
    merged = loader.merge_edges(edges)
    assert len(merged) == 1
    assert merged[0]["weight"] == 3.5
    assert len(merged[0]["edge_types"]) == 3
    assert set(merged[0]["edge_types"]) == {"consultation", "referral", "lending"}


if __name__ == "__main__":
    # 运行测试
    test_unified_loader_init()
    test_normalize_consultation()
    test_normalize_referral()
    test_normalize_lending()
    test_merge_edges()
    test_get_all_edges()
    test_get_merged_edges()
    test_get_dept_list()
    test_get_stats()
    test_edge_types_preserved()
    print("所有测试通过!")