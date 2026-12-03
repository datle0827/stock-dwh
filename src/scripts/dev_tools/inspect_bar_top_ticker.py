import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

v = layout['sections'][0]['visualContainers'][8]
cfg = json.loads(v.get('config', '{}'))
print(f"Visual: {cfg.get('name')}")
print("Config:")
print(json.dumps(cfg, indent=2, ensure_ascii=False))
print("\nQuery:")
print(v.get('query'))
print("\nDataTransforms:")
print(v.get('dataTransforms'))
print("\nFilters:")
print(v.get('filters'))
