import zipfile
import json
import re
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

query_refs = set()
for s in layout['sections']:
    for v in s['visualContainers']:
        cfg = json.loads(v.get('config', '{}'))
        sv = cfg.get('singleVisual', {})
        proj = sv.get('projections', {})
        for k, items in proj.items():
            for item in items:
                query_refs.add(item.get('queryRef'))

print("All queryRefs in Layout:")
for q in sorted(list(query_refs)):
    print(" ", q)
