# -*- coding: utf-8 -*-
"""
Chuẩn hóa và Gộp toàn diện Bộ Chỉ Số Tài Chính & Định Giá Doanh Nghiệp (dim_financial_indicators).
Hợp nhất dữ liệu fundamentals và financial_indicators thành 1 bảng chiều duy nhất:
- 39 cột định lượng phẳng: P/E, P/B, P/S, EPS, ROE, ROA, ROIC, ROCE, Biên lợi nhuận, Đòn bẩy, Thanh toán, Vốn hóa, Beta, Sở hữu...
- Giữ 2 cột raw JSON (data & fundamentals_data) để tương thích ngược 100% với Dashboard & các API cũ.
"""
import os
import sys
import json
import logging
import pandas as pd
import duckdb
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure src is in sys.path
_src_dir = str(Path(__file__).resolve().parent.parent.parent)
if _src_dir not in sys.path:
    sys.path.insert(0, _src_dir)

from pipeline.utils import db
from pipeline.lakehouse.delta_ops import write_delta
from pipeline.lakehouse.config import RAW_DATA_PATH

log = logging.getLogger("stg_financial_indicators")

def build_unified_dataframe(raw_data_path=None) -> pd.DataFrame:
    if raw_data_path is None:
        raw_data_path = RAW_DATA_PATH
    raw_data_path = Path(raw_data_path)
    fund_csv = raw_data_path / "companies" / "fundamentals.csv"
    fund_json_dir = raw_data_path / "companies" / "fundamentals"
    ind_json_dir = raw_data_path / "companies" / "financial_indicators"

    if not fund_csv.exists():
        raise FileNotFoundError(f"Không tìm thấy file: {fund_csv}")

    df_fund = pd.read_csv(fund_csv)
    records = []

    for _, r in df_fund.iterrows():
        t = str(r['ticker']).strip().upper()

        rec = {
            'ticker': t,
            'shares_outstanding': float(r['sharesOutstanding']) if pd.notna(r.get('sharesOutstanding')) else None,
            'free_shares': float(r['freeShares']) if pd.notna(r.get('freeShares')) else None,
            'beta': float(r['beta']) if pd.notna(r.get('beta')) else None,
            'dividend': float(r['dividend']) if pd.notna(r.get('dividend')) else None,
            'dividend_yield': float(r['dividendYield']) if pd.notna(r.get('dividendYield')) else None,
            'market_cap': float(r['marketCap']) if pd.notna(r.get('marketCap')) else None,
            'low_52w': float(r['low52Week']) if pd.notna(r.get('low52Week')) else None,
            'high_52w': float(r['high52Week']) if pd.notna(r.get('high52Week')) else None,
            'price_change_1y': float(r['priceChange1y']) if pd.notna(r.get('priceChange1y')) else None,
            'avg_volume_10d': float(r['avgVolume10d']) if pd.notna(r.get('avgVolume10d')) else None,
            'avg_volume_3m': float(r['avgVolume3m']) if pd.notna(r.get('avgVolume3m')) else None,
            'pe': float(r['pe']) if pd.notna(r.get('pe')) else None,
            'pb': None,
            'ps': None,
            'eps': float(r['eps']) if pd.notna(r.get('eps')) else None,
            'sales_ttm': float(r['sales_TTM']) if pd.notna(r.get('sales_TTM')) else None,
            'net_profit_ttm': float(r['netProfit_TTM']) if pd.notna(r.get('netProfit_TTM')) else None,
            'insider_ownership': float(r['insiderOwnership']) if pd.notna(r.get('insiderOwnership')) else None,
            'institution_ownership': float(r['institutionOwnership']) if pd.notna(r.get('institutionOwnership')) else None,
            'foreign_ownership': float(r['foreignOwnership']) if pd.notna(r.get('foreignOwnership')) else None,
            
            # Tỷ số tài chính
            'net_profit_margin': None,
            'gross_margin': None,
            'ebit_margin': None,
            'operating_margin': None,
            'current_ratio': None,
            'quick_ratio': None,
            'interest_coverage': None,
            'debt_to_equity': None,
            'roa': None,
            'roe': None,
            'roic': None,
            'roce': None,
            'asset_turnover': None,
            'inventory_turnover': None,
            'receivables_turnover': None,
            'current_asset_turnover': None,
            'data': None,
            'fundamentals_data': None
        }

        # Nạp JSON fundamentals gốc
        fjp = fund_json_dir / f"{t}.json"
        if fjp.exists():
            try:
                with open(fjp, 'r', encoding='utf-8') as f:
                    rec['fundamentals_data'] = json.dumps(json.load(f), ensure_ascii=False)
            except Exception:
                pass

        # Nạp JSON financial_indicators
        ijp = ind_json_dir / f"{t}.json"
        if ijp.exists():
            try:
                with open(ijp, 'r', encoding='utf-8') as f:
                    items = json.load(f)
                    rec['data'] = json.dumps(items, ensure_ascii=False)
                    for it in items:
                        name = it.get('shortName') or it.get('name')
                        val = it.get('value')
                        v = float(val) if val is not None and pd.notna(val) else None
                        if name == 'P/E' and v is not None: rec['pe'] = v
                        elif name == 'P/B': rec['pb'] = v
                        elif name == 'P/S': rec['ps'] = v
                        elif name == 'EPS' and v is not None: rec['eps'] = v
                        elif name == '%Lãi ròng': rec['net_profit_margin'] = v
                        elif name == '%Lãi gộp': rec['gross_margin'] = v
                        elif name == '%EBIT': rec['ebit_margin'] = v
                        elif name == '%Lãi HĐKD': rec['operating_margin'] = v
                        elif name in ('TT Hiện hành', 'Thanh toán hiện hành'): rec['current_ratio'] = v
                        elif name in ('TT Nhanh', 'Thanh toán nhanh'): rec['quick_ratio'] = v
                        elif name in ('TT Lãi vay', 'Thanh toán lãi vay'): rec['interest_coverage'] = v
                        elif name == 'Nợ/VCSH': rec['debt_to_equity'] = v
                        elif name == 'ROA': rec['roa'] = v
                        elif name == 'ROE': rec['roe'] = v
                        elif name == 'ROIC': rec['roic'] = v
                        elif name == 'ROCE': rec['roce'] = v
                        elif name in ('VQ Tổng TS', 'Vòng quay tổng TS'): rec['asset_turnover'] = v
                        elif name in ('VQ HTK', 'Vòng quay HTK'): rec['inventory_turnover'] = v
                        elif name in ('VQ KPT', 'Vòng quay các KPT'): rec['receivables_turnover'] = v
                        elif name in ('VQ TSNH', 'Vòng quay TSNH'): rec['current_asset_turnover'] = v
            except Exception:
                pass

        records.append(rec)

    return pd.DataFrame(records)

def transform_financial_indicators(con):
    """
    Tạo bảng staging.stg_financial_indicators và mart.dim_financial_indicators
    đồng thời lưu bảng Delta Lake tương ứng.
    """
    df = build_unified_dataframe(RAW_DATA_PATH)

    # 1. Staging DuckDB
    db.safe_drop(con, "staging.stg_financial_indicators")
    con.register("df_unified_indicators", df)
    con.execute("CREATE TABLE staging.stg_financial_indicators AS SELECT * FROM df_unified_indicators")
    
    # 2. Mart DuckDB
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")
    try:
        con.execute("DROP TABLE IF EXISTS mart.dim_financial_indicators;")
    except Exception:
        pass
    try:
        con.execute("DROP VIEW IF EXISTS mart.dim_financial_indicators;")
    except Exception:
        pass
    con.execute("CREATE TABLE mart.dim_financial_indicators AS SELECT * FROM df_unified_indicators")

    # 3. Ghi Delta Lake Silver & Gold
    arrow_tbl = con.sql("SELECT * FROM mart.dim_financial_indicators").to_arrow_table()
    write_delta(arrow_tbl, layer="silver", table_name="stg_financial_indicators", mode="overwrite")
    write_delta(arrow_tbl, layer="gold", table_name="dim_financial_indicators", mode="overwrite")

    count = len(df)
    log.info(f"Đã hợp nhất thành công {count:,} doanh nghiệp vào dim_financial_indicators")
    return count

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    c = db.connect()
    db.init_schema(c)
    n = transform_financial_indicators(c)
    print(f"Hoàn thành: {n} mã cổ phiếu đã hợp nhất.")
    c.close()
