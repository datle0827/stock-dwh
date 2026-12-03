import duckdb
import os
import time
import logging
from pipeline.config import ROOT, path

log = logging.getLogger("db")

def connect(in_memory: bool = False, read_only: bool = False, max_retries: int = 20, retry_delay: float = 1.0) -> duckdb.DuckDBPyConnection:
    if in_memory:
        return duckdb.connect()
    p = path("warehouse")
    p.parent.mkdir(parents=True, exist_ok=True)
    
    for attempt in range(max_retries):
        try:
            return duckdb.connect(str(p), read_only=read_only)
        except duckdb.IOException as e:
            err_msg = str(e)
            is_locked = any(s in err_msg for s in ["Could not set lock", "Conflicting lock", "used by another process", "Permission denied"])
            if is_locked and attempt < max_retries - 1:
                log.warning(f"DuckDB lock conflict on {p.name} ({err_msg}). Retrying in {retry_delay}s (Attempt {attempt+1}/{max_retries})...")
                time.sleep(retry_delay)
                continue
            raise

def connect_lakehouse(in_memory: bool = True) -> duckdb.DuckDBPyConnection:
    """Return a DuckDB connection configured with Delta Lake catalog views."""
    from pipeline.lakehouse.catalog import get_lakehouse_con
    return get_lakehouse_con(in_memory=in_memory)

def init_schema(con=None):
    con = con or connect()
    for f in sorted((ROOT / "sql").glob("*.sql")):
        con.execute(f.read_text(encoding="utf-8"))
    return con

def safe_drop(con, full_name: str):
    """Safely drops a table or view regardless of whether it's a VIEW or a TABLE in DuckDB."""
    try:
        con.execute(f"DROP VIEW IF EXISTS {full_name} CASCADE;")
    except Exception:
        pass
    try:
        con.execute(f"DROP TABLE IF EXISTS {full_name} CASCADE;")
    except Exception:
        pass



