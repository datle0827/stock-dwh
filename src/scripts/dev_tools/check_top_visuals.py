import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

top_visuals = [
    'bar_top_ticker_val',
    'bar_val_by_ticker',
    'bar_f_top_buy',
    'bar_f_top_sell',
    'bar_top_profit_tickers',
    'bar_top_dividend_tickers'
]

for s in layout['sections']:
    for v in s['visualContainers']:
        cfg = json.loads(v.get('config', '{}'))
        name = cfg.get('name')
        if name in top_visuals:
            print(f"\n=== Visual: {name} ===")
            q_str = v.get('query', '{}')
            try:
                q = json.loads(q_str)
                cmd = q['Commands'][0]['SemanticQueryDataShapeCommand']
                print("  OrderBy:", cmd['Query'].get('OrderBy'))
                print("  Binding:", cmd.get('Binding'))
            except Exception as e:
                print(f"  Error reading query: {e}")
