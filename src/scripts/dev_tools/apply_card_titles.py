"""
apply_card_titles.py
====================
Khắc phục triệt để lỗi thẻ KPI bị mất tiêu đề:
  1. Gán tiêu đề rõ ràng, chuyên nghiệp cho toàn bộ 23 thẻ KPI trên 6 trang.
  2. Định dạng kích thước số đo (Callout value) chuẩn 21-22pt sắc nét (#0F172A),
     vừa vặn hoàn hảo trong khung thẻ 98px mà không bị tràn hay ép mất chữ.
  3. Bổ sung tiêu đề cho 2 bộ lọc vĩ mô ở Trang 6.
  4. Đóng gói lại PBIX và đồng bộ sang PBIP report.json.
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
TEMP_PBIX = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix.tmp"
PBIP_REPORT_JSON = r"d:\Downloads\stock-dwh\serving\powerbi\VN30_Analytics_Project\VN30_Analytics_Project.Report\report.json"

CARD_TITLES = {
    # Trang 1: Tổng Quan Thị Trường
    "kpi_trade_val": "💰 TỔNG GIÁ TRỊ GIAO DỊCH (TỶ VNĐ)",
    "kpi_volume": "📊 TỔNG KHỐI LƯỢNG (TRIỆU CP)",
    "kpi_avg_price": "📈 GIÁ ĐÓNG CỬA BÌNH QUÂN (VNĐ)",
    "kpi_capital": "🏢 TỔNG VỐN ĐIỀU LỆ (TỶ VNĐ)",
    "kpi_tickers": "🏷️ SỐ MÃ CỔ PHIẾU GIAO DỊCH",
    
    # Trang 2: Biến Động Giá & Khối Lượng
    "kpi_max_close": "🔺 GIÁ CAO NHẤT KỲ (VNĐ)",
    "kpi_min_close": "🔻 GIÁ THẤP NHẤT KỲ (VNĐ)",
    "kpi_avg_change": "⚖️ % BIẾN ĐỘNG GIÁ BÌNH QUÂN",
    "kpi_avg_volume": "📊 KHỐI LƯỢNG KHỚP LỆNH TB / PHIÊN",
    
    # Trang 3: Dòng Tiền Khối Ngoại
    "kpi_f_buy_val": "🟢 KHỐI NGOẠI MUA (TỶ VNĐ)",
    "kpi_f_sell_val": "🔴 KHỐI NGOẠI BÁN (TỶ VNĐ)",
    "kpi_f_net_val": "💼 GIÁ TRỊ MUA RÒNG (TỶ VNĐ)",
    "kpi_f_net_vol": "📦 KHỐI LƯỢNG MUA RÒNG (TRIỆU CP)",
    
    # Trang 4: Tài Chính & Định Giá
    "kpi_fin_rev": "💵 TỔNG DOANH THU TOÀN NGÀNH (TỶ)",
    "kpi_fin_profit": "💎 TỔNG LNST TOÀN NGÀNH (TỶ VNĐ)",
    "kpi_fin_pe": "📊 ĐỊNH GIÁ P/E TRUNG BÌNH (LẦN)",
    "kpi_fin_pb": "📑 ĐỊNH GIÁ P/B TRUNG BÌNH (LẦN)",
    "kpi_fin_roe": "🎯 HIỆU SUẤT ROE BÌNH QUÂN (%)",
    
    # Trang 5: Cổ Tức & Sự Kiện
    "kpi_div_total": "💰 TỔNG CỔ TỨC TIỀN MẶT ĐÃ TRẢ",
    "kpi_div_avg": "💵 CỔ TỨC TB / CỔ PHIẾU (VNĐ)",
    "kpi_ev_count": "📋 TỔNG SỐ SỰ KIỆN DOANH NGHIỆP",
    "kpi_div_tickers": "🏢 SỐ DOANH NGHIỆP TRẢ CỔ TỨC",
    
    # Trang 6: Vĩ Mô & Quốc Tế
    "kpi_macro_avg": "🌐 GIÁ TRỊ BÌNH QUÂN CHỈ SỐ VĨ MÔ",
}

OTHER_TITLES = {
    "slicer_macro_ind": "🌐 CHỈ SỐ VĨ MÔ & HÀNG HÓA",
    "slicer_macro_year": "📅 NĂM THEO DÕI",
}

def format_card(v: dict, title_text: str):
    """Cấu hình toàn diện tiêu đề và số đo cho thẻ KPI."""
    cfg = json.loads(v.get("config", "{}"))
    
    # 1. Cấu hình tiêu đề nổi bật ở đầu thẻ
    if "vcObjects" not in cfg:
        cfg["vcObjects"] = {}
    cfg["vcObjects"]["title"] = [{
        "properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}},
            "fontSize": {"expr": {"Literal": {"Value": "10D"}}},
            "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}},
            "fontColor": {"solid": {"color": "#334155"}},
            "alignment": {"expr": {"Literal": {"Value": "'Center'"}}}
        }
    }]
    
    # 2. Cấu hình kích thước và màu sắc số liệu chính (Callout value)
    if "singleVisual" not in cfg:
        cfg["singleVisual"] = {}
    if "objects" not in cfg["singleVisual"]:
        cfg["singleVisual"]["objects"] = {}
        
    cfg["singleVisual"]["objects"]["labels"] = [{
        "properties": {
            "color": {"solid": {"color": "#0F172A"}},
            "fontSize": {"expr": {"Literal": {"Value": "22D"}}},
            "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Bold'"}}}
        }
    }]
    
    # 3. Tắt nhãn phụ (category label) để không bị lặp chữ và chật thẻ
    cfg["singleVisual"]["objects"]["categoryLabels"] = [{
        "properties": {
            "show": {"expr": {"Literal": {"Value": "false"}}}
        }
    }]
    
    v["config"] = json.dumps(cfg, ensure_ascii=False)
    
    # 4. Cập nhật dataTransforms nếu có
    if "dataTransforms" in v:
        try:
            dt = json.loads(v["dataTransforms"])
            if "objects" in dt:
                dt["objects"]["categoryLabels"] = [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "false"}}}
                    }
                }]
                dt["objects"]["labels"] = [{
                    "properties": {
                        "color": {"solid": {"color": "#0F172A"}},
                        "fontSize": {"expr": {"Literal": {"Value": "22D"}}},
                        "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Bold'"}}}
                    }
                }]
                v["dataTransforms"] = json.dumps(dt, ensure_ascii=False)
        except Exception:
            pass

def format_other_visual(v: dict, title_text: str):
    """Cấu hình tiêu đề cho visual khác (như slicer vĩ mô)."""
    cfg = json.loads(v.get("config", "{}"))
    if "vcObjects" not in cfg:
        cfg["vcObjects"] = {}
    cfg["vcObjects"]["title"] = [{
        "properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "text": {"expr": {"Literal": {"Value": f"'{title_text}'"}}},
            "fontSize": {"expr": {"Literal": {"Value": "9.5D"}}},
            "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}}
        }
    }]
    v["config"] = json.dumps(cfg, ensure_ascii=False)

def main():
    print(f"Đọc file PBIX: {PBIX_PATH}")
    with zipfile.ZipFile(PBIX_PATH, 'r') as z:
        raw_layout = z.read("Report/Layout").decode("utf-16-le")
        layout = json.loads(raw_layout)

    updated_count = 0
    for s_idx, sec in enumerate(layout.get("sections", [])):
        sec_name = sec.get("displayName")
        print(f"\n--- Xử lý Trang {s_idx+1}: {sec_name} ---")
        for v in sec.get("visualContainers", []):
            cfg = json.loads(v.get("config", "{}"))
            name = cfg.get("name", "")
            
            if name in CARD_TITLES:
                title_text = CARD_TITLES[name]
                format_card(v, title_text)
                print(f"  ✓ Đã gán tiêu đề thẻ [{name}]: {title_text}")
                updated_count += 1
            elif name in OTHER_TITLES:
                title_text = OTHER_TITLES[name]
                format_other_visual(v, title_text)
                print(f"  ✓ Đã gán tiêu đề visual [{name}]: {title_text}")
                updated_count += 1

    print(f"\nTổng số visual được gán tiêu đề: {updated_count}")

    # Đóng gói PBIX
    new_bytes = json.dumps(layout, ensure_ascii=False).encode("utf-16-le")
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

    if os.path.exists(PBIX_PATH):
        os.remove(PBIX_PATH)
    shutil.move(TEMP_PBIX, PBIX_PATH)
    print(f"🎉 CẬP NHẬT THÀNH CÔNG VÀO FILE: {PBIX_PATH}")

    # Đồng bộ PBIP report.json
    if os.path.exists(PBIP_REPORT_JSON):
        with open(PBIP_REPORT_JSON, 'w', encoding='utf-8') as f:
            json.dump(layout, f, indent=2, ensure_ascii=False)
        print(f"✓ ĐÃ ĐỒNG BỘ SANG PBIP REPORT: {PBIP_REPORT_JSON}")

if __name__ == "__main__":
    main()
