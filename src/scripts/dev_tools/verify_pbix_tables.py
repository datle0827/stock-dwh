import sys
import pbix_mcp.formats.model_reader as mr

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix_path = 'serving/powerbi/stock_Analytics_Dashboard.pbix'
r = mr.ModelReader(pbix_path)
tables = sorted(list(set(col['TableName'] for col in r.schema if not col['TableName'].startswith('LocalDateTable_'))))

print(f"Total user tables in DataModel ({len(tables)}):")
for t in tables:
    cols = [col['ColumnName'] for col in r.schema if col['TableName'] == t and not col['ColumnName'].startswith('RowNumber')]
    print(f"  - {t:28} ({len(cols)} columns)")

print(f"\nTotal relationships: {len(r.relationships)}")
for rel in r.relationships:
    print(f"  -> {rel.get('FromTable'):25} [{rel.get('FromColumn')}] ===> {rel.get('ToTable')} [{rel.get('ToColumn')}]")
