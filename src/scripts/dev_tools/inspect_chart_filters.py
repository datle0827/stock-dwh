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
        name = cfg.get('name', '')
        vtype = cfg.get('singleVisual', {}).get('visualType')
        f = v.get('filters', '[]')
        q = v.get('query', '{}')
        if 'top' in name or 'bar' in name or 'funnel' in vtype:
            print(f"  [{name}] ({vtype}): filters = {f[:120]}")
            # check query data reduction
            try:
                cmd = json.loads(q).get('Commands', [{}])[0].get('SemanticQueryDataShapeCommand', {})
                binding = cmd.get('Binding', {}).get('Primary', {})
                dr = binding.get('DataReduction', {})
                print(f"    DataReduction: {dr}")
            except Exception as e:
                print(f"    DataReduction error: {e}")
