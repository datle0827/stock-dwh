import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

for s_idx, sec in enumerate(layout['sections']):
    print(f"\n==========================================")
    print(f"TRANG {s_idx+1}: {sec.get('displayName')}")
    print(f"==========================================")
    for v in sec.get('visualContainers', []):
        cfg = json.loads(v.get('config', '{}'))
        vtype = cfg.get('singleVisual', {}).get('visualType')
        name = cfg.get('name')
        
        # Check title
        title_text = ""
        vc_title = cfg.get('vcObjects', {}).get('title', [{}])[0].get('properties', {})
        if 'text' in vc_title:
            try:
                title_text = vc_title['text']['expr']['Literal']['Value']
            except:
                pass
        title_show = vc_title.get('show', {}).get('expr', {}).get('Literal', {}).get('Value', 'false')
        
        print(f"[{name}] ({vtype}) | show={title_show} | Title={title_text}")
