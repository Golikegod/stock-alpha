"""
资金流数据采集器
- 主力资金流
- 北向资金
- 融资融券
"""

import akshare as ak
import pandas as pd
from typing import Optional
import logging

from .retry_utils import with_retry

logger = logging.getLogger(__name__)


class FundFlowCollector:
    """资金流数据采集"""

    def __init__(self):
        self.name = "FundFlowCollector"

    @with_retry(retries=3, delay=2, backoff=2)
    def get_individual_fund_flow(self, symbol: str) -> pd.DataFrame:
        """获取个股主力资金流（5日/10日/20日）"""
        df = ak.stock_individual_fund_flow(stock=symbol)
        return df

    @with_retry(retries=3, delay=2, backoff=2)
    def get_individual_fund_flow_rank(self, market: str = "北向资金") -> pd.DataFrame:
        """获取资金流排名榜"""
        df = ak.stock_individual_fund_flow_rank(indicator=market)
        return df

    @with_retry(retries=3, delay=2, backoff=2)
    def get_north_bound_fund_flow(self) -> pd.DataFrame:
        """获取北向资金历史流向（沪深港通）"""
        df = ak.stock_hsgt_fund_flow_summary_em()
        return df

    @with_retry(retries=3, delay=2, backoff=2)
    def get_margin_detail(self, symbol: str, date: str) -> pd.DataFrame:
        """获取融资融券明细"""
        df = ak.stock_margin_detail(symbol=symbol, start_date=date, end_date=date)
        return df
