# 科室协作网络缺口检测系统

从 HIS 提取会诊/转诊/借药记录，构建科室间协作加权图，用 Louvain 社区检测识别协作集群，并发现「连接数断崖」的高风险缺口科室对，输出 CLI 报告和 Web 关系图谱。

## 核心功能

- **数据适配层**：从 CSV 文件加载会诊、转诊、借药记录，字段标准化与合并
- **图分析引擎**：基于 NetworkX 的加权有向图构建、Louvain 社区检测、基线对比与缺口识别
- **CLI 工具**：命令行分析报告生成
- **Web 可视化**：D3.js 力导向图 + Dashboard 展示

## 技术架构

本项目包含 **三个核心模块**：

1. **Python 数据适配层**（`src/data/`）：从 HIS 提取会诊/转诊/借药记录，字段标准化与合并
2. **Python 图分析引擎**（`src/graph/`）：基于 NetworkX 的加权有向图构建、Louvain 社区检测、基线对比与缺口识别
3. **TypeScript/Node.js CLI + Web**（`web/`）：命令行分析报告生成、D3.js 力导向图 + Dashboard 展示

```
dept-collab-network-detector/
├── src/                        # Python 核心模块
│   ├── data/                   # 数据适配层（加载器）
│   │   ├── consultation_loader.py  # 会诊记录加载器
│   │   ├── referral_loader.py      # 转诊记录加载器
│   │   ├── lending_loader.py       # 借药记录加载器
│   │   └── unified_loader.py       # 统一数据加载器
│   ├── graph/                  # 图分析引擎
│   │   ├── graph_builder.py        # 图构建器
│   │   ├── community_detector.py   # Louvain 社区检测
│   │   ├── baseline_computer.py    # 基线计算器
│   │   ├── gap_detector.py         # 缺口检测器
│   │   └── result_exporter.py      # 结果导出器
│   ├── cli.py                  # Python CLI 入口
│   └── analyzer.py             # 主分析引擎
├── web/                        # Node.js/TypeScript Web 模块
│   ├── src/
│   │   ├── server.ts          # Express Web API
│   │   ├── cli_report.ts      # CLI 报告生成器
│   │   └── types/              # 类型定义
│   └── public/
│       └── index.html          # D3.js 可视化页面
├── data/sample/                # 示例数据
└── output/                     # 分析结果输出
```

## 示例截图说明

### Web 力导向图

运行 `./run.sh web` 后，浏览器访问 http://localhost:3000 显示：

- **节点**：每个科室为一个节点，节点大小按连接数（度数）缩放，节点颜色按社区 ID 着色
- **边**：正常协作为灰色边，缺口边（gap_score < -阈值）为红色高亮，边的粗细与协作权重成正比
- **交互**：鼠标悬停显示科室名称、连接数、缺口分数；点击节点显示详情面板（邻接节点列表 + 近6个月趋势迷你折线图）
- **社区筛选**：点击底部图例可筛选显示指定社区的节点

### CLI 文本报告

运行 `npx ts-node src/cli_report.ts report` 输出的 ASCII 格式报告：

```
========== 科室协作网络缺口检测报告 ==========

【网络概况】
节点数（科室）：8
边数（协作关系）：24
社区数：3

【TOP 5 协作缺口】
1. 内分泌科 → 肾内科：缺口率 -65%，当前协作 2 次/月，基线 6 次/月
2. 心内科 → CCU：缺口率 -58%，当前协作 3 次/月，基线 7 次/月
...

【社区结构】
社区 1：心内科, CCU, 心外科（心血管集群）
社区 2：内分泌科, 肾内科, 血液科（代谢肾病集群）
社区 3：消化内科, 呼吸内科, 感染科（内科综合集群）
```

### CLI Markdown 报告

`output/cli_report.md` 包含完整的 Markdown 格式报告，适合分享和存档。

### CLI JSON 报告

使用 `--json` 选项可输出 JSON 格式的报告，便于程序处理：

```bash
cd web && npx ts-node src/cli_report.ts report --json
```

---

## CLI 使用指南

### 命令概览

```bash
# 进入 web 目录
cd web

# 安装依赖
npm install

# 生成分析报告
npx ts-node src/cli_report.ts report [options]

# 启动 Web 服务器
npx ts-node src/cli_report.ts serve [options]
```

### report 命令

生成分析报告（ASCII 终端输出 + Markdown 文件）。

```bash
npx ts-node src/cli_report.ts report [options]
```

**选项：**

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `-o, --output <path>` | 报告输出目录 | `../output` |
| `-j, --json` | 输出 JSON 格式的报告 | `false` |

**示例：**

```bash
# 生成 Markdown 报告（默认）
npx ts-node src/cli_report.ts report

# 指定输出目录
npx ts-node src/cli_report.ts report --output ./reports

# 输出 JSON 格式报告
npx ts-node src/cli_report.ts report --json

# 同时指定多个选项
npx ts-node src/cli_report.ts report --output ./reports --json
```

### serve 命令

启动 Web 服务器。

```bash
npx ts-node src/cli_report.ts serve [options]
```

**选项：**

| 选项 | 说明 | 默认值 |
|------|------|--------|
| `-p, --port <port>` | 服务器端口 | `3000` |

**示例：**

```bash
# 使用默认端口启动
npx ts-node src/cli_report.ts serve

# 指定端口
npx ts-node src/cli_report.ts serve --port 8080
```

### --help 帮助信息

```bash
# 查看完整帮助
npx ts-node src/cli_report.ts --help

# 查看 report 命令帮助
npx ts-node src/cli_report.ts report --help

# 查看 serve 命令帮助
npx ts-node src/cli_report.ts serve --help
```

---

## 快速开始

### 安装依赖

```bash
# Python 依赖
cd dept-collab-network-detector
pip install -r src/requirements.txt

# Node.js 依赖
cd web && npm install
```

### 运行分析

```bash
# Python 分析（生成缺口检测结果）
python -m src --data-dir data/sample --output output/
```

### 查看结果

```bash
# 方式一：Web 可视化（推荐）
cd web && npx ts-node src/server.ts
# 浏览器访问 http://localhost:3000

# 方式二：CLI 报告
cd web && npx ts-node src/cli_report.ts report --output ../output/cli_report.md
```

### 一键启动（推荐）

使用协调脚本 `run.sh` 可一键运行完整流程：

```bash
./run.sh install   # 安装所有依赖
./run.sh all      # 运行完整流程（分析 + 报告 + Web）
./run.sh web      # 仅启动 Web 服务器
./run.sh report   # 仅生成 CLI 报告
```

## 目录说明

- `src/data/`：Python 数据适配层
- `src/graph/`：Python 图分析引擎
- `web/`：Node.js/TypeScript Web 可视化
- `data/sample/`：示例数据（会诊、转诊、借药记录）
- `output/`：分析结果输出目录

## 配置说明

项目提供两种配置文件方式：

### 1. .env 文件（环境变量）

复制 `.env.example` 为 `.env` 并修改：

```bash
cp .env.example .env
```

主要配置项：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `DATA_DIR` | 数据目录 | `data/sample` |
| `OUTPUT_DIR` | 输出目录 | `output/` |
| `GAP_THRESHOLD` | 缺口检测阈值（下降百分比） | `0.3` |
| `BASELINE_MONTHS` | 基线窗口月数 | `3` |
| `WEB_PORT` | Web 服务器端口 | `3000` |

### 2. config.yaml（共享配置）

`config.yaml` 供 Python 和 Node.js 共用，涵盖数据路径、分析参数、Web 服务配置等。

修改后无需重新安装依赖，分析工具会自动读取最新配置。

### 3. Python 代码中读取配置

```python
import os
from pathlib import Path

# 从环境变量读取，带默认值
data_dir = os.getenv('DATA_DIR', 'data/sample')
output_dir = os.getenv('OUTPUT_DIR', 'output/')
gap_threshold = float(os.getenv('GAP_THRESHOLD', '0.3'))
```

## 依赖

### Python

- networkx
- python-louvain (cdlib)
- pandas
- numpy

### Node.js

- express
- cors
- d3
- typescript

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
