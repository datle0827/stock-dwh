import sys, duckdb
sys.stdout.reconfigure(encoding='utf-8')
con = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
df = con.execute("SELECT * FROM mart.fact_corporate_events WHERE ticker='FPT' AND year(event_date)>=2026").df()
print(df)
con.close()
