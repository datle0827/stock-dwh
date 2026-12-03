# -*- coding: utf-8 -*-
"""
Crawl giá OHLCV toàn thị trường HOSE + HNX.
Hỗ trợ Incremental CDC (chỉ cào ngày mới từ max_date) và lưu Bronze Raw CSV.
Extractor chỉ ghi vào data/raw/ — KHÔNG mở DuckDB để ghi.
"""
import time, logging, sys, json
import pandas as pd
from datetime import date
from pipeline.utils.storage import save_raw

log = logging.getLogger(__name__)

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def get_all_tickers() -> pd.DataFrame:
    """Lấy danh sách toàn bộ mã trên 2 sàn HOSE và HNX (729+ mã)."""
    from pipeline.config import get_all_market_tickers
    return get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))


import requests
from datetime import datetime, date

def fetch_ohlcv(ticker: str, start: str, end: str) -> pd.DataFrame:
    """
    Lấy dữ liệu OHLCV từ VNDirect DChart API (siêu tốc, ổn định, không yêu cầu đăng ký thiết bị).
    Fallback sang FireAnt nếu VNDirect không có.
    """
    # 1. VNDirect DChart API
    try:
        from_ts = int(datetime.strptime(start, "%Y-%m-%d").timestamp())
        to_ts = int(datetime.strptime(end, "%Y-%m-%d").timestamp()) + 86400
        url = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={ticker}&from={from_ts}&to={to_ts}"
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            data = r.json()
            if data.get('s') == 'ok' and data.get('t'):
                times = pd.to_datetime(data['t'], unit='s', utc=True).tz_convert('Asia/Ho_Chi_Minh').strftime('%Y-%m-%d')
                df = pd.DataFrame({
                    'time': times,
                    'open': data.get('o', []),
                    'high': data.get('h', []),
                    'low': data.get('l', []),
                    'close': data.get('c', []),
                    'volume': data.get('v', [])
                })
                if not df.empty:
                    return df
    except Exception as e:
        log.debug(f"[{ticker}] VNDirect DChart lỗi: {e}")

    # 2. Fallback: FireAnt Historical Quotes
    try:
        url = f"https://restv2.fireant.vn/symbols/{ticker}/historical-quotes?startDate={start}&endDate={end}&offset=0&limit=5000"
        headers = {'User-Agent': 'Mozilla/5.0'}
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            data = r.json()
            if data and isinstance(data, list):
                df = pd.DataFrame(data)
                if 'priceClose' in df.columns:
                    times = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
                    df_out = pd.DataFrame({
                        'time': times,
                        'open': pd.to_numeric(df.get('priceOpen', 0), errors='coerce').fillna(0),
                        'high': pd.to_numeric(df.get('priceHigh', 0), errors='coerce').fillna(0),
                        'low': pd.to_numeric(df.get('priceLow', 0), errors='coerce').fillna(0),
                        'close': pd.to_numeric(df.get('priceClose', 0), errors='coerce').fillna(0),
                        'volume': pd.to_numeric(df.get('dealVolume', df.get('totalVolume', 0)), errors='coerce').fillna(0).astype('int64')
                    })
                    if not df_out.empty:
                        return df_out
    except Exception as e:
        log.debug(f"[{ticker}] FireAnt fallback lỗi: {e}")

    return pd.DataFrame()


def run(start="2000-01-01", end=None, delay=0.15):
    end = end or date.today().isoformat()
    df_tickers = get_all_tickers()
    
    # Lấy danh sách max_date từ Delta Lake Gold (in-memory, không giữ lock DuckDB)
    lake_con = None
    try:
        from pipeline.lakehouse.catalog import get_lakehouse_con
        lake_con = get_lakehouse_con(in_memory=True)
    except Exception:
        pass
        
    log.info("Bắt đầu cào giá nến OHLCV cho %d mã (HOSE & HNX)...", len(df_tickers))
    
    today_key = int(end.replace("-", ""))
    today_str = date.today().isoformat()
    success_count = 0
    error_count = 0
    checkpoint_records = []

    # Nạp checkpoint từ src/config/checkpoints/ (không lưu trong /data/)
    from pipeline.config import SRC_ROOT
    ckpt_dir = SRC_ROOT / "config" / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    ckpt_file = ckpt_dir / "market_prices.json"
    existing_ckpt = {}
    if ckpt_file.exists():
        try:
            existing_ckpt = json.loads(ckpt_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    for _, row in df_tickers.iterrows():
        ticker = row['ticker']
        exchange = row['exchange']

        # 0. Kiểm tra checkpoint hôm nay (tránh cào lại nhiều lần trong ngày)
        if existing_ckpt.get(ticker, {}).get("crawled_at") == today_str and existing_ckpt.get(ticker, {}).get("status") in ("done", "empty"):
            log.info("  -> [%s] Đã hoàn tất trong phiên hôm nay (%s). Bỏ qua.", ticker, today_str)
            continue
        
        # 1. Truy vấn ngày cào gần nhất từ Lakehouse Gold (Incremental CDC)
        max_date = None
        if lake_con is not None:
            try:
                res = lake_con.execute(
                    "SELECT max(date_key) FROM lakehouse_gold.fact_stock_price WHERE ticker=?", [ticker]
                ).fetchone()
                if res and res[0]:
                    max_date = res[0]
            except Exception:
                pass

        ticker_start = start
        if max_date:
            if max_date >= today_key:
                log.info("  -> [%s] Đã có dữ liệu đến ngày %s. Bỏ qua.", ticker, max_date)
                checkpoint_records.append((ticker, exchange, 'done', 0))
                continue
            max_dt = pd.to_datetime(str(max_date), format='%Y%m%d') + pd.Timedelta(days=1)
            ticker_start = max_dt.strftime('%Y-%m-%d')
            if ticker_start > end:
                log.info("  -> [%s] Đã có phiên mới nhất (%s). Bỏ qua.", ticker, max_date)
                checkpoint_records.append((ticker, exchange, 'done', 0))
                continue
            
        log.info("Đang cào %s (%s) từ ngày %s đến %s...", ticker, exchange, ticker_start, end)
        try:
            df = fetch_ohlcv(ticker, ticker_start, end)
            
            if df is not None and not df.empty:
                df = df.rename(columns=str.lower)
                if 'time' not in df.columns and 'date' in df.columns:
                    df = df.rename(columns={'date': 'time'})
                
                # Lưu file CSV Raw Bronze
                save_raw("market_prices", "vndirect", ticker, df.to_csv(index=False), ext="csv")
                
                df["ticker"] = ticker
                df["date_key"] = pd.to_datetime(df["time"]).dt.strftime("%Y%m%d").astype(int)
                df["source"] = "vndirect"
                
                cols = ["ticker", "date_key", "open", "high", "low", "close", "volume", "source"]
                for c in cols:
                    if c not in df.columns:
                        df[c] = 0
                out = df[cols]
                
                rows = len(out)
                checkpoint_records.append((ticker, exchange, 'done', rows))
                success_count += 1
                log.info("  -> Xong %s: %d dòng.", ticker, rows)
            else:
                log.warning("  -> %s: Không có dữ liệu.", ticker)
                checkpoint_records.append((ticker, exchange, 'empty', 0))
                
        except Exception as e:
            error_count += 1
            log.error("  -> Lỗi %s: %s", ticker, e)
            
        time.sleep(delay)

    # Lưu checkpoint ra file JSON trong src/config/checkpoints/ (không lưu trong /data)
    if checkpoint_records:
        for t_ck, ex_ck, st_ck, r_ck in checkpoint_records:
            existing_ckpt[t_ck] = {"exchange": ex_ck, "status": st_ck, "rows": r_ck, "crawled_at": today_str}
        ckpt_file.write_text(json.dumps(existing_ckpt, ensure_ascii=False, indent=2), encoding="utf-8")
        log.info("Đã lưu checkpoint ra %s", ckpt_file)

    log.info("=== HOÀN THÀNH CÀO GIÁ: Thành công %d mã, Lỗi %d mã ===", success_count, error_count)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run(start="2000-01-01", delay=0.5)
