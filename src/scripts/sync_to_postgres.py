# -*- coding: utf-8 -*-
"""
[DEPRECATED] Sync Gold Star Schema Tables into PostgreSQL.
NOTE: In the current architecture, PostgreSQL is dedicated solely to Airflow metadata.
Storage of records is managed exclusively in Delta Lake / MinIO S3.
"""
import os
import sys
import time
from pathlib import Path

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.lakehouse.catalog import get_lakehouse_con

PG_HOST = os.getenv("POSTGRES_HOST", "localhost")
PG_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
PG_USER = os.getenv("POSTGRES_USER", "airflow")
PG_PASSWORD = os.getenv("POSTGRES_PASSWORD", "airflow")
PG_DB = "vn30_dwh"

def sync():
    print("=" * 70)
    print("   [THÔNG BÁO] POSTGRESQL HIỆN ĐƯỢC DÀNH RIÊNG CHO AIRFLOW METADATA.")
    print("   Dữ liệu kho Lakehouse đã lưu trữ tập trung tại MinIO S3 & Delta Lake.")
    print("=" * 70)
    if os.getenv("FORCE_SYNC_POSTGRES", "0") != "1":
        print("Bỏ qua đồng bộ PostgreSQL (để bật lại, set FORCE_SYNC_POSTGRES=1).")
        return

    con = get_lakehouse_con(in_memory=True)
    con.execute("INSTALL postgres; LOAD postgres;")
    con.execute(f"ATTACH 'host={PG_HOST} port={PG_PORT} user={PG_USER} password={PG_PASSWORD} dbname={PG_DB}' AS pg (TYPE POSTGRES);")

    # Danh sách các bảng Gold trọng yếu để đưa sang PostgreSQL
    tables = [
        "dim_company",
        "dim_date",
        "dim_source",
        "dim_financial_indicators",
        "dim_fundamentals",
        "fact_financial_summary",
        "fact_corporate_events",
        "fact_dividends",
        "fact_exchange_rate",
        "fact_interest_rate",
        "fact_market_index",
        "fact_foreign_trading",
        "fact_stock_price"
    ]

    for tbl in tables:
        t0 = time.time()
        print(f"-> Đang nạp bảng: {tbl}...", end="", flush=True)
        try:
            con.execute(f"DROP TABLE IF EXISTS pg.{tbl};")
            con.execute(f"CREATE TABLE pg.{tbl} AS SELECT * FROM lakehouse_gold.{tbl};")
            cnt = con.execute(f"SELECT count(*) FROM pg.{tbl};").fetchone()[0]
            dt = time.time() - t0
            print(f" [THÀNH CÔNG] {cnt:,} dòng ({dt:.2f}s)")
        except Exception as e:
            print(f" [LỖI] {e}")

    con.close()
    print("=" * 70)
    print(" HOÀN THÀNH ĐỒNG BỘ! Bạn có thể mở DBeaver xem toàn bộ bảng ngay.")
    print("=" * 70)

if __name__ == "__main__":
    sync()
