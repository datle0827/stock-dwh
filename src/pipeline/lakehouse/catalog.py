# -*- coding: utf-8 -*-
"""
DuckDB Lakehouse Catalog Integration.
Allows DuckDB to query Delta Lake tables directly via SQL using native delta_scan().
"""
import glob
import os
import socket
import sys
import duckdb
from pipeline.lakehouse.config import SILVER_PATH, GOLD_PATH, WAREHOUSE_DB_PATH

def is_minio_online(endpoint=None, port=9000, timeout=0.3):
    """Kiểm tra nhanh kết nối tới cổng dịch vụ MinIO S3 (hỗ trợ cả container và host)."""
    candidates = []
    if endpoint:
        candidates.append((endpoint, port))
    
    env_ep = os.getenv("S3_ENDPOINT", "").replace("http://", "").replace("https://", "")
    if env_ep:
        if ":" in env_ep:
            h, p = env_ep.split(":", 1)
            candidates.append((h, int(p)))
        else:
            candidates.append((env_ep, 9000))

    # Ưu tiên kiểm tra IP số 127.0.0.1 trước để tránh Windows DNS getaddrinfo timeout (mất 2.7s)
    candidates.extend([("127.0.0.1", 9000), ("localhost", 9000)])
    if sys.platform != "win32":
        candidates.append(("minio", 9000))
    
    for host, p in candidates:
        try:
            with socket.create_connection((host, p), timeout=timeout):
                return True
        except Exception:
            pass
    return False

def configure_minio_s3(con, endpoint=None, access_key=None, secret_key=None):
    """Cấu hình DuckDB httpfs extension để truy vấn trực tiếp MinIO S3."""
    raw_ep = endpoint or os.getenv("S3_ENDPOINT")
    if not raw_ep:
        # Mặc định 127.0.0.1 trên Windows, minio trên Linux container để không tốn chi phí phân giải DNS
        raw_ep = "127.0.0.1:9000" if sys.platform == "win32" else "minio:9000"
            
    endpoint = raw_ep.replace("http://", "").replace("https://", "")
    access_key = access_key or os.getenv("AWS_ACCESS_KEY_ID", "minioadmin")
    secret_key = secret_key or os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin")
    try:
        con.execute("LOAD httpfs;")
    except Exception:
        try:
            con.execute("INSTALL httpfs; LOAD httpfs;")
        except Exception:
            return False

    try:
        con.execute(f"""
            CREATE SECRET IF NOT EXISTS s3_minio (
                TYPE S3,
                KEY_ID '{access_key}',
                SECRET '{secret_key}',
                ENDPOINT '{endpoint}',
                USE_SSL false,
                URL_STYLE 'path'
            );
        """)
    except Exception:
        pass

    try:
        con.execute(f"""
            SET s3_endpoint='{endpoint}';
            SET s3_access_key_id='{access_key}';
            SET s3_secret_access_key='{secret_key}';
            SET s3_use_ssl=false;
            SET s3_url_style='path';
        """)
        return True
    except Exception:
        return False

def init_duckdb_lakehouse(con=None):
    """
    Ensure DuckDB has httpfs & delta extensions loaded and creates lakehouse schemas.
    """
    if con is None:
        con = duckdb.connect()
    
    try:
        con.execute("LOAD httpfs;")
    except Exception:
        try:
            con.execute("INSTALL httpfs; LOAD httpfs;")
        except Exception:
            pass

    try:
        con.execute("LOAD delta;")
    except Exception:
        try:
            con.execute("INSTALL delta; LOAD delta;")
        except Exception:
            pass

    # Luôn cấu hình S3 secret để tránh fallback IMDS 169.254.169.254 nếu có query s3://
    try:
        configure_minio_s3(con)
    except Exception:
        pass

    con.execute("CREATE SCHEMA IF NOT EXISTS lakehouse_silver;")
    con.execute("CREATE SCHEMA IF NOT EXISTS lakehouse_gold;")
    return con

def mount_delta_views(con=None, alias_as_mart=False, alias_as_staging=False, prefer_minio=False, include_silver=True):
    """
    Automatically discover all Delta tables in Silver and Gold layers
    and register them as SQL views inside DuckDB.
    - Mặc định sử dụng đường dẫn tương đối (data/lakehouse/...) để đảm bảo truy vấn tức thì,
      không phụ thuộc mạng, tương thích 100% giữa host Windows và container Docker.
    - Không bao giờ ghi đè lên các bảng vật lý trong schema 'staging'.
    """
    con = init_duckdb_lakehouse(con)

    read_minio = prefer_minio or os.getenv("READ_FROM_MINIO", "0") == "1"
    minio_active = False
    if read_minio:
        if is_minio_online():
            minio_active = configure_minio_s3(con)

    s3_bucket = os.getenv("LAKEHOUSE_BUCKET", "stock-lakehouse")

    if alias_as_mart:
        con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    # 1. Mount Silver Delta Tables (into lakehouse_silver schema)
    if include_silver and os.path.exists(SILVER_PATH):
        silver_tables = [d for d in os.listdir(SILVER_PATH) if os.path.isdir(os.path.join(SILVER_PATH, d))]
        for tbl in silver_tables:
            log_dir = os.path.join(SILVER_PATH, tbl, "_delta_log")
            if os.path.exists(log_dir):
                local_path = (SILVER_PATH / tbl).as_posix()
                path_str = f"s3://{s3_bucket}/silver/{tbl}" if minio_active else local_path
                try:
                    con.execute(f"CREATE OR REPLACE VIEW lakehouse_silver.{tbl} AS SELECT * FROM delta_scan('{path_str}');")
                except Exception:
                    con.execute(f"CREATE OR REPLACE VIEW lakehouse_silver.{tbl} AS SELECT * FROM delta_scan('{local_path}');")

    # 2. Mount Gold Delta Tables (into lakehouse_gold schema)
    if os.path.exists(GOLD_PATH):
        gold_tables = [d for d in os.listdir(GOLD_PATH) if os.path.isdir(os.path.join(GOLD_PATH, d))]
        for tbl in gold_tables:
            log_dir = os.path.join(GOLD_PATH, tbl, "_delta_log")
            if os.path.exists(log_dir):
                local_path = (GOLD_PATH / tbl).as_posix()
                path_str = f"s3://{s3_bucket}/gold/{tbl}" if minio_active else local_path
                try:
                    con.execute(f"CREATE OR REPLACE VIEW lakehouse_gold.{tbl} AS SELECT * FROM delta_scan('{path_str}');")
                except Exception:
                    path_str = local_path
                    con.execute(f"CREATE OR REPLACE VIEW lakehouse_gold.{tbl} AS SELECT * FROM delta_scan('{path_str}');")

                if alias_as_mart:
                    try:
                        con.execute(f"DROP VIEW IF EXISTS mart.{tbl};")
                    except Exception:
                        pass
                    try:
                        con.execute(f"DROP TABLE IF EXISTS mart.{tbl};")
                    except Exception:
                        pass
                    con.execute(f"CREATE OR REPLACE VIEW mart.{tbl} AS SELECT * FROM delta_scan('{path_str}');")

    return con

def get_lakehouse_con(in_memory=True, read_only=True, prefer_minio=False, include_silver=True):
    """
    Factory function returning a DuckDB connection configured with Delta Lake views.
    Using in_memory=True allows concurrent readers with ZERO file locking.
    Set include_silver=False for Serving APIs that only require Mart/Gold tables for 2x faster mount.
    """
    if in_memory:
        con = duckdb.connect()
    else:
        con = duckdb.connect(str(WAREHOUSE_DB_PATH), read_only=read_only)
    return mount_delta_views(con, alias_as_mart=True, alias_as_staging=True, prefer_minio=prefer_minio, include_silver=include_silver)
