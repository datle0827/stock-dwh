import duckdb
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

con = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
query = """
    SELECT 
        code AS ticker,
        CASE 
            WHEN year(effectiveDate) > 2026 THEN COALESCE(disclosureDate, effectiveDate)
            ELSE COALESCE(effectiveDate, disclosureDate)
        END AS event_date,
        typeDesc AS event_type,
        note AS event_desc,
        COALESCE(dividend, 0.0) AS dividend,
        COALESCE(ratio, 0.0) AS ratio,
        'VNDirect' AS source
    FROM raw.raw_corporate_events
    WHERE locale = 'VN'
      AND typeDesc IS NOT NULL
      AND (effectiveDate IS NOT NULL OR disclosureDate IS NOT NULL)
"""
df = con.execute(query).df()
print(f"Cleaned Vietnamese events count: {len(df):,}")
print("Top 10 newest events:")
print(df.sort_values('event_date', ascending=False).head(10)[['ticker', 'event_date', 'event_type', 'event_desc']])

print("\nYear distribution:")
df['Year'] = df['event_date'].astype(str).str[:4]
print(df['Year'].value_counts().sort_index(ascending=False).head(15))
