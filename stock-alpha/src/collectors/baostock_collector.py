"""
baostock 数据采集器
- A股日线OHLCV数据（稳定，免费，无需Key）
"""

import baostock as bs
import pandas as pd
import socket
from datetime import datetime
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class BaostockCollector:
    """baostock 日线数据采集"""

    def __init__(self):
        self.name = "BaostockCollector"
        self._logged_in = False

    def _ensure_login(self):
        if not self._logged_in:
            bs.login()
            self._logged_in = True

    def _logout(self):
        if self._logged_in:
            bs.logout()
            self._logged_in = False

    def _format_date(self, d: str) -> str:
        """YYYYMMDD → YYYY-MM-DD"""
        if len(d) == 8 and d.isdigit():
            return f"{d[:4]}-{d[4:6]}-{d[6:8]}"
        return d

    def get_daily_hist(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        adjust: str = "",
    ) -> pd.DataFrame:
        """
        获取日线历史数据
        symbol: 股票代码如 "600036" 或 "000001"
        start_date: YYYYMMDD 或 YYYY-MM-DD
        end_date: YYYYMMDD 或 YYYY-MM-DD
        adjust: qfq/hfq（baostock免费版不复权）
        """
        self._ensure_login()

        # 转换代码格式
        code = symbol.lower()
        if not code.startswith("sh.") and not code.startswith("sz."):
            code = "sh." + code if symbol.startswith("6") else "sz." + code

        # 转换日期格式
        sd = self._format_date(start_date)
        ed = self._format_date(end_date)

        rs = bs.query_history_k_data_plus(
            code,
            "date,open,high,low,close,volume,amount",
            start_date=sd,
            end_date=ed,
            frequency="d",
        )

        data = []
        while rs.error_code == "0" and rs.next():
            data.append(rs.get_row_data())

        if not data:
            return pd.DataFrame()

        df = pd.DataFrame(data, columns=["trade_date", "open", "high", "low", "close", "vol", "amount"])

        # 转换类型
        for col in ["open", "high", "low", "close"]:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df["vol"] = pd.to_numeric(df["vol"], errors="coerce").fillna(0).astype(int)
        df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0)

        # 转换日期格式
        df["trade_date"] = pd.to_datetime(df["trade_date"])

        # 过滤停牌数据
        df = df[df["vol"] > 0].copy()

        return df

    def get_stock_list(self) -> pd.DataFrame:
        """获取A股股票列表（使用akshare更全）"""
        import akshare as ak
        return ak.stock_zh_a_new_em()

    def __del__(self):
        self._logout()
