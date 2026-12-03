# -*- coding: utf-8 -*-
"""
Crawl chỉ số thị trường chứng khoán Việt Nam: VNINDEX, VN30, HNXINDEX, HNX30 (HOSE & HNX).
Lưu trữ chuỗi thời gian liên tục TỪNG NGÀY (Daily Grain) vào Bronze Raw và Data Warehouse.
Hỗ trợ cào toàn bộ lịch sử và cào tăng dần theo ngày (Incremental CDC).
Sử dụng VNDirect DChart API (tốc độ cao, không yêu cầu tài khoản).
"""
import sys
import logging
import time
from datetime import datetime, timedelta
import requests
import pandas as pd

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger("market_indices")

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Map: Mã nội bộ -> (Tên hiển thị, Mã VNDirect)
INDEX_MAP = {
    'VNINDEX': ('VN-INDEX', 'VNINDEX'),
    'VN30': ('VN30-INDEX', 'VN30'),
    'HNXINDEX': ('HNX-INDEX', 'HNX'),
    'HNX30': ('HNX30-INDEX', 'HNX30')
}

def fetch_vnd_dchart(vnd_sym: str, from_ts: int, to_ts: int) -> pd.DataFrame:
    """Lấy dữ liệu OHLCV từ VNDirect DChart API."""
    url = f"https://dchart-api.vndirect.com.vn/dchart/history?resolution=D&symbol={vnd_sym}&from={from_ts}&to={to_ts}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    r = requests.get(url, headers=headers, timeout=15)
    if r.status_code == 200:
        data = r.json()
        if data.get('s') == 'ok' and data.get('t'):
            df = pd.DataFrame({
                'time': pd.to_datetime(data['t'], unit='s', utc=True).tz_convert('Asia/Ho_Chi_Minh'),
                'open': data['o'],
                'high': data['h'],
                'low': data['l'],
                'close': data['c'],
                'volume': data.get('v', [0] * len(data['t']))
            })
            return df
    return pd.DataFrame()

def extract_market_indices(backfill_history: bool = False):
    """
    Cào chỉ số thị trường từng ngày:
    - Nếu đã có dữ liệu: chỉ cào tăng dần từ max(date_key) + 1 ngày đến hiện tại.
    - Nếu chưa có hoặc backfill_history=True: cào toàn bộ lịch sử từ 2008 đến hiện tại.
    - Mỗi ngày giao dịch lưu thành 1 bản ghi riêng biệt.
    """
    from pipeline.utils.storage import save_raw
    end_date = datetime.now().strftime("%Y-%m-%d")
    now_ts = int(time.time())

    total_inserted = 0
    all_index_rows = []

    for sym, (name, vnd_sym) in INDEX_MAP.items():
        try:
            # 1. Xác định ngày cào gần nhất (Incremental CDC) từ Delta Lake (không lock DuckDB)
            max_date = None
            if not backfill_history:
                try:
                    from pipeline.lakehouse.catalog import get_lakehouse_con
                    lake_con = get_lakehouse_con(in_memory=True)
                    res = lake_con.execute(
                        "SELECT max(date_key) FROM lakehouse_gold.fact_market_index WHERE index_name=? OR symbol=?", [name, sym]
                    ).fetchone()
                    if res and res[0]:
                        max_date = res[0]
                except Exception:
                    try:
                        res = lake_con.execute(
                            "SELECT max(date_key) FROM lakehouse_gold.fact_market_index WHERE index_name=?", [name]
                        ).fetchone()
                        if res and res[0]:
                            max_date = res[0]
                    except Exception:
                        pass

            if max_date:
                max_dt = pd.to_datetime(str(max_date), format='%Y%m%d') + pd.Timedelta(days=1)
                sym_start = max_dt.strftime('%Y-%m-%d')
                if sym_start > end_date:
                    log.info(f"✅ {name} ({sym}): Đã có dữ liệu đến ngày {max_date} (phiên mới nhất). Bỏ qua.")
                    continue
                # Lấy từ 10 ngày trước mốc max_date để tính biến động phiên trước (change_val, change_pct)
                from_dt = max_dt - pd.Timedelta(days=10)
                from_ts = int(from_dt.timestamp())
                log.info(f"Đang cào tăng dần từng ngày {name} ({sym}) từ {sym_start} đến {end_date}...")
            else:
                sym_start = "2008-01-01"
                from_ts = int(datetime(2008, 1, 1).timestamp())
                log.info(f"Đang cào toàn bộ lịch sử từng ngày của {name} ({sym}) từ {sym_start} đến {end_date}...")

            df = fetch_vnd_dchart(vnd_sym, from_ts, now_ts)
            
            if df is not None and not df.empty:
                df = df.sort_values('time').reset_index(drop=True)
                df['prev_close'] = df['close'].shift(1)
                df['change_val'] = df['close'] - df['prev_close']
                df['change_pct'] = (df['change_val'] / df['prev_close']) * 100
                df['change_val'] = df['change_val'].fillna(0.0)
                df['change_pct'] = df['change_pct'].fillna(0.0)

                # Lọc đúng các ngày mới >= sym_start
                df['trade_date_str'] = df['time'].dt.strftime('%Y-%m-%d')
                df_new = df[df['trade_date_str'] >= sym_start].copy()

                if df_new.empty:
                    log.info(f"✅ {name} ({sym}): Không có phiên giao dịch mới sau ngày {max_date}.")
                    continue

                # Lưu raw partition theo ngày Bronze
                save_raw("market_indices", "vndirect", sym, df_new.to_csv(index=False), ext="csv")

                # Cập nhật chuỗi lịch sử vào data/raw/market_indices/history/ (hợp nhất không ghi đè mất lịch sử)
                from pipeline.config import path
                hist_dir = path("raw") / "market_indices" / "history"
                hist_dir.mkdir(parents=True, exist_ok=True)
                hist_file = hist_dir / f"{sym}.csv"
                df_hist_new = df[['trade_date_str', 'open', 'high', 'low', 'close', 'volume', 'change_val', 'change_pct']].copy()
                df_hist_new = df_hist_new.rename(columns={'trade_date_str': 'trade_date'})
                if hist_file.exists():
                    try:
                        df_old = pd.read_csv(hist_file)
                        if 'trade_date' in df_old.columns:
                            df_hist = pd.concat([df_old, df_hist_new], ignore_index=True)
                            df_hist = df_hist.drop_duplicates(subset=['trade_date'], keep='last').sort_values('trade_date')
                        else:
                            df_hist = df_hist_new
                    except Exception:
                        df_hist = df_hist_new
                else:
                    df_hist = df_hist_new
                df_hist.to_csv(hist_file, index=False)

                rows = []
                for _, r in df_new.iterrows():
                    t_str = str(r['trade_date_str'])
                    d_key = int(t_str.replace('-', ''))
                    rows.append((
                        sym, name, t_str, d_key,
                        float(r['open']), float(r['high']), float(r['low']), float(r['close']),
                        int(r.get('volume', 0)),
                        round(float(r['change_val']), 2),
                        round(float(r['change_pct']), 2)
                    ))

                all_index_rows.extend(rows)
                total_inserted += len(rows)
                first_r = rows[0]
                last_r = rows[-1]
                log.info(f"✅ Đã lưu {len(rows)} ngày giao dịch cho {name} ({first_r[2]} -> {last_r[2]}). Đóng cửa gần nhất: {last_r[7]:.2f} pts ({last_r[9]:+.2f}, {last_r[10]:+.2f}%)")
        except Exception as e:
            log.error(f"❌ Lỗi khi lấy chỉ số {name} ({sym}): {e}")

    # Ghi nhận vào DuckDB mart (tùy chọn khi chạy đơn lẻ)
    if all_index_rows:
        try:
            from pipeline.utils import db
            con = db.connect()
            con.execute("CREATE SCHEMA IF NOT EXISTS mart;")
            con.execute("""
                CREATE TABLE IF NOT EXISTS mart.fact_market_index (
                    symbol VARCHAR,
                    index_name VARCHAR,
                    trade_date DATE,
                    date_key INTEGER,
                    open DOUBLE,
                    high DOUBLE,
                    low DOUBLE,
                    close DOUBLE,
                    volume BIGINT,
                    change_val DOUBLE,
                    change_pct DOUBLE,
                    PRIMARY KEY (symbol, date_key)
                );
            """)
            con.executemany("""
                INSERT OR REPLACE INTO mart.fact_market_index
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, all_index_rows)
            con.close()
            log.info(f"Đã nạp {len(all_index_rows)} dòng vào mart.fact_market_index.")
        except Exception as e:
            log.info(f"Bỏ qua nạp trực tiếp DuckDB (Staging sẽ tự động nạp từ CSV): {e}")

    return total_inserted

if __name__ == "__main__":
    backfill = "--backfill" in sys.argv
    extract_market_indices(backfill_history=backfill)
