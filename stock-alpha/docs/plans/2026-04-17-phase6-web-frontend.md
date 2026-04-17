# Phase 6 Web 端开发计划

**项目：** 20260002_stock_alpha
**阶段：** Phase 6（Week 17+）
**日期：** 2026-04-17

---

## 技术栈

- **后端：** FastAPI（Python）
- **前端：** React 18 + Vite + TypeScript
- **图表：** Recharts / ECharts
- **样式：** Tailwind CSS

---

## 后端 API 设计

### 路由

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/api/screener/daily` | 今日选股（候选池→精选） |
| GET | `/api/screener/candidates` | 候选池 |
| GET | `/api/stock/{code}/analysis` | 个股六维分析 |
| GET | `/api/stock/{code}/prediction` | 涨跌概率预测 |
| GET | `/api/backtest/summary` | 回测摘要 |
| GET | `/api/ic/history` | IC 历史追踪 |
| GET | `/api/dashboard/summary` | 仪表盘摘要 |
| GET | `/api/history/reports` | 历史报告列表 |
| GET | `/api/settings` | 获取设置 |
| PUT | `/api/settings` | 更新设置 |

---

## 前端页面

### 1. 仪表盘（Dashboard）
- 今日精选股票（Top 5-10）
- IC 追踪折线图
- 主力资金流向
- 系统状态

### 2. 选股页面（Screener）
- 候选池列表（利好类型/评分）
- 六维评分雷达图
- 操作建议标签

### 3. 个股分析（Stock Detail）
- 六维雷达图
- 涨跌概率预测
- 资金流趋势
- 风险警示

### 4. 历史报告（History）
- 过往精选记录
- 收益率追踪

### 5. 设置（Settings）
- 候选数量（5-10）
- 维度权重调整
- API 开关

---

## 目录结构

```
projects/20260002_stock_alpha/
├── backend/              # FastAPI 后端
│   ├── main.py
│   ├── routers/
│   └── services/
├── frontend/             # React + Vite 前端
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   └── api/
│   └── package.json
```
