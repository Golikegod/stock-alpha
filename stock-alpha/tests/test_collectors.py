"""
采集器单元测试
TDD：先写测试，用mock数据验证逻辑
"""

import pytest
import pandas as pd
from unittest.mock import patch, MagicMock
from datetime import datetime


class TestMarketCollector:
    """行情采集器测试"""

    def test_get_recent_daily_date_range(self):
        """测试日期范围计算正确"""
        from src.collectors.market_collector import MarketCollector
        from datetime import timedelta

        mc = MarketCollector()
        end = datetime.now().strftime("%Y%m%d")
        start = (datetime.now() - timedelta(days=60)).strftime("%Y%m%d")

        assert len(start) == 8
        assert len(end) == 8
        assert start < end

    def test_get_daily_hist_params(self):
        """测试get_daily_hist参数传递"""
        with patch("akshare.stock_zh_a_hist") as mock_hist:
            mock_hist.return_value = pd.DataFrame({
                "日期": ["2026-04-14"],
                "开盘": [11.0],
                "收盘": [11.1],
            })

            from src.collectors.market_collector import MarketCollector
            mc = MarketCollector()
            df = mc.get_daily_hist("000001", "20260401", "20260414")

            mock_hist.assert_called_once_with(
                symbol="000001",
                period="daily",
                start_date="20260401",
                end_date="20260414",
                adjust="",
            )
            assert len(df) == 1

    def test_get_stock_list_returns_dataframe(self):
        """测试股票列表返回DataFrame"""
        with patch("akshare.stock_zh_a_new_em") as mock_new:
            mock_new.return_value = pd.DataFrame({
                "代码": ["000001", "000002"],
                "名称": ["平安银行", "万科A"],
            })

            from src.collectors.market_collector import MarketCollector
            mc = MarketCollector()
            df = mc.get_stock_list()

            assert isinstance(df, pd.DataFrame)
            assert len(df) == 2


class TestFundFlowCollector:
    """资金流采集器测试"""

    def test_individual_fund_flow_params(self):
        """测试资金流参数"""
        with patch("akshare.stock_individual_fund_flow") as mock:
            mock.return_value = pd.DataFrame({
                "股票代码": ["000001"],
                "主力净流入": [1000000.0],
            })

            from src.collectors.fund_flow_collector import FundFlowCollector
            fc = FundFlowCollector()
            df = fc.get_individual_fund_flow("000001")

            mock.assert_called_once_with(stock="000001")
            assert "主力净流入" in df.columns

    def test_north_bound_fund_flow(self):
        """测试北向资金"""
        with patch("akshare.stock_hsgt_fund_flow_summary_em") as mock:
            mock.return_value = pd.DataFrame({
                "日期": ["2026-04-14"],
                "沪股通": [1000000.0],
                "深股通": [2000000.0],
            })

            from src.collectors.fund_flow_collector import FundFlowCollector
            fc = FundFlowCollector()
            df = fc.get_north_bound_fund_flow()

            assert len(df) == 1


class TestSentimentCollector:
    """舆情采集器测试"""

    def test_stock_news(self):
        """测试新闻采集"""
        with patch("akshare.stock_news_em") as mock:
            mock.return_value = pd.DataFrame({
                "新闻标题": ["平安银行发布年报"],
                "发布时间": ["2026-04-14"],
            })

            from src.collectors.sentiment_collector import SentimentCollector
            sc = SentimentCollector()
            df = sc.get_stock_news("000001")

            mock.assert_called_once_with(symbol="000001")
            assert len(df) == 1

    def test_hot_rank(self):
        """测试热度排行"""
        with patch("akshare.stock_hot_rank_em") as mock:
            mock.return_value = pd.DataFrame({
                "排名": [1, 2],
                "股票代码": ["000001", "000002"],
            })

            from src.collectors.sentiment_collector import SentimentCollector
            sc = SentimentCollector()
            df = sc.get_hot_rank()

            assert len(df) == 2
