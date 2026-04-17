import { useEffect, useState } from 'react';
import { api } from '../api';
import type { Settings } from '../api';

export default function Settings() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.settings.get()
      .then(setSettings)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  const handleSave = () => {
    if (!settings) return;
    api.settings.update(settings)
      .then(() => { setSaved(true); setTimeout(() => setSaved(false), 2000); })
      .catch(console.error);
  };

  if (loading) return <div className="text-center py-20 text-gray-500">加载中...</div>;

  const weightLabels: Record<string, string> = {
    behavior: '行为面 (SLSV)',
    fund_flow: '资金面',
    technical: '技术面',
    basic: '基本面',
    sentiment: '情绪面',
    risk: '风险面',
  };

  return (
    <div className="space-y-6 max-w-2xl">
      <h2 className="text-2xl font-bold">系统设置</h2>

      <div className="bg-white rounded-xl shadow p-6 space-y-6">
        {/* Top N */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            精选股票数量: <span className="text-blue-600 font-bold">{settings?.top_n}</span>
          </label>
          <input
            type="range"
            min="5"
            max="20"
            value={settings?.top_n}
            onChange={e => setSettings(s => s ? { ...s, top_n: parseInt(e.target.value) } : s)}
            className="w-full"
          />
          <div className="flex justify-between text-xs text-gray-400 mt-1">
            <span>5只</span><span>20只</span>
          </div>
        </div>

        {/* Weights */}
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-3">六维权重配置</label>
          <div className="space-y-3">
            {settings && Object.entries(settings.weights).map(([key, val]) => (
              <div key={key} className="flex items-center gap-3">
                <span className="w-28 text-sm text-gray-600">{weightLabels[key] || key}</span>
                <input
                  type="range"
                  min="0"
                  max="50"
                  value={val * 100}
                  onChange={e => setSettings(s => s ? {
                    ...s,
                    weights: { ...s.weights, [key]: parseInt(e.target.value) / 100 }
                  } : s)}
                  className="flex-1"
                />
                <span className="w-12 text-sm text-right font-medium">{(val * 100).toFixed(0)}%</span>
              </div>
            ))}
          </div>
        </div>

        {/* Save */}
        <div className="flex items-center gap-3 pt-4 border-t">
          <button
            onClick={handleSave}
            className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
          >
            保存设置
          </button>
          {saved && <span className="text-green-600 text-sm">✓ 已保存</span>}
        </div>
      </div>

      {/* System Info */}
      <div className="bg-gray-50 rounded-xl p-6 text-sm text-gray-500">
        <p>股智Alpha v1.0.0</p>
        <p>数据仅供参考，不构成投资建议</p>
        <p className="mt-2">后端 API: <span className="text-blue-600">http://localhost:8000</span></p>
      </div>
    </div>
  );
}
