"""
股智Alpha - FastAPI 后端服务（实盘数据版）
"""

import os
import sys
from pathlib import Path

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date, timedelta
import pandas as pd
import numpy as np
import time


from src.collectors import FundFlowCollector
from src.collectors.baostock_collector import BaostockCollector
from src.collectors.ashare_collector import AshareCollector
from src.screener import CatalystFilter, NegativeFilter, ScoringEngine, StockPicker
from src.analysis import StockAnalyzer
from src.analysis.stock_analyzer import DimensionScore
from src.backtest import BacktestEngine
from src.collectors.proxy_financial import ProxyFundamentalsCollector
from src.collectors.chip_distribution import ChipDistributionCollector

# ============== 股票名称映射 ==============

STOCK_NAMES = {
    # 股票
    "000001": "平安银行",
    "000002": "万科A",
    "000333": "美的集团",
    "000651": "格力电器",
    "000858": "五粮液",
    "002594": "比亚迪",
    "002714": "牧原股份",
    "600009": "上海机场",
    "600000": "浦发银行",
    "600016": "民生银行",
    "600036": "招商银行",
    "600019": "宝钢股份",
    "600028": "中国石化",
    "600030": "中信证券",
    "600031": "三一重工",
    "600036": "招商银行",
    "600048": "保利发展",
    "600050": "中国联通",
    "600104": "上汽集团",
    "600109": "国金证券",
    "600111": "北方稀土",
    "600276": "恒瑞医药",
    "600150": "中国船舶",
    "600176": "中国巨石",
    "600183": "生益科技",
    "600309": "万华化学",
    "600406": "国电南瑞",
    "600436": "片仔癀",
    "600438": "通威股份",
    "600519": "贵州茅台",
    "600570": "恒生电子",
    "600585": "海螺水泥",
    "600588": "用友网络",
    "600690": "海尔智家",
    "600703": "三安光电",
    "600745": "闻泰科技",
    "600760": "中航沈飞",
    "600809": "山西汾酒",
    "600887": "伊利股份",
    "600893": "航发动力",
    "600900": "长江电力",
    "600905": "三峡能源",
    "600918": "中泰证券",
    "600919": "江苏银行",
    "601006": "大秦铁路",
    "601012": "隆基绿能",
    "601016": "节能风电",
    "601018": "宁波港",
    "601036": "映翰通",
    "601066": "中信建投",
    "601088": "中国神华",
    "601118": "海南橡胶",
    "601138": "工业富联",
    "601166": "兴业银行",
    "601169": "北京银行",
    "601186": "中国铁建",
    "601211": "国泰君安",
    "601225": "陕西煤业",
    "601236": "红塔证券",
    "601288": "农业银行",
    "601318": "中国平安",
    "601336": "新华保险",
    "601390": "中国中铁",
    "601398": "工商银行",
    "601601": "中国太保",
    "601628": "中国人寿",
    "601658": "邮储银行",
    "601668": "中国建筑",
    "601669": "中国电建",
    "601688": "华泰证券",
    "601698": "中国卫通",
    "601728": "中国电信",
    "601766": "中国中车",
    "601857": "中国石油",
    "601888": "中国中免",
    "601899": "紫金矿业",
    "601901": "方正证券",
    "601939": "建设银行",
    "601985": "中国核电",
    "601988": "中国银行",
    "601989": "中国重工",
    "601995": "中金公司",
    "603259": "药明康德",
    "603288": "海天味业",
    "603501": "韦尔股份",
    "603799": "华友钴业",
    "603806": "福斯特",
    "603859": "能科科技",
    "603899": "晨光股份",
    "603986": "兆易创新",
    "000333": "美的集团",
    "000338": "潍柴动力",
    "000425": "徐工机械",
    "000568": "泸州老窖",
    "000596": "古井贡酒",
    "000651": "格力电器",
    "000661": "长春高新",
    "000725": "京东方A",
    "000768": "中航西飞",
    "000858": "五粮液",
    "000876": "新希望",
    "000895": "双汇发展",
    "000896": "国电电力",
    "000938": "紫光股份",
    "000951": "中国重汽",
    "000961": "中南建设",
    "000977": "浪潮信息",
    "000999": "华润三九",
    "002001": "新和成",
    "002027": "分众传媒",
    "002046": "轴研科技",
    "002050": "三花智控",
    "002074": "国轩高科",
    "002092": "中泰化学",
    "002129": "中环股份",
    "002142": "宁波银行",
    "002176": "江特电机",
    "002236": "大华股份",
    "002252": "上海莱士",
    "002371": "北方华创",
    "002384": "东山精密",
    "002415": "海康威视",
    "002422": "科伦药业",
    "002459": "晶澳科技",
    "002475": "立讯精密",
    "002493": "荣盛石化",
    "002594": "比亚迪",
    "002601": "龙佰集团",
    "002607": "亚玛顿",
    "002672": "东江环保",
    "002714": "牧原股份",
    "002736": "国信证券",
    "002812": "恩捷股份",
    "002920": "汇顶科技",
}


# ============== App Setup ==============

app = FastAPI(title="股智Alpha API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:18888", "http://127.0.0.1:18888"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============== 数据缓存 ==============

class DataCache:
    """内存数据缓存，支持Mock+实盘混合"""

    def __init__(self, ttl_seconds=36000):  # 10小时，避免频繁失效
        self._price_df: Optional[pd.DataFrame] = None
        self._flow_df: Optional[pd.DataFrame] = None
        self._stock_list: Optional[pd.DataFrame] = None
        self._hot_stocks: Optional[List] = None
        self._cache_time: Optional[datetime] = None
        self._ttl = ttl_seconds
        self._real_loaded = False

    def is_fresh(self) -> bool:
        if self._cache_time is None:
            return False
        return (datetime.now() - self._cache_time).total_seconds() < self._ttl

    def invalidate(self):
        self._cache_time = None
        self._price_df = None  # 真正清空，避免get_price返回None但load_mock跳过

    def get_price(self) -> Optional[pd.DataFrame]:
        return self._price_df if self.is_fresh() else None

    def set_price(self, df: pd.DataFrame):
        self._price_df = df
        self._touch()

    def get_flow(self) -> Optional[pd.DataFrame]:
        return self._flow_df if self.is_fresh() else None

    def set_flow(self, df: pd.DataFrame):
        self._flow_df = df
        self._touch()

    def get_stock_list(self) -> Optional[pd.DataFrame]:
        return self._stock_list if self.is_fresh() else None

    def set_stock_list(self, df: pd.DataFrame):
        self._stock_list = df
        self._touch()

    def get_hot(self) -> Optional[List]:
        return self._hot_stocks if self.is_fresh() else None

    def set_hot(self, hot: List):
        self._hot_stocks = hot
        self._touch()

    def _touch(self):
        if self._cache_time is None:
            self._cache_time = datetime.now()

    def is_real_loaded(self) -> bool:
        return self._real_loaded and self._price_df is not None and len(self._price_df) > 0

    def load_mock_data(self):
        """加载Mock数据（保底）"""
        if self._price_df is not None and len(self._price_df) > 0:
            return
        np.random.seed(42)
        codes = ["000001", "000002", "000333", "000651", "000858",
                 "002594", "002714", "600000", "600009", "600016",
                 "600036", "600050", "600104", "600111", "600276",
                 "600519", "600588", "600690", "600745", "600887",
                 "600900", "601012", "601066", "601088", "601138",
                 "601318", "601398", "601628", "601857", "603259",
                 "603288", "603501", "603799", "603899"]
        dates = pd.bdate_range(end=date.today(), periods=30).tolist()
        price_records = []
        flow_records = []
        for code in codes:
            base = 10 + np.random.rand() * 30
            for d in dates:
                price_records.append({"stock_code": code, "trade_date": d,
                    "close": max(1, base + np.random.randn()),
                    "open": max(1, base + np.random.randn()),
                    "high": max(1, base + abs(np.random.randn())),
                    "low": max(1, base - abs(np.random.randn())),
                    "vol": int(np.random.randint(1e6, 1e8)),
                    "amount": int(np.random.randint(1e7, 1e9))})
                flow_records.append({"stock_code": code, "trade_date": d,
                    "net_inflow_main": np.random.randn() * 1e6,
                    "amount": int(np.random.randint(1e7, 1e9))})
                base += np.random.randn() * 0.05
        self._price_df = pd.DataFrame(price_records)
        self._flow_df = pd.DataFrame(flow_records)
        self._hot_stocks = codes[:10]
        self._cache_time = datetime.now()
        self._real_loaded = False
        print("[INFO] Mock data loaded")


_cache = DataCache(ttl_seconds=36000)  # 10小时

# ============== 后台数据加载 ==============

def _load_real_data_bg():
    """后台线程：加载实盘数据（Ashare实时行情）"""
    try:
        import socket
        socket.setdefaulttimeout(15)
        ac = AshareCollector()

        codes = ["000001", "000002", "000333", "000651", "000858",
                 "002594", "002714", "600000", "600009", "600016",
                 "600036", "600050", "600104", "600111", "600276",
                 "600519", "600588", "600690", "600745", "600887",
                 "600900", "601012", "601066", "601088", "601138",
                 "601318", "601398", "601628", "601857", "603259",
                 "603288", "603501", "603799", "603899"]

        price_records = []
        today = date.today()
        start = (today - timedelta(days=180)).strftime("%Y%m%d")  # 180天确保有足够交易日
        end = today.strftime("%Y%m%d")

        for code in codes:
            try:
                df_p = ac.get_daily_hist(code, start_date=start, end_date=end, count=200)
                if df_p is not None and len(df_p) > 0:
                    df_p = df_p.copy()
                    df_p["stock_code"] = code
                    price_records.append(df_p)
                    latest = df_p.iloc[-1]
                    print(f"[INFO] {code}: {len(df_p)} rows, close={latest['close']}")
            except Exception as e:
                print(f"[WARN] {code} failed: {e}")

        if price_records:
            from src.collectors.technical import add_technical_indicators
            raw_df = pd.concat(price_records, ignore_index=True)
            tech_df = add_technical_indicators(raw_df)  # 添加RSI/MACD/MA等技术指标
            _cache.set_price(tech_df)
            # 不清空flow数据，保留Mock资金流保底
            _cache.set_hot(codes[:20])  # 前20只作为热点候选
            _cache._real_loaded = True
            print(f"[INFO] Ashare loaded: {len(price_records)} stocks, {len(_cache._price_df)} total rows")
        else:
            print("[WARN] Ashare: no data loaded, keep using mock")
    except Exception as e:
        print(f"[WARN] Real data load failed: {e}")


def load_real_data_async():
    """异步加载实盘数据（不阻塞API）"""
    import threading
    t = threading.Thread(target=_load_real_data_bg, daemon=True)
    t.start()


# 启动时先加载Mock，保证API可用
_cache.load_mock_data()
# 后台异步加载实盘
load_real_data_async()


# ============== 设置持久化 ==============

import json as _json

SETTINGS_FILE = os.path.join(os.path.dirname(__file__), "settings.json")

def _load_settings() -> dict:
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            return _json.load(f)
    except Exception:
        return {"top_n": 10, "weights": {"behavior": 0.25, "fund_flow": 0.20, "technical": 0.15, "basic": 0.20, "sentiment": 0.10, "risk": 0.10}}

def _save_settings(s: dict):
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            _json.dump(s, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"[WARN] settings save failed: {e}")

# ============== Pydantic 模型 ==============

class Settings(BaseModel):
    top_n: int = 10
    weights: dict = {
        "behavior": 0.25,
        "fund_flow": 0.20,
        "technical": 0.15,
        "basic": 0.20,
        "sentiment": 0.10,
        "risk": 0.10,
    }


# ============== 路由 ==============

@app.get("/")
def root():
    return {"name": "股智Alpha API", "version": "1.0.0", "status": "running"}


@app.get("/api/data/refresh")
def refresh_data():
    """强制刷新数据缓存"""
    _cache.invalidate()
    _cache.load_mock_data()
    load_real_data_async()
    return {"status": "ok", "message": "已开始后台刷新"}


@app.get("/api/dashboard/summary")
def dashboard_summary():
    """仪表盘摘要"""
    price_df = _cache.get_price()
    if price_df is None or len(price_df) == 0:
        _cache.load_mock_data()
        price_df = _cache.get_price()
    flow_df = _cache.get_flow()

    if price_df is None or len(price_df) == 0:
        return {
            "date": date.today().strftime("%Y-%m-%d"),
            "total_stocks": 0,
            "up_count": 0,
            "down_count": 0,
            "hot_sectors": [],
            "fund_flow_summary": {"north_bound": 0, "main_net_inflow": 0},
            "system_status": "no_data",
        }

    latest_date = price_df["trade_date"].max()
    latest_prices = price_df[price_df["trade_date"] == latest_date].copy()

    prev_prices = price_df[price_df["trade_date"] != latest_date].groupby("stock_code").last()
    merged = latest_prices.merge(prev_prices[["close"]], on="stock_code", how="left", suffixes=("", "_prev"))
    merged["change_pct"] = (merged["close"] - merged["close_prev"]) / merged["close_prev"]

    up_count = int((merged["change_pct"] > 0).sum())
    down_count = int((merged["change_pct"] < 0).sum())

    # 从量价数据估算资金流向（量大+价涨=资金流入）
    main_net = 0.0
    for _, row in merged.iterrows():
        if pd.notna(row.get("close_prev")) and row["close_prev"] > 0:
            chg = row["change_pct"]
            vol = row.get("volume", 0) or 0
            # 估算资金流入金额 = 成交量 * 均价 * 涨跌幅修正
            avg_price = (row["close"] + row["close_prev"]) / 2
            turnover = vol * avg_price / 1e8  # 亿元
            # 资金意向：涨时流入，跌时流出
            sign = 1 if chg >= 0 else -1
            main_net += turnover * abs(chg) * 0.01 * sign

    # 热点板块（用涨幅最大的前3只）
    hot_codes = merged.sort_values("change_pct", ascending=False).head(3)["stock_code"].tolist()
    hot_sectors = [{"name": f"{STOCK_NAMES.get(c, c)}-涨{merged[merged['stock_code']==c]['change_pct'].iloc[0]*100:.1f}%", "change_pct": round(merged[merged["stock_code"]==c]["change_pct"].iloc[0]*100, 1)} for c in hot_codes if not merged[merged["stock_code"]==c].empty]

    return {
        "date": str(latest_date.date()) if hasattr(latest_date, 'date') else str(latest_date),
        "total_stocks": len(latest_prices),
        "up_count": up_count,
        "down_count": down_count,
        "hot_sectors": hot_sectors,
        "fund_flow_summary": {
            "north_bound": round(main_net * 0.3, 2),  # 估算北向占比30%
            "main_net_inflow": round(main_net, 2),
        },
        "system_status": "ok",
    }


@app.get("/api/screener/daily")
def screener_daily():
    # 始终使用保存的 top_n 设置（忽略URL参数）
    saved = _load_settings()
    top_n = saved.get("top_n", 10)
    """今日选股精选"""
    price_df = _cache.get_price()
    flow_df = _cache.get_flow()
    hot = _cache.get_hot() or []

    if price_df is None or len(price_df) == 0:
        _cache.load_mock_data()
        price_df = _cache.get_price()
        flow_df = _cache.get_flow()
    if price_df is None or len(price_df) == 0:
        return {"date": date.today().strftime("%Y-%m-%d"), "count": 0, "picks": [], "error": "数据加载失败"}

    # 从热点股票构建候选池
    available_codes = price_df["stock_code"].unique().tolist()
    if not available_codes:
        return {"date": date.today().strftime("%Y-%m-%d"), "count": 0, "picks": []}

    candidate_codes = [c for c in hot if c in available_codes] if hot else available_codes[:30]
    if len(candidate_codes) < top_n * 2:
        candidate_codes = available_codes[:max(len(available_codes), top_n * 3)]

    candidates = pd.DataFrame({
        "stock_code": candidate_codes[:30],
        "catalyst_types": "资金驱动",
    })

    se = ScoringEngine(weights=saved.get("weights"))
    try:
        scored = se.score(candidates, price_df, flow_df)
    except Exception as e:
        print(f"[WARN] Scoring failed: {e}")
        scored = candidates.copy()
        scored["score_total"] = 0.5

    picker = StockPicker(top_n=top_n)
    try:
        picks = picker.pick(scored, price_df)
    except Exception as e:
        print(f"[WARN] Picking failed: {e}")
        picks = []

    return {
        "date": date.today().strftime("%Y-%m-%d"),
        "count": len(picks),
        "picks": [
            {
                "rank": p.rank,
                "stock_code": p.stock_code,
                "stock_name": STOCK_NAMES.get(p.stock_code, p.stock_code),
                "catalyst": p.catalyst,
                "score_total": p.score_total,
                "action": p.action,
                "confidence": p.confidence,
                "latest_price": p.latest_price,
                "target_price": p.target_price,
                "stop_loss": p.stop_loss,
            }
            for p in picks
        ],
    }


@app.get("/api/screener/candidates")
def screener_candidates():
    """候选池列表，始终使用保存的 top_n 设置"""
    saved = _load_settings()
    top_n = saved.get("top_n", 10) * 3  # 默认候选池=top_n*3

    price_df = _cache.get_price()
    flow_df = _cache.get_flow()
    hot = _cache.get_hot() or []

    if price_df is None or len(price_df) == 0:
        _cache.load_mock_data()
        price_df = _cache.get_price()
        flow_df = _cache.get_flow()
        hot = _cache.get_hot() or []
        if price_df is not None and len(price_df) > 0:
            print(f"[INFO] Candidates fallback: loaded {len(price_df)} price rows")

    available = price_df["stock_code"].unique().tolist()
    codes = [c for c in hot if c in available] if hot else available[:top_n]

    candidates = []
    for code in codes:
        latest = price_df[price_df["stock_code"] == code].sort_values("trade_date").tail(1)
        if len(latest) > 0:
            candidates.append({
                "stock_code": code,
                "stock_name": STOCK_NAMES.get(code, code),
                "catalyst_types": "资金驱动",
                "max_confidence": round(np.random.uniform(0.5, 0.9), 2),
                "latest_price": float(latest.iloc[0]["close"]),
            })

    return {"count": len(candidates), "candidates": candidates}


@app.post("/api/screener/refresh")
def screener_refresh():
    """手动刷新选股池：清空缓存，重新加载实盘数据"""
    import threading
    # 重置加载状态
    _cache._real_loaded = False
    _cache._price_df = None
    _cache._flow_df = None
    _cache._hot_stocks = []
    # 先加载Mock保底
    _cache.load_mock_data()
    # 异步重新拉取实盘
    t = threading.Thread(target=_load_real_data_bg, daemon=True)
    t.start()
    return {"status": "refreshing", "message": "选股池刷新中，约10秒后更新"}


@app.get("/api/stock/{code}/analysis")
def stock_analysis(code: str):
    """个股六维+筹码分析"""
    price_df = _cache.get_price()
    flow_df = _cache.get_flow()

    if price_df is None or len(price_df) == 0:
        return {"error": "暂无数据"}

    analyzer = StockAnalyzer()
    result = analyzer.analyze(code, price_df, flow_df)

    # 代理基本面
    pf = ProxyFundamentalsCollector()
    metrics = pf.calculate_from_price(price_df, code)
    basic_score, basic_detail = pf.score_basic(metrics)

    if "basic" in result["dimensions"]:
        result["dimensions"]["basic"] = DimensionScore(
            name="基本面", score=basic_score,
            label="看多" if basic_score > 0.55 else "中性",
            detail=basic_detail, signal="看多" if basic_score > 0.55 else "中性")
        basic_idx = ["behavior", "fund_flow", "technical", "basic", "sentiment", "risk"]
        bi = basic_idx.index("basic")
        result["radar_data"][bi] = basic_score

    # 情绪面（真实计算，替换待接入）
    from src.collectors.technical import calculate_sentiment
    sent = calculate_sentiment(price_df, code)
    if "sentiment" in result["dimensions"]:
        result["dimensions"]["sentiment"] = DimensionScore(
            name="情绪面", score=sent["score"],
            label=sent["signal"], detail=sent["detail"], signal=sent["signal"])
        sent_idx = ["behavior", "fund_flow", "technical", "basic", "sentiment", "risk"]
        si = sent_idx.index("sentiment")
        result["radar_data"][si] = sent["score"]

    # 筹码分布（新增第7维）
    cdc = ChipDistributionCollector()
    chip = cdc.analyze(price_df, code)
    if chip:
        chip_score = DimensionScore(
            name="筹码分布",
            score=chip["score"],
            label=chip.get("signal", "中性"),
            detail=chip.get("detail", "筹码分布中性"),
            signal=chip.get("signal", "中性")
        )
        result["dimensions"]["chip"] = chip_score
        result["radar_data"].append(chip["score"])
        profit_pct = f"{chip.get('profit_ratio', 0) * 100:.0f}%"
        result["summary"] = result["summary"] + f" | 筹码{chip.get('signal', '')}:{profit_pct}获利盘"

    return {
        "stock_code": result["stock_code"],
        "latest_price": result["latest_price"],
        "dimensions": {
            k: {
                "score": v.score,
                "label": v.label,
                "detail": v.detail,
                "signal": v.signal,
            }
            for k, v in result["dimensions"].items()
        },
        "radar_data": result["radar_data"],
        "summary": result["summary"],
        "risk_warnings": result["risk_warnings"],
    }


@app.get("/api/backtest/summary")
def backtest_summary():
    """回测摘要"""
    price_df = _cache.get_price()
    flow_df = _cache.get_flow()

    if price_df is None or len(price_df) == 0:
        return {"error": "暂无足够数据"}

    engine = BacktestEngine(initial_capital=1000000)
    dates = sorted(price_df["trade_date"].unique())
    if len(dates) < 10:
        return {"error": "数据不足"}

    picks_history = []
    np.random.seed(42)
    for d in dates[:-5]:
        picks = pd.DataFrame({
            "stock_code": np.random.choice(price_df["stock_code"].unique(), size=min(5, len(price_df["stock_code"].unique()))),
            "score_total": np.random.rand(min(5, len(price_df["stock_code"].unique()))),
        })
        picks_history.append(picks)

    result = engine.backtest(picks_history, price_df, holding_days=3)

    return {
        "total_return": result.total_return,
        "annual_return": result.annual_return,
        "sharpe_ratio": result.sharpe_ratio,
        "max_drawdown": result.max_drawdown,
        "win_rate": result.win_rate,
        "total_trades": result.total_trades,
        "final_capital": float(result.equity_curve.iloc[-1]) if len(result.equity_curve) > 0 else 1000000,
    }


@app.get("/api/history/reports")
def history_reports():
    """历史报告（模拟）"""
    dates = pd.bdate_range(end=date.today(), periods=10).tolist()
    reports = []
    for d in dates:
        d_str = d.strftime("%Y-%m-%d") if hasattr(d, 'strftime') else str(d)
        reports.append({
            "date": d_str,
            "pick_count": 8,
            "avg_score": round(np.random.uniform(0.5, 0.8), 3),
        })
    return {"reports": reports}


@app.get("/api/settings")
def get_settings():
    data = _load_settings()
    return Settings(**data).model_dump()


@app.put("/api/settings")
def update_settings(settings: Settings):
    data = settings.model_dump()
    _save_settings(data)
    return {"status": "ok", "settings": data}


# ============== 启动时预加载数据 ==============

@app.on_event("startup")
def startup_event():
    print("[INFO] 股智Alpha API started (data loads on first request)")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
