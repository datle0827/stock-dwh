import duckdb
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

con = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
row = con.execute("""
    SELECT * 
    FROM raw.raw_corporate_events 
    WHERE code='FPT' AND (
        year(disclosureDate) = 2036 
        OR year(effectiveDate) = 2036 
        OR year(actualDate) = 2036 
        OR year(expiredDate) = 2036
        OR year(registerStartDate) = 2036
        OR year(tradingStartDate) = 2036
    ) 
    LIMIT 1
""").fetchone()

cols = [c[0] for c in con.execute("DESCRIBE raw.raw_corporate_events").fetchall()]
for c, v in zip(cols, row):
    print(f"  {c}: {v}")
