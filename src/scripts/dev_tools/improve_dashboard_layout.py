"""
improve_dashboard_layout.py
============================
Tự động cải thiện layout Power BI dashboard (report.json) theo các yêu cầu:
  1. Thêm HEADER TITLE cho mỗi trang
  2. Thêm NAVIGATION MENU (5 buttons điều hướng) ở cột trái
  3. Đổi slicer LIST dài → DROPDOWN (Ticker, Industry, EventType, Year)
  4. Giữ nguyên slicer ngắn (Is_VN30, Exchange) → dạng tile/button
  5. Tổ chức lại vị trí slicer vào panel trái gọn gàng (theo lưới 8pt)
  6. Dịch toàn bộ content area sang phải để nhường chỗ nav panel

Layout mới (1280x720):
  ┌────────────────────────────────────────────────────────────────┐
  │  HEADER (full width, h=48)                                     │ y=0
  ├──────────┬─────────────────────────────────────────────────────┤
  │  NAV     │  KPI Row (4-5 cards)                                │ y=48
  │  PANEL   ├─────────────────────────────────────────────────────┤
  │  w=200   │  TẦNG 2: Charts chính                               │ y=168
  │          ├─────────────────────────────────────────────────────┤
  │  Slicer  │  TẦNG 3: Detail / Table                            │ y=448
  │  stacked │                                                     │
  └──────────┴─────────────────────────────────────────────────────┘
"""

import json
import copy
import shutil
import sys
from pathlib import Path
from datetime import datetime

# Fix encoding for Windows console
sys.stdout.reconfigure(encoding='utf-8')

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
REPORT_PATH = Path(r"d:\Downloads\stock-dwh\serving\powerbi\VN30_Analytics_Project\VN30_Analytics_Project.Report\report.json")
BACKUP_PATH = REPORT_PATH.with_suffix(f".backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")

# Màu chủ đạo
COLOR_PRIMARY   = "#1E3A5F"   # Navy – header, nav active
COLOR_SECONDARY = "#2E5F8F"   # Xanh vừa – nav hover
COLOR_ACCENT    = "#00A36C"   # Xanh lá – positive
COLOR_DANGER    = "#C8102E"   # Đỏ – negative
COLOR_BG        = "#F4F6F9"   # Nền trang
COLOR_CARD_BG   = "#FFFFFF"   # Nền card
COLOR_BORDER    = "#D9E1EC"   # Viền

# Layout constants (bội số 8)
NAV_W       = 200   # Chiều rộng nav panel
HEADER_H    = 48    # Chiều cao header
KPI_H       = 112   # Chiều cao hàng KPI cards
GAP         = 8     # Khoảng cách giữa các visual
CONTENT_X   = NAV_W + GAP           # 208 – x bắt đầu content area
CONTENT_W   = 1280 - CONTENT_X - GAP  # ~1064px chiều rộng content
KPI_Y       = HEADER_H + GAP        # 56
CHART1_Y    = KPI_Y + KPI_H + GAP   # 176
CHART1_H    = 256                    # Chiều cao tầng 2
CHART2_Y    = CHART1_Y + CHART1_H + GAP  # 440
CHART2_H    = 720 - CHART2_Y - GAP  # ~272px tầng 3

# Tiêu đề mỗi trang
PAGE_TITLES = {
    "ReportSection1": "📊  TỔNG QUAN THỊ TRƯỜNG — HOSE & HNX",
    "ReportSection2": "📈  BIẾN ĐỘNG GIÁ & THANH KHOẢN",
    "ReportSection3": "💹  DÒNG TIỀN KHỐI NGOẠI",
    "ReportSection4": "🏦  PHÂN TÍCH TÀI CHÍNH & ĐỊNH GIÁ",
    "ReportSection5": "🎯  CỔ TỨC & SỰ KIỆN DOANH NGHIỆP",
}

# Nhãn nav buttons
NAV_BUTTONS = [
    ("ReportSection1", "Tổng Quan"),
    ("ReportSection2", "Biến Động Giá"),
    ("ReportSection3", "Khối Ngoại"),
    ("ReportSection4", "Tài Chính"),
    ("ReportSection5", "Cổ Tức & Sự Kiện"),
]

# Slicer nào dùng DROPDOWN (danh sách dài)
DROPDOWN_SLICERS = {"Ticker", "Industry", "Year", "EventType", "MonthYear"}
# Slicer nào dùng TILE (danh sách ngắn, visual dạng button)
TILE_SLICERS = {"Is_VN30", "Exchange", "Index_Basket"}


# ─────────────────────────────────────────────
# HELPERS — Tạo visual JSON từ template
# ─────────────────────────────────────────────

def make_header_visual(title: str, section_name: str) -> dict:
    """Tạo text box tiêu đề header full-width."""
    config = {
        "name": f"header_{section_name}",
        "singleVisual": {
            "visualType": "textbox",
            "objects": {
                "general": [{
                    "properties": {
                        "paragraphs": [{
                            "textRuns": [{
                                "value": title,
                                "textStyle": {
                                    "fontWeight": "bold",
                                    "fontSize": "16pt",
                                    "color": {"solid": {"color": "#FFFFFF"}}
                                }
                            }],
                            "horizontalTextAlignment": "Left"
                        }],
                        "background": {"solid": {"color": COLOR_PRIMARY}},
                        "padding": {"left": 16, "right": 16, "top": 8, "bottom": 8}
                    }
                }]
            }
        }
    }
    return {
        "x": 0, "y": 0, "z": -2000,
        "width": 1280, "height": HEADER_H,
        "tabOrder": 100,
        "config": json.dumps(config),
        "query": "{}",
        "dataTransforms": "{}",
        "filters": "[]"
    }


def make_nav_background(section_name: str) -> dict:
    """Tạo rectangle nền cho nav panel."""
    config = {
        "name": f"nav_bg_{section_name}",
        "singleVisual": {
            "visualType": "shape",
            "objects": {
                "line": [{"properties": {"lineColor": {"solid": {"color": COLOR_PRIMARY}}, "weight": {"numeric": 0}}}],
                "fill": [{"properties": {"fillColor": {"solid": {"color": COLOR_PRIMARY}}}}]
            }
        }
    }
    return {
        "x": 0, "y": HEADER_H, "z": -1000,
        "width": NAV_W, "height": 720 - HEADER_H,
        "tabOrder": 200,
        "config": json.dumps(config),
        "query": "{}",
        "dataTransforms": "{}",
        "filters": "[]"
    }


def make_nav_button(label: str, target_section: str, btn_index: int, is_active: bool, section_name: str) -> dict:
    """Tạo navigation button."""
    btn_y = HEADER_H + GAP + btn_index * 48
    active_fill = COLOR_SECONDARY if is_active else COLOR_PRIMARY
    config = {
        "name": f"nav_btn_{btn_index}_{section_name}",
        "singleVisual": {
            "visualType": "actionButton",
            "objects": {
                "text": [{"properties": {
                    "text": {"expr": {"Literal": {"Value": f"'{label}'"}}},
                    "fontColor": {"solid": {"color": "#FFFFFF"}},
                    "fontSize": {"numeric": 11},
                    "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI'"}}},
                    "bold": {"expr": {"Literal": {"Value": str(is_active).upper()}}},
                    "horizontalAlignment": {"expr": {"Literal": {"Value": "'Left'"}}}
                }}],
                "fill": [{"properties": {
                    "fillColor": {"solid": {"color": active_fill}},
                    "transparency": {"numeric": 0}
                }}],
                "outline": [{"properties": {
                    "color": {"solid": {"color": "#FFFFFF"}},
                    "weight": {"numeric": 0}
                }}]
            }
        },
        "vcObjects": {
            "action": [{
                "properties": {
                    "enable": {"expr": {"Literal": {"Value": "true"}}},
                    "type": {"expr": {"Literal": {"Value": "'PageNavigation'"}}},
                    "destinationPage": {"expr": {"Literal": {"Value": f"'{target_section}'"}}}
                }
            }]
        }
    }
    return {
        "x": 0, "y": btn_y, "z": 0,
        "width": NAV_W, "height": 40,
        "tabOrder": 1000 + btn_index * 100,
        "config": json.dumps(config),
        "query": "{}",
        "dataTransforms": "{}",
        "filters": "[]"
    }


def convert_slicer_to_dropdown(visual: dict, field_name: str) -> dict:
    """Đổi slicer sang kiểu dropdown."""
    v = copy.deepcopy(visual)
    try:
        cfg = json.loads(v["config"])
        sv = cfg.get("singleVisual", {})
        # Thêm objects để set style = dropdown
        if "objects" not in sv:
            sv["objects"] = {}
        sv["objects"]["data"] = [{"properties": {
            "mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}
        }}]
        # Thêm header text
        sv["objects"]["header"] = [{"properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "fontColor": {"solid": {"color": "#FFFFFF"}},
            "background": {"solid": {"color": COLOR_SECONDARY}},
            "outline": {"expr": {"Literal": {"Value": "'None'"}}}
        }}]
        cfg["singleVisual"] = sv
        v["config"] = json.dumps(cfg)
    except Exception as e:
        print(f"  [WARN] Cannot convert slicer {field_name} to dropdown: {e}")
    return v


def convert_slicer_to_tile(visual: dict, field_name: str) -> dict:
    """Đổi slicer sang kiểu tile/button (cho list ngắn)."""
    v = copy.deepcopy(visual)
    try:
        cfg = json.loads(v["config"])
        sv = cfg.get("singleVisual", {})
        if "objects" not in sv:
            sv["objects"] = {}
        sv["objects"]["data"] = [{"properties": {
            "mode": {"expr": {"Literal": {"Value": "'Tile'"}}}
        }}]
        sv["objects"]["header"] = [{"properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "fontColor": {"solid": {"color": "#FFFFFF"}},
            "background": {"solid": {"color": COLOR_SECONDARY}},
        }}]
        cfg["singleVisual"] = sv
        v["config"] = json.dumps(cfg)
    except Exception as e:
        print(f"  [WARN] Cannot convert slicer {field_name} to tile: {e}")
    return v


def add_visual_border(visual: dict) -> dict:
    """Thêm border + background cho visual."""
    v = copy.deepcopy(visual)
    try:
        cfg = json.loads(v["config"])
        sv = cfg.get("singleVisual", {})
        vtype = sv.get("visualType", "")
        if vtype in ("slicer", "actionButton", "shape", "textbox"):
            v["config"] = json.dumps(cfg)
            return v
        # Thêm vcObjects border
        if "vcObjects" not in cfg:
            cfg["vcObjects"] = {}
        cfg["vcObjects"]["border"] = [{"properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "color": {"solid": {"color": COLOR_BORDER}},
            "radius": {"numeric": 4}
        }}]
        cfg["vcObjects"]["background"] = [{"properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "color": {"solid": {"color": COLOR_CARD_BG}},
            "transparency": {"numeric": 0}
        }}]
        cfg["vcObjects"]["dropShadow"] = [{"properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "color": {"solid": {"color": "#00000020"}},
            "position": {"expr": {"Literal": {"Value": "'Outer'"}}},
            "preset": {"expr": {"Literal": {"Value": "'BottomRight'"}}}
        }}]
        v["config"] = json.dumps(cfg)
    except Exception as e:
        print(f"  [WARN] Cannot add border: {e}")
    return v


def reposition_content_visuals(section: dict) -> list:
    """
    Dịch chuyển tất cả visual không phải slicer sang phải
    và sắp xếp slicers vào cột nav dọc từ trên xuống.
    """
    containers = section.get("visualContainers", [])
    slicers = [v for v in containers if '"slicer"' in v.get("config", "")]
    non_slicers = [v for v in containers if '"slicer"' not in v.get("config", "")]

    # ── Reposition non-slicers ──────────────────────────────────────────
    repositioned_content = []
    if non_slicers:
        old_x_min = min(v["x"] for v in non_slicers)
        shift_x = CONTENT_X - old_x_min if old_x_min < CONTENT_X else 0
        old_y_min = min(v["y"] for v in non_slicers)
        shift_y = (HEADER_H + GAP) - old_y_min if old_y_min < HEADER_H + GAP else 0
        for v in non_slicers:
            nv = copy.deepcopy(v)
            nv["x"] = nv["x"] + shift_x
            nv["y"] = nv["y"] + shift_y
            # Clamp width không vượt quá màn hình
            if nv["x"] + nv["width"] > 1272:
                nv["width"] = 1272 - nv["x"]
            repositioned_content.append(nv)

    # ── Reposition slicers vào cột trái (dưới nav buttons) ─────────────
    slicer_y = HEADER_H + len(NAV_BUTTONS) * 48 + GAP * 2

    repositioned_slicers = []
    for slicer in slicers:
        s = copy.deepcopy(slicer)
        field = ""
        try:
            field = json.loads(s.get("dataTransforms", "{}")).get("selects", [{}])[0].get("displayName", "")
        except Exception:
            pass

        s["x"] = GAP
        s["y"] = slicer_y
        s["width"] = NAV_W - GAP * 2  # 184px

        if field in DROPDOWN_SLICERS:
            s["height"] = 56
            s = convert_slicer_to_dropdown(s, field)
        else:
            s["height"] = 72
            s = convert_slicer_to_tile(s, field)

        slicer_y += s["height"] + GAP
        repositioned_slicers.append(s)

    return repositioned_content + repositioned_slicers


# ─────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────

def main():
    print(f"[INFO] Đọc file: {REPORT_PATH}")
    raw = REPORT_PATH.read_text(encoding="utf-8")
    report = json.loads(raw)

    # Backup
    shutil.copy(REPORT_PATH, BACKUP_PATH)
    print(f"[INFO] Backup → {BACKUP_PATH.name}")

    new_sections = []
    for section in report.get("sections", []):
        sname = section.get("name", "")
        dname = section.get("displayName", "")
        print(f"\n[PAGE] {dname}")

        # 1. Reposition content + slicers
        new_containers = reposition_content_visuals(section)

        # 2. Add border cho non-slicer visuals
        new_containers = [
            add_visual_border(v) if '"slicer"' not in v.get("config", "") else v
            for v in new_containers
        ]

        # 3. Thêm header title
        title = PAGE_TITLES.get(sname, dname)
        header_v = make_header_visual(title, sname)
        new_containers.append(header_v)
        print(f"  ✓ Header: {title}")

        # 4. Thêm nav background
        nav_bg = make_nav_background(sname)
        new_containers.append(nav_bg)

        # 5. Thêm nav buttons
        for i, (target_sec, label) in enumerate(NAV_BUTTONS):
            is_active = (target_sec == sname)
            btn = make_nav_button(label, target_sec, i, is_active, sname)
            new_containers.append(btn)
        print(f"  ✓ Navigation: {len(NAV_BUTTONS)} buttons")

        # 6. Đếm slicer đã xử lý
        slicer_count = sum(1 for v in new_containers if '"slicer"' in v.get("config", ""))
        print(f"  ✓ Slicers tổ chức lại: {slicer_count} (dropdown + tile)")

        section["visualContainers"] = new_containers
        new_sections.append(section)
        print(f"  ✓ Tổng visuals: {len(new_containers)}")

    report["sections"] = new_sections

    # Ghi file
    REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[DONE] Đã ghi → {REPORT_PATH}")
    print(f"[NOTE] Mở Power BI Desktop, File → Open → chọn file .pbip để xem kết quả")
    print(f"[NOTE] Nếu muốn rollback: copy {BACKUP_PATH.name} → report.json")


if __name__ == "__main__":
    main()
