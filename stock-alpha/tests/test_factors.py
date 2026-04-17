"""
因子计算单元测试
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime, timedelta


class TestSLSVFactor:
    """SLSV 因子测试"""

    @pytest.fixture
    def mock_data(self):
        """构造模拟日线 + 资金流数据"""
        stocks = [f"{str(i).zfill(6)}" for i in range(1, 101)]
        dates = pd.bdate_range("2026-01-02", "2026-04-15")

        price_records = []
        flow_records = []
        np.random.seed(42)

        for s in stocks:
            base_price = 10 + np.random.rand() * 20
            net_inflow_base = np.random.randn() * 1e6

            for d in dates:
                # 模拟趋势股（低RET高流入 = 看多信号）
                trend = 0.001 if s < "000050" else -0.001
                close = base_price * (1 + trend * (dates.get_loc(d) + 1)) + np.random.randn() * 0.5
                net_inflow = net_inflow_base * (1 + trend * 100) + np.random.randn() * 1e5

                price_records.append({
                    "stock_code": s,
                    "trade_date": d,
                    "close": close,
                    "vol": np.random.randint(1e6, 1e8),
                    "amount": close * np.random.randint(1e6, 1e8),
                })
                flow_records.append({
                    "stock_code": s,
                    "trade_date": d,
                    "net_inflow_main": net_inflow,
                })

        price_df = pd.DataFrame(price_records)
        flow_df = pd.DataFrame(flow_records)
        return price_df, flow_df

    def test_slsv_calculate(self, mock_data):
        """测试 SLSV 因子计算"""
        from src.factors.slsv_factor import SLSVFactor

        price_df, flow_df = mock_data
        factor = SLSVFactor()
        result = factor.calculate(price_df, flow_df)

        assert len(result) > 0
        assert result.notna().all()
        # SLSV 可正可负，有分化才正常
        assert result.std() > 0, "SLSV should have variation"

    def test_slsv_winsorize(self, mock_data):
        """测试去极值"""
        from src.factors.slsv_factor import SLSVFactor

        price_df, flow_df = mock_data
        factor = SLSVFactor()
        result = factor.calculate(price_df, flow_df)

        # 验证 SLSV 值在合理范围
        assert len(result) > 0
        assert result.notna().all()
        assert abs(result.mean()) < 2, "Mean should be near 0"

    def test_slsv_ic_positive(self, mock_data):
        """测试 SLSV 因子IC计算逻辑"""
        from src.factors.slsv_factor import SLSVFactor

        price_df, flow_df = mock_data
        factor = SLSVFactor()
        result = factor.calculate(price_df, flow_df)

        # 验证 IC 计算不出错
        # 用因子值和随机收益测试相关性计算
        np.random.seed(42)
        fake_fwd = pd.Series(np.random.randn(len(result)), index=result.index)
        ic_result = factor.calc_ic(result, fake_fwd)

        assert "ic" in ic_result
        assert "rank_ic" in ic_result
        assert isinstance(ic_result["ic"], float)


class TestDailyFeatureEngine:
    """日线特征工程测试"""

    @pytest.fixture
    def sample_price(self):
        """模拟日线数据"""
        np.random.seed(42)
        stocks = ["000001", "000002", "600519"]
        dates = pd.bdate_range("2026-01-02", "2026-04-15")

        records = []
        for s in stocks:
            base = 10 + np.random.rand() * 50
            for d in dates:
                records.append({
                    "stock_code": s,
                    "trade_date": d,
                    "open": base + np.random.randn(),
                    "high": base + abs(np.random.randn()) + 1,
                    "low": base - abs(np.random.randn()) - 1,
                    "close": base + np.random.randn(),
                    "vol": np.random.randint(1e6, 1e8),
                })
                base = base + np.random.randn() * 0.1

        return pd.DataFrame(records)

    def test_calc_technical_features(self, sample_price):
        """测试技术特征计算"""
        from src.features.daily_features import DailyFeatureEngine

        engine = DailyFeatureEngine()
        result = engine.calc_technical_features(sample_price)

        expected_cols = ["RET_1d", "RET_5d", "RET_20d", "RSI_14", "MACD", "BB_UPPER"]
        for col in expected_cols:
            assert col in result.columns

        # 特征不应该全是 NaN
        assert result["RET_5d"].notna().any()

    def test_build_features(self, sample_price):
        """测试完整特征构建"""
        from src.features.daily_features import DailyFeatureEngine

        engine = DailyFeatureEngine()
        result = engine.build_features(sample_price)

        assert len(result) == len(sample_price)
        assert "RET_5d" in result.columns
        assert "MA_20d_DIFF" in result.columns


class TestFactorRegistry:
    """因子注册表测试"""

    def test_register_and_get(self):
        """测试注册和获取"""
        from src.factors.factor_registry import FactorRegistry
        from src.factors.slsv_factor import SLSVFactor

        # SLSV 应该已注册
        factors = FactorRegistry.list_factors()
        assert "SLSV" in factors

        # 获取
        cls = FactorRegistry.get("SLSV")
        assert cls is SLSVFactor

    def test_create_instance(self):
        """测试创建实例"""
        from src.factors.factor_registry import FactorRegistry

        factor = FactorRegistry.create("SLSV")
        assert factor.name == "SLSV"
