import { useEffect, useState } from 'react';
import { api } from '../api';
import type { DailyScreenerResult, CandidatesResult, StockAnalysis } from '../api';

export default function Screener() {
  const [daily, setDaily] = useState<DailyScreenerResult | null>(null);
  const [candidates, setCandidates] = useState<CandidatesResult | null>(null);
  const [selectedStock, setSelectedStock] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<StockAnalysis | null>(null);
  const [tab, setTab] = useState<'picks' | 'candidates'>('picks');
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = () => {
    setLoading(true);
    Promise.all([api.screener.daily(10), api.screener.candidates()])
      .then(([d, c]) => { setDaily(d); setCandidates(c); })
      .catch(console.error)
      .finally(() => setLoading(false));
  };

  useEffect(() => { loadData(); }, []);

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const res = await api.screener.refresh();
      console.log(res.message);
      // 等待数据加载完成后刷新UI
      setTimeout(loadData, 8000);
    } catch (e) {
      console.error(e);
    } finally {
      setRefreshing(false);
    }
  };

  useEffect(() => {
    if (selectedStock) {
      api.stock.analysis(selectedStock)
        .then(setAnalysis)
        .catch(console.error);
    }
  }, [selectedStock]);

  if (loading) return <div className="text-center py-20 text-gray-500">加载中...</div>;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-2xl font-bold">选股引擎</h2>
        <div className="flex gap-2 items-center">
          <button onClick={handleRefresh} disabled={refreshing} className="px-4 py-2 rounded-lg text-sm bg-green-600 text-white hover:bg-green-700 disabled:opacity-50">
            {refreshing ? '刷新中...' : '🔄 刷新选股池'}
          </button>
          <button onClick={() => setTab('picks')} className={`px-4 py-2 rounded-lg text-sm ${tab === 'picks' ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}>精选池</button>
          <button onClick={() => setTab('candidates')} className={`px-4 py-2 rounded-lg text-sm ${tab === 'candidates' ? 'bg-blue-600 text-white' : 'bg-gray-200'}`}>候选池</button>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Left: list */}
        <div className="col-span-2 space-y-4">
          {tab === 'picks' ? (
            <div className="bg-white rounded-xl shadow overflow-hidden">
              <div className="p-4 border-b bg-gray-50">
                <h3 className="font-semibold">⭐ 今日精选（{daily?.count}只）</h3>
              </div>
              <div className="divide-y">
                {daily?.picks.map(pick => (
                  <div
                    key={pick.stock_code}
                    onClick={() => setSelectedStock(pick.stock_code)}
                    className={`p-4 cursor-pointer hover:bg-blue-50 transition ${selectedStock === pick.stock_code ? 'bg-blue-50 border-l-4 border-blue-500' : ''}`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <span className="w-8 h-8 bg-red-100 text-red-600 rounded-full flex items-center justify-center font-bold text-sm">{pick.rank}</span>
                        <div>
                          <p className="font-medium">{pick.stock_code} <span className="text-gray-400 text-xs font-normal">{pick.stock_name}</span></p>
                          <p className="text-xs text-gray-500">{pick.catalyst}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-bold text-lg">{pick.latest_price.toFixed(2)}</p>
                        <span className={`text-xs px-2 py-0.5 rounded ${
                          pick.action === '强烈买入' ? 'bg-green-500 text-white' : 'bg-blue-500 text-white'
                        }`}>{pick.action}</span>
                      </div>
                    </div>
                    <div className="mt-2 flex gap-4 text-xs text-gray-500">
                      <span>目标: <span className="text-green-600">{pick.target_price.toFixed(2)}</span></span>
                      <span>止损: <span className="text-red-500">{pick.stop_loss.toFixed(2)}</span></span>
                      <span>评分: <span className="text-blue-600">{pick.score_total.toFixed(3)}</span></span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="bg-white rounded-xl shadow overflow-hidden">
              <div className="p-4 border-b bg-gray-50">
                <h3 className="font-semibold">📋 候选池（{candidates?.count}只）</h3>
              </div>
              <div className="divide-y">
                {candidates?.candidates.map((c) => (
                  <div
                    key={c.stock_code}
                    onClick={() => setSelectedStock(c.stock_code)}
                    className={`p-4 cursor-pointer hover:bg-blue-50 transition ${selectedStock === c.stock_code ? 'bg-blue-50 border-l-4 border-blue-500' : ''}`}
                  >
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="font-medium">{c.stock_code} <span className="text-gray-400 text-xs font-normal">{c.stock_name}</span></p>
                        <p className="text-xs text-gray-500">{c.catalyst_types}</p>
                      </div>
                      <span className="text-sm text-blue-600 font-medium">{c.max_confidence.toFixed(2)}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right: analysis panel */}
        <div className="space-y-4">
          {selectedStock && analysis ? (
            <div className="bg-white rounded-xl shadow p-6 space-y-5">
              {/* Header */}
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-xl font-bold">{selectedStock}</h3>
                  <p className="text-xs text-gray-400">七维分析</p>
                </div>
                <div className="text-right">
                  <p className="text-3xl font-bold text-blue-600">{analysis.latest_price.toFixed(2)}</p>
                </div>
              </div>

              {/* Radar Chart - SVG */}
              <div className="bg-gray-50 rounded-xl p-4">
                <p className="text-sm font-semibold mb-3">🎯 七维雷达图</p>
                <svg viewBox="-125 -125 250 250" className="w-full" style={{maxHeight: 200}}>
                  {/* Dynamic rings */}
                  {[100,75,50,25].map(r => {
                    const n = analysis.radar_data.length || 6;
                    const step = (2 * Math.PI) / n;
                    const pts = Array.from({length: n}, (_, i) => {
                      const a = i * step - Math.PI / 2;
                      return `${Math.cos(a)*r},${Math.sin(a)*r}`;
                    }).join(' ');
                    return <polygon key={r} points={pts} fill="none" stroke="#e5e7eb" strokeWidth="0.5"/>;
                  })}
                  {/* Axes */}
                  {analysis.radar_data.map((_, i) => {
                    const n = analysis.radar_data.length || 6;
                    const angle = (i * 360 / n - 90) * Math.PI / 180;
                    return <line key={i} x1="0" y1="0" x2={Math.cos(angle)*100} y2={Math.sin(angle)*100} stroke="#e5e7eb" strokeWidth="0.5"/>;
                  })}
                  {/* Data polygon */}
                  {analysis.radar_data.length > 0 && (() => {
                    const n = analysis.radar_data.length;
                    const r = 95;
                    const pts = analysis.radar_data.map((score, i) => {
                      const angle = (i * 360 / n - 90) * Math.PI / 180;
                      return `${Math.cos(angle)*score*r},${Math.sin(angle)*score*r}`;
                    }).join(' ');
                    return <polygon key="data" points={pts} fill="rgba(59,130,246,0.3)" stroke="#3b82f6" strokeWidth="2"/>
                  })()}
                  {/* Labels */}
                  {(() => {
                    const labels = ['行为','资金','技术','基本面','情绪','风险','筹码'];
                    const n = analysis.radar_data.length || 6;
                    return analysis.radar_data.map((_, i) => {
                      const angle = (i * 360 / n - 90) * Math.PI / 180;
                      const x = Math.cos(angle) * 115;
                      const y = Math.sin(angle) * 115;
                      const isLeft = Math.cos(angle) < -0.3;
                      const isRight = Math.cos(angle) > 0.3;
                      const ta = isLeft ? 'end' : isRight ? 'start' : 'middle';
                      return <text key={i} x={x} y={y} textAnchor={ta} dominantBaseline="middle" fontSize="10" fill="#374151">{labels[i] || '?'}</text>;
                    });
                  })()}
                </svg>
              </div>

              {/* Dimensions with detail */}
              <div className="space-y-3">
                {Object.entries(analysis.dimensions).map(([key, dim]) => {
                  const labels: Record<string,string> = {behavior:'行为',fund_flow:'资金流向',technical:'技术面',basic:'基本面',sentiment:'情绪',risk:'风险',chip:'筹码分布'};
                  return (
                    <div key={key} className="border rounded-lg p-3">
                      <div className="flex items-center justify-between mb-1">
                        <span className="font-medium text-sm">{labels[key] || key}</span>
                        <div className="flex items-center gap-2">
                          <span className={`text-xs px-2 py-0.5 rounded font-medium ${
                            dim.signal === '看多' ? 'bg-green-100 text-green-700' : dim.signal === '看空' ? 'bg-red-100 text-red-700' : 'bg-gray-100 text-gray-600'
                          }`}>{dim.signal}</span>
                          <span className="text-sm font-bold text-blue-600">{dim.score.toFixed(2)}</span>
                        </div>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-1.5 mb-1">
                        <div className="bg-blue-500 rounded-full h-1.5" style={{ width: `${dim.score * 100}%` }} />
                      </div>
                      <p className="text-xs text-gray-500">{dim.detail}</p>
                    </div>
                  );
                })}
              </div>

              {/* Summary */}
              <div className="bg-blue-50 rounded-xl p-4 text-sm">
                <p className="font-semibold mb-1">📝 综合判断</p>
                <p className="text-gray-700">{analysis.summary}</p>
              </div>

              {/* Warnings */}
              {analysis.risk_warnings.length > 0 && (
                <div className="bg-yellow-50 rounded-xl p-4 text-sm text-yellow-700">
                  <p className="font-semibold mb-1">⚠️ 风险提示</p>
                  {analysis.risk_warnings.map((w, i) => <p key={i}>• {w}</p>)}
                </div>
              )}
            </div>
          ) : (
            <div className="bg-white rounded-xl shadow p-12 text-center text-gray-400">
              点击左侧股票查看分析
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
