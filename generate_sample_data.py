"""
生成示例数据脚本
生成符合数据加载器格式的模拟数据
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

# 科室列表
DEPT_CODES = ["D001", "D002", "D003", "D004", "D005", "D006"]
DEPT_NAMES = {
    "D001": "心内科",
    "D002": "呼吸内科",
    "D003": "消化内科",
    "D004": "神经内科",
    "D005": "骨科",
    "D006": "普外科",
}

# 时间范围：2025-01 到 2025-12（12个月）
MONTHS = ["2025-01", "2025-02", "2025-03", "2025-04", "2025-05", "2025-06",
          "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12"]

random.seed(42)

def generate_date_in_month(year_month: str) -> str:
    """生成该月份内的一天日期"""
    year, month = year_month.split("-")
    days_in_month = {
        "01": 31, "02": 28, "03": 31, "04": 30, "05": 31, "06": 30,
        "07": 31, "08": 31, "09": 30, "10": 31, "11": 30, "12": 31
    }
    day = random.randint(1, days_in_month[month])
    return f"{year_month}-{day:02d}"

def generate_consultation_records(target_count=100):
    """
    生成会诊记录
    目标100条，覆盖12个月
    设计gap场景：D001（心内科）在8月后会诊量断崖式下降
    """
    records = []

    # 7月之前：D001参与次数正常（每月6-10次）
    # 8月起：D001参与次数大幅下降（每月1-2次）
    for month in MONTHS:
        if month < "2025-08":
            # 正常期间：D001每月参与6-10次
            d001_count = random.randint(6, 10)
        else:
            # 断崖期间：D001每月仅1-2次
            d001_count = random.randint(1, 2)

        # 每月总共约8-10条记录
        monthly_total = random.randint(8, 10)

        # 生成该月的记录
        used_pairs = set()

        # 先确保 D001 有足够的记录（如果当月还在正常期）
        if d001_count > 0:
            for _ in range(d001_count):
                # 选择与D001配对的科室（排除D001自身）
                other_depts = [d for d in DEPT_CODES if d != "D001"]
                to_dept = random.choice(other_depts)
                pair = ("D001", to_dept)
                if pair in used_pairs and random.random() > 0.3:
                    # 30%概率允许重复（同一科室对同一天多次会诊）
                    pass
                else:
                    used_pairs.add(pair)

                date = generate_date_in_month(month)
                count = random.randint(1, 3)
                records.append({
                    "from_dept_code": "D001",
                    "to_dept_code": to_dept,
                    "consultation_date": date,
                    "consultation_count": count
                })

        # 生成其余记录（非D001的科室对）
        remaining = monthly_total - len([r for r in records if r["consultation_date"].startswith(month)])

        # 重新计算，因为前面的循环可能没有精确控制数量
        current_month_records = len([r for r in records if r["consultation_date"].startswith(month)])

        while current_month_records < monthly_total:
            from_dept = random.choice(DEPT_CODES)
            to_dept = random.choice([d for d in DEPT_CODES if d != from_dept])
            pair = (from_dept, to_dept)

            date = generate_date_in_month(month)
            count = random.randint(1, 3)

            records.append({
                "from_dept_code": from_dept,
                "to_dept_code": to_dept,
                "consultation_date": date,
                "consultation_count": count
            })
            current_month_records += 1

    # 截取或补充到目标数量
    while len(records) < target_count:
        month = random.choice(MONTHS)
        from_dept = random.choice(DEPT_CODES)
        to_dept = random.choice([d for d in DEPT_CODES if d != from_dept])
        date = generate_date_in_month(month)
        count = random.randint(1, 3)
        records.append({
            "from_dept_code": from_dept,
            "to_dept_code": to_dept,
            "consultation_date": date,
            "consultation_count": count
        })

    return records[:target_count]

def generate_referral_records(target_count=60):
    """
    生成转诊记录
    目标60条，覆盖12个月
    """
    records = []

    for month in MONTHS:
        # 每月约5条记录
        monthly_count = random.randint(4, 6)

        for _ in range(monthly_count):
            from_dept = random.choice(DEPT_CODES)
            to_dept = random.choice([d for d in DEPT_CODES if d != from_dept])
            date = generate_date_in_month(month)
            count = random.randint(1, 3)

            records.append({
                "from_dept_code": from_dept,
                "to_dept_code": to_dept,
                "referral_date": date,
                "referral_count": count
            })

    # 补充到目标数量
    while len(records) < target_count:
        month = random.choice(MONTHS)
        from_dept = random.choice(DEPT_CODES)
        to_dept = random.choice([d for d in DEPT_CODES if d != from_dept])
        date = generate_date_in_month(month)
        count = random.randint(1, 3)
        records.append({
            "from_dept_code": from_dept,
            "to_dept_code": to_dept,
            "referral_date": date,
            "referral_count": count
        })

    return records[:target_count]

def generate_lending_records(target_count=40):
    """
    生成借药记录
    目标40条，覆盖12个月
    """
    records = []

    for month in MONTHS:
        # 每月约3-4条记录
        monthly_count = random.randint(3, 4)

        for _ in range(monthly_count):
            lending_dept = random.choice(DEPT_CODES)
            borrowing_dept = random.choice([d for d in DEPT_CODES if d != lending_dept])
            date = generate_date_in_month(month)
            count = random.randint(1, 3)

            records.append({
                "lending_dept_code": lending_dept,
                "borrowing_dept_code": borrowing_dept,
                "lending_date": date,
                "lending_count": count
            })

    # 补充到目标数量
    while len(records) < target_count:
        month = random.choice(MONTHS)
        lending_dept = random.choice(DEPT_CODES)
        borrowing_dept = random.choice([d for d in DEPT_CODES if d != lending_dept])
        date = generate_date_in_month(month)
        count = random.randint(1, 3)
        records.append({
            "lending_dept_code": lending_dept,
            "borrowing_dept_code": borrowing_dept,
            "lending_date": date,
            "lending_count": count
        })

    return records[:target_count]

def write_csv(filepath, records):
    """写入CSV文件"""
    if not records:
        return

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)

def main():
    base_dir = Path(__file__).parent
    output_dir = base_dir / "data" / "sample"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("生成会诊记录...")
    consultation_records = generate_consultation_records(100)
    write_csv(output_dir / "consultation_records.csv", consultation_records)
    print(f"  生成 {len(consultation_records)} 条会诊记录")

    print("生成转诊记录...")
    referral_records = generate_referral_records(60)
    write_csv(output_dir / "referral_records.csv", referral_records)
    print(f"  生成 {len(referral_records)} 条转诊记录")

    print("生成借药记录...")
    lending_records = generate_lending_records(40)
    write_csv(output_dir / "lending_records.csv", lending_records)
    print(f"  生成 {len(lending_records)} 条借药记录")

    # 验证数据一致性
    print("\n验证数据一致性...")
    all_depts = set(DEPT_CODES)

    # 检查会诊记录中的科室
    consult_depts = set()
    for r in consultation_records:
        consult_depts.add(r["from_dept_code"])
        consult_depts.add(r["to_dept_code"])

    # 检查转诊记录中的科室
    referral_depts = set()
    for r in referral_records:
        referral_depts.add(r["from_dept_code"])
        referral_depts.add(r["to_dept_code"])

    # 检查借药记录中的科室
    lending_depts = set()
    for r in lending_records:
        lending_depts.add(r["lending_dept_code"])
        lending_depts.add(r["borrowing_dept_code"])

    print(f"  会诊记录涉及科室: {sorted(consult_depts)}")
    print(f"  转诊记录涉及科室: {sorted(referral_depts)}")
    print(f"  借药记录涉及科室: {sorted(lending_depts)}")

    # 检查时间跨度
    consult_months = set(r["consultation_date"][:7] for r in consultation_records)
    referral_months = set(r["referral_date"][:7] for r in referral_records)
    lending_months = set(r["lending_date"][:7] for r in lending_records)

    print(f"  会诊记录月份范围: {sorted(consult_months)}")
    print(f"  转诊记录月份范围: {sorted(referral_months)}")
    print(f"  借药记录月份范围: {sorted(lending_months)}")

    # 统计D001（心内科）的会诊量变化（验证断崖场景）
    print("\n验证断崖场景（D001会诊量变化）:")
    d001_monthly = {}
    for r in consultation_records:
        if r["from_dept_code"] == "D001":
            month = r["consultation_date"][:7]
            d001_monthly[month] = d001_monthly.get(month, 0) + r["consultation_count"]

    for month in sorted(d001_monthly.keys()):
        print(f"  {month}: {d001_monthly[month]} 次")

    print("\n数据生成完成！")

if __name__ == "__main__":
    main()