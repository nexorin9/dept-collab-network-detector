/**
 * 科室协作网络缺口检测系统 - TypeScript 类型定义
 */

// 节点数据（力导向图用）
export interface GraphNode {
  id: string;
  name: string;
  community: number;
  degree: number;
}

// 边数据（力导向图用）
export interface GraphEdge {
  source: string;
  target: string;
  weight: number;
  is_gap: boolean;
  gap_score: number;
}

// 社区数据
export interface Community {
  id: number;
  name: string;
  size: number;
}

// 科室社区映射
export interface CommunityMapping {
  dept_name: string;
  community_id: number;
}

// 缺口数据
export interface Gap {
  dept_a: string;
  dept_b: string;
  gap_score: number;
  current_weight: number;
  baseline_weight: number;
  drop_pct: number;
  trend: string;
}

// 科室月度趋势
export interface DeptTrend {
  months: string[];
  weights: number[];
}

// 图数据（完整结构）
export interface GraphData {
  nodes: GraphNode[];
  edges: GraphEdge[];
  communities: Community[];
  summary: Summary;
  deptTrends: Record<string, DeptTrend>;
}

// 社区列表响应
export interface CommunitiesResponse {
  communities: CommunityMapping[];
}

// 缺口列表响应
export interface GapsResponse {
  gaps: Gap[];
}

// 分析摘要
export interface Summary {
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

// 健康检查响应
export interface HealthResponse {
  status: 'ok' | 'error';
  timestamp: string;
}

// 分析触发请求
export interface AnalyzeRequest {
  dataDir?: string;
  output?: string;
  threshold?: number;
  baselineMonths?: number;
}

// 分析触发响应
export interface AnalyzeResponse {
  success: boolean;
  message?: string;
  outputDir?: string;
  error?: string;
  details?: string;
}

// API 错误响应
export interface ApiError {
  error: string;
  message?: string;
  details?: string;
}

// 基础统计数据（analysis_result.json 内部结构）
export interface BaselineStats {
  monthly_weights: number[];
  baseline_months: string[];
  edge_key: string[];
}

// 分析结果完整结构
export interface AnalysisResult {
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
  baseline_stats?: Record<string, BaselineStats>;
  gaps?: Array<{ gap_score: number; trend: string }>;
  new_connections?: Array<{ gap_score: number; trend: string }>;
  analysis_month?: string;
  baseline_months?: string[];
}
