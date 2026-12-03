# -*- coding: utf-8 -*-
"""
Interactive Lakehouse Data Catalog Explorer.
Generates an overview of Bronze, Silver, and Gold Delta tables with schemas, row counts, and sample queries.
"""
import os
import sys
import duckdb
from deltalake import DeltaTable

import sys
from pathlib import Path

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.lakehouse.config import LAKEHOUSE_ROOT
lakehouse_root = str(LAKEHOUSE_ROOT)
from pipeline.lakehouse.catalog import get_lakehouse_con
con = get_lakehouse_con(in_memory=True)

html_rows = []

print("=" * 75)
print("             STOCK DATA LAKEHOUSE - COMPREHENSIVE DATA CATALOG")
print("=" * 75)

for layer in ["silver", "gold"]:
    schema_name = f"lakehouse_{layer}"
    layer_path = os.path.join(lakehouse_root, layer)
    tables = sorted([d for d in os.listdir(layer_path) if os.path.isdir(os.path.join(layer_path, d))])
    
    print(f"\n📂 LAYER: {layer.upper()} ({len(tables)} Delta Tables)")
    print("-" * 75)
    print(f"{'Table Name':<30} | {'Rows':<12} | {'Cols':<6} | {'Version':<8} | {'Parquet Files'}")
    print("-" * 75)
    
    for tbl in tables:
        tbl_path = os.path.join(layer_path, tbl)
        try:
            dt = DeltaTable(tbl_path)
            version = dt.version()
            files_cnt = len(dt.file_uris())
            
            # Query row count via DuckDB view
            row_cnt = con.execute(f"SELECT count(*) FROM {schema_name}.{tbl}").fetchone()[0]
            cols = con.execute(f"PRAGMA table_info('{schema_name}.{tbl}')").fetchall()
            col_cnt = len(cols)
            
            col_list_str = ", ".join([f"{c[1]} ({c[2]})" for c in cols[:6]])
            if len(cols) > 6:
                col_list_str += f", ... (+{len(cols)-6} cols)"
                
            print(f"{tbl:<30} | {row_cnt:<12,} | {col_cnt:<6} | v{version:<7} | {files_cnt} file(s)")
            
            # Collect for HTML
            html_rows.append({
                "layer": layer.upper(),
                "table": tbl,
                "rows": f"{row_cnt:,}",
                "cols_count": col_cnt,
                "version": f"v{version}",
                "files": files_cnt,
                "columns": cols
            })
        except Exception as e:
            print(f"{tbl:<30} | ERROR: {e}")

# Generate Interactive HTML Catalog
html_content = f"""<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <title>Stock Data Lakehouse Catalog</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; background: #0f172a; color: #f8fafc; margin: 0; padding: 24px; }}
        h1 {{ color: #38bdf8; font-size: 26px; border-bottom: 2px solid #334155; padding-bottom: 12px; }}
        .badge {{ display: inline-block; padding: 4px 10px; border-radius: 6px; font-size: 12px; font-weight: 600; text-transform: uppercase; }}
        .badge-silver {{ background: #475569; color: #f1f5f9; }}
        .badge-gold {{ background: #eab308; color: #000; }}
        .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(420px, 1fr)); gap: 16px; margin-top: 20px; }}
        .card {{ background: #1e293b; border: 1px solid #334155; border-radius: 10px; padding: 18px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.2); }}
        .card h3 {{ margin: 0 0 10px 0; color: #f8fafc; display: flex; justify-content: space-between; align-items: center; font-size: 17px; }}
        .meta {{ font-size: 13px; color: #94a3b8; margin-bottom: 12px; }}
        .meta span {{ margin-right: 14px; font-weight: 500; color: #cbd5e1; }}
        .columns {{ max-height: 140px; overflow-y: auto; background: #0f172a; padding: 10px; border-radius: 6px; font-family: Consolas, monospace; font-size: 12px; }}
        .col-item {{ display: flex; justify-content: space-between; padding: 3px 0; border-bottom: 1px solid #1e293b; }}
        .col-name {{ color: #38bdf8; }}
        .col-type {{ color: #a855f7; }}
        .filter-bar {{ margin: 20px 0; display: flex; gap: 12px; }}
        .search-input {{ padding: 10px 14px; background: #1e293b; border: 1px solid #334155; border-radius: 6px; color: #fff; width: 320px; font-size: 14px; }}
    </style>
</head>
<body>
    <h1>🏛️ Stock Data Lakehouse - Interactive Data Catalog</h1>
    <p style="color: #94a3b8;">Tổng quan 3 tầng Medallion (Bronze, Silver, Gold), chuẩn bảng Delta Lake với ACID Transactions & Time Travel.</p>
    
    <div class="filter-bar">
        <input type="text" id="searchInput" class="search-input" placeholder="Tìm kiếm bảng hoặc cột..." onkeyup="filterCards()">
    </div>

    <div class="grid" id="cardGrid">
"""

for r in html_rows:
    badge_cls = "badge-silver" if r["layer"] == "SILVER" else "badge-gold"
    col_items = "".join([f'<div class="col-item"><span class="col-name">{c[1]}</span><span class="col-type">{c[2]}</span></div>' for c in r["columns"]])
    html_content += f"""
        <div class="card" data-name="{r['table'].lower()}" data-cols="{','.join([c[1].lower() for c in r['columns']])}">
            <h3>
                <span>{r['table']}</span>
                <span class="badge {badge_cls}">{r['layer']}</span>
            </h3>
            <div class="meta">
                <span>📊 {r['rows']} dòng</span>
                <span>📋 {r['cols_count']} cột</span>
                <span>🏷️ {r['version']}</span>
                <span>📦 {r['files']} file Parquet</span>
            </div>
            <div class="columns">
                {col_items}
            </div>
        </div>
    """

html_content += """
    </div>
    <script>
        function filterCards() {
            let input = document.getElementById('searchInput').value.toLowerCase();
            let cards = document.getElementsByClassName('card');
            for (let card of cards) {
                let name = card.getAttribute('data-name');
                let cols = card.getAttribute('data-cols');
                if (name.includes(input) || cols.includes(input)) {
                    card.style.display = "";
                } else {
                    card.style.display = "none";
                }
            }
        }
    </script>
</body>
</html>
"""

html_path = str(PROJECT_ROOT / "serving" / "lakehouse_catalog.html")
with open(html_path, "w", encoding="utf-8") as f:
    f.write(html_content)

print(f"\n✅ Đã tạo giao diện Catalog trực quan tại: {os.path.abspath(html_path)}")
con.close()
