import duckdb
from pathlib import Path

def test_ddl_runs():
    con = duckdb.connect(":memory:")
    sql_dir = Path(__file__).resolve().parent.parent / "sql"
    for f in sorted(sql_dir.glob("*.sql")):
        if f.name.startswith("postgres"):
            continue
        con.execute(f.read_text(encoding="utf-8"))
    tables = {r[0] for r in con.execute(
        "select table_name from information_schema.tables where table_schema='mart'").fetchall()}
    assert {"fact_stock_price", "fact_news", "dim_company"} <= tables
