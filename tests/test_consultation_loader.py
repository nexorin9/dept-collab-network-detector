"""
会诊数据加载器单元测试

测试 ConsultationLoader 类的核心功能：
- load: 加载原始CSV文件
- normalize: 字段标准化（科室编码→名称，日期标准化）
- _compute_weight: 按月聚合权重
- fetch: 便捷方法
"""
import csv
import tempfile
import pytest
import sys
from pathlib import Path

# 添加 src 目录到 Python 路径
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from data.consultation_loader import ConsultationLoader


class TestConsultationLoader:
    """ConsultationLoader 测试类"""

    @pytest.fixture
    def temp_csv_file(self):
        """创建临时 CSV 文件 fixture"""
        data = [
            {"from_dept_code": "D001", "to_dept_code": "D004", "consultation_date": "2025-01-08", "consultation_count": "1"},
            {"from_dept_code": "D001", "to_dept_code": "D003", "consultation_date": "2025-01-24", "consultation_count": "2"},
            {"from_dept_code": "D002", "to_dept_code": "D001", "consultation_date": "2025-02-03", "consultation_count": "1"},
            {"from_dept_code": "D001", "to_dept_code": "D004", "consultation_date": "2025-02-15", "consultation_count": "3"},
        ]
        temp_dir = tempfile.mkdtemp()
        temp_path = Path(temp_dir) / "consultation_records.csv"
        with open(temp_path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["from_dept_code", "to_dept_code", "consultation_date", "consultation_count"])
            writer.writeheader()
            writer.writerows(data)
        yield temp_path
        import shutil
        shutil.rmtree(temp_dir)

    @pytest.fixture
    def loader_with_temp_file(self, temp_csv_file):
        """创建使用临时文件的 loader"""
        return ConsultationLoader(data_dir=temp_csv_file.parent)

    def test_load_existing_file(self, loader_with_temp_file):
        """测试加载存在的文件"""
        records = loader_with_temp_file.load()
        assert len(records) == 4
        assert records[0]["from_dept_code"] == "D001"

    def test_load_nonexistent_file(self):
        """测试加载不存在的文件返回空列表"""
        loader = ConsultationLoader(data_dir=Path("/nonexistent/path"))
        records = loader.load()
        assert records == []

    def test_normalize_basic(self, loader_with_temp_file):
        """测试基本字段标准化"""
        raw_data = [
            {"from_dept_code": "D001", "to_dept_code": "D004", "consultation_date": "2025-01-08", "consultation_count": "1"},
        ]
        normalized = loader_with_temp_file.normalize(raw_data)

        assert len(normalized) == 1
        assert normalized[0]["from_dept"] == "心内科"
        assert normalized[0]["to_dept"] == "神经内科"
        assert normalized[0]["date"] == "2025-01"
        assert normalized[0]["raw_weight"] == 1

    def test_normalize_date_formats(self, loader_with_temp_file):
        """测试多种日期格式标准化"""
        test_cases = [
            ("2025-01-08", "2025-01"),
            ("2025-02-15", "2025-02"),
            ("2025/03/20", "2025-03"),
            ("20251225", "2025-12"),
            ("2025-06", "2025-06"),
        ]
        for input_date, expected in test_cases:
            raw_data = [{"from_dept_code": "D001", "to_dept_code": "D002", "consultation_date": input_date, "consultation_count": "1"}]
            normalized = loader_with_temp_file.normalize(raw_data)
            assert normalized[0]["date"] == expected, f"Failed for input: {input_date}"

    def test_normalize_unknown_dept_code(self, loader_with_temp_file):
        """测试未知科室编码保持不变"""
        raw_data = [
            {"from_dept_code": "D999", "to_dept_code": "D001", "consultation_date": "2025-01-01", "consultation_count": "1"},
        ]
        normalized = loader_with_temp_file.normalize(raw_data)
        assert normalized[0]["from_dept"] == "D999"  # 未知编码保持原样

    def test_compute_weight_basic(self, loader_with_temp_file):
        """测试权重计算"""
        normalized_data = [
            {"from_dept": "心内科", "to_dept": "神经内科", "date": "2025-01", "raw_weight": 2},
            {"from_dept": "心内科", "to_dept": "神经内科", "date": "2025-01", "raw_weight": 3},
            {"from_dept": "心内科", "to_dept": "神经内科", "date": "2025-02", "raw_weight": 1},
        ]
        result = loader_with_temp_file._compute_weight(normalized_data)

        assert len(result) == 2  # 2 个不同的月份

        # 2025-01 权重应该是 5 (2+3)
        jan_edge = next((e for e in result if e["date"] == "2025-01"), None)
        assert jan_edge is not None
        assert jan_edge["from_dept"] == "心内科"
        assert jan_edge["to_dept"] == "神经内科"
        assert jan_edge["weight"] == 5

        # 2025-02 权重应该是 1
        feb_edge = next((e for e in result if e["date"] == "2025-02"), None)
        assert feb_edge is not None
        assert feb_edge["weight"] == 1

    def test_compute_weight_empty(self, loader_with_temp_file):
        """测试空数据的权重计算"""
        result = loader_with_temp_file._compute_weight([])
        assert result == []

    def test_fetch_integration(self, loader_with_temp_file):
        """测试 fetch 便捷方法（加载→标准化→计算权重）"""
        result = loader_with_temp_file.fetch()

        # 验证结果包含正确的字段
        assert len(result) > 0
        for record in result:
            assert "from_dept" in record
            assert "to_dept" in record
            assert "date" in record
            assert "weight" in record

        # 验证日期格式
        for record in result:
            assert len(record["date"]) == 7  # YYYY-MM
            assert record["date"].count("-") == 1

    def test_fetch_with_real_data(self):
        """测试使用实际示例数据"""
        # 使用项目中已有的示例数据
        loader = ConsultationLoader()
        result = loader.fetch()

        assert isinstance(result, list)
        # 验证返回的数据有正确的结构
        if len(result) > 0:
            for record in result:
                assert "from_dept" in record
                assert "to_dept" in record
                assert "date" in record
                assert "weight" in record
                assert isinstance(record["weight"], (int, float))
                assert record["weight"] >= 0

    def test_dept_mapping(self):
        """测试科室编码映射"""
        loader = ConsultationLoader()
        assert loader.dept_mapping["D001"] == "心内科"
        assert loader.dept_mapping["D002"] == "呼吸内科"
        assert loader.dept_mapping["D003"] == "消化内科"
        assert loader.dept_mapping["D004"] == "神经内科"
        assert loader.dept_mapping["D005"] == "骨科"
        assert loader.dept_mapping["D006"] == "普外科"

    def test_multiple_records_same_month_same_dept(self, loader_with_temp_file):
        """测试同一科室对在同一月份的多次会诊被正确聚合"""
        raw_data = [
            {"from_dept_code": "D001", "to_dept_code": "D002", "consultation_date": "2025-01-01", "consultation_count": "1"},
            {"from_dept_code": "D001", "to_dept_code": "D002", "consultation_date": "2025-01-15", "consultation_count": "2"},
            {"from_dept_code": "D001", "to_dept_code": "D002", "consultation_date": "2025-01-28", "consultation_count": "3"},
        ]
        normalized = loader_with_temp_file.normalize(raw_data)
        result = loader_with_temp_file._compute_weight(normalized)

        # 应该是1条记录，权重为6
        assert len(result) == 1
        assert result[0]["weight"] == 6

    def test_different_dept_pairs_same_month(self, loader_with_temp_file):
        """测试同一月份不同科室对"""
        raw_data = [
            {"from_dept_code": "D001", "to_dept_code": "D002", "consultation_date": "2025-01-01", "consultation_count": "1"},
            {"from_dept_code": "D003", "to_dept_code": "D004", "consultation_date": "2025-01-15", "consultation_count": "2"},
        ]
        normalized = loader_with_temp_file.normalize(raw_data)
        result = loader_with_temp_file._compute_weight(normalized)

        assert len(result) == 2
        weights = {r["from_dept"] + "->" + r["to_dept"]: r["weight"] for r in result}
        assert weights["心内科->呼吸内科"] == 1
        assert weights["消化内科->神经内科"] == 2


if __name__ == "__main__":
    pytest.main([__file__, "-v"])