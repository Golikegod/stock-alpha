"""
个股六维分析器

对精选股票进行六维度深度分析：
1. 行为面：SLSV因子解读
2. 资金面：主力/北向资金流向
3. 技术面：RSI/MACD/均线/趋势
4. 基本面：ROE/净利润/估值
5. 情绪面：舆情/研报/热度
6. 风险面：波动率/回撤/解禁
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, List
from dataclasses import dataclass, asdict
from ..factors.factor_registry import FactorRegistry


@dataclass
class DimensionScore:
    """单维度得分"""
    name: str
    score: float       # 0~1
    label: str         # 描述性标签
    detail: str        # 详细说明
    signal: str        # 信号：看多/看空/中性


class StockAnalyzer:
    """个股六维分析器"""

    def __init__(self):
        self.name = "StockAnalyzer"

    def analyze(
        self,
        stock_code: str,
        price_df: pd.DataFrame,
        flow_df: Optional[pd.DataFrame] = None,
        feature_df: Optional[pd.DataFrame] = None,
    ) -> Dict:
        """
        完整六维分析

        Returns:
            dict: {
                stock_code, stock_name,
                dimensions: {behavior, fund_flow, technical, basic, sentiment, risk},
                radar_data: [score_behavior, score_fund_flow, ...],
                summary: str,
                risk_warnings: List[str],
            }
        """
        latest_price = self._get_latest_price(price_df, stock_code)

        # 各维度分析
        dim_behavior = self._analyze_behavior(stock_code, price_df, flow_df)
        dim_fund = self._analyze_fund_flow(stock_code, flow_df)
        dim_tech = self._analyze_technical(stock_code, price_df)
        dim_basic = self._analyze_basic(stock_code, price_df, feature_df)
        dim_sentiment = self._analyze_sentiment(stock_code, feature_df)
        dim_risk = self._analyze_risk(stock_code, price_df)

        dimensions = {
            "behavior": dim_behavior,
            "fund_flow": dim_fund,
            "technical": dim_tech,
            "basic": dim_basic,
            "sentiment": dim_sentiment,
            "risk": dim_risk,
        }

        radar = [dim_behavior.score, dim_fund.score, dim_tech.score,
                 dim_basic.score, dim_sentiment.score, dim_risk.score]

        summary = self._generate_summary(stock_code, dimensions, latest_price)
        warnings = self._check_risk_warnings(dimensions, price_df, stock_code)

        return {
            "stock_code": stock_code,
            "latest_price": latest_price,
            "dimensions": dimensions,
            "radar_data": radar,
            "summary": summary,
            "risk_warnings": warnings,
        }

    def _get_latest_price(self, price_df: pd.DataFrame, stock_code: str) -> float:
        latest = price_df[price_df["stock_code"] == stock_code].sort_values("trade_date").tail(1)
        return float(latest["close"].iloc[0]) if len(latest) > 0 else 0.0

    def _analyze_behavior(
        self,
        stock_code: str,
        price_df: pd.DataFrame,
        flow_df: Optional[pd.DataFrame],
    ) -> DimensionScore:
        """行为面分析：SLSV因子"""
        score = 0.5
        detail = ""
        signal = "中性"

        if flow_df is not None and len(flow_df) > 0:
            try:
                slsv = FactorRegistry.create("SLSV")
                slsv_series = slsv.calculate(price_df, flow_df)
                if stock_code in slsv_series.index:
                    score = float((slsv_series[stock_code] + 1) / 2)  # [-1,1] → [0,1]
                    score = max(0, min(1, score))

                    if score > 0.65:
                        signal = "看多"
                        detail = f"SLSV因子得分{score:.2f}，羊群效应看多信号"
                    elif score < 0.35:
                        signal = "看空"
                        detail = f"SLSV因子得分{score:.2f}，羊群效应看空信号"
                    else:
                        detail = f"SLSV因子得分{score:.2f}，无明显方向"
                else:
                    detail = "数据不足，无法计算SLSV"
            except Exception:
                detail = "SLSV计算异常"
        else:
            detail = "资金流数据缺失"

        return DimensionScore(name="行为面", score=score, label=signal, detail=detail, signal=signal)

    def _analyze_fund_flow(
        self,
        stock_code: str,
        flow_df: Optional[pd.DataFrame],
    ) -> DimensionScore:
        """资金面分析"""
        score = 0.5
        detail = ""
        signal = "中性"

        if flow_df is not None and len(flow_df) > 0:
            stock_flow = flow_df[flow_df["stock_code"] == stock_code].sort_values("trade_date").tail(20)
            if len(stock_flow) > 0:
                inflow_sum = stock_flow["net_inflow_main"].sum()
                inflow_rate = stock_flow["net_inflow_main"].mean() / stock_flow["amount"].mean() if "amount" in stock_flow.columns and stock_flow["amount"].mean() > 0 else 0

                # 标准化
                score = max(0, min(1, 0.5 + inflow_rate * 50))

                if inflow_sum > 0:
                    signal = "看多"
                    detail = f"近20日主力净流入{inflow_sum/1e8:.1f}亿，资金呈流入态势"
                else:
                    signal = "看空"
                    detail = f"近20日主力净流出{inflow_sum/1e8:.1f}亿，资金呈流出态势"
            else:
                detail = "无资金流数据"
        else:
            detail = "资金流数据缺失"

        return DimensionScore(name="资金面", score=score, label=signal, detail=detail, signal=signal)

    def _analyze_technical(
        self,
        stock_code: str,
        price_df: pd.DataFrame,
    ) -> DimensionScore:
        """技术面分析"""
        stock_data = price_df[price_df["stock_code"] == stock_code].sort_values("trade_date").tail(60)
        score = 0.5
        detail_parts = []
        signal_list = []

        if len(stock_data) >= 20:
            latest = stock_data.iloc[-1]

            # RSI
            rsi = latest.get("RSI_14", 50)
            if rsi < 30:
                score += 0.15
                detail_parts.append(f"RSI={rsi:.0f}（超卖）")
                signal_list.append("看多")
            elif rsi > 70:
                score -= 0.1
                detail_parts.append(f"RSI={rsi:.0f}（超买）")
                signal_list.append("看空")
            else:
                detail_parts.append(f"RSI={rsi:.0f}")

            # MA偏离
            ma_diff = latest.get("MA_20d_DIFF", 0)
            if ma_diff > 0.05:
                score += 0.1
                detail_parts.append(f"价格在20日均线上方+{ma_diff*100:.1f}%")
                signal_list.append("看多")
            elif ma_diff < -0.05:
                score -= 0.1
                detail_parts.append(f"价格在20日均线下方{ma_diff*100:.1f}%")
                signal_list.append("看空")

            # MACD
            macd = latest.get("MACD", 0)
            if macd > 0:
                score += 0.1
                detail_parts.append("MACD>0（金叉区域）")
                signal_list.append("看多")
            else:
                detail_parts.append("MACD<0（死叉区域）")

            score = max(0, min(1, score))

        signal = "看多" if signal_list.count("看多") > signal_list.count("看空") else "中性"
        detail = "；".join(detail_parts) if detail_parts else "数据不足"

        return DimensionScore(name="技术面", score=score, label=signal, detail=detail, signal=signal)

    def _analyze_basic(
        self,
        stock_code: str,
        price_df: pd.DataFrame,
        feature_df: Optional[pd.DataFrame],
    ) -> DimensionScore:
        """基本面分析（简化版）"""
        # 待接入财报数据
        return DimensionScore(
            name="基本面", score=0.5, label="待接入",
            detail="基本面数据待接入（PE/ROE/净利润增速）", signal="中性"
        )

    def _analyze_sentiment(
        self,
        stock_code: str,
        feature_df: Optional[pd.DataFrame],
    ) -> DimensionScore:
        """情绪面分析"""
        return DimensionScore(
            name="情绪面", score=0.5, label="待接入",
            detail="舆情热度/研报评级待接入", signal="中性"
        )

    def _analyze_risk(
        self,
        stock_code: str,
        price_df: pd.DataFrame,
    ) -> DimensionScore:
        """风险面分析"""
        stock_data = price_df[price_df["stock_code"] == stock_code].sort_values("trade_date").tail(60)
        score = 0.5
        detail = ""
        signal = "中性"

        if len(stock_data) >= 20:
            returns = stock_data["close"].pct_change().dropna()
            vol_20d = returns.tail(20).std()
            ann_vol = vol_20d * (252 ** 0.5)

            # 波动率越低 = 风险越小 = 得分越高
            # 年化波动率 10%~60% → 得分 1~0
            score = max(0, min(1, 1 - (ann_vol - 0.10) / 0.50))

            if ann_vol > 0.40:
                signal = "高波动"
                detail = f"年化波动率{ann_vol*100:.1f}%，风险较高"
            elif ann_vol < 0.20:
                signal = "低波动"
                detail = f"年化波动率{ann_vol*100:.1f}%，风险较低"
            else:
                signal = "中等波动"
                detail = f"年化波动率{ann_vol*100:.1f}%，风险适中"

        return DimensionScore(name="风险面", score=score, label=signal, detail=detail, signal=signal)

    def _generate_summary(
        self,
        stock_code: str,
        dimensions: Dict[str, DimensionScore],
        latest_price: float,
    ) -> str:
        """生成综合研判"""
        signals = [d.signal for d in dimensions.values()]
        bullish = signals.count("看多")
        bearish = signals.count("看空")

        if bullish >= 4:
            verdict = "**强烈看多**"
        elif bullish >= 3:
            verdict = "**谨慎看多**"
        elif bearish >= 3:
            verdict = "**谨慎看空**"
        else:
            verdict = "**中性观望**"

        scores = [d.score for d in dimensions.values()]
        avg_score = np.mean(scores)

        return (
            f"{verdict} | 六维平均得分 {avg_score:.2f} | "
            f"看多维度 {bullish}/6 | 最新价 {latest_price:.2f}"
        )

    def _check_risk_warnings(
        self,
        dimensions: Dict[str, DimensionScore],
        price_df: pd.DataFrame,
        stock_code: str,
    ) -> List[str]:
        """风险警示检查"""
        warnings = []
        stock_data = price_df[price_df["stock_code"] == stock_code].sort_values("trade_date").tail(60)

        if len(stock_data) >= 20:
            # 近20日最大回撤
            peak = stock_data["close"].cummax()
            drawdown = ((stock_data["close"] - peak) / peak).min()
            if drawdown < -0.15:
                warnings.append(f"⚠️ 近60日最大回撤 {drawdown*100:.1f}%")

        if dimensions["technical"].score < 0.25:
            warnings.append("⚠️ 技术面严重超卖")

        if dimensions["risk"].score < 0.25:
            warnings.append("⚠️ 风险面高波动警示")

        return warnings
