import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

with zipfile.ZipFile('serving/powerbi/stock_Analytics_Dashboard.pbix', 'r') as z:
    b = z.read('Report/Layout')
    layout = json.loads(b.decode('utf-16-le'))

print(f"Total sections: {len(layout.get('sections', []))}")
for i, s in enumerate(layout.get('sections', [])):
    print(f"  Page {i+1}: {s.get('displayName')} ({len(s.get('visualContainers', []))} visuals)")
