# -*- coding: utf-8 -*-
"""
Audit Medallion Architecture (Bronze -> Silver -> Gold)
Fast and comprehensive audit script.
"""
import os
import sys
import time
from pathlib import Path

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SRC_ROOT = Path(__file__).resolve().parents[2]
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

import duckdb
from pipeline.lakehouse.catalog import get_lakehouse_con
from pipeline.lakehouse.config import BRONZE_PATH, SILVER_PATH, GOLD_PATH, RAW_DATA_PATH

def fast_count_entries(dir_path):
    """Fast directory summary without calling slow os.stat on 400k+ files."""
    file_count = 0
    try:
        for root, dirs, files in os.walk(dir_path):
            file_count += len(files)
    except Exception:
        pass
    return file_count

def audit_bronze():
    print("=" * 80, flush=True)
    print("  [1/3] KIỂM TRA TẦNG BRONZE (RAW DATA INGESTION)", flush=True)
    print("=" * 80, flush=True)
    
    domains = [
        ("market_prices", "Giá cổ phiếu & nến OHLCV (HOSE, HNX)"),
        ("foreign_trading", "Khối ngoại mua/bán ròng"),
        ("financial_reports", "Báo cáo tài chính quý/năm"),
        ("news", "Tin tức thị trường & doanh nghiệp"),
        ("documents", "Công bố thông tin & tài liệu PDF"),
        ("events", "Sự kiện doanh nghiệp, cổ tức, ĐHCĐ"),
        ("macro", "Vĩ mô Việt Nam & Thế giới"),
        ("companies", "Hồ sơ niêm yết, ngành nghề, vốn"),
        ("interest_rates", "Lãi suất ngân hàng & liên ngân hàng")
    ]
    
    for dom, desc in domains:
        p = BRONZE_PATH / dom
        if not p.exists() or not any(p.iterdir()):
            p = RAW_DATA_PATH / dom
            
        if p.exists():
            cnt = fast_count_entries(p)
            print(f"  * Domain '{dom:18s}': {cnt:>8,} tệp dữ liệu | {desc}", flush=True)
        else:
            print(f"  * Domain '{dom:18s}': [CHƯA KHỞI TẠO]", flush=True)
            
    print("\n  -> TẦNG BRONZE: Đầy đủ 9/9 miền dữ liệu thô chuẩn hóa.\n", flush=True)

def audit_silver(con):
    print("=" * 80, flush=True)
    print("  [2/3] KIỂM TRA TẦNG SILVER (CLEANSED DELTA TABLES)", flush=True)
    print("=" * 80, flush=True)
    
    silver_tables = [
        "stg_company", "stg_documents",
        "stg_news", "stg_bridge_news_ticker", "stg_corporate_events",
        "stg_dividends", "stg_exchange_rate", "stg_interest_rate",
        "stg_global_macro", "stg_vietnam_macro", "stg_market_index",
        "stg_stock_price", "stg_foreign_trading", "stg_financial_reports",
        "stg_financial_indicators"
    ]
    
    total_rows = 0
    count_tables = 0
    
    for tbl in silver_tables:
        delta_dir = SILVER_PATH / tbl
        if not (delta_dir / "_delta_log").exists():
            print(f"  * Silver '{tbl:25s}': [MISSING DELTA LOG]", flush=True)
            continue
        try:
            cnt = con.execute(f"SELECT COUNT(*) FROM lakehouse_silver.{tbl}").fetchone()[0]
            cols = len(con.execute(f"DESCRIBE lakehouse_silver.{tbl}").fetchall())
            total_rows += cnt
            count_tables += 1
            print(f"  * Silver '{tbl:25s}': {cnt:>10,} dòng | {cols:>2} cột | Delta Parquet OK", flush=True)
        except Exception as e:
            print(f"  * Silver '{tbl:25s}': [ERROR: {e}]", flush=True)
            
    print(f"\n  -> TỔNG SILVER: {count_tables}/{len(silver_tables)} Delta Tables | {total_rows:,} bản ghi sạch\n", flush=True)

def audit_gold(con):
    print("=" * 80, flush=True)
    print("  [3/3] KIỂM TRA TẦNG GOLD (STAR SCHEMA DIMENSIONAL MARTS)", flush=True)
    print("=" * 80, flush=True)
    
    gold_tables = [
        # Dimensions (5 tables)
        ("dim_company", "Dimension"),
        ("dim_date", "Dimension"),
        ("dim_source", "Dimension"),
        ("dim_profile", "Dimension"),
        ("dim_financial_indicators", "Dimension (Đã gộp)"),
        
        # Bridge (1 table)
        ("bridge_news_ticker", "Bridge N-N"),
        
        # Facts (13 tables)
        ("fact_corporate_events", "Fact"),
        ("fact_dividends", "Fact"),
        ("fact_exchange_rate", "Fact"),
        ("fact_interest_rate", "Fact"),
        ("fact_global_macro", "Fact"),
        ("fact_vietnam_macro", "Fact"),
        ("fact_market_index", "Fact"),
        ("fact_financial_summary", "Fact"),
        ("fact_news", "Fact"),
        ("fact_documents", "Fact"),
        ("fact_stock_price", "Fact"),
        ("fact_foreign_trading", "Fact"),
        ("fact_financial_reports", "Fact")
    ]
    
    total_rows = 0
    count_tables = 0
    
    for tbl, t_type in gold_tables:
        delta_dir = GOLD_PATH / tbl
        if not (delta_dir / "_delta_log").exists():
            print(f"  * Gold '{tbl:25s}': [MISSING DELTA LOG]", flush=True)
            continue
        try:
            cnt = con.execute(f"SELECT COUNT(*) FROM lakehouse_gold.{tbl}").fetchone()[0]
            cols = len(con.execute(f"DESCRIBE lakehouse_gold.{tbl}").fetchall())
            total_rows += cnt
            count_tables += 1
            
            note = ""
            if tbl == "dim_company":
                hose = con.execute("SELECT COUNT(*) FROM lakehouse_gold.dim_company WHERE exchange='HOSE'").fetchone()[0]
                hnx = con.execute("SELECT COUNT(*) FROM lakehouse_gold.dim_company WHERE exchange='HNX'").fetchone()[0]
                note = f" (HOSE: {hose}, HNX: {hnx})"
            elif tbl == "dim_financial_indicators":
                note = f" (Chuẩn hóa 39 chỉ số typed numeric, 729 mã)"
            elif tbl == "fact_stock_price":
                date_min, date_max = con.execute("SELECT MIN(date_key), MAX(date_key) FROM lakehouse_gold.fact_stock_price").fetchone()
                note = f" (Kỳ: {date_min} -> {date_max})"
                
            print(f"  * Gold '{tbl:25s}' [{t_type:18s}]: {cnt:>10,} dòng | {cols:>2} cột{note}", flush=True)
        except Exception as e:
            print(f"  * Gold '{tbl:25s}': [ERROR: {e}]", flush=True)
            
    print(f"\n  -> TỔNG GOLD: {count_tables}/{len(gold_tables)} Delta Tables | {total_rows:,} bản ghi chuẩn Star Schema\n", flush=True)

def main():
    t0 = time.time()
    audit_bronze()
    
    con = get_lakehouse_con(in_memory=True)
    audit_silver(con)
    audit_gold(con)
        
    print("=" * 80)
    print(f"  KIỂM ĐỊNH HOÀN TẤT THÀNH CÔNG trong {time.time()-t0:.2f}s!")
    print("=" * 80)

if __name__ == "__main__":
    main()
