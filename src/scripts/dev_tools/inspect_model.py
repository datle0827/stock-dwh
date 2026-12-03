import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

with open(r'd:\Downloads\stock-dwh\serving\powerbi\VN30_Analytics_Project\VN30_Analytics_Project.SemanticModel\model.bim', 'r', encoding='utf-8') as f:
    bim = json.load(f)

for table in bim['model']['tables']:
    if table['name'] == 'Fact_Corporate_Events':
        print('=== Fact_Corporate_Events columns ===')
        for col in table.get('columns', []):
            print(f"  {col.get('name')} ({col.get('dataType')})")
        print('=== Fact_Corporate_Events measures ===')
        for m in table.get('measures', []):
            print(f"  {m.get('name')}: {m.get('expression')}")
