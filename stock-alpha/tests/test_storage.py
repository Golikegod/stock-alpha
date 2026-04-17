"""
存储模块单元测试
"""

import pytest
import pandas as pd
import sqlite3
import tempfile
import shutil
from pathlib import Path


class TestDataStore:
    """数据存储测试"""

    @pytest.fixture
    def temp_store(self):
        """临时数据存储"""
        tmp = tempfile.mkdtemp()
        from src.storage.data_store import DataStore
        ds = DataStore(base_dir=tmp)
        yield ds
        shutil.rmtree(tmp, ignore_errors=True)

    def test_sqlite_init_creates_tables(self, temp_store):
        """测试SQLite表初始化"""
        conn = sqlite3.connect(temp_store.db_path)
        c = conn.cursor()
        c.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = [row[0] for row in c.fetchall()]
        conn.close()

        assert "daily_price" in tables
        assert "fund_flow" in tables
        assert "sentiment" in tables

    def test_save_and_read_daily_price(self, temp_store):
        """测试日线数据存取"""
        df = pd.DataFrame({
            "trade_date": ["2026-04-14"],
            "stock_code": ["000001"],
            "open": [11.0],
            "close": [11.1],
            "high": [11.2],
            "low": [10.9],
            "volume": [1000000.0],
            "amount": [11000000.0],
            "adjust": [""],
        })

        temp_store.save_to_sqlite(df, "daily_price")
        result = temp_store.read_from_sqlite("daily_price", stock_code="000001")

        assert len(result) == 1
        assert result.iloc[0]["stock_code"] == "000001"

    def test_save_to_parquet(self, temp_store):
        """测试Parquet写入"""
        df = pd.DataFrame({
            "trade_date": ["2026-04-14"],
            "stock_code": ["000001"],
            "close": [11.1],
        })

        temp_store.save_to_parquet(df, "daily_price", partition_date="2026-04-14")

        pq_path = temp_store.parquet_dir / "daily_price" / "date=2026-04-14" / "data.parquet"
        assert pq_path.exists()

    def test_read_with_date_filter(self, temp_store):
        """测试日期过滤查询"""
        df = pd.DataFrame({
            "trade_date": ["2026-04-10", "2026-04-14", "2026-04-15"],
            "stock_code": ["000001", "000001", "000001"],
            "open": [10.0, 11.0, 12.0],
            "close": [10.1, 11.1, 12.1],
            "high": [10.5, 11.5, 12.5],
            "low": [9.9, 10.9, 11.9],
            "volume": [100.0, 200.0, 300.0],
            "amount": [1000.0, 2000.0, 3000.0],
            "adjust": ["", "", ""],
        })
        temp_store.save_to_sqlite(df, "daily_price")

        result = temp_store.read_from_sqlite(
            "daily_price",
            stock_code="000001",
            start_date="2026-04-13",
            end_date="2026-04-14",
        )

        assert len(result) == 1
        assert result.iloc[0]["trade_date"] == "2026-04-14"

    def test_replace_mode(self, temp_store):
        """测试REPLACE模式覆盖重复数据"""
        df1 = pd.DataFrame({
            "trade_date": ["2026-04-14"],
            "stock_code": ["000001"],
            "open": [11.0],
            "close": [11.1],
            "high": [11.2],
            "low": [10.9],
            "volume": [1000000.0],
            "amount": [11000000.0],
            "adjust": [""],
        })
        temp_store.save_to_sqlite(df1, "daily_price")
        temp_store.save_to_sqlite(df1, "daily_price", if_exists="replace")

        result = temp_store.read_from_sqlite("daily_price", stock_code="000001")
        assert len(result) == 1
