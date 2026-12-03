import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

with open(r'd:\Downloads\stock-dwh\serving\powerbi\VN30_Analytics_Project\VN30_Analytics_Project.SemanticModel\model.bim', 'r', encoding='utf-8') as f:
    bim = json.load(f)

for table in bim['model']['tables']:
    tname = table['name']
    measures = table.get('measures', [])
    if measures:
        print(f"\n=== Table {tname} ({len(measures)} measures) ===")
        for m in measures:
            print(f"  {m.get('name')}: {m.get('expression')}")
