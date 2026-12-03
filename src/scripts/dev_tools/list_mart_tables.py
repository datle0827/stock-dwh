import duckdb

con = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
tables = con.execute("""
    SELECT table_name, table_type 
    FROM information_schema.tables 
    WHERE table_schema = 'mart'
    ORDER BY table_name
""").df()

print("All tables/views in mart:")
print(tables)

for t in tables['table_name']:
    cnt = con.execute(f"SELECT count(*) FROM mart.{t}").fetchone()[0]
    cols = [c[0] for c in con.execute(f"DESCRIBE mart.{t}").fetchall()]
    print(f"\nTable/View: mart.{t} ({cnt:,} rows)")
    print(f"  Columns: {', '.join(cols[:10])}{'...' if len(cols) > 10 else ''}")
