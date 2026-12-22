import os
import io
import re
import time
import urllib.parse
from datetime import datetime, timezone
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
ALLOWED_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
FINNHUB_API_KEY = os.environ.get("FINNHUB_API_KEY", "").strip()
TWELVE_API_KEY = os.environ.get("TWELVE_API_KEY", "").strip()

TG_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"

def create_resilient_session():
    session = requests.Session()
    retry = Retry(
        total=4,
        backoff_factor=1.2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session

HTTP = create_resilient_session()

KNOWN_CRYPTOS = {
    'BTC','ETH','SOL','XRP','BNB','ADA','DOGE','AVAX','TRX','DOT','LINK','MATIC','POL',
    'TON','SHIB','LTC','BCH','UNI','ATOM','NEAR','APT','ARB','OP','INJ','RNDR','FET','SUI','PEPE','WIF','BONK'
}

ALIAS_MAP = {
    'TASI': {'yahoo': '^TASI.SR', 'tv': 'TADAWUL:TASI', 'market': 'SA', 'currency': 'ر.س'},
    'SPX':  {'yahoo': '^GSPC', 'tv': 'FOREXCOM:SPXUSD', 'market': 'US', 'currency': '$'},
    'SPY':  {'yahoo': 'SPY', 'tv': 'AMEX:SPY', 'market': 'US', 'currency': '$'},
    'NDX':  {'yahoo': '^NDX', 'tv': 'NASDAQ:NDX', 'market': 'US', 'currency': '$'},
    'QQQ':  {'yahoo': 'QQQ', 'tv': 'NASDAQ:QQQ', 'market': 'US', 'currency': '$'},
    'DJI':  {'yahoo': '^DJI', 'tv': 'DJ:DJI', 'market': 'US', 'currency': '$'},
    'GOLD': {'yahoo': 'GC=F', 'tv': 'TVC:GOLD', 'market': 'COMMODITY', 'currency': '$'},
    'XAUUSD': {'yahoo': 'GC=F', 'tv': 'OANDA:XAUUSD', 'market': 'COMMODITY', 'currency': '$'},
    'SILVER': {'yahoo': 'SI=F', 'tv': 'TVC:SILVER', 'market': 'COMMODITY', 'currency': '$'},
    'OIL':  {'yahoo': 'CL=F', 'tv': 'TVC:USOIL', 'market': 'COMMODITY', 'currency': '$'},
    'BRENT': {'yahoo': 'BZ=F', 'tv': 'TVC:UKOIL', 'market': 'COMMODITY', 'currency': '$'},
}

def resolve_symbol(raw: str):
    clean = raw.strip().upper().replace(" ", "")
    if clean.startswith("/"):
        clean = clean[1:]
    if ":" in clean:
        clean = clean.split(":")[-1]

    if re.fullmatch(r"[A-Z]+\.[AB]", clean):
        y = clean.replace(".", "-")
        return {"display": clean, "market": "US", "currency": "$", "yahoo": y, "tv": clean}

    if clean in ALIAS_MAP:
        m = ALIAS_MAP[clean]
        return {"display": clean, "market": m["market"], "currency": m["currency"], "yahoo": m["yahoo"], "tv": m["tv"]}

    if re.fullmatch(r"\d{4}", clean) or clean.endswith(".SR"):
        code = clean.replace(".SR", "")
        return {"display": code, "market": "SA", "currency": "ر.س", "yahoo": f"{code}.SR", "tv": f"TADAWUL:{code}"}

    base_crypto = clean.replace("USDT", "").replace("-USD", "")
    if base_crypto in KNOWN_CRYPTOS or clean.endswith("USDT") or clean.endswith("-USD"):
        return {"display": base_crypto, "market": "CRYPTO", "currency": "$", "yahoo": f"{base_crypto}-USD", "tv": f"BINANCE:{base_crypto}USDT"}

    return {"display": clean, "market": "US", "currency": "$", "yahoo": clean, "tv": clean}

def fmt_price(v):
    if v is None or pd.isna(v):
        return "—"
    if v < 0.01:
        return f"{v:.6f}"
    if v < 1:
        return f"{v:.4f}"
    return f"{v:.2f}"

def esc_html(text: str):
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

def fetch_yahoo_candles(yahoo_sym: str, interval="1d", rng="1y"):
    headers = {"User-Agent": "Mozilla/5.0"}
    for host in ("query1", "query2"):
        url = (f"https://{host}.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(yahoo_sym)}"
               f"?range={rng}&interval={interval}&includePrePost=true&_={int(time.time())}")
        try:
            r = HTTP.get(url, headers=headers, timeout=12)
            if r.status_code != 200:
                continue
            data = r.json()
            res = data["chart"]["result"][0]
            ts = res.get("timestamp", [])
            q = res["indicators"]["quote"][0]
            rows = []
            for i, t in enumerate(ts):
                if q["open"][i] is None or q["close"][i] is None:
                    continue
                rows.append({
                    "ts": int(t),
                    "time": pd.to_datetime(t, unit="s"),
                    "open": float(q["open"][i]),
                    "high": float(q["high"][i]),
                    "low": float(q["low"][i]),
                    "close": float(q["close"][i]),
                })
            if len(rows) < 4:
                continue
            df = pd.DataFrame(rows)
            meta = res.get("meta", {})
            return df, meta, meta.get("shortName") or meta.get("longName") or yahoo_sym
        except Exception:
            continue
    return None, {}, yahoo_sym

def resample_to_2h(df_1h: pd.DataFrame):
    if df_1h is None or len(df_1h) < 4:
        return df_1h
    df = df_1h.copy().set_index("time")
    df_2h = df.resample("2h").agg({
        "ts": "last",
        "open": "first",
        "high": "max",
        "low": "min",
        "close": "last"
    }).dropna().reset_index()
    return df_2h if len(df_2h) >= 6 else df_1h

def fetch_twelve_live(symbol: str):
    if not TWELVE_API_KEY:
        return None
    try:
        url = f"https://api.twelvedata.com/price?symbol={urllib.parse.quote(symbol)}&prepost=true&apikey={TWELVE_API_KEY}"
        r = HTTP.get(url, timeout=6).json()
        if "price" in r:
            return float(r["price"])
    except Exception:
        pass
    return None

def get_true_live_price(info: dict, df_5m: pd.DataFrame, meta_5m: dict, df_daily: pd.DataFrame, meta_daily: dict):
    """جلب السعر اللحظي الفعلي (Pre-Market / Live / After-Hours) بمقارنة أحدث توقيت زمني."""
    meta = meta_5m if meta_5m else meta_daily
    candidates = []

    if df_5m is not None and len(df_5m) > 0:
        last_row = df_5m.iloc[-1]
        last_ts = int(last_row["ts"])
        last_close = float(last_row["close"])
        periods = meta.get("currentTradingPeriod", {})
        pre_p = periods.get("pre", {})
        reg_p = periods.get("regular", {})
        post_p = periods.get("post", {})

        if pre_p.get("start", 0) <= last_ts < pre_p.get("end", 0):
            lbl_full, lbl_short = "Pre-Market 🌅", "Pre-Market"
        elif post_p.get("start", 0) <= last_ts < post_p.get("end", 0):
            lbl_full, lbl_short = "After-Hours 🌙", "After-Hours"
        elif reg_p.get("start", 0) <= last_ts < reg_p.get("end", 0):
            lbl_full, lbl_short = "Market Live 🟢", "Live"
        else:
            lbl_full, lbl_short = "Market Live 🟢", "Live"
        candidates.append((last_ts, last_close, lbl_full, lbl_short))

    if meta.get("preMarketPrice") and meta.get("preMarketTime"):
        candidates.append((int(meta["preMarketTime"]), float(meta["preMarketPrice"]), "Pre-Market 🌅", "Pre-Market"))
    if meta.get("postMarketPrice") and meta.get("postMarketTime"):
        candidates.append((int(meta["postMarketTime"]), float(meta["postMarketPrice"]), "After-Hours 🌙", "After-Hours"))
    if meta.get("regularMarketPrice") and meta.get("regularMarketTime"):
        candidates.append((int(meta["regularMarketTime"]), float(meta["regularMarketPrice"]), "Market Live 🟢", "Live"))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        best_ts, best_price, best_full, best_short = candidates[0]
        if info["market"] == "US":
            td_p = fetch_twelve_live(info["display"])
            if td_p and td_p > 0:
                best_price = td_p
        dt_utc = datetime.fromtimestamp(best_ts, tz=timezone.utc).strftime("%H:%M UTC")
        return best_price, f"{best_full} ({dt_utc})", best_short

    fallback = float(df_daily["close"].iloc[-1])
    return fallback, "Last Close", "Live"

def build_summary_plan(df_daily: pd.DataFrame, df_hourly: pd.DataFrame, live_price: float, meta_daily: dict = None):
    """بناء التقرير الفني المختصر الدقيق (3 دعوم + القاع الرئيسي 52W Low + 3 أهداف + 3 وقف خسارة)."""
    df = df_daily.copy()
    meta_daily = meta_daily or {}
    df.iloc[-1, df.columns.get_loc("close")] = live_price
    df.iloc[-1, df.columns.get_loc("high")] = max(df["high"].iloc[-1], live_price)
    df.iloc[-1, df.columns.get_loc("low")] = min(df["low"].iloc[-1], live_price)

    tr_d = pd.concat([
        df["high"] - df["low"],
        (df["high"] - df["close"].shift()).abs(),
        (df["low"] - df["close"].shift()).abs()
    ], axis=1).max(axis=1)
    atr_d = float(tr_d.tail(14).mean()) if len(tr_d) >= 14 else live_price * 0.04
    if pd.isna(atr_d) or atr_d <= 0:
        atr_d = live_price * 0.04

    pivot_lows, pivot_highs = [], []

    if df_hourly is not None and len(df_hourly) >= 10:
        h_recent = df_hourly.tail(120).reset_index(drop=True)
        for i in range(2, len(h_recent) - 2):
            win = h_recent.iloc[i-2:i+3]
            if h_recent["low"].iloc[i] == win["low"].min():
                pivot_lows.append(float(h_recent["low"].iloc[i]))
            if h_recent["high"].iloc[i] == win["high"].max():
                pivot_highs.append(float(h_recent["high"].iloc[i]))

    for i in range(2, len(df) - 2):
        win = df.iloc[i-2:i+3]
        if df["low"].iloc[i] == win["low"].min():
            pivot_lows.append(float(df["low"].iloc[i]))
        if df["high"].iloc[i] == win["high"].max():
            pivot_highs.append(float(df["high"].iloc[i]))

    hist_min = float(df["low"].iloc[:-1].min()) if len(df) > 1 else float(df["low"].min())
    w52_low = meta_daily.get("fiftyTwoWeekLow")
    major_low = float(w52_low) if (w52_low and float(w52_low) > 0) else hist_min
    major_low = min(major_low, hist_min)

    min_gap = max(atr_d * 0.35, live_price * 0.025)

    def pick_zones(levels):
        out = []
        for x in levels:
            if all(abs(x - y) > min_gap for y in out):
                out.append(x)
        return out[:4]

    demand = pick_zones(sorted([x for x in pivot_lows if x < live_price * 0.985], reverse=True))
    supply = pick_zones(sorted([x for x in pivot_highs if x > live_price * 1.015]))

    sup1 = demand[0] if len(demand) >= 1 else round(live_price - atr_d * 0.6, 4)
    sup2 = demand[1] if len(demand) >= 2 else round(sup1 - atr_d * 0.8, 4)

    if len(demand) >= 3 and demand[2] > major_low * 1.04:
        sup3 = demand[2]
        sup3_label = "دعم متوسط"
    elif major_low < sup2 * 0.97:
        sup3 = major_low
        sup3_label = "قاع رئيسي / 52 أسبوعاً"
    else:
        sup3 = round(max(sup2 - atr_d * 1.0, major_low), 4)
        sup3_label = "دعم ممتد"

    show_separate_major = major_low < sup3 * 0.97

    t1 = supply[0] if len(supply) >= 1 else round(live_price + atr_d * 1.2, 4)
    t2 = supply[1] if len(supply) >= 2 else round(t1 + atr_d * 1.5, 4)
    t3 = supply[2] if len(supply) >= 3 else round(t2 + atr_d * 2.0, 4)

    sl_buffer = max(atr_d * 0.25, sup1 * 0.03)
    sl1 = round(max(sup1 - sl_buffer, 0.0001), 4)
    sl2 = round(max(sup2 - sl_buffer, 0.0001), 4)
    sl3 = round(max(sup3 - sl_buffer, 0.0001), 4)

    dist_to_sup1_pct = ((live_price - sup1) / live_price) * 100
    if dist_to_sup1_pct <= 5.0:
        entry_advice = f"✅ السعر قريب من الدعم الأول (فرق {dist_to_sup1_pct:.1f}%) — مناسب للمراقبة والدخول"
    elif dist_to_sup1_pct <= 12.0:
        entry_advice = f"⚖️ السعر متوسط البعد عن الدعم ({dist_to_sup1_pct:.1f}%) — يفضل الدخول على دفعات"
    else:
        entry_advice = f"⚠️ السعر بعيد عن الدعم ({dist_to_sup1_pct:.1f}%) — يفضل انتظار التراجع قرب {fmt_price(sup1)}"

    delta = df["close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = float((100 - (100 / (1 + rs))).iloc[-1]) if len(df) >= 15 else 50.0
    if pd.isna(rsi):
        rsi = 50.0

    ema12 = df["close"].ewm(span=12, adjust=False).mean()
    ema26 = df["close"].ewm(span=26, adjust=False).mean()
    macd_line = ema12 - ema26
    sig_line = macd_line.ewm(span=9, adjust=False).mean()
    macd_bull = float(macd_line.iloc[-1]) > float(sig_line.iloc[-1])

    prev_high = float(df["high"].iloc[-25:-2].max()) if len(df) > 25 else float(df["high"].iloc[:-1].max())
    pattern = "اختراق مقاومة (Breakout) 🚀" if live_price > prev_high else "تجميع / حركة داخل النطاق 📊"

    return {
        "price": live_price,
        "sup1": sup1, "sup2": sup2, "sup3": sup3, "sup3_label": sup3_label,
        "major_low": major_low, "show_separate_major": show_separate_major,
        "t1": t1, "t2": t2, "t3": t3,
        "sl1": sl1, "sl2": sl2, "sl3": sl3,
        "entry_advice": entry_advice,
        "rsi": rsi, "macd_bull": macd_bull,
        "pattern": pattern
    }

def analyze_chart_timeframe(df_in: pd.DataFrame, live_price: float, max_candles: int = 130, major_low: float = None):
    """استخراج مناطق الطلب والعرض و3 مستويات وقف خسارة للرسم على الشارت."""
    df = df_in.tail(max_candles).copy().reset_index(drop=True)
    df.iloc[-1, df.columns.get_loc("close")] = live_price
    df.iloc[-1, df.columns.get_loc("high")] = max(df["high"].iloc[-1], live_price)
    df.iloc[-1, df.columns.get_loc("low")] = min(df["low"].iloc[-1], live_price)

    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - df["close"].shift()).abs(),
        (df["low"] - df["close"].shift()).abs()
    ], axis=1).max(axis=1)
    atr = float(tr.tail(14).mean()) if len(tr) >= 14 else live_price * 0.025
    if pd.isna(atr) or atr <= 0:
        atr = live_price * 0.025

    zone_half_h = atr * 0.22
    min_gap = max(atr * 0.45, live_price * 0.008)

    raw_demands, raw_supplies = [], []
    for i in range(2, len(df) - 2):
        win = df.iloc[i-2:i+3]
        low_i = float(df["low"].iloc[i])
        high_i = float(df["high"].iloc[i])
        body_min = float(min(df["open"].iloc[i], df["close"].iloc[i]))
        body_max = float(max(df["open"].iloc[i], df["close"].iloc[i]))

        if low_i == win["low"].min():
            z_top = min(max(body_min, low_i + zone_half_h), low_i + atr * 0.45)
            raw_demands.append((low_i, z_top))
        if high_i == win["high"].max():
            z_bot = max(min(body_max, high_i - zone_half_h), high_i - atr * 0.45)
            raw_supplies.append((z_bot, high_i))

    tf_min = float(df["low"].iloc[:-1].min()) if len(df) > 1 else float(df["low"].min())
    raw_demands.append((tf_min, tf_min + zone_half_h))
    if major_low and major_low > 0 and major_low < live_price * 0.995:
        raw_demands.append((major_low, major_low + zone_half_h))

    demands = []
    for z_bot, z_top in sorted(raw_demands, key=lambda x: x[0], reverse=True):
        if z_bot >= live_price * 0.997:
            continue
        if all(abs(z_bot - existing[0]) > min_gap for existing in demands):
            demands.append((z_bot, min(z_top, live_price * 0.998)))
        if len(demands) >= 8:
            break

    if not demands:
        d1 = max(live_price - atr * 0.8, 0.0001)
        demands.append((d1, d1 + zone_half_h))
    if len(demands) == 1:
        d2 = max(demands[0][0] - atr * 1.1, 0.0001)
        demands.append((d2, d2 + zone_half_h))

    supplies = []
    for z_bot, z_top in sorted(raw_supplies, key=lambda x: x[1]):
        if z_top <= live_price * 1.003:
            continue
        if all(abs(z_top - existing[1]) > min_gap for existing in supplies):
            supplies.append((max(z_bot, live_price * 1.002), z_top))
        if len(supplies) >= 10:
            break

    if not supplies:
        s1 = live_price + atr * 1.0
        supplies.append((s1 - zone_half_h, s1))

    base_sl_anchor = demands[0][0]
    step_sl = max(atr * 0.35, base_sl_anchor * 0.015)
    sl1 = round(max(base_sl_anchor - step_sl * 0.6, 0.0001), 4)
    sl2 = round(max(sl1 - step_sl, 0.0001), 4)
    sl3 = round(max(sl2 - step_sl, 0.0001), 4)

    return {
        "df": df, "price": live_price, "atr": atr,
        "demands": demands, "supplies": supplies,
        "sl1": sl1, "sl2": sl2, "sl3": sl3
    }

def render_classic_chart(info: dict, plan: dict, chart_title: str, date_fmt: str, session_short: str):
    df = plan["df"].reset_index(drop=True)
    n = len(df)

    fig, ax
