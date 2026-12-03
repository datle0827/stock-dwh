import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

sec1 = layout['sections'][0]
for v in sec1['visualContainers']:
    if 'slicer_hierarchy' in v.get('config', ''):
        print("Config:", v.get('config'))
        print("DataTransforms:", v.get('dataTransforms'))
        print("Filters:", v.get('filters'))
