# -*- coding:utf-8 -*-
"""
FinancialCollector - 基本面数据采集器（baostock）
获取：PE、ROE、净利润增速、每股收益等
"""
import baostock as bs
import pandas as pd
from datetime import datetime


class FinancialCollector:
    """baostock 基本面数据采集器"""

    def __init__(self):
        bs.login()

    def get_profitability(self, code: str) -> dict:
        """
        获取盈利能力（ROE、净利润率、毛利率等）
        code: 600036 格式
        返回: dict
        """
        bs_code = self._code_to_baostock(code)
        try:
            rs = bs.query_profit_data(bs_code, year=2025, quarter=4)
            data = []
            while rs.next():
                data.append(rs.get_row_data())
            if data:
                row = data[0]
                return {
                    "roe": float(row[3]) if row[3] else 0,  # roeAvg
                    "np_margin": float(row[4]) if row[4] else 0,  # 净利润率
                    "gp_margin": float(row[5]) if row[5] else 0,  # 毛利率
                    "net_profit": float(row[6]) if row[6] else 0,  # 净利润
                    "eps": float(row[7]) if row[7] else 0,  # EPS TTM
                }
        except Exception as e:
            print(f"[WARN] get_profitability {code} failed: {e}")
        return {}

    def get_growth(self, code: str) -> dict:
        """
        获取成长能力（净利润增速、营收增速等）
        code: 600036 格式
        返回: dict
        """
        bs_code = self._code_to_baostock(code)
        try:
            rs = bs.query_growth_data(bs_code, year=2025, quarter=4)
            data = []
            while rs.next():
                data.append(rs.get_row_data())
            if data:
                row = data[0]
                return {
                    "yoy_ni": float(row[5]) if row[5] else 0,  # 净利润增速
                    "yoy_eps": float(row[6]) if row[6] else 0,  # EPS增速
                    "yoy_pni": float(row[7]) if row[7] else 0,  # 归母净利润增速
                }
        except Exception as e:
            print(f"[WARN] get_growth {code} failed: {e}")
        return {}

    def get_valuation(self, code: str) -> dict:
        """
        获取估值数据（PE、PB等）
        baostock 的 query_valuation_data 较慢，用 query_daily_hist 估算
        """
        bs_code = self._code_to_baostock(code)
        try:
            rs = bs.query_history_k_data_plus(
                bs_code,
                "date,close,pe,pb",
                start_date=(datetime.today().replace(day=1)).strftime("%Y-%m-%d"),
                end_date=datetime.today().strftime("%Y-%m-%d"),
                frequency="d",
                adjust="qfq"
            )
            data = []
            while rs.next():
                row = rs.get_row_data()
                if row[1] and row[1] != '':
                    data.append(row)
            if data:
                latest = data[-1]
                return {
                    "close": float(latest[1]),
                    "pe": float(latest[2]) if latest[2] and latest[2] != '' else None,
                    "pb": float(latest[3]) if latest[3] and latest[3] != '' else None,
                }
        except Exception as e:
            print(f"[WARN] get_valuation {code} failed: {e}")
        return {}

    def get_financial_summary(self, code: str) -> dict:
        """获取完整基本面汇总"""
        profit = self.get_profitability(code)
        growth = self.get_growth(code)
        val = self.get_valuation(code)
        return {**profit, **growth, **val}

    def _code_to_baostock(self, code: str) -> str:
        """将 600036 转换为 sh.600036"""
        if code.startswith("000") or code.startswith("002") or code.startswith("003") or code.startswith("300"):
            return f"sz.{code}"
        return f"sh.{code}"

    def __del__(self):
        try:
            bs.logout()
        except:
            pass


if __name__ == "__main__":
    c = FinancialCollector()
    print("=== 招商银行基本面 ===")
    data = c.get_financial_summary("600036")
    print(data)
