import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

print(f"Total sections: {len(layout['sections'])}")

for s_idx, sec in enumerate(layout['sections']):
    sname = sec.get('displayName')
    print(f"\n==========================================")
    print(f"TRANG {s_idx+1}: {sname}")
    print(f"==========================================")
    for v in sec.get('visualContainers', []):
        cfg = json.loads(v.get('config', '{}'))
        name = cfg.get('name')
        vtype = cfg.get('singleVisual', {}).get('visualType')
        x, y, w, h = v.get('x'), v.get('y'), v.get('width'), v.get('height')
        proj = cfg.get('singleVisual', {}).get('projections', {})
        title = ""
        vc_t = cfg.get('vcObjects', {}).get('title', [{}])[0].get('properties', {})
        if 'text' in vc_t:
            try: title = vc_t['text']['expr']['Literal']['Value']
            except: pass
        if 'slicer' in name or 'col_div' in name:
            print(f"  [{name}] ({vtype}) pos=({x}, {y}, {w}, {h}) | title={title} | proj={proj}")
