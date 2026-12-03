import duckdb
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

con = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
print("=== Locale distribution in raw_corporate_events ===")
print(con.execute("SELECT locale, count(*) FROM raw.raw_corporate_events GROUP BY locale").df())

print("\n=== Sample rows with Year >= 2030 in raw_corporate_events ===")
print(con.execute("""
    SELECT code, disclosureDate, effectiveDate, actualDate, expiredDate, typeDesc, note, locale 
    FROM raw.raw_corporate_events 
    WHERE strftime(disclosureDate, '%Y') >= '2030' 
       OR strftime(effectiveDate, '%Y') >= '2030'
       OR strftime(actualDate, '%Y') >= '2030'
    LIMIT 10
""").df())
