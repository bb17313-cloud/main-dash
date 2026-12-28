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
MASSIVE_API_KEY = os.environ.get("MASSIVE_API_KEY", "").strip()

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

def fetch_massive_extras(symbol: str):
    """جلب أحدث تقسيم (Split) وبيانات البيع على المكشوف (Short Interest) للأسهم الأمريكية من Massive.com."""
    if not MASSIVE_API_KEY:
        return None, None

    split_text = None
    short_text = None
    sym = urllib.parse.quote(symbol.upper())

    # 1) أحدث تقسيم للسهم (Splits / Reverse Splits)
    try:
        sp_url = (f"https://api.massive.com/v3/reference/splits"
                  f"?ticker={sym}&order=desc&limit=1&apiKey={MASSIVE_API_KEY}")
        r = HTTP.get(sp_url, timeout=6)
        if r.status_code == 200:
            items = r.json().get("results", [])
            if items:
                it = items[0]
                ex_date = it.get("execution_date", "")
                s_from = it.get("split_from")
                s_to = it.get("split_to")
                if s_from and s_to:
                    kind = "تقسيم عكسي" if float(s_from) > float(s_to) else "تجزئة أسهم"
                    split_text = f"{kind} ({s_from}:{s_to}) بتاريخ {ex_date}"
    except Exception:
        pass

    # 2) بيانات البيع على المكشوف (Short Interest - FINRA)
    try:
        sh_url = (f"https://api.massive.com/stocks/v1/short-interest"
                  f"?ticker={sym}&order=desc&limit=1&apiKey={MASSIVE_API_KEY}")
        r = HTTP.get(sh_url, timeout=6)
        if r.status_code == 200:
            items = r.json().get("results", [])
            if items:
                it = items[0]
                si = it.get("short_interest")
                dtc = it.get("days_to_cover")
                s_date = it.get("settlement_date", "")
                parts = []
                if si is not None:
                    parts.append(f"{int(si):,} سهم")
                if dtc is not None:
                    parts.append(f"تغطية: {float(dtc):.1f} يوم")
                if parts:
                    short_text = " | ".join(parts) + (f" ({s_date})" if s_date else "")
    except Exception:
        pass

    return split_text, short_text

def fetch_company_profile_and_news(info: dict, full_name: str = ""):
    """جلب النشاط والقطاع وأحدث خبر حقيقي يخص الشركة نفسها خلال آخر 72 ساعة."""
    industry = "غير متوفر"
    sector = "غير متوفر"
    news_text = "لا توجد أخبار جديدة خلال آخر 72 ساعة"

    if info["market"] == "CRYPTO":
        industry, sector = "عملات رقمية", "الأصول المشفرة"
    elif info["market"] == "COMMODITY":
        industry, sector = "سلع / عقود آجلة", "السلع"

    headers = {"User-Agent": "Mozilla/5.0"}
    sym_yahoo = info["yahoo"]
    sym_display = info["display"]
    now_ts = time.time()
    cutoff_ts = now_ts - (72 * 3600)

    keywords = {sym_display.lower()}
    if full_name:
        clean_name = re.sub(r'\b(inc|corp|corporation|ltd|llc|co|company|plc|group|holdings|the)\b\.?', '', full_name.lower())
        for w in re.split(r'[\s,\-\.]+', clean_name):
            if len(w) >= 4:
                keywords.add(w)
                break

    noise_phrases = [
        "lays out", "opinion", "commentary", "should you buy", "3 stocks",
        "2 stocks", "5 stocks", "top stocks", "best stocks", "tail risk",
        "wall street's", "motley fool"
    ]

    def is_relevant_news(title: str):
        t = (title or "").lower()
        if not t:
            return False
        if any(np_phrase in t for np_phrase in noise_phrases):
            return False
        return any(re.search(rf'\b{re.escape(kw)}\b', t) for kw in keywords)

    if info["market"] in ("US", "SA"):
        try:
            if info["market"] == "US":
                tv_url = "https://scanner.tradingview.com/america/scan"
                payload = {
                    "symbols": {"tickers": [
                        f"NASDAQ:{sym_display}",
                        f"NYSE:{sym_display}",
                        f"AMEX:{sym_display}"
                    ]},
                    "columns": ["sector", "industry"]
                }
            else:
                tv_url = "https://scanner.tradingview.com/ksa/scan"
                payload = {
                    "symbols": {"tickers": [f"TADAWUL:{sym_display}"]},
                    "columns": ["sector", "industry"]
                }

            r = HTTP.post(tv_url, json=payload, headers=headers, timeout=6)
            if r.status_code == 200:
                rows = r.json().get("data", [])
                if rows and len(rows[0].get("d", [])) >= 2:
                    tv_sector, tv_industry = rows[0]["d"][0], rows[0]["d"][1]
                    if tv_sector:
                        sector = str(tv_sector)
                    if tv_industry:
                        industry = str(tv_industry)
        except Exception:
            pass

        if (industry == "غير متوفر" or sector == "غير متوفر") and info["market"] == "US" and FINNHUB_API_KEY:
            try:
                p_url = f"https://finnhub.io/api/v1/stock/profile2?symbol={urllib.parse.quote(sym_display)}&token={FINNHUB_API_KEY}"
                p_res = HTTP.get(p_url, timeout=6).json()
                if p_res.get("finnhubIndustry"):
                    if industry == "غير متوفر":
                        industry = p_res["finnhubIndustry"]
                    if sector == "غير متوفر":
                        sector = p_res["finnhubIndustry"]
            except Exception:
                pass

    latest_news = None
    if info["market"] == "US" and FINNHUB_API_KEY:
        try:
            d_from = datetime.fromtimestamp(cutoff_ts, tz=timezone.utc).strftime("%Y-%m-%d")
            d_to = datetime.fromtimestamp(now_ts, tz=timezone.utc).strftime("%Y-%m-%d")
            fn_url = (f"https://finnhub.io/api/v1/company-news?symbol={urllib.parse.quote(sym_display)}"
                      f"&from={d_from}&to={d_to}&token={FINNHUB_API_KEY}")
            items = HTTP.get(fn_url, timeout=6).json()
            if isinstance(items, list):
                recent = [
                    it for it in items
                    if float(it.get("datetime", 0)) >= cutoff_ts and is_relevant_news(it.get("headline", ""))
                ]
                if recent:
                    recent.sort(key=lambda x: float(x.get("datetime", 0)), reverse=True)
                    top = recent[0]
                    latest_news = (float(top["datetime"]), top.get("headline", "").strip(), top.get("url", ""))
        except Exception:
            pass

    if not latest_news:
        try:
            search_url = f"https://query1.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(sym_yahoo)}&newsCount=12&quotesCount=0"
            r = HTTP.get(search_url, headers=headers, timeout=6)
            if r.status_code == 200:
                items = r.json().get("news", [])
                recent = [
                    it for it in items
                    if float(it.get("providerPublishTime", 0)) >= cutoff_ts and is_relevant_news(it.get("title", ""))
                ]
                if recent:
                    recent.sort(key=lambda x: float(x.get("providerPublishTime", 0)), reverse=True)
                    top = recent[0]
                    latest_news = (float(top["providerPublishTime"]), top.get("title", "").strip(), top.get("link", ""))
        except Exception:
            pass

    if latest_news:
        pub_ts, title, url = latest_news
        hours_ago = max(1, int((now_ts - pub_ts) // 3600))
        short_title = title if len(title) <= 90 else title[:87].rstrip() + "..."
        if url:
            news_text = f'<a href="{esc_html(url)}">{esc_html(short_title)}</a> (منذ {hours_ago} س)'
        else:
            news_text = f'{esc_html(short_title)} (منذ {hours_ago} س)'

    return industry, sector, news_text

def fetch_yahoo_candles(yahoo_sym: str, interval="1d", rng="6mo"):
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
                o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
                if o is None or c is None or o <= 0 or c <= 0:
                    continue
                o, c = float(o), float(c)
                h = float(h) if (h is not None and h > 0) else max(o, c)
                l = float(l) if (l is not None and l > 0) else min(o, c)
                rows.append({
                    "ts": int(t),
                    "time": pd.to_datetime(t, unit="s"),
                    "open": o,
                    "high": max(h, o, c),
                    "low": min(l, o, c),
                    "close": c,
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
            lbl = "Pre-Market 🌅"
            short_lbl = "Pre-Market"
        elif post_p.get("start", 0) <= last_ts < post_p.get("end", 0):
            lbl = "After-Hours 🌙"
            short_lbl = "After-Hours"
        elif reg_p.get("start", 0) <= last_ts < reg_p.get("end", 0):
            lbl = "Market Live 🟢"
            short_lbl = "Live"
        else:
            lbl = "Market Live 🟢"
            short_lbl = "Live"
        candidates.append((last_ts, last_close, lbl, short_lbl))

    if meta.get("preMarketPrice") and meta.get("preMarketTime"):
        candidates.append((int(meta["preMarketTime"]), float(meta["preMarketPrice"]), "Pre-Market 🌅", "Pre-Market"))
    if meta.get("postMarketPrice") and meta.get("postMarketTime"):
        candidates.append((int(meta["postMarketTime"]), float(meta["postMarketPrice"]), "After-Hours 🌙", "After-Hours"))
    if meta.get("regularMarketPrice") and meta.get("regularMarketTime"):
        candidates.append((int(meta["regularMarketTime"]), float(meta["regularMarketPrice"]), "Market Live 🟢", "Live"))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        best_ts, best_price, best_label, short_lbl = candidates[0]
        if info["market"] == "US":
            td_p = fetch_twelve_live(info["display"])
            if td_p and td_p > 0:
                best_price = td_p
        dt_utc = datetime.fromtimestamp(best_ts, tz=timezone.utc).strftime("%H:%M UTC")
        return best_price, f"{best_label} ({dt_utc})", short_lbl

    fallback = float(df_daily["close"].iloc[-1])
    return fallback, "Last Close", "Live"

def build_summary_report(df_daily: pd.DataFrame, df_hourly: pd.DataFrame, live_price: float, meta_daily: dict):
    """بناء التقرير التحليلي الأول مع حماية ضد فجوات التقسيم العكسي (Reverse Split)."""
    df = df_daily.copy()
    df.iloc[-1, df.columns.get_loc("close")] = live_price
    df.iloc[-1, df.columns.get_loc("high")] = max(df["high"].iloc[-1], live_price)
    last_low = float(df["low"].iloc[-1])
    df.iloc[-1, df.columns.get_loc("low")] = min(last_low, live_price) if last_low > 0 else live_price

    split_warning = False
    if len(df) >= 3:
        recent_closes = df["close"].tail(15)
        max_c = float(recent_closes.max())
        min_c = float(recent_closes.min())
        if min_c > 0 and (max_c / min_c) > 4.0:
            split_warning = True

    tr_d = pd.concat([
        df["high"] - df["low"],
        (df["high"] - df["close"].shift()).abs(),
        (df["low"] - df["close"].shift()).abs()
    ], axis=1).max(axis=1)

    raw_atr = float(tr_d.tail(14).median()) if len(tr_d) >= 14 else live_price * 0.04
    if pd.isna(raw_atr) or raw_atr <= 0:
        atr_d = live_price * 0.04
    else:
        atr_d = min(raw_atr, live_price * 0.15)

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

    if split_warning:
        pivot_highs = [x for x in pivot_highs if x <= live_price * 3.0]
        pivot_lows = [x for x in pivot_lows if x >= live_price * 0.25]

    hist_min = float(df["low"].iloc[:-1].min()) if len(df) > 1 else float(df["low"].min())
    if split_warning and hist_min < live_price * 0.25:
        hist_min = live_price * 0.70

    w52_low = meta_daily.get("fiftyTwoWeekLow")
    if w52_low and float(w52_low) > 0 and (not split_warning or float(w52_low) >= live_price * 0.25):
        major_low = min(float(w52_low), hist_min)
    else:
        major_low = hist_min

    min_gap = max(atr_d * 0.35, live_price * 0.025)

    def pick_zones(levels):
        out = []
        for x in levels:
            if all(abs(x - y) > min_gap for y in out):
                out.append(x)
        return out[:4]

    demand = pick_zones(sorted([x for x in pivot_lows if 0 < x < live_price * 0.985], reverse=True))
    supply = pick_zones(sorted([x for x in pivot_highs if x > live_price * 1.015]))

    sup1 = demand[0] if len(demand) >= 1 else round(max(live_price - atr_d * 0.6, live_price * 0.85), 4)
    sup2 = demand[1] if len(demand) >= 2 else round(max(sup1 - atr_d * 0.8, sup1 * 0.85), 4)

    if len(demand) >= 3 and demand[2] > major_low * 1.04:
        sup3 = demand[2]
        sup3_label = "دعم متوسط"
    elif major_low < sup2 * 0.97:
        sup3 = major_low
        sup3_label = "قاع رئيسي / 52 أسبوعاً"
    else:
        sup3 = round(max(sup2 - atr_d * 1.0, major_low, sup2 * 0.75), 4)
        sup3_label = "دعم ممتد"

    show_separate_major = major_low < sup3 * 0.97

    t1 = supply[0] if len(supply) >= 1 else round(live_price + atr_d * 1.2, 4)
    t2 = supply[1] if len(supply) >= 2 else round(t1 + atr_d * 1.5, 4)
    t3 = supply[2] if len(supply) >= 3 else round(t2 + atr_d * 2.0, 4)

    sl_buffer1 = min(max(atr_d * 0.25, sup1 * 0.03), sup1 * 0.15)
    sl_buffer2 = min(max(atr_d * 0.25, sup2 * 0.03), sup2 * 0.15)
    sl_buffer3 = min(max(atr_d * 0.25, sup3 * 0.03), sup3 * 0.15)

    sl1 = round(max(sup1 - sl_buffer1, 0.0001), 4)
    sl2 = round(max(sup2 - sl_buffer2, 0.0001), 4)
    sl3 = round(max(sup3 - sl_buffer3, 0.0001), 4)

    dist_to_sup1_pct = ((live_price - sup1) / live_price) * 100
    if split_warning:
        entry_advice = "⚠️ تنبيه: رُصدت فجوة سعرية/تقسيم عكسي محتمل — يُفضل التحقق من الشارت يدوياً"
    elif dist_to_sup1_pct <= 5.0:
        entry_advice = f"✅ السعر قريب من الدعم الأول (فرق {dist_to_sup1_pct:.1f}%) — مناسب للمراقبة والدخول"
    elif dist_to_sup1_pct <= 12.0:
        entry_advice = f"⚖️ السعر متوسط البعد عن الدعم ({dist_to_sup1_pct:.1f}%) — يفضل الدخول على دفعات"
    else:
        entry_advice = f"⚠️ السعر بعيد عن الدعم ({dist_to_sup1_pct:.1f}%) — يفضل انتظار التراجع قرب {fmt_price(sup1)}"

    delta = df["close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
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
        "sup1": sup1, "sup2": sup2, "sup3": sup3, "sup3_label": sup3_label,
        "major_low": major_low, "show_separate_major": show_separate_major,
        "t1": t1, "t2": t2, "t3": t3,
        "sl1": sl1, "sl2": sl2, "sl3": sl3,
        "entry_advice": entry_advice,
        "rsi": rsi, "macd_bull": macd_bull,
        "pattern": pattern,
        "split_warning": split_warning
    }

def analyze_timeframe(df_in: pd.DataFrame, live_price: float, max_candles: int = 130, major_low: float = None, min_supplies: int = 3, use_historical_sl: bool = False):
    """استخراج احترافي لمناطق العرض والطلب + خط الاتجاه الهابط التلقائي + مؤشر RSI (14)."""
    df = df_in.tail(max_candles).copy().reset_index(drop=True)
    df.iloc[-1, df.columns.get_loc("close")] = live_price
    df.iloc[-1, df.columns.get_loc("high")] = max(df["high"].iloc[-1], live_price)
    last_low = float(df["low"].iloc[-1])
    df.iloc[-1, df.columns.get_loc("low")] = min(last_low, live_price) if last_low > 0 else live_price

    # حساب مؤشر RSI (14) باستخدام Wilder's Smoothing المطابق لـ TradingView
    delta = df["close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    df["rsi"] = (100 - (100 / (1 + rs))).fillna(50.0)

    # حساب خط الاتجاه الهابط التلقائي (Descending Trendline)
    trendline = None
    if len(df) >= 12:
        highs = df["high"].values
        idx1 = int(np.argmax(highs))
        p1_val = float(highs[idx1])
        search_end = int(len(df) * 0.90)
        if idx1 + 4 < search_end:
            slopes = [
                (float(highs[j]) - p1_val) / (j - idx1)
                for j in range(idx1 + 3, search_end)
            ]
            # نختار أقل ميل سالب حدةً (الأقرب ليكون خط مقاومة مائل للسعر)
            neg_indices = [k for k, s in enumerate(slopes) if s < 0]
            if neg_indices:
                best_k = max(neg_indices, key=lambda k: slopes[k])
                slope = slopes[best_k]
                end_idx = len(df) - 1
                end_val = p1_val + slope * (end_idx - idx1)
                trendline = (idx1, p1_val, end_idx, end_val)

    # استخدام ATR فقط لحساب سُمك المنطقة والتباعد الأدنى بين المستويات
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - df["close"].shift()).abs(),
        (df["low"] - df["close"].shift()).abs()
    ], axis=1).max(axis=1)

    raw_atr = float(tr.tail(14).median()) if len(tr) >= 14 else live_price * 0.025
    atr = min(raw_atr, live_price * 0.12) if (not pd.isna(raw_atr) and raw_atr > 0) else live_price * 0.025

    valid_lows = df["low"][df["low"] > 0]
    y_range_est = max(float(df["high"].max()) - float(valid_lows.min()), live_price * 0.05) if not valid_lows.empty else live_price * 0.10

    zone_half_h = atr * 0.20
    min_gap = max(atr * 0.55, y_range_est * 0.035)

    # 1) استخراج جميع القمم والقيعان الحقيقية (رئيسية + فرعية) لتفعيل تبادل الأدوار
    all_pivots = []
    n = len(df)
    for i in range(1, n - 1):
        low_i = float(df["low"].iloc[i])
        high_i = float(df["high"].iloc[i])
        body_min = float(min(df["open"].iloc[i], df["close"].iloc[i]))
        body_max = float(max(df["open"].iloc[i], df["close"].iloc[i]))

        is_maj_low = (2 <= i <= n - 3) and (low_i == df["low"].iloc[i-2:i+3].min())
        is_maj_high = (2 <= i <= n - 3) and (high_i == df["high"].iloc[i-2:i+3].max())
        is_min_low = low_i == df["low"].iloc[i-1:i+2].min()
        is_min_high = high_i == df["high"].iloc[i-1:i+2].max()

        if is_maj_low or is_min_low:
            z_top = min(max(body_min, low_i + zone_half_h), low_i + atr * 0.42)
            all_pivots.append((low_i, low_i, z_top, 2 if is_maj_low else 1))

        if is_maj_high or is_min_high:
            z_bot = max(min(body_max, high_i - zone_half_h), high_i - atr * 0.42)
            all_pivots.append((high_i, z_bot, high_i, 2 if is_maj_high else 1))

    tf_min = float(df["low"].iloc[:-1].min()) if len(df) > 1 else float(df["low"].min())
    all_pivots.append((tf_min, tf_min, tf_min + zone_half_h, 2))
    if major_low and major_low > 0:
        all_pivots.append((major_low, major_low, major_low + zone_half_h, 3))

    def score_level(z_bot, z_top, base_weight):
        touches = ((df["low"] <= z_top) & (df["high"] >= z_bot)).sum()
        return base_weight + min(int(touches), 6) * 0.35

    cand_demands = []
    cand_supplies = []

    for lvl, z_bot, z_top, w in all_pivots:
        if lvl <= 0:
            continue
        sc = score_level(z_bot, z_top, w)
        if lvl < live_price * 0.996:
            cand_demands.append((lvl, z_bot, min(z_top, live_price * 0.998), sc))
        elif lvl > live_price * 1.004:
            cand_supplies.append((lvl, max(z_bot, live_price * 1.002), z_top, sc))

    def select_clean_zones(candidates, max_zones=8, sort_asc=True):
        chosen = []
        for lvl, z_bot, z_top, sc in sorted(candidates, key=lambda x: x[3], reverse=True):
            if all(abs(lvl - c[0]) > min_gap for c in chosen):
                chosen.append((lvl, z_bot, z_top))
        chosen.sort(key=lambda x: x[0], reverse=(not sort_asc))
        return [(z_bot, z_top) for _, z_bot, z_top in chosen[:max_zones]]

    demands = select_clean_zones(cand_demands, max_zones=8, sort_asc=False)
    supplies = select_clean_zones(cand_supplies, max_zones=10, sort_asc=True)

    if not demands:
        d1 = max(live_price - atr * 0.8, 0.0001)
        demands.append((d1, d1 + zone_half_h))

    if len(supplies) < min_supplies and not cand_supplies:
        step_sup = max(atr * 1.1, live_price * 0.01)
        while len(supplies) < min_supplies:
            last_top = supplies[-1][1] if supplies else live_price
            next_top = last_top + step_sup
            supplies.append((max(next_top - zone_half_h, live_price * 1.002), next_top))

    sl_anchors = [d_bot for d_bot, _ in demands]

    if use_historical_sl and len(sl_anchors) < 6:
        historical_lows = []
        full_n = len(df_in)
        for i in range(2, full_n - 2):
            low_i = float(df_in["low"].iloc[i])
            if 0 < low_i < live_price * 0.996 and low_i == df_in["low"].iloc[i-2:i+3].min():
                historical_lows.append(low_i)

        last_anchor = min(sl_anchors) if sl_anchors else live_price
        for h_low in sorted(historical_lows, reverse=True):
            if h_low < last_anchor - min_gap:
                sl_anchors.append(h_low)
                last_anchor = h_low
            if len(sl_anchors) >= 6:
                break

    def calc_real_sl(anchor):
        buf = min(max(atr * 0.25, anchor * 0.015), anchor * 0.08)
        return round(max(anchor - buf, 0.0001), 4)

    stop_losses = [(calc_real_sl(anc), f"SL{idx}") for idx, anc in enumerate(sl_anchors[:6], start=1)]

    sl1 = stop_losses[0][0]
    sl2 = stop_losses[1][0] if len(stop_losses) >= 2 else sl1
    sl3 = stop_losses[2][0] if len(stop_losses) >= 3 else sl2

    return {
        "df": df, "price": live_price, "atr": atr,
        "demands": demands, "supplies": supplies,
        "stop_losses": stop_losses,
        "trendline": trendline,
        "sl1": sl1, "sl2": sl2, "sl3": sl3
    }

def render_classic_chart(info: dict, plan: dict, chart_title: str, date_fmt: str, session_label: str):
    """رسم الشارت الاحترافي مع خط الاتجاه الهابط ومؤشر RSI (14) في لوحة سفلية."""
    df = plan["df"].reset_index(drop=True)
    n = len(df)

    valid_lows = df["low"][df["low"] > 0]
    lowest_sl = min((v for v, _ in plan["stop_losses"]), default=float(plan["sl1"]))
    y_min = float(valid_lows.min()) if not valid_lows.empty else lowest_sl
    y_max = float(df["high"].max())
    y_min = min(y_min, plan["price"], lowest_sl)
    y_max = max(y_max, plan["price"])

    supply_tops = [z[1] for z in plan["supplies"][:3]]
    if supply_tops:
        y_max = max(y_max, min(max(supply_tops), y_max + (y_max - y_min) * 0.45))

    pad = (y_max - y_min) * 0.10 if y_max > y_min else plan["price"] * 0.03
    y_lo = max(0.0, y_min - pad)
    y_hi = y_max + pad

    fig, (ax, ax_rsi) = plt.subplots(
        2, 1, figsize=(10.5, 6.4), dpi=150, sharex=True,
        gridspec_kw={"height_ratios": [3.5, 1], "hspace": 0.06}
    )
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")
    ax_rsi.set_facecolor("#f8fafc")

    labels = []

    for z_bot, z_top in plan["demands"]:
        ax.axhspan(z_bot, z_top, color="#86efac", alpha=0.45, zorder=1)
        ax.axhline(z_bot, color="#22c55e", linewidth=0.5, alpha=0.5, zorder=1)
        mid_y = (z_bot + z_top) / 2.0
        if y_lo <= mid_y <= y_hi:
            labels.append((z_bot, f"{fmt_price(z_bot)}", "#15803d", 7.0, False))

    for z_bot, z_top in plan["supplies"]:
        ax.axhspan(z_bot, z_top, color="#fca5a5", alpha=0.42, zorder=1)
        ax.axhline(z_top, color="#ef4444", linewidth=0.5, alpha=0.45, zorder=1)
        mid_y = (z_bot + z_top) / 2.0
        if y_lo <= mid_y <= y_hi:
            labels.append((z_top, f"{fmt_price(z_top)}", "#b91c1c", 7.0, False))

    for sl_val, sl_name in plan["stop_losses"]:
        ax.axhline(sl_val, color="#84cc16", linestyle="--", linewidth=0.95, alpha=0.9, zorder=2)
        if y_lo <= sl_val <= y_hi:
            labels.append((sl_val, f"{fmt_price(sl_val)} ({sl_name})", "#4d7c0f", 6.8, False))

    # رسم الشموع
    for i, row in df.iterrows():
        is_up = row["close"] >= row["open"]
        c_color = "#22c55e" if is_up else "#ef4444"
        ax.plot([i, i], [row["low"], row["high"]], color=c_color, linewidth=1.0, zorder=3)
        body_bot = min(row["open"], row["close"])
        body_h = max(abs(row["close"] - row["open"]), plan["atr"] * 0.025)
        ax.bar(i, body_h, bottom=body_bot, width=0.58, color=c_color, edgecolor=c_color, zorder=4)

    # رسم خط الاتجاه الهابط (Trendline)
    if plan.get("trendline"):
        x1, y1, x2, y2 = plan["trendline"]
        ax.plot([x1, x2], [y1, y2], color="#0f172a", linestyle="-", linewidth=1.5, alpha=0.9, zorder=5)

    ax.axhline(plan["price"], color="#0284c7", linestyle=":", linewidth=1.0, alpha=0.85, zorder=5)
    labels.append((plan["price"], f"{fmt_price(plan['price'])} ◄", "#0369a1", 7.4, True))

    live_item = [x for x in labels if x[4]][0]
    live_y = live_item[0]

    min_label_gap = (y_hi - y_lo) * 0.032

    above = sorted([x for x in labels if (not x[4]) and x[0] >= live_y], key=lambda x: x[0])
    below = sorted([x for x in labels if (not x[4]) and x[0] < live_y], key=lambda x: x[0], reverse=True)

    final_to_draw = [(live_item, live_y)]

    prev_y = live_y
    for item in above:
        y_draw = max(item[0], prev_y + min_label_gap)
        if y_draw <= y_hi:
            final_to_draw.append((item, y_draw))
            prev_y = y_draw

    prev_y = live_y
    for item in below:
        y_draw = min(item[0], prev_y - min_label_gap)
        if y_draw >= y_lo:
            final_to_draw.append((item, y_draw))
            prev_y = y_draw

    for (y_real, txt, col, fsz, is_live), y_draw in final_to_draw:
        if is_live:
            ax.text(
                n + 0.8, y_draw, txt, color=col, fontsize=fsz,
                va="center", ha="left", fontweight="bold", clip_on=False, zorder=7,
                bbox=dict(facecolor="#ffffff", edgecolor="#0284c7", boxstyle="round,pad=0.18", alpha=0.95, linewidth=0.8)
            )
        else:
            ax.text(
                n + 0.8, y_draw, txt, color=col, fontsize=fsz,
                va="center", ha="left", fontweight="bold", clip_on=False, zorder=6
            )

    legend_elements = [
        Patch(facecolor="#86efac", edgecolor="none", alpha=0.7, label="Demand"),
        Patch(facecolor="#fca5a5", edgecolor="none", alpha=0.7, label="Supply"),
        Line2D([0], [0], color="#84cc16", linestyle="--", linewidth=1.1, label="Stop Loss"),
        Line2D([0], [0], color="#0f172a", linestyle="-", linewidth=1.4, label="Trendline"),
    ]
    ax.legend(handles=legend_elements, loc="upper left", frameon=True, facecolor="#ffffff", edgecolor="#cbd5e1", fontsize=8.0)

    ax.set_xlim(-1, n + 10.5)
    ax.set_ylim(y_lo, y_hi)
    ax.tick_params(axis="y", labelsize=8.5, colors="#334155")
    ax.grid(color="#e2e8f0", linestyle="-", linewidth=0.5, zorder=0)

    for spine in ax.spines.values():
        spine.set_color("#64748b")
        spine.set_linewidth(0.8)

    ax.set_title(f"{info['display']} - {chart_title} | {session_label}: {fmt_price(plan['price'])}", fontsize=10.5, fontweight="bold", color="#0f172a", pad=8)

    # رسم لوحة مؤشر RSI (14)
    rsi_vals = df["rsi"].values
    last_rsi = float(rsi_vals[-1]) if len(rsi_vals) > 0 else 50.0
    ax_rsi.plot(range(n), rsi_vals, color="#2563eb", linewidth=1.3, zorder=3)
    ax_rsi.axhline(70, color="#ef4444", linestyle="--", linewidth=0.7, alpha=0.7)
    ax_rsi.axhline(30, color="#22c55e", linestyle="--", linewidth=0.7, alpha=0.7)
    ax_rsi.fill_between(range(n), 30, 70, color="#e2e8f0", alpha=0.35, zorder=1)
    ax_rsi.set_ylim(0, 100)
    ax_rsi.set_yticks([30, 50, 70])
    ax_rsi.tick_params(axis="y", labelsize=7.5, colors="#334155")
    ax_rsi.grid(color="#e2e8f0", linestyle="-", linewidth=0.4, zorder=0)
    ax_rsi.text(
        n + 0.8, last_rsi, f"RSI: {last_rsi:.1f}", color="#1d4ed8",
        fontsize=7.2, va="center", ha="left", fontweight="bold", clip_on=False
    )

    for spine in ax_rsi.spines.values():
        spine.set_color("#64748b")
        spine.set_linewidth(0.8)

    tick_indices = np.linspace(0, n - 1, min(7, n), dtype=int)
    ax_rsi.set_xticks(tick_indices)
    ax_rsi.set_xticklabels([df["time"].iloc[idx].strftime(date_fmt) for idx in tick_indices], fontsize=8, color="#334155")

    buf = io.BytesIO()
    plt.subplots_adjust(left=0.07, right=0.88, top=0.93, bottom=0.07, hspace=0.06)
    plt.savefig(buf, format="png", facecolor="#ffffff")
    plt.close(fig)
    buf.seek(0)
    return buf

def send_telegram_analysis(chat_id: str, raw_symbol: str):
    info = resolve_symbol(raw_symbol)
    print(f"Analyzing {info['display']} for chat {chat_id}...", flush=True)
    try:
        HTTP.post(f"{TG_API}/sendChatAction", json={"chat_id": chat_id, "action": "typing"}, timeout=5)
    except Exception:
        pass

    df_daily, meta_daily, full_name = fetch_yahoo_candles(info["yahoo"], interval="1d", rng="1y")
    if df_daily is None:
        HTTP.post(f"{TG_API}/sendMessage", json={
            "chat_id": chat_id,
            "text": f"⚠️ تعذر جلب بيانات الرمز <b>{esc_html(info['display'])}</b> حالياً.",
            "parse_mode": "HTML"
        }, timeout=10)
        return

    industry, sector, news_text = fetch_company_profile_and_news(info, full_name)

    massive_block = ""
    if info["market"] == "US" and MASSIVE_API_KEY:
        split_txt, short_txt = fetch_massive_extras(info["display"])
        if short_txt:
            massive_block += f"🩳 <b>Short Interest:</b> {esc_html(short_txt)}\n"
        if split_txt:
            massive_block += f"✂️ <b>آخر تقسيم:</b> {esc_html(split_txt)}\n"

    df_weekly, _, _ = fetch_yahoo_candles(info["yahoo"], interval="1wk", rng="5y")
    df_1h, _, _ = fetch_yahoo_candles(info["yahoo"], interval="1h", rng="2mo")
    df_2h = resample_to_2h(df_1h)
    df_15m, _, _ = fetch_yahoo_candles(info["yahoo"], interval="15m", rng="10d")
    df_5m, meta_5m, _ = fetch_yahoo_candles(info["yahoo"], interval="5m", rng="2d")

    live_price, session_tag, session_short = get_true_live_price(info, df_5m, meta_5m, df_daily, meta_daily)
    summary = build_summary_report(df_daily, df_1h, live_price, meta_daily)

    cur = esc_html(info["currency"])
    rsi_status = "تشبع شرائي 🔥" if summary["rsi"] >= 70 else ("تشبع بيعي 🧊" if summary["rsi"] <= 30 else "متوازن ⚖️")
    macd_status = "إيجابي صاعد 🟢" if summary["macd_bull"] else "سلبي هابط 🔴"

    tv_url = f"https://www.tradingview.com/chart/?symbol={urllib.parse.quote(info['tv'])}"
    links = f'🔗 <a href="{tv_url}">TradingView</a>'
    if info["market"] == "US":
        s_low = info["display"].lower()
        s_up = info["display"].upper()
        links += (
            f' | <a href="https://chartexchange.com/symbol/nasdaq-{s_low}/">ChartExchange</a>'
            f' | <a href="https://chartexchange.com/symbol/nasdaq-{s_low}/borrow-fee/">Borrow Fee</a>'
            f' | <a href="https://dilutiontracker.com/app/search/{s_up}">Dilution</a>'
        )

    major_line = ""
    if summary["show_separate_major"]:
        major_line = f"   • 🏛️ <b>الدعم الرئيسي (قاع 52 أسبوعاً):</b> <code>{fmt_price(summary['major_low'])} {cur}</code>\n"

    first_message = (
        f"📊 <b>التحليل الفني: {esc_html(full_name)} ({esc_html(info['display'])})</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"🏭 <b>النشاط:</b> {esc_html(industry)} | <b>القطاع:</b> {esc_html(sector)}\n"
        f"📰 <b>خبر اليوم:</b> {news_text}\n"
        f"{massive_block}"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💵 <b>السعر الحالي [{esc_html(session_tag)}]:</b> <code>{fmt_price(live_price)} {cur}</code>\n"
        f"📐 <b>الحالة الفنية:</b> {esc_html(summary['pattern'])}\n"
        f"💡 <b>قرار الدخول:</b> {esc_html(summary['entry_advice'])}\n\n"
        f"🟢 <b>مناطق الدخول / الدعم (Demand):</b>\n"
        f"   • الدعم الأول: <code>{fmt_price(summary['sup1'])} {cur}</code>\n"
        f"   • الدعم الثاني: <code>{fmt_price(summary['sup2'])} {cur}</code>\n"
        f"   • الدعم الثالث ({esc_html(summary['sup3_label'])}): <code>{fmt_price(summary['sup3'])} {cur}</code>\n"
        f"{major_line}\n"
        f"🎯 <b>الأهداف السعرية (Targets):</b>\n"
        f"   • الهدف الأول (T1): <code>{fmt_price(summary['t1'])} {cur}</code>\n"
        f"   • الهدف الثاني (T2): <code>{fmt_price(summary['t2'])} {cur}</code>\n"
        f"   • الهدف الثالث (T3): <code>{fmt_price(summary['t3'])} {cur}</code>\n\n"
        f"🛑 <b>إدارة المخاطر (Stop Loss):</b>\n"
        f"   • وقف أول (SL1): <code>{fmt_price(summary['sl1'])} {cur}</code>\n"
        f"   • وقف ثاني (SL2): <code>{fmt_price(summary['sl2'])} {cur}</code>\n"
        f"   • وقف ثالث (SL3): <code>{fmt_price(summary['sl3'])} {cur}</code>\n\n"
        f"📈 <b>المؤشرات:</b> RSI <code>{summary['rsi']:.1f}</code> ({rsi_status}) | MACD: {macd_status}\n"
        f"{links}"
    )

    HTTP.post(f"{TG_API}/sendMessage", json={
        "chat_id": chat_id,
        "text": first_message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }, timeout=15)

    major_low = summary["major_low"]
    plan_d = analyze_timeframe(df_daily, live_price, max_candles=130, min_supplies=3)
    plan_2h = analyze_timeframe(df_2h if df_2h is not None else df_daily, live_price, max_candles=120, min_supplies=3)
    plan_w = analyze_timeframe(df_weekly if df_weekly is not None else df_daily, live_price, max_candles=104, major_low=major_low, min_supplies=3, use_historical_sl=True)
    plan_15m = analyze_timeframe(df_15m if df_15m is not None else df_5m, live_price, max_candles=110, min_supplies=3)

    sym_esc = esc_html(info['display'])
    charts_to_send = [
        (plan_d, "Daily (6M)", "%d %b", f"📈 <b>{sym_esc} • الشارت اليومي ومناطق العرض والطلب</b>"),
        (plan_2h, "2H", "%d %b %H:%M", f"⏱️ <b>{sym_esc} • شارت الساعتين (2H) ومناطق العرض والطلب</b>"),
        (plan_w, "Weekly (2Y)", "%b %y", f"🗓️ <b>{sym_esc} • الشارت الأسبوعي (Weekly) ومناطق العرض والطلب</b>"),
        (plan_15m, "15m", "%d %b %H:%M", f"⚡ <b>{sym_esc} • شارت 15 دقيقة ومناطق العرض والطلب</b>"),
    ]

    for pl, title_en, d_fmt, cap in charts_to_send:
        img_buf = render_classic_chart(info, pl, title_en, d_fmt, session_short)
        HTTP.post(
            f"{TG_API}/sendPhoto",
            data={"chat_id": chat_id, "caption": cap, "parse_mode": "HTML"},
            files={"photo": ("chart.png", img_buf, "image/png")},
            timeout=25
        )
        time.sleep(0.35)

def run_bot_polling():
    global HTTP
    for attempt in range(10):
        try:
            HTTP = create_resilient_session()
            me = HTTP.get(f"{TG_API}/getMe", timeout=12).json()
            print("Bot info:", me, flush=True)
            wh = HTTP.get(f"{TG_API}/deleteWebhook", params={"drop_pending_updates": False}, timeout=12).json()
            print("deleteWebhook:", wh, flush=True)
            break
        except Exception as e:
            print(f"Init attempt {attempt+1} failed: {e}", flush=True)
            time.sleep(3)

    if ALLOWED_CHAT_ID:
        try:
            HTTP.post(f"{TG_API}/sendMessage", json={
                "chat_id": ALLOWED_CHAT_ID,
                "text": "✅ البوت متصل وجاهز بالتقرير التحليلي + 4 شارتات بالسعر اللحظي Live!"
            }, timeout=10)
        except Exception as e:
            print("Startup notify failed:", e, flush=True)

    offset = 0
    while True:
        try:
            r = HTTP.get(f"{TG_API}/getUpdates", params={"offset": offset, "timeout": 20}, timeout=25).json()
            if not r.get("ok"):
                time.sleep(5)
                continue

            for upd in r.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or upd.get("channel_post") or upd.get("edited_message")
                if not msg or "text" not in msg:
                    continue
                chat_id = str(msg["chat"]["id"])
                text = msg["text"].strip()
                if "@" in text:
                    text = text.split("@")[0].strip()

                if text == "/id":
                    HTTP.post(f"{TG_API}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": f"🆔 رقم المحادثة (CHAT_ID):\n<code>{chat_id}</code>",
                        "parse_mode": "HTML"
                    }, timeout=10)
                    continue

                if text.lower().startswith("/start"):
                    parts = text.split(maxsplit=1)
                    if len(parts) > 1 and parts[1].strip():
                        ticker = parts[1].strip()
                        send_telegram_analysis(chat_id, ticker)
                    else:
                        HTTP.post(f"{TG_API}/sendMessage", json={
                            "chat_id": chat_id,
                            "text": "أهلاً بك! 👋 أرسل أي رمز سهم (مثل TPET أو SMCI أو 4040 أو GOLD) وسأرسل لك التقرير التحليلي متبوعاً بـ 4 شارتات بالسعر اللحظي Live."
                        }, timeout=10)
                elif text == "/help":
                    HTTP.post(f"{TG_API}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": "أهلاً بك! 👋 أرسل أي رمز سهم (مثل TPET أو SMCI أو 4040 أو GOLD) وسأرسل لك التقرير التحليلي متبوعاً بـ 4 شارتات بالسعر اللحظي Live."
                    }, timeout=10)
                elif len(text) <= 20:
                    send_telegram_analysis(chat_id, text)
        except Exception as e:
            print("Polling connection reset (retrying in 3s):", e, flush=True)
            HTTP = create_resilient_session()
            time.sleep(3)

if __name__ == "__main__":
    run_bot_polling()
