import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

for s_idx, sec in enumerate(layout['sections']):
    print(f"\n=== Section {s_idx+1}: {sec.get('displayName')} ===")
    for v in sec.get('visualContainers', []):
        cfg = json.loads(v.get('config', '{}'))
        vtype = cfg.get('singleVisual', {}).get('visualType')
        name = cfg.get('name')
        if vtype == 'card':
            x, y, w, h = v.get('x'), v.get('y'), v.get('width'), v.get('height')
            print(f"  [{name}] x={x}, y={y}, w={w}, h={h}")
