/**
 * 科室协作网络缺口检测系统 - Web服务器入口
 */

import express from 'express';
import cors from 'cors';
import path from 'path';

const app = express();
const PORT = process.env.PORT || 3000;

// Middleware
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, '../public')));

// Health check
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

// API Routes - placeholder handlers
app.get('/api/graph', (req, res) => {
  res.json({ nodes: [], edges: [], message: 'Run analysis first' });
});

app.get('/api/communities', (req, res) => {
  res.json({ communities: [], message: 'Run analysis first' });
});

app.get('/api/gaps', (req, res) => {
  res.json({ gaps: [], message: 'Run analysis first' });
});

app.get('/api/summary', (req, res) => {
  res.json({
    nodeCount: 0,
    edgeCount: 0,
    communityCount: 0,
    gapCount: 0,
    message: 'Run analysis first'
  });
});

// Serve index.html for all other routes
app.get('*', (req, res) => {
  res.sendFile(path.join(__dirname, '../public/index.html'));
});

// Error handling
app.use((err: Error, req: express.Request, res: express.Response, next: express.NextFunction) => {
  console.error('Server error:', err);
  res.status(500).json({ error: 'Internal server error', message: err.message });
});

// Start server
app.listen(PORT, () => {
  console.log(`科室协作网络可视化服务已启动: http://localhost:${PORT}`);
  console.log(`API端点:`);
  console.log(`  - GET /api/graph - 力导向图数据`);
  console.log(`  - GET /api/communities - 社区划分`);
  console.log(`  - GET /api/gaps - 缺口列表`);
  console.log(`  - GET /api/summary - 分析摘要`);
});

export default app;
