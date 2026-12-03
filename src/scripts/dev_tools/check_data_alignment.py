"""
check_data_alignment.py
========================
Kiểm tra xem data CSV trong Power BI có khớp với mart layer trong DuckDB không.
So sánh:
  - Số dòng
  - Cột schema
  - Phạm vi giá trị (min/max date, ticker count, v.v.)
  - Phát hiện data drift / missing data
"""
import duckdb
import csv
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

DB_PATH  = Path(r"d:\Downloads\stock-dwh\data\warehouse\vn30.duckdb")
CSV_DIR  = Path(r"d:\Downloads\stock-dwh\src\serving\powerbi\data")

con = duckdb.connect(str(DB_PATH), read_only=True)

# ─────────────────────────────────────────────────────────────────────────────
# 1. Xem tất cả tables trong DuckDB
# ─────────────────────────────────────────────────────────────────────────────
print("=" * 60)
print("1. DANH SÁCH TABLES TRONG DUCKDB")
print("=" * 60)

schemas = con.execute("SELECT DISTINCT table_schema FROM information_schema.tables ORDER BY 1").fetchall()
for (schema,) in schemas:
    if schema in ("information_schema", "pg_catalog"):
        continue
    tables = con.execute(f"""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = '{schema}'
        ORDER BY table_name
    """).fetchall()
    print(f"\n  Schema [{schema}]:")
    for (tbl,) in tables:
        try:
            cnt = con.execute(f"SELECT COUNT(*) FROM {schema}.{tbl}").fetchone()[0]
            print(f"    {tbl:45s} {cnt:>12,} rows")
        except Exception as e:
            print(f"    {tbl:45s} [ERR: {e}]")

# ─────────────────────────────────────────────────────────────────────────────
# 2. Xem CSV files trong Power BI data folder
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("2. CSV FILES TRONG POWER BI DATA/")
print("=" * 60)

csv_info = {}
for csv_file in sorted(CSV_DIR.glob("*.csv")):
    with open(csv_file, encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        rows = sum(1 for _ in reader)
    csv_info[csv_file.stem] = {"cols": header, "rows": rows}
    print(f"  {csv_file.name:45s} {rows:>10,} rows  | cols: {len(header)}")

# ─────────────────────────────────────────────────────────────────────────────
# 3. Map CSV ↔ DuckDB mart table và so sánh chi tiết
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("3. SO SÁNH CHI TIẾT CSV vs MART LAYER")
print("=" * 60)

# Mapping CSV name → DuckDB mart table
MAPPING = {
    "Dim_Company":              ("mart", "dim_company"),
    "Dim_Date":                 ("mart", "dim_date"),
    "Dim_Financial_Indicators": ("mart", "dim_financial_indicators"),
    "Fact_Stock_Price":         ("mart", "fact_stock_price"),
    "Fact_Foreign_Trading":     ("mart", "fact_foreign_trading"),
    "Fact_Financial_Summary":   ("mart", "fact_financial_summary"),
    "Fact_Dividends":           ("mart", "fact_dividends"),
    "Fact_Corporate_Events":    ("mart", "fact_corporate_events"),
    "Fact_Global_Macro":        ("mart", "fact_global_macro"),
    "Fact_Vietnam_Macro":       ("mart", "fact_vietnam_macro"),
}

for csv_name, (schema, tbl) in MAPPING.items():
    csv_rows = csv_info.get(csv_name, {}).get("rows", "N/A")
    csv_cols = csv_info.get(csv_name, {}).get("cols", [])

    print(f"\n  [{csv_name}]")
    print(f"    CSV  rows: {csv_rows:>10,}" if isinstance(csv_rows, int) else f"    CSV  rows: {csv_rows}")

    # Check if table exists in DuckDB
    try:
        db_rows = con.execute(f"SELECT COUNT(*) FROM {schema}.{tbl}").fetchone()[0]
        print(f"    DB   rows: {db_rows:>10,}")

        # Row diff
        if isinstance(csv_rows, int):
            diff = db_rows - csv_rows
            status = "✅ KHỚP" if diff == 0 else f"⚠️  LỆCH {diff:+,} rows"
            print(f"    Diff:      {status}")

        # Column comparison
        try:
            db_cols_raw = con.execute(f"""
                SELECT column_name FROM information_schema.columns
                WHERE table_schema = '{schema}' AND table_name = '{tbl}'
                ORDER BY ordinal_position
            """).fetchall()
            db_cols = [r[0] for r in db_cols_raw]

            csv_set = set(c.lower() for c in csv_cols)
            db_set  = set(c.lower() for c in db_cols)
            in_csv_not_db = csv_set - db_set
            in_db_not_csv = db_set - csv_set

            if in_csv_not_db:
                print(f"    ❌ Cols trong CSV nhưng KHÔNG có trong DB: {in_csv_not_db}")
            if in_db_not_csv:
                print(f"    ⚠️  Cols trong DB nhưng KHÔNG export sang CSV: {in_db_not_csv}")
            if not in_csv_not_db and not in_db_not_csv:
                print(f"    ✅ Columns khớp hoàn toàn ({len(csv_cols)} cols)")
        except Exception as e:
            print(f"    [WARN] Không lấy được columns DB: {e}")

    except Exception as e:
        print(f"    ❌ Bảng {schema}.{tbl} KHÔNG TỒN TẠI trong DuckDB: {e}")

# ─────────────────────────────────────────────────────────────────────────────
# 4. Kiểm tra phạm vi dữ liệu (date range, ticker count)
# ─────────────────────────────────────────────────────────────────────────────
print("\n" + "=" * 60)
print("4. KIỂM TRA PHẠM VI DỮ LIỆU")
print("=" * 60)

checks = [
    ("Fact_Stock_Price", "mart", "fact_stock_price",
     "SELECT MIN(date), MAX(date), COUNT(DISTINCT ticker) FROM mart.fact_stock_price",
     "SELECT MIN(Date), MAX(Date), COUNT(DISTINCT Ticker) FROM read_csv_auto('{csv}')"),

    ("Fact_Foreign_Trading", "mart", "fact_foreign_trading",
     "SELECT MIN(date), MAX(date), COUNT(DISTINCT ticker) FROM mart.fact_foreign_trading",
     "SELECT MIN(Date), MAX(Date), COUNT(DISTINCT Ticker) FROM read_csv_auto('{csv}')"),

    ("Dim_Company", "mart", "dim_company",
     "SELECT COUNT(*), COUNT(DISTINCT exchange) FROM mart.dim_company",
     "SELECT COUNT(*), COUNT(DISTINCT Exchange) FROM read_csv_auto('{csv}')"),

    ("Fact_Financial_Summary", "mart", "fact_financial_summary",
     "SELECT MIN(year), MAX(year), COUNT(DISTINCT ticker) FROM mart.fact_financial_summary",
     "SELECT MIN(Year), MAX(Year), COUNT(DISTINCT Ticker) FROM read_csv_auto('{csv}')"),
]

for csv_name, schema, tbl, db_sql, csv_sql_tpl in checks:
    csv_path = str(CSV_DIR / f"{csv_name}.csv").replace("\\", "/")
    csv_sql = csv_sql_tpl.replace("{csv}", csv_path)
    print(f"\n  [{csv_name}]")
    try:
        db_res = con.execute(db_sql).fetchone()
        print(f"    DB  → {db_res}")
    except Exception as e:
        print(f"    DB  → ERR: {e}")
    try:
        csv_res = con.execute(csv_sql).fetchone()
        print(f"    CSV → {csv_res}")
    except Exception as e:
        print(f"    CSV → ERR: {e}")

con.close()
print("\n" + "=" * 60)
print("DONE")
print("=" * 60)
