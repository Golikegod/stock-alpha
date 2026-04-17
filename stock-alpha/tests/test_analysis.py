"""
Phase 4 分析引擎测试
"""

import pytest
import pandas as pd
import numpy as np
from datetime import datetime


class TestStockAnalyzer:
    """个股分析器测试"""

    @pytest.fixture
    def sample_data(self):
        np.random.seed(42)
        stocks = ["000001", "000002"]
        dates = pd.bdate_range("2026-03-01", "2026-04-15")

        price_records = []
        flow_records = []
        for s in stocks:
            base = 10 + np.random.rand() * 20
            for d in dates:
                price_records.append({
                    "stock_code": s,
                    "trade_date": d,
                    "close": base + np.random.randn(),
                    "open": base + np.random.randn(),
                    "high": base + abs(np.random.randn()) + 1,
                    "low": base - abs(np.random.randn()) - 1,
                    "vol": np.random.randint(1e6, 1e8),
                    "amount": np.random.randint(1e7, 1e9),
                    "RSI_14": 40 + np.random.rand() * 30,
                    "MACD": -0.5 + np.random.rand(),
                    "MA_20d_DIFF": -0.1 + np.random.rand() * 0.3,
                })
                flow_records.append({
                    "stock_code": s,
                    "trade_date": d,
                    "net_inflow_main": np.random.randn() * 1e6,
                    "amount": np.random.randint(1e7, 1e9),
                })

        return pd.DataFrame(price_records), pd.DataFrame(flow_records)

    def test_analyze_returns_dict(self, sample_data):
        """测试分析返回结构"""
        from src.analysis.stock_analyzer import StockAnalyzer

        price_df, flow_df = sample_data
        analyzer = StockAnalyzer()
        result = analyzer.analyze("000001", price_df, flow_df)

        assert "stock_code" in result
        assert "dimensions" in result
        assert "radar_data" in result
        assert "summary" in result
        assert len(result["dimensions"]) == 6

    def test_analyze_radar_scores(self, sample_data):
        """测试雷达数据"""
        from src.analysis.stock_analyzer import StockAnalyzer

        price_df, flow_df = sample_data
        analyzer = StockAnalyzer()
        result = analyzer.analyze("000001", price_df, flow_df)

        radar = result["radar_data"]
        assert len(radar) == 6
        assert all(0 <= s <= 1 for s in radar)

    def test_dimension_score_has_required_fields(self, sample_data):
        """测试维度得分包含必要字段"""
        from src.analysis.stock_analyzer import StockAnalyzer

        price_df, flow_df = sample_data
        analyzer = StockAnalyzer()
        result = analyzer.analyze("000001", price_df, flow_df)

        for key, dim in result["dimensions"].items():
            assert hasattr(dim, "name")
            assert hasattr(dim, "score")
            assert hasattr(dim, "label")
            assert hasattr(dim, "detail")
            assert 0 <= dim.score <= 1


class TestProbaPredictor:
    """概率预测器测试"""

    def test_rule_based_predict(self):
        """测试规则预测"""
        from src.prediction.proba_predictor import ProbaPredictor

        predictor = ProbaPredictor()
        features = pd.Series({
            "behavior": 0.8,
            "fund_flow": 0.75,
            "technical": 0.7,
            "basic": 0.7,
            "sentiment": 0.7,
            "risk": 0.6,
        })

        result = predictor.predict("000001", features)

        assert result.stock_code == "000001"
        assert abs(result.prob_up + result.prob_down + result.prob_neutral - 1.0) < 0.001
        # 高分情况下上涨概率应大于下跌概率
        assert result.prob_up > result.prob_down

    def test_probabilities_normalize(self):
        """测试概率归一化"""
        from src.prediction.proba_predictor import ProbaPredictor

        predictor = ProbaPredictor()

        for scores in [
            {"behavior": 0.8, "fund_flow": 0.8, "technical": 0.8, "basic": 0.8, "sentiment": 0.8, "risk": 0.8},
            {"behavior": 0.2, "fund_flow": 0.2, "technical": 0.2, "basic": 0.2, "sentiment": 0.2, "risk": 0.2},
            {"behavior": 0.5, "fund_flow": 0.5, "technical": 0.5, "basic": 0.5, "sentiment": 0.5, "risk": 0.5},
        ]:
            features = pd.Series(scores)
            result = predictor.predict("TEST", features)
            total = result.prob_up + result.prob_down + result.prob_neutral
            assert abs(total - 1.0) < 0.001, f"Probs don't sum to 1: {total}"


class TestReportFormatter:
    """报告格式化测试"""

    def test_format_single_report(self):
        """测试单股报告格式化"""
        from src.analysis.stock_analyzer import DimensionScore
        from src.analysis.report_formatter import ReportFormatter

        analysis = {
            "stock_code": "000001",
            "latest_price": 11.55,
            "dimensions": {
                "behavior": DimensionScore("行为面", 0.72, "看多", "SLSV看多信号", "看多"),
                "fund_flow": DimensionScore("资金面", 0.65, "看多", "主力净流入", "看多"),
                "technical": DimensionScore("技术面", 0.55, "中性", "RSI适中", "中性"),
                "basic": DimensionScore("基本面", 0.50, "待接入", "数据待接入", "中性"),
                "sentiment": DimensionScore("情绪面", 0.50, "待接入", "数据待接入", "中性"),
                "risk": DimensionScore("风险面", 0.60, "低波动", "风险可控", "低波动"),
            },
            "radar_data": [0.72, 0.65, 0.55, 0.50, 0.50, 0.60],
            "summary": "**谨慎看多** | 六维平均得分 0.59 | 看多维度 2/6 | 最新价 11.55",
            "risk_warnings": [],
        }

        formatter = ReportFormatter()
        report = formatter.format_single_report(analysis)

        assert "000001" in report
        assert "六维分析报告" in report
        assert "行为面" in report
        assert "SLSV" in report

    def test_format_batch_report(self):
        """测试批量报告格式化"""
        from src.analysis.stock_analyzer import DimensionScore
        from src.analysis.report_formatter import ReportFormatter

        analyses = [
            {
                "stock_code": "000001",
                "latest_price": 11.55,
                "dimensions": {k: DimensionScore(k, 0.5, "中性", "", "中性") for k in
                               ["behavior", "fund_flow", "technical", "basic", "sentiment", "risk"]},
                "radar_data": [0.5] * 6,
                "summary": "中性",
                "risk_warnings": [],
            },
            {
                "stock_code": "000002",
                "latest_price": 8.20,
                "dimensions": {k: DimensionScore(k, 0.7, "看多", "", "看多") for k in
                               ["behavior", "fund_flow", "technical", "basic", "sentiment", "risk"]},
                "radar_data": [0.7] * 6,
                "summary": "谨慎看多",
                "risk_warnings": [],
            },
        ]

        formatter = ReportFormatter()
        report = formatter.format_batch_report(analyses)

        assert "精选股票池" in report
        assert "000001" in report
        assert "000002" in report
        assert "一览表" in report
