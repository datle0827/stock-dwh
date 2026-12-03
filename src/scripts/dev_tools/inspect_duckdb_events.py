import duckdb

con = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
views = con.execute("SELECT view_name, sql FROM duckdb_views() WHERE view_name LIKE '%event%'").fetchall()
for v, s in views:
    print(f"View {v}:")
    print(s)

tables = con.execute("SELECT table_name, sql FROM duckdb_tables() WHERE table_name LIKE '%event%'").fetchall()
for t, s in tables:
    print(f"Table {t}:")
    print(s)
