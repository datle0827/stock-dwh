import zipfile
import json
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

pbix = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
with zipfile.ZipFile(pbix, 'r') as z:
    layout = json.loads(z.read('Report/Layout').decode('utf-16-le'))

print(f"Total pages: {len(layout.get('sections', []))}")
all_passed = True

for s_idx, sec in enumerate(layout.get('sections', [])):
    sname = sec.get('displayName')
    print(f"\n==========================================")
    print(f"TRANG {s_idx+1}: {sname}")
    print(f"==========================================")
    
    # Check page background
    cfg_s = json.loads(sec.get('config', '{}'))
    bg_color = cfg_s.get('objects', {}).get('background', [{}])[0].get('properties', {}).get('color', {}).get('solid', {}).get('color')
    print(f"Canvas Background: {bg_color}")
    if bg_color != '#F1F5F9':
        print(f"  [FAIL] Expected canvas background #F1F5F9, got {bg_color}")
        all_passed = False
        
    containers = sec.get('visualContainers', [])
    print(f"Visual containers count: {len(containers)}")
    
    for v in containers:
        cfg = json.loads(v.get('config', '{}'))
        name = cfg.get('name')
        sv = cfg.get('singleVisual', {})
        vtype = sv.get('visualType')
        x, y, w, h = v.get('x'), v.get('y'), v.get('width'), v.get('height')
        
        # Check borders for normal visuals
        if not (vtype == 'textbox' and 'header_' in name):
            vc = cfg.get('vcObjects', {})
            border_c = vc.get('visualBorder', [{}])[0].get('properties', {}).get('color', {}).get('solid', {}).get('color')
            shadow = vc.get('dropShadow', [{}])[0].get('properties', {}).get('show', {}).get('expr', {}).get('Literal', {}).get('Value')
            if border_c != '#334155' or shadow != 'true':
                print(f"  [WARN] Border/Shadow issue on {name}: border={border_c}, shadow={shadow}")
                
        # Specific checks
        if 'slicer_hierarchy' in name:
            proj = sv.get('projections', {}).get('Values', [])
            refs = [p.get('queryRef') for p in proj]
            print(f"  ✓ Slicer Phân Cấp ({name}) pos=({x}, {y}, {w}, {h}) levels={refs}")
            if refs != ['Dim_Company.Exchange', 'Dim_Company.Industry', 'Dim_Company.Ticker']:
                print(f"    [FAIL] Hierarchy refs mismatch: {refs}")
                all_passed = False
                
        if name in ['donut_industry_val', 'bar_val_by_ticker', 'bar_f_top_sell', 'bar_top_profit_tickers', 'donut_asset_by_industry', 'col_dividend_by_year']:
            print(f"  ✓ Transformed Visual [{name}]: visualType = {vtype}")
            
        if name == 'tbl_corporate_events':
            q = json.loads(v.get('query', '{}'))
            binding = q.get('Commands', [{}])[0].get('SemanticQueryDataShapeCommand', {}).get('Binding', {})
            subtotal = binding.get('Primary', {}).get('Groupings', [{}])[0].get('Subtotal')
            order_by = q.get('Commands', [{}])[0].get('SemanticQueryDataShapeCommand', {}).get('Query', {}).get('OrderBy', [{}])[0]
            col = order_by.get('Expression', {}).get('Column', {}).get('Property')
            dir_val = order_by.get('Direction')
            print(f"  ✓ Table Corporate Events: Subtotal={subtotal}, OrderBy={col} (Direction={dir_val})")
            if subtotal != 0 or col != 'EventDate' or dir_val != 2:
                print(f"    [FAIL] tbl_corporate_events query fix issue!")
                all_passed = False

print("\n" + "="*50)
if all_passed:
    print("ALL VERIFICATION CHECKS PASSED PERFECTLY! 🎉")
else:
    print("SOME CHECKS FAILED - REVIEW LOGS!")
print("="*50)
