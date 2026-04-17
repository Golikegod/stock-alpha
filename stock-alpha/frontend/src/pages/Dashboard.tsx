import { useEffect, useState } from 'react';
import { api } from '../api';
import type { DashboardSummary, DailyScreenerResult } from '../api';
import { Link } from 'react-router-dom';

export default function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [picks, setPicks] = useState<DailyScreenerResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    Promise.all([api.dashboard.summary(), api.screener.daily(10)])
      .then(([s, p]) => { setSummary(s); setPicks(p); })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-20 text-gray-500">加载中...</div>;
  if (error) return <div className="text-center py-20 text-red-500">错误: {error}</div>;

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-gray-800">今日概览</h2>
          <p className="text-gray-500 text-sm">{summary?.date}</p>
        </div>
        <Link to="/screener" className="px-4 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700">
          查看选股 →
        </Link>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-4 gap-4">
        <StatCard label="上涨" value={summary!.up_count} color="text-red-500" bg="bg-red-50" />
        <StatCard label="下跌" value={summary!.down_count} color="text-green-500" bg="bg-green-50" />
        <StatCard label="北向资金" value={`${summary!.fund_flow_summary.north_bound}亿`} color="text-blue-500" bg="bg-blue-50" />
        <StatCard label="主力净流入" value={`${summary!.fund_flow_summary.main_net_inflow}亿`} color="text-purple-500" bg="bg-purple-50" />
      </div>

      {/* Hot Sectors */}
      <div className="bg-white rounded-xl shadow p-6">
        <h3 className="text-lg font-semibold mb-4">🔥 热门板块</h3>
        <div className="flex gap-3">
          {summary!.hot_sectors.map(s => (
            <div key={s.name} className="flex items-center gap-2 bg-gray-50 rounded-lg px-4 py-2">
              <span className="text-gray-700">{s.name}</span>
              <span className={`text-sm font-bold ${s.change_pct > 0 ? 'text-red-500' : 'text-green-500'}`}>
                +{s.change_pct}%
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Today's Picks */}
      <div className="bg-white rounded-xl shadow p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold">⭐ 今日精选（{picks!.count}只）</h3>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-gray-500 border-b">
                <th className="text-left py-2 px-3">排名</th>
                <th className="text-left py-2 px-3">代码</th>
                <th className="text-left py-2 px-3">最新价</th>
                <th className="text-left py-2 px-3">目标价</th>
                <th className="text-left py-2 px-3">止损</th>
                <th className="text-left py-2 px-3">评分</th>
                <th className="text-left py-2 px-3">操作</th>
                <th className="text-left py-2 px-3">置信度</th>
              </tr>
            </thead>
            <tbody>
              {picks!.picks.map(p => (
                <tr key={p.stock_code} className="border-b hover:bg-gray-50">
                  <td className="py-3 px-3">
                    <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                      p.rank <= 3 ? 'bg-red-100 text-red-600' : 'bg-gray-100 text-gray-600'
                    }`}>{p.rank}</span>
                  </td>
                  <td className="py-3 px-3"><span className="font-medium">{p.stock_code}</span> <span className="text-gray-400 text-xs">{p.stock_name}</span></td>
                  <td className="py-3 px-3">{p.latest_price.toFixed(2)}</td>
                  <td className="py-3 px-3 text-green-600">{p.target_price.toFixed(2)}</td>
                  <td className="py-3 px-3 text-red-500">{p.stop_loss.toFixed(2)}</td>
                  <td className="py-3 px-3">
                    <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs">{p.score_total.toFixed(3)}</span>
                  </td>
                  <td className="py-3 px-3">
                    <span className={`px-2 py-1 rounded text-xs font-medium ${
                      p.action === '强烈买入' ? 'bg-green-500 text-white' :
                      p.action === '买入' ? 'bg-blue-500 text-white' : 'bg-gray-200 text-gray-600'
                    }`}>{p.action}</span>
                  </td>
                  <td className="py-3 px-3 text-gray-500">{p.confidence}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function StatCard({ label, value, color, bg }: { label: string; value: string | number; color: string; bg: string }) {
  return (
    <div className={`${bg} rounded-xl shadow-sm p-4`}>
      <p className="text-sm text-gray-500 mb-1">{label}</p>
      <p className={`text-2xl font-bold ${color}`}>{value}</p>
    </div>
  );
}
