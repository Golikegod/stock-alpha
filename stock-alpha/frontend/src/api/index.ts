async function fetchJSON<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) throw new Error(`${url} -> ${res.status}`);
  return res.json();
}

export const api = {
  dashboard: {
    summary: () => fetchJSON<DashboardSummary>('/api/dashboard/summary'),
  },
  screener: {
    daily: (topN?: number) => fetchJSON<DailyScreenerResult>(topN ? `/api/screener/daily?top_n=${topN}` : '/api/screener/daily'),
    candidates: (topN = 30) => fetchJSON<CandidatesResult>(`/api/screener/candidates?top_n=${topN}`),
    refresh: () => fetchJSON<{status: string; message: string}>('/api/screener/refresh', {method: 'POST'}),
  },
  stock: {
    analysis: (code: string) => fetchJSON<StockAnalysis>(`/api/stock/${code}/analysis`),
  },
  backtest: {
    summary: () => fetchJSON<BacktestSummary>('/api/backtest/summary'),
  },
  history: {
    reports: () => fetchJSON<HistoryResult>('/api/history/reports'),
  },
  settings: {
    get: () => fetchJSON<Settings>('/api/settings'),
    update: (s: Settings) => fetch('/api/settings', { method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(s) }).then(r => r.json()),
  },
};

// Types
export interface DashboardSummary {
  date: string;
  total_stocks: number;
  up_count: number;
  down_count: number;
  hot_sectors: { name: string; change_pct: number }[];
  fund_flow_summary: { north_bound: number; main_net_inflow: number };
  system_status: string;
}

export interface DailyScreenerResult {
  date: string;
  count: number;
  picks: Pick[];
}

export interface Pick {
  rank: number;
  stock_code: string;
  stock_name: string;
  catalyst: string;
  score_total: number;
  action: string;
  confidence: string;
  latest_price: number;
  target_price: number;
  stop_loss: number;
}

export interface CandidatesResult {
  count: number;
  candidates: Candidate[];
}

export interface Candidate {
  stock_code: string;
  stock_name: string;
  catalyst_types: string;
  max_confidence: number;
}

export interface StockAnalysis {
  stock_code: string;
  latest_price: number;
  dimensions: Record<string, Dimension>;
  radar_data: number[];
  summary: string;
  risk_warnings: string[];
}

export interface Dimension {
  score: number;
  label: string;
  detail: string;
  signal: string;
}

export interface BacktestSummary {
  total_return: number;
  annual_return: number;
  sharpe_ratio: number;
  max_drawdown: number;
  win_rate: number;
  total_trades: number;
  final_capital: number;
}

export interface HistoryResult {
  reports: { date: string; pick_count: number; avg_score: number }[];
}

export interface Settings {
  top_n: number;
  weights: Record<string, number>;
}
