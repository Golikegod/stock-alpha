"""
Phase 5 预测模型 + 回测测试
"""

import pytest
import pandas as pd
import numpy as np
import tempfile
from datetime import datetime


class TestModelPersistence:
    """模型持久化测试"""

    @pytest.fixture
    def temp_persistence(self, tmp_path):
        from src.prediction.model_persistence import ModelPersistence
        return ModelPersistence(model_dir=str(tmp_path / "models"))

    def test_save_and_load_model(self, temp_persistence):
        """测试模型保存和加载"""
        model_data = {"weight": 0.5, "bias": 0.1}

        version = temp_persistence.save_model(
            model=model_data,
            model_name="test_model",
            model_type="rule",
            metrics={"accuracy": 0.75},
            feature_names=["ret_5d", "rsi"],
        )

        assert version.startswith("v001_")
        # version is like "v001_20260417"
        loaded = temp_persistence.load_model("test_model", version)
        assert loaded["weight"] == 0.5

    def test_list_versions(self, temp_persistence):
        """测试版本列表"""
        for i in range(3):
            temp_persistence.save_model(
                model={"v": i},
                model_name="test_model",
                model_type="rule",
                metrics={},
                feature_names=[],
            )

        versions = temp_persistence.list_versions("test_model")
        assert len(versions) == 3

    def test_get_latest(self, temp_persistence):
        """测试获取最新版本"""
        temp_persistence.save_model(
            model={"v": 1},
            model_name="test_model",
            model_type="rule",
            metrics={},
            feature_names=[],
        )
        import time; time.sleep(0.01)
        version2 = temp_persistence.save_model(
            model={"v": 2},
            model_name="test_model",
            model_type="rule",
            metrics={},
            feature_names=[],
        )

        latest = temp_persistence.get_latest("test_model")
        assert latest["version"] == version2


class TestModelTrainer:
    """模型训练器测试"""

    @pytest.fixture
    def mock_price_data(self):
        np.random.seed(42)
        stocks = [f"{str(i).zfill(6)}" for i in range(1, 51)]
        dates = pd.bdate_range("2026-01-02", "2026-04-15")

        records = []
        for s in stocks:
            base = 10 + np.random.rand() * 20
            for d in dates:
                records.append({
                    "stock_code": s,
                    "trade_date": d,
                    "close": base + np.random.randn() * 0.5,
                    "vol": np.random.randint(1e6, 1e8),
                })
        return pd.DataFrame(records)

    def test_build_label(self, mock_price_data):
        """测试标签构建"""
        from src.prediction.model_trainer import ModelTrainer

        with tempfile.TemporaryDirectory() as tmp:
            trainer = ModelTrainer(model_dir=tmp)
            labels = trainer.build_label(mock_price_data, forward_days=1, threshold=0.005)

        assert "label" in labels.columns
        assert labels["label"].isin([0, 1, 2]).all()
        assert labels["label"].nunique() >= 2

    def test_prepare_features(self, mock_price_data):
        """测试特征构建"""
        from src.prediction.model_trainer import ModelTrainer

        with tempfile.TemporaryDirectory() as tmp:
            trainer = ModelTrainer(model_dir=tmp)
            features = trainer.prepare_features(mock_price_data)

        expected_cols = ["RET_1d", "RET_5d", "RET_20d", "RSI_14"]
        for col in expected_cols:
            assert col in features.columns

    def test_train_produces_result(self, mock_price_data):
        """测试训练产生结果"""
        from src.prediction.model_trainer import ModelTrainer

        with tempfile.TemporaryDirectory() as tmp:
            trainer = ModelTrainer(model_dir=tmp)

            labels = trainer.build_label(mock_price_data, forward_days=1, threshold=0.005)
            features = trainer.prepare_features(mock_price_data)

            result = trainer.train(
                features_df=features,
                labels_df=labels,
                model_name="test_train",
                model_type="rule",
            )

        assert result.version.startswith("v001_")
        assert "accuracy" in result.metrics
        assert result.feature_importance is not None


class TestBacktestEngine:
    """回测引擎测试"""

    @pytest.fixture
    def mock_picks_and_prices(self):
        np.random.seed(42)
        dates = list(pd.bdate_range("2026-03-01", "2026-04-15"))

        # 每日选股
        picks_history = []
        for d in dates[:-5]:
            picks = pd.DataFrame({
                "stock_code": [f"{str(i).zfill(6)}" for i in range(1, 6)],
                "score_total": list(np.arange(5) * 0.1 + 0.5),
            })
            picks_history.append(picks)

        # 行情
        stocks = [f"{str(i).zfill(6)}" for i in range(1, 51)]
        price_records = []
        for s in stocks:
            base = 10.0
            for d in dates:
                price_records.append({
                    "stock_code": s,
                    "trade_date": d,
                    "close": base * (1 + np.random.randn() * 0.01),
                })

        return picks_history, pd.DataFrame(price_records)

    def test_backtest_runs(self, mock_picks_and_prices):
        """测试回测能运行"""
        from src.backtest.backtest_engine import BacktestEngine

        picks, prices = mock_picks_and_prices
        engine = BacktestEngine(initial_capital=1000000)

        result = engine.backtest(picks, prices, holding_days=3)

        assert hasattr(result, "total_return")
        assert hasattr(result, "sharpe_ratio")
        assert hasattr(result, "max_drawdown")
        assert len(result.equity_curve) > 0

    def test_backtest_no_picks(self):
        """测试空选股池"""
        from src.backtest.backtest_engine import BacktestEngine

        engine = BacktestEngine()
        # 传入空 DataFrame 但要有正确的列
        empty_prices = pd.DataFrame(columns=["stock_code", "trade_date", "close"])
        result = engine.backtest([], empty_prices)

        assert result.total_trades == 0
        assert result.total_return == 0

    def test_ic_calculation(self):
        """测试IC计算"""
        from src.backtest.backtest_engine import BacktestEngine

        dates = pd.date_range("2026-03-01", periods=10).tolist()
        factor_data = []
        fwd_data = []
        for d in dates:
            for s in ["001", "002", "003"]:
                factor_data.append({"stock_code": s, "trade_date": d, "slsv": np.random.randn()})
                fwd_data.append({"stock_code": s, "trade_date": d, "return": np.random.randn() * 0.01})

        factor_df = pd.DataFrame(factor_data)
        fwd_df = pd.DataFrame(fwd_data)

        engine = BacktestEngine()
        ic_results = engine.calc_ic_series(factor_df, fwd_df, "slsv")

        assert len(ic_results) >= 0
        assert all(hasattr(r, "ic") for r in ic_results)
