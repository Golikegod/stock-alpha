---
name: stock-alpha
description: 股智Alpha - A股智能选股系统。触发场景：用户要求股票分析、选股、股票推荐、技术面分析、量化策略、数据回测、筹码分析时使用。支持34只A股核心资产，支持Ashare实时行情、七维分析模型（行为/资金/技术/基本面/情绪/风险/筹码）、智能选股池、股票筛选器。知识库包含完整量化投资知识体系。
metadata:
  {
    openclaw: {
      requires: { bins: ["python"] },
      install: [
        { id: "node", kind: "node", package: "npm" },
        { id: "python", kind: "python", package: "python" }
      ],
      tags: ["股票", "A股", "量化投资", "选股系统", "技术分析", "筹码分析", "量化策略"],
      version: "1.0.0",
      author: "Golikegod"
    }
  }
---

# 股智Alpha - A股智能选股系统

## 系统架构

```
前端（React/TypeScript）→ 后端（Python/FastAPI）→ 数据层（Ashare + 技术指标计算）
                                          ↓
                              七维分析引擎（StockAnalyzer）
                                          ↓
                    候选池 → 精选池 → 历史报告 → 股票详情
```

## 目录结构

```
stock-alpha/
├── backend/          # Python/FastAPI 后端
│   ├── server.py     # 主服务（端口8000）
│   └── settings.json # 持久化设置
├── frontend/         # React/TypeScript 前端
│   └── src/pages/    # Screener.tsx 等页面
├── src/              # 核心业务逻辑
│   ├── analysis/     # 七维分析引擎
│   ├── collectors/    # 数据采集器
│   │   ├── ashare_collector.py   # Ashare实时行情（新浪+腾讯）
│   │   ├── chip_distribution.py  # 筹码分布分析
│   │   ├── proxy_financial.py    # 基本面代理指标
│   │   └── technical.py          # 技术指标（RSI/MACD/MA）
│   ├── factors/      # 因子库（SLSV羊群因子等）
│   ├── screener/     # 选股引擎
│   └── backtest/     # 回测引擎
├── tests/            # 单元测试
├── knowledge/         # 补充知识库
│   └── stock_data_pipeline/
│       ├── 股票数据管道知识库.md
│       ├── 股票选股方案预研系统规划书.md
│       ├── 行为金融学知识库.md
│       ├── 量化投资科学知识库.md
│       ├── 量化基本面模型及各类指标.md
│       └── 资金流知识体系.md
├── SPEC.md           # 产品规格说明书
└── README.md         # 项目自述
```

## 快速启动

### 后端

```bash
cd projects/20260002_stock_alpha
pip install -r requirements.txt
# 或使用 backend/requirements.txt
cd backend
python server.py
# 服务端口：8000
```

### 前端

```bash
cd projects/20260002_stock_alpha/frontend
npm install
npm run dev
# 访问：http://localhost:18888
```

## 核心功能

### 1. 七维分析模型

| 维度 | 数据来源 | 评分逻辑 |
|------|---------|---------|
| 行为面 | SLSV羊群因子 | 机构/散户资金流向分歧度 |
| 资金流向 | Ashare量能估算 | 20日主力净流入 |
| 技术面 | RSI/MACD/MA | RSI超卖/金叉/均线多头加分 |
| 基本面 | 价格代理指标 | 价格历史位置+动量+波动率 |
| 情绪面 | 量比+动量 | 成交量异常+价格动量 |
| 风险 | 年化波动率 | 波动率越高风险越大 |
| 筹码分布 | OHLCV估算 | 获利盘/支撑位/压力位/密集度 |

### 2. 选股流程

```
34只核心资产 → 候选池（评分排序）→ 精选池（Top N）
                              ↓
                        SLSV + 资金流 + 技术面
                        + 基本面 + 情绪 + 风险
```

### 3. API 列表

| 端点 | 说明 |
|------|------|
| GET /api/dashboard/summary | 仪表盘汇总 |
| GET /api/screener/daily | 当日精选池 |
| GET /api/screener/candidates | 候选池 |
| POST /api/screener/refresh | 刷新选股池 |
| GET /api/stock/{code}/analysis | 个股七维分析 |
| GET /api/history/reports | 历史报告 |
| GET /api/backtest/summary | 回测汇总 |

## 配置说明

### 监控股票池（34只）

在 `backend/server.py` 中修改 `codes` 列表：
```python
codes = ["000001", "000002", "000333", ...]  # 平安银行、万科A、美的集团...
```

### 精选池数量

通过前端设置页面修改 `top_n`，持久化存储于 `backend/settings.json`。

## 数据源说明

- **Ashare**（主力）：新浪+腾讯双源，取平均，单文件轻量实现
- **技术指标**：本地计算 RSI/MACD/MA，加载时处理
- **基本面**：价格代理指标（PE代理=历史位置）
- **筹码分布**：基于OHLCV估算持仓成本分布

## 触发词

- "选股"、"帮我选股"、"今天买什么"
- "股票分析"、"分析xxx"、"基本面"
- "筹码分布"、"筹码分析"
- "技术面"、"RSI"、"MACD"
- "量化选股"、"量化策略"
- "回测"、"回测结果"
