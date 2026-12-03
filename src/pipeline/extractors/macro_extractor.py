# -*- coding: utf-8 -*-
"""
Cào dữ liệu Vĩ mô (Macro) và lưu ra file CSV:
- Tỷ giá hối đoái (Vietcombank API) tích lũy theo phân vùng dt=YYYY-MM-DD
- Vĩ mô toàn cầu (Yahoo Finance)
- Chỉ số vĩ mô Việt Nam (World Bank API)
"""
import os
import time
import requests
import logging
from datetime import datetime, date, timedelta
from pathlib import Path
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

from pipeline.config import path
MACRO_ROOT = path("raw") / "macro"
EXCHANGE_DIR = MACRO_ROOT / "exchange_rates"
GLOBAL_MACRO_DIR = MACRO_ROOT / "global_macro"
VN_MACRO_DIR = MACRO_ROOT / "vietnam_macro"

for d in [EXCHANGE_DIR, GLOBAL_MACRO_DIR, VN_MACRO_DIR]:
    d.mkdir(parents=True, exist_ok=True)


def fetch_vietcombank_exchange_rates(start_date: str = None, end_date: str = None, lookback_days: int = 7, overwrite: bool = False):
    """
    Cào tỷ giá hối đoái từ Vietcombank API và tích lũy theo từng ngày.
    Lưu vào: data/raw/macro/exchange_rates/dt=YYYY-MM-DD/exchange_rates_YYYYMMDD.csv
    """
    log.info("Bắt đầu cào tỷ giá hối đoái từ Vietcombank API...")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "application/json"
    }

    if start_date and end_date:
        d_start = datetime.strptime(start_date, "%Y-%m-%d").date()
        d_end = datetime.strptime(end_date, "%Y-%m-%d").date()
    else:
        d_end = date.today()
        d_start = d_end - timedelta(days=lookback_days)

    cur = d_start
    saved_count = 0
    skipped_count = 0

    while cur <= d_end:
        dt_str = cur.strftime("%Y-%m-%d")
        dt_key = cur.strftime("%Y%m%d")
        part_dir = EXCHANGE_DIR / f"dt={dt_str}"
        out_file = part_dir / f"exchange_rates_{dt_key}.csv"

        if out_file.exists() and not overwrite:
            skipped_count += 1
            cur += timedelta(days=1)
            continue

        url = f"https://www.vietcombank.com.vn/api/exchangerates?date={dt_str}"
        try:
            res = requests.get(url, headers=headers, timeout=12)
            if res.status_code == 200:
                data = res.json()
                items = data.get("Data", [])
                if items:
                    rows = []
                    upd_time = data.get("UpdatedDate") or data.get("Date") or f"{dt_str} 00:00:00"
                    for item in items:
                        rows.append({
                            "date_time": upd_time,
                            "currency_code": item.get("currencyCode", "").strip(),
                            "currency_name": item.get("currencyName", "").strip(),
                            "buy": item.get("cash", "").strip(),
                            "transfer": item.get("transfer", "").strip(),
                            "sell": item.get("sell", "").strip()
                        })

                    df = pd.DataFrame(rows)
                    part_dir.mkdir(parents=True, exist_ok=True)
                    df.to_csv(out_file, index=False)
                    saved_count += 1
                    log.info(f"Đã lưu tỷ giá ngày {dt_str} ({len(df)} dòng) -> {out_file.name}")
                else:
                    log.warning(f"Ngày {dt_str}: Không có dữ liệu tỷ giá từ Vietcombank.")
            else:
                log.warning(f"Ngày {dt_str}: Vietcombank trả về HTTP {res.status_code}")
        except Exception as e:
            log.error(f"Lỗi khi cào tỷ giá ngày {dt_str}: {e}")

        cur += timedelta(days=1)
        time.sleep(0.05)

    log.info(f"Hoàn thành cào tỷ giá VCB: {saved_count} ngày mới được lưu, {skipped_count} ngày đã tồn tại.")


def fetch_global_macro():
    """Lấy dữ liệu Vĩ mô toàn cầu (Tỷ giá, Hàng hóa, Chỉ số thế giới) từ Yahoo Finance"""
    import yfinance as yf
    log.info("Bắt đầu cào Lịch sử 5 năm Vĩ mô toàn cầu từ Yahoo Finance...")
    
    macro_symbols = {
        "USDVND=X": "USD/VND",
        "EURVND=X": "EUR/VND",
        "JPYVND=X": "JPY/VND",
        "GBPVND=X": "GBP/VND",
        "CNYVND=X": "CNY/VND",
        "GC=F": "Gold (Vàng)",
        "CL=F": "Crude Oil (Dầu thô WTI)",
        "SI=F": "Silver (Bạc)",
        "^DJI": "Dow Jones",
        "^GSPC": "S&P 500",
        "^IXIC": "Nasdaq",
        "^N225": "Nikkei 225",
        "^HSI": "Hang Seng"
    }
    
    tickers = list(macro_symbols.keys())
    try:
        df_raw = yf.download(tickers, period="5y", interval="1d", progress=False)
        if 'Close' in df_raw.columns:
            df_close = df_raw['Close']
        else:
            df_close = df_raw
            
        df_close = df_close.reset_index()
        df_melted = pd.melt(df_close, id_vars=['Date'], value_vars=tickers, var_name='symbol', value_name='close_price')
        df_melted['indicator_name'] = df_melted['symbol'].map(macro_symbols)
        df_melted = df_melted.dropna(subset=['close_price'])
        
        out_file = GLOBAL_MACRO_DIR / "global_macro_history.csv"
        df_melted.to_csv(out_file, index=False)
        log.info(f"Đã lưu thành công {len(df_melted)} dòng Lịch sử Vĩ mô ra {out_file}")
    except Exception as e:
        log.error(f"Lỗi khi lấy dữ liệu Yahoo Finance: {e}")


def fetch_vietnam_macro():
    """Lấy số liệu Vĩ mô Việt Nam (GDP, CPI, FDI) từ World Bank API"""
    log.info("Đang lấy Lịch sử Vĩ mô Việt Nam (GDP, CPI) từ Ngân hàng Thế giới (World Bank)...")
    
    indicators = {
        'NY.GDP.MKTP.KD.ZG': 'GDP Growth (%)',
        'FP.CPI.TOTL.ZG': 'Inflation/CPI (%)',
        'BX.KLT.DINV.CD.WD': 'FDI Net Inflows (USD)'
    }
    
    all_data = []
    for ind_code, ind_name in indicators.items():
        url = f"http://api.worldbank.org/v2/country/vnm/indicator/{ind_code}?format=json&per_page=30"
        try:
            res = requests.get(url, timeout=10)
            if res.status_code == 200:
                data = res.json()
                if len(data) > 1 and isinstance(data[1], list):
                    for row in data[1]:
                        if row.get('value') is not None:
                            all_data.append({
                                'year': row['date'],
                                'indicator': ind_name,
                                'value': row['value']
                            })
        except Exception as e:
            log.error(f"Lỗi lấy {ind_name} từ World Bank: {e}")
            
    if all_data:
        df = pd.DataFrame(all_data)
        out_file = VN_MACRO_DIR / "vietnam_macro_worldbank.csv"
        df.to_csv(out_file, index=False)
        log.info(f"Đã lưu {len(df)} dòng dữ liệu Vĩ mô Việt Nam ra {out_file}")


def run(backfill: bool = False, start_date: str = None, end_date: str = None):
    """Điểm kích hoạt chính cho pipeline extractor."""
    log.info("=== Bắt đầu chạy Macro Extractor ===")
    if backfill and start_date and end_date:
        fetch_vietcombank_exchange_rates(start_date=start_date, end_date=end_date)
    else:
        # Mặc định cào rolling 7 ngày gần nhất để bù đắp ngày nghỉ/thiếu
        fetch_vietcombank_exchange_rates(lookback_days=7)

    fetch_global_macro()
    fetch_vietnam_macro()
    log.info("=== Hoàn tất Macro Extractor ===")


if __name__ == "__main__":
    run()
