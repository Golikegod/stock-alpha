"""
日线特征工程
技术面 + 资金面 + 行为面 特征计算
"""

import pandas as pd
import numpy as np
from typing import Optional


class DailyFeatureEngine:
    """日线特征计算引擎"""

    def __init__(self):
        self.name = "DailyFeatureEngine"

    @staticmethod
    def calc_technical_features(df: pd.DataFrame) -> pd.DataFrame:
        """
        计算技术面特征

        Args:
            df: 日线行情，需包含 stock_code/trade_date/open/high/low/close/vol
        Returns:
            包含技术特征的 DataFrame
        """
        df = df.copy()
        df = df.sort_values(["stock_code", "trade_date"])

        # === 收益率序列 ===
        for n in [1, 5, 10, 20]:
            df[f"RET_{n}d"] = df.groupby("stock_code")["close"].pct_change(n)

        # === 波动率 ===
        for n in [5, 10, 20]:
            df[f"VOL_{n}d"] = df.groupby("stock_code")[f"RET_{n}d"].transform(
                lambda x: x.rolling(n, min_periods=3).std()
            )

        # === 成交量变化 ===
        df["VOL_RATIO"] = df.groupby("stock_code")["vol"].transform(
            lambda x: x / x.rolling(20, min_periods=5).mean()
        )

        # === 均线偏离 ===
        for n in [5, 10, 20]:
            ma = df.groupby("stock_code")["close"].transform(
                lambda x: x.rolling(n, min_periods=3).mean()
            )
            df[f"MA_{n}d_DIFF"] = (df["close"] - ma) / ma

        # === RSI（相对强弱指标）===
        def calc_rsi(series, period=14):
            delta = series.diff()
            gain = delta.clip(lower=0).rolling(period).mean()
            loss = (-delta.clip(upper=0)).rolling(period).mean()
            rs = gain / loss.replace(0, np.nan)
            return 100 - (100 / (1 + rs))

        df["RSI_14"] = df.groupby("stock_code")["close"].transform(
            lambda x: calc_rsi(x, 14)
        )

        # === MACD ===
        def calc_macd(series, fast=12, slow=26, signal=9):
            ema_fast = series.ewm(span=fast, adjust=False).mean()
            ema_slow = series.ewm(span=slow, adjust=False).mean()
            macd = ema_fast - ema_slow
            signal_line = macd.ewm(span=signal, adjust=False).mean()
            return macd, signal_line

        macd_series = df.groupby("stock_code")["close"].transform(
            lambda x: calc_macd(x)[0]
        )
        df["MACD"] = macd_series / df["close"]  # 归一化

        # === Bollinger Bands ===
        for n in [20]:
            ma = df.groupby("stock_code")["close"].transform(
                lambda x: x.rolling(n, min_periods=10).mean()
            )
            std = df.groupby("stock_code")["close"].transform(
                lambda x: x.rolling(n, min_periods=10).std()
            )
            df[f"BB_UPPER"] = (ma + 2 * std) / df["close"] - 1
            df[f"BB_LOWER"] = (ma - 2 * std) / df["close"] - 1

        return df

    @staticmethod
    def calc_fund_flow_features(df: pd.DataFrame) -> pd.DataFrame:
        """
        计算资金面特征

        Args:
            df: 资金流数据，需包含 stock_code/trade_date/net_inflow_main/vol/amount
        Returns:
            包含资金流特征的 DataFrame
        """
        df = df.copy()
        df = df.sort_values(["stock_code", "trade_date"])

        # 主力净流入率
        df["INFLOW_RATE"] = df["net_inflow_main"] / df["amount"].replace(0, np.nan)

        # 5日/20日累计主力净流入
        for n in [5, 20]:
            df[f"INFLOW_SUM_{n}d"] = df.groupby("stock_code")["net_inflow_main"].transform(
                lambda x: x.rolling(n, min_periods=3).sum()
            )

        # 资金流向趋势（斜率）
        def slope(series, period=5):
            x = np.arange(period)
            return series.rolling(period).apply(
                lambda y: np.polyfit(x, y, 1)[0] if len(y) == period and not np.isnan(y).any() else np.nan,
                raw=True
            )

        df["INFLOW_SLOPE_5d"] = df.groupby("stock_code")["net_inflow_main"].transform(
            lambda x: slope(x, 5)
        )

        return df

    def build_features(
        self,
        price_df: pd.DataFrame,
        flow_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        """
        构建完整特征集

        Args:
            price_df: 日线行情
            flow_df: 资金流数据（可选）

        Returns:
            包含所有特征的 DataFrame
        """
        df = self.calc_technical_features(price_df)

        if flow_df is not None and len(flow_df) > 0:
            df = df.merge(
                self.calc_fund_flow_features(flow_df),
                on=["stock_code", "trade_date"],
                how="left",
                suffixes=("", "_flow"),
            )

        return df
