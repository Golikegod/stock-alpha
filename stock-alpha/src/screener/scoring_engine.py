"""
六维评分引擎（第二层）

六个维度评分：
1. 行为面（SLSV羊群效应）
2. 资金面（主力净流入/北向资金）
3. 技术面（RSI/MACD/均线）
4. 基本面（ROE/净利润增速）
5. 情绪面（舆情热度/研报评级）
6. 风险面（波动率/最大回撤）

综合评分 = 加权几何平均
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict
from ..factors.factor_registry import FactorRegistry


class ScoringEngine:
    """六维评分引擎"""

    # 各维度权重（可配置）
    DEFAULT_WEIGHTS = {
        "behavior": 0.25,   # 行为面（SLSV）
        "fund_flow": 0.20,  # 资金面
        "technical": 0.15,  # 技术面
        "basic": 0.20,      # 基本面
        "sentiment": 0.10,  # 情绪面
        "risk": 0.10,       # 风险面
    }

    def __init__(self, weights: Optional[Dict[str, float]] = None):
        self.weights = weights or self.DEFAULT_WEIGHTS
        self.name = "ScoringEngine"

    def score(
        self,
        candidates: pd.DataFrame,
        price_df: pd.DataFrame,
        flow_df: Optional[pd.DataFrame] = None,
        feature_df: Optional[pd.DataFrame] = None,
    ) -> pd.DataFrame:
        """
        对候选股票进行六维评分

        Args:
            candidates: 候选池（含 stock_code）
            price_df: 日线行情
            flow_df: 资金流数据
            feature_df: 预计算的特征（可选）

        Returns:
            包含六维得分和综合得分的 DataFrame
        """
        if len(candidates) == 0:
            return candidates

        df = candidates.copy()

        # === 行为面：SLSV因子 ===
        if flow_df is not None and len(flow_df) > 0:
            slsv = FactorRegistry.create("SLSV")
            slsv_scores = slsv.calculate(price_df, flow_df)
            df["score_behavior"] = df["stock_code"].map(slsv_scores).fillna(0)
        else:
            df["score_behavior"] = 0.0

        # === 资金面：主力净流入率 ===
        if flow_df is not None:
            latest_flow = (
                flow_df.sort_values("trade_date")
                .groupby("stock_code")
                .tail(1)
                .set_index("stock_code")
            )
            if "net_inflow_rate" in latest_flow.columns:
                df["score_fund_flow"] = latest_flow.loc[df["stock_code"]]["net_inflow_rate"].values
            else:
                df["score_fund_flow"] = 0.0
        else:
            df["score_fund_flow"] = 0.0

        # === 技术面：综合技术得分 ===
        df["score_technical"] = self._calc_technical_score(price_df, df["stock_code"])

        # === 基本面：简化评分（待接入财报数据）===
        df["score_basic"] = 0.5  # 占位

        # === 情绪面：舆情热度（待接入）===
        df["score_sentiment"] = 0.5  # 占位

        # === 风险面：波动率（越小越好，取反）===
        df["score_risk"] = self._calc_risk_score(price_df, df["stock_code"])

        # === 综合评分（加权几何平均，避免负数影响）===
        df = self._combine_scores(df)

        # 按综合得分排序
        df = df.sort_values("score_total", ascending=False)

        return df

    def _calc_technical_score(
        self,
        price_df: pd.DataFrame,
        stock_codes: pd.Series,
    ) -> pd.Series:
        """计算技术面得分"""
        scores = pd.Series(0.5, index=stock_codes)

        latest = price_df.sort_values("trade_date").groupby("stock_code").tail(1)
        latest = latest.set_index("stock_code")

        for code in stock_codes:
            if code not in latest.index:
                continue

            row = latest.loc[code]
            score = 0.5

            # RSI 超卖 = 正分（RSI < 30）
            if "RSI_14" in row.index:
                rsi = row["RSI_14"]
                if rsi < 30:
                    score += 0.3
                elif rsi > 70:
                    score -= 0.2

            # MACD 金叉（MACD > Signal）
            if "MACD" in row.index and "MACD_SIGNAL" in row.index:
                if row["MACD"] > row["MACD_SIGNAL"]:
                    score += 0.2

            # 价格在20日均线上方
            if "MA_20d_DIFF" in row.index:
                ma_diff = row["MA_20d_DIFF"]
                score += min(max(ma_diff * 2, -0.3), 0.3)

            scores[code] = max(0, min(1, score))

        return scores

    def _calc_risk_score(
        self,
        price_df: pd.DataFrame,
        stock_codes: pd.Series,
    ) -> pd.Series:
        """计算风险面得分（波动率越低 = 得分越高）"""
        scores = pd.Series(0.5, index=stock_codes)

        lookback = 20
        for code in stock_codes:
            stock_data = price_df[price_df["stock_code"] == code].tail(lookback + 1)
            if len(stock_data) < lookback:
                continue

            returns = stock_data["close"].pct_change().dropna()
            vol = returns.std()

            # 波动率越低，得分越高（0~1）
            # 年化波动率 10%~50% 映射到 1~0
            ann_vol = vol * (252 ** 0.5)
            score = max(0, min(1, 1 - (ann_vol - 0.10) / 0.40))
            scores[code] = score

        return scores

    def _combine_scores(self, df: pd.DataFrame) -> pd.DataFrame:
        """综合六维得分"""
        w = self.weights

        # 标准化到 0~1
        score_cols = [
            "score_behavior", "score_fund_flow",
            "score_technical", "score_basic",
            "score_sentiment", "score_risk"
        ]

        for col in score_cols:
            if col in df.columns:
                lo, hi = df[col].min(), df[col].max()
                if hi > lo:
                    df[col + "_norm"] = (df[col] - lo) / (hi - lo)
                else:
                    df[col + "_norm"] = 0.5
            else:
                df[col + "_norm"] = 0.5

        # 加权几何平均
        df["score_total"] = (
            df["score_behavior_norm"] ** w["behavior"] *
            df["score_fund_flow_norm"] ** w["fund_flow"] *
            df["score_technical_norm"] ** w["technical"] *
            df["score_basic_norm"] ** w["basic"] *
            df["score_sentiment_norm"] ** w["sentiment"] *
            df["score_risk_norm"] ** w["risk"]
        ) ** (1 / sum(w.values()))

        return df
