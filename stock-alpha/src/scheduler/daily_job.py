"""
每日采集调度器
- 开盘前（09:15-09:25）：采集前日数据 + 隔夜舆情
- 盘中（09:30-15:00）：每5分钟更新资金流/舆情
- 收盘后（15:30-17:00）：完整日线采集 + Parquet归档
"""

import schedule
import time
import threading
from datetime import datetime, time as dtime
from src.collectors import MarketCollector, FundFlowCollector, SentimentCollector
from src.storage import DataStore


class DailyJob:
    """每日采集任务调度器"""

    def __init__(self):
        self.market = MarketCollector()
        self.fund_flow = FundFlowCollector()
        self.sentiment = SentimentCollector()
        self.store = DataStore()
        self._running = False

    def job_pre_market(self):
        """开盘前任务（09:15）"""
        print(f"[{datetime.now()}] 开盘前采集任务开始")
        try:
            # 采集全市场股票列表
            df_list = self.market.get_stock_list()
            self.store.save_to_parquet(df_list, "stock_list")
            print(f"  股票列表: {len(df_list)}只")
        except Exception as e:
            print(f"  开盘前任务失败: {e}")

    def job_after_close(self):
        """收盘后任务（15:30）"""
        print(f"[{datetime.now()}] 收盘后采集任务开始")
        try:
            # 采集重点股票日线数据（演示用平安银行）
            symbols = ["000001", "600519", "000002"]
            for sym in symbols:
                df = self.market.get_recent_daily(sym, days=5)
                if len(df) > 0:
                    self.store.save_to_sqlite(df, "daily_price")
                    self.store.save_to_parquet(df, "daily_price")
                    print(f"  {sym}: {len(df)}条日线数据")

            # 采集资金流
            for sym in symbols:
                df = self.fund_flow.get_individual_fund_flow(sym)
                if len(df) > 0:
                    self.store.save_to_sqlite(df, "fund_flow")
                    print(f"  {sym}资金流: {len(df)}条")

            print("  收盘后任务完成")
        except Exception as e:
            print(f"  收盘后任务失败: {e}")

    def job_intraday(self):
        """盘中任务（每5分钟）"""
        now = datetime.now()
        print(f"[{now}] 盘中采集任务")
        try:
            symbols = ["000001", "600519"]
            for sym in symbols:
                df = self.fund_flow.get_individual_fund_flow(sym)
                if len(df) > 0:
                    self.store.save_to_sqlite(df, "fund_flow")
            print("  盘中资金流更新完成")
        except Exception as e:
            print(f"  盘中任务失败: {e}")

    def _schedule_loop(self):
        """调度循环"""
        # 开盘前
        schedule.every().day.at("09:15").do(self.job_pre_market)
        # 收盘后
        schedule.every().day.at("15:30").do(self.job_after_close)
        # 盘中每5分钟（9:35-15:00）
        for m in range(35, 60, 5):
            schedule.every().day.at(f"09:{m:02d}").do(self.job_intraday)
        for h in range(10, 15):
            for m in range(0, 60, 5):
                schedule.every().day.at(f"{h}:{m:02d}").do(self.job_intraday)

        while self._running:
            schedule.run_pending()
            time.sleep(30)

    def start(self):
        """启动调度（后台线程）"""
        self._running = True
        t = threading.Thread(target=self._schedule_loop, daemon=True)
        t.start()
        print(f"[{datetime.now()}] 调度器已启动")

    def stop(self):
        """停止调度"""
        self._running = False
        print(f"[{datetime.now()}] 调度器已停止")


if __name__ == "__main__":
    dj = DailyJob()
    # 演示模式：立即执行一次收盘后任务
    print("=== 演示模式：执行收盘后采集 ===")
    dj.job_after_close()
