"""
apply_clean_improvements.py
===========================
Chuyển đổi giao diện stock_Analytics_Dashboard.pbix chuẩn xác:
  1. Đa dạng hóa biểu đồ:
     - donut_industry_val -> treemap (cập nhật đồng bộ config + dataTransforms Group/Values)
     - bar_f_top_sell -> clusteredColumnChart (cột dọc, tạo tương phản với Top Mua cột ngang)
     - col_dividend_by_year -> areaChart (dòng tiền cổ tức theo năm dạng diện tích/xu hướng)
  2. Đổi các slicer dài (Ticker, Industry, EventType, Indicator) sang DROPDOWN:
     - Đặt mode = 'Dropdown'
     - Điều chỉnh chiều cao gọn gàng (h = 55px)
  3. Bật viền đồng bộ cho tất cả biểu đồ (border 1px, bo góc 4px, màu #CBD5E1)
  4. Giữ nguyên 100% measure tiếng Việt thực tế của DataModel để không bị lỗi trường dữ liệu!
  5. Đóng gói lại file stock_Analytics_Dashboard.pbix (xóa SecurityBindings cũ để Power BI tự tái tạo)
"""

import zipfile
import json
import re
import os
import shutil
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

PBIX_PATH = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix"
OUTPUT_PBIX = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard_Updated.pbix"
TEMP_PBIX = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix.tmp"

# Danh sách slicer cần đổi sang Dropdown
DROPDOWN_SLICERS = {
    "slicer_ticker", "slicer_industry", "slicer_price_ticker",
    "slicer_f_ticker", "slicer_fin_ind", "slicer_ev_ticker",
    "slicer_ev_type", "slicer_macro_ind"
}

def transform_layout(layout: dict) -> dict:
    for s_idx, sec in enumerate(layout.get("sections", [])):
        print(f"\nProcessing Section {s_idx+1}: {sec.get('displayName')}")
        
        # Sắp xếp lại vị trí slicer sau khi thu gọn chiều cao
        slicer_current_y = 245.0  # bắt đầu bên dưới nav_menu_panel
        
        for v in sec.get("visualContainers", []):
            cfg_str = v.get("config", "{}")
            try:
                cfg = json.loads(cfg_str)
            except Exception:
                continue
                
            name = cfg.get("name", "")
            sv = cfg.get("singleVisual", {})
            vtype = sv.get("visualType", "")
            
            # --- 1. Đa dạng hóa: donut_industry_val -> treemap ---
            if name == "donut_industry_val" and vtype == "donutChart":
                print("  -> Chuyển donut_industry_val sang treemap")
                sv["visualType"] = "treemap"
                proj = sv.get("projections", {})
                if "Category" in proj:
                    proj["Group"] = proj.pop("Category")
                if "Y" in proj:
                    proj["Values"] = proj.pop("Y")
                sv["projections"] = proj
                
                # Cập nhật dataTransforms
                dt_str = v.get("dataTransforms", "")
                if dt_str:
                    try:
                        dt = json.loads(dt_str)
                        if "projectionOrdering" in dt:
                            po = dt["projectionOrdering"]
                            if "Category" in po: po["Group"] = po.pop("Category")
                            if "Y" in po: po["Values"] = po.pop("Y")
                        if "projectionActiveItems" in dt:
                            pai = dt["projectionActiveItems"]
                            if "Category" in pai: pai["Group"] = pai.pop("Category")
                        for el in dt.get("visualElements", []):
                            for dr in el.get("DataRoles", []):
                                if dr.get("Name") == "Category": dr["Name"] = "Group"
                                elif dr.get("Name") == "Y": dr["Name"] = "Values"
                        for sel in dt.get("selects", []):
                            roles = sel.get("roles", {})
                            if "Category" in roles:
                                roles["Group"] = roles.pop("Category")
                            if "Y" in roles:
                                roles["Values"] = roles.pop("Y")
                        v["dataTransforms"] = json.dumps(dt, ensure_ascii=False)
                    except Exception as e:
                        print(f"     [WARN] dataTransforms err: {e}")
                
                # Cập nhật tiêu đề visual
                if "vcObjects" not in cfg: cfg["vcObjects"] = {}
                cfg["vcObjects"]["title"] = [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": "'Tỷ Trọng Giá Trị Giao Dịch Theo Nhóm Ngành (Treemap)'"}}},
                        "fontSize": {"expr": {"Literal": {"Value": "11D"}}}
                    }
                }]
                
            # --- 2. Đa dạng hóa: bar_f_top_sell -> clusteredColumnChart ---
            elif name == "bar_f_top_sell" and vtype == "clusteredBarChart":
                print("  -> Chuyển bar_f_top_sell sang clusteredColumnChart (cột dọc)")
                sv["visualType"] = "clusteredColumnChart"
                if "vcObjects" not in cfg: cfg["vcObjects"] = {}
                cfg["vcObjects"]["title"] = [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": "'Top Bán Ròng Khối Ngoại (Cột Dọc)'"}}},
                        "fontSize": {"expr": {"Literal": {"Value": "11D"}}}
                    }
                }]
                
            # --- 3. Đa dạng hóa: col_dividend_by_year -> areaChart ---
            elif name == "col_dividend_by_year" and vtype == "clusteredColumnChart":
                print("  -> Chuyển col_dividend_by_year sang areaChart (diện tích xu hướng)")
                sv["visualType"] = "areaChart"
                if "vcObjects" not in cfg: cfg["vcObjects"] = {}
                cfg["vcObjects"]["title"] = [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "text": {"expr": {"Literal": {"Value": "'Xu Hướng Cổ Tức Chi Trả Qua Các Năm (Area Chart)'"}}},
                        "fontSize": {"expr": {"Literal": {"Value": "11D"}}}
                    }
                }]
                
            # --- 4. Đổi Slicer dài sang Dropdown ---
            if name in DROPDOWN_SLICERS and vtype == "slicer":
                print(f"  -> Đổi {name} sang Dropdown")
                if "objects" not in sv: sv["objects"] = {}
                sv["objects"]["data"] = [{
                    "properties": {
                        "mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}
                    }
                }]
                
                # Thu gọn chiều cao và xếp ngay ngắn
                new_h = 58.0
                v["y"] = slicer_current_y
                v["height"] = new_h
                v["width"] = 220.0
                v["x"] = 10.0
                
                # Cập nhật trong config.layouts
                if "layouts" in cfg and cfg["layouts"]:
                    cfg["layouts"][0]["position"]["y"] = slicer_current_y
                    cfg["layouts"][0]["position"]["height"] = new_h
                    cfg["layouts"][0]["position"]["width"] = 220.0
                    cfg["layouts"][0]["position"]["x"] = 10.0
                    
                slicer_current_y += new_h + 8.0
                
            elif vtype == "slicer":
                # Slicer ngắn (Is_VN30, Exchange, Year): đặt vị trí tiếp theo
                new_h = 65.0
                v["y"] = slicer_current_y
                v["height"] = new_h
                v["width"] = 220.0
                v["x"] = 10.0
                if "layouts" in cfg and cfg["layouts"]:
                    cfg["layouts"][0]["position"]["y"] = slicer_current_y
                    cfg["layouts"][0]["position"]["height"] = new_h
                    cfg["layouts"][0]["position"]["width"] = 220.0
                    cfg["layouts"][0]["position"]["x"] = 10.0
                slicer_current_y += new_h + 8.0

            # --- 5. Bật viền đẹp (Border) cho các visual ---
            if vtype not in ("textbox", "slicer", "shape"):
                if "vcObjects" not in cfg: cfg["vcObjects"] = {}
                cfg["vcObjects"]["border"] = [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "width": {"expr": {"Literal": {"Value": "1D"}}},
                        "radius": {"expr": {"Literal": {"Value": "4D"}}},
                        "color": {"solid": {"color": "#CBD5E1"}}
                    }
                }]

            cfg["singleVisual"] = sv
            v["config"] = json.dumps(cfg, ensure_ascii=False)
            
    return layout

def main():
    print(f"Đang đọc file: {PBIX_PATH}")
    with zipfile.ZipFile(PBIX_PATH, 'r') as z:
        raw_layout = z.read("Report/Layout").decode("utf-16-le")
        layout = json.loads(raw_layout)

    # Chuyển đổi layout
    new_layout = transform_layout(layout)
    new_bytes = json.dumps(new_layout, ensure_ascii=False).encode("utf-16-le")
    
    # Ghi lại file pbix
    print("\nĐang đóng gói lại .pbix...")
    with zipfile.ZipFile(PBIX_PATH, 'r') as zin, zipfile.ZipFile(TEMP_PBIX, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            fname = item.filename
            if fname == 'SecurityBindings':
                continue
            elif fname == 'Report/Layout':
                zout.writestr('Report/Layout', new_bytes)
            elif fname == '[Content_Types].xml':
                xml_str = zin.read(fname).decode('utf-8', errors='ignore')
                xml_clean = re.sub(r'<Override\s+PartName="/SecurityBindings"[^>]*/>', '', xml_str)
                zout.writestr('[Content_Types].xml', xml_clean.encode('utf-8'))
            else:
                zout.writestr(item, zin.read(fname))
                
    shutil.copy(TEMP_PBIX, OUTPUT_PBIX)
    print(f"\n✅ ĐÃ TẠO FILE MỚI HOÀN TẤT: {OUTPUT_PBIX}")
    
    # Thử ghi đè file gốc nếu không bị khóa
    try:
        if os.path.exists(PBIX_PATH):
            os.remove(PBIX_PATH)
        shutil.move(TEMP_PBIX, PBIX_PATH)
        print(f"✅ ĐÃ ĐỒNG BỘ LUÔN VÀO FILE GỐC: {PBIX_PATH}")
    except PermissionError:
        print(f"ℹ️ File gốc đang được mở trong Power BI Desktop (PID locked). Bạn có thể mở trực tiếp file mới: {OUTPUT_PBIX}")
        if os.path.exists(TEMP_PBIX):
            os.remove(TEMP_PBIX)

if __name__ == "__main__":
    main()
