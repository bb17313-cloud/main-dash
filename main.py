<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>التحليل الفني ومناطق العرض والطلب والنماذج | جميع الأسواق</title>
    <script src="https://unpkg.com/lightweight-charts@4.1.1/dist/lightweight-charts.standalone.production.js"></script>
    <style>
        :root {
            --bg-dark: #0f172a;
            --bg-card: #1e293b;
            --text-main: #f8fafc;
            --text-muted: #94a3b8;
            --accent: #0ea5e9;
            --green: #10b981;
            --red: #ef4444;
            --amber: #f59e0b;
            --border: #334155;
        }
        * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
        body { margin: 0; background-color: var(--bg-dark); color: var(--text-main); padding: 14px; }
        .container { max-width: 1280px; margin: 0 auto; }

        .search-card {
            background: var(--bg-card); border: 1px solid var(--border); border-radius: 12px;
            padding: 14px; margin-bottom: 16px;
        }
        .search-row {
            display: flex; flex-wrap: wrap; gap: 10px; align-items: center;
        }
        input, select {
            background: #0f172a; color: var(--text-main); border: 1px solid var(--border);
            padding: 11px 14px; border-radius: 8px; font-size: 0.95rem; flex: 1; min-width: 170px;
        }
        input:focus, select:focus { outline: none; border-color: var(--accent); }
        button.action-btn {
            background: var(--accent); color: #fff; border: none; padding: 11px 20px;
            border-radius: 8px; font-weight: bold; cursor: pointer; white-space: nowrap; font-size: 0.95rem;
        }
        button.action-btn:hover { opacity: 0.92; }

        .api-bar {
            display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
            margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border);
        }
        .api-bar input {
            padding: 7px 10px; font-size: 0.82rem; min-width: 160px;
        }
        .api-save-btn {
            background: #10b981; color: #fff; border: none; padding: 7px 14px;
            border-radius: 6px; font-size: 0.82rem; font-weight: bold; cursor: pointer;
        }
        .api-status { font-size: 0.78rem; color: var(--text-muted); }

        .ext-links { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }
        .ext-links a {
            color: var(--accent); text-decoration: none; font-size: 0.82rem;
            background: rgba(14, 165, 233, 0.12); padding: 5px 11px; border-radius: 6px; border: 1px solid rgba(14, 165, 233, 0.3);
        }

        .card {
            background: var(--bg-card); border-radius: 12px; border: 1px solid var(--border);
            padding: 14px; margin-bottom: 16px; overflow: hidden;
        }
        .card-title {
            font-size: 1.05rem; font-weight: bold; margin-bottom: 12px; color: var(--text-main);
            display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;
        }
        .badge { padding: 4px 10px; border-radius: 6px; font-size: 0.82rem; background: rgba(14, 165, 233, 0.15); color: var(--accent); }
        .live-pill { padding: 3px 9px; border-radius: 6px; font-size: 0.78rem; background: rgba(16, 185, 129, 0.2); color: #10b981; font-weight: bold; }
        .pat-bull { background: rgba(16, 185, 129, 0.2); color: var(--green); padding: 5px 12px; border-radius: 6px; font-size: 0.88rem; font-weight: bold; }
        .pat-bear { background: rgba(239, 68, 68, 0.2); color: var(--red); padding: 5px 12px; border-radius: 6px; font-size: 0.88rem; font-weight: bold; }

        .patterns-bar {
            display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px;
        }

        .risk-panel {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(145px, 1fr)); gap: 10px;
            background: #0f172a; border: 1px solid var(--border); padding: 14px; border-radius: 10px; margin-bottom: 14px;
        }
        .risk-item span { color: var(--text-muted); font-size: 0.8rem; display: block; margin-bottom: 4px; }
        .risk-item strong { font-size: 1.05rem; }

        .live-box {
            background: #0f172a; border: 1px solid var(--border); border-radius: 10px;
            padding: 10px; margin-bottom: 14px;
        }
        .live-header {
            display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;
            gap: 8px; margin-bottom: 8px; font-size: 0.9rem; font-weight: bold; color: #e2e8f0;
        }
        .tf-switch { display: flex; gap: 6px; }
        .tf-btn {
            background: #1e293b; color: var(--text-muted); border: 1px solid var(--border);
            padding: 4px 12px; border-radius: 6px; font-size: 0.82rem; font-weight: bold; cursor: pointer;
        }
        .tf-btn.active {
            background: var(--accent); color: #fff; border-color: var(--accent);
        }
        #tv-live-container { width: 100%; height: 380px; border-radius: 8px; overflow: hidden; }

        .mtf-grid {
            display: grid; grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); gap: 14px; margin-bottom: 14px;
        }
        @media (max-width: 600px) {
            .mtf-grid { grid-template-columns: 1fr; }
            #tv-live-container { height: 330px; }
        }
        .mtf-box {
            background: #0f172a; border: 1px solid var(--border); border-radius: 10px; padding: 10px;
        }
        .mtf-header {
            display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;
            font-size: 0.88rem; font-weight: bold; color: #e2e8f0;
        }
        .mtf-legend { font-size: 0.76rem; color: var(--text-muted); display: flex; gap: 8px; }
        .mtf-chart-div { width: 100%; height: 295px; }

        .ind-label { font-size: 0.82rem; color: var(--text-muted); margin: 10px 0 4px; }
        #radar-rsi-chart { width: 100%; height: 115px; }
        #radar-macd-chart { width: 100%; height: 115px; }
    </style>
</head>
<body>

<div class="container">
    <div class="search-card">
        <div class="search-row">
            <input type="text" id="symbolInput" placeholder="اكتب أي رمز: أمريكي (DGNX, SMCI, GRRR) · سعودي (2222, 1120, TASI) · مؤشر (SPY, NDX) · سلعة (GOLD) · عملة (BTC)..." onkeydown="if(event.key==='Enter') runAnalysis()">
            <select id="marketSelect" style="max-width: 205px;">
                <option value="AUTO">تحديد السوق تلقائياً ✨</option>
                <option value="SA">🇸🇦 السوق السعودي (تداول)</option>
                <option value="US">🇺🇸 السوق الأمريكي / المؤشرات</option>
                <option value="COMMODITY">🛢️ السلع والمعادن (ذهب/نفط/فضة)</option>
                <option value="CRYPTO">🪙 العملات الرقمية (Crypto)</option>
                <option value="GLOBAL">🌍 أي سوق عالمي (رمز مباشر)</option>
            </select>
            <button class="action-btn" onclick="runAnalysis()">تحليل</button>
        </div>

        <!-- مفاتيح البث اللحظي المباشر (Finnhub + Twelve Data) -->
        <div class="api-bar">
            <input type="password" id="finnhubKeyInput" placeholder="مفتاح Finnhub API (للسعر الحي بالثانية)">
            <input type="password" id="twelveKeyInput" placeholder="مفتاح Twelve Data API (لشموع 1m / 5m / 15m)">
            <button class="api-save-btn" onclick="saveApiKeys()">حفظ المفاتيح</button>
            <span class="api-status" id="apiStatusText"></span>
        </div>

        <div class="ext-links" id="externalLinks"></div>
    </div>

    <div class="card">
        <div class="card-title">
            <span id="mainTitle">📊 أدخل أي رمز في الأعلى لعرض التحليل</span>
            <span id="patternBadge"></span>
        </div>

        <div class="patterns-bar" id="allPatternsBar" style="display: none;"></div>
        <div class="risk-panel" id="riskPanel" style="display: none;"></div>

        <!-- شارت الزخم المباشر Live (1m / 5m / 15m + VWAP) -->
        <div class="live-box" id="liveBox" style="display: none;">
            <div class="live-header">
                <span>⚡ شارت الزخم المباشر (Live + VWAP) · <span id="liveSymLabel" style="color:#0ea5e9;"></span></span>
                <div class="tf-switch">
                    <button class="tf-btn active" data-tf="1" onclick="setLiveTf('1', this)">1m (دقيقة)</button>
                    <button class="tf-btn" data-tf="5" onclick="setLiveTf('5', this)">5m (5 دقائق)</button>
                    <button class="tf-btn" data-tf="15" onclick="setLiveTf('15', this)">15m (15 دقيقة)</button>
                </div>
            </div>
            <div id="tv-live-container"></div>
        </div>

        <div id="tvFallback"></div>

        <div class="mtf-grid" id="mtfGrid">
            <div class="mtf-box">
                <div class="mtf-header">
                    <span>⚡ شارت الدقيقة (1m) · العرض والطلب والوقف</span>
                    <div class="mtf-legend"><span style="color:#10b981;">■ طلب</span><span style="color:#ef4444;">■ عرض</span><span style="color:#f59e0b;">-- وقف</span></div>
                </div>
                <div id="chart-1m" class="mtf-chart-div"></div>
            </div>

            <div class="mtf-box">
                <div class="mtf-header">
                    <span>🕒 شارت 15 دقيقة (15m) · العرض والطلب والوقف</span>
                    <div class="mtf-legend"><span style="color:#10b981;">■ طلب</span><span style="color:#ef4444;">■ عرض</span><span style="color:#f59e0b;">-- وقف</span></div>
                </div>
                <div id="chart-15m" class="mtf-chart-div"></div>
            </div>

            <div class="mtf-box">
                <div class="mtf-header">
                    <span>📈 الشارت اليومي (Daily) · العرض والطلب</span>
                    <div class="mtf-legend"><span style="color:#10b981;">■ طلب</span><span style="color:#ef4444;">■ عرض</span><span style="color:#f59e0b;">-- وقف</span></div>
                </div>
                <div id="chart-daily" class="mtf-chart-div"></div>
            </div>

            <div class="mtf-box">
                <div class="mtf-header">
                    <span>🗓️ الشارت الأسبوعي (Weekly) · العرض والطلب</span>
                    <div class="mtf-legend"><span style="color:#10b981;">■ طلب</span><span style="color:#ef4444;">■ عرض</span><span style="color:#f59e0b;">-- وقف</span></div>
                </div>
                <div id="chart-weekly" class="mtf-chart-div"></div>
            </div>
        </div>

        <div class="ind-label">مؤشر القوة النسبية RSI (14)</div>
        <div id="radar-rsi-chart"></div>
        <div class="ind-label">مؤشر الماكد MACD (12, 26, 9)</div>
        <div id="radar-macd-chart"></div>
    </div>
</div>

<script>
const LIVE_TICK_MS = 5000;
const CHART_REFRESH_MS = 45000;

function getApiKeys() {
    return {
        finnhub: (localStorage.getItem('fh_api_key') || '').trim(),
        twelve: (localStorage.getItem('td_api_key') || '').trim()
    };
}

function loadApiKeysUI() {
    const k = getApiKeys();
    document.getElementById('finnhubKeyInput').value = k.finnhub;
    document.getElementById('twelveKeyInput').value = k.twelve;
    const status = document.getElementById('apiStatusText');
    if (k.finnhub || k.twelve) {
        status.innerHTML = `<span style="color:#10b981;">● البث المباشر مفعّل (${k.finnhub ? 'Finnhub ' : ''}${k.twelve ? '+ TwelveData' : ''})</span>`;
    } else {
        status.innerText = 'أدخل مفاتيحك المجانية لتفعيل السعر الحي بالثانية وشموع 1m';
    }
}

function saveApiKeys() {
    const fh = document.getElementById('finnhubKeyInput').value.trim();
    const td = document.getElementById('twelveKeyInput').value.trim();
    localStorage.setItem('fh_api_key', fh);
    localStorage.setItem('td_api_key', td);
    loadApiKeysUI();
    if (currentSymbol) runAnalysis(currentSymbol, false);
}

const KNOWN_CRYPTOS = new Set([
    'BTC','ETH','SOL','XRP','BNB','ADA','DOGE','AVAX','TRX','DOT','LINK','MATIC','POL',
    'TON','SHIB','LTC','BCH','UNI','ATOM','NEAR','APT','ARB','OP','INJ','RNDR','FET','SUI','PEPE','WIF','BONK'
]);

const ALIAS_MAP = {
    'TASI': { yahoo: '^TASI.SR', tv: 'TADAWUL:TASI', market: 'SA', currency: 'ر.س' },
    'SPX':  { yahoo: '^GSPC', tv: 'FOREXCOM:SPXUSD', market: 'US', currency: '$' },
    'SPY':  { yahoo: 'SPY', tv: 'AMEX:SPY', market: 'US', currency: '$' },
    'NDX':  { yahoo: '^NDX', tv: 'NASDAQ:NDX', market: 'US', currency: '$' },
    'QQQ':  { yahoo: 'QQQ', tv: 'NASDAQ:QQQ', market: 'US', currency: '$' },
    'DJI':  { yahoo: '^DJI', tv: 'DJ:DJI', market: 'US', currency: '$' },
    'DIA':  { yahoo: 'DIA', tv: 'AMEX:DIA', market: 'US', currency: '$' },
    'IWM':  { yahoo: 'IWM', tv: 'AMEX:IWM', market: 'US', currency: '$' },
    'VIX':  { yahoo: '^VIX', tv: 'TVC:VIX', market: 'US', currency: '$' },
    'DAX':  { yahoo: '^GDAXI', tv: 'XETR:DAX', market: 'GLOBAL', currency: '€' },
    'FTSE': { yahoo: '^FTSE', tv: 'FTSE:UKX', market: 'GLOBAL', currency: '£' },
    'N225': { yahoo: '^N225', tv: 'TVC:NI225', market: 'GLOBAL', currency: '¥' },
    'GOLD':   { yahoo: 'GC=F', tv: 'TVC:GOLD', market: 'COMMODITY', currency: '$' },
    'XAUUSD': { yahoo: 'GC=F', tv: 'OANDA:XAUUSD', market: 'COMMODITY', currency: '$' },
    'SILVER': { yahoo: 'SI=F', tv: 'TVC:SILVER', market: 'COMMODITY', currency: '$' },
    'XAGUSD': { yahoo: 'SI=F', tv: 'OANDA:XAGUSD', market: 'COMMODITY', currency: '$' },
    'OIL':    { yahoo: 'CL=F', tv: 'TVC:USOIL', market: 'COMMODITY', currency: '$' },
    'WTI':    { yahoo: 'CL=F', tv: 'TVC:USOIL', market: 'COMMODITY', currency: '$' },
    'BRENT':  { yahoo: 'BZ=F', tv: 'TVC:UKOIL', market: 'COMMODITY', currency: '$' },
    'NATGAS': { yahoo: 'NG=F', tv: 'TVC:NATGAS', market: 'COMMODITY', currency: '$' },
    'COPPER': { yahoo: 'HG=F', tv: 'COMMODITY:HG1!', market: 'COMMODITY', currency: '$' },
    'CORN':   { yahoo: 'ZC=F', tv: 'CBOT:ZC1!', market: 'COMMODITY', currency: '$' },
    'WHEAT':  { yahoo: 'ZW=F', tv: 'CBOT:ZW1!', market: 'COMMODITY', currency: '$' }
};

function resolveAnySymbol(rawInput, mode = 'AUTO') {
    let clean = rawInput.trim().toUpperCase().replace(/\s+/g, '');
    if (clean.includes(':')) clean = clean.split(':').pop();

    if (mode !== 'GLOBAL' && /^[A-Z]+\.[AB]$/.test(clean)) {
        const y = clean.replace('.', '-');
        return { display: clean, market: 'US', currency: '$', yahoo: y, stooq: `${y.toLowerCase()}.us`, tv: clean, cryptoBase: null };
    }

    if (mode === 'SA' && /^[A-Z.\-]+$/.test(clean) && clean !== 'TASI' && !clean.endsWith('.SR')) {
        mode = 'AUTO';
    }

    if (ALIAS_MAP[clean]) {
        const m = ALIAS_MAP[clean];
        return {
            display: clean, market: m.market, currency: m.currency,
            yahoo: m.yahoo, stooq: m.market === 'US' && !m.yahoo.startsWith('^') ? `${clean.toLowerCase()}.us` : null,
            tv: m.tv, cryptoBase: null
        };
    }

    if (mode === 'SA' || /^\d{4}$/.test(clean) || clean.endsWith('.SR')) {
        const code = clean.replace('.SR', '');
        return {
            display: code, market: 'SA', currency: 'ر.س',
            yahoo: `${code}.SR`, stooq: null, tv: `TADAWUL:${code}`, cryptoBase: null
        };
    }

    const baseCrypto = clean.replace('USDT', '').replace('-USD', '');
    if (mode === 'CRYPTO' || KNOWN_CRYPTOS.has(baseCrypto) || clean.endsWith('USDT') || clean.endsWith('-USD')) {
        const sym = baseCrypto || clean;
        return {
            display: sym, market: 'CRYPTO', currency: '$',
            yahoo: `${sym}-USD`, stooq: null, tv: `BINANCE:${sym}USDT`, cryptoBase: sym
        };
    }

    if (mode === 'GLOBAL' || clean.includes('.') || clean.includes('=')) {
        return {
            display: clean, market: 'GLOBAL', currency: '',
            yahoo: clean, stooq: null, tv: clean.split('.')[0], cryptoBase: null
        };
    }

    return {
        display: clean, market: 'US', currency: '$',
        yahoo: clean, stooq: `${clean.toLowerCase()}.us`, tv: clean, cryptoBase: null
    };
}

let currentTvSymbol = 'DGNX';
let currentLiveTf = '1';

function renderLiveTvWidget(tvSymbol, interval = '1') {
    currentTvSymbol = tvSymbol;
    currentLiveTf = interval;
    const box = document.getElementById('liveBox');
    const container = document.getElementById('tv-live-container');
    document.getElementById('liveSymLabel').innerText = `${tvSymbol} (${interval === '1' ? '1m' : interval + 'm'})`;
    box.style.display = 'block';

    const params = new URLSearchParams({
        symbol: tvSymbol,
        interval: interval,
        theme: 'dark',
        style: '1',
        locale: 'en',
        timezone: 'Etc/UTC',
        withdateranges: '0',
        hide_side_toolbar: '1',
        allow_symbol_change: '0',
        studies: 'VWAP@tv-basicstudies'
    });

    container.innerHTML = `<iframe
        style="width:100%;height:100%;border:0;"
        src="https://s.tradingview.com/widgetembed/?${params.toString()}"
        allowtransparency="true"
        scrolling="no"></iframe>`;
}

function setLiveTf(tf, btn) {
    document.querySelectorAll('.tf-btn').forEach(b => b.classList.remove('active'));
    if (btn) btn.classList.add('active');
    renderLiveTvWidget(currentTvSymbol, tf);
}

function fmtPrice(v) {
    if (v === null || v === undefined || isNaN(v)) return '—';
    if (v < 0.01) return v.toFixed(6);
    if (v < 1) return v.toFixed(4);
    return v.toFixed(2);
}

let activeController = null;

async function fetchWithTimeout(url, ms = 7500, parentSignal = null) {
    const ctrl = new AbortController();
    const id = setTimeout(() => ctrl.abort(), ms);
    const onAbort = () => ctrl.abort();
    if (parentSignal) {
        if (parentSignal.aborted) { clearTimeout(id); throw new Error('aborted'); }
        parentSignal.addEventListener('abort', onAbort, { once: true });
    }
    try {
        const res = await fetch(url, { signal: ctrl.signal, cache: 'no-store' });
        clearTimeout(id);
        return res;
    } catch (e) {
        clearTimeout(id);
        throw e;
    }
}

// =========================================================================
// 1. جلب السعر اللحظي بالثانية (Finnhub API + Twelve Data Quote)
// =========================================================================
async function fetchLiveQuoteUS(symbol, signal = null) {
    const keys = getApiKeys();
    if (keys.finnhub) {
        try {
            const res = await fetchWithTimeout(
                `https://finnhub.io/api/v1/quote?symbol=${encodeURIComponent(symbol)}&token=${encodeURIComponent(keys.finnhub)}`,
                4500, signal
            );
            if (res.ok) {
                const d = await res.json();
                if (d && d.c > 0) return { price: +d.c, changePct: +d.dp, source: 'Finnhub Live' };
            }
        } catch (_) {}
    }
    if (keys.twelve) {
        try {
            const res = await fetchWithTimeout(
                `https://api.twelvedata.com/price?symbol=${encodeURIComponent(symbol)}&apikey=${encodeURIComponent(keys.twelve)}`,
                4500, signal
            );
            if (res.ok) {
                const d = await res.json();
                if (d && parseFloat(d.price) > 0) return { price: parseFloat(d.price), changePct: null, source: 'TwelveData Live' };
            }
        } catch (_) {}
    }
    return null;
}

// =========================================================================
// 2. جلب شموع الدقيقة (1m) و 15m واليومي مباشرة من Twelve Data API
// =========================================================================
async function fetchTwelveTimeSeries(symbol, interval = '1min', outputsize = 120, signal = null) {
    const keys = getApiKeys();
    if (!keys.twelve) return null;
    try {
        const url = `https://api.twelvedata.com/time_series?symbol=${encodeURIComponent(symbol)}&interval=${interval}&outputsize=${outputsize}&apikey=${encodeURIComponent(keys.twelve)}`;
        const res = await fetchWithTimeout(url, 6500, signal);
        if (!res.ok) return null;
        const data = await res.json();
        if (!data || data.status === 'error' || !Array.isArray(data.values)) return null;

        const candles = data.values.slice().reverse().map(v => {
            const t = interval === '1day'
                ? v.datetime.split(' ')[0]
                : Math.floor(new Date(v.datetime.replace(' ', 'T') + 'Z').getTime() / 1000);
            return {
                time: t,
                open: +parseFloat(v.open).toFixed(4),
                high: +parseFloat(v.high).toFixed(4),
                low: +parseFloat(v.low).toFixed(4),
                close: +parseFloat(v.close).toFixed(4)
            };
        }).filter(c => !isNaN(c.close));

        return candles.length >= 5 ? { candles, name: data.meta?.symbol || symbol } : null;
    } catch (_) {
        return null;
    }
}

const fetchErrors = new Set();

function parseYahooData(data, yahooSymbol, interval) {
    if (typeof data === 'string') data = JSON.parse(data);
    if (data && typeof data.contents === 'string') data = JSON.parse(data.contents);
    const result = data?.chart?.result?.[0];
    if (!result || !result.timestamp) throw new Error('empty');

    const ts = result.timestamp;
    const q = result.indicators.quote[0];
    const candles = [];
    const seen = new Set();

    for (let i = 0; i < ts.length; i++) {
        if (q.open[i] == null || q.high[i] == null || q.low[i] == null || q.close[i] == null) continue;
        const t = (interval === '1d' || interval === '1wk')
            ? new Date(ts[i] * 1000).toISOString().split('T')[0]
            : ts[i];
        if (seen.has(t)) continue;
        seen.add(t);
        candles.push({
            time: t,
            open: +q.open[i].toFixed(4),
            high: +q.high[i].toFixed(4),
            low: +q.low[i].toFixed(4),
            close: +q.close[i].toFixed(4)
        });
    }
    if (candles.length < 5) throw new Error('few');
    const livePrice = result.meta?.regularMarketPrice || candles[candles.length - 1].close;
    candles[candles.length - 1].close = +livePrice.toFixed(4);
    return { candles, name: result.meta?.shortName || result.meta?.longName || yahooSymbol };
}

async function fetchYahooSingle(yahooSymbol, range = '1y', interval = '1d', signal = null) {
    const safeName = yahooSymbol.replace(/[^A-Za-z0-9.\-]/g, '_');
    const localFile = `data/${safeName}_${interval}.json`;

    try {
        const localRes = await fetchWithTimeout(`${localFile}?t=${Math.floor(Date.now() / 60000)}`, 2500, signal);
        if (localRes.ok) {
            return parseYahooData(await localRes.json(), yahooSymbol, interval);
        }
    } catch (_) {}

    const cb = Date.now();
    const t1 = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(yahooSymbol)}?range=${range}&interval=${interval}&includePrePost=true&_=${cb}`;
    const t2 = `https://query2.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(yahooSymbol)}?range=${range}&interval=${interval}&includePrePost=true&_=${cb}`;

    const endpoints = [
        `https://corsproxy.io/?${encodeURIComponent(t1)}`,
        `https://api.allorigins.win/raw?url=${encodeURIComponent(t2)}`,
        `https://api.codetabs.com/v1/proxy?quest=${encodeURIComponent(t1)}`,
        `https://api.cors.lol/?url=${encodeURIComponent(t2)}`,
        `https://thingproxy.freeboard.io/fetch/${t1}`
    ];

    const attempts = endpoints.map(async (ep) => {
        const res = await fetchWithTimeout(ep, 7500, signal);
        if (!res.ok) throw new Error('http');
        const text = await res.text();
        return parseYahooData(text, yahooSymbol, interval);
    });

    try {
        return await Promise.any(attempts);
    } catch (e) {
        fetchErrors.add(`${yahooSymbol} (${interval}): تعذر الاتصال`);
        return null;
    }
}

async function fetchStooqDaily(stooqSym, signal = null) {
    if (!stooqSym) return null;
    const url = `https://stooq.com/q/d/l/?s=${encodeURIComponent(stooqSym)}&i=d`;
    const endpoints = [
        `https://corsproxy.io/?${encodeURIComponent(url)}`,
        `https://api.allorigins.win/raw?url=${encodeURIComponent(url)}`,
        `https://api.codetabs.com/v1/proxy?quest=${encodeURIComponent(url)}`
    ];

    const attempts = endpoints.map(async (ep) => {
        const res = await fetchWithTimeout(ep, 7500, signal);
        if (!res.ok) throw new Error('http');
        const csv = await res.text();
        const lines = csv.trim().split('\n');
        if (lines.length < 15 || !lines[0].includes('Date')) throw new Error('csv');

        const candles = [];
        for (let i = 1; i < lines.length; i++) {
            const p = lines[i].split(',');
            if (p.length < 5) continue;
            const o = parseFloat(p[1]), h = parseFloat(p[2]), l = parseFloat(p[3]), c = parseFloat(p[4]);
            if (isNaN(o) || isNaN(c)) continue;
            candles.push({ time: p[0].trim(), open: o, high: h, low: l, close: c });
        }
        if (candles.length < 10) throw new Error('few');
        return { candles: candles.slice(-260), name: stooqSym.replace('.us','').toUpperCase() };
    });

    try {
        return await Promise.any(attempts);
    } catch (e) {
        return null;
    }
}

async function fetchCryptoAllTimeframes(sym, signal = null) {
    try {
        const [dRes, hRes, m1Res] = await Promise.all([
            fetchWithTimeout(`https://min-api.cryptocompare.com/data/v2/histoday?fsym=${sym}&tsym=USD&limit=240`, 7500, signal).then(r => r.json()),
            fetchWithTimeout(`https://min-api.cryptocompare.com/data/v2/histominute?fsym=${sym}&tsym=USD&limit=120&aggregate=15`, 7500, signal).then(r => r.json()),
            fetchWithTimeout(`https://min-api.cryptocompare.com/data/v2/histominute?fsym=${sym}&tsym=USD&limit=120&aggregate=1`, 7500, signal).then(r => r.json())
        ]);

        if (dRes.Response !== 'Success') return null;
        const daily = dRes.Data.Data.map(d => ({
            time: new Date(d.time * 1000).toISOString().split('T')[0],
            open: d.open, high: d.high, low: d.low, close: d.close
        }));
        const weekly = aggregateDailyToWeekly(daily);
        const m15 = (hRes.Data?.Data || []).map(d => ({ time: d.time, open: d.open, high: d.high, low: d.low, close: d.close }));
        const m1 = (m1Res.Data?.Data || []).map(d => ({ time: d.time, open: d.open, high: d.high, low: d.low, close: d.close }));

        return { daily, weekly, m15, m1 };
    } catch (e) {
        return null;
    }
}

function aggregateDailyToWeekly(daily) {
    const weeks = new Map();
    for (const c of daily || []) {
        const d = new Date(c.time + 'T00:00:00Z');
        d.setUTCDate(d.getUTCDate() - d.getUTCDay());
        const k = d.getTime(), w = weeks.get(k);
        if (!w) weeks.set(k, { ...c });
        else { w.high = Math.max(w.high, c.high); w.low = Math.min(w.low, c.low); w.close = c.close; }
    }
    return [...weeks.values()];
}

// =========================================================================
// القياس الهندسي + مناطق العرض والطلب والوقف والنماذج الفنية
// =========================================================================
function calcBreakoutMeasuredTargets(candles, price) {
    if (!candles || candles.length < 15) return null;
    const hist = candles.slice(0, -2);
    const neckCandidates = [];

    for (let i = 3; i < hist.length - 2; i++) {
        let isMax = true;
        for (let j = i - 3; j <= i + 3; j++) {
            if (hist[j].high > hist[i].high) isMax = false;
        }
        if (isMax && hist[i].high < price) {
            neckCandidates.push({ idx: i, val: hist[i].high });
        }
    }

    if (neckCandidates.length === 0 && hist.length >= 6) {
        let maxVal = -Infinity, maxIdx = 0;
        for (let i = 0; i < hist.length - 2; i++) {
            if (hist[i].high > maxVal) { maxVal = hist[i].high; maxIdx = i; }
        }
        if (maxVal < price) neckCandidates.push({ idx: maxIdx, val: maxVal });
    }
    if (neckCandidates.length === 0) return null;

    const neckline = Math.max(...neckCandidates.map(x => x.val));
    const firstNkIdx = Math.min(...neckCandidates.filter(x => x.val >= neckline * 0.96).map(x => x.idx));
    const patternSlice = candles.slice(firstNkIdx);
    if (patternSlice.length < 5) return null;

    let mainLow = Infinity, mainLowRelIdx = 0;
    patternSlice.forEach((c, idx) => {
        if (c.low < mainLow) { mainLow = c.low; mainLowRelIdx = idx; }
    });
    if (mainLow >= neckline * 0.98) return null;

    const depthMain = neckline - mainLow;
    const rightSide = patternSlice.slice(mainLowRelIdx);
    const rightTrim = rightSide.length > 4 ? rightSide.slice(0, -2) : rightSide;

    let subLow = mainLow;
    if (rightTrim.length >= 4) {
        const subPivots = [];
        for (let j = 1; j < rightTrim.length - 1; j++) {
            const win = rightTrim.slice(Math.max(0, j - 2), Math.min(rightTrim.length, j + 3));
            const minWin = Math.min(...win.map(x => x.low));
            if (rightTrim[j].low === minWin && rightTrim[j].low > mainLow && rightTrim[j].low < neckline) {
                subPivots.push(rightTrim[j].low);
            }
        }
        if (subPivots.length > 0) subLow = Math.min(...subPivots);
        else {
            const midMin = Math.min(...rightTrim.map(x => x.low));
            if (midMin > mainLow && midMin < neckline) subLow = midMin;
        }
    }

    const depthSub = subLow > mainLow ? (neckline - subLow) : (depthMain * 0.55);
    let targets = [
        neckline + depthSub,
        Math.max(neckline + depthMain, neckline + depthSub + depthMain * 0.25),
        neckline + depthMain * 1.382
    ];

    if (targets[0] <= price) {
        const shift = (price - targets[0]) + (depthMain * 0.15);
        targets = targets.map(x => x + shift);
    }
    return targets;
}

function calculateZonesAndPlan(candles) {
    if (!candles || candles.length < 8) return null;
    const price = candles[candles.length - 1].close;

    let trSum = 0, trCount = 0;
    for (let i = Math.max(1, candles.length - 14); i < candles.length; i++) {
        const h = candles[i].high, l = candles[i].low, pc = candles[i - 1].close;
        trSum += Math.max(h - l, Math.abs(h - pc), Math.abs(l - pc));
        trCount++;
    }
    const atr = trCount > 0 && trSum > 0 ? (trSum / trCount) : price * 0.03;
    const band = atr * 0.25;

    const pivotLows = [], pivotHighs = [];
    for (let i = 2; i < candles.length - 2; i++) {
        let isLow = true, isHigh = true;
        for (let j = i - 2; j <= i + 2; j++) {
            if (candles[j].low < candles[i].low) isLow = false;
            if (candles[j].high > candles[i].high) isHigh = false;
        }
        if (isLow) pivotLows.push(candles[i].low);
        if (isHigh) pivotHighs.push(candles[i].high);
    }

    function pickZones(levels) {
        const out = [];
        for (const x of levels) {
            if (out.every(y => Math.abs(x - y) > band * 2)) out.push(x);
        }
        return out.slice(0, 3).map(x => ({ low: Math.max(x - band, 0), high: x + band, mid: x }));
    }

    const demand = pickZones(pivotLows.filter(x => x < price).sort((a, b) => b - a));
    const supply = pickZones(pivotHighs.filter(x => x > price).sort((a, b) => a - b));

    const sup1 = demand.length >= 1 ? demand[0].mid : Math.max(price - atr * 0.8, 0);
    const sup2 = demand.length >= 2 ? demand[1].mid : Math.max(sup1 - atr * 1.2, 0);

    let targets = [];
    if (supply.length > 0) {
        targets = [
            supply[0].mid,
            supply[1] ? supply[1].mid : supply[0].mid + atr * 1.5,
            supply[2] ? supply[2].mid : supply[0].mid + atr * 3.0
        ];
    } else {
        const measured = calcBreakoutMeasuredTargets(candles, price);
        if (measured) {
            targets = measured;
        } else {
            const histHigh = Math.max(...candles.slice(0, -1).map(c => c.high));
            const histLow = Math.min(...candles.map(c => c.low));
            const depth = Math.max(histHigh - histLow, atr * 2);
            const base = Math.max(price, histHigh);
            targets = [base + depth * 0.5, base + depth * 1.0, base + depth * 1.382];
        }
    }

    const sl1 = Math.max((demand[0] ? demand[0].low : price - atr) - atr * 0.15, price * 0.85);
    const sl2 = Math.max((demand[1] ? demand[1].low : sl1 - atr * 0.8) - atr * 0.2, sl1 * 0.94);
    const sl3 = Math.max(sl2 - atr * 1.0, sl2 * 0.93);

    return { price, atr, demand, supply, sup1, sup2, targets, sl1, sl2, sl3 };
}

function drawZonesOnSeries(series, plan, linesStore) {
    linesStore.forEach(l => { try { series.removePriceLine(l); } catch (e) {} });
    linesStore.length = 0;
    if (!plan) return;

    plan.demand.slice(0, 2).forEach((z, idx) => {
        linesStore.push(series.createPriceLine({
            price: z.mid, color: '#10b981', lineWidth: 2, lineStyle: 0,
            title: idx === 0 ? 'Demand 1' : 'Demand 2'
        }));
    });

    if (plan.supply.length > 0) {
        plan.supply.forEach((z, idx) => {
            linesStore.push(series.createPriceLine({
                price: z.mid, color: '#ef4444', lineWidth: 2, lineStyle: 0,
                title: `Supply ${idx + 1}`
            }));
        });
    } else {
        plan.targets.forEach((t, idx) => {
            linesStore.push(series.createPriceLine({
                price: t, color: '#ef4444', lineWidth: 1, lineStyle: 2,
                title: `T${idx + 1}`
            }));
        });
    }

    [
        { val: plan.sl1, color: '#f59e0b', tag: 'SL1' },
        { val: plan.sl2, color: '#ea580c', tag: 'SL2' },
        { val: plan.sl3, color: '#b91c1c', tag: 'SL3' }
    ].forEach(s => {
        linesStore.push(series.createPriceLine({
            price: s.val, color: s.color, lineWidth: 1, lineStyle: 2, title: s.tag
        }));
    });
}

const PATTERNS_RULES = [
    { id: "inv_hs", name_ar: "الرأس والكتفين المقلوب (Inverse H&S)", dir: "bullish", seq: "TPTPT" },
    { id: "hs", name_ar: "الرأس والكتفين السلبي (H&S)", dir: "bearish", seq: "PTPTP" },
    { id: "double_bottom", name_ar: "القاع المزدوج (Double Bottom W)", dir: "bullish", seq: "TPT" },
    { id: "double_top", name_ar: "القمة المزدوجة (Double Top M)", dir: "bearish", seq: "PTP" },
    { id: "cup_handle", name_ar: "الكوب والعروة (Cup & Handle)", dir: "bullish", seq: "PTPT" },
    { id: "asc_triangle", name_ar: "المثلث الصاعد (Ascending Triangle)", dir: "bullish", seq: "PTPT" },
    { id: "falling_wedge", name_ar: "الوتد الهابط (Falling Wedge)", dir: "bullish", seq: "PTPT" },
    { id: "bull_flag", name_ar: "العلم الصاعد (Bull Flag)", dir: "bullish", seq: "PTPT" }
];

function findPivots(candles, order = 4) {
    let raw = [];
    for (let i = order; i < candles.length - order; i++) {
        let isH = true, isL = true;
        for (let j = i - order; j <= i + order; j++) {
            if (candles[j].high > candles[i].high) isH = false;
            if (candles[j].low < candles[i].low) isL = false;
        }
        if (isH) raw.push({ type: 'P', idx: i, time: candles[i].time, price: candles[i].high });
        else if (isL) raw.push({ type: 'T', idx: i, time: candles[i].time, price: candles[i].low });
    }
    let pivots = [];
    for (let p of raw) {
        if (!pivots.length) pivots.push(p);
        else if (pivots[pivots.length - 1].type === p.type) {
            let last = pivots[pivots.length - 1];
            if (p.type === 'P' && p.price > last.price) pivots[pivots.length - 1] = p;
            if (p.type === 'T' && p.price < last.price) pivots[pivots.length - 1] = p;
        } else pivots.push(p);
    }
    return pivots;
}

function detectPatterns(candles, tfLabel = 'يومي') {
    if (!candles || candles.length < 18) return [];
    const order = candles.length < 45 ? 3 : 4;
    const pivots = findPivots(candles, order);
    const closeNow = candles[candles.length - 1].close;
    let found = [];

    for (let pat of PATTERNS_RULES) {
        const n = pat.seq.length;
        if (pivots.length < n) continue;
        const sub = pivots.slice(-n);
        if (sub.map(x => x.type).join('') !== pat.seq) continue;
        const span = sub[n - 1].idx - sub[0].idx;
        if (span < 8 || span > 150) continue;

        let entry = null, target = null, stop = null;
        if (pat.id === 'double_bottom') {
            const [t1, p1, t2] = sub.map(x => x.price);
            if (Math.abs(t1 - t2) / t1 <= 0.05 && (p1 - Math.min(t1, t2)) / Math.min(t1, t2) >= 0.025) {
                entry = p1; target = p1 + (p1 - Math.min(t1, t2)); stop = t2;
            }
        } else if (pat.id === 'double_top') {
            const [p1, t1, p2] = sub.map(x => x.price);
            if (Math.abs(p1 - p2) / p1 <= 0.05 && (Math.max(p1, p2) - t1) / Math.max(p1, p2) >= 0.025) {
                entry = t1; target = t1 - (Math.max(p1, p2) - t1); stop = p2;
            }
        } else if (pat.id === 'inv_hs') {
            const [t1, p1, t2, p2, t3] = sub.map(x => x.price);
            const neck = Math.max(p1, p2);
            if (t2 < t1 && t2 < t3 && Math.abs(t1 - t3) / t1 <= 0.055 && (neck - t2) / neck >= 0.03) {
                entry = neck; target = neck + (neck - t2); stop = t3;
            }
        } else if (pat.id === 'hs') {
            const [p1, t1, p2, t2, p3] = sub.map(x => x.price);
            const neck = Math.min(t1, t2);
            if (p2 > p1 && p2 > p3 && Math.abs(p1 - p3) / p1 <= 0.055 && (p2 - neck) / neck >= 0.03) {
                entry = neck; target = neck - (p2 - neck); stop = p3;
            }
        } else if (pat.seq === 'PTPT') {
            const [p1, t1, p2, t2] = sub.map(x => x.price);
            if (pat.id === 'cup_handle' || pat.id === 'asc_triangle') {
                const top = Math.max(p1, p2);
                const depthRatio = (top - t1) / top;
                if (Math.abs(p1 - p2) / p1 <= 0.04 && t2 > t1 && depthRatio >= 0.03) {
                    const isCup = depthRatio >= 0.12;
                    if ((pat.id === 'cup_handle' && isCup) || (pat.id === 'asc_triangle' && !isCup)) {
                        entry = top; target = entry + (entry - t1); stop = t2;
                    }
                }
            } else if (pat.id === 'falling_wedge' && p2 < p1 && t2 < t1 && (p1 - p2) > (t1 - t2)) {
                entry = closeNow; target = closeNow + (p1 - t1); stop = t2;
            } else if (pat.id === 'bull_flag' && p2 < p1 && t2 > t1 && (p1 - t2) / (p1 - t1) <= 0.48) {
                entry = closeNow; target = closeNow + (p1 - t1); stop = t2;
            }
        }

        if (entry !== null) {
            found.push({
                name_ar: pat.name_ar, tf: tfLabel, dir: pat.dir,
                entry: +fmtPrice(entry), target: +fmtPrice(target), stop: +fmtPrice(stop),
                pivots: sub
            });
        }
    }

    if (found.length === 0) {
        const plan = calculateZonesAndPlan(candles);
        const prevHigh = Math.max(...candles.slice(-25, -2).map(c => c.high));
        if (closeNow > prevHigh && plan) {
            found.push({
                name_ar: "اختراق مقاومة (Breakout)", tf: tfLabel, dir: "bullish",
                entry: +fmtPrice(prevHigh), target: +fmtPrice(plan.targets[0]), stop: +fmtPrice(plan.sl1),
                pivots: pivots.slice(-3)
            });
        }
    }
    return found;
}

function calcRSI(closes, period = 14) {
    let res = [];
    for (let i = period; i < closes.length; i++) {
        let g = 0, l = 0;
        for (let j = i - period + 1; j <= i; j++) {
            let d = closes[j].value - closes[j - 1].value;
            if (d >= 0) g += d; else l -= d;
        }
        let rs = l === 0 ? 100 : g / l;
        res.push({ time: closes[i].time, value: 100 - (100 / (1 + rs)) });
    }
    return res;
}

function calcEMA(data, period) {
    const k = 2 / (period + 1);
    let ema = [data[0].value];
    for (let i = 1; i < data.length; i++) ema.push(data[i].value * k + ema[i - 1] * (1 - k));
    return ema;
}

function calcMACD(closes) {
    const e12 = calcEMA(closes, 12), e26 = calcEMA(closes, 26);
    let macdLine = closes.map((c, i) => ({ time: c.time, value: e12[i] - e26[i] }));
    const sig = calcEMA(macdLine, 9);
    let signalLine = closes.map((c, i) => ({ time: c.time, value: sig[i] }));
    let hist = closes.map((c, i) => {
        const v = macdLine[i].value - signalLine[i].value;
        return { time: c.time, value: v, color: v >= 0 ? '#10b981' : '#ef4444' };
    });
    return { macdLine, signalLine, hist };
}

let mtfCharts = {}, mtfSeries = {}, mtfLines = { '1m': [], '15m': [], daily: [], weekly: [] };
let rRsiChart, rRsiSeries, rMacdChart, rMacdLine, rSignalLine, rMacdHist;

function initCharts() {
    if (rRsiChart) return;
    const opts = {
        layout: { background: { color: '#0f172a' }, textColor: '#94a3b8' },
        grid: { vertLines: { color: '#1e293b' }, horzLines: { color: '#1e293b' } },
        timeScale: { borderColor: '#334155', timeVisible: true }, rightPriceScale: { borderColor: '#334155' }
    };

    ['1m', '15m', 'daily', 'weekly'].forEach(tf => {
        const el = document.getElementById(`chart-${tf}`);
        el.innerHTML = '';
        mtfCharts[tf] = LightweightCharts.createChart(el, opts);
        mtfSeries[tf] = mtfCharts[tf].addCandlestickSeries({
            upColor: '#10b981', downColor: '#ef4444', borderVisible: false, wickUpColor: '#10b981', wickDownColor: '#ef4444'
        });
    });

    rRsiChart = LightweightCharts.createChart(document.getElementById('radar-rsi-chart'), opts);
    rRsiSeries = rRsiChart.addLineSeries({ color: '#a855f7', lineWidth: 2 });
    rMacdChart = LightweightCharts.createChart(document.getElementById('radar-macd-chart'), opts);
    rMacdHist = rMacdChart.addHistogramSeries();
    rMacdLine = rMacdChart.addLineSeries({ color: '#0ea5e9', lineWidth: 2 });
    rSignalLine = rMacdChart.addLineSeries({ color: '#f59e0b', lineWidth: 2 });
}

function clearChart(k) {
    if (!mtfSeries[k]) return;
    mtfSeries[k].setData([]);
    mtfSeries[k].setMarkers([]);
    drawZonesOnSeries(mtfSeries[k], null, mtfLines[k]);
}

function updateLinks(info) {
    const div = document.getElementById('externalLinks');
    let html = `<a href="https://www.tradingview.com/chart/?symbol=${encodeURIComponent(info.tv)}" target="_blank">TradingView ↗</a>`;
    if (info.market === 'US') {
        const symLow = encodeURIComponent(info.display.toLowerCase());
        const symUp = encodeURIComponent(info.display.toUpperCase());
        html += `<a href="https://chartexchange.com/symbol/nasdaq-${symLow}/" target="_blank">ChartExchange ↗</a>`;
        html += `<a href="https://chartexchange.com/symbol/nasdaq-${symLow}/borrow-fee/" target="_blank">Short & Borrow ↗</a>`;
        html += `<a href="https://www.sec.gov/edgar/searchedgar/companysearch?q=${symUp}" target="_blank">SEC EDGAR ↗</a>`;
        html += `<a href="https://dilutiontracker.com/app/search/${symUp}" target="_blank">DilutionTracker ↗</a>`;
        html += `<a href="https://www.nasdaq.com/market-activity/stocks/${symLow}" target="_blank">Nasdaq ↗</a>`;
    }
    div.innerHTML = html;
}

let currentSymbol = '', currentInfo = null, currentRunId = 0;
let lastDailyCandles = null, lastPrimaryPat = null;

function renderRiskPanel(last, info, dailyPlan, primaryPat, liveBadgeText = '') {
    const panel = document.getElementById('riskPanel');
    if (!dailyPlan) return;

    const isBearPat = primaryPat && primaryPat.dir === 'bearish';
    const isBullPat = primaryPat && primaryPat.dir === 'bullish' && primaryPat.target > last * 1.005;

    let upTargets = [...dailyPlan.targets];
    if (isBullPat) upTargets.push(primaryPat.target);

    upTargets = upTargets
        .filter(v => v > last * 1.002)
        .sort((a, b) => a - b)
        .reduce((acc, val) => {
            if (!acc.length || (val - acc[acc.length - 1]) / acc[acc.length - 1] > 0.015) {
                acc.push(val);
            }
            return acc;
        }, []);

    const t1Val = upTargets[0] || dailyPlan.targets[0];
    const t2Val = upTargets[1] || (t1Val + dailyPlan.atr * 1.5);

    panel.style.display = 'grid';
    panel.innerHTML = `
        <div class="risk-item">
            <span>السعر الحالي ${liveBadgeText ? `<b class="live-pill">${liveBadgeText}</b>` : ''}</span>
            <strong id="livePriceVal" style="color:#fff">${fmtPrice(last)} ${info.currency}</strong>
        </div>
        <div class="risk-item"><span>النموذج على الشارت</span><strong style="color:${isBearPat ? '#ef4444' : '#10b981'}">${primaryPat ? primaryPat.name_ar : 'تجميع / عرضي'}</strong></div>
        <div class="risk-item"><span>الدخول / الدعم (Demand)</span><strong style="color:#10b981">${fmtPrice(dailyPlan.sup1)} ${info.currency}</strong></div>
        <div class="risk-item"><span>الهدف الأول (T1)</span><strong style="color:#0ea5e9">${fmtPrice(t1Val)} ${info.currency}</strong></div>
        <div class="risk-item"><span>الهدف الثاني (T2)</span><strong style="color:#10b981">${fmtPrice(t2Val)} ${info.currency}</strong></div>
        ${isBearPat ? `<div class="risk-item"><span>هدف النموذج الهابط</span><strong style="color:#ef4444">${fmtPrice(primaryPat.target)} ${info.currency}</strong></div>` : ''}
        <div class="risk-item"><span>وقف الخسارة (SL1)</span><strong style="color:#f59e0b">${fmtPrice(dailyPlan.sl1)} ${info.currency}</strong></div>
        <div class="risk-item"><span>وقف الخسارة (SL2)</span><strong style="color:#ef4444">${fmtPrice(dailyPlan.sl2)} ${info.currency}</strong></div>
    `;
}

async function runAnalysis(preset = null, silent = false) {
    const raw = (preset || document.getElementById('symbolInput').value).trim();
    if (!raw) return;

    if (!silent && activeController) {
        activeController.abort();
    }
    const myRunId = ++currentRunId;
    const ctrl = new AbortController();
    activeController = ctrl;

    const titleEl = document.getElementById('mainTitle');
    const gridEl = document.getElementById('mtfGrid');
    const fallbackEl = document.getElementById('tvFallback');
    const indEls = [...document.querySelectorAll('.ind-label, #radar-rsi-chart, #radar-macd-chart')];
    const keys = ['1m', '15m', 'daily', 'weekly'];

    initCharts();
    fetchErrors.clear();
    const oldTitle = titleEl.innerText;
    const ranges = silent ? keys.map(k => mtfCharts[k].timeScale().getVisibleLogicalRange()) : null;

    const mode = document.getElementById('marketSelect').value;
    const info = resolveAnySymbol(raw, mode);
    currentInfo = info;

    if (!silent) {
        currentSymbol = raw;
        keys.forEach(clearChart);
        [rRsiSeries, rMacdLine, rSignalLine, rMacdHist].forEach(s => s.setData([]));
        document.getElementById('patternBadge').innerHTML = '';
        document.getElementById('allPatternsBar').style.display = 'none';
        document.getElementById('riskPanel').style.display = 'none';
        fallbackEl.innerHTML = '';
        [gridEl, ...indEls].forEach(e => e.style.display = '');
        titleEl.innerText = `⏳ جاري جلب وتحليل ${raw.toUpperCase()}...`;

        renderLiveTvWidget(info.tv, currentLiveTf);
    }

    updateLinks(info);

    let daily = null, weekly = null, m15 = null, m1 = null, fullName = info.display;
    let gotIntraday = { '1m': false, '15m': false };
    let liveQuote = null;

    if (info.market === 'US') {
        // جلب السعر الحي + شموع 1m و 15m واليومي بالتوازي من Finnhub و Twelve Data
        const [qRes, td1m, td15m, td1d] = await Promise.all([
            fetchLiveQuoteUS(info.display, ctrl.signal),
            fetchTwelveTimeSeries(info.display, '1min', 120, ctrl.signal),
            fetchTwelveTimeSeries(info.display, '15min', 100, ctrl.signal),
            fetchTwelveTimeSeries(info.display, '1day', 220, ctrl.signal)
        ]);
        if (myRunId !== currentRunId) return;

        liveQuote = qRes;
        if (td1m) { m1 = td1m.candles; gotIntraday['1m'] = true; }
        if (td15m) { m15 = td15m.candles; gotIntraday['15m'] = true; }
        if (td1d) { daily = td1d.candles; weekly = aggregateDailyToWeekly(daily); }
    } else if (info.market === 'CRYPTO' && info.cryptoBase) {
        const cData = await fetchCryptoAllTimeframes(info.cryptoBase, ctrl.signal);
        if (myRunId !== currentRunId) return;
        if (cData) {
            daily = cData.daily; weekly = cData.weekly; m15 = cData.m15; m1 = cData.m1;
            gotIntraday = { '1m': true, '15m': true };
        }
    }

    // إكمال أي فريم ناقص من Yahoo Finance (للسوق السعودي أو عند عدم إدخال مفاتيح API)
    if (!daily) {
        let bestDaily = await fetchYahooSingle(info.yahoo, '1y', '1d', ctrl.signal);
        if (!bestDaily && info.stooq) {
            bestDaily = await fetchStooqDaily(info.stooq, ctrl.signal);
        }
        if (myRunId !== currentRunId) return;
        if (bestDaily) {
            daily = bestDaily.candles;
            fullName = bestDaily.name || info.display;
            weekly = aggregateDailyToWeekly(daily);
        }
    }

    if (daily && (!gotIntraday['1m'] || !gotIntraday['15m'])) {
        const [y1M, y15M] = await Promise.all([
            !gotIntraday['1m'] ? fetchYahooSingle(info.yahoo, '1d', '1m', ctrl.signal) : Promise.resolve(null),
            !gotIntraday['15m'] ? fetchYahooSingle(info.yahoo, '5d', '15m', ctrl.signal) : Promise.resolve(null)
        ]);
        if (myRunId !== currentRunId) return;
        if (y1M) { m1 = y1M.candles; gotIntraday['1m'] = true; }
        if (y15M) { m15 = y15M.candles; gotIntraday['15m'] = true; }
    }

    if (myRunId !== currentRunId) return;

    if (!daily || daily.length < 5) {
        if (silent) { titleEl.innerText = oldTitle + ' · تعذر التحديث'; return; }
        titleEl.innerText = `⚠️ بيانات الشارتات التاريخية غير متوفرة حالياً (${info.display}) — تابع على الشارت الحي أعلاه`;
        [gridEl, ...indEls].forEach(e => e.style.display = 'none');
        fallbackEl.innerHTML = `<p class="ind-label" dir="ltr">${[...fetchErrors].join(' | ')}</p>`;
        return;
    }

    // تحديث آخر شمعة بالسعر الحي الحقيقي إذا توفر من Finnhub أو Twelve Data أو شمعة الدقيقة
    const trueLivePrice = (liveQuote && liveQuote.price > 0)
        ? liveQuote.price
        : (m1 && m1.length ? m1[m1.length - 1].close : daily[daily.length - 1].close);

    daily[daily.length - 1].close = trueLivePrice;
    daily[daily.length - 1].high = Math.max(daily[daily.length - 1].high, trueLivePrice);
    daily[daily.length - 1].low = Math.min(daily[daily.length - 1].low, trueLivePrice);
    if (weekly && weekly.length) {
        weekly[weekly.length - 1].close = trueLivePrice;
        weekly[weekly.length - 1].high = Math.max(weekly[weekly.length - 1].high, trueLivePrice);
    }

    fallbackEl.innerHTML = '';
    [gridEl, ...indEls].forEach(e => e.style.display = '');

    const closes = daily.map(c => ({ time: c.time, value: c.close }));
    const rsiArr = calcRSI(closes);

    const pat1M = m1 ? detectPatterns(m1, 'دقيقة') : [];
    const pat15M = m15 ? detectPatterns(m15, '15 دقيقة') : [];
    const patDaily = detectPatterns(daily, 'يومي');
    const patWeekly = detectPatterns(weekly, 'أسبوعي');
    const allPatterns = [...pat1M, ...pat15M, ...patDaily, ...patWeekly];
    const primaryPat = patDaily[0] || pat15M[0] || pat1M[0] || patWeekly[0] || null;
    const dailyPlan = calculateZonesAndPlan(daily);

    lastDailyCandles = daily;
    lastPrimaryPat = primaryPat;

    let statusSuffix = '';
    if (!gotIntraday['1m']) { clearChart('1m'); statusSuffix += ' · 1m غير متوفر'; }
    if (!gotIntraday['15m']) { clearChart('15m'); statusSuffix += ' · 15m غير متوفر'; }

    titleEl.innerText = `📊 التحليل الشامل والشارتات: ${fullName} (${info.display})${statusSuffix}`;
    document.getElementById('patternBadge').innerHTML = primaryPat
        ? `<span class="${primaryPat.dir === 'bullish' ? 'pat-bull' : 'pat-bear'}">النموذج المكتشف (${primaryPat.tf}): ${primaryPat.name_ar}</span>`
        : `<span class="badge">مناطق العرض والطلب</span>`;

    const bar = document.getElementById('allPatternsBar');
    if (allPatterns.length > 0) {
        bar.style.display = 'flex';
        bar.innerHTML = allPatterns.map(pt =>
            `<span class="${pt.dir === 'bullish' ? 'pat-bull' : 'pat-bear'}">فاصل ${pt.tf}: ${pt.name_ar} (هدف ${pt.target})</span>`
        ).join('');
    } else {
        bar.style.display = 'none';
    }

    renderRiskPanel(trueLivePrice, info, dailyPlan, primaryPat, liveQuote ? liveQuote.source : '');

    [
        { key: '1m', data: m1 },
        { key: '15m', data: m15 },
        { key: 'daily', data: daily },
        { key: 'weekly', data: weekly }
    ].forEach(({ key, data }) => {
        if (!data || !data.length) return;
        mtfSeries[key].setData(data);
        drawZonesOnSeries(mtfSeries[key], calculateZonesAndPlan(data), mtfLines[key]);
        mtfCharts[key].timeScale().fitContent();
    });

    if (patDaily[0] && patDaily[0].pivots) {
        mtfSeries.daily.setMarkers(patDaily[0].pivots.map((pv, i) => ({
            time: pv.time,
            position: pv.type === 'P' ? 'aboveBar' : 'belowBar',
            color: pv.type === 'P' ? '#f59e0b' : '#38bdf8',
            shape: pv.type === 'P' ? 'arrowDown' : 'arrowUp',
            text: `${pv.type}${Math.floor(i / 2) + 1}`
        })));
    } else {
        mtfSeries.daily.setMarkers([]);
    }

    rRsiSeries.setData(rsiArr);
    const macd = calcMACD(closes);
    rMacdLine.setData(macd.macdLine);
    rSignalLine.setData(macd.signalLine);
    rMacdHist.setData(macd.hist);
    rRsiChart.timeScale().fitContent();
    rMacdChart.timeScale().fitContent();

    if (ranges) keys.forEach((k, i) => ranges[i] && mtfCharts[k].timeScale().setVisibleLogicalRange(ranges[i]));
}

// تحديث السعر الحي بالثانية كل 5 ثوانٍ للأسهم الأمريكية دون إعادة تحميل الشارت
setInterval(async () => {
    if (document.hidden || !currentInfo || currentInfo.market !== 'US' || !lastDailyCandles) return;
    const q = await fetchLiveQuoteUS(currentInfo.display);
    if (q && q.price > 0) {
        lastDailyCandles[lastDailyCandles.length - 1].close = q.price;
        lastDailyCandles[lastDailyCandles.length - 1].high = Math.max(lastDailyCandles[lastDailyCandles.length - 1].high, q.price);
        lastDailyCandles[lastDailyCandles.length - 1].low = Math.min(lastDailyCandles[lastDailyCandles.length - 1].low, q.price);
        const updatedPlan = calculateZonesAndPlan(lastDailyCandles);
        renderRiskPanel(q.price, currentInfo, updatedPlan, lastPrimaryPat, q.source);
    }
}, LIVE_TICK_MS);

document.addEventListener('visibilitychange', () => {
    if (!document.hidden && currentSymbol) {
        runAnalysis(currentSymbol, false);
    }
});

setInterval(() => { if (currentSymbol && !document.hidden) runAnalysis(currentSymbol, true); }, CHART_REFRESH_MS);

loadApiKeysUI();
runAnalysis('DGNX');
</script>
</body>
</html>
