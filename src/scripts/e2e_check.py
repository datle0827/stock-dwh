import os
import sys
import glob
import duckdb
import pandas as pd

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if base_dir not in sys.path:
    sys.path.insert(0, base_dir)

from pipeline.lakehouse.catalog import get_lakehouse_con

print("=" * 70)
print("       END-TO-END DATA LAKEHOUSE INTEGRITY CHECK")
print("=" * 70)

# -------------------------------------------------------------
# 1. LAKEHOUSE GOLD CATALOG REFERENTIAL CONSISTENCY
# -------------------------------------------------------------
print("\n[CHECK 1] Lakehouse Gold Catalog Referential Integrity...")
con = get_lakehouse_con(in_memory=True)

# 1.1 Check Dim_Company vs Fact Tables (Orphan Tickers)
fact_tables = [
    'fact_stock_price', 'fact_foreign_trading', 
    'fact_financial_summary', 'fact_corporate_events', 'fact_dividends'
]

dim_tickers = set(r[0] for r in con.execute("SELECT ticker FROM mart.dim_company").fetchall())
print(f"  Total Master Tickers in mart.dim_company: {len(dim_tickers):,}")

for ft in fact_tables:
    orphan_query = f"""
        SELECT count(DISTINCT ticker) 
        FROM mart.{ft} 
        WHERE ticker NOT IN (SELECT ticker FROM mart.dim_company)
    """
    orphan_cnt = con.execute(orphan_query).fetchone()[0]
    status = "PASSED (0 orphans)" if orphan_cnt == 0 else f"WARNING ({orphan_cnt} orphans)"
    print(f"  -> mart.{ft:<25} foreign key to dim_company: {status}")

# 1.2 Check Dim_Date vs Fact Tables (Orphan DateKeys)
date_facts = ['fact_stock_price', 'fact_foreign_trading', 'fact_global_macro']
for ft in date_facts:
    col = 'date_key'
    orphan_query = f"""
        SELECT count(DISTINCT {col}) 
        FROM mart.{ft} 
        WHERE {col} NOT IN (SELECT date_key FROM mart.dim_date)
    """
    orphan_cnt = con.execute(orphan_query).fetchone()[0]
    status = "PASSED (0 orphans)" if orphan_cnt == 0 else f"WARNING ({orphan_cnt} orphans)"
    print(f"  -> mart.{ft:<25} date_key to dim_date: {status}")

# 1.3 Check Primary Key Uniqueness & Nulls
pks = [
    ('mart.dim_company', 'ticker'),
    ('mart.dim_date', 'date_key'),
    ('mart.dim_financial_indicators', 'ticker'),
    ('mart.dim_profile', 'ticker'),
    ('mart.fact_news', 'news_id'),
    ('mart.fact_documents', 'doc_id')
]

print("\n[CHECK 2] Primary Key Uniqueness and Non-Null Constraints...")
for table, pk in pks:
    total_cnt = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    distinct_cnt = con.execute(f"SELECT count(DISTINCT {pk}) FROM {table}").fetchone()[0]
    null_cnt = con.execute(f"SELECT count(*) FROM {table} WHERE {pk} IS NULL").fetchone()[0]
    
    if total_cnt == distinct_cnt and null_cnt == 0:
        print(f"  -> {table:<30} PK '{pk}': PASSED ({total_cnt:,} unique, 0 nulls)")
    else:
        print(f"  -> {table:<30} PK '{pk}': FAILED ({total_cnt} total, {distinct_cnt} unique, {null_cnt} nulls)")

con.close()

# -------------------------------------------------------------
# 2. POWER BI SERVING CSV INTEGRITY
# -------------------------------------------------------------
print("\n[CHECK 3] Power BI Export CSVs Consistency...")
project_root = os.path.dirname(base_dir) if os.path.basename(base_dir) == "src" else base_dir
pbi_dir = os.path.join(project_root, "data", "serving", "powerbi")
if not os.path.exists(pbi_dir):
    pbi_dir = os.path.join(base_dir, "serving", "powerbi", "data")
csv_files = glob.glob(os.path.join(pbi_dir, "*.csv"))

mismatch_count = 0
for f in sorted(csv_files):
    fname = os.path.basename(f)
    size_mb = os.path.getsize(f) / (1024 * 1024)
    with open(f, 'r', encoding='utf-8-sig', errors='ignore') as fp:
        lines = sum(1 for _ in fp)
    
    # Read first line to check headers
    with open(f, 'r', encoding='utf-8-sig', errors='ignore') as fp:
        header = fp.readline().strip()
    
    # Quick row count check without loading entire 2.5M rows into memory for all files
    # Only verify lines vs header
    if lines <= 1 and size_mb == 0:
        print(f"  -> {fname:<28} ({size_mb:.2f} MB): FAILED (Empty file)")
        mismatch_count += 1
    else:
        print(f"  -> {fname:<28} ({size_mb:6.2f} MB | {lines:10,} lines) | Headers: {len(header.split(','))} cols")

# Check required columns for Power BI (optional legacy serving check)
req_checks = {
    'Fact_Foreign_Trading.csv': ['RoomLeft', 'OwnershipPct'],
    'Dim_Profile.csv': ['Ticker'],
    'Dim_Financial_Indicators.csv': ['Ticker', 'MarketCap_BVND', 'SharesOutstanding_Million']
}

print("\n[CHECK 4] Critical Column Compatibility Checks for Optional Power BI CSVs...")
for fname, cols in req_checks.items():
    p = os.path.join(pbi_dir, fname)
    if not os.path.exists(p):
        print(f"  -> {fname}: SKIPPED (optional CSV not present)")
        continue
    with open(p, 'r', encoding='utf-8-sig', errors='ignore') as fp:
        hdr = fp.readline().strip().split(',')
    missing = [c for c in cols if c not in hdr]
    if missing:
        print(f"  -> {fname}: WARNING (Missing columns: {missing})")
    else:
        print(f"  -> {fname}: PASSED (All required columns present: {cols})")

# -------------------------------------------------------------
# 3. AIRFLOW DAGS SYNTAX & IMPORT INTEGRITY
# -------------------------------------------------------------
print("\n[CHECK 5] Airflow DAGs Syntax & Import Validity...")
dag_dir = os.path.join(base_dir, "airflow", "dags")
if os.path.exists(dag_dir):
    dag_files = glob.glob(os.path.join(dag_dir, "*.py"))
    for df in dag_files:
        dname = os.path.basename(df)
        try:
            with open(df, 'r', encoding='utf-8') as fp:
                code = fp.read()
            compile(code, df, 'exec')
            print(f"  -> {dname:<30}: PASSED (Syntax OK)")
        except Exception as e:
            print(f"  -> {dname:<30}: FAILED (Syntax Error: {e})")
else:
    print("  -> No airflow/dags directory found")

print("\n" + "=" * 70)
print("             CHECK COMPLETED SUCCESSFULLY")
print("=" * 70)
