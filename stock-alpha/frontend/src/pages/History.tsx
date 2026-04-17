import { useEffect, useState } from 'react';
import { api } from '../api';
import type { HistoryResult } from '../api';

interface Report {
  date: string;
  pick_count: number;
  avg_score: number;
}

export default function History() {
  const [data, setData] = useState<HistoryResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedReport, setSelectedReport] = useState<Report | null>(null);

  useEffect(() => {
    api.history.reports()
      .then(setData)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="text-center py-20 text-gray-500">加载中...</div>;

  return (
    <div className="space-y-6">
      <h2 className="text-2xl font-bold">历史报告</h2>

      <div className="bg-white rounded-xl shadow overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-gray-500 border-b bg-gray-50">
              <th className="text-left py-3 px-4">日期</th>
              <th className="text-left py-3 px-4">精选数量</th>
              <th className="text-left py-3 px-4">平均评分</th>
              <th className="text-left py-3 px-4">操作</th>
            </tr>
          </thead>
          <tbody>
            {data?.reports.map((r, i) => (
              <tr key={i} className="border-b hover:bg-gray-50">
                <td className="py-3 px-4">{r.date}</td>
                <td className="py-3 px-4">{r.pick_count}只</td>
                <td className="py-3 px-4">
                  <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs">{r.avg_score.toFixed(3)}</span>
                </td>
                <td className="py-3 px-4">
                  <button onClick={() => setSelectedReport(r)} className="text-blue-600 hover:underline text-sm">查看详情 →</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Modal */}
      {selectedReport && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50" onClick={() => setSelectedReport(null)}>
          <div className="bg-white rounded-2xl shadow-2xl p-8 max-w-lg w-full mx-4" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-xl font-bold">📊 {selectedReport.date} 选股报告</h3>
              <button onClick={() => setSelectedReport(null)} className="text-gray-400 hover:text-gray-600 text-2xl">&times;</button>
            </div>
            <div className="grid grid-cols-2 gap-4 mb-6">
              <div className="bg-blue-50 rounded-xl p-4 text-center">
                <p className="text-3xl font-bold text-blue-600">{selectedReport.pick_count}</p>
                <p className="text-sm text-gray-500">精选股票</p>
              </div>
              <div className="bg-green-50 rounded-xl p-4 text-center">
                <p className="text-3xl font-bold text-green-600">{selectedReport.avg_score.toFixed(3)}</p>
                <p className="text-sm text-gray-500">平均评分</p>
              </div>
            </div>
            <div className="bg-gray-50 rounded-xl p-4 mb-4">
              <p className="text-sm text-gray-500 mb-1">评分分布</p>
              <div className="flex gap-1 h-4">
                {selectedReport.avg_score >= 0.8 && <div className="flex-1 bg-green-500 rounded" title="优秀≥0.8" />}
                {selectedReport.avg_score >= 0.6 && selectedReport.avg_score < 0.8 && <div className="flex-1 bg-blue-500 rounded" title="良好0.6-0.8" />}
                {selectedReport.avg_score >= 0.4 && selectedReport.avg_score < 0.6 && <div className="flex-1 bg-yellow-500 rounded" title="一般0.4-0.6" />}
                {selectedReport.avg_score < 0.4 && <div className="flex-1 bg-red-500 rounded" title="较差<0.4" />}
              </div>
              <p className="text-xs text-gray-400 mt-1">
                {selectedReport.avg_score >= 0.8 ? '🟢 优秀' : selectedReport.avg_score >= 0.6 ? '🔵 良好' : selectedReport.avg_score >= 0.4 ? '🟡 一般' : '🔴 较差'}
              </p>
            </div>
            <div className="text-sm text-gray-500">
              <p>报告生成日期：{selectedReport.date}</p>
              <p>本报告基于当日市场数据生成，仅供参考</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
