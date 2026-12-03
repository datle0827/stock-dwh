import duckdb
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

con = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
df = con.execute("""
    SELECT code, disclosureDate, effectiveDate, actualDate, expiredDate, typeDesc, note, locale 
    FROM raw.raw_corporate_events 
    WHERE year(effectiveDate) > 2026
    ORDER BY effectiveDate DESC
    LIMIT 20
""").df()

print(f"Total rows with year(effectiveDate) > 2026: {con.execute('SELECT count(*) FROM raw.raw_corporate_events WHERE year(effectiveDate) > 2026').fetchone()[0]}")
print(df[['code', 'disclosureDate', 'effectiveDate', 'typeDesc', 'locale']])
