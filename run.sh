#!/bin/bash
# 科室协作网络缺口检测系统 - 协调脚本
# 用法: ./run.sh [命令]
# 命令: analyze (默认) - 运行Python分析
#       web - 启动 Web 服务器
#       report - 生成 CLI 报告
#       all - 运行完整流程 (分析 + 报告)

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 项目根目录
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_ROOT"

echo -e "${GREEN}=== 科室协作网络缺口检测系统 ===${NC}"

# 检查 Python 环境
check_python() {
    if ! command -v python &> /dev/null; then
        echo -e "${RED}错误: 未找到 Python${NC}"
        exit 1
    fi
    echo -e "${GREEN}✓ Python 环境检查通过${NC}"
}

# 检查 Node.js 环境
check_node() {
    if ! command -v node &> /dev/null; then
        echo -e "${RED}错误: 未找到 Node.js${NC}"
        exit 1
    fi
    echo -e "${GREEN}✓ Node.js 环境检查通过${NC}"
}

# 安装 Python 依赖
install_python_deps() {
    echo -e "${YELLOW}安装 Python 依赖...${NC}"
    if [ -f "$PROJECT_ROOT/requirements.txt" ]; then
        pip install -r "$PROJECT_ROOT/requirements.txt" -q
        echo -e "${GREEN}✓ Python 依赖安装完成${NC}"
    else
        echo -e "${RED}错误: requirements.txt 不存在${NC}"
        exit 1
    fi
}

# 安装 Node.js 依赖
install_node_deps() {
    echo -e "${YELLOW}安装 Node.js 依赖...${NC}"
    if [ -f "$PROJECT_ROOT/web/package.json" ]; then
        cd "$PROJECT_ROOT/web"
        npm install --silent
        cd "$PROJECT_ROOT"
        echo -e "${GREEN}✓ Node.js 依赖安装完成${NC}"
    else
        echo -e "${RED}错误: package.json 不存在${NC}"
        exit 1
    fi
}

# 运行 Python 分析
run_analyze() {
    echo -e "${YELLOW}运行 Python 分析...${NC}"
    python -m src --data-dir data/sample --output output/
    echo -e "${GREEN}✓ 分析完成${NC}"
}

# 启动 Web 服务器
run_web() {
    echo -e "${YELLOW}启动 Web 服务器...${NC}"
    echo -e "${YELLOW}访问 http://localhost:3000${NC}"
    cd "$PROJECT_ROOT/web"
    npx ts-node src/server.ts
}

# 生成 CLI 报告
run_report() {
    echo -e "${YELLOW}生成 CLI 报告...${NC}"
    cd "$PROJECT_ROOT/web"
    npx ts-node src/cli_report.ts report --output ../output/cli_report.md
    cd "$PROJECT_ROOT"
    echo -e "${GREEN}✓ 报告已生成: output/cli_report.md${NC}"
}

# 显示帮助
show_help() {
    echo "用法: ./run.sh [命令]"
    echo ""
    echo "命令:"
    echo "  analyze   运行 Python 分析 (默认)"
    echo "  web       启动 Web 服务器"
    echo "  report    生成 CLI 报告"
    echo "  all       运行完整流程 (分析 + 报告)"
    echo "  install   安装所有依赖"
    echo "  help      显示帮助信息"
    echo ""
    echo "示例:"
    echo "  ./run.sh install    # 安装所有依赖"
    echo "  ./run.sh all        # 运行完整流程"
    echo "  ./run.sh analyze    # 仅运行分析"
}

# 主逻辑
COMMAND=${1:-analyze}

case "$COMMAND" in
    install)
        check_python
        install_python_deps
        check_node
        install_node_deps
        ;;
    analyze)
        check_python
        run_analyze
        ;;
    web)
        check_node
        run_web
        ;;
    report)
        check_node
        # 确保先运行分析
        check_python
        if [ ! -f "$PROJECT_ROOT/output/analysis_result.json" ]; then
            echo -e "${YELLOW}分析结果不存在，先运行分析...${NC}"
            run_analyze
        fi
        run_report
        ;;
    all)
        check_python
        install_python_deps
        run_analyze
        check_node
        install_node_deps
        run_report
        echo -e "${GREEN}=== 完整流程完成 ===${NC}"
        echo -e "${YELLOW}启动 Web 服务器查看可视化: ./run.sh web${NC}"
        ;;
    help|--help|-h)
        show_help
        ;;
    *)
        echo -e "${RED}未知命令: $COMMAND${NC}"
        show_help
        exit 1
        ;;
esac