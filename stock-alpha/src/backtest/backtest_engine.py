"""
回测引擎

对选股策略进行历史回测：
- 模拟每日选股 + 持仓
- 计算收益率、夏普比率、最大回撤
- IC 追踪
"""

import pandas as pd
import numpy as np
from typing import List, Optional, Dict
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class BacktestResult:
    """回测结果"""
    total_return: float
    annual_return: float
    sharpe_ratio: float
    max_drawdown: float
    win_rate: float
    total_trades: int
    daily_returns: pd.Series
    equity_curve: pd.Series


@dataclass
class ICResult:
    """因子IC追踪结果"""
    date: str
    factor_name: str
    ic: float
    rank_ic: float


class BacktestEngine:
    """回测引擎"""

    def __init__(self, initial_capital: float = 1000000.0):
        self.initial_capital = initial_capital
        self.name = "BacktestEngine"

    def backtest(
        self,
        picks_history: List[pd.DataFrame],
        price_df: pd.DataFrame,
        holding_days: int = 5,
        position_size: float = 0.1,
    ) -> BacktestResult:
        """
        简单回测：每日等权持仓 N 天

        Args:
            picks_history: 每日选股结果列表（每元素含 stock_code, score_total）
            price_df: 行情数据
            holding_days: 持仓天数
            position_size: 每只股票仓位比例

        Returns:
            BacktestResult
        """
        capital = self.initial_capital
        equity = [capital]
        daily_returns = []
        trade_count = 0

        price_df = price_df.sort_values(["stock_code", "trade_date"])
        dates = sorted(price_df["trade_date"].unique())

        for i, picks in enumerate(picks_history):
            if len(picks) == 0 or i >= len(dates) - holding_days:
                continue

            entry_date = dates[i]
            exit_date = dates[min(i + holding_days, len(dates) - 1)]

            # 当日选股池
            stocks = picks.head(5)["stock_code"].tolist()
            if len(stocks) == 0:
                continue

            # 计算持仓期间收益
            period_returns = []
            for s in stocks:
                stock_data = price_df[
                    (price_df["stock_code"] == s) &
                    (price_df["trade_date"] >= entry_date) &
                    (price_df["trade_date"] <= exit_date)
                ].sort_values("trade_date")

                if len(stock_data) >= 2:
                    entry_price = stock_data.iloc[0]["close"]
                    exit_price = stock_data.iloc[-1]["close"]
                    ret = (exit_price - entry_price) / entry_price
                    period_returns.append(ret)
                    trade_count += 1

            if period_returns:
                avg_ret = np.mean(period_returns)
                daily_returns.append(avg_ret / holding_days)
                capital *= (1 + avg_ret * position_size)

            equity.append(capital)

        if len(dates) == 0:
            return BacktestResult(
                total_return=0.0, annual_return=0.0, sharpe_ratio=0.0,
                max_drawdown=0.0, win_rate=0.0, total_trades=0,
                daily_returns=pd.Series(dtype=float),
                equity_curve=pd.Series(dtype=float),
            )

        if len(equity) > len(dates):
            equity = equity[:len(dates)]
        equity_series = pd.Series(equity, index=dates[:len(equity)])
        returns_series = pd.Series(daily_returns, index=dates[1:1+len(daily_returns)])

        # 计算指标
        total_return = (equity[-1] - self.initial_capital) / self.initial_capital
        n_days = len(dates)
        annual_return = (1 + total_return) ** (252 / n_days) - 1 if n_days > 0 else 0

        # 夏普比率
        if len(returns_series) > 1 and returns_series.std() > 0:
            sharpe = returns_series.mean() / returns_series.std() * np.sqrt(252)
        else:
            sharpe = 0.0

        # 最大回撤
        peak = equity_series.cummax()
        drawdown = (equity_series - peak) / peak
        max_dd = drawdown.min()

        # 胜率
        win_rate = (returns_series > 0).mean() if len(returns_series) > 0 else 0

        return BacktestResult(
            total_return=round(total_return, 4),
            annual_return=round(annual_return, 4),
            sharpe_ratio=round(sharpe, 3),
            max_drawdown=round(max_dd, 4),
            win_rate=round(win_rate, 3),
            total_trades=trade_count,
            daily_returns=returns_series,
            equity_curve=equity_series,
        )

    def calc_ic_series(
        self,
        factor_df: pd.DataFrame,
        forward_return_df: pd.DataFrame,
        factor_col: str = "slsv",
    ) -> List[ICResult]:
        """
        计算因子 IC 时间序列

        Args:
            factor_df: 因子值，含 stock_code/trade_date/{factor_col}
            forward_return_df: 前看收益，含 stock_code/trade_date/return
            factor_col: 因子列名

        Returns:
            List[ICResult]
        """
        ic_results = []

        merged = factor_df.merge(
            forward_return_df,
            on=["stock_code", "trade_date"],
            how="inner",
        ).dropna()

        for date, group in merged.groupby("trade_date"):
            if len(group) < 10:
                continue

            f = group[factor_col]
            r = group["return"]

            if f.std() == 0 or r.std() == 0:
                continue

            ic = f.corr(r)
            rank_ic = f.rank().corr(r.rank())

            ic_results.append(ICResult(
                date=str(date),
                factor_name=factor_col,
                ic=round(float(ic), 4),
                rank_ic=round(float(rank_ic), 4),
            ))

        return ic_results

    def format_backtest_report(self, result: BacktestResult) -> str:
        """格式化回测报告"""
        lines = [
            "# 📊 回测报告",
            "",
            f"**回测日期：** {datetime.now().strftime('%Y-%m-%d')}",
            f"**初始资金：** ¥{self.initial_capital:,.0f}",
            "",
            "---\n",
            "## 核心指标\n",
            f"| 指标 | 数值 |",
            f"|------|------|",
            f"| 总收益率 | `{result.total_return*100:+.2f}%` |",
            f"| 年化收益率 | `{result.annual_return*100:+.2f}%` |",
            f"| 夏普比率 | `{result.sharpe_ratio:.3f}` |",
            f"| 最大回撤 | `{result.max_drawdown*100:.2f}%` |",
            f"| 胜率 | `{result.win_rate*100:.1f}%` |",
            f"| 总交易次数 | `{result.total_trades}` |",
            "",
        ]

        if len(result.equity_curve) > 1:
            lines.append(
                f"**最终资产：** ¥{result.equity_curve.iloc[-1]:,.0f}"
            )

        return "\n".join(lines)
