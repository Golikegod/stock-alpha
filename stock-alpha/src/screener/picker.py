"""
精选输出器（第三层）

输出 5-10 只精选股票，附带：
- 核心逻辑说明
- 各维度评分雷达
- 操作建议（买入区间/目标价/止损）
"""

import pandas as pd
from typing import Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class PickResult:
    """精选结果"""
    rank: int
    stock_code: str
    stock_name: str
    catalyst: str  # 入池逻辑
    score_total: float
    score_behavior: float
    score_fund_flow: float
    score_technical: float
    score_basic: float
    score_sentiment: float
    score_risk: float
    latest_price: float
    target_price: float  # 目标价（待计算）
    stop_loss: float    # 止损价
    action: str          # 操作建议：强烈买入/买入/观望
    confidence: str      # 置信度：高/中/低


class StockPicker:
    """精选输出器"""

    # 目标收益和止损比例
    TARGET_RETURN = 0.10   # 目标收益 10%
    STOP_LOSS = 0.05       # 止损 5%

    def __init__(self, top_n: int = 10):
        self.top_n = top_n
        self.name = "StockPicker"

    def pick(
        self,
        scored_df: pd.DataFrame,
        price_df: Optional[pd.DataFrame] = None,
    ) -> List[PickResult]:
        """
        精选 Top N 股票

        Args:
            scored_df: 六维评分后的股票池
            price_df: 最新行情（用于获取现价）

        Returns:
            List[PickResult]
        """
        if len(scored_df) == 0:
            return []

        # 取 Top N
        top = scored_df.head(self.top_n).copy()

        # 获取最新价格
        latest_prices = {}
        if price_df is not None:
            latest_prices = (
                price_df.sort_values("trade_date")
                .groupby("stock_code")
                .tail(1)
                .set_index("stock_code")["close"]
                .to_dict()
            )

        results = []
        for rank, (_, row) in enumerate(top.iterrows(), 1):
            code = str(row["stock_code"])
            latest_price = latest_prices.get(code, row.get("close", 0))
            target = latest_price * (1 + self.TARGET_RETURN) if latest_price else 0
            stop = latest_price * (1 - self.STOP_LOSS) if latest_price else 0

            # 操作建议
            score = row.get("score_total", 0.5)
            if score >= 0.7:
                action = "强烈买入"
                confidence = "高"
            elif score >= 0.5:
                action = "买入"
                confidence = "中"
            else:
                action = "观望"
                confidence = "低"

            results.append(PickResult(
                rank=rank,
                stock_code=code,
                stock_name=row.get("stock_name", code),
                catalyst=row.get("catalyst_types", row.get("catalyst", "")),
                score_total=round(score, 3),
                score_behavior=round(row.get("score_behavior_norm", row.get("score_behavior", 0)), 3),
                score_fund_flow=round(row.get("score_fund_flow_norm", row.get("score_fund_flow", 0)), 3),
                score_technical=round(row.get("score_technical_norm", row.get("score_technical", 0)), 3),
                score_basic=round(row.get("score_basic_norm", row.get("score_basic", 0)), 3),
                score_sentiment=round(row.get("score_sentiment_norm", row.get("score_sentiment", 0)), 3),
                score_risk=round(row.get("score_risk_norm", row.get("score_risk", 0)), 3),
                latest_price=round(latest_price, 2) if latest_price else 0,
                target_price=round(target, 2) if target else 0,
                stop_loss=round(stop, 2) if stop else 0,
                action=action,
                confidence=confidence,
            ))

        return results

    def format_report(self, picks: List[PickResult]) -> str:
        """
        格式化输出报告

        Returns:
            Markdown 格式报告
        """
        if not picks:
            return "## 📊 今日精选股票池（无）\n\n无符合条件的股票。"

        lines = [
            f"## 📊 今日精选股票池（{len(picks)}只）",
            f"\n生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}",
            "\n---\n",
        ]

        for p in picks:
            emoji = "🟢" if p.action == "强烈买入" else "🔵" if p.action == "买入" else "⚪"
            lines.append(
                f"### {emoji} {p.rank}. {p.stock_name}（{p.stock_code}）"
            )
            lines.append(f"**操作：** `{p.action}` | 置信度：**{p.confidence}**")
            lines.append(f"**综合评分：** `{p.score_total}`")
            lines.append("")
            lines.append("| 维度 | 得分 |")
            lines.append("|------|------|")
            lines.append(f"| 行为面(SLSV) | `{p.score_behavior}` |")
            lines.append(f"| 资金面 | `{p.score_fund_flow}` |")
            lines.append(f"| 技术面 | `{p.score_technical}` |")
            lines.append(f"| 基本面 | `{p.score_basic}` |")
            lines.append(f"| 情绪面 | `{p.score_sentiment}` |")
            lines.append(f"| 风险面 | `{p.score_risk}` |")
            lines.append("")
            if p.latest_price:
                lines.append(
                    f"**最新价：** `{p.latest_price}` | "
                    f"**目标价：** `{p.target_price}` | "
                    f"**止损：** `{p.stop_loss}`"
                )
            lines.append(f"**利好催化：** {p.catalyst}")
            lines.append("\n---\n")

        return "\n".join(lines)

    def to_dataframe(self, picks: List[PickResult]) -> pd.DataFrame:
        """转为 DataFrame（便于后续处理）"""
        if not picks:
            return pd.DataFrame()
        return pd.DataFrame([asdict(p) for p in picks])
