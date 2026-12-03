import duckdb

conn = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
tables = [t[0] for t in conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='mart' ORDER BY table_name").fetchall()]

for t in tables:
    cols = [col[0] for col in conn.execute(f"DESCRIBE mart.{t}").fetchall()]
    print(f"{t} ({len(cols)} cols):")
    print("   ", ", ".join(cols))
    print()

conn.close()
