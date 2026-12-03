import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

for s_idx, sec in enumerate(layout['sections']):
    print(f"=== Section {s_idx+1}: {sec.get('displayName')} ===")
    for v in sec.get('visualContainers', []):
        cfg = json.loads(v.get('config', '{}'))
        vtype = cfg.get('singleVisual', {}).get('visualType')
        name = cfg.get('name')
        if vtype == 'card':
            title_vc = cfg.get('vcObjects', {}).get('title', [{}])[0].get('properties', {})
            cat_label = cfg.get('singleVisual', {}).get('objects', {}).get('categoryLabels', [{}])[0].get('properties', {})
            labels = cfg.get('singleVisual', {}).get('objects', {}).get('labels', [{}])[0].get('properties', {})
            proj = cfg.get('singleVisual', {}).get('projections', {})
            print(f"  Card [{name}]:")
            print(f"    projections: {proj}")
            print(f"    title in vcObjects: {title_vc}")
            print(f"    categoryLabels: {cat_label}")
            print(f"    labels: {labels}")
