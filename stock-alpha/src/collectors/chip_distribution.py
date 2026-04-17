# -*- coding:utf-8 -*-
"""
ChipDistributionCollector - 筹码分布分析
从OHLCV数据推算筹码分布：支撑位/压力位/密集区/获利盘比例
"""
import pandas as pd
import numpy as np
from typing import Dict, List, Optional


class ChipDistributionCollector:
    """
    筹码分布分析器

    筹码分布反映股东持仓成本分布：
    - 筹码密集区 = 大量股份持仓成本集中区域
    - 支撑位 = 底部筹码密集区（大量抄底资金）
    - 压力位 = 顶部筹码密集区（大量解套卖盘）
    - 获利盘比例 = 当前价格以上的筹码占比
    - 套牢盘比例 = 当前价格以下的筹码占比
    """

    def analyze(self, price_df: pd.DataFrame, stock_code: str, lookback: int = 60) -> Dict:
        """
        分析筹码分布

        参数:
            price_df: 包含 stock_code, trade_date, open, high, low, close, volume
            stock_code: 股票代码
            lookback: 回看天数

        返回:
            dict with:
            - chip_density: 筹码密集度评分 (0-1)
            - support_level: 支撑位
            - resistance_level: 压力位
            - profit_ratio: 获利盘比例 (0-1)
            - float_ratio: 筹码浮动比例 (0-1)
            - distribution: 价格区间分布
        """
        stock = price_df[price_df["stock_code"] == stock_code].copy()
        if len(stock) < 10:
            return {}

        stock = stock.sort_values("trade_date").tail(lookback)
        closes = stock["close"].values
        volumes = stock["volume"].values
        highs = stock["high"].values
        lows = stock["low"].values

        if len(closes) < 10:
            return {}

        latest_price = closes[-1]

        # ========== 1. 成本分布估算 ==========
        # 假设成交量分布在最高价-最低价之间
        # 用成交量加权估算筹码分布
        price_ranges = []
        weight_ranges = []
        for i in range(len(stock)):
            h, l, c, v = highs[i], lows[i], closes[i], volumes[i]
            if h > l:
                # 价格区间中心作为筹码成本估算
                mid = (h + l) / 2
                price_ranges.append(mid)
                weight_ranges.append(v)
            else:
                price_ranges.append(c)
                weight_ranges.append(v)

        weights = np.array(weight_ranges)
        weights = weights / weights.sum()

        # ========== 2. 筹码密集区 ==========
        # 计算成交量加权平均成本 (VWAP)
        vwap = np.average(price_ranges, weights=weights)

        # ========== 3. 筹码分散度（密集度） ==========
        # 用标准差计算筹码分散程度
        var = np.average((np.array(price_ranges) - vwap) ** 2, weights=weights)
        std = np.sqrt(var)
        # 变异系数：std/vwap，越小=筹码越集中
        cv = std / vwap if vwap > 0 else 1
        # 转换为密集度评分（cv越小密集度越高）
        chip_density = max(0, min(1, 1 - cv * 2))

        # ========== 4. 获利盘/套牢盘 ==========
        # 高于当前价的筹码=获利盘，低于=套牢盘
        avg_cost = np.array(price_ranges)
        profit_shares = weights[avg_cost < latest_price].sum()
        loss_shares = weights[avg_cost > latest_price].sum()
        profit_ratio = float(profit_shares)
        loss_ratio = float(loss_shares)

        # ========== 5. 支撑位/压力位 ==========
        # 60日低点区域 = 支撑，60日高点区域 = 压力
        low_20pct = np.percentile(lows, 20)
        high_80pct = np.percentile(highs, 80)
        support_level = float(low_20pct)
        resistance_level = float(high_80pct)

        # ========== 6. 浮筹比例（短线活跃度） ==========
        # 最近5日成交量 vs 最近20日均值
        vol_5d = volumes[-5:].mean() if len(volumes) >= 5 else volumes.mean()
        vol_20d = volumes[-20:].mean() if len(volumes) >= 20 else vol_5d
        float_ratio = float(min(1, vol_5d / vol_20d)) if vol_20d > 0 else 0.5

        # ========== 7. 筹码集中方向 ==========
        # 价格在中上部=高位集中，价格在下部=低位集中
        price_pos = (latest_price - lows.min()) / (highs.max() - lows.min()) if highs.max() > lows.min() else 0.5

        # ========== 8. 分布评分 ==========
        score = 0.5

        # 低位集中加分（跌无可跌）
        if price_pos < 0.3 and chip_density > 0.5:
            score += 0.2
        elif price_pos > 0.7:
            score -= 0.15  # 高位集中风险

        # 获利盘适中最好
        if 0.3 < profit_ratio < 0.7:
            score += 0.1
        elif profit_ratio > 0.9:
            score -= 0.15  # 获利盘过重
        elif profit_ratio < 0.1:
            score -= 0.1   # 套牢盘过重

        # 浮筹适中
        if 0.3 < float_ratio < 0.8:
            score += 0.1

        score = max(0, min(1, score))

        # ========== 9. 详细说明 ==========
        details = []
        if price_pos < 0.3:
            details.append("价格处低位区")
        elif price_pos > 0.7:
            details.append("价格处高位区")

        if chip_density > 0.6:
            details.append("筹码高度集中")
        elif chip_density < 0.4:
            details.append("筹码高度分散")

        if profit_ratio > 0.7:
            details.append(f"获利盘重({profit_ratio:.0%})")
        elif profit_ratio < 0.3:
            details.append(f"套牢盘重({profit_ratio:.0%})")

        if float_ratio > 0.7:
            details.append("浮筹活跃，换手充分")
        elif float_ratio < 0.4:
            details.append("筹码稳定，交投清淡")

        # 支撑/压力
        support_pct = (latest_price - support_level) / latest_price * 100
        resistance_pct = (resistance_level - latest_price) / latest_price * 100
        details.append(f"支撑{support_pct:.1f}% 上压力{resistance_pct:.1f}%")

        return {
            "chip_density": round(chip_density, 3),
            "support_level": round(support_level, 2),
            "resistance_level": round(resistance_level, 2),
            "profit_ratio": round(profit_ratio, 3),
            "loss_ratio": round(loss_ratio, 3),
            "float_ratio": round(float_ratio, 3),
            "price_position": round(price_pos, 3),
            "vwap": round(vwap, 2),
            "score": round(score, 3),
            "detail": "；".join(details) if details else "筹码分布中性",
            "signal": "筹码集中" if chip_density > 0.6 else "筹码分散",
        }


if __name__ == "__main__":
    from src.collectors.ashare_collector import AshareCollector
    ac = AshareCollector()
    df = ac.get_daily_hist("600036", count=60)
    df["stock_code"] = "600036"

    cdc = ChipDistributionCollector()
    result = cdc.analyze(df, "600036")
    print("600036 筹码分布:")
    for k, v in result.items():
        print(f"  {k}: {v}")
