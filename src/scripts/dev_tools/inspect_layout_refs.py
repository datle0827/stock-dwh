import zipfile
import json
import re

with zipfile.ZipFile('serving/powerbi/stock_Analytics_Dashboard.pbix', 'r') as z:
    b = z.read('Report/Layout').decode('utf-16-le')

props = set(re.findall(r'\\?"Property\\?":\s*\\?"([^\\"]+)\\?"', b))
entities = set(re.findall(r'\\?"Entity\\?":\s*\\?"([^\\"]+)\\?"', b))

print("Entities (Tables) referenced:", sorted(entities))
print(f"\nProperties (Columns / Measures) count: {len(props)}")
for p in sorted(props):
    print(" -", p)
