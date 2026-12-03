import duckdb

db_path = 'data/warehouse/vn30.duckdb'
con = duckdb.connect(db_path, read_only=False)

print("1. Updating mart.fact_corporate_events in DuckDB...")
con.execute("""
    CREATE OR REPLACE TABLE mart.fact_corporate_events AS
    SELECT DISTINCT
        code AS ticker,
        CAST(CASE 
            WHEN year(effectiveDate) > 2026 THEN COALESCE(disclosureDate, effectiveDate)
            ELSE COALESCE(effectiveDate, disclosureDate)
        END AS DATE) AS event_date,
        typeDesc AS event_type,
        COALESCE(NULLIF(TRIM(note), ''), 'Thông tin sự kiện') AS event_desc,
        COALESCE(dividend, 0.0) AS dividend,
        COALESCE(ratio, 0.0) AS ratio,
        'VNDirect' AS source
    FROM raw.raw_corporate_events
    WHERE locale = 'VN'
      AND typeDesc IS NOT NULL
      AND (effectiveDate IS NOT NULL OR disclosureDate IS NOT NULL)
    ORDER BY event_date DESC, code;
""")

cnt = con.execute("SELECT count(*) FROM mart.fact_corporate_events").fetchone()[0]
max_dt = con.execute("SELECT max(event_date) FROM mart.fact_corporate_events").fetchone()[0]
min_dt = con.execute("SELECT min(event_date) FROM mart.fact_corporate_events").fetchone()[0]
print(f"Updated mart.fact_corporate_events: {cnt:,} rows, min_date={min_dt}, max_date={max_dt}")

# Check English types
types = con.execute("SELECT DISTINCT event_type FROM mart.fact_corporate_events").fetchall()
print(f"Total event types: {len(types)}")
for t in types[:10]:
    print(" -", t[0])

con.close()
