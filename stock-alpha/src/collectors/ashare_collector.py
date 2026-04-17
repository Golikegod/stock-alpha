# -*- coding:utf-8 -*-
"""
AshareCollector - 新浪+腾讯双源实时行情
基于 Ashare: https://github.com/mpquant/Ashare
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from Ashare import get_price
import pandas as pd
from datetime import datetime


class AshareCollector:
    """Ashare 实时行情采集器"""

    MARKET_PREFIX = {
        "000": "sz",  # 深圳
        "002": "sz",  # 深圳
        "300": "sz",  # 创业板
        "600": "sh",  # 上海
        "601": "sh",  # 上海
        "603": "sh",  # 上海
        "688": "sh",  # 科创板
    }

    def _code_to_ashare(self, code: str) -> str:
        """将 600036 转换为 sh600036，000001 转换为 sz000001"""
        prefix = code[:3]
        market = self.MARKET_PREFIX.get(prefix, "sz")
        return f"{market}{code}"

    def get_daily_hist(self, code: str, start_date: str = None, end_date: str = None, count: int = 30) -> pd.DataFrame:
        """
        获取日线历史数据
        code: 股票代码如 600036
        start_date: YYYYMMDD
        end_date: YYYYMMDD
        count: 获取最近N天
        """
        ashare_code = self._code_to_ashare(code)

        # 转换日期格式 YYYYMMDD -> YYYY-MM-DD
        if end_date and len(end_date) == 8:
            end_date = f"{end_date[:4]}-{end_date[4:6]}-{end_date[6:8]}"

        df = get_price(ashare_code, frequency='1d', count=count)
        if df is None or df.empty:
            return pd.DataFrame()

        # Ashare 返回: index=date, columns=[open,high,low,close,volume]
        df = df.reset_index()
        df.columns = ["trade_date", "open", "high", "low", "close", "volume"]
        df["trade_date"] = pd.to_datetime(df["trade_date"])

        # 过滤日期范围
        if start_date:
            start_dt = pd.to_datetime(f"{start_date[:4]}-{start_date[4:6]}-{start_date[6:8]}")
            df = df[df["trade_date"] >= start_dt]
        if end_date:
            end_dt = pd.to_datetime(end_date)
            df = df[df["trade_date"] <= end_dt]

        return df

    def get_realtime(self, code: str) -> dict:
        """获取单只股票实时行情（最新价）"""
        ashare_code = self._code_to_ashare(code)
        df = get_price(ashare_code, frequency='1d', count=1)
        if df is None or df.empty:
            return {}
        row = df.iloc[-1]
        return {
            "code": code,
            "date": str(df.index[-1].date()),
            "close": float(row["close"]),
            "open": float(row["open"]),
            "high": float(row["high"]),
            "low": float(row["low"]),
            "volume": float(row["volume"]),
        }


if __name__ == "__main__":
    c = AshareCollector()
    print("=== 测试上证指数 ===")
    df = c.get_daily_hist("000001", count=3)
    print(df)

    print("\n=== 测试招商银行 ===")
    df = c.get_daily_hist("600036", count=3)
    print(df)

    print("\n=== 测试实时 ===")
    print(c.get_realtime("600036"))
