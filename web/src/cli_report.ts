/**
 * 科室协作网络缺口检测系统 - CLI 报告生成器
 *
 * 提供以下命令:
 *   report  - 生成分析报告（ASCII终端报告 + Markdown报告）
 *   serve   - 启动 Web 服务器
 */

import { Command } from 'commander';
import http from 'http';
import fs from 'fs';
import path from 'path';

const API_BASE = 'http://localhost:3000';
const DEFAULT_OUTPUT = '../output';

// API response types
interface Summary {
  nodeCount: number;
  edgeCount: number;
  communityCount: number;
  gapCount: number;
  newConnectionCount: number;
  analysisMonth: string;
  baselineMonths: string[];
  modularity: number;
  graphDensity: number;
  message: string | null;
}

interface Gap {
  dept_a: string;
  dept_b: string;
  gap_score: number;
  current_weight: number;
  baseline_weight: number;
  drop_pct: number;
  trend: string;
}

interface Community {
  dept_name: string;
  community_id: number;
}

interface ApiResponse<T> {
  data?: T;
  error?: string;
}

/**
 * 发送 GET 请求到 API
 */
async function fetchApi<T>(endpoint: string): Promise<T | null> {
  return new Promise((resolve) => {
    http.get(`${API_BASE}${endpoint}`, (res) => {
      let data = '';
      res.on('data', (chunk) => data += chunk);
      res.on('end', () => {
        try {
          const parsed = JSON.parse(data);
          resolve(parsed as T);
        } catch {
          resolve(null);
        }
      });
    }).on('error', () => {
      resolve(null);
    });
  });
}

/**
 * 获取分析摘要
 */
async function getSummary(): Promise<Summary | null> {
  const response = await fetchApi<{ nodeCount: number; edgeCount: number; communityCount: number; gapCount: number; newConnectionCount: number; analysisMonth: string; baselineMonths: string[]; modularity: number; graphDensity: number; message: string | null }>('/api/summary');
  if (response && !response.message) {
    return response as Summary;
  }
  return null;
}

/**
 * 获取缺口列表
 */
async function getGaps(): Promise<Gap[]> {
  const response = await fetchApi<{ gaps: Gap[] }>('/api/gaps');
  return response?.gaps || [];
}

/**
 * 获取社区列表
 */
async function getCommunities(): Promise<Community[]> {
  const response = await fetchApi<{ communities: Community[] }>('/api/communities');
  return response?.communities || [];
}

/**
 * 生成 ASCII 格式终端报告
 */
function generateAsciiReport(summary: Summary, gaps: Gap[], communities: Community[]): string {
  const lines: string[] = [];

  // Header
  lines.push('='.repeat(60));
  lines.push('  科室协作网络缺口检测报告');
  lines.push('='.repeat(60));
  lines.push('');

  // Summary section
  lines.push('【网络概况】');
  lines.push(`  科室数量:     ${summary.nodeCount}`);
  lines.push(`  协作边数:     ${summary.edgeCount}`);
  lines.push(`  社区数量:     ${summary.communityCount}`);
  lines.push(`  网络密度:     ${(summary.graphDensity * 100).toFixed(2)}%`);
  lines.push(`  模块度:       ${summary.modularity.toFixed(4)}`);
  lines.push('');

  // Gap warning section
  lines.push('【缺口告警】');
  lines.push(`  缺口科室对:   ${summary.gapCount}`);
  lines.push(`  新增协作:     ${summary.newConnectionCount}`);
  lines.push('');

  // Community structure (tree view)
  lines.push('【社区结构】');
  const communityGroups: Record<number, string[]> = {};
  for (const c of communities) {
    if (!communityGroups[c.community_id]) {
      communityGroups[c.community_id] = [];
    }
    communityGroups[c.community_id].push(c.dept_name);
  }

  const sortedCommunityIds = Object.keys(communityGroups).map(Number).sort((a, b) => a - b);
  for (const cid of sortedCommunityIds) {
    const depts = communityGroups[cid];
    lines.push(`  社区 ${cid} (${depts.length} 个科室):`);
    for (const dept of depts) {
      lines.push(`    ├── ${dept}`);
    }
  }
  lines.push('');

  // Top 10 gaps
  lines.push('【TOP 10 缺口科室对】');
  const topGaps = gaps.filter(g => g.trend === 'gap').slice(0, 10);
  if (topGaps.length === 0) {
    lines.push('  (无检测到显著缺口)');
  } else {
    lines.push('  科室A          科室B          缺口分数  当前权重  基准权重  下降%');
    lines.push('  ' + '-'.repeat(72));
    for (const gap of topGaps) {
      const gapScoreStr = gap.gap_score.toFixed(3);
      const currentWeightStr = gap.current_weight.toFixed(2);
      const baselineWeightStr = gap.baseline_weight.toFixed(2);
      const dropPctStr = (gap.drop_pct * 100).toFixed(1) + '%';
      lines.push(
        `  ${gap.dept_a.padEnd(14)} ${gap.dept_b.padEnd(14)} ${gapScoreStr.padStart(8)} ${currentWeightStr.padStart(9)} ${baselineWeightStr.padStart(10)} ${dropPctStr.padStart(8)}`
      );
    }
  }
  lines.push('');

  // Footer
  lines.push('='.repeat(60));
  lines.push(`  分析月份: ${summary.analysisMonth}`);
  lines.push(`  基准月份: ${summary.baselineMonths.join(', ')}`);
  lines.push('='.repeat(60));

  return lines.join('\n');
}

/**
 * 生成 Markdown 格式报告
 */
function generateMarkdownReport(summary: Summary, gaps: Gap[], communities: Community[]): string {
  const lines: string[] = [];

  // Title
  lines.push('# 科室协作网络缺口检测报告\n');

  // Summary
  lines.push('## 网络概况\n');
  lines.push('| 指标 | 数值 |');
  lines.push('|------|------|');
  lines.push(`| 科室数量 | ${summary.nodeCount} |`);
  lines.push(`| 协作边数 | ${summary.edgeCount} |`);
  lines.push(`| 社区数量 | ${summary.communityCount} |`);
  lines.push(`| 网络密度 | ${(summary.graphDensity * 100).toFixed(2)}% |`);
  lines.push(`| 模块度 | ${summary.modularity.toFixed(4)} |`);
  lines.push('');

  // Gap summary
  lines.push('## 缺口告警\n');
  lines.push('| 指标 | 数值 |');
  lines.push('|------|------|');
  lines.push(`| 缺口科室对 | ${summary.gapCount} |`);
  lines.push(`| 新增协作 | ${summary.newConnectionCount} |`);
  lines.push('');

  // Community structure
  lines.push('## 社区结构\n');
  const communityGroups: Record<number, string[]> = {};
  for (const c of communities) {
    if (!communityGroups[c.community_id]) {
      communityGroups[c.community_id] = [];
    }
    communityGroups[c.community_id].push(c.dept_name);
  }

  const sortedCommunityIds = Object.keys(communityGroups).map(Number).sort((a, b) => a - b);
  for (const cid of sortedCommunityIds) {
    const depts = communityGroups[cid];
    lines.push(`### 社区 ${cid} (${depts.length} 个科室)\n`);
    lines.push('- ' + depts.join('\n- '));
    lines.push('');
  }

  // Top gaps
  lines.push('## TOP 10 缺口科室对\n');
  const topGaps = gaps.filter(g => g.trend === 'gap').slice(0, 10);
  if (topGaps.length === 0) {
    lines.push('*(无检测到显著缺口)*\n');
  } else {
    lines.push('| 科室A | 科室B | 缺口分数 | 当前权重 | 基准权重 | 下降比例 |');
    lines.push('|------|------|----------|----------|----------|----------|');
    for (const gap of topGaps) {
      lines.push(`| ${gap.dept_a} | ${gap.dept_b} | ${gap.gap_score.toFixed(3)} | ${gap.current_weight.toFixed(2)} | ${gap.baseline_weight.toFixed(2)} | ${(gap.drop_pct * 100).toFixed(1)}% |`);
    }
    lines.push('');
  }

  // New connections
  lines.push('## 新增协作科室对\n');
  const newConns = gaps.filter(g => g.trend === 'new');
  if (newConns.length === 0) {
    lines.push('*(无新增协作)*\n');
  } else {
    lines.push('| 科室A | 科室B | 协作权重 |');
    lines.push('|------|------|----------|');
    for (const conn of newConns) {
      lines.push(`| ${conn.dept_a} | ${conn.dept_b} | ${conn.current_weight.toFixed(2)} |`);
    }
    lines.push('');
  }

  // Meta info
  lines.push('---\n');
  lines.push('*报告生成时间: ' + new Date().toLocaleString('zh-CN') + '*\n');
  lines.push(`*分析月份: ${summary.analysisMonth} | 基准月份: ${summary.baselineMonths.join(', ')}*\n`);

  return lines.join('\n');
}

/**
 * 生成报告命令
 */
async function reportCommand(outputPath: string, outputJson: boolean = false): Promise<void> {
  console.log('正在获取分析数据...');

  const summary = await getSummary();
  if (!summary) {
    console.error('错误: 无法获取分析摘要。请确保 Web 服务已启动且已完成分析。');
    console.error('提示: 运行 "npm run serve" 启动 Web 服务，然后访问 http://localhost:3000 进行分析。');
    process.exit(1);
  }

  const gaps = await getGaps();
  const communities = await getCommunities();

  // If JSON output is requested
  if (outputJson) {
    const jsonReport = JSON.stringify({
      summary,
      gaps,
      communities,
      generatedAt: new Date().toISOString()
    }, null, 2);
    console.log(jsonReport);

    // Write JSON report to file
    const resolvedOutput = path.resolve(__dirname, outputPath);
    const reportPath = path.join(resolvedOutput, 'cli_report.json');

    try {
      fs.mkdirSync(resolvedOutput, { recursive: true });
      fs.writeFileSync(reportPath, jsonReport, 'utf-8');
      console.log(`\nJSON 报告已保存到: ${reportPath}`);
    } catch (err) {
      console.error(`\n警告: 无法写入报告文件 ${reportPath}`, err);
    }
    return;
  }

  // Generate ASCII report for terminal
  const asciiReport = generateAsciiReport(summary, gaps, communities);
  console.log('\n' + asciiReport);

  // Generate Markdown report
  const mdReport = generateMarkdownReport(summary, gaps, communities);

  // Write markdown report to file
  const resolvedOutput = path.resolve(__dirname, outputPath);
  const reportPath = path.join(resolvedOutput, 'cli_report.md');

  try {
    fs.mkdirSync(resolvedOutput, { recursive: true });
    fs.writeFileSync(reportPath, mdReport, 'utf-8');
    console.log(`\nMarkdown 报告已保存到: ${reportPath}`);
  } catch (err) {
    console.error(`\n警告: 无法写入报告文件 ${reportPath}`, err);
  }
}

/**
 * 启动 Web 服务器
 */
function serveCommand(port: number): void {
  const serverPath = path.resolve(__dirname, 'server.ts');
  console.log(`启动 Web 服务器 (端口 ${port})...`);
  console.log(`服务器入口: ${serverPath}`);
  console.log('\n提示: 使用 "npm run cli report" 生成报告');
  console.log('按 Ctrl+C 停止服务器\n');

  // 使用 ts-node 启动服务器
  const { spawn } = require('child_process');
  const child = spawn('npx', ['ts-node', serverPath], {
    cwd: path.resolve(__dirname),
    stdio: 'inherit',
    shell: true,
    env: { ...process.env, PORT: port.toString() }
  });

  child.on('close', (code: number) => {
    process.exit(code);
  });
}

// CLI program setup
const program = new Command();

program
  .name('cli_report')
  .description('科室协作网络缺口检测系统 - CLI 报告生成器')
  .version('1.0.0');

// Report command
program
  .command('report')
  .description('生成分析报告（ASCII终端输出 + Markdown文件）')
  .option('-o, --output <path>', '报告输出目录', DEFAULT_OUTPUT)
  .option('-j, --json', '输出 JSON 格式的报告', false)
  .action(async (options) => {
    await reportCommand(options.output, options.json);
  });

// Serve command
program
  .command('serve')
  .description('启动 Web 服务器')
  .option('-p, --port <port>', '服务器端口', '3000')
  .action((options) => {
    serveCommand(parseInt(options.port, 10));
  });

// Default: show help if no command
if (process.argv.length <= 2) {
  program.help();
}

program.parse(process.argv);
