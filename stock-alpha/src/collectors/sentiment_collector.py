"""
舆情数据采集器
- 新闻资讯
- 公告数据
"""

import akshare as ak
import pandas as pd
from datetime import datetime, timedelta
from typing import List, Optional
import logging

from .retry_utils import with_retry

logger = logging.getLogger(__name__)


class SentimentCollector:
    """舆情数据采集"""

    def __init__(self):
        self.name = "SentimentCollector"

    @with_retry(retries=3, delay=2, backoff=2)
    def get_stock_news(self, symbol: str) -> pd.DataFrame:
        """获取个股新闻资讯"""
        df = ak.stock_news_em(symbol=symbol)
        return df

    @with_retry(retries=3, delay=2, backoff=2)
    def get_stock_notice(self, symbol: str) -> pd.DataFrame:
        """获取个股公告"""
        df = ak.stock_notice_report(symbol=symbol)
        return df

    @with_retry(retries=3, delay=2, backoff=2)
    def get_hot_rank(self) -> pd.DataFrame:
        """获取热门股票排行（舆情热度）"""
        df = ak.stock_hot_rank_em()
        return df

    @with_retry(retries=3, delay=2, backoff=2)
    def get_recent_news(self, days: int = 3) -> pd.DataFrame:
        """获取近期市场新闻"""
        df = ak.stock_news_cninfo()
        return df
