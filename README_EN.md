# Department Collaboration Network Gap Detection System

Extracts consultation/referral/medication lending records from HIS, constructs a weighted inter-department collaboration graph, uses Louvain community detection to identify collaboration clusters, and discovers high-risk gap department pairs with "connection cliff", outputting CLI reports and web relationship graphs.

## Core Features

- **Data Adapter Layer**: Loads consultation, referral, and medication lending records from CSV files, field standardization and merging
- **Graph Analysis Engine**: NetworkX-based weighted directed graph construction, Louvain community detection, baseline comparison and gap identification
- **CLI Tool**: Command-line analysis report generation
- **Web Visualization**: D3.js force-directed graph + Dashboard display

## Technical Architecture

This project contains **three core modules**:

1. **Python Data Adapter Layer** (`src/data/`): Extracts consultation/referral/medication lending records from HIS, field standardization and merging
2. **Python Graph Analysis Engine** (`src/graph/`): NetworkX-based weighted directed graph construction, Louvain community detection, baseline comparison and gap identification
3. **TypeScript/Node.js CLI + Web** (`web/`): Command-line analysis report generation, D3.js force-directed graph + Dashboard display

```
dept-collab-network-detector/
├── src/                        # Python core modules
│   ├── data/                   # Data adapter layer (loaders)
│   │   ├── consultation_loader.py  # Consultation record loader
│   │   ├── referral_loader.py      # Referral record loader
│   │   ├── lending_loader.py       # Medication lending record loader
│   │   └── unified_loader.py       # Unified data loader
│   ├── graph/                  # Graph analysis engine
│   │   ├── graph_builder.py        # Graph builder
│   │   ├── community_detector.py   # Louvain community detection
│   │   ├── baseline_computer.py    # Baseline calculator
│   │   ├── gap_detector.py         # Gap detector
│   │   └── result_exporter.py      # Result exporter
│   ├── cli.py                  # Python CLI entry point
│   └── analyzer.py             # Main analysis engine
├── web/                        # Node.js/TypeScript Web module
│   ├── src/
│   │   ├── server.ts          # Express Web API
│   │   ├── cli_report.ts      # CLI report generator
│   │   └── types/              # Type definitions
│   └── public/
│       └── index.html          # D3.js visualization page
├── data/sample/                # Sample data
└── output/                     # Analysis result output
```

## Example Screenshots

### Web Force-Directed Graph

After running `./run.sh web`, accessing http://localhost:3000 in the browser displays:

- **Nodes**: Each department is a node, node size scales with connection count (degree), node color is colored by community ID
- **Edges**: Normal collaborations are gray edges, gap edges (gap_score < -threshold) are highlighted in red, edge thickness is proportional to collaboration weight
- **Interaction**: Mouse hover shows department name, connection count, gap score; click node to show detail panel (adjacent node list + mini line chart of last 6 months trend)
- **Community Filter**: Click bottom legend to filter and display nodes of specified community

### CLI Text Report

Output from running `npx ts-node src/cli_report.ts report`:

```
========== Department Collaboration Network Gap Detection Report ==========

【Network Overview】
Nodes (Departments): 8
Edges (Collaboration Relations): 24
Communities: 3

【TOP 5 Collaboration Gaps】
1. Endocrinology → Nephrology: Gap rate -65%, current collaboration 2 times/month, baseline 6 times/month
2. Cardiology → CCU: Gap rate -58%, current collaboration 3 times/month, baseline 7 times/month
...

【Community Structure】
Community 1: Cardiology, CCU, Cardiac Surgery (Cardiovascular Cluster)
Community 2: Endocrinology, Nephrology, Hematology (Metabolic-Nephrology Cluster)
Community 3: Gastroenterology, Respiratory Medicine, Infectious Disease (Internal Medicine Comprehensive Cluster)
```

### CLI Markdown Report

`output/cli_report.md` contains a complete Markdown format report, suitable for sharing and archiving.

### CLI JSON Report

Using the `--json` option outputs JSON format report for program processing:

```bash
cd web && npx ts-node src/cli_report.ts report --json
```

---

## CLI User Guide

### Command Overview

```bash
# Enter web directory
cd web

# Install dependencies
npm install

# Generate analysis report
npx ts-node src/cli_report.ts report [options]

# Start Web server
npx ts-node src/cli_report.ts serve [options]
```

### report Command

Generate analysis report (ASCII terminal output + Markdown file).

```bash
npx ts-node src/cli_report.ts report [options]
```

**Options:**

| Option | Description | Default |
|--------|-------------|---------|
| `-o, --output <path>` | Report output directory | `../output` |
| `-j, --json` | Output JSON format report | `false` |

**Examples:**

```bash
# Generate Markdown report (default)
npx ts-node src/cli_report.ts report

# Specify output directory
npx ts-node src/cli_report.ts report --output ./reports

# Output JSON format report
npx ts-node src/cli_report.ts report --json

# Specify multiple options at once
npx ts-node src/cli_report.ts report --output ./reports --json
```

### serve Command

Start the Web server.

```bash
npx ts-node src/cli_report.ts serve [options]
```

**Options:**

| Option | Description | Default |
|--------|-------------|---------|
| `-p, --port <port>` | Server port | `3000` |

**Examples:**

```bash
# Start with default port
npx ts-node src/cli_report.ts serve

# Specify port
npx ts-node src/cli_report.ts serve --port 8080
```

### --help

```bash
# View full help
npx ts-node src/cli_report.ts --help

# View report command help
npx ts-node src/cli_report.ts report --help

# View serve command help
npx ts-node src/cli_report.ts serve --help
```

---

## Quick Start

### Install Dependencies

```bash
# Python dependencies
cd dept-collab-network-detector
pip install -r src/requirements.txt

# Node.js dependencies
cd web && npm install
```

### Run Analysis

```bash
# Python analysis (generate gap detection results)
python -m src --data-dir data/sample --output output/
```

### View Results

```bash
# Method 1: Web visualization (recommended)
cd web && npx ts-node src/server.ts
# Access http://localhost:3000 in browser

# Method 2: CLI report
cd web && npx ts-node src/cli_report.ts report --output ../output/cli_report.md
```

### One-Click Start (Recommended)

Using the协调 script `run.sh` to run the complete workflow with one command:

```bash
./run.sh install   # Install all dependencies
./run.sh all      # Run complete workflow (analysis + report + Web)
./run.sh web      # Start Web server only
./run.sh report   # Generate CLI report only
```

## Directory Description

- `src/data/`: Python data adapter layer
- `src/graph/`: Python graph analysis engine
- `web/`: Node.js/TypeScript Web visualization
- `data/sample/`: Sample data (consultation, referral, medication lending records)
- `output/`: Analysis result output directory

## Configuration

The project provides two configuration file approaches:

### 1. .env File (Environment Variables)

Copy `.env.example` to `.env` and modify:

```bash
cp .env.example .env
```

Main configuration items:

| Config | Description | Default |
|--------|-------------|---------|
| `DATA_DIR` | Data directory | `data/sample` |
| `OUTPUT_DIR` | Output directory | `output/` |
| `GAP_THRESHOLD` | Gap detection threshold (decline percentage) | `0.3` |
| `BASELINE_MONTHS` | Baseline window months | `3` |
| `WEB_PORT` | Web server port | `3000` |

### 2. config.yaml (Shared Configuration)

`config.yaml` is shared by Python and Node.js, covering data paths, analysis parameters, Web service configuration, etc.

After modification, no need to reinstall dependencies; the analysis tool will automatically read the latest configuration.

### 3. Reading Configuration in Python Code

```python
import os
from pathlib import Path

# Read from environment variables with defaults
data_dir = os.getenv('DATA_DIR', 'data/sample')
output_dir = os.getenv('OUTPUT_DIR', 'output/')
gap_threshold = float(os.getenv('GAP_THRESHOLD', '0.3'))
```

## Dependencies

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

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
