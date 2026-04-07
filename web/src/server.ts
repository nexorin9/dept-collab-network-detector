/**
 * 科室协作网络缺口检测系统 - Web API 服务器
 */

import express, { Request, Response } from 'express';
import cors from 'cors';
import path from 'path';
import fs from 'fs';
import { spawn } from 'child_process';
import { requestLogger, errorHandler, notFoundHandler, asyncHandler } from './middleware/errorHandler';
import {
  GraphData,
  CommunitiesResponse,
  GapsResponse,
  Summary,
  HealthResponse,
  AnalyzeRequest,
  AnalyzeResponse,
  ApiError
} from './types';

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());
app.use(requestLogger);

// Serve static files from public directory
const publicDir = path.join(__dirname, '../public');
if (fs.existsSync(publicDir)) {
  app.use(express.static(publicDir));
}

// Helper function to read JSON file safely
function readJsonFile<T>(filePath: string, fallback: T): T {
  try {
    if (fs.existsSync(filePath)) {
      const content = fs.readFileSync(filePath, 'utf-8');
      return JSON.parse(content) as T;
    }
  } catch (error) {
    console.error(`Error reading JSON file ${filePath}:`, error);
  }
  return fallback;
}

// Helper function to read CSV file
function readCsvFile(filePath: string): string[][] {
  const result: string[][] = [];
  try {
    if (fs.existsSync(filePath)) {
      const content = fs.readFileSync(filePath, 'utf-8');
      const lines = content.trim().split('\n');
      for (const line of lines) {
        result.push(line.split(','));
      }
    }
  } catch (error) {
    console.error(`Error reading CSV file ${filePath}:`, error);
  }
  return result;
}

// Get output directory path
function getOutputDir(): string {
  return path.join(__dirname, '../../output');
}

// Health check
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// GET /api/graph - 返回力导向图数据
app.get('/api/graph', (req, res) => {
  const outputDir = getOutputDir();
  const webGraphPath = path.join(outputDir, 'web_graph.json');
  const analysisResultPath = path.join(outputDir, 'analysis_result.json');

  const data = readJsonFile<{
    nodes: Array<{ id: string; name: string; community: number; degree: number }>;
    edges: Array<{ source: string; target: string; weight: number; is_gap: boolean; gap_score: number }>;
    communities: Array<{ id: number; name: string; size: number }>;
    summary: { node_count: number; edge_count: number; community_count: number; gap_count: number };
  } | null>(webGraphPath, null);

  const analysisData = readJsonFile<{
    baseline_stats?: Record<string, {
      monthly_weights: number[];
      baseline_months: string[];
      edge_key: string[];
    }>;
  } | null>(analysisResultPath, null);

  // Build monthly trends per department (aggregate all edges for each dept)
  const deptTrends: Record<string, { months: string[]; weights: number[] }> = {};

  if (analysisData?.baseline_stats) {
    const monthSet = new Set<string>();
    const deptWeights: Record<string, Record<string, number>> = {};

    for (const [, stats] of Object.entries(analysisData.baseline_stats)) {
      if (stats.monthly_weights && stats.baseline_months && stats.edge_key) {
        const [deptA, deptB] = stats.edge_key;

        // Add months to set and aggregate weights by month
        stats.baseline_months.forEach((m, idx) => {
          monthSet.add(m);

          if (deptA) {
            if (!deptWeights[deptA]) deptWeights[deptA] = {};
            deptWeights[deptA][m] = (deptWeights[deptA][m] || 0) + stats.monthly_weights[idx];
          }
          if (deptB) {
            if (!deptWeights[deptB]) deptWeights[deptB] = {};
            deptWeights[deptB][m] = (deptWeights[deptB][m] || 0) + stats.monthly_weights[idx];
          }
        });
      }
    }

    // Convert to sorted arrays
    const sortedMonths = Array.from(monthSet).sort();
    for (const [dept, monthWeightMap] of Object.entries(deptWeights)) {
      deptTrends[dept] = {
        months: sortedMonths,
        weights: sortedMonths.map(m => monthWeightMap[m] || 0)
      };
    }
  }

  if (data) {
    res.json({
      nodes: data.nodes || [],
      edges: data.edges || [],
      communities: data.communities || [],
      summary: data.summary || {},
      deptTrends
    });
  } else {
    res.status(404).json({ error: 'No analysis data found. Run analysis first.' });
  }
});

// GET /api/communities - 返回社区划分
app.get('/api/communities', (req, res) => {
  const outputDir = getOutputDir();
  const communitiesPath = path.join(outputDir, 'communities.csv');

  const csvData = readCsvFile(communitiesPath);

  if (csvData.length === 0) {
    res.status(404).json({ error: 'No community data found. Run analysis first.' });
    return;
  }

  // Parse CSV: dept_name, community_id
  const headers = csvData[0];
  const communities: Array<{ dept_name: string; community_id: number }> = [];

  for (let i = 1; i < csvData.length; i++) {
    const row = csvData[i];
    if (row.length >= 2) {
      communities.push({
        dept_name: row[0],
        community_id: parseInt(row[1], 10)
      });
    }
  }

  res.json({ communities });
});

// GET /api/gaps - 返回缺口列表
app.get('/api/gaps', (req, res) => {
  const outputDir = getOutputDir();
  const gapsPath = path.join(outputDir, 'gaps.csv');

  const csvData = readCsvFile(gapsPath);

  if (csvData.length === 0) {
    res.status(404).json({ error: 'No gap data found. Run analysis first.' });
    return;
  }

  // Parse CSV: dept_a, dept_b, gap_score, current_weight, baseline_weight, drop_pct, trend
  const gaps: Array<{
    dept_a: string;
    dept_b: string;
    gap_score: number;
    current_weight: number;
    baseline_weight: number;
    drop_pct: number;
    trend: string;
  }> = [];

  for (let i = 1; i < csvData.length; i++) {
    const row = csvData[i];
    if (row.length >= 7) {
      gaps.push({
        dept_a: row[0],
        dept_b: row[1],
        gap_score: parseFloat(row[2]),
        current_weight: parseFloat(row[3]),
        baseline_weight: parseFloat(row[4]),
        drop_pct: parseFloat(row[5]),
        trend: row[6]
      });
    }
  }

  // Sort by gap_score ascending (most severe first)
  gaps.sort((a, b) => a.gap_score - b.gap_score);

  res.json({ gaps });
});

// GET /api/summary - 返回分析摘要
app.get('/api/summary', (req, res) => {
  const outputDir = getOutputDir();
  const analysisResultPath = path.join(outputDir, 'analysis_result.json');

  const data = readJsonFile<{
    graph_stats?: {
      node_count: number;
      edge_count: number;
      density: number;
      total_weight: number;
      isolated_nodes: number;
    };
    community_stats?: {
      num_communities: number;
      modularity: number;
    };
    gaps?: Array<{ gap_score: number; trend: string }>;
    new_connections?: Array<{ gap_score: number; trend: string }>;
    analysis_month?: string;
    baseline_months?: string[];
  } | null>(analysisResultPath, null);

  if (!data) {
    res.status(404).json({ error: 'No analysis data found. Run analysis first.' });
    return;
  }

  // Count gaps (negative gap_score indicates a gap)
  const gapCount = (data.gaps || []).filter(g => g.trend === 'gap').length;
  const newConnectionCount = (data.new_connections || []).length;

  res.json({
    nodeCount: data.graph_stats?.node_count || 0,
    edgeCount: data.graph_stats?.edge_count || 0,
    communityCount: data.community_stats?.num_communities || 0,
    gapCount,
    newConnectionCount,
    analysisMonth: data.analysis_month || '',
    baselineMonths: data.baseline_months || [],
    modularity: data.community_stats?.modularity || 0,
    graphDensity: data.graph_stats?.density || 0,
    message: null
  });
});

// POST /api/analyze - 触发 Python 分析脚本
app.post('/api/analyze', (req, res) => {
  const outputDir = getOutputDir();
  const projectRoot = path.join(__dirname, '../..');

  // Get parameters from request body or use defaults
  const {
    dataDir = 'data/sample',
    output = 'output',
    threshold = 0.3,
    baselineMonths = 3
  } = req.body || {};

  console.log(`Starting analysis with params: dataDir=${dataDir}, output=${output}, threshold=${threshold}, baselineMonths=${baselineMonths}`);

  const pythonProcess = spawn('python', [
    '-m', 'src',
    '--data-dir', path.join(projectRoot, dataDir),
    '--output', path.join(projectRoot, output),
    '--threshold', threshold.toString(),
    '--baseline-months', baselineMonths.toString()
  ], {
    cwd: projectRoot
  });

  let stdout = '';
  let stderr = '';

  pythonProcess.stdout.on('data', (data) => {
    stdout += data.toString();
  });

  pythonProcess.stderr.on('data', (data) => {
    stderr += data.toString();
  });

  pythonProcess.on('close', (code) => {
    if (code === 0) {
      console.log('Analysis completed successfully');
      res.json({
        success: true,
        message: 'Analysis completed successfully',
        outputDir: path.join(projectRoot, output)
      });
    } else {
      console.error('Analysis failed:', stderr);
      res.status(500).json({
        success: false,
        error: 'Analysis failed',
        details: stderr || stdout
      });
    }
  });

  pythonProcess.on('error', (err) => {
    console.error('Failed to start analysis:', err);
    res.status(500).json({
      success: false,
      error: 'Failed to start analysis process',
      details: err.message
    });
  });
});

// Serve index.html for all other routes
app.get('*', notFoundHandler);

// Error handling middleware (must be last)
app.use(errorHandler);

// Start server
app.listen(PORT, () => {
  console.log(`科室协作网络可视化服务已启动: http://localhost:${PORT}`);
  console.log(`API端点:`);
  console.log(`  - GET  /api/health     - 健康检查`);
  console.log(`  - GET  /api/graph      - 力导向图数据`);
  console.log(`  - GET  /api/communities - 社区划分`);
  console.log(`  - GET  /api/gaps       - 缺口列表`);
  console.log(`  - GET  /api/summary    - 分析摘要`);
  console.log(`  - POST /api/analyze    - 触发Python分析`);
});

export default app;