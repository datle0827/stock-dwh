import json

bim_path = 'serving/powerbi/Stock_DWH_Mart_Model/Stock_DWH_Mart_Model.SemanticModel/model.bim'
with open(bim_path, 'r', encoding='utf-8') as f:
    bim = json.load(f)

print(f"Total tables: {len(bim['model']['tables'])}")
for t in bim['model']['tables']:
    m_count = len(t.get('measures', []))
    print(f"  - {t['name']:28}: {len(t['columns']):2} columns, {m_count} measures")

print(f"\nTotal relationships: {len(bim['model']['relationships'])}")
for r in bim['model']['relationships']:
    print(f"  -> {r['fromTable']:25} [{r['fromColumn']}] ==> {r['toTable']} [{r['toColumn']}]")
