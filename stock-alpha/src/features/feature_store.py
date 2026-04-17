"""
特征存储
将计算好的特征写入 Parquet 归档
"""

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path
from datetime import datetime
from typing import Optional


class FeatureStore:
    """特征存储"""

    def __init__(self, base_dir: str = "./data/parquet"):
        self.base_dir = Path(base_dir)
        self.feature_dir = self.base_dir / "features"
        self.feature_dir.mkdir(parents=True, exist_ok=True)

    def save_daily_features(
        self,
        df: pd.DataFrame,
        date: Optional[str] = None,
    ):
        """
        保存每日特征到 Parquet

        Args:
            df: 特征 DataFrame，需包含 trade_date 列
            date: 指定日期，默认取最新
        """
        if date is None:
            date = df["trade_date"].max()

        partition_dir = self.feature_dir / f"date={date}"
        partition_dir.mkdir(parents=True, exist_ok=True)

        file_path = partition_dir / "features.parquet"
        pq.write_table(pa.Table.from_pandas(df), str(file_path))

    def load_daily_features(
        self,
        date: str,
        columns: Optional[list] = None,
    ) -> pd.DataFrame:
        """
        读取指定日期特征

        Args:
            date: 日期 "YYYY-MM-DD"
            columns: 可选，指定读取的列

        Returns:
            DataFrame
        """
        file_path = self.feature_dir / f"date={date}" / "features.parquet"

        if not file_path.exists():
            raise FileNotFoundError(f"特征文件不存在: {file_path}")

        df = pq.read_table(str(file_path), columns=columns).to_pandas()
        return df

    def list_available_dates(self) -> list:
        """列出已有特征文件的日期"""
        dates = []
        for d in self.feature_dir.glob("date=*"):
            dates.append(d.name.replace("date=", ""))
        return sorted(dates)
