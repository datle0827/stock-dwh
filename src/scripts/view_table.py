# -*- coding: utf-8 -*-
"""
Quick CLI Table Viewer for Stock Data Lakehouse.
Usage:
    python scripts/view_table.py <table_name> [--layer gold|silver] [--limit 10]
Example:
    python scripts/view_table.py fact_stock_price
    python scripts/view_table.py stg_financial_report --layer silver --limit 5
    python scripts/view_table.py dim_company
"""
import sys
import argparse
from pathlib import Path
import duckdb

# Fix Windows console UTF-8 output
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent.parent
candidate_roots = [
    PROJECT_ROOT / "data" / "lakehouse",
    PROJECT_ROOT.parent / "data" / "lakehouse",
    Path("D:/Downloads/stock-dwh/data/lakehouse"),
]
LAKEHOUSE_ROOT = next((p for p in candidate_roots if p.exists()), candidate_roots[0])

def view_table(table_name: str, layer: str = None, limit: int = 10):
    con = duckdb.connect(":memory:")
    
    # Auto-detect layer if not specified
    if not layer:
        if (LAKEHOUSE_ROOT / "gold" / table_name).exists():
            layer = "gold"
        elif (LAKEHOUSE_ROOT / "silver" / table_name).exists():
            layer = "silver"
        else:
            print(f"[-] Khong tim thay bang '{table_name}' trong ca silver va gold.")
            print("Goi y cac bang:")
            gold_tables = [p.name for p in (LAKEHOUSE_ROOT / "gold").iterdir() if p.is_dir() and not p.name.startswith(".")]
            silver_tables = [p.name for p in (LAKEHOUSE_ROOT / "silver").iterdir() if p.is_dir() and not p.name.startswith(".")]
            print(f"  Gold ({len(gold_tables)}): {', '.join(gold_tables[:5])}...")
            print(f"  Silver ({len(silver_tables)}): {', '.join(silver_tables[:5])}...")
            return

    table_path = (LAKEHOUSE_ROOT / layer / table_name).as_posix()
    print("=" * 90)
    print(f" LAKEHOUSE TABLE VIEWER: [{layer.upper()}] {table_name}")
    print(f" Duong dan: {table_path}")
    print("=" * 90)
    
    # Total count & schema
    try:
        count_query = f"SELECT count(*) FROM delta_scan('{table_path}')"
        total_rows = con.execute(count_query).fetchone()[0]
        print(f" Tong so dong: {total_rows:,} dong")
    except Exception as e:
        print(f"[!] Loi doc delta_scan: {e}")
        return

    # Schema
    print("\n--- CAU TRUC COT (SCHEMA) ---")
    desc = con.execute(f"DESCRIBE SELECT * FROM delta_scan('{table_path}') LIMIT 1").df()
    print(desc[["column_name", "column_type"]].to_string(index=False))

    # Sample Data
    print(f"\n--- DU LIEU MAU ({limit} DONG DAU TIEN) ---")
    df = con.execute(f"SELECT * FROM delta_scan('{table_path}') LIMIT {limit}").df()
    # Format nicely
    import pandas as pd
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1000)
    print(df.to_string(index=False))
    print("=" * 90)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Xem du lieu bang Delta Lake dang bang")
    parser.add_argument("table", help="Ten bang (vi du: fact_stock_price, dim_company)")
    parser.add_argument("--layer", choices=["silver", "gold"], default=None, help="Tang (silver hoac gold)")
    parser.add_argument("--limit", type=int, default=10, help="So dong hien thi (mac dinh 10)")
    
    args = parser.parse_args()
    view_table(args.table, args.layer, args.limit)
