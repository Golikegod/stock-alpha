# -*- coding:utf-8 -*-
"""
ProxyFundamentalsCollector - 用价格数据推导基本面代理指标
无需外部数据源，用ASHARE已有数据计算
"""
import pandas as pd
import numpy as np
from typing import Optional


class ProxyFundamentalsCollector:
    """
    用价格/成交量数据推导基本面代理指标
    - PE代理：使用历史均值回归
    - 成长性：价格动量
    - 稳定性：波动率
    """

    def calculate_from_price(self, price_df: pd.DataFrame, stock_code: str) -> dict:
        """
        从价格数据计算基本面代理指标
        price_df: 包含 stock_code, trade_date, close, volume
        """
        stock = price_df[price_df["stock_code"] == stock_code].copy()
        if len(stock) == 0:
            return {}

        stock = stock.sort_values("trade_date").tail(60)  # 60日数据
        if len(stock) < 10:
            return {}

        close = stock["close"]
        volume = stock["volume"]

        # 1. 价格动量（代理成长性）
        ret_5d = (close.iloc[-1] / close.iloc[-6] - 1) if len(close) > 5 else 0
        ret_20d = (close.iloc[-1] / close.iloc[-21] - 1) if len(close) > 20 else 0
        ret_60d = (close.iloc[-1] / close.iloc[0] - 1) if len(close) > 1 else 0

        # 2. 年化波动率（代理风险）
        daily_returns = close.pct_change().dropna()
        annual_vol = daily_returns.std() * np.sqrt(252)

        # 3. 成交量趋势（代理资金关注度）
        vol_ma5 = volume.iloc[-5:].mean()
        vol_ma20 = volume.iloc[-20:].mean() if len(volume) > 20 else vol_ma5
        vol_ratio = vol_ma5 / vol_ma20 if vol_ma20 > 0 else 1

        # 4. 相对价格位置（PE代理：价格在历史区间位置）
        price_min = close.min()
        price_max = close.max()
        price_pos = (close.iloc[-1] - price_min) / (price_max - price_min) if price_max > price_min else 0.5

        # 5. 趋势强度（代理基本面趋势）
        if len(close) > 20:
            ma5 = close.iloc[-5:].mean()
            ma20 = close.iloc[-20:].mean()
            trend = (ma5 / ma20 - 1) if ma20 > 0 else 0
        else:
            trend = 0

        return {
            "ret_5d": ret_5d,
            "ret_20d": ret_20d,
            "ret_60d": ret_60d,
            "annual_vol": annual_vol,
            "vol_ratio": vol_ratio,
            "price_position": price_pos,  # PE代理：低位=可能被低估
            "trend": trend,
            "price_score": 1 - price_pos,  # 价格低位=基本面得分高
        }

    def score_basic(self, metrics: dict) -> tuple:
        """
        根据代理指标计算基本面得分
        返回: (score 0-1, detail string)
        """
        if not metrics:
            return 0.5, "数据不足"

        score = 0.5
        details = []

        # 价格低位加分
        price_score = metrics.get("price_position", 0.5)
        if price_score < 0.3:
            score += 0.15
            details.append("价格处历史低位，低估值信号")
        elif price_score > 0.7:
            score -= 0.1
            details.append("价格处历史高位，估值偏高")

        # 动量（成长代理）
        ret = metrics.get("ret_20d", 0)
        if ret > 0.05:
            score += 0.1
            details.append("中期动量向上")
        elif ret < -0.05:
            score -= 0.05
            details.append("中期动量走弱")

        # 成交量放大
        vol = metrics.get("vol_ratio", 1)
        if vol > 1.5:
            details.append("成交量放大，资金关注")
        elif vol < 0.7:
            details.append("成交量萎缩")

        # 趋势
        trend = metrics.get("trend", 0)
        if trend > 0.03:
            score += 0.1
            details.append("均线多头排列")
        elif trend < -0.03:
            score -= 0.1
            details.append("均线空头排列")

        # 波动率调整
        vol_val = metrics.get("annual_vol", 0.2)
        if vol_val > 0.4:
            score -= 0.05
            details.append("波动率较高")

        score = max(0, min(1, score))
        detail_str = "；".join(details) if details else "各项指标中性"
        return score, detail_str


if __name__ == "__main__":
    from src.collectors.ashare_collector import AshareCollector
    ac = AshareCollector()
    pf = ProxyFundamentalsCollector()

    df = ac.get_daily_hist("600036", count=60)
    df["stock_code"] = "600036"

    metrics = pf.calculate_from_price(df, "600036")
    print("600036 代理基本面指标:", metrics)

    score, detail = pf.score_basic(metrics)
    print(f"基本面得分: {score:.2f}, {detail}")
