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
        if vtype == 'slicer':
            q_str = v.get('query', '{}')
            try:
                q = json.loads(q_str)
                cmd = q['Commands'][0]['SemanticQueryDataShapeCommand']
                binding = cmd.get('Binding', {})
                inc_empty = binding.get('Primary', {}).get('IncludeEmptyGroups')
                print(f"  Slicer [{name}]: IncludeEmptyGroups={inc_empty}")
            except Exception as e:
                print(f"  Slicer [{name}]: Error reading query: {e}")
