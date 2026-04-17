# Phase 1 数据管道实施计划

**项目：** 20260002_stock_alpha
**阶段：** Phase 1（Week 1-3）
**日期：** 2026-04-17
**状态：** 待执行

---

## 目标

搭建免费数据管道，使用 akshare 实现：
1. 行情数据（日频/分钟）采集
2. 主力资金流数据采集
3. 北向资金数据采集
4. 舆情数据采集
5. 本地存储（MySQL + Parquet + Redis）

---

## 技术栈

- **语言：** Python 3.10+
- **数据源：** akshare（免费）
- **存储：** SQLite（轻量起步）/ Parquet
- **依赖管理：** uv / pip

---

## 任务清单

### Task 1：项目初始化
- 创建 `src/` 目录结构
- 初始化 Python 项目（pyproject.toml / requirements.txt）
- 安装核心依赖：akshare, pandas, pyarrow, redis, sqlalchemy
- 验证 akshare 可用（采集一条上证指数数据）

**验收：** `python -c "import akshare as ak; print(ak.stock_zh_index_spot())"` 成功

---

### Task 2：行情数据采集模块
- 采集A股全市场股票列表
- 采集日线OHLCV数据（stock_zh_a_hist）
- 采集分钟线数据（stock_zh_a_minute）
- 封装的 DataCollector 类

**验收：** 能采集任意指定股票的历史日线数据并转为 DataFrame

---

### Task 3：资金流数据采集模块
- 主力资金流（stock_individual_fund_flow）
- 北向资金（north_bound_fund_flow）
- 融资融券（stock_margin_detail）

**验收：** 能采集个股资金流数据

---

### Task 4：舆情数据采集模块
- 东方财富新闻（news_stock_news）
- 公告数据（stock_notice_report）

**验收：** 能采集指定股票的最新舆情

---

### Task 5：数据存储模块
- SQLite 初始化脚本（行情表、资金流表、舆情表）
- Parquet 归档策略（日特征文件）
- DataStore 类封装（save_to_sqlite / save_to_parquet）

**验收：** 数据能写入 SQLite 并能查询

---

### Task 6：数据采集调度器
- 定时任务框架（schedule / APScheduler）
- 开盘前/盘中/收盘后采集逻辑
- main.py 入口脚本

**验收：** 运行 `python main.py` 不报错

---

## 目录结构

```
20260002_stock_alpha/
├── src/
│   ├── __init__.py
│   ├── collectors/          # 采集器
│   │   ├── __init__.py
│   │   ├── market_collector.py   # 行情
│   │   ├── fund_flow_collector.py # 资金流
│   │   └── sentiment_collector.py # 舆情
│   ├── storage/            # 存储
│   │   ├── __init__.py
│   │   └── data_store.py
│   └── scheduler/          # 调度
│       ├── __init__.py
│       └── daily_job.py
├── data/                   # 数据目录
│   ├── sqlite/
│   └── parquet/
├── tests/
│   ├── test_collectors.py
│   └── test_storage.py
├── docs/
│   └── plans/
├── main.py
├── requirements.txt
└── README.md
```

---

## 约束

- 全程 TDD：先写测试，再写实现
- 每个任务完成后提交 git
- 仅使用免费数据源（akshare）
- 不做任何预测/分析逻辑（纯数据管道）
