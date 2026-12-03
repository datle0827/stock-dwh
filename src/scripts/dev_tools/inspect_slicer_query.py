import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

v = layout['sections'][0]['visualContainers']
for item in v:
    cfg = json.loads(item.get('config', '{}'))
    if 'slicer_hierarchy' in cfg.get('name', ''):
        print("=== Slicer Hierarchy ===")
        print("Query:")
        print(item.get('query'))
        print("Config:")
        print(json.dumps(cfg, indent=2, ensure_ascii=False))
