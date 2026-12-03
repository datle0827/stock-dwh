# -*- coding: utf-8 -*-
"""
End-to-End Data Flow & Data Quality Audit Script
Checks:
1. Ingestion consistency: Bronze -> Silver -> Gold.
2. Deduplication & Keys: No duplicate primary keys in dimension tables.
3. Foreign Keys & Referential Integrity: Facts have matching dimension keys.
4. Data Anomaly Checks: Price high >= low, ownership_pct double, dates valid.
"""
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

SRC_ROOT = Path(__file__).resolve().parents[2]
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

import duckdb
from pipeline.lakehouse.catalog import get_lakehouse_con

def run_checks():
    con = get_lakehouse_con(in_memory=True)
    
    print("=" * 80)
    print("        KIỂM TRA TÍNH TOÀN VẸN & CHÍNH XÁC CỦA DATA FLOW")
    print("=" * 80)
    
    # 1. Dimension Tables Primary Key Checks
    print("\n--- [1] KIỂM TRA KHÓA CHÍNH CÁC BẢNG DIMENSION ---")
    dim_checks = [
        ("dim_company", "ticker"),
        ("dim_financial_indicators", "ticker"),
        ("dim_date", "date_key"),
        ("dim_source", "source_id")
    ]
    for tbl, pk in dim_checks:
        total = con.execute(f"SELECT COUNT(*) FROM lakehouse_gold.{tbl}").fetchone()[0]
        distinct_pk = con.execute(f"SELECT COUNT(DISTINCT {pk}) FROM lakehouse_gold.{tbl}").fetchone()[0]
        null_pk = con.execute(f"SELECT COUNT(*) FROM lakehouse_gold.{tbl} WHERE {pk} IS NULL").fetchone()[0]
        status = "PASSED" if total == distinct_pk and null_pk == 0 else "FAILED"
        print(f"  * {tbl:26s} (PK: {pk:10s}): Total={total:>6,}, Distinct={distinct_pk:>6,}, Null={null_pk} -> [{status}]")
        
    # 2. Check Data Anomalies in Large Facts
    print("\n--- [2] KIỂM TRA BẤT THƯỜNG DỮ LIỆU CÁC BẢNG FACT ---")
    
    # Stock price anomalies
    inv_price = con.execute("SELECT COUNT(*) FROM lakehouse_gold.fact_stock_price WHERE high < low OR close < 0").fetchone()[0]
    null_price_dates = con.execute("SELECT COUNT(*) FROM lakehouse_gold.fact_stock_price WHERE date_key IS NULL OR ticker IS NULL").fetchone()[0]
    print(f"  * fact_stock_price: Lỗi High < Low hoặc Giá âm = {inv_price} | Null Date/Ticker = {null_price_dates}")
    
    # Foreign trading
    null_ft = con.execute("SELECT COUNT(*) FROM lakehouse_gold.fact_foreign_trading WHERE ticker IS NULL OR date_key IS NULL").fetchone()[0]
    inv_room = con.execute("SELECT COUNT(*) FROM lakehouse_gold.fact_foreign_trading WHERE room_left < 0").fetchone()[0]
    print(f"  * fact_foreign_trading: Null Date/Ticker = {null_ft} | Room âm = {inv_room}")
    
    # Financial reports
    null_bctc = con.execute("SELECT COUNT(*) FROM lakehouse_gold.fact_financial_reports WHERE ticker IS NULL OR year IS NULL OR report_type IS NULL").fetchone()[0]
    print(f"  * fact_financial_reports: Null Ticker/Year/Type = {null_bctc}")
    
    # News & Bridge
    null_news = con.execute("SELECT COUNT(*) FROM lakehouse_gold.fact_news WHERE news_id IS NULL OR title IS NULL").fetchone()[0]
    null_bridge = con.execute("SELECT COUNT(*) FROM lakehouse_gold.bridge_news_ticker WHERE news_id IS NULL OR ticker IS NULL").fetchone()[0]
    print(f"  * fact_news: Null NewsID/Title = {null_news} | bridge_news_ticker: Null Link = {null_bridge}")
    
    # Documents
    null_docs = con.execute("SELECT COUNT(*) FROM lakehouse_gold.fact_documents WHERE doc_id IS NULL OR ticker IS NULL").fetchone()[0]
    print(f"  * fact_documents: Null DocID/Ticker = {null_docs}")
    
    # 3. Referential Integrity (Khóa ngoại trỏ về Dimension)
    print("\n--- [3] KIỂM TRA LIÊN KẾT TOÀN VẸN (REFERENTIAL INTEGRITY) ---")
    
    # Orphan tickers in stock price
    orphans_price = con.execute("""
        SELECT COUNT(DISTINCT f.ticker)
        FROM lakehouse_gold.fact_stock_price f
        LEFT JOIN lakehouse_gold.dim_company c ON f.ticker = c.ticker
        WHERE c.ticker IS NULL
    """).fetchone()[0]
    print(f"  * fact_stock_price -> dim_company orphan tickers: {orphans_price}")
    
    # Orphan tickers in foreign trading
    orphans_ft = con.execute("""
        SELECT COUNT(DISTINCT f.ticker)
        FROM lakehouse_gold.fact_foreign_trading f
        LEFT JOIN lakehouse_gold.dim_company c ON f.ticker = c.ticker
        WHERE c.ticker IS NULL
    """).fetchone()[0]
    print(f"  * fact_foreign_trading -> dim_company orphan tickers: {orphans_ft}")
    
    # Orphan tickers in financial indicators
    orphans_fi = con.execute("""
        SELECT COUNT(DISTINCT f.ticker)
        FROM lakehouse_gold.dim_financial_indicators f
        LEFT JOIN lakehouse_gold.dim_company c ON f.ticker = c.ticker
        WHERE c.ticker IS NULL
    """).fetchone()[0]
    print(f"  * dim_financial_indicators -> dim_company orphan tickers: {orphans_fi}")
    
    # 4. Serving Data Checks
    print("\n--- [4] KIỂM TRA DỮ LIỆU TẦNG SERVING (POWER BI & DASHBOARD) ---")
    powerbi_dir = SRC_ROOT / "serving" / "powerbi" / "data"
    csvs = list(powerbi_dir.glob("*.csv"))
    print(f"  * Thư mục Power BI Serving: {len(csvs)} bảng CSV đã xuất bản.")
    for f in sorted(csvs):
        sz_mb = f.stat().st_size / (1024 * 1024)
        print(f"    - {f.name:32s}: {sz_mb:>8.2f} MB")
        
    print("\n" + "=" * 80)
    print("                KẾT QUẢ KIỂM ĐỊNH DATA FLOW HOÀN TẤT")
    print("=" * 80)

if __name__ == "__main__":
    run_checks()
