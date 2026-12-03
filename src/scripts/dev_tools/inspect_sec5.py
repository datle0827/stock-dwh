import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

sec5 = layout['sections'][4]
print(f"=== {sec5.get('displayName')} ===")
for v in sec5['visualContainers']:
    cfg = json.loads(v.get('config', '{}'))
    name = cfg.get('name')
    sv = cfg.get('singleVisual', {})
    vtype = sv.get('visualType')
    proj = sv.get('projections', {})
    print(f"[{name}] ({vtype}) projections={proj}")
