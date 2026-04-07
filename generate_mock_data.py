"""
模拟数据生成器脚本
根据配置参数（科室数、时间跨度、缺口场景参数）自动生成符合指定缺口场景的模拟数据

使用方法：
    python generate_mock_data.py --depts 8 --months 12 --output data/sample/
    python generate_mock_data.py --depts 6 --months 6 --gap-scenarios "D001:D002:0.7:2025-07" --output data/sample/
"""
import argparse
import csv
import random
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# 内科系统
INTERNAL_DEPTS = [
    "心内科", "呼吸内科", "消化内科", "神经内科",
    "内分泌科", "肾内科", "血液科", "感染科"
]
# 外科系统
SURGICAL_DEPTS = [
    "普外科", "骨科", "神经外科", "心外科",
    "泌尿外科", "胸外科", "烧伤科", "整形科"
]
# 辅助科室
SUPPORT_DEPTS = [
    "检验科", "影像科", "超声科", "病理科",
    "药剂科", "麻醉科", "手术室", "ICU"
]


def generate_depts(n: int = 8) -> List[str]:
    """
    生成 n 个科室名称

    Args:
        n: 科室数量，默认8个

    Returns:
        科室名称列表
    """
    if n <= 0:
        return []

    all_depts = INTERNAL_DEPTS + SURGICAL_DEPTS + SUPPORT_DEPTS
    random.shuffle(all_depts)

    # 优先选择内科和外科系统科室，确保覆盖
    selected = []
    internal_count = max(2, n // 3)
    surgical_count = max(2, n // 3)
    support_count = n - internal_count - surgical_count

    internal_shuffled = [d for d in INTERNAL_DEPTS]
    random.shuffle(internal_shuffled)
    selected.extend(internal_shuffled[:internal_count])

    surgical_shuffled = [d for d in SURGICAL_DEPTS]
    random.shuffle(surgical_shuffled)
    selected.extend(surgical_shuffled[:surgical_count])

    if support_count > 0:
        support_shuffled = [d for d in SUPPORT_DEPTS]
        random.shuffle(support_shuffled)
        selected.extend(support_shuffled[:support_count])

    return selected[:n]


def generate_dept_codes(depts: List[str]) -> Dict[str, str]:
    """生成科室编码映射"""
    codes = {}
    for i, dept in enumerate(depts):
        codes[dept] = f"D{i+1:03d}"
    return codes


def generate_months(n: int = 12, start_year: int = 2025) -> List[str]:
    """
    生成 n 个月份列表

    Args:
        n: 月份数量
        start_year: 起始年份

    Returns:
        YYYY-MM 格式月份列表
    """
    months = []
    year = start_year
    month = 1
    for _ in range(n):
        months.append(f"{year}-{month:02d}")
        month += 1
        if month > 12:
            month = 1
            year += 1
    return months


def generate_normal_edges(
    depts: List[str],
    months: List[str],
    base_rate: float = 0.3
) -> Dict[Tuple[str, str], Dict]:
    """
    生成正常协作边（带随机波动）

    Args:
        depts: 科室名称列表
        months: 月份列表
        base_rate: 基础协作概率（0-1），默认0.3

    Returns:
        边字典 {(from_dept, to_dept): {month: weight, ...}, ...}
    """
    edges = {}

    for i, from_dept in enumerate(depts):
        for j, to_dept in enumerate(depts):
            if from_dept == to_dept:
                continue

            # 同一系统内（内科或外科）协作概率更高
            from_sys = get_dept_system(from_dept)
            to_sys = get_dept_system(to_dept)
            if from_sys == to_sys:
                rate = base_rate * 1.5  # 同系统概率更高
            else:
                rate = base_rate * 0.7  # 跨系统概率降低

            edge_key = (from_dept, to_dept)
            edges[edge_key] = {}

            for month in months:
                # 随机决定该月是否有协作
                if random.random() < rate:
                    # 基础权重 1-3，带随机波动
                    base_weight = random.randint(1, 3)
                    # 添加月份随机波动（±30%）
                    fluctuation = random.uniform(0.7, 1.3)
                    weight = int(base_weight * fluctuation)
                    edges[edge_key][month] = max(1, weight)
                else:
                    edges[edge_key][month] = 0

    return edges


def get_dept_system(dept: str) -> str:
    """获取科室所属系统"""
    if dept in INTERNAL_DEPTS:
        return "internal"
    elif dept in SURGICAL_DEPTS:
        return "surgical"
    else:
        return "support"


def inject_gap_scenario(
    edges: Dict[Tuple[str, str], Dict],
    dept_a: str,
    dept_b: str,
    gap_pct: float,
    start_month: str
) -> Dict[Tuple[str, str], Dict]:
    """
    在指定月份注入协作量下降场景

    Args:
        edges: 边字典
        dept_a: 科室A
        dept_b: 科室B
        gap_pct: 下降百分比（0-1），如0.7表示下降70%
        start_month: 开始月份（YYYY-MM格式）

    Returns:
        更新后的边字典
    """
    # 尝试两个方向的边
    key_forward = (dept_a, dept_b)
    key_backward = (dept_b, dept_a)

    for key in [key_forward, key_backward]:
        if key in edges:
            for month in edges[key]:
                if month >= start_month:
                    # 下降后的权重
                    original = edges[key][month]
                    if original > 0:
                        new_weight = max(1, int(original * (1 - gap_pct)))
                        edges[key][month] = new_weight

    return edges


def edges_to_consultation_records(
    edges: Dict[Tuple[str, str], Dict],
    depts: List[str],
    codes: Dict[str, str],
    months: List[str]
) -> List[Dict]:
    """将边转换为会诊记录格式"""
    records = []
    for (from_dept, to_dept), month_weights in edges.items():
        for month, weight in month_weights.items():
            if weight > 0:
                # 每月生成1-2条记录（合并权重）
                num_records = min(weight, random.randint(1, 2))
                for _ in range(num_records):
                    day = random.randint(1, 28)
                    records.append({
                        "from_dept_code": codes[from_dept],
                        "to_dept_code": codes[to_dept],
                        "consultation_date": f"{month}-{day:02d}",
                        "consultation_count": 1
                    })
    return records


def edges_to_referral_records(
    edges: Dict[Tuple[str, str], Dict],
    depts: List[str],
    codes: Dict[str, str],
    months: List[str],
    fraction: float = 0.6
) -> List[Dict]:
    """将边转换为转诊记录格式（按比例采样）"""
    records = []
    for (from_dept, to_dept), month_weights in edges.items():
        for month, weight in month_weights.items():
            if weight > 0 and random.random() < fraction:
                day = random.randint(1, 28)
                records.append({
                    "from_dept_code": codes[from_dept],
                    "to_dept_code": codes[to_dept],
                    "referral_date": f"{month}-{day:02d}",
                    "referral_count": 1
                })
    return records


def edges_to_lending_records(
    edges: Dict[Tuple[str, str], Dict],
    depts: List[str],
    codes: Dict[str, str],
    months: List[str],
    fraction: float = 0.4
) -> List[Dict]:
    """将边转换为借药记录格式（按比例采样）"""
    records = []
    for (from_dept, to_dept), month_weights in edges.items():
        for month, weight in month_weights.items():
            # 借药是药物流向 borrowing_dept <- lending_dept
            # 所以 from_dept 是借出方，to_dept 是接收方
            if weight > 0 and random.random() < fraction:
                day = random.randint(1, 28)
                records.append({
                    "lending_dept_code": codes[from_dept],
                    "borrowing_dept_code": codes[to_dept],
                    "lending_date": f"{month}-{day:02d}",
                    "lending_count": 1
                })
    return records


def parse_gap_scenarios(scenarios_str: Optional[str]) -> List[Tuple]:
    """
    解析缺口场景字符串

    Args:
        scenarios_str: 格式 "deptA:deptB:gap_pct:start_month,deptA:deptB:gap_pct:start_month"

    Returns:
        [(dept_a, dept_b, gap_pct, start_month), ...]
    """
    if not scenarios_str:
        return []

    result = []
    for scenario in scenarios_str.split(","):
        parts = scenario.strip().split(":")
        if len(parts) == 4:
            dept_a, dept_b, gap_pct, start_month = parts
            result.append((dept_a, dept_b, float(gap_pct), start_month))
    return result


def write_csv(filepath: Path, records: List[Dict]) -> None:
    """写入CSV文件"""
    if not records:
        return

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(
        description="生成科室协作网络模拟数据",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例：
  python generate_mock_data.py --depts 8 --months 12 --output data/sample/
  python generate_mock_data.py --depts 6 --months 6 --gap-scenarios "D001:D002:0.7:2025-07" --output data/sample/
  python generate_mock_data.py --depts 10 --months 24 --seed 42 --output data/sample/

缺口场景格式：
  deptA:deptB:gap_pct:start_month
  - deptA, deptB: 科室编码（如 D001, D002）
  - gap_pct: 下降百分比（0-1），如 0.7 表示下降 70%%
  - start_month: 开始月份（YYYY-MM格式）
        """
    )
    parser.add_argument(
        "--depts", type=int, default=8,
        help="科室数量（默认8）"
    )
    parser.add_argument(
        "--months", type=int, default=12,
        help="月份数量（默认12）"
    )
    parser.add_argument(
        "--start-year", type=int, default=2025,
        help="起始年份（默认2025）"
    )
    parser.add_argument(
        "--gap-scenarios", type=str, default=None,
        help="缺口场景，格式：deptA:deptB:gap_pct:start_month，多个用逗号分隔"
    )
    parser.add_argument(
        "--base-rate", type=float, default=0.3,
        help="基础协作概率（默认0.3）"
    )
    parser.add_argument(
        "--output", type=str, default="data/sample",
        help="输出目录（默认data/sample）"
    )
    parser.add_argument(
        "--seed", type=int, default=None,
        help="随机种子（可选）"
    )

    args = parser.parse_args()

    if args.seed is not None:
        random.seed(args.seed)

    # 生成科室
    depts = generate_depts(args.depts)
    codes = generate_dept_codes(depts)
    months = generate_months(args.months, args.start_year)

    print(f"生成科室协作网络模拟数据")
    print(f"=" * 50)
    print(f"科室数量: {len(depts)}")
    print(f"科室列表: {', '.join(depts)}")
    print(f"月份范围: {months[0]} ~ {months[-1]}（共{len(months)}个月）")
    print(f"基础协作概率: {args.base_rate}")

    # 解析缺口场景
    gap_scenarios = parse_gap_scenarios(args.gap_scenarios)
    if gap_scenarios:
        print(f"缺口场景: {len(gap_scenarios)}个")
        for dept_a, dept_b, gap_pct, start_month in gap_scenarios:
            print(f"  - {dept_a} → {dept_b}: 下降{int(gap_pct*100)}%, 从{start_month}开始")
    else:
        print("缺口场景: 无（生成正常协作数据）")

    # 生成正常协作边
    print(f"\n生成协作边...")
    edges = generate_normal_edges(depts, months, args.base_rate)

    # 注入缺口场景
    if gap_scenarios:
        print(f"注入缺口场景...")
        for dept_a, dept_b, gap_pct, start_month in gap_scenarios:
            edges = inject_gap_scenario(edges, dept_a, dept_b, gap_pct, start_month)

    # 转换为各种记录
    print(f"生成会诊记录...")
    consultation_records = edges_to_consultation_records(edges, depts, codes, months)

    print(f"生成转诊记录...")
    referral_records = edges_to_referral_records(edges, depts, codes, months)

    print(f"生成借药记录...")
    lending_records = edges_to_lending_records(edges, depts, codes, months)

    # 写入文件
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n写入文件...")
    write_csv(output_dir / "consultation_records.csv", consultation_records)
    print(f"  会诊记录: {len(consultation_records)} 条 → {output_dir / 'consultation_records.csv'}")

    write_csv(output_dir / "referral_records.csv", referral_records)
    print(f"  转诊记录: {len(referral_records)} 条 → {output_dir / 'referral_records.csv'}")

    write_csv(output_dir / "lending_records.csv", lending_records)
    print(f"  借药记录: {len(lending_records)} 条 → {output_dir / 'lending_records.csv'}")

    # 统计摘要
    print(f"\n数据统计摘要")
    print(f"=" * 50)

    # 科室编码映射（反向）
    dept_by_code = {v: k for k, v in codes.items()}

    # 计算每个科室的协作总量
    dept_collaboration = {d: 0 for d in depts}
    for (from_dept, to_dept), month_weights in edges.items():
        for month, weight in month_weights.items():
            if weight > 0:
                dept_collaboration[from_dept] += weight
                dept_collaboration[to_dept] += weight

    print("科室协作量（按总量排序）:")
    sorted_depts = sorted(dept_collaboration.items(), key=lambda x: x[1], reverse=True)
    for dept, count in sorted_depts:
        print(f"  {codes[dept]}: {dept} - {count} 次")

    print(f"\n数据生成完成！")


if __name__ == "__main__":
    main()