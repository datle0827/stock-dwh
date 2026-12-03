import duckdb
import json
import sys
import html
import time
import os
import re
import math
from pathlib import Path
import pandas as pd

def safe_float(val, default=0.0):
    if val is None:
        return default
    try:
        if pd.isna(val) or math.isnan(val) or math.isinf(val):
            return default
        return float(val)
    except (ValueError, TypeError):
        return default

def sanitize_json(obj):
    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return 0.0
        return obj
    elif isinstance(obj, dict):
        return {k: sanitize_json(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [sanitize_json(v) for v in obj]
    elif pd.isna(obj):
        return None
    return obj

# ─── Technical Indicator Calculations ────────────────────────────────────────

def _sma(data: list, period: int) -> list:
    """Simple Moving Average với cửa sổ trượt O(N) tối ưu."""
    n = len(data)
    result = [None] * n
    if n < period:
        return result

    w = 0.0
    valid = 0
    for i in range(period):
        v = data[i]
        if v is not None:
            w += v
            valid += 1

    if valid == period:
        result[period - 1] = w / period

    for i in range(period, n):
        v_in = data[i]
        v_out = data[i - period]
        if v_in is not None and v_out is not None and result[i - 1] is not None:
            w += v_in - v_out
            result[i] = w / period
        else:
            sub = [v for v in data[i - period + 1:i + 1] if v is not None]
            if len(sub) == period:
                result[i] = sum(sub) / period
                w = result[i] * period
    return result

def _ema(data: list, period: int) -> list:
    """Exponential Moving Average (seeded with SMA of first `period` valid points)."""
    n = len(data)
    result = [None] * n
    k = 2.0 / (period + 1)
    window = []
    seed_idx = -1
    for i, val in enumerate(data):
        if val is not None:
            window.append(val)
            if len(window) == period:
                seed_idx = i
                break
    if seed_idx < 0:
        return result
    result[seed_idx] = sum(window) / period
    for i in range(seed_idx + 1, n):
        if data[i] is not None:
            result[i] = data[i] * k + result[i - 1] * (1 - k)
        else:
            result[i] = result[i - 1]
    return result

def calc_technical_indicators(price_data: list) -> list:
    """
    Tính toán bộ chỉ báo kỹ thuật từ dữ liệu OHLCV.
    price_data phải được sắp xếp theo thứ tự thời gian tăng dần (cũ → mới).
    """
    if not price_data or len(price_data) < 2:
        return price_data

    n = len(price_data)
    closes  = [d['close']  for d in price_data]
    highs   = [d['high']   for d in price_data]
    lows    = [d['low']    for d in price_data]
    volumes = [d['volume'] for d in price_data]

    # Moving Averages
    ma20  = _sma(closes, 20)
    ma50  = _sma(closes, 50)
    ma200 = _sma(closes, 200)
    ema12 = _ema(closes, 12)
    ema26 = _ema(closes, 26)

    # MACD
    macd_line = [
        round(ema12[i] - ema26[i], 4) if ema12[i] is not None and ema26[i] is not None else None
        for i in range(n)
    ]
    signal_line = _ema(macd_line, 9)
    macd_hist = [
        round(macd_line[i] - signal_line[i], 4)
        if macd_line[i] is not None and signal_line[i] is not None else None
        for i in range(n)
    ]

    # RSI(14) — Wilder's smoothing
    rsi = [None] * n
    if n >= 15:
        gains  = [max(0.0, closes[i] - closes[i - 1]) for i in range(1, n)]
        losses = [max(0.0, closes[i - 1] - closes[i]) for i in range(1, n)]
        avg_g = sum(gains[:14]) / 14
        avg_l = sum(losses[:14]) / 14
        rs = avg_g / avg_l if avg_l != 0 else float('inf')
        rsi[14] = round(100 - 100 / (1 + rs), 2)
        for i in range(15, n):
            avg_g = (avg_g * 13 + gains[i - 1]) / 14
            avg_l = (avg_l * 13 + losses[i - 1]) / 14
            rs = avg_g / avg_l if avg_l != 0 else float('inf')
            rsi[i] = round(100 - 100 / (1 + rs), 2)

    # Bollinger Bands (20, 2σ)
    bb_upper = [None] * n
    bb_lower = [None] * n
    for i in range(19, n):
        avg = ma20[i]
        if avg is not None:
            window = closes[i - 19:i + 1]
            std = (sum((x - avg) ** 2 for x in window) / 20) ** 0.5
            bb_upper[i] = round(avg + 2 * std, 2)
            bb_lower[i] = round(avg - 2 * std, 2)

    # Volume MA20
    vol_ma20 = _sma(volumes, 20)

    # ATR(14) — Average True Range
    true_ranges = [None] * n
    for i in range(1, n):
        true_ranges[i] = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1])
        )
    atr = [None] * n
    if n >= 15:
        atr[14] = sum(tr for tr in true_ranges[1:15] if tr is not None) / 14
        for i in range(15, n):
            if true_ranges[i] is not None and atr[i - 1] is not None:
                atr[i] = round((atr[i - 1] * 13 + true_ranges[i]) / 14, 2)

    # Stochastic %K(14), %D(3)
    stoch_k = [None] * n
    stoch_d = [None] * n
    for i in range(13, n):
        h14 = max(highs[i - 13:i + 1])
        l14 = min(lows[i - 13:i + 1])
        stoch_k[i] = round((closes[i] - l14) / (h14 - l14) * 100, 2) if h14 != l14 else 50.0
    for i in range(15, n):
        if all(stoch_k[j] is not None for j in range(i - 2, i + 1)):
            stoch_d[i] = round((stoch_k[i] + stoch_k[i - 1] + stoch_k[i - 2]) / 3, 2)

    def _r2(v):
        return round(v, 2) if v is not None else None

    return [
        {
            **price_data[i],
            'ma20':        _r2(ma20[i]),
            'ma50':        _r2(ma50[i]),
            'ma200':       _r2(ma200[i]),
            'ema12':       _r2(ema12[i]),
            'ema26':       _r2(ema26[i]),
            'macd':        macd_line[i],
            'macd_signal': signal_line[i],
            'macd_hist':   macd_hist[i],
            'rsi':         rsi[i],
            'bb_upper':    bb_upper[i],
            'bb_lower':    bb_lower[i],
            'vol_ma20':    round(vol_ma20[i]) if vol_ma20[i] is not None else None,
            'atr':         atr[i],
            'stoch_k':     stoch_k[i],
            'stoch_d':     stoch_d[i],
        }
        for i in range(n)
    ]

def connect_db(db_path, max_retries=3, delay=0.25):
    # 1. Primary: Data Lakehouse (Chỉ nạp Gold Mart, bỏ qua Silver để tăng tốc 2x)
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(script_dir, "..", ".."))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        from pipeline.lakehouse.catalog import get_lakehouse_con
        con = get_lakehouse_con(in_memory=True, include_silver=False)
        con.execute("SELECT 1 FROM mart.dim_company LIMIT 1").fetchone()
        return con
    except Exception:
        pass

    # 2. Secondary: Local DuckDB warehouse file
    for attempt in range(max_retries):
        try:
            return duckdb.connect(db_path, read_only=True)
        except Exception:
            if attempt < max_retries - 1:
                time.sleep(delay)

    raise RuntimeError(f"Cannot connect to Lakehouse (Delta/MinIO) or DuckDB at {db_path}")

# ─── Parse News Helper ───────────────────────────────────────────────────────

def parse_news_records(df, is_ticker=False):
    items = []
    seen = set()
    for _, row in df.iterrows():
        nid = row['news_id']
        if nid in seen:
            continue
        seen.add(nid)
        
        raw_ft = (row.get('full_text') or "").strip()
        raw_summary = (row.get('summary') or "").strip()
        if not raw_summary:
            raw_summary = raw_ft[:250].strip() + '...' if len(raw_ft) > 250 else raw_ft
        clean_full_text = raw_ft if raw_ft else raw_summary

        items.append({
            'id': nid,
            'title': row['title'],
            'author': row['author'] or 'Ban Biên Tập',
            'info_type': row['info_type'] or ('TIN_DOANH_NGHIEP' if is_ticker else 'TIN_THI_TRUONG'),
            'summary': raw_summary,
            'full_text': clean_full_text,
            'category': row['category'] or ('CHỨNG KHOÁN' if is_ticker else 'THỊ TRƯỜNG'),
            'published_at': str(row['published_at'])[:16] if row['published_at'] else '',
            'crawled_at': str(row['crawled_at'])[:16] if row['crawled_at'] else '',
            'source': row['source'] or 'CafeF',
            'url': row['url'],
            'image_url': row['image_url'] or 'https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&q=80&w=500',
            'is_ticker_news': is_ticker
        })
    return items

# ─── Market Overview Caching ─────────────────────────────────────────────────

def get_market_overview(con):
    """
    Cache dữ liệu thị trường chung (danh mục mã, tin thị trường, vĩ mô, tỷ giá, chỉ số)
    tránh truy vấn lại 10 bảng lớn mỗi khi chuyển mã cổ phiếu (giảm 80% thời gian tải).
    """
    cache_file = Path(os.path.dirname(os.path.abspath(__file__))) / ".cache_market_overview.json"
    if cache_file.exists():
        try:
            mtime = cache_file.stat().st_mtime
            if time.time() - mtime < 3600 * 2:  # Cache 2 giờ
                cached = json.loads(cache_file.read_text(encoding="utf-8"))
                if cached.get("cacheVersion") == 2:
                    return cached
        except Exception:
            pass

    # 1. Tickers
    try:
        tickers_df = con.execute("""
            SELECT ticker, company_name, exchange, industry, is_vn30, is_hnx30 
            FROM mart.dim_company 
            ORDER BY is_vn30 DESC, is_hnx30 DESC, ticker ASC
        """).df()
    except Exception:
        tickers_df = con.execute("""
            SELECT ticker, company_name, exchange, industry, in_vn30 as is_vn30, false as is_hnx30 
            FROM mart.dim_company 
            ORDER BY in_vn30 DESC, ticker ASC
        """).df()
    tickers_df['exchange'] = tickers_df['exchange'].replace('HSX', 'HOSE').fillna('HOSE')
    tickers = tickers_df.to_dict('records')

    # 2. Market Foreign
    foreign_date_str = ""
    latest_foreign_date = None
    top_buy_data = []
    top_sell_data = []
    foreign_summary = {
        'totalBuyVal': 0.0,
        'totalSellVal': 0.0,
        'totalNetVal': 0.0,
        'totalBuyVol': 0,
        'totalSellVol': 0,
        'totalNetVol': 0,
    }
    try:
        latest_foreign_date_row = con.execute("SELECT max(date_key) FROM mart.fact_foreign_trading").fetchone()
        latest_foreign_date = latest_foreign_date_row[0] if latest_foreign_date_row else None
        if latest_foreign_date:
            d_s = str(latest_foreign_date)
            foreign_date_str = f"{d_s[-2:]}/{d_s[-4:-2]}/{d_s[:4]}" if len(d_s) == 8 else d_s

            total_stats = con.execute("""
                SELECT 
                    round(SUM(foreign_buy_val) / 1e9, 2) as total_buy_billion,
                    round(SUM(foreign_sell_val) / 1e9, 2) as total_sell_billion,
                    round(SUM(net_val) / 1e9, 2) as total_net_billion,
                    SUM(foreign_buy_vol) as total_buy_vol,
                    SUM(foreign_sell_vol) as total_sell_vol,
                    SUM(net_vol) as total_net_vol
                FROM mart.fact_foreign_trading
                WHERE date_key = ? AND length(ticker) = 3
            """, [latest_foreign_date]).fetchone()

            if total_stats:
                foreign_summary = {
                    'totalBuyVal': float(total_stats[0]) if total_stats[0] is not None else 0.0,
                    'totalSellVal': float(total_stats[1]) if total_stats[1] is not None else 0.0,
                    'totalNetVal': float(total_stats[2]) if total_stats[2] is not None else 0.0,
                    'totalBuyVol': int(total_stats[3]) if total_stats[3] is not None else 0,
                    'totalSellVol': int(total_stats[4]) if total_stats[4] is not None else 0,
                    'totalNetVol': int(total_stats[5]) if total_stats[5] is not None else 0,
                }

            buy_df = con.execute("""
                SELECT f.ticker, c.company_name, f.foreign_buy_vol, f.foreign_sell_vol, f.net_vol, 
                       round(f.net_val / 1e9, 2) AS net_val_billion
                FROM mart.fact_foreign_trading f
                LEFT JOIN mart.dim_company c ON f.ticker = c.ticker
                WHERE f.date_key = ? AND length(f.ticker) = 3
                ORDER BY f.net_vol DESC
                LIMIT 8
            """, [latest_foreign_date]).df()
            top_buy_data = buy_df.to_dict('records')

            sell_df = con.execute("""
                SELECT f.ticker, c.company_name, f.foreign_buy_vol, f.foreign_sell_vol, f.net_vol, 
                       round(f.net_val / 1e9, 2) AS net_val_billion
                FROM mart.fact_foreign_trading f
                LEFT JOIN mart.dim_company c ON f.ticker = c.ticker
                WHERE f.date_key = ? AND length(f.ticker) = 3
                ORDER BY f.net_vol ASC
                LIMIT 8
            """, [latest_foreign_date]).df()
            top_sell_data = sell_df.to_dict('records')
    except Exception:
        pass

    # 3. Market News + related tickers
    market_items = []
    try:
        market_news_df = con.execute("""
            SELECT news_id, published_at, source, title, url, summary, full_text,
                   raw_file_path, payload_path, sentiment, image_url, category,
                   author, info_type, crawled_at
            FROM mart.fact_news
            WHERE full_text IS NOT NULL AND length(trim(full_text)) >= 80
            ORDER BY published_at DESC
            LIMIT 10
        """).df()
        market_items = parse_news_records(market_news_df, is_ticker=False)
        if market_items:
            nids = [item['id'] for item in market_items if item.get('id')]
            if nids:
                ph = ','.join(['?'] * len(nids))
                bt_df = con.execute(f"""
                    SELECT b.news_id, b.ticker
                    FROM mart.bridge_news_ticker b
                    JOIN mart.dim_company c ON b.ticker = c.ticker
                    WHERE b.news_id IN ({ph})
                      AND length(b.ticker) = 3
                      AND (b.relevance_score >= 2.0 OR (b.relevance_score >= 1.0 AND c.is_vn30 = true))
                    ORDER BY b.relevance_score DESC, c.is_vn30 DESC, b.ticker ASC
                """, nids).df()
                tmap = {}
                for _, br in bt_df.iterrows():
                    nid = br['news_id']
                    t = br['ticker']
                    lst = tmap.setdefault(nid, [])
                    if t not in lst and len(lst) < 3:
                        lst.append(t)
                for item in market_items:
                    item['tickers'] = tmap.get(item['id'], [])
    except Exception:
        pass

    # 4. Macro Payload
    macro_items = []
    macro_payload = {
        "global": [],
        "exchangeRates": {"date": None, "rates": [], "usdTrend": []},
        "interestRates": {"date": None, "sbv": [], "vcb": []},
        "vietnam": []
    }
    try:
        global_summary_df = con.execute("""
            WITH ranked AS (
                SELECT symbol, indicator_name, close_price, full_date, date_key,
                       ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY date_key DESC) as rn
                FROM mart.fact_global_macro
            )
            SELECT r1.symbol, r1.indicator_name, r1.close_price as latest_price, r2.close_price as prev_price,
                   ROUND((r1.close_price - r2.close_price) / NULLIF(r2.close_price, 0) * 100, 2) as change_pct, r1.full_date
            FROM ranked r1
            LEFT JOIN ranked r2 ON r1.symbol = r2.symbol AND r2.rn = 2
            WHERE r1.rn = 1
            ORDER BY CASE r1.symbol 
                WHEN '^GSPC' THEN 1 WHEN '^DJI' THEN 2 WHEN '^IXIC' THEN 3
                WHEN 'GC=F' THEN 4 WHEN 'CL=F' THEN 5 WHEN 'USDVND=X' THEN 6 WHEN 'EURVND=X' THEN 7 ELSE 10 END
        """).df()

        trend_map = {}
        trends_df = con.execute("""
            SELECT symbol, full_date, close_price
            FROM (
                SELECT symbol, full_date, close_price, ROW_NUMBER() OVER (PARTITION BY symbol ORDER BY date_key DESC) as rn
                FROM mart.fact_global_macro
                WHERE symbol IN ('^GSPC', '^DJI', '^IXIC', 'GC=F', 'CL=F', 'USDVND=X', 'EURVND=X', '^N225', '^HSI')
            )
            WHERE rn <= 20
            ORDER BY symbol, full_date ASC
        """).df()
        for _, r in trends_df.iterrows():
            sym = r['symbol']
            dt_str = str(r['full_date'])[:10]
            parts = dt_str.split('-')
            trend_map.setdefault(sym, []).append({
                "date": f"{parts[2]}/{parts[1]}/{parts[0]}" if len(parts) == 3 else dt_str,
                "shortDate": f"{parts[2]}/{parts[1]}" if len(parts) == 3 else dt_str,
                "val": round(safe_float(r['close_price']), 2)
            })

        for _, r in global_summary_df.iterrows():
            sym = r['symbol']
            p_latest = safe_float(r['latest_price'], 0.0)
            p_prev = safe_float(r['prev_price'], p_latest)
            pct = safe_float(r['change_pct'], 0.0)
            item = {
                "symbol": sym,
                "name": r['indicator_name'],
                "price": round(p_latest, 2),
                "prevPrice": round(p_prev, 2),
                "changePct": round(pct, 2),
                "date": str(r['full_date'])[:10] if pd.notnull(r['full_date']) else "",
                "trend": trend_map.get(sym, [])
            }
            macro_items.append(item)
            macro_payload["global"].append(item)
    except Exception:
        pass

    # FX
    try:
        latest_fx_date_res = con.execute("SELECT MAX(date_key) FROM mart.fact_exchange_rate").fetchone()
        if latest_fx_date_res and latest_fx_date_res[0]:
            max_fx_date = latest_fx_date_res[0]
            macro_payload["exchangeRates"]["date"] = str(max_fx_date)
            fx_df = con.execute("""
                SELECT currency, buy, transfer, sell
                FROM mart.fact_exchange_rate
                WHERE date_key = ?
                ORDER BY CASE currency 
                    WHEN 'USD' THEN 1 WHEN 'EUR' THEN 2 WHEN 'GBP' THEN 3 
                    WHEN 'JPY' THEN 4 WHEN 'CNY' THEN 5 WHEN 'AUD' THEN 6 
                    WHEN 'CAD' THEN 7 WHEN 'SGD' THEN 8 ELSE 9 END
            """, [max_fx_date]).df()
            for _, r in fx_df.iterrows():
                macro_payload["exchangeRates"]["rates"].append({
                    "currency": r['currency'],
                    "buy": round(safe_float(r['buy']), 2),
                    "transfer": round(safe_float(r['transfer']), 2),
                    "sell": round(safe_float(r['sell']), 2)
                })
            usd_trend_df = con.execute("""
                SELECT date_key, buy, transfer, sell
                FROM mart.fact_exchange_rate
                WHERE currency = 'USD'
                ORDER BY date_key DESC
                LIMIT 14
            """).df().iloc[::-1]
            for _, r in usd_trend_df.iterrows():
                dk_raw = r['date_key']
                try:
                    dk_str = str(int(float(dk_raw)))
                except Exception:
                    dk_str = str(dk_raw)
                macro_payload["exchangeRates"]["usdTrend"].append({
                    "date": f"{dk_str[6:8]}/{dk_str[4:6]}/{dk_str[:4]}" if len(dk_str) == 8 else dk_str,
                    "shortDate": f"{dk_str[6:8]}/{dk_str[4:6]}" if len(dk_str) == 8 else dk_str,
                    "buy": round(safe_float(r.get('buy', 0)), 2),
                    "transfer": round(safe_float(r.get('transfer', 0)), 2),
                    "sell": round(safe_float(r['sell']), 2)
                })
    except Exception:
        pass

    # IR
    try:
        latest_ir_date_res = con.execute("SELECT MAX(date_key) FROM mart.fact_interest_rate").fetchone()
        if latest_ir_date_res and latest_ir_date_res[0]:
            max_ir_date = latest_ir_date_res[0]
            macro_payload["interestRates"]["date"] = str(max_ir_date)
            ir_df = con.execute("""
                SELECT bank, term, rate_pct
                FROM mart.fact_interest_rate
                WHERE date_key = ?
                ORDER BY bank, rate_pct ASC
            """, [max_ir_date]).df()
            term_labels = {
                "1_thang": "1 tháng", "2_thang": "2 tháng", "3_thang": "3 tháng", "6_thang": "6 tháng",
                "9_thang": "9 tháng", "12_thang": "12 tháng", "24_thang": "24 tháng", "36_thang": "36 tháng",
                "co_so": "Lãi suất cơ sở", "tai_cap_von": "Tái cấp vốn", "tai_chiet_khau": "Tái chiết khấu", "qua_dem_lnh": "Qua đêm LNH"
            }
            for _, r in ir_df.iterrows():
                item = {
                    "bank": r['bank'],
                    "term": r['term'],
                    "termLabel": term_labels.get(r['term'], r['term']),
                    "rate": round(safe_float(r['rate_pct']), 2)
                }
                if r['bank'] == 'SBV':
                    macro_payload["interestRates"]["sbv"].append(item)
                else:
                    macro_payload["interestRates"]["vcb"].append(item)
    except Exception:
        pass

    # VN Macro
    try:
        vn_df = con.execute("""
            SELECT year, indicator, value
            FROM mart.fact_vietnam_macro
            WHERE year >= 2015
            ORDER BY year ASC
        """).df()
        year_map = {}
        for _, r in vn_df.iterrows():
            yr = int(r['year'])
            year_map.setdefault(yr, {"year": yr})
            ind = r['indicator']
            val = round(safe_float(r['value']), 2)
            if 'GDP' in ind:
                year_map[yr]['gdp'] = val
            elif 'CPI' in ind or 'Inflation' in ind:
                year_map[yr]['cpi'] = val
            elif 'FDI' in ind:
                year_map[yr]['fdi'] = round(val / 1e9, 2)
        macro_payload["vietnam"] = [year_map[y] for y in sorted(year_map.keys())]
    except Exception:
        pass

    # Market Indices & Breadth
    market_indices = {"summary": [], "trend": [], "trends": {}, "breadth": {}}
    try:
        max_d_res = con.execute("SELECT MAX(date_key) FROM mart.fact_stock_price").fetchone()
        if max_d_res and max_d_res[0]:
            b_df = con.execute("""
                SELECT COUNT(CASE WHEN close > open THEN 1 END) as up_count,
                       COUNT(CASE WHEN close < open THEN 1 END) as down_count,
                       COUNT(CASE WHEN close = open THEN 1 END) as flat_count,
                       ROUND(SUM(volume * close * 1000) / 1e12, 1) as total_val_trillion,
                       SUM(volume) as total_volume
                FROM mart.fact_stock_price
                WHERE date_key = ?
            """, [max_d_res[0]]).df()
            if not b_df.empty:
                r0 = b_df.iloc[0]
                market_indices["breadth"] = {
                    "up": int(r0['up_count']),
                    "down": int(r0['down_count']),
                    "flat": int(r0['flat_count']),
                    "totalTrillion": float(r0['total_val_trillion']) if r0['total_val_trillion'] is not None else 0.0,
                    "totalVolume": int(r0['total_volume']) if r0['total_volume'] is not None else 0
                }

        indices_df = con.execute("""
            SELECT symbol, index_name, trade_date, open, high, low, close, volume, change_val, change_pct
            FROM mart.fact_market_index
            WHERE date_key = (SELECT MAX(date_key) FROM mart.fact_market_index)
            ORDER BY CASE symbol 
                WHEN 'VNINDEX' THEN 1 WHEN 'VN30' THEN 2 WHEN 'HNXINDEX' THEN 3 
                WHEN 'HNX30' THEN 4 WHEN 'UPCOMINDEX' THEN 5 ELSE 6 END
        """).df()
        for _, r in indices_df.iterrows():
            sym = r['symbol']
            market_indices["summary"].append({
                "symbol": sym,
                "name": r['index_name'],
                "open": round(float(r['open']), 2) if r['open'] is not None else None,
                "high": round(float(r['high']), 2) if r['high'] is not None else None,
                "low": round(float(r['low']), 2) if r['low'] is not None else None,
                "close": round(float(r['close']), 2) if r['close'] is not None else 0,
                "volume": int(r['volume']) if r['volume'] is not None else 0,
                "change": round(float(r['change_val']), 2) if r['change_val'] is not None else 0,
                "pct": round(float(r['change_pct']), 2) if r['change_pct'] is not None else 0,
            })

            # Trend per symbol
            t_df = con.execute("""
                SELECT trade_date, close
                FROM mart.fact_market_index
                WHERE symbol = ?
                ORDER BY date_key DESC
                LIMIT 30
            """, [sym]).df().iloc[::-1]
            t_list = []
            for _, tr in t_df.iterrows():
                dt_str = str(tr['trade_date'])[:10]
                parts = dt_str.split('-')
                t_list.append({
                    "date": f"{parts[2]}/{parts[1]}/{parts[0]}" if len(parts) == 3 else dt_str,
                    "name": f"{parts[2]}/{parts[1]}" if len(parts) == 3 else dt_str,
                    "value": round(float(tr['close']), 2)
                })
            market_indices["trends"][sym] = t_list
            if sym == 'VNINDEX':
                market_indices["trend"] = t_list
    except Exception:
        pass

    res = {
        "cacheVersion": 2,
        "tickers": tickers,
        "foreignDateStr": foreign_date_str,
        "latestForeignDate": latest_foreign_date,
        "topBuy": top_buy_data,
        "topSell": top_sell_data,
        "foreignSummary": foreign_summary,
        "marketNews": market_items,
        "macro": macro_items,
        "macroPayload": macro_payload,
        "marketIndices": market_indices,
    }
    try:
        cache_file.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
    return res

# ═════════════════════════════════════════════════════════════════════════════
# MAIN HANDLER
# ═════════════════════════════════════════════════════════════════════════════

def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Missing ticker parameter"}))
        return

    ticker = sys.argv[1].upper()
    year_arg = sys.argv[2] if len(sys.argv) > 2 else "2024"
    quarter_arg = sys.argv[3] if len(sys.argv) > 3 else "Tất cả Quý"
    
    script_dir = os.path.dirname(os.path.abspath(__file__))
    parent_dir = os.path.dirname(script_dir)
    src_root = os.path.dirname(parent_dir) if os.path.basename(parent_dir) == "serving" else parent_dir
    project_root = os.path.dirname(src_root) if os.path.basename(src_root) == "src" else src_root
    db_path = os.path.join(project_root, "data", "warehouse", "vn30.duckdb")
    
    con = None
    
    try:
        con = connect_db(db_path)
        
        # 1. Lấy thông tin thị trường chung từ Cache (tránh scan 10 bảng lớn ở mỗi request)
        overview = get_market_overview(con)
        tickers = overview["tickers"]
        foreign_date_str = overview["foreignDateStr"]
        latest_foreign_date = overview.get("latestForeignDate")
        top_buy_data = overview["topBuy"]
        top_sell_data = overview["topSell"]
        foreign_summary = overview.get("foreignSummary", {})
        market_items = overview["marketNews"]
        macro_items = overview["macro"]
        macro_payload = overview["macroPayload"]
        market_indices = overview["marketIndices"]
        
        # 2. Truy vấn đơn (Single-Pass) lịch sử giá kèm giao dịch khối ngoại theo từng phiên
        raw_prices = con.execute("""
            SELECT p.date_key, p.open, p.high, p.low, p.close, p.volume,
                   CAST(p.date_key AS VARCHAR) AS ds,
                   COALESCE(f.foreign_buy_vol, 0) AS f_buy,
                   COALESCE(f.foreign_sell_vol, 0) AS f_sell,
                   COALESCE(f.net_vol, 0) AS f_net_vol,
                   ROUND(COALESCE(f.net_val, 0) / 1e9, 2) AS f_net_val,
                   f.ownership_pct,
                   f.room_left
            FROM mart.fact_stock_price p
            LEFT JOIN mart.fact_foreign_trading f
                   ON p.ticker = f.ticker AND p.date_key = f.date_key
            WHERE p.ticker = ?
            ORDER BY p.date_key ASC
            LIMIT 5000
        """, [ticker]).fetchall()

        all_price_records = [
            {
                'date_key': r[0], 'open': r[1], 'high': r[2], 'low': r[3], 'close': r[4], 'volume': r[5],
                'date': f"{r[6][6:8]}/{r[6][4:6]}/{r[6][:4]}" if len(r[6]) == 8 else r[6],
                'foreign_buy_vol': int(r[7]) if r[7] is not None else 0,
                'foreign_sell_vol': int(r[8]) if r[8] is not None else 0,
                'foreign_net_vol': int(r[9]) if r[9] is not None else 0,
                'foreign_net_val': float(r[10]) if r[10] is not None else 0.0,
                'ownership_pct': round(float(r[11]), 2) if r[11] is not None and str(r[11]) != 'nan' else None,
                'room_left': int(r[12]) if r[12] is not None else 0
            }
            for r in raw_prices
        ]

        computed_tech_data = calc_technical_indicators(all_price_records)

        # Giữ trọn bộ lịch sử giá để frontend cắt theo khung thời gian (1T, 3T, 6T, 1N, 3N, Tất cả) tức thì (0ms)
        price_data = computed_tech_data

        # 3. Giao dịch khối ngoại của RIÊNG MÃ CỔ PHIẾU ĐANG CHỌN (5 phiên gần nhất)
        ticker_foreign_df = con.execute("""
            SELECT date_key, foreign_buy_vol, foreign_sell_vol, net_vol, 
                   round(net_val / 1e9, 2) AS net_val_billion, room_left, ownership_pct
            FROM mart.fact_foreign_trading
            WHERE ticker = ?
            ORDER BY date_key DESC
            LIMIT 5
        """, [ticker]).df()
        
        ticker_foreign_history = []
        latest_ticker_foreign = None
        for _, r in ticker_foreign_df.iterrows():
            d_k = str(int(float(r['date_key']))) if r['date_key'] is not None and str(r['date_key']) != 'nan' else ""
            formatted_date_short = f"{d_k[-2:]}/{d_k[-4:-2]}" if len(d_k) == 8 else d_k
            item_rec = {
                'date': formatted_date_short,
                'date_key': r['date_key'],
                'buy_vol': int(r['foreign_buy_vol']) if r['foreign_buy_vol'] is not None else 0,
                'sell_vol': int(r['foreign_sell_vol']) if r['foreign_sell_vol'] is not None else 0,
                'net_vol': int(r['net_vol']) if r['net_vol'] is not None else 0,
                'net_val_billion': float(r['net_val_billion']) if r['net_val_billion'] is not None else 0.0,
                'room_left': int(r['room_left']) if r['room_left'] is not None else 0,
                'ownership_pct': round(float(r['ownership_pct']), 2) if r['ownership_pct'] is not None and str(r['ownership_pct']) != 'nan' else None,
            }
            ticker_foreign_history.append(item_rec)
        
        if ticker_foreign_history:
            latest_ticker_foreign = ticker_foreign_history[0]
            
        foreign_data = {
            "date": foreign_date_str,
            "dateKey": latest_foreign_date,
            "market": {
                "topBuy": top_buy_data,
                "topSell": top_sell_data,
                "summary": foreign_summary
            },
            "ticker": {
                "ticker": ticker,
                "latest": latest_ticker_foreign,
                "history": ticker_foreign_history
            },
            "topBuy": top_buy_data,
            "topSell": top_sell_data,
            "summary": foreign_summary,
            "items": top_buy_data
        }

        # 4. Get Company Metadata & Profile Details
        metadata = {
            "ticker": ticker,
            "companyName": ticker,
            "exchange": "HOSE",
            "industry": "Chưa phân loại",
            "is_vn30": False
        }
        
        comp_row = con.execute("SELECT ticker, company_name, exchange, industry, is_vn30 FROM mart.dim_company WHERE ticker=?", [ticker]).fetchone()
        if comp_row:
            metadata['companyName'] = comp_row[1] or ticker
            metadata['exchange'] = 'HOSE' if comp_row[2] == 'HSX' else (comp_row[2] or 'HOSE')
            metadata['industry'] = comp_row[3] or 'Chưa phân loại'
            metadata['is_vn30'] = bool(comp_row[4])
        
        metadata_query = con.execute("SELECT data FROM mart.dim_profile WHERE ticker=?", [ticker]).fetchone()
        profile_details = {}
        if metadata_query and metadata_query[0]:
            try:
                db_metadata = json.loads(metadata_query[0])
                if not comp_row or not comp_row[1]:
                    metadata['companyName'] = db_metadata.get('companyName', metadata['companyName'])
                
                def parse_ownership_val(v):
                    if v is None:
                        return 0.0
                    try:
                        val = float(v)
                        if 0 < val <= 1.0:
                            return round(val * 100, 2)
                        return round(val, 2)
                    except Exception:
                        return 0.0

                def to_dmy(date_val):
                    if not date_val:
                        return ""
                    s = str(date_val).split("T")[0].split(" ")[0].strip()
                    parts = s.split("-")
                    if len(parts) == 3 and len(parts[0]) == 4:
                        return f"{parts[2].zfill(2)}/{parts[1].zfill(2)}/{parts[0]}"
                    return s

                raw_listing = db_metadata.get("dateOfListing") or ""
                clean_listing = to_dmy(raw_listing)
                raw_est = db_metadata.get("establishmentDate") or ""
                clean_est = to_dmy(raw_est)

                overview_text = html.unescape(html.unescape(db_metadata.get("overview") or ""))
                history_text = html.unescape(html.unescape(db_metadata.get("history") or ""))
                areas_text = html.unescape(html.unescape(db_metadata.get("businessAreas") or ""))

                if '<li>' in areas_text and metadata['industry'] == 'Chưa phân loại':
                    raw_industry = areas_text.split('<li>')[1].split('</li>')[0].strip()
                    metadata['industry'] = raw_industry

                profile_details = {
                    "shortName": html.unescape(db_metadata.get("shortName") or ""),
                    "internationalName": html.unescape(db_metadata.get("internationalName") or ""),
                    "headQuarters": html.unescape(db_metadata.get("headQuarters") or ""),
                    "webAddress": db_metadata.get("webAddress") or "",
                    "phone": db_metadata.get("phone") or "",
                    "email": db_metadata.get("email") or "",
                    "overview": overview_text,
                    "history": history_text,
                    "businessAreas": areas_text,
                    "employees": db_metadata.get("employees"),
                    "branches": db_metadata.get("branches"),
                    "establishmentDate": clean_est,
                    "dateOfListing": clean_listing,
                    "charterCapital": db_metadata.get("charterCapital"),
                    "listingVolume": db_metadata.get("listingVolume"),
                    "taxIDNumber": db_metadata.get("taxIDNumber") or "",
                    "ownership": {
                        "state": parse_ownership_val(db_metadata.get("stateOwnership")),
                        "foreign": parse_ownership_val(db_metadata.get("foreignOwnership")),
                        "other": parse_ownership_val(db_metadata.get("otherOwnership"))
                    }
                }
            except Exception:
                pass
        metadata["profile"] = profile_details
            
        # 5. Get Financial Report Years and Quarters
        # Lấy năm có giá đầu tiên của mã cổ phiếu để chỉ chọn các năm từ lúc mã đó bắt đầu có giá
        min_price_year_row = con.execute("""
            SELECT MIN(CAST(SUBSTRING(CAST(date_key AS VARCHAR), 1, 4) AS INTEGER))
            FROM mart.fact_stock_price
            WHERE ticker = ?
        """, [ticker]).fetchone()
        min_price_year = min_price_year_row[0] if min_price_year_row and min_price_year_row[0] is not None else 2015

        raw_bctc_years = con.execute("""
            SELECT DISTINCT year 
            FROM mart.fact_financial_reports 
            WHERE ticker = ? AND year >= ?
            ORDER BY year DESC
        """, [ticker, min_price_year]).df()['year'].tolist()
        
        years_df = con.execute("""
            SELECT DISTINCT year FROM mart.fact_financial_reports WHERE ticker=? AND year >= ?
            UNION
            SELECT DISTINCT CAST(SUBSTRING(CAST(date_key AS VARCHAR), 1, 4) AS INTEGER) AS year FROM mart.fact_stock_price WHERE ticker=? AND CAST(SUBSTRING(CAST(date_key AS VARCHAR), 1, 4) AS INTEGER) >= ?
            ORDER BY year DESC
        """, [ticker, min_price_year, ticker, min_price_year]).df()
        bctc_years = years_df['year'].tolist()
        bctc_quarters = [1, 2, 3, 4]
        
        if year_arg != "Tất cả" and int(year_arg) in bctc_years:
            target_report_year = int(year_arg)
        elif raw_bctc_years:
            target_report_year = raw_bctc_years[0]
        elif bctc_years:
            target_report_year = bctc_years[0]
        else:
            target_report_year = 2024
            
        # 6. Fetch financial report records for ticker across valid years (>= min_price_year)
        reports_df = con.execute("""
            SELECT year, report_type, item_id, item_name, parent_id, level, quarter, value
            FROM mart.fact_financial_reports
            WHERE ticker=? AND year >= ?
            ORDER BY year DESC, report_type, item_id, quarter
        """, [ticker, min_price_year]).df()

        if reports_df.empty and raw_bctc_years:
            # Fallback if ticker only has older data (< 2015)
            reports_df = con.execute("""
                SELECT year, report_type, item_id, item_name, parent_id, level, quarter, value
                FROM mart.fact_financial_reports
                WHERE ticker=?
                ORDER BY year DESC, report_type, item_id, quarter
            """, [ticker]).df()
        
        def build_report_table(sub_df, is_balance_sheet=False):
            pivoted = {}
            for _, row in sub_df.iterrows():
                iid = int(row['item_id'])
                q = int(row['quarter'])
                val = float(row['value']) if row['value'] is not None else 0.0
                if iid not in pivoted:
                    pivoted[iid] = {
                        'id': iid,
                        'name': row['item_name'],
                        'parentId': int(row['parent_id']) if row['parent_id'] is not None else None,
                        'level': int(row['level']) if row['level'] is not None else 1,
                        'q1': 0.0, 'q2': 0.0, 'q3': 0.0, 'q4': 0.0, 'annual': 0.0
                    }
                pivoted[iid][f'q{q}'] = val
            
            table = list(pivoted.values())
            for item in table:
                if is_balance_sheet:
                    item['annual'] = item['q4'] if item['q4'] != 0 else (item['q3'] if item['q3'] != 0 else (item['q2'] if item['q2'] != 0 else item['q1']))
                else:
                    item['annual'] = item['q1'] + item['q2'] + item['q3'] + item['q4']
            return table

        reports_by_year = {}
        if not reports_df.empty:
            for yr, yr_df in reports_df.groupby('year'):
                yr_int = int(yr)
                is_sub_yr = yr_df[yr_df['report_type'] == 'IncomeStatement']
                bs_sub_yr = yr_df[yr_df['report_type'] == 'BalanceSheet']
                
                cf_types_yr = yr_df[yr_df['report_type'].str.startswith('CashFlow')]['report_type'].unique()
                cf_type_yr = 'CashFlowIndirect' if 'CashFlowIndirect' in cf_types_yr else ('CashFlowDirect' if 'CashFlowDirect' in cf_types_yr else '')
                cf_sub_yr = yr_df[yr_df['report_type'] == cf_type_yr] if cf_type_yr else yr_df[yr_df['report_type'].str.startswith('CashFlow')]

                is_t = build_report_table(is_sub_yr, is_balance_sheet=False)
                bs_t = build_report_table(bs_sub_yr, is_balance_sheet=True)
                cf_t = build_report_table(cf_sub_yr, is_balance_sheet=False)

                # KQKD Chart
                kqkd_yr = []
                for q in [1, 2, 3, 4]:
                    q_data = is_sub_yr[is_sub_yr['quarter'] == q]
                    if q_data.empty: continue
                    rev_row = q_data[q_data['item_name'].str.contains('Doanh thu thuần|Tổng doanh thu|Thu nhập lãi thuần|Cộng doanh thu', case=False, na=False)]
                    prof_row = q_data[q_data['item_name'].str.contains('công ty mẹ|Lợi nhuận sau thuế', case=False, na=False)]
                    rev_val = round(float(rev_row.iloc[0]['value'])/1e9, 2) if not rev_row.empty and rev_row.iloc[0]['value'] is not None else 0
                    prof_val = round(float(prof_row.iloc[0]['value'])/1e9, 2) if not prof_row.empty and prof_row.iloc[0]['value'] is not None else 0
                    kqkd_yr.append({'period': f'Q{q}/{yr_int}', 'revenue': rev_val, 'profit': prof_val})

                # CDKT Charts (Cơ cấu Tài sản + Cơ cấu Nguồn vốn)
                cdkt_yr = []
                cdkt_cap_yr = []
                bs_q_yr = bs_sub_yr[bs_sub_yr['quarter'] == 4]
                if bs_q_yr.empty and not bs_sub_yr.empty:
                    max_q = int(bs_sub_yr['quarter'].max())
                    bs_q_yr = bs_sub_yr[bs_sub_yr['quarter'] == max_q]
                l2_yr = bs_q_yr[bs_q_yr['level'] == 2]
                sa_yr = l2_yr[l2_yr['item_name'].str.contains('ngắn hạn|lưu động', case=False, na=False)]
                la_yr = l2_yr[l2_yr['item_name'].str.contains('dài hạn|cố định', case=False, na=False)]
                if not sa_yr.empty and not la_yr.empty:
                    cdkt_yr.append({'name': 'Tài sản ngắn hạn', 'value': round(float(sa_yr.iloc[0]['value'])/1e9, 2)})
                    cdkt_yr.append({'name': 'Tài sản dài hạn', 'value': round(float(la_yr.iloc[0]['value'])/1e9, 2)})
                elif not l2_yr.empty:
                    # Bank Balance Sheet asset breakdown (items 101..199)
                    bank_loans = 0.0
                    bank_cash_tctd = 0.0
                    bank_sec = 0.0
                    bank_other = 0.0
                    for _, b_row in l2_yr.iterrows():
                        iid_val = int(b_row['item_id']) if pd.notnull(b_row['item_id']) else 0
                        if not (100 <= iid_val < 200) or b_row['value'] is None:
                            continue
                        b_name = str(b_row['item_name'] or '').lower()
                        val_ty = float(b_row['value']) / 1e9
                        if 'cho vay khách hàng' in b_name or iid_val == 107:
                            bank_loans += val_ty
                        elif 'tiền mặt' in b_name or 'tiền gửi' in b_name or 'tctd' in b_name:
                            bank_cash_tctd += val_ty
                        elif 'chứng khoán' in b_name:
                            bank_sec += val_ty
                        else:
                            bank_other += val_ty
                    for lbl, bval in [
                        ('Cho vay khách hàng', bank_loans),
                        ('Tiền & gửi TCTD', bank_cash_tctd),
                        ('Chứng khoán', bank_sec),
                        ('Tài sản khác', bank_other),
                    ]:
                        if round(bval, 2) > 0:
                            cdkt_yr.append({'name': lbl, 'value': round(bval, 2)})

                # Capital structure (Nợ phải trả vs Vốn chủ sở hữu) across Corp, Sec, Bank
                bs_top_yr = bs_q_yr[(bs_q_yr['level'] <= 2) & (~bs_q_yr['item_name'].str.contains('TỔNG CỘNG', case=False, na=False))]
                if not bs_top_yr.empty:
                    liab_rows = bs_top_yr[bs_top_yr['item_name'].str.contains(r'^(?:[AC]\.\s*)?NỢ PHẢI TRẢ$', case=False, na=False, regex=True)]
                    if liab_rows.empty:
                        liab_rows = bs_top_yr[bs_top_yr['item_name'].str.contains('Nợ phải trả ngắn hạn|Nợ phải trả dài hạn', case=False, na=False)]
                    eq_rows = bs_top_yr[bs_top_yr['item_name'].str.contains(r'^(?:[BD]\.\s*|(?:I+|V|VIII)\.\s*)?(?:NGUỒN\s*)?(?:VỐN CHỦ SỞ HỮU|VỐN VÀ CÁC QUỸ)', case=False, na=False, regex=True)]

                    eq_val = round(float(eq_rows.iloc[0]['value']) / 1e9, 2) if not eq_rows.empty and eq_rows.iloc[0]['value'] is not None else None
                    liab_val = round(float(liab_rows['value'].fillna(0).sum()) / 1e9, 2) if not liab_rows.empty else None
                    if liab_val is None and eq_val is not None:
                        tot_rows = bs_q_yr[bs_q_yr['item_name'].str.contains('TỔNG CỘNG TÀI SẢN|TỔNG CỘNG NGUỒN VỐN', case=False, na=False)]
                        if not tot_rows.empty and tot_rows.iloc[0]['value'] is not None:
                            liab_val = round(max(0.0, float(tot_rows.iloc[0]['value']) / 1e9 - eq_val), 2)
                        else:
                            bank_liab_rows = bs_top_yr[(bs_top_yr['item_id'] >= 300) & (bs_top_yr['item_id'] < 308)]
                            if not bank_liab_rows.empty:
                                liab_val = round(float(bank_liab_rows['value'].fillna(0).sum()) / 1e9, 2)
                    if eq_val is not None and liab_val is not None and (eq_val > 0 or liab_val > 0):
                        cdkt_cap_yr = [
                            {'name': 'Nợ phải trả', 'value': liab_val},
                            {'name': 'Vốn chủ sở hữu', 'value': eq_val},
                        ]

                # Cash Flow Chart
                cf_yr = []
                for q in [1, 2, 3, 4]:
                    q_data = cf_sub_yr[cf_sub_yr['quarter'] == q]
                    if q_data.empty: continue
                    op_row = q_data[q_data['item_name'].str.contains('Lưu chuyển tiền thuần từ hoạt động kinh doanh|Lưu chuyển tiền từ hoạt động kinh doanh', case=False, na=False)]
                    inv_row = q_data[q_data['item_name'].str.contains('Lưu chuyển tiền thuần từ hoạt động đầu tư|Lưu chuyển tiền từ hoạt động đầu tư', case=False, na=False)]
                    fin_row = q_data[q_data['item_name'].str.contains('Lưu chuyển tiền thuần từ hoạt động tài chính|Lưu chuyển tiền từ hoạt động tài chính', case=False, na=False)]
                    op_val = round(float(op_row.iloc[0]['value'])/1e9, 2) if not op_row.empty and op_row.iloc[0]['value'] is not None else 0
                    inv_val = round(float(inv_row.iloc[0]['value'])/1e9, 2) if not inv_row.empty and inv_row.iloc[0]['value'] is not None else 0
                    fin_val = round(float(fin_row.iloc[0]['value'])/1e9, 2) if not fin_row.empty and fin_row.iloc[0]['value'] is not None else 0
                    cf_yr.append({
                        'period': f'Q{q}/{yr_int}',
                        'operating': op_val,
                        'investing': inv_val,
                        'financing': fin_val,
                        'cashflow': op_val
                    })

                reports_by_year[str(yr_int)] = {
                    'incomeStatement': is_t,
                    'balanceSheet': bs_t,
                    'cashFlow': cf_t,
                    'cashFlowType': cf_type_yr,
                    'kqkdChart': kqkd_yr,
                    'cdktChart': cdkt_yr,
                    'cdktCapitalChart': cdkt_cap_yr,
                    'cfChart': cf_yr
                }

        # Default report for initial load
        default_rep = reports_by_year.get(str(target_report_year)) or (list(reports_by_year.values())[0] if reports_by_year else {})
        is_table = default_rep.get('incomeStatement', [])
        bs_table = default_rep.get('balanceSheet', [])
        cf_table = default_rep.get('cashFlow', [])
        cf_type = default_rep.get('cashFlowType', '')
        kqkd_data = default_rep.get('kqkdChart', [])
        cdkt_data = default_rep.get('cdktChart', [])
        cdkt_cap_data = default_rep.get('cdktCapitalChart', [])
        cf_data = default_rep.get('cfChart', [])

        # 10. Valuation & Financial Indicators
        val_data = []
        val_groups = {
            "valuation": [],
            "profitability": [],
            "solvency": [],
        }
        radar_scores = []

        ind_query = con.execute("SELECT data FROM mart.dim_financial_indicators WHERE ticker=?", [ticker]).fetchone()
        if ind_query:
            try:
                ind_list = json.loads(ind_query[0])
                ind_map = {item.get('shortName'): round(item.get('value', 0), 2) if item.get('value') is not None else None for item in ind_list}

                val_groups["valuation"] = [
                    {"code": "PE", "name": "P/E", "fullName": "Hệ số Giá trên Thu nhập (P/E)", "value": ind_map.get("P/E"), "unit": "lần", "benchmark": "< 15x", "status": "attractive" if ind_map.get("P/E") and ind_map.get("P/E") < 15 else "fair"},
                    {"code": "PB", "name": "P/B", "fullName": "Giá trên Giá trị sổ sách (P/B)", "value": ind_map.get("P/B"), "unit": "lần", "benchmark": "< 3.0x", "status": "fair"},
                    {"code": "PS", "name": "P/S", "fullName": "Giá trên Doanh thu thuần (P/S)", "value": ind_map.get("P/S"), "unit": "lần", "benchmark": "< 2.5x", "status": "good"},
                    {"code": "EPS", "name": "EPS", "fullName": "Thu nhập mỗi cổ phần (EPS)", "value": ind_map.get("EPS"), "unit": "đ", "benchmark": "> 3,000đ", "status": "excellent"},
                ]

                val_groups["profitability"] = [
                    {"code": "ROE", "name": "ROE", "fullName": "Hiệu suất sinh lời trên VCSH", "value": ind_map.get("ROE"), "unit": "%", "benchmark": "> 15%", "status": "excellent" if ind_map.get("ROE", 0) > 20 else "good"},
                    {"code": "ROA", "name": "ROA", "fullName": "Hiệu suất sinh lời trên Tổng TS", "value": ind_map.get("ROA"), "unit": "%", "benchmark": "> 8%", "status": "good"},
                    {"code": "NPM", "name": "Biên lãi ròng", "fullName": "Lợi nhuận ròng / Doanh thu", "value": ind_map.get("%Lãi ròng"), "unit": "%", "benchmark": "> 10%", "status": "good"},
                    {"code": "GPM", "name": "Biên lãi gộp", "fullName": "Lợi nhuận gộp / Doanh thu", "value": ind_map.get("%Lãi gộp"), "unit": "%", "benchmark": "> 25%", "status": "excellent"},
                    {"code": "ROIC", "name": "ROIC", "fullName": "Hiệu suất trên Vốn đầu tư", "value": ind_map.get("ROIC"), "unit": "%", "benchmark": "> 15%", "status": "good"},
                ]

                val_groups["solvency"] = [
                    {"code": "DE", "name": "Nợ / VCSH", "fullName": "Tỷ lệ Nợ trên Vốn chủ sở hữu", "value": ind_map.get("Nợ/VCSH"), "unit": "lần", "benchmark": "< 1.2x", "status": "safe" if (ind_map.get("Nợ/VCSH") or 0) < 1.0 else "warning"},
                    {"code": "CR", "name": "TT Hiện hành", "fullName": "Khả năng thanh toán hiện thời", "value": ind_map.get("TT Hiện hành"), "unit": "lần", "benchmark": "> 1.2x", "status": "safe"},
                    {"code": "QR", "name": "TT Nhanh", "fullName": "Khả năng thanh toán nhanh", "value": ind_map.get("TT Nhanh"), "unit": "lần", "benchmark": "> 1.0x", "status": "safe"},
                    {"code": "ICR", "name": "TT Lãi vay", "fullName": "Khả năng chi trả lãi vay", "value": ind_map.get("TT Lãi vay"), "unit": "lần", "benchmark": "> 3.0x", "status": "excellent"},
                ]

                roe_v = ind_map.get("ROE") or 15
                npm_v = ind_map.get("%Lãi ròng") or 10
                de_v = ind_map.get("Nợ/VCSH") or 1.0
                cr_v = ind_map.get("TT Hiện hành") or 1.5
                pe_v = ind_map.get("P/E") or 15

                radar_scores = [
                    {"subject": "Sinh lời (ROE)", "score": min(100, max(20, int(roe_v * 3.8))), "fullMark": 100},
                    {"subject": "Biên lợi nhuận", "score": min(100, max(20, int(npm_v * 5.0))), "fullMark": 100},
                    {"subject": "An toàn vốn", "score": min(100, max(20, int(100 - de_v * 40))), "fullMark": 100},
                    {"subject": "Thanh khoản", "score": min(100, max(20, int(cr_v * 48))), "fullMark": 100},
                    {"subject": "Định giá P/E", "score": min(100, max(20, int(100 - abs(pe_v - 12) * 4))), "fullMark": 100},
                ]

                val_data = val_groups["valuation"] + val_groups["profitability"] + val_groups["solvency"]
            except Exception:
                pass

        # 11. Peer Comparison (So sánh cùng ngành) — thay thế tab Tin mã
        ticker_items = []
        news_items = market_items[:6]

        peer_comparison = {
            "industry": metadata.get("industry", "Chưa phân loại"),
            "scopeLabel": metadata.get("industry", "VN30"),
            "totalPeers": 0,
            "currentRank": None,
            "industryAvg": {},
            "peers": [],
        }
        try:
            ind_name = metadata.get("industry", "Chưa phân loại")
            peers_df = pd.DataFrame()
            if ind_name and ind_name != "Chưa phân loại":
                peers_df = con.execute("""
                    SELECT c.ticker, c.company_name, c.exchange, c.is_vn30,
                           i.market_cap, i.pe, i.pb, i.ps, i.eps,
                           i.roe, i.roa, i.net_profit_margin, i.gross_margin,
                           i.debt_to_equity, i.dividend_yield, i.price_change_1y
                    FROM mart.dim_company c
                    LEFT JOIN mart.dim_financial_indicators i ON c.ticker = i.ticker
                    WHERE c.industry = ?
                    ORDER BY COALESCE(i.market_cap, 0) DESC, c.ticker ASC
                """, [ind_name]).df()
                peer_comparison["scopeLabel"] = ind_name
            if peers_df.empty or len(peers_df) < 2:
                peers_df = con.execute("""
                    SELECT c.ticker, c.company_name, c.exchange, c.is_vn30,
                           i.market_cap, i.pe, i.pb, i.ps, i.eps,
                           i.roe, i.roa, i.net_profit_margin, i.gross_margin,
                           i.debt_to_equity, i.dividend_yield, i.price_change_1y
                    FROM mart.dim_company c
                    LEFT JOIN mart.dim_financial_indicators i ON c.ticker = i.ticker
                    WHERE c.is_vn30 = true OR c.ticker = ?
                    ORDER BY COALESCE(i.market_cap, 0) DESC, c.ticker ASC
                """, [ticker]).df()
                peer_comparison["scopeLabel"] = "VN30"

            if not peers_df.empty:
                def _opt_round(val, scale=1.0, decimals=2):
                    if val is None or pd.isna(val):
                        return None
                    try:
                        f = float(val)
                        if math.isnan(f) or math.isinf(f):
                            return None
                        return round(f / scale, decimals)
                    except Exception:
                        return None

                def _clean_avg(series, low=None, high=None, decimals=2):
                    vals = []
                    for v in series.dropna().tolist():
                        try:
                            f = float(v)
                            if math.isnan(f) or math.isinf(f):
                                continue
                            if low is not None and f <= low:
                                continue
                            if high is not None and f >= high:
                                continue
                            vals.append(f)
                        except Exception:
                            pass
                    return round(sum(vals) / len(vals), decimals) if vals else None

                peer_comparison["totalPeers"] = int(len(peers_df))
                rank_matches = [idx + 1 for idx, t in enumerate(peers_df['ticker'].tolist()) if t == ticker]
                peer_comparison["currentRank"] = rank_matches[0] if rank_matches else None

                peer_comparison["industryAvg"] = {
                    "marketCap": _clean_avg(peers_df['market_cap'] / 1e9, low=0, decimals=1),
                    "pe": _clean_avg(peers_df['pe'], low=0, high=100, decimals=2),
                    "pb": _clean_avg(peers_df['pb'], low=0, high=30, decimals=2),
                    "roe": _clean_avg(peers_df['roe'], low=-100, high=100, decimals=2),
                    "roa": _clean_avg(peers_df['roa'], low=-100, high=100, decimals=2),
                    "netMargin": _clean_avg(peers_df['net_profit_margin'], low=-100, high=100, decimals=2),
                    "grossMargin": _clean_avg(peers_df['gross_margin'], low=-100, high=100, decimals=2),
                    "debtToEquity": _clean_avg(peers_df['debt_to_equity'], low=-0.01, high=20, decimals=2),
                    "dividendYield": _clean_avg(peers_df['dividend_yield'], low=-0.01, high=30, decimals=2),
                }

                top_df = peers_df.head(12)
                if ticker not in top_df['ticker'].values:
                    cur_rows = peers_df[peers_df['ticker'] == ticker]
                    if not cur_rows.empty:
                        top_df = pd.concat([top_df.head(11), cur_rows], ignore_index=True)

                peer_rows = []
                for _, pr in top_df.iterrows():
                    peer_rows.append({
                        "ticker": pr['ticker'],
                        "companyName": pr['company_name'] or pr['ticker'],
                        "exchange": 'HOSE' if pr['exchange'] == 'HSX' else (pr['exchange'] or 'HOSE'),
                        "isVn30": bool(pr['is_vn30']) if pd.notnull(pr['is_vn30']) else False,
                        "isCurrent": bool(pr['ticker'] == ticker),
                        "marketCap": _opt_round(pr['market_cap'], scale=1e9, decimals=1),
                        "pe": _opt_round(pr['pe'], decimals=2),
                        "pb": _opt_round(pr['pb'], decimals=2),
                        "ps": _opt_round(pr['ps'], decimals=2),
                        "eps": _opt_round(pr['eps'], decimals=0),
                        "roe": _opt_round(pr['roe'], decimals=2),
                        "roa": _opt_round(pr['roa'], decimals=2),
                        "netMargin": _opt_round(pr['net_profit_margin'], decimals=2),
                        "grossMargin": _opt_round(pr['gross_margin'], decimals=2),
                        "debtToEquity": _opt_round(pr['debt_to_equity'], decimals=2),
                        "dividendYield": _opt_round(pr['dividend_yield'], decimals=2),
                        "priceChange1y": _opt_round(pr['price_change_1y'], decimals=2),
                    })
                peer_comparison["peers"] = peer_rows

                # Price Correlation Matrix (Pearson r across 6m, 1y, 3y) for top 7 sector peers
                corr_by_period = {}
                corr_tickers = [p["ticker"] for p in peer_rows[:7]]
                if ticker not in corr_tickers and any(p["ticker"] == ticker for p in peer_rows):
                    corr_tickers = [ticker] + [p["ticker"] for p in peer_rows if p["ticker"] != ticker][:6]

                if len(corr_tickers) >= 2:
                    c_ph = ','.join(['?'] * len(corr_tickers))
                    corr_df = con.execute(f"""
                        SELECT date_key, ticker, close
                        FROM mart.fact_stock_price
                        WHERE ticker IN ({c_ph})
                          AND date_key >= (
                              SELECT COALESCE(MAX(date_key) - 30500, 20200101)
                              FROM mart.fact_stock_price
                              WHERE ticker IN ({c_ph})
                          )
                        ORDER BY date_key ASC
                    """, corr_tickers + corr_tickers).df()

                    if not corr_df.empty:
                        def _fmt_dk(dk_val):
                            s = str(int(dk_val))
                            return f"{s[6:8]}/{s[4:6]}/{s[:4]}" if len(s) == 8 else s

                        pivoted = corr_df.pivot(index='date_key', columns='ticker', values='close').ffill(limit=5)
                        for tf_key, win_len in [('6m', 130), ('1y', 252), ('3y', 756)]:
                            sub_piv = pivoted.tail(win_len)
                            if len(sub_piv) < 20:
                                continue
                            rets = sub_piv.pct_change(fill_method=None)
                            valid_tks = [t for t in corr_tickers if t in rets.columns and int(rets[t].notna().sum()) >= 15]
                            if len(valid_tks) < 2:
                                continue
                            corr_mat = rets[valid_tks].corr(min_periods=15).round(3)
                            mat_rows = []
                            top_peers = []
                            for t1 in valid_tks:
                                r_obj = {"ticker": t1}
                                for t2 in valid_tks:
                                    v = corr_mat.loc[t1, t2] if (t1 in corr_mat.index and t2 in corr_mat.columns) else None
                                    if v is not None and not pd.isna(v):
                                        fv = float(v)
                                        r_obj[t2] = fv if not (math.isnan(fv) or math.isinf(fv)) else None
                                    else:
                                        r_obj[t2] = None
                                mat_rows.append(r_obj)
                                if t1 == ticker:
                                    cand = [
                                        {"ticker": t2, "corr": round(r_obj[t2], 2)}
                                        for t2 in valid_tks
                                        if t2 != ticker and r_obj.get(t2) is not None and r_obj[t2] > 0
                                    ]
                                    cand.sort(key=lambda x: x["corr"], reverse=True)
                                    top_peers = cand[:3]

                            corr_by_period[tf_key] = {
                                "startDate": _fmt_dk(sub_piv.index[0]),
                                "endDate": _fmt_dk(sub_piv.index[-1]),
                                "sessions": int(len(sub_piv)),
                                "tickers": valid_tks,
                                "matrix": mat_rows,
                                "topPeers": top_peers,
                            }

                peer_comparison["correlationByPeriod"] = corr_by_period
        except Exception:
            pass

        # 12. Dividends & Corporate Events cho riêng mã
        dividends_data = []
        try:
            div_df = con.execute("""
                SELECT year, cash_dividend, stock_dividend, total_assets, equity
                FROM mart.fact_dividends
                WHERE ticker = ?
                ORDER BY year DESC
            """, [ticker]).df()
            for _, r in div_df.iterrows():
                dividends_data.append({
                    "year": int(r['year']) if pd.notnull(r['year']) else 0,
                    "cash_dividend": safe_float(r['cash_dividend']),
                    "stock_dividend": safe_float(r['stock_dividend']),
                    "total_assets": safe_float(r['total_assets']),
                    "equity": safe_float(r['equity'])
                })
        except Exception:
            pass

        corporate_events = []
        try:
            ev_df = con.execute("""
                SELECT event_date, event_type, event_desc, dividend, ratio, source
                FROM mart.fact_corporate_events
                WHERE ticker = ?
                ORDER BY event_date DESC
                LIMIT 50
            """, [ticker]).df()
            for _, r in ev_df.iterrows():
                corporate_events.append({
                    "event_date": str(r['event_date'])[:10] if pd.notnull(r['event_date']) else "",
                    "event_type": r['event_type'] or "Sự kiện",
                    "event_desc": r['event_desc'] or "",
                    "dividend": safe_float(r['dividend']),
                    "ratio": safe_float(r['ratio']),
                    "source": r['source'] or ""
                })
        except Exception:
            pass

        result = {
            "tickers": tickers,
            "stockData": price_data,
            "technicalData": [],  # Tối ưu hóa: cắt bỏ 2MB duplicate payload không dùng tới
            "foreignTrading": foreign_data,
            "metadata": metadata,
            "news": news_items,
            "marketNews": market_items,
            "tickerNews": ticker_items,
            "macro": macro_items,
            "macroPayload": macro_payload,
            "dividends": dividends_data,
            "corporateEvents": corporate_events,
            "marketIndices": market_indices,
            "peerComparison": peer_comparison,
            "financials": {
                "years": bctc_years,
                "quarters": bctc_quarters,
                "reportYear": target_report_year,
                "kqkdChart": kqkd_data,
                "cdktChart": cdkt_data,
                "cdktCapitalChart": cdkt_cap_data,
                "cfChart": cf_data,
                "valuationChart": val_data,
                "valuationGroups": val_groups,
                "radarScores": radar_scores,
                "reports": {
                    "incomeStatement": is_table,
                    "balanceSheet": bs_table,
                    "cashFlow": cf_table,
                    "cashFlowType": cf_type
                },
                "reportsByYear": reports_by_year
            }
        }
        
        # Fast serialization & NaN sanitization
        json_str = json.dumps(result, allow_nan=True)
        if "NaN" in json_str or "Infinity" in json_str:
            json_str = json_str.replace(": NaN", ": null").replace(": -Infinity", ": 0").replace(": Infinity", ": 0")
        print(json_str)
        
    except Exception as e:
        print(json.dumps({"error": str(e)}))
    finally:
        if con is not None:
            try:
                con.close()
            except Exception:
                pass

if __name__ == "__main__":
    main()
