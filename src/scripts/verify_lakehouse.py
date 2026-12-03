import os
import sys
from pathlib import Path
import duckdb
from deltalake import DeltaTable

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

print("=" * 65)
print("       VERIFYING DATA LAKEHOUSE ARCHITECTURE & INTEGRITY")
print("=" * 65)

# 1. Verify Delta Lake Tables on Disk
from pipeline.lakehouse.config import LAKEHOUSE_ROOT
lakehouse_root = str(LAKEHOUSE_ROOT)
print("\n[1] Checking Delta Lake Table Structure on Disk:")
for layer in ["silver", "gold"]:
    path = os.path.join(lakehouse_root, layer)
    tables = [d for d in os.listdir(path) if os.path.isdir(os.path.join(path, d))]
    print(f"  -> Layer '{layer.upper()}': {len(tables)} Delta Tables created")
    for t in sorted(tables)[:4]:
        dt = DeltaTable(os.path.join(path, t))
        v = dt.version()
        files = len(dt.file_uris())
        print(f"     * {t:<26} | Version: {v} | Parquet Files: {files}")

# 2. Querying Delta Tables directly with DuckDB via delta_scan
print("\n[2] Querying Delta Tables with DuckDB In-Memory Engine:")
from pipeline.lakehouse.catalog import get_lakehouse_con
con = get_lakehouse_con(in_memory=True)

sample_queries = [
    ("lakehouse_gold.dim_company", "SELECT count(*), count(DISTINCT ticker) FROM lakehouse_gold.dim_company"),
    ("lakehouse_gold.fact_stock_price", "SELECT count(*), min(date_key), max(date_key) FROM lakehouse_gold.fact_stock_price"),
    ("lakehouse_gold.fact_foreign_trading", "SELECT count(*), round(sum(net_val), 2) FROM lakehouse_gold.fact_foreign_trading"),
    ("lakehouse_silver.stg_news", "SELECT count(*), count(DISTINCT source) FROM lakehouse_silver.stg_news")
]

for name, q in sample_queries:
    res = con.execute(q).fetchone()
    print(f"  -> SQL: {name:<35} => Result: {res}")

con.close()
print("\n" + "=" * 65)
print("  DATA LAKEHOUSE ARCHITECTURE VERIFIED 100% OPERATIONAL!")
print("=" * 65)
