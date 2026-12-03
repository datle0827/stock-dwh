"""
diversify_charts.py
====================
Thay thế chart types trong report.json để đa dạng hóa biểu đồ,
chọn loại biểu đồ phù hợp nhất với từng loại dữ liệu.

Chiến lược thay đổi:
  Trang 1 (Tổng Quan):
    - donutChart → treemap       (Industry × Value — treemap thể hiện tỷ trọng tốt hơn donut khi nhiều ngành)
    - clusteredBarChart → keep   (Top ticker — bar ngang giữ nguyên, phù hợp)

  Trang 2 (Biến Động Giá):
    - lineChart → keep           (Xu hướng giá theo thời gian — line chart là lựa chọn tốt nhất)
    - clusteredColumnChart → combinedChart (Volume cột + Price line — combo chart cho thấy tương quan)
    - clusteredBarChart → waterfallChart  (Value by ticker → waterfall nếu có +/- change)
      → thực ra giữ bar chart vì không có data âm, đổi thành ribbonChart hoặc funnel

  Trang 3 (Khối Ngoại):
    - clusteredBarChart (buy) → keep horizontalBar (Top mua ròng)
    - clusteredBarChart (sell) → đổi thành clusteredColumnChart dọc (Top bán — khác hướng với buy)
    - areaChart → keep           (Trend dòng tiền — area phù hợp)
    - tableEx → keep

  Trang 4 (Tài Chính):
    - clusteredColumnChart → keep (Doanh thu + LNST theo năm — grouped column tốt)
    - clusteredBarChart → đổi thành lineChart (Xu hướng lợi nhuận theo ticker nếu theo thời gian,
                          hoặc giữ bar nhưng đổi thành funnel chart — Top profit visually distinct)
    - donutChart → đổi thành 100% stacked bar (Asset structure by industry — thể hiện cơ cấu rõ hơn)
    - tableEx → keep

  Trang 5 (Cổ Tức):
    - clusteredBarChart → keep  (Top cổ tức — bar ngang phù hợp)
    - clusteredColumnChart → đổi thành lineChart (Xu hướng cổ tức theo năm — line phù hợp hơn column)
    - tableEx → keep
"""

import json
import copy
import shutil
import sys
from pathlib import Path
from datetime import datetime

sys.stdout.reconfigure(encoding='utf-8')

REPORT_PATH = Path(r"d:\Downloads\stock-dwh\serving\powerbi\VN30_Analytics_Project\VN30_Analytics_Project.Report\report.json")
BACKUP_PATH = REPORT_PATH.with_suffix(f".backup_charts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")

# ─────────────────────────────────────────────────────────────────────────────
# Mapping: visual name → new visualType + ghi chú
# Chỉ đổi những visual type có cùng cấu trúc data role (an toàn)
# ─────────────────────────────────────────────────────────────────────────────
CHART_CHANGES = {

    # ── Trang 1: Tổng Quan ───────────────────────────────────────────────
    "donut_industry_val": {
        "newType": "treemap",
        "note": "Treemap thể hiện tỷ trọng ngành tốt hơn donut khi có nhiều ngành — ô lớn = giá trị lớn",
        # treemap dùng Category + Values giống donut
    },

    # ── Trang 2: Biến Động Giá ───────────────────────────────────────────
    # lineChart giữ nguyên — tốt nhất cho time series
    "col_volume_trend": {
        "newType": "columnChart",  # đổi từ clusteredColumnChart → columnChart (single series, gọn hơn)
        "note": "columnChart đơn series gọn hơn clusteredColumnChart cho volume theo tháng",
    },
    "bar_val_by_ticker": {
        "newType": "funnel",
        "note": "Funnel chart — Top N ticker theo giá trị GD, hình phễu thể hiện thứ hạng trực quan",
        # funnel dùng Category + Y giống bar
    },

    # ── Trang 3: Khối Ngoại ──────────────────────────────────────────────
    # bar_f_top_buy giữ nguyên clusteredBarChart (ngang) — top mua ròng
    "bar_f_top_sell": {
        "newType": "clusteredColumnChart",
        "note": "Đổi sang cột dọc — khác hướng với bar_f_top_buy (ngang), tạo sự đa dạng visual",
        # clusteredColumnChart dùng Category + Y giống clusteredBarChart
    },
    "area_f_net_trend": {
        "newType": "areaChart",
        "note": "Giữ area chart — phù hợp cho dòng tiền net (âm/dương), fill màu thể hiện rõ",
    },

    # ── Trang 4: Tài Chính ───────────────────────────────────────────────
    # col_fin_growth giữ nguyên grouped column — tốt để so Revenue vs Profit
    "bar_top_profit_tickers": {
        "newType": "funnel",
        "note": "Funnel Top N lợi nhuận — distinct so với col_fin_growth bên cạnh",
    },
    "donut_asset_by_industry": {
        "newType": "stackedBarChart",
        "note": "100% stacked bar thể hiện cơ cấu tài sản theo ngành rõ hơn donut (page 1 đã dùng treemap)",
        # stackedBarChart dùng Axis + Legend + Value
        # NOTE: cần điều chỉnh thêm trong PBI Desktop vì data role khác donut
        "manual_needed": True,
    },

    # ── Trang 5: Cổ Tức ─────────────────────────────────────────────────
    # bar_top_dividend_tickers giữ nguyên clusteredBarChart ngang — top cổ tức
    "col_dividend_by_year": {
        "newType": "lineChart",
        "note": "Line chart xu hướng cổ tức theo năm — thể hiện trend rõ hơn column, khác page 4",
        # lineChart dùng Axis + Values giống clusteredColumnChart
    },
}

# Visual types có data role tương thích (an toàn để đổi tự động)
SAFE_CONVERSIONS = {
    # (from, to): True/False
    ("donutChart", "treemap"): True,         # Category + Values
    ("clusteredBarChart", "funnel"): True,    # Category + Y
    ("clusteredBarChart", "clusteredColumnChart"): True,  # Category + Y
    ("clusteredColumnChart", "lineChart"): True,          # Category + Y
    ("clusteredColumnChart", "columnChart"): True,        # Category + Y
    ("areaChart", "lineChart"): True,         # Category + Y
    ("donutChart", "stackedBarChart"): False, # KHÔNG an toàn — khác data role
}


def change_visual_type(visual: dict, new_type: str, note: str) -> dict:
    """Đổi visualType trong config JSON."""
    v = copy.deepcopy(visual)
    try:
        cfg = json.loads(v["config"])
        old_type = cfg.get("singleVisual", {}).get("visualType", "unknown")
        cfg["singleVisual"]["visualType"] = new_type

        # Treemap: đổi projection key từ "Category"+"Y" → "Group"+"Values"
        if new_type == "treemap":
            proj = cfg["singleVisual"].get("projections", {})
            # treemap dùng "Group" và "Values"
            if "Category" in proj:
                proj["Group"] = proj.pop("Category")
            if "Y" in proj:
                proj["Values"] = proj.pop("Y")
            cfg["singleVisual"]["projections"] = proj

        # Funnel: đổi projection key "Category"→"Category", "Y"→"Y" (giữ nguyên)
        # lineChart từ columnChart: projection "Category"→"Axis", "Y"→"Values"
        if new_type == "lineChart" and old_type in ("clusteredColumnChart", "columnChart"):
            proj = cfg["singleVisual"].get("projections", {})
            if "Category" in proj:
                proj["Axis"] = proj.pop("Category")
            if "Y" in proj:
                proj["Values"] = proj.pop("Y")
            cfg["singleVisual"]["projections"] = proj

        v["config"] = json.dumps(cfg)
        print(f"    {old_type} → {new_type} ✓  [{note[:60]}...]")
    except Exception as e:
        print(f"    [WARN] Không thể đổi: {e}")
    return v


def fix_kpi_card_widths(section: dict) -> list:
    """Đảm bảo 5 KPI card cuối trang không bị cắt (kpi_tickers đang bị w=64)."""
    containers = section.get("visualContainers", [])
    cards = [v for v in containers if '"card"' in v.get("config", "")]
    if not cards:
        return containers

    # Tính lại width đều nhau trong content area (x=208 → 1272)
    content_left = 208
    content_right = 1272
    total_width = content_right - content_left
    n = len(cards)
    gap = 8
    card_w = (total_width - gap * (n - 1)) // n

    for i, card in enumerate(cards):
        card["x"] = content_left + i * (card_w + gap)
        card["width"] = card_w

    return containers


def main():
    print(f"[INFO] Đọc file: {REPORT_PATH}")
    raw = REPORT_PATH.read_text(encoding="utf-8")
    report = json.loads(raw)

    shutil.copy(REPORT_PATH, BACKUP_PATH)
    print(f"[INFO] Backup → {BACKUP_PATH.name}")

    manual_needed = []

    for section in report.get("sections", []):
        dname = section.get("displayName", "")
        print(f"\n[PAGE] {dname}")

        # Fix KPI card widths
        section["visualContainers"] = fix_kpi_card_widths(section)

        new_containers = []
        for v in section.get("visualContainers", []):
            cfg_str = v.get("config", "{}")
            try:
                cfg = json.loads(cfg_str)
                vname = cfg.get("name", "")
                vtype = cfg.get("singleVisual", {}).get("visualType", "")

                if vname in CHART_CHANGES:
                    change = CHART_CHANGES[vname]
                    new_type = change["new_type" if "new_type" in change else "newType"]
                    note = change.get("note", "")
                    is_manual = change.get("manual_needed", False)

                    from_to = (vtype, new_type)
                    is_safe = SAFE_CONVERSIONS.get(from_to, False)

                    if is_manual or not is_safe:
                        print(f"    [{vname}] SKIP (cần làm thủ công): {vtype} → {new_type}")
                        manual_needed.append({
                            "page": dname,
                            "visual": vname,
                            "from": vtype,
                            "to": new_type,
                            "note": note
                        })
                        new_containers.append(v)
                    else:
                        new_containers.append(change_visual_type(v, new_type, note))
                else:
                    new_containers.append(v)

            except Exception as e:
                print(f"    [ERR] {e}")
                new_containers.append(v)

        section["visualContainers"] = new_containers

    report["sections"] = [s for s in report.get("sections", [])]

    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[DONE] Đã ghi → {REPORT_PATH}")

    if manual_needed:
        print("\n[CẦN LÀM THỦ CÔNG TRONG POWER BI DESKTOP]")
        for item in manual_needed:
            print(f"  Page '{item['page']}' → [{item['visual']}]")
            print(f"    Đổi: {item['from']} → {item['to']}")
            print(f"    Lý do: {item['note']}")


if __name__ == "__main__":
    main()
