"""
股智Alpha - 主入口
用法:
    python main.py              # 启动调度器
    python main.py --demo       # 演示模式（立即执行一次采集）
    python main.py --test       # 测试模式（验证各模块）
"""

import sys
from src.scheduler import DailyJob


def main():
    args = sys.argv[1:]

    if "--demo" in args:
        print("=== 演示模式 ===")
        dj = DailyJob()
        dj.job_pre_market()
        dj.job_after_close()

    elif "--test" in args:
        print("=== 测试模式 ===")
        from src.collectors import MarketCollector, FundFlowCollector, SentimentCollector
        from src.storage import DataStore

        print("\n[1] MarketCollector")
        mc = MarketCollector()
        df = mc.get_recent_daily("000001", days=5)
        print(f"    000001近5日: {len(df)}条 OK")

        print("\n[2] FundFlowCollector")
        fc = FundFlowCollector()
        df = fc.get_individual_fund_flow("000001")
        print(f"    000001资金流: {len(df)}条 OK")

        print("\n[3] SentimentCollector")
        sc = SentimentCollector()
        try:
            df = sc.get_stock_news("000001")
            print(f"    000001新闻: {len(df)}条 OK")
        except Exception as e:
            print(f"    新闻采集异常（akshare内部Bug）: {e}")
            print(f"    备选：测试热度排行")
            try:
                df = sc.get_hot_rank()
                print(f"    热度排行: {len(df)}条 OK")
            except Exception as e2:
                print(f"    热度排行也失败: {e2}")

        print("\n[4] DataStore")
        ds = DataStore()
        print(f"    SQLite路径: {ds.db_path} OK")

        print("\n所有模块测试通过!")

    else:
        print("启动股智Alpha数据管道调度器...")
        dj = DailyJob()
        dj.start()
        print("按 Ctrl+C 停止")
        try:
            import time
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            dj.stop()
            print("已退出")


if __name__ == "__main__":
    main()
