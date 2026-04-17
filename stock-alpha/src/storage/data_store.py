"""
数据存储模块
- SQLite 原始数据持久化
- Parquet 特征数据归档
"""

import sqlite3
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pathlib import Path
from datetime import datetime
from typing import Optional, Literal


class DataStore:
    """数据存储"""

    def __init__(self, base_dir: str = "./data"):
        self.base_dir = Path(base_dir)
        self.sqlite_dir = self.base_dir / "sqlite"
        self.parquet_dir = self.base_dir / "parquet"
        self.sqlite_dir.mkdir(parents=True, exist_ok=True)
        self.parquet_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = str(self.sqlite_dir / "stock_data.db")
        self._init_sqlite()

    def _init_sqlite(self):
        """初始化SQLite表结构"""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()

        c.execute("""
            CREATE TABLE IF NOT EXISTS daily_price (
                trade_date TEXT,
                stock_code TEXT,
                open REAL,
                close REAL,
                high REAL,
                low REAL,
                volume REAL,
                amount REAL,
                adjust TEXT,
                PRIMARY KEY (trade_date, stock_code, adjust)
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS fund_flow (
                trade_date TEXT,
                stock_code TEXT,
                net_amount REAL,
                net_inflow_main REAL,
                net_inflow_huge REAL,
                net_inflow_large REAL,
                PRIMARY KEY (trade_date, stock_code)
            )
        """)

        c.execute("""
            CREATE TABLE IF NOT EXISTS sentiment (
                crawl_date TEXT,
                stock_code TEXT,
                title TEXT,
                content TEXT,
                pub_date TEXT,
                source TEXT,
                PRIMARY KEY (crawl_date, stock_code, title)
            )
        """)

        conn.commit()
        conn.close()

    def save_to_sqlite(
        self,
        df: pd.DataFrame,
        table: Literal["daily_price", "fund_flow", "sentiment"],
        if_exists: str = "append",
    ):
        """
        保存到SQLite

        Args:
            df: 数据
            table: 表名
            if_exists: "append"/"replace"
        """
        conn = sqlite3.connect(self.db_path)
        df.to_sql(table, conn, if_exists=if_exists, index=False)
        conn.close()

    def save_to_parquet(
        self,
        df: pd.DataFrame,
        dataset: str,
        partition_date: Optional[str] = None,
    ):
        """
        保存到Parquet（按日期分区归档）

        Args:
            df: 数据
            dataset: 数据集名，如 "daily_price"
            partition_date: 分区日期 "YYYY-MM-DD"，默认今日
        """
        if partition_date is None:
            partition_date = datetime.now().strftime("%Y-%m-%d")

        pq_dir = self.parquet_dir / dataset / f"date={partition_date}"
        pq_dir.mkdir(parents=True, exist_ok=True)

        file_path = pq_dir / "data.parquet"
        pq.write_table(pa.Table.from_pandas(df), str(file_path))

    def read_from_sqlite(
        self,
        table: str,
        stock_code: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        从SQLite读取

        Args:
            table: 表名
            stock_code: 可选，股票代码过滤
            start_date: 可选，开始日期
            end_date: 可选，结束日期

        Returns:
            DataFrame
        """
        conn = sqlite3.connect(self.db_path)
        date_col = "trade_date" if table in ("daily_price", "fund_flow") else "crawl_date"

        query = f"SELECT * FROM {table} WHERE 1=1"
        params = []

        if stock_code:
            code_col = "stock_code"
            query += f" AND {code_col} = ?"
            params.append(stock_code)
        if start_date:
            query += f" AND {date_col} >= ?"
            params.append(start_date)
        if end_date:
            query += f" AND {date_col} <= ?"
            params.append(end_date)

        df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        return df


if __name__ == "__main__":
    ds = DataStore()
    print(f"数据库路径: {ds.db_path}")
    print("SQLite初始化完成")
