import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

print(f"Sections count: {len(layout.get('sections', []))}")
for s_idx, sec in enumerate(layout.get('sections', [])):
    sname = sec.get('displayName')
    print(f"\n=== Section {s_idx+1}: {sname} ===")
    for v in sec.get('visualContainers', []):
        cfg = json.loads(v.get('config', '{}'))
        name = cfg.get('name', '')
        vtype = cfg.get('singleVisual', {}).get('visualType', '')
        x, y, w, h = v.get('x'), v.get('y'), v.get('width'), v.get('height')
        title = ""
        if 'title' in cfg.get('vcObjects', {}):
            try:
                title = cfg['vcObjects']['title'][0]['properties']['text']['expr']['Literal']['Value']
            except:
                pass
        print(f"  [{name}] ({vtype}) pos=({x}, {y}, {w}, {h}) title={title[:40]}")
