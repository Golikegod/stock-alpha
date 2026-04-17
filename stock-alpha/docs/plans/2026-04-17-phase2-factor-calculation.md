# Phase 2 因子计算实施计划

**项目：** 20260002_stock_alpha
**阶段：** Phase 2（Week 4-6）
**日期：** 2026-04-17
**状态：** 待执行

---

## 目标

实现核心行为金融因子，重点是 **SLSV 羊群效应因子**（年化21.19%，夏普1.23），并搭建日线特征工程流水线。

---

## SLSV 因子原理

**SLSV（Small-Large-Small-Large Value）**：基于 Barber-Odean 理论，散户追涨杀跌行为产生的异象。

**核心逻辑：**
- 收益率与资金流反向操作（买跌卖涨）
- 过去20日收益率最低 + 资金流入 → 潜在上涨
- 过去20日收益率最高 + 资金流出 → 潜在下跌

**计算公式：**
```
SLSV_i = rank(RET_20d_low) * rank(INFLOW_20d) - rank(RET_20d_high) * rank(OUTFLOW_20d)
```

---

## 任务清单

### Task 1：因子计算框架
- `src/factors/base_factor.py` — 因子基类
- `src/factors/factor_registry.py` — 因子注册表
- 统一 `calculate()` 接口规范

### Task 2：SLSV 因子实现
- `src/factors/slsv_factor.py`
- 输入：日线价格 + 资金流数据
- 输出：SLSV IC值、分组回测收益
- 验证 IC > 0.05

### Task 3：日线特征工程
- `src/features/daily_features.py`
- 技术面特征：RET_Nd（收益）、VOL_Nd（成交量）、MACD、RSI、Bollinger
- 资金面特征：主力净流入率、北向资金持股变化
- 行为面特征：SLSV、筹码分布

### Task 4：特征存储
- `src/features/feature_store.py`
- Parquet 特征表写入
- 特征版本管理

### Task 5：因子 IC 验证
- `tests/test_factors.py`
- 模拟数据验证 IC > 0.05

---

## 目录结构

```
src/
├── factors/
│   ├── __init__.py
│   ├── base_factor.py
│   ├── factor_registry.py
│   └── slsv_factor.py
└── features/
    ├── __init__.py
    ├── daily_features.py
    └── feature_store.py
```

---

## 约束

- TDD：先写测试再实现
- 模拟数据优先（不依赖网络）
- 每个因子独立可测试
