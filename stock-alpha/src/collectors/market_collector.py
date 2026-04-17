"""
行情数据采集器
- A股全市场股票列表
- 日线OHLCV数据
- 分钟线数据
"""

import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
import logging

from .retry_utils import with_retry

logger = logging.getLogger(__name__)


class MarketCollector:
    """行情数据采集"""

    def __init__(self):
        self.name = "MarketCollector"

    @with_retry(retries=3, delay=2, backoff=2)
    def get_stock_list(self) -> pd.DataFrame:
        """
        获取A股全市场股票列表
        返回：股票代码、名称、交易所等
        """
        df = ak.stock_zh_a_new_em()
        return df

    @with_retry(retries=3, delay=2, backoff=2)
    def get_daily_hist(
        self,
        symbol: str,
        start_date: str,
        end_date: str,
        adjust: str = "",
    ) -> pd.DataFrame:
        """
        采集日线OHLCV数据

        Args:
            symbol: 股票代码，如 "000001"
            start_date: 开始日期，格式 "YYYYMMDD"
            end_date: 结束日期，格式 "YYYYMMDD"
            adjust: "" 无复权, "qfq" 前复权, "hfq" 后复权

        Returns:
            DataFrame: 日期, 开盘, 收盘, 最高, 最低, 成交量, 成交额...
        """
        df = ak.stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust=adjust,
        )
        return df

    @with_retry(retries=3, delay=2, backoff=2)
    def get_minute_hist(
        self,
        symbol: str,
        period: str = "15",
        adjust: str = "",
    ) -> pd.DataFrame:
        """
        采集分钟线数据

        Args:
            symbol: 股票代码
            period: "1"/"5"/"15"/"30"/"60"
            adjust: "" 无复权

        Returns:
            DataFrame
        """
        df = ak.stock_zh_a_hist_min_em(
            symbol=symbol,
            period=period,
            adjust=adjust,
        )
        return df

    def get_recent_daily(
        self,
        symbol: str,
        days: int = 30,
        adjust: str = "",
    ) -> pd.DataFrame:
        """
        便捷方法：采集近N个交易日数据
        """
        end = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=days * 2)).strftime("%Y%m%d")
        return self.get_daily_hist(symbol, start, end, adjust)
