import zipfile
import re

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    dm = z.read('DataModel').decode('latin-1', errors='ignore')

# find measures
measures = re.findall(r'(\b[\w\s\(\)/%]+)\s*=\s*(SUM|AVERAGE|COUNT|CALCULATE|DISTINCTCOUNT)', dm)
print("Found measures:", len(measures))
for m, f in measures[:20]:
    print(f"  {m.strip()} = {f}...")
