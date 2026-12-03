# -*- coding: utf-8 -*-
"""
Medallion Architecture Builder for Stock Data Lakehouse.
Migrates Raw, Staging, and Mart data into Bronze, Silver, and Gold Delta Lake layers.
"""
import os
import gc
import sys
import time
import shutil
import logging
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import duckdb
import pandas as pd

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

from pipeline.lakehouse.config import (
    PROJECT_ROOT, LAKEHOUSE_ROOT, BRONZE_PATH, SILVER_PATH, GOLD_PATH,
    RAW_DATA_PATH, WAREHOUSE_DB_PATH
)
from pipeline.lakehouse.delta_ops import write_delta
from pipeline.lakehouse.catalog import init_duckdb_lakehouse, mount_delta_views

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
log = logging.getLogger("build_lakehouse")

def build_bronze_layer():
    """
    Build the Bronze layer:
    Organize raw ingestion datasets into standard partitioned lakehouse paths.
    """
    log.info("--- [1/3] BUILDING BRONZE LAYER (RAW DATA LAKE) ---")
    if not BRONZE_PATH.exists():
        try:
            BRONZE_PATH.mkdir(parents=True, exist_ok=True)
        except Exception:
            pass
    
    # Create Bronze directory structure matching raw domains
    domains = [
        "market_prices", "foreign_trading", "financial_reports",
        "news", "documents", "events", "macro", "companies", "interest_rates"
    ]
    
    for dom in domains:
        src = RAW_DATA_PATH / dom
        dst = BRONZE_PATH / dom
        if not dst.exists():
            try:
                dst.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass
        if src.exists():
            try:
                entry_count = len(list(src.iterdir()))
                log.info(f"  -> Bronze domain '{dom}': mapped {entry_count:,} dataset entries")
            except Exception:
                log.info(f"  -> Bronze domain '{dom}': mapped")
    
    log.info(" Bronze Layer successfully structured.\n")

def _export_tables_to_delta(con, schema: str, layer: str, tables: list):
    """Export DuckDB tables from `schema` into Delta Lake `layer` using a separate cursor for metadata checks."""
    failed = []
    meta_cur = con.cursor()
    try:
        for tbl, partition_cols in tables:
            t0 = time.time()
            try:
                chk = meta_cur.execute(
                    "SELECT count(*) FROM information_schema.tables WHERE table_schema = ? AND table_name = ?",
                    [schema, tbl],
                ).fetchall()[0][0]
                if not chk:
                    log.warning(f"  [SKIPPED] {schema}.{tbl} does not exist in warehouse")
                    continue

                cnt = meta_cur.execute(f"SELECT count(*) FROM {schema}.{tbl}").fetchall()[0][0]
                if cnt == 0:
                    log.info(f"  [PRESERVED] {schema}.{tbl} has 0 rows in {schema}. Preserving existing Delta table.")
                    continue
                log.info(f"  Processing {schema}.{tbl} ({cnt:,} rows)...")

                select_sql = (
                    f"SELECT ticker, data::VARCHAR AS data FROM {schema}.{tbl}"
                    if tbl == "dim_profile"
                    else f"SELECT * FROM {schema}.{tbl}"
                )
                arrow_stream = None
                try:
                    arrow_stream = con.sql(select_sql).to_arrow_reader(batch_size=100_000)
                    write_delta(arrow_stream, layer=layer, table_name=tbl, mode="overwrite", partition_by=partition_cols)
                except Exception as first_err:
                    arrow_stream = None
                    gc.collect()
                    if "Cannot allocate memory" in str(first_err) or "IO Error" in str(first_err):
                        # WSL2 9P kernel buffer có thể nghẽn khi nhiều luồng đọc song song file .duckdb lớn
                        log.warning(f"  [RETRY] {schema}.{tbl} thử lại với threads=1 do lỗi 9P/bộ nhớ: {first_err}")
                        con.execute("SET threads=1;")
                        try:
                            arrow_stream = con.sql(select_sql).to_arrow_reader(batch_size=50_000)
                            write_delta(arrow_stream, layer=layer, table_name=tbl, mode="overwrite", partition_by=partition_cols)
                        finally:
                            arrow_stream = None
                            gc.collect()
                            con.execute("SET threads=2;")
                    else:
                        raise
                if cnt > 100_000:
                    gc.collect()
                dt = time.time() - t0
                log.info(f"  [SUCCESS] {layer.title()} Delta Table '{tbl}': {cnt:,} rows written in {dt:.2f}s")
            except Exception as e:
                failed.append(f"{schema}.{tbl}: {e}")
                log.error(f"  [ERROR] {layer.title()} table '{tbl}': {e}")
    finally:
        meta_cur.close()

    if failed:
        raise RuntimeError(f"{layer.title()} layer had {len(failed)} failed table(s): " + "; ".join(failed))


def build_silver_layer(con):
    """
    Build the Silver layer:
    Extract cleaned & normalized datasets from DuckDB staging schema and save as Delta Tables.
    """
    log.info("--- [2/3] BUILDING SILVER LAYER (CLEANED DELTA TABLES) ---")
    SILVER_PATH.mkdir(parents=True, exist_ok=True)
    
    staging_tables = [
        # Cleaned Core Staging Tables (15 tables)
        ("stg_company", None),
        ("stg_documents", None),
        ("stg_news", None),
        ("stg_bridge_news_ticker", None),
        ("stg_corporate_events", None),
        ("stg_dividends", None),
        ("stg_exchange_rate", None),
        ("stg_interest_rate", None),
        ("stg_global_macro", None),
        ("stg_vietnam_macro", None),
        ("stg_market_index", None),
        ("stg_stock_price", None),
        ("stg_foreign_trading", None),
        ("stg_financial_reports", None),
        ("stg_financial_indicators", None)
    ]
    _export_tables_to_delta(con, schema="staging", layer="silver", tables=staging_tables)
    log.info(" Silver Layer successfully built.\n")


def build_gold_layer(con):
    """
    Build the Gold layer:
    Extract Star Schema Dimensional Models from DuckDB mart schema and save as Delta Tables.
    """
    log.info("--- [3/3] BUILDING GOLD LAYER (STAR SCHEMA DELTA MARTS) ---")
    GOLD_PATH.mkdir(parents=True, exist_ok=True)
    
    mart_tables = [
        # Dimensions (5 tables)
        ("dim_company", None),
        ("dim_date", None),
        ("dim_source", None),
        ("dim_profile", None),
        ("dim_financial_indicators", None),
        
        # Facts (Medium / Reference)
        ("fact_corporate_events", None),
        ("fact_dividends", None),
        ("fact_exchange_rate", None),
        ("fact_interest_rate", None),
        ("fact_global_macro", None),
        ("fact_vietnam_macro", None),
        ("fact_market_index", None),
        ("fact_financial_summary", None),
        ("bridge_news_ticker", None),
        ("fact_news", None),
        ("fact_documents", None),
        
        # Facts (Large Facts)
        ("fact_stock_price", None),
        ("fact_foreign_trading", None),
        ("fact_financial_reports", None)
    ]
    _export_tables_to_delta(con, schema="mart", layer="gold", tables=mart_tables)
    log.info(" Gold Layer successfully built.\n")

def run():
    start_time = time.time()
    log.info("=" * 65)
    log.info("     STARTING STOCK DATA LAKEHOUSE TRANSITION")
    log.info(f"     Root Storage: {LAKEHOUSE_ROOT}")
    log.info("=" * 65)
    
    con = duckdb.connect(str(WAREHOUSE_DB_PATH))
    con.execute("SET memory_limit='1GB'; SET threads=2; SET preserve_insertion_order=false;")
    if os.path.exists("/tmp"):
        con.execute("SET temp_directory='/tmp/duckdb_tmp';")
    
    # 1. Bronze
    build_bronze_layer()

    # 2. Silver → sync Silver lên MinIO ngay sau khi build xong
    build_silver_layer(con)
    try:
        from scripts.sync_lakehouse_to_minio import sync_silver
        log.info("--- [2b] ĐỒNG BỘ TẦNG SILVER LÊN MINIO S3 (1:1 Mirror) ---")
        sync_silver()
    except Exception as e:
        log.info(f"Bỏ qua sync Silver (MinIO offline hoặc chưa bật Docker): {e}")
    
    # 3. Gold → sync Gold lên MinIO ngay sau khi build xong
    build_gold_layer(con)
    try:
        from scripts.sync_lakehouse_to_minio import sync_gold
        log.info("--- [3b] ĐỒNG BỘ TẦNG GOLD LÊN MINIO S3 (1:1 Mirror) ---")
        sync_gold()
    except Exception as e:
        log.info(f"Bỏ qua sync Gold (MinIO offline hoặc chưa bật Docker): {e}")
    
    # 4. Mount Catalog Views in DuckDB
    log.info("--- [4/5] MOUNTING LAKEHOUSE CATALOG IN DUCKDB ---")
    mount_delta_views(con, alias_as_mart=False, alias_as_staging=False)
    log.info(" DuckDB views registered in 'lakehouse_silver' and 'lakehouse_gold'.")
    
    con.close()

    # 5. Tự động đồng bộ tầng Serving (Power BI Data) trực tiếp từ tầng Gold
    try:
        from scripts.dev_tools.export_all_mart_tables import export_all
        log.info("--- [5/5] ĐỒNG BỘ DỮ LIỆU TẦNG SERVING (POWER BI) TỪ DELTA GOLD ---")
        if export_all():
            log.info(" Đồng bộ 19 bảng tầng Serving (Power BI) thành công.")
    except Exception as e:
        log.warning(f"Lưu ý đồng bộ tầng Serving: {e}")

    total_time = time.time() - start_time
    log.info("=" * 65)
    log.info(f" TRANSITION COMPLETED SUCCESSFULLY in {total_time:.2f}s!")
    log.info("=" * 65)

if __name__ == "__main__":
    run()
