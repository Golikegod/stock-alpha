"""
利好催化过滤层（第零层）

四类利好判定，满足任一即入候选池：
1. 政策利好：政策文件NLP关键词 × 受益板块映射
2. 行业景气：板块指数日涨幅 > 2%
3. 业绩超预期：财报/预告利润 > 分析师预期 10%+
4. 资金异动：主力净流入突增（>5日均值3σ）
"""

import pandas as pd
import numpy as np
from typing import Optional, List
from dataclasses import dataclass
from enum import Enum


class CatalystType(Enum):
    """利好类型"""
    POLICY = "政策利好"
    INDUSTRY = "行业景气"
    EARNINGS = "业绩超预期"
    FUND_FLOW = "资金异动"


@dataclass
class Catalyst:
    """利好事件"""
    stock_code: str
    catalyst_type: CatalystType
    title: str  # 事件描述
    confidence: float  # 置信度 0~1
    date: str


class CatalystFilter:
    """利好催化过滤器"""

    # 政策关键词 → 受益板块映射
    POLICY_KEYWORDS = {
        "央行": ["银行", "非银金融"],
        "降准": ["银行", "房地产"],
        "降息": ["房地产", "建筑"],
        "证监会": ["券商", "创投"],
        "注册制": ["券商", "创投"],
        "新能源": ["电气设备", "汽车"],
        "半导体": ["电子", "芯片"],
        "人工智能": ["计算机", "软件"],
        "一带一路": ["建筑", "钢铁"],
        "房地产松绑": ["房地产", "建材"],
        "消费刺激": ["食品饮料", "家电", "汽车"],
        "医保谈判": ["医药", "医疗器械"],
    }

    # 行业板块映射（东方财富行业分类）
    INDUSTRY_SECTOR_MAP = {
        "银行": "0001",
        "证券": "0002",
        "保险": "0003",
        "房地产": "0016",
        "软件服务": "0103",
        "电子元件": "0507",
        "汽车整车": "0384",
        "医药": "0308",
    }

    def __init__(self):
        self.name = "CatalystFilter"

    def filter_by_policy(
        self,
        news_df: pd.DataFrame,
        sector_stocks: pd.DataFrame,
    ) -> List[Catalyst]:
        """
        政策利好过滤

        Args:
            news_df: 新闻数据，需包含 title/content/publish_date 列
            sector_stocks: 板块-股票映射表

        Returns:
            List[Catalyst]
        """
        catalysts = []
        for _, row in news_df.iterrows():
            title = str(row.get("title", "")) + str(row.get("content", ""))
            publish_date = str(row.get("publish_date", ""))

            for keyword, sectors in self.POLICY_KEYWORDS.items():
                if keyword in title:
                    for sector in sectors:
                        # 找出该板块所有股票
                        stocks = sector_stocks[
                            sector_stocks.get("板块名称", "") == sector
                        ]
                        for _, s in stocks.iterrows():
                            catalysts.append(Catalyst(
                                stock_code=str(s.get("股票代码", "")),
                                catalyst_type=CatalystType.POLICY,
                                title=f"政策催化：{keyword}",
                                confidence=0.8,
                                date=publish_date,
                            ))
        return catalysts

    def filter_by_industry(
        self,
        sector_df: pd.DataFrame,
        threshold: float = 0.02,
    ) -> List[Catalyst]:
        """
        行业景气过滤

        Args:
            sector_df: 板块行情，需包含 sector_name/change_pct 列
            threshold: 涨幅阈值，默认2%

        Returns:
            List[Catalyst]
        """
        catalysts = []
        hot_sectors = sector_df[sector_df["change_pct"] > threshold * 100]

        for _, row in hot_sectors.iterrows():
            sector_name = row.get("sector_name", "")
            # 映射到成分股
            stocks = self._get_sector_stocks(sector_name)
            for stock_code in stocks:
                catalysts.append(Catalyst(
                    stock_code=stock_code,
                    catalyst_type=CatalystType.INDUSTRY,
                    title=f"行业景气：{sector_name} +{row['change_pct']:.1f}%",
                    confidence=min(row["change_pct"] / 5.0, 1.0),
                    date=str(row.get("date", "")),
                ))
        return catalysts

    def filter_by_earnings(
        self,
        earnings_df: pd.DataFrame,
    ) -> List[Catalyst]:
        """
        业绩超预期过滤

        Args:
            earnings_df: 业绩数据，需包含 stock_code/actual_eps/expected_eps/announce_date

        Returns:
            List[Catalyst]
        """
        catalysts = []
        if "actual_eps" not in earnings_df.columns or "expected_eps" not in earnings_df.columns:
            return catalysts

        surprise = earnings_df[
            (earnings_df["actual_eps"] - earnings_df["expected_eps"]) / earnings_df["expected_eps"] > 0.10
        ]

        for _, row in surprise.iterrows():
            catalysts.append(Catalyst(
                stock_code=str(row.get("stock_code", "")),
                catalyst_type=CatalystType.EARNINGS,
                title=f"业绩超预期：实际EPS {row['actual_eps']} > 预期 {row['expected_eps']}",
                confidence=min(
                    (row["actual_eps"] - row["expected_eps"]) / row["expected_eps"],
                    1.0,
                ),
                date=str(row.get("announce_date", "")),
            ))
        return catalysts

    def filter_by_fund_flow(
        self,
        flow_df: pd.DataFrame,
        sigma: float = 3.0,
    ) -> List[Catalyst]:
        """
        资金异动过滤

        Args:
            flow_df: 资金流，需包含 stock_code/trade_date/net_inflow_main
            sigma: 异常阈值，默认3倍标准差

        Returns:
            List[Catalyst]
        """
        catalysts = []
        if len(flow_df) < 5:
            return catalysts

        flow_df = flow_df.copy()
        flow_df = flow_df.sort_values(["stock_code", "trade_date"])

        # 计算5日均值和标准差
        flow_df["INFLOW_MA5"] = flow_df.groupby("stock_code")["net_inflow_main"].transform(
            lambda x: x.rolling(5, min_periods=3).mean()
        )
        flow_df["INFLOW_STD5"] = flow_df.groupby("stock_code")["net_inflow_main"].transform(
            lambda x: x.rolling(5, min_periods=3).std()
        )

        # 当日流入 > 5日均值 + 3σ
        abnormal = flow_df[
            flow_df["net_inflow_main"] > flow_df["INFLOW_MA5"] + sigma * flow_df["INFLOW_STD5"]
        ]

        for _, row in abnormal.iterrows():
            catalysts.append(Catalyst(
                stock_code=str(row.get("stock_code", "")),
                catalyst_type=CatalystType.FUND_FLOW,
                title=f"资金异动：主力净流入 {row['net_inflow_main']/1e8:.1f}亿",
                confidence=min(abs(row["net_inflow_main"]) / (sigma * row["INFLOW_STD5"] + 1e-9) / sigma, 1.0),
                date=str(row.get("trade_date", "")),
            ))

        return catalysts

    def merge_candidates(self, catalyst_lists: List[List[Catalyst]]) -> pd.DataFrame:
        """
        合并多类利好，返回候选股票池

        Returns:
            DataFrame: stock_code, catalyst_types, max_confidence, latest_date
        """
        all_catalysts = []
        for cl in catalyst_lists:
            all_catalysts.extend(cl)

        if not all_catalysts:
            return pd.DataFrame(columns=[
                "stock_code", "catalyst_types", "catalyst_count", "max_confidence", "latest_date"
            ])

        # 按股票聚合
        df = pd.DataFrame([
            {
                "stock_code": c.stock_code,
                "catalyst_type": c.catalyst_type.value,
                "confidence": c.confidence,
                "date": c.date,
                "title": c.title,
            }
            for c in all_catalysts
        ])

        aggregated = df.groupby("stock_code").agg(
            catalyst_types=("catalyst_type", lambda x: "|".join(set(x))),
            catalyst_count=("catalyst_type", "count"),
            max_confidence=("confidence", "max"),
            latest_date=("date", "max"),
        ).reset_index()

        # 按利好强度排序
        aggregated = aggregated.sort_values(
            ["catalyst_count", "max_confidence"],
            ascending=[False, False],
        )

        return aggregated

    def _get_sector_stocks(self, sector_name: str) -> List[str]:
        """根据板块名获取成分股（待接入板块数据）"""
        # TODO: 接入东方财富板块成分股数据
        return []
