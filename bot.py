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
            if len(rows) < 2:
                continue
            df = pd.DataFrame(rows)
            meta = res.get("meta", {})
            return df, meta, meta.get("shortName") or meta.get("longName") or yahoo_sym
        except Exception:
            continue
    return None, {}, yahoo_sym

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

def get_true_live_price(info: dict, df_daily: pd.DataFrame, meta_daily: dict):
    """يجلب السعر اللحظي الحقيقي (Pre-Market / Live / After-Hours) بمقارنة أحدث توقيت زمني."""
    df_intra, meta_intra, _ = fetch_yahoo_candles(info["yahoo"], interval="5m", rng="2d")
    meta = meta_intra if meta_intra else meta_daily

    candidates = []  # (timestamp, price, session_label)

    if df_intra is not None and len(df_intra) > 0:
        last_row = df_intra.iloc[-1]
        last_ts = int(last_row["ts"])
        last_close = float(last_row["close"])
        periods = meta.get("currentTradingPeriod", {})
        pre_p = periods.get("pre", {})
        reg_p = periods.get("regular", {})
        post_p = periods.get("post", {})

        if pre_p.get("start", 0) <= last_ts < pre_p.get("end", 0):
            lbl = "Pre-Market 🌅"
        elif post_p.get("start", 0) <= last_ts < post_p.get("end", 0):
            lbl = "After-Hours 🌙"
        elif reg_p.get("start", 0) <= last_ts < reg_p.get("end", 0):
            lbl = "Market Live 🟢"
        else:
            lbl = "Latest Extended ⏱️"
        candidates.append((last_ts, last_close, lbl))

    if meta.get("preMarketPrice") and meta.get("preMarketTime"):
        candidates.append((int(meta["preMarketTime"]), float(meta["preMarketPrice"]), "Pre-Market 🌅"))
    if meta.get("postMarketPrice") and meta.get("postMarketTime"):
        candidates.append((int(meta["postMarketTime"]), float(meta["postMarketPrice"]), "After-Hours 🌙"))
    if meta.get("regularMarketPrice") and meta.get("regularMarketTime"):
        candidates.append((int(meta["regularMarketTime"]), float(meta["regularMarketPrice"]), "Market Live 🟢"))

    if candidates:
        candidates.sort(key=lambda x: x[0], reverse=True)
        best_ts, best_price, best_label = candidates[0]
        if info["market"] == "US":
            td_p = fetch_twelve_live(info["display"])
            if td_p and td_p > 0:
                best_price = td_p
        dt_utc = datetime.fromtimestamp(best_ts, tz=timezone.utc).strftime("%H:%M UTC")
        return best_price, f"{best_label} ({dt_utc})"

    fallback = float(df_daily["close"].iloc[-1])
    return fallback, "Last Close"

def analyze_dataframe(df_daily: pd.DataFrame, df_hourly: pd.DataFrame, live_price: float, meta_daily: dict = None):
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

    # 1. القمم والقيعان القريبة من فاصل الساعة (1h)
    if df_hourly is not None and len(df_hourly) >= 10:
        h_recent = df_hourly.tail(120).reset_index(drop=True)
        for i in range(2, len(h_recent) - 2):
            win = h_recent.iloc[i-2:i+3]
            if h_recent["low"].iloc[i] == win["low"].min():
                pivot_lows.append(float(h_recent["low"].iloc[i]))
            if h_recent["high"].iloc[i] == win["high"].max():
                pivot_highs.append(float(h_recent["high"].iloc[i]))

    # 2. القمم والقيعان الرئيسية من الفاصل اليومي (1d)
    for i in range(2, len(df) - 2):
        win = df.iloc[i-2:i+3]
        if df["low"].iloc[i] == win["low"].min():
            pivot_lows.append(float(df["low"].iloc[i]))
        if df["high"].iloc[i] == win["high"].max():
            pivot_highs.append(float(df["high"].iloc[i]))

    # 3. القاع الرئيسي التاريخي (قاع الـ 52 أسبوعاً)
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

    # 3 دعوم متدرجة + القاع الرئيسي التاريخي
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

    # الأهداف المتدرجة
    t1 = supply[0] if len(supply) >= 1 else round(live_price + atr_d * 1.2, 4)
    t2 = supply[1] if len(supply) >= 2 else round(t1 + atr_d * 1.5, 4)
    t3 = supply[2] if len(supply) >= 3 else round(t2 + atr_d * 2.0, 4)

    # وقف الخسارة دائماً أسفل الدعم الفعلي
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
        "df": df, "price": live_price, "atr": atr_d,
        "demand": [sup1, sup2, sup3], "supply": [t1, t2, t3],
        "sup1": sup1, "sup2": sup2, "sup3": sup3, "sup3_label": sup3_label,
        "major_low": major_low, "show_separate_major": show_separate_major,
        "t1": t1, "t2": t2, "t3": t3,
        "sl1": sl1, "sl2": sl2, "sl3": sl3,
        "entry_advice": entry_advice,
        "rsi": rsi, "macd_bull": macd_bull,
        "pattern": pattern
    }

def render_chart_image(info: dict, plan: dict, tf_title="Daily + Live"):
    df = plan["df"].tail(80).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=140)
    fig.patch.set_facecolor("#0f172a")
    ax.set_facecolor("#0f172a")

    for i, row in df.iterrows():
        color = "#10b981" if row["close"] >= row["open"] else "#ef4444"
        ax.plot([i, i], [row["low"], row["high"]], color=color, linewidth=1.1)
        body_bottom = min(row["open"], row["close"])
        body_h = max(abs(row["close"] - row["open"]), plan["atr"] * 0.03)
        ax.bar(i, body_h, bottom=body_bottom, width=0.62, color=color, edgecolor=color)

    for idx, d in enumerate(plan["demand"][:3]):
        lbl = f" Support 3: {fmt_price(d)}" if idx == 2 else f" Demand {idx+1}: {fmt_price(d)}"
        ls = "-." if idx == 2 else "-"
        ax.axhline(d, color="#10b981", linestyle=ls, linewidth=1.3, alpha=0.9)
        ax.text(1, d, lbl, color="#10b981", fontsize=8.2, va="bottom", fontweight="bold")

    if plan.get("show_separate_major"):
        m_low = plan["major_low"]
        ax.axhline(m_low, color="#22d3ee", linestyle=":", linewidth=1.4, alpha=0.95)
        ax.text(1, m_low, f" Major 52W Low: {fmt_price(m_low)}", color="#22d3ee", fontsize=8.2, va="bottom", fontweight="bold")

    for idx, s in enumerate(plan["supply"][:2]):
        ax.axhline(s, color="#38bdf8", linestyle="--", linewidth=1.3, alpha=0.9)
        ax.text(1, s, f" Target {idx+1}: {fmt_price(s)}", color="#38bdf8", fontsize=8.5, va="bottom", fontweight="bold")

    ax.axhline(plan["sl1"], color="#f59e0b", linestyle=":", linewidth=1.4)
    ax.text(len(df) - 1, plan["sl1"], f"SL1: {fmt_price(plan['sl1'])} ", color="#f59e0b", fontsize=8.5, ha="right", va="top", fontweight="bold")

    ax.axhline(plan["price"], color="#ffffff", linestyle="--", linewidth=1.0, alpha=0.7)
    ax.set_title(f"{info['display']} ({tf_title}) | Live: {fmt_price(plan['price'])} {info['currency']}", color="#f8fafc", fontsize=12, fontweight="bold", pad=10)

    ax.tick_params(colors="#94a3b8", labelsize=8.5)
    ax.grid(color="#1e293b", linestyle="-", linewidth=0.6)
    for spine in ax.spines.values():
        spine.set_color("#334155")

    buf = io.BytesIO()
    plt.tight_layout()
    plt.savefig(buf, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)
    buf.seek(0)
    return buf

def send_telegram_analysis(chat_id: str, raw_symbol: str):
    info = resolve_symbol(raw_symbol)
    print(f"Analyzing {info['display']} for chat {chat_id}...", flush=True)
    try:
        HTTP.post(f"{TG_API}/sendChatAction", json={"chat_id": chat_id, "action": "upload_photo"}, timeout=5)
    except Exception:
        pass

    df_daily, meta_daily, full_name = fetch_yahoo_candles(info["yahoo"], interval="1d", rng="1y")
    if df_daily is None:
        HTTP.post(f"{TG_API}/sendMessage", json={
            "chat_id": chat_id,
            "text": f"⚠️ تعذر جلب بيانات الرمز <b>{esc_html(info['display'])}</b> حالياً. تأكد من صحة الرمز.",
            "parse_mode": "HTML"
        }, timeout=10)
        return

    df_hourly, _, _ = fetch_yahoo_candles(info["yahoo"], interval="1h", rng="1mo")
    live_price, session_tag = get_true_live_price(info, df_daily, meta_daily)
    plan = analyze_dataframe(df_daily, df_hourly, live_price, meta_daily)
    chart_buf = render_chart_image(info, plan, tf_title="Daily + Pre/Post")

    cur = esc_html(info["currency"])
    rsi_status = "تشبع شرائي 🔥" if plan["rsi"] >= 70 else ("تشبع بيعي 🧊" if plan["rsi"] <= 30 else "متوازن ⚖️")
    macd_status = "إيجابي صاعد 🟢" if plan["macd_bull"] else "سلبي هابط 🔴"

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
    if plan["show_separate_major"]:
        major_line = f"   • 🏛️ <b>الدعم الرئيسي (قاع 52 أسبوعاً):</b> <code>{fmt_price(plan['major_low'])} {cur}</code>\n"

    caption = (
        f"📊 <b>التحليل الفني: {esc_html(full_name)} ({esc_html(info['display'])})</b>\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"💵 <b>السعر الحالي [{esc_html(session_tag)}]:</b> <code>{fmt_price(plan['price'])} {cur}</code>\n"
        f"📐 <b>الحالة الفنية:</b> {esc_html(plan['pattern'])}\n"
        f"💡 <b>قرار الدخول:</b> {esc_html(plan['entry_advice'])}\n\n"
        f"🟢 <b>مناطق الدخول / الدعم (Demand):</b>\n"
        f"   • الدعم الأول: <code>{fmt_price(plan['sup1'])} {cur}</code>\n"
        f"   • الدعم الثاني: <code>{fmt_price(plan['sup2'])} {cur}</code>\n"
        f"   • الدعم الثالث ({esc_html(plan['sup3_label'])}): <code>{fmt_price(plan['sup3'])} {cur}</code>\n"
        f"{major_line}\n"
        f"🎯 <b>الأهداف السعرية (Targets):</b>\n"
        f"   • الهدف الأول (T1): <code>{fmt_price(plan['t1'])} {cur}</code>\n"
        f"   • الهدف الثاني (T2): <code>{fmt_price(plan['t2'])} {cur}</code>\n"
        f"   • الهدف الثالث (T3): <code>{fmt_price(plan['t3'])} {cur}</code>\n\n"
        f"🛑 <b>إدارة المخاطر (Stop Loss):</b>\n"
        f"   • وقف أول (SL1): <code>{fmt_price(plan['sl1'])} {cur}</code>\n"
        f"   • وقف ثاني (SL2): <code>{fmt_price(plan['sl2'])} {cur}</code>\n"
        f"   • وقف ثالث (SL3): <code>{fmt_price(plan['sl3'])} {cur}</code>\n\n"
        f"📈 <b>المؤشرات:</b> RSI <code>{plan['rsi']:.1f}</code> ({rsi_status}) | MACD: {macd_status}\n"
        f"{links}"
    )

    resp = HTTP.post(
        f"{TG_API}/sendPhoto",
        data={"chat_id": chat_id, "caption": caption, "parse_mode": "HTML"},
        files={"photo": ("chart.png", chart_buf, "image/png")},
        timeout=25
    )
    print("sendPhoto status:", resp.status_code, resp.text[:150], flush=True)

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
            r_msg = HTTP.post(f"{TG_API}/sendMessage", json={
                "chat_id": ALLOWED_CHAT_ID,
                "text": "✅ البوت متصل ويعمل الآن بشكل مستمر (3 دعوم + القاع الرئيسي التاريخي + السعر اللحظي)!"
            }, timeout=10).json()
            print("Startup notify:", r_msg, flush=True)
        except Exception as e:
            print("Startup notify failed:", e, flush=True)

    offset = 0
    while True:
        try:
            r = HTTP.get(f"{TG_API}/getUpdates", params={"offset": offset, "timeout": 20}, timeout=25).json()
            if not r.get("ok"):
                print("getUpdates error:", r, flush=True)
                time.sleep(5)
                continue

            updates = r.get("result", [])
            if updates:
                print(f"Got {len(updates)} update(s)!", flush=True)

            for upd in updates:
                offset = upd["update_id"] + 1
                msg = upd.get("message") or upd.get("channel_post") or upd.get("edited_message")
                if not msg or "text" not in msg:
                    continue
                chat_id = str(msg["chat"]["id"])
                text = msg["text"].strip()
                if "@" in text:
                    text = text.split("@")[0].strip()

                print(f"Received from {chat_id}: {text}", flush=True)

                if text == "/id":
                    HTTP.post(f"{TG_API}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": f"🆔 رقم المحادثة (CHAT_ID) الخاص بك هو:\n<code>{chat_id}</code>",
                        "parse_mode": "HTML"
                    }, timeout=10)
                    continue

                if text in ("/start", "/help"):
                    HTTP.post(f"{TG_API}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": "أهلاً بك! 👋 أرسل أي رمز سهم (مثل OPTT أو MEDS أو 2222 أو GOLD) وسأرسل لك السعر اللحظي المباشر والشارت والتحليل فوراً."
                    }, timeout=10)
                elif len(text) <= 20:
                    send_telegram_analysis(chat_id, text)
        except Exception as e:
            print("Polling connection reset (retrying in 3s):", e, flush=True)
            HTTP = create_resilient_session()
            time.sleep(3)

if __name__ == "__main__":
    run_bot_polling()
