# Phase 5 预测模型 + 回测框架

**项目：** 20260002_stock_alpha
**阶段：** Phase 5（Week 13-16）
**日期：** 2026-04-17
**状态：** 待执行

---

## 目标

训练 LightGBM/XGBoost 涨跌预测模型 + 搭建回测框架

---

## 任务清单

### Task 1：模型训练框架
- `src/prediction/model_trainer.py`
- 特征构建（历史特征 → 次日涨跌标签）
- LightGBM 训练 + XGBoost 集成

### Task 2：模型持久化
- `src/prediction/model_persistence.py`
- save/load 模型（pickle）
- 模型版本管理

### Task 3：回测引擎
- `src/backtest/backtest_engine.py`
- 模拟交易 + 收益计算
- 因子 IC 追踪

### Task 4：集成测试
- `tests/test_prediction_model.py`
- `tests/test_backtest.py`
