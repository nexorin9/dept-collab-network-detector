"""科室协作网络缺口检测系统 - CLI 入口

用法:
    python -m src --data-dir data/sample --output output/ --threshold 0.3 --baseline-months 3
    python -m src run --data-dir data/sample --output output/
    python -m src analyze --data-dir data/sample --output output/
"""
import argparse
import sys
from pathlib import Path
from typing import Optional

from .graph.analyzer import DeptCollabAnalyzer
from .graph.config import GraphAnalyzerConfig


def create_parser() -> argparse.ArgumentParser:
    """创建命令行参数解析器"""
    parser = argparse.ArgumentParser(
        prog="dept-collab-network-detector",
        description="科室协作网络缺口检测系统 - 从HIS提取会诊/转诊/借药记录，构建科室间协作加权图，"
                   "用Louvain社区检测识别协作集群，并发现「连接数断崖」的高风险缺口科室对。",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s --data-dir data/sample --output output/
  %(prog)s analyze --data-dir data/sample --output output/ --threshold 0.3
  %(prog)s run --data-dir data/sample --output output/ --baseline-months 6
        """
    )

    # 通用参数
    parser.add_argument(
        "--data-dir",
        type=str,
        default="data/sample",
        help="数据目录路径（默认: data/sample）"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="output",
        help="输出目录路径（默认: output）"
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.3,
        help="缺口检测阈值，下降百分比（默认: 0.3，即下降30%%触发告警）"
    )
    parser.add_argument(
        "--baseline-months",
        type=int,
        default=3,
        help="基线计算窗口月数（默认: 3）"
    )
    parser.add_argument(
        "--resolution",
        type=float,
        default=1.0,
        help="Louvain社区检测的resolution参数（默认: 1.0）"
    )
    parser.add_argument(
        "--no-export",
        action="store_true",
        help="不导出结果文件，仅返回分析结果"
    )

    # 子命令
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # run 子命令
    run_parser = subparsers.add_parser(
        "run",
        help="运行完整分析流程"
    )

    # analyze 子命令（run 的别名）
    analyze_parser = subparsers.add_parser(
        "analyze",
        help="运行分析（run的别名）"
    )

    # version
    parser.add_argument(
        "--version",
        action="version",
        version="%(prog)s 1.0.0"
    )

    return parser


def print_summary(summary: dict, gap_summary: dict) -> None:
    """在终端打印分析摘要"""
    print("\n" + "=" * 50)
    print("          科室协作网络缺口检测 - 分析报告")
    print("=" * 50)

    print("\n【基础统计】")
    print(f"  分析月份:        {summary.get('analysis_month', 'N/A')}")
    print(f"  基线月份:        {', '.join(summary.get('baseline_months', []) or ['N/A'])}")
    print(f"  科室数（节点）:  {summary.get('node_count', 0)}")
    print(f"  协作关系（边）:  {summary.get('edge_count', 0)}")
    print(f"  社区数:          {summary.get('community_count', 0)}")
    print(f"  网络密度:        {summary.get('graph_density', 0.0):.6f}")
    print(f"  模块度:          {summary.get('modularity', 0.0):.4f}")
    print(f"  总权重:          {summary.get('total_weight', 0.0):.2f}")
    print(f"  平均权重:        {summary.get('avg_weight', 0.0):.4f}")
    print(f"  孤立节点:        {summary.get('isolated_nodes', 0)}")

    print("\n【缺口检测】")
    print(f"  检测到缺口数:    {gap_summary.get('total_gaps', 0)}")
    print(f"  新增连接数:      {gap_summary.get('total_new', 0)}")
    print(f"  平均缺口分数:    {gap_summary.get('avg_gap_score', 0.0):.4f}")
    print(f"  最严重缺口分数:  {gap_summary.get('max_gap_score', 0.0):.4f}")
    print(f"  完全断联边数:    {gap_summary.get('complete_disconnects', 0)}")

    print("\n【TOP 10 最严重缺口】")
    print("-" * 50)
    print(f"{'科室 A':<15} -> {'科室 B':<15} {'缺口分数':>10} {'下降比例':>10} {'当前值':>10} {'基线值':>10}")
    print("-" * 50)


def print_top_gaps(analyzer: DeptCollabAnalyzer, n: int = 10) -> None:
    """打印 TOP N 缺口"""
    gaps = analyzer.get_top_gaps(n)
    if not gaps:
        print("  （未检测到显著缺口）")
        return

    for gap in gaps:
        dept_a = gap.get('dept_a', 'N/A')[:14]
        dept_b = gap.get('dept_b', 'N/A')[:14]
        gap_score = gap.get('gap_score', 0.0)
        drop_pct = gap.get('drop_pct', 0.0)
        current = gap.get('current_weight', 0.0)
        baseline = gap.get('baseline_weight', 0.0)
        print(f"{dept_a:<15} -> {dept_b:<15} {gap_score:>10.4f} {drop_pct:>9.1%} {current:>10.2f} {baseline:>10.2f}")


def run_cli(
    data_dir: Optional[str] = None,
    output: Optional[str] = None,
    threshold: float = 0.3,
    baseline_months: int = 3,
    resolution: float = 1.0,
    no_export: bool = False,
) -> int:
    """
    运行 CLI 分析

    Returns:
        0: 成功
        1: 失败
    """
    try:
        # 构建配置
        config = GraphAnalyzerConfig(
            gap_threshold_pct=threshold,
            baseline_window_months=baseline_months,
            louvain_resolution=resolution,
        )

        # 创建分析器
        analyzer = DeptCollabAnalyzer(
            config=config,
            data_dir=Path(data_dir) if data_dir else None,
            output_dir=Path(output) if output else None,
        )

        # 运行分析
        print(f"正在分析数据目录: {data_dir or 'data/sample'} ...")
        result = analyzer.run_analysis(
            data_dir=Path(data_dir) if data_dir else None,
            output_dir=Path(output) if output else None,
            export=not no_export,
        )

        # 打印摘要
        summary = analyzer.get_summary()
        gap_summary = analyzer.get_gap_summary()

        print_summary(summary, gap_summary)
        print_top_gaps(analyzer, 10)

        print("\n" + "=" * 50)
        if not no_export:
            print(f"结果已导出到: {output or 'output'}/")
        print("=" * 50)

        return 0

    except ValueError as e:
        print(f"\n错误: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"\n未知错误: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        return 1


def main(args: Optional[list] = None) -> int:
    """CLI 主入口"""
    parser = create_parser()
    parsed = parser.parse_args(args)

    # 如果没有子命令，直接运行分析
    if not parsed.command:
        return run_cli(
            data_dir=parsed.data_dir,
            output=parsed.output,
            threshold=parsed.threshold,
            baseline_months=parsed.baseline_months,
            resolution=parsed.resolution,
            no_export=parsed.no_export,
        )

    # 处理子命令
    if parsed.command in ("run", "analyze"):
        return run_cli(
            data_dir=parsed.data_dir,
            output=parsed.output,
            threshold=parsed.threshold,
            baseline_months=parsed.baseline_months,
            resolution=parsed.resolution,
            no_export=parsed.no_export,
        )

    return 0


if __name__ == "__main__":
    sys.exit(main())