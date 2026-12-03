import duckdb
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

con = duckdb.connect('data/warehouse/vn30.duckdb', read_only=True)
# check FPT row with 2036 in raw_corporate_events
df = con.execute("""
    SELECT code, disclosureDate, effectiveDate, actualDate, expiredDate, registerStartDate, tradingStartDate, typeDesc, note, locale 
    FROM raw.raw_corporate_events 
    WHERE code = 'FPT' AND (
       strftime(disclosureDate, '%Y') = '2036' 
       OR strftime(effectiveDate, '%Y') = '2036'
       OR strftime(actualDate, '%Y') = '2036'
       OR strftime(expiredDate, '%Y') = '2036'
       OR strftime(tradingStartDate, '%Y') = '2036'
    )
""").df()
print("FPT rows in raw with 2036:")
print(df)
