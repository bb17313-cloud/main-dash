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
            lbl = "Pre-Market"
        elif post_p.get("start", 0) <= last_ts < post_p.get("end", 0):
            lbl = "After-Hours"
        elif reg_p.get("start", 0) <= last_ts < reg_p.get("end", 0):
            lbl = "Live"
        else:
            lbl = "Live"
        candidates.append((last_ts, last_close, lbl))

    if meta.get("preMarketPrice") and meta.get("preMarketTime"):
        candidates.append((int(meta["preMarketTime"]), float(meta["preMarketPrice"]), "Pre-Market"))
    if meta.get("postMarketPrice") and meta.get("postMarketTime"):
        candidates.append((int(meta["postMarketTime"]), float(meta["postMarketPrice"]), "After-Hours"))
    if meta.get("regularMarketPrice") and meta.get("regularMarketTime"):
        candidates.append((int(meta["regularMarketTime"]), float(meta["regularMarketPrice"]), "Live"))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        best_ts, best_price, best_label = candidates[0]
        if info["market"] == "US":
            td_p = fetch_twelve_live(info["display"])
            if td_p and td_p > 0:
                best_price = td_p
        return best_price, best_label

    fallback = float(df_daily["close"].iloc[-1])
    return fallback, "Live"

def analyze_timeframe(df_in: pd.DataFrame, live_price: float, max_candles: int = 130, major_low: float = None):
    """استخراج كل مناطق الطلب (Demand) والعرض (Supply) و3 مستويات وقف خسارة (SL1, SL2, SL3) للفاصل المحدد."""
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

    raw_demands = []
    raw_supplies = []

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
        "df": df,
        "price": live_price,
        "atr": atr,
        "demands": demands,
        "supplies": supplies,
        "sl1": sl1,
        "sl2": sl2,
        "sl3": sl3
    }

def render_classic_chart(info: dict, plan: dict, chart_title: str, date_fmt: str, session_label: str):
    """رسم الشارت بنفس الإعدادات والألوان والشكل الظاهر في الصور."""
    df = plan["df"].reset_index(drop=True)
    n = len(df)

    fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")

    # 1. مناطق الطلب (Demand - أشرطة خضراء أفقية شفافة)
    for z_bot, z_top in plan["demands"]:
        ax.axhspan(z_bot, z_top, color="#86efac", alpha=0.45, zorder=1)
        ax.axhline(z_bot, color="#22c55e", linewidth=0.5, alpha=0.5, zorder=1)
        mid_y = (z_bot + z_top) / 2.0
        ax.text(n + 0.6, mid_y, f"{fmt_price(z_bot)}", color="#15803d", fontsize=7.5, va="center", ha="left", fontweight="bold")

    # 2. مناطق العرض (Supply - أشرطة حمراء أفقية شفافة)
    for z_bot, z_top in plan["supplies"]:
        ax.axhspan(z_bot, z_top, color="#fca5a5", alpha=0.42, zorder=1)
        ax.axhline(z_top, color="#ef4444", linewidth=0.5, alpha=0.45, zorder=1)
        mid_y = (z_bot + z_top) / 2.0
        ax.text(n + 0.6, mid_y, f"{fmt_price(z_top)}", color="#b91c1c", fontsize=7.5, va="center", ha="left", fontweight="bold")

    # 3. مستويات وقف الخسارة الثلاثة (SL1, SL2, SL3)
    for sl_val, sl_name in [(plan["sl1"], "SL1"), (plan["sl2"], "SL2"), (plan["sl3"], "SL3")]:
        ax.axhline(sl_val, color="#84cc16", linestyle="--", linewidth=0.95, alpha=0.9, zorder=2)
        ax.text(n + 0.6, sl_val, f"{fmt_price(sl_val)} ({sl_name})", color="#4d7c0f", fontsize=7.3, va="center", ha="left", fontweight="bold")

    # 4. الشموع اليابانية
    for i, row in df.iterrows():
        is_up = row["close"] >= row["open"]
        c_color = "#22c55e" if is_up else "#ef4444"
        ax.plot([i, i], [row["low"], row["high"]], color=c_color, linewidth=1.0, zorder=3)
        body_bot = min(row["open"], row["close"])
        body_h = max(abs(row["close"] - row["open"]), plan["atr"] * 0.025)
        ax.bar(i, body_h, bottom=body_bot, width=0.58, color=c_color, edgecolor=c_color, zorder=4)

    # 5. السعر اللحظي Live
    ax.axhline(plan["price"], color="#0284c7", linestyle=":", linewidth=1.0, alpha=0.85, zorder=5)
    ax.text(n + 0.6, plan["price"], f"{fmt_price(plan['price'])} ◄", color="#0369a1", fontsize=7.8, va="center", ha="left", fontweight="bold")

    # 6. مفتاح الألوان
    legend_elements = [
        Patch(facecolor="#86efac", edgecolor="none", alpha=0.7, label="Demand"),
        Patch(facecolor="#fca5a5", edgecolor="none", alpha=0.7, label="Supply"),
        Line2D([0], [0], color="#84cc16", linestyle="--", linewidth=1.1, label="Stop Loss"),
    ]
    ax.legend(handles=legend_elements, loc="upper left", frameon=True, facecolor="#ffffff", edgecolor="#cbd5e1", fontsize=8.5)

    # 7. المحاور والتواريخ
    ax.set_xlim(-1, n + 7.5)
    tick_indices = np.linspace(0, n - 1, min(7, n), dtype=int)
    ax.set_xticks(tick_indices)
    ax.set_xticklabels([df["time"].iloc[idx].strftime(date_fmt) for idx in tick_indices], fontsize=8, color="#334155")
    ax.tick_params(axis="y", labelsize=8.5, colors="#334155")
    ax.grid(color="#e2e8f0", linestyle="-", linewidth=0.5, zorder=0)

    for spine in ax.spines.values():
        spine.set_color("#64748b")
        spine.set_linewidth(0.8)

    ax.set_title(f"{info['display']} - {chart_title} | {session_label}: {fmt_price(plan['price'])}", fontsize=10.5, fontweight="bold", color="#0f172a", pad=8)

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", facecolor="#ffffff")
    plt.close(fig)
    buf.seek(0)
    return buf

def send_telegram_analysis(chat_id: str, raw_symbol: str):
    info = resolve_symbol(raw_symbol)
    print(f"Analyzing 4 timeframes for {info['display']}...", flush=True)
    try:
        HTTP.post(f"{TG_API}/sendChatAction", json={"chat_id": chat_id, "action": "upload_photo"}, timeout=5)
    except Exception:
        pass

    df_daily, meta_daily, _ = fetch_yahoo_candles(info["yahoo"], interval="1d", rng="1y")
    if df_daily is None:
        HTTP.post(f"{TG_API}/sendMessage", json={
            "chat_id": chat_id,
            "text": f"⚠️ تعذر جلب بيانات الرمز <b>{esc_html(info['display'])}</b> حالياً.",
            "parse_mode": "HTML"
        }, timeout=10)
        return

    df_weekly, _, _ = fetch_yahoo_candles(info["yahoo"], interval="1wk", rng="2y")
    df_1h, _, _ = fetch_yahoo_candles(info["yahoo"], interval="1h", rng="2mo")
    df_2h = resample_to_2h(df_1h)
    df_15m, _, _ = fetch_yahoo_candles(info["yahoo"], interval="15m", rng="10d")
    df_5m, meta_5m, _ = fetch_yahoo_candles(info["yahoo"], interval="5m", rng="2d")

    live_price, session_label = get_true_live_price(info, df_5m, meta_5m, df_daily, meta_daily)

    hist_min = float(df_daily["low"].iloc[:-1].min()) if len(df_daily) > 1 else float(df_daily["low"].min())
    w52_low = meta_daily.get("fiftyTwoWeekLow")
    major_low = min(float(w52_low), hist_min) if (w52_low and float(w52_low) > 0) else hist_min

    plan_d = analyze_timeframe(df_daily, live_price, max_candles=130, major_low=major_low)
    plan_2h = analyze_timeframe(df_2h if df_2h is not None else df_daily, live_price, max_candles=120, major_low=major_low)
    plan_w = analyze_timeframe(df_weekly if df_weekly is not None else df_daily, live_price, max_candles=104, major_low=major_low)
    plan_15m = analyze_timeframe(df_15m if df_15m is not None else df_5m, live_price, max_candles=110)

    sym_esc = esc_html(info['display'])
    charts_to_send = [
        (plan_d, "Daily (6M)", "%d %b", f"📈 <b>{sym_esc} • الشارت اليومي ومناطق العرض والطلب</b>"),
        (plan_2h, "2H", "%d %b %H:%M", f"⏱️ <b>{sym_esc} • شارت الساعتين (2H) ومناطق العرض والطلب</b>"),
        (plan_w, "Weekly (2Y)", "%b %y", f"🗓️ <b>{sym_esc} • الشارت الأسبوعي (Weekly) ومناطق العرض والطلب</b>"),
        (plan_15m, "15m", "%d %b %H:%M", f"⚡ <b>{sym_esc} • شارت 15 دقيقة ومناطق العرض والطلب</b>"),
    ]

    for pl, title_en, d_fmt, cap in charts_to_send:
        img_buf = render_classic_chart(info, pl, title_en, d_fmt, session_label)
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
                "text": "✅ البوت متصل وجاهز بـ 4 شارتات (يومي + ساعتين + أسبوعي + 15 دقيقة) مع السعر اللحظي Live!"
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

                if text in ("/start", "/help"):
                    HTTP.post(f"{TG_API}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": "أهلاً بك! 👋 أرسل أي رمز سهم (مثل 4040 أو OPTT أو MEDS أو GOLD) وسأرسل لك 4 شارتات (Daily, 2H, Weekly, 15m) بالسعر اللحظي Live ومناطق العرض والطلب والوقف فوراً."
                    }, timeout=10)
                elif len(text) <= 20:
                    send_telegram_analysis(chat_id, text)
        except Exception as e:
            print("Polling connection reset (retrying in 3s):", e, flush=True)
            HTTP = create_resilient_session()
            time.sleep(3)

if __name__ == "__main__":
    run_bot_polling()
