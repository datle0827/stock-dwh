"""
apply_master_dashboard.py
=========================
Nâng cấp toàn diện Dashboard theo đúng 4 yêu cầu của người dùng:
  1. SLICER PHÂN CẤP (Hierarchical Tree Slicer: Sàn > Ngành > Mã CP):
     - Tích hợp 1 Slicer phân cấp dạng cây (Tree Slicer) cho từng trang
     - Hỗ trợ bung/gập (Expand/Collapse): Sàn -> Ngành -> Ticker
     - Bố cục sidebar chuẩn, không bị đè lên Slicer Năm / Loại Sự Kiện
  2. VIỀN RÕ RÀNG (Sharp Visible Borders & Cards):
     - Gán đồng bộ visualBorder + border màu xám đậm (#334155), độ dày 1.5px, bo góc 6px
     - Bật đổ bóng (dropShadow) màu đen mờ tạo chiều sâu nổi khối
     - Đặt nền trang canvas màu xám nhẹ (#F1F5F9), các card nền trắng (#FFFFFF) nổi bật
  3. ĐA DẠNG HÓA BIỂU ĐỒ (Diverse Visuals):
     - Trang 1: Treemap (Tỷ trọng ngành) + Clustered Bar (Top 10) + Bảng Screener
     - Trang 2: Line Chart (Xu hướng giá) + Clustered Column (VSA) + Funnel (Phễu thanh khoản)
     - Trang 3: Clustered Bar (Top Mua) + Clustered Column (Top Bán dọc) + Area Chart (Dòng tiền ròng)
     - Trang 4: Clustered Column (Doanh thu & LNST) + Funnel (Top Lãi) + Treemap (Cơ cấu tài sản)
     - Trang 5: Clustered Bar (Top Cổ tức) + Area Chart (Xu hướng cổ tức) + Bảng sự kiện ĐÃ SỬA LỖI
     - Trang 6: Line Chart (Vĩ mô) + Bảng Chi tiết Vĩ mô
  4. SỬA DỨT ĐIỂM LỖI BẢNG TRANG 5 (tbl_corporate_events):
     - Đặt Subtotal: 0 (bỏ tính tổng cho text columns)
     - Tắt rowSubtotals trong objects
     - Sắp xếp EventDate giảm dần (mới nhất lên đầu)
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
TEMP_PBIX = r"d:\Downloads\stock-dwh\serving\powerbi\stock_Analytics_Dashboard.pbix.master.tmp"
PBIP_REPORT_JSON = r"d:\Downloads\stock-dwh\serving\powerbi\VN30_Analytics_Project\VN30_Analytics_Project.Report\report.json"

BORDER_COLOR = "#334155"   # Slate-700: viền xám đậm tương phản sắc nét
BG_PAGE_COLOR = "#F1F5F9"  # Nền canvas xám nhẹ tạo độ tương phản cho card trắng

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

def make_hierarchy_slicer(section_idx: int, y: float = 245.0, height: float = 465.0) -> dict:
    """Tạo Slicer Phân Cấp Dạng Cây (Tree Slicer): Sàn (Exchange) > Ngành (Industry) > Mã CP (Ticker)."""
    cfg = {
        "name": f"slicer_hierarchy_{section_idx}",
        "layouts": [{
            "id": 0,
            "position": {
                "x": 10.0,
                "y": y,
                "z": 6000,
                "width": 220.0,
                "height": height
            }
        }],
        "singleVisual": {
            "visualType": "slicer",
            "projections": {
                "Values": [
                    {"queryRef": "Dim_Company.Exchange", "active": True},
                    {"queryRef": "Dim_Company.Industry", "active": True},
                    {"queryRef": "Dim_Company.Ticker", "active": True}
                ]
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "d", "Entity": "Dim_Company", "Type": 0}],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Exchange"}, "Name": "Dim_Company.Exchange"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Industry"}, "Name": "Dim_Company.Industry"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Ticker"}, "Name": "Dim_Company.Ticker"}
                ]
            },
            "objects": {
                "general": [{"properties": {}}],
                "header": [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "true"}}},
                        "fontColor": {"solid": {"color": "#0F172A"}},
                        "textSize": {"expr": {"Literal": {"Value": "10D"}}}
                    }
                }],
                "selection": [{
                    "properties": {
                        "selectAllCheckbox": {"expr": {"Literal": {"Value": "true"}}},
                        "singleSelect": {"expr": {"Literal": {"Value": "false"}}}
                    }
                }]
            }
        },
        "vcObjects": {
            "title": [{
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "text": {"expr": {"Literal": {"Value": "'🌳 BỘ LỌC PHÂN CẤP (SÀN > NGÀNH > MÃ)'"}}},
                    "fontSize": {"expr": {"Literal": {"Value": "9.5D"}}},
                    "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}}
                }
            }],
            "border": [{
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "color": {"solid": {"color": BORDER_COLOR}},
                    "width": {"expr": {"Literal": {"Value": "1.5D"}}},
                    "radius": {"expr": {"Literal": {"Value": "6D"}}}
                }
            }],
            "visualBorder": [{
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "color": {"solid": {"color": BORDER_COLOR}},
                    "width": {"expr": {"Literal": {"Value": "1.5D"}}},
                    "radius": {"expr": {"Literal": {"Value": "6D"}}}
                }
            }],
            "dropShadow": [{
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "color": {"solid": {"color": "#00000020"}},
                    "position": {"expr": {"Literal": {"Value": "'Outer'"}}},
                    "preset": {"expr": {"Literal": {"Value": "'BottomRight'"}}}
                }
            }],
            "background": [{
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "color": {"solid": {"color": "#FFFFFF"}},
                    "transparency": {"expr": {"Literal": {"Value": "0D"}}}
                }
            }]
        }
    }
    
    query = {
        "Commands": [{
            "SemanticQueryDataShapeCommand": {
                "Query": {
                    "Version": 2,
                    "From": [{"Name": "d", "Entity": "Dim_Company", "Type": 0}],
                    "Select": [
                        {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Exchange"}, "Name": "Dim_Company.Exchange"},
                        {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Industry"}, "Name": "Dim_Company.Industry"},
                        {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Ticker"}, "Name": "Dim_Company.Ticker"}
                    ]
                },
                "Binding": {
                    "Primary": {
                        "Groupings": [{"Projections": [0, 1, 2]}],
                        "DataReduction": {"DataVolume": 3, "Primary": {"Window": {}}},
                        "IncludeEmptyGroups": True,
                        "Version": 1
                    }
                },
                "ExecutionMetricsKind": 1
            }
        }]
    }
    
    dt = {
        "projectionOrdering": {"Values": [0, 1, 2]},
        "projectionActiveItems": {
            "Values": [
                {"queryRef": "Dim_Company.Exchange", "suppressConcat": False},
                {"queryRef": "Dim_Company.Industry", "suppressConcat": False},
                {"queryRef": "Dim_Company.Ticker", "suppressConcat": False}
            ]
        },
        "queryMetadata": {
            "Select": [
                {"Restatement": "Exchange", "Name": "Dim_Company.Exchange", "Type": 2048},
                {"Restatement": "Industry", "Name": "Dim_Company.Industry", "Type": 2048},
                {"Restatement": "Ticker", "Name": "Dim_Company.Ticker", "Type": 2048}
            ]
        },
        "visualElements": [{
            "DataRoles": [
                {"Name": "Values", "Projection": 0, "isActive": True},
                {"Name": "Values", "Projection": 1, "isActive": True},
                {"Name": "Values", "Projection": 2, "isActive": True}
            ]
        }],
        "selects": [
            {"displayName": "Exchange", "queryName": "Dim_Company.Exchange", "roles": {"Values": True}, "type": {"category": None, "underlyingType": 1}, "expr": {"Column": {"Expression": {"SourceRef": {"Entity": "Dim_Company"}}, "Property": "Exchange"}}},
            {"displayName": "Industry", "queryName": "Dim_Company.Industry", "roles": {"Values": True}, "type": {"category": None, "underlyingType": 1}, "expr": {"Column": {"Expression": {"SourceRef": {"Entity": "Dim_Company"}}, "Property": "Industry"}}},
            {"displayName": "Ticker", "queryName": "Dim_Company.Ticker", "roles": {"Values": True}, "type": {"category": None, "underlyingType": 1}, "expr": {"Column": {"Expression": {"SourceRef": {"Entity": "Dim_Company"}}, "Property": "Ticker"}}}
        ]
    }
    
    return {
        "x": 10.0,
        "y": y,
        "z": 6000,
        "width": 220.0,
        "height": height,
        "config": json.dumps(cfg, ensure_ascii=False),
        "query": json.dumps(query, ensure_ascii=False),
        "dataTransforms": json.dumps(dt, ensure_ascii=False),
        "filters": "[]"
    }

def apply_crisp_borders(v: dict):
    """Gán viền sắc nét (#334155, 1.5px, bo góc 6px) + đổ bóng + nền trắng nổi bật."""
    cfg_str = v.get("config", "{}")
    try:
        cfg = json.loads(cfg_str)
    except Exception:
        return
        
    vtype = cfg.get("singleVisual", {}).get("visualType", "")
    name = cfg.get("name", "")
    
    # Giữ nguyên header banner toàn chiều rộng (y=0, h=48)
    if vtype == "textbox" and "header_" in name:
        return
        
    if "vcObjects" not in cfg or not cfg["vcObjects"]:
        cfg["vcObjects"] = {}
        
    # Xóa vcObjects lồng bên trong singleVisual nếu có để tránh xung đột
    if "singleVisual" in cfg and "vcObjects" in cfg["singleVisual"]:
        del cfg["singleVisual"]["vcObjects"]

    # Viền cổ điển (cho các bản Power BI cũ)
    cfg["vcObjects"]["border"] = [{
        "properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "color": {"solid": {"color": BORDER_COLOR}},
            "width": {"expr": {"Literal": {"Value": "1.5D"}}},
            "radius": {"expr": {"Literal": {"Value": "6D"}}}
        }
    }]
    
    # Viền hiện đại (Power BI Desktop mới)
    cfg["vcObjects"]["visualBorder"] = [{
        "properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "color": {"solid": {"color": BORDER_COLOR}},
            "width": {"expr": {"Literal": {"Value": "1.5D"}}},
            "radius": {"expr": {"Literal": {"Value": "6D"}}}
        }
    }]
    
    # Đổ bóng nhẹ tạo chiều sâu 3D
    cfg["vcObjects"]["dropShadow"] = [{
        "properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "color": {"solid": {"color": "#00000020"}},
            "position": {"expr": {"Literal": {"Value": "'Outer'"}}},
            "preset": {"expr": {"Literal": {"Value": "'BottomRight'"}}}
        }
    }]
    
    # Nền trắng tinh khiết
    cfg["vcObjects"]["background"] = [{
        "properties": {
            "show": {"expr": {"Literal": {"Value": "true"}}},
            "color": {"solid": {"color": "#FFFFFF"}},
            "transparency": {"expr": {"Literal": {"Value": "0D"}}}
        }
    }]
    
    v["config"] = json.dumps(cfg, ensure_ascii=False)

def fix_table_corporate_events(v: dict):
    """Sửa lỗi triệt để cho bảng tbl_corporate_events ở Trang 5."""
    print("  -> Đang sửa dứt điểm lỗi bảng tbl_corporate_events (Trang 5)...")
    
    # 1. Sửa Query: Subtotal = 0 (bỏ tính tổng cho text columns), sort EventDate Descending
    try:
        q = json.loads(v["query"])
        cmd = q["Commands"][0]["SemanticQueryDataShapeCommand"]
        # Đặt Subtotal = 0 (không tính tổng)
        cmd["Binding"]["Primary"]["Groupings"][0]["Subtotal"] = 0
        
        # Sắp xếp theo EventDate giảm dần
        cmd["Query"]["OrderBy"] = [{
            "Direction": 2,
            "Expression": {
                "Column": {
                    "Expression": {"SourceRef": {"Source": "f"}},
                    "Property": "EventDate"
                }
            }
        }]
        v["query"] = json.dumps(q, ensure_ascii=False)
        print("     ✓ Đã tắt Subtotal và đổi OrderBy thành EventDate giảm dần trong query")
    except Exception as e:
        print(f"     [WARN] Sửa query tbl_corporate_events: {e}")
        
    # 2. Sửa Config OrderBy, Title & tắt rowSubtotals
    try:
        cfg = json.loads(v["config"])
        cfg["singleVisual"]["prototypeQuery"]["OrderBy"] = [{
            "Direction": 2,
            "Expression": {
                "Column": {
                    "Expression": {"SourceRef": {"Source": "f"}},
                    "Property": "EventDate"
                }
            }
        }]
        if "objects" not in cfg["singleVisual"]:
            cfg["singleVisual"]["objects"] = {}
        cfg["singleVisual"]["objects"]["subTotals"] = [{
            "properties": {
                "rowSubtotals": {"expr": {"Literal": {"Value": "false"}}}
            }
        }]
        if "vcObjects" not in cfg:
            cfg["vcObjects"] = {}
        cfg["vcObjects"]["title"] = [{
            "properties": {
                "show": {"expr": {"Literal": {"Value": "true"}}},
                "text": {"expr": {"Literal": {"Value": "'📋 NHẬT KÝ SỰ KIỆN DOANH NGHIỆP, ĐẠI HỘI CỔ ĐÔNG & TRẢ CỔ TỨC (MỚI NHẤT)'"}}},
                "fontSize": {"expr": {"Literal": {"Value": "11D"}}},
                "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}}
            }
        }]
        v["config"] = json.dumps(cfg, ensure_ascii=False)
        print("     ✓ Đã cập nhật tiêu đề và tắt rowSubtotals trong visual config")
    except Exception as e:
        print(f"     [WARN] Sửa config tbl_corporate_events: {e}")
        
    # 3. Sửa dataTransforms: sort EventDate
    try:
        dt = json.loads(v["dataTransforms"])
        for sel in dt.get("selects", []):
            if sel.get("displayName") == "EventDate":
                sel["sort"] = 2
                sel["sortOrder"] = 0
            elif "sort" in sel:
                del sel["sort"]
                if "sortOrder" in sel:
                    del sel["sortOrder"]
        v["dataTransforms"] = json.dumps(dt, ensure_ascii=False)
        print("     ✓ Đã đồng bộ sắp xếp dataTransforms")
    except Exception as e:
        print(f"     [WARN] Sửa dataTransforms tbl_corporate_events: {e}")

def transform_dashboard(layout: dict) -> dict:
    for s_idx, sec in enumerate(layout.get("sections", [])):
        sec_name = sec.get("displayName", f"Section {s_idx+1}")
        print(f"\n==========================================")
        print(f"NÂNG CẤP TRANG {s_idx+1}: {sec_name}")
        print(f"==========================================")
        
        # 1. Đặt màu nền trang canvas thành xám nhẹ #F1F5F9 để làm nổi khối các card trắng viền đậm
        sec_cfg = {
            "objects": {
                "background": [{
                    "properties": {
                        "color": {"solid": {"color": BG_PAGE_COLOR}},
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}
                    }
                }],
                "outspace": [{
                    "properties": {
                        "color": {"solid": {"color": BG_PAGE_COLOR}},
                        "transparency": {"expr": {"Literal": {"Value": "0D"}}}
                    }
                }]
            }
        }
        sec["config"] = json.dumps(sec_cfg, ensure_ascii=False)
            
        containers = sec.get("visualContainers", [])
        
        # 2. Xử lý slicers:
        # Giữ lại secondary slicer nếu có (year, type) và định vị ở y=245, h=60
        # Loại bỏ các slicer đơn lẻ (exchange, industry, ticker) để gộp vào Tree Slicer
        retained_containers = []
        has_secondary_slicer = False
        
        for v in containers:
            cfg = json.loads(v.get("config", "{}"))
            name = cfg.get("name", "")
            
            if "slicer_" in name:
                # Trang 6 giữ nguyên slicers vĩ mô
                if s_idx == 5:
                    if "ind" in name:
                        v["x"] = 10.0
                        v["y"] = 245.0
                        v["width"] = 220.0
                        v["height"] = 120.0
                    else:
                        v["x"] = 10.0
                        v["y"] = 375.0
                        v["width"] = 220.0
                        v["height"] = 335.0
                    retained_containers.append(v)
                # Các trang 1-5: Giữ lại slicer phụ (year hoặc event type)
                elif "year" in name or "type" in name:
                    has_secondary_slicer = True
                    v["x"] = 10.0
                    v["y"] = 245.0
                    v["width"] = 220.0
                    v["height"] = 60.0
                    # Đổi mode thành Dropdown
                    if "singleVisual" in cfg:
                        if "objects" not in cfg["singleVisual"]:
                            cfg["singleVisual"]["objects"] = {}
                        cfg["singleVisual"]["objects"]["data"] = [{
                            "properties": {
                                "mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}
                            }
                        }]
                    # Cập nhật title cho đẹp
                    if "vcObjects" not in cfg:
                        cfg["vcObjects"] = {}
                    title_text = "'📅 NĂM GIAO DỊCH / BÁO CÁO'" if "year" in name else "'📑 LOẠI SỰ KIỆN QUYỀN'"
                    cfg["vcObjects"]["title"] = [{
                        "properties": {
                            "show": {"expr": {"Literal": {"Value": "true"}}},
                            "text": {"expr": {"Literal": {"Value": title_text}}},
                            "fontSize": {"expr": {"Literal": {"Value": "9.5D"}}},
                            "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}}
                        }
                    }]
                    v["config"] = json.dumps(cfg, ensure_ascii=False)
                    retained_containers.append(v)
                    print(f"  -> Định vị slicer phụ gọn gàng: {name} (y=245, h=60, Dropdown)")
                else:
                    print(f"  -> Loại bỏ slicer đơn lẻ: {name} (được tích hợp vào Slicer Phân Cấp)")
            else:
                retained_containers.append(v)
                
        # 3. Tạo Slicer Phân Cấp Sàn > Ngành > Mã CP
        if s_idx in (0, 1, 2, 3, 4):
            tree_y = 310.0 if has_secondary_slicer else 245.0
            tree_h = 400.0 if has_secondary_slicer else 465.0
            hierarchy_slicer = make_hierarchy_slicer(s_idx, y=tree_y, height=tree_h)
            retained_containers.append(hierarchy_slicer)
            print(f"  ✓ ĐÃ TẠO SLICER PHÂN CẤP (TREE SLICER: SÀN > NGÀNH > MÃ CP) CHO TRANG {s_idx+1} (y={tree_y}, h={tree_h})")
            
        # 4. Đa dạng hóa biểu đồ & Áp dụng viền nổi bật
        for v in retained_containers:
            cfg = json.loads(v.get("config", "{}"))
            name = cfg.get("name", "")
            sv = cfg.get("singleVisual", {})
            vtype = sv.get("visualType", "")
            
            # --- Định dạng Thẻ KPI: Tiêu đề rõ ràng + số đo 22pt ---
            if name in CARD_TITLES:
                title_text = CARD_TITLES[name]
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
                if "objects" not in sv:
                    sv["objects"] = {}
                sv["objects"]["labels"] = [{
                    "properties": {
                        "color": {"solid": {"color": "#0F172A"}},
                        "fontSize": {"expr": {"Literal": {"Value": "22D"}}},
                        "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Bold'"}}}
                    }
                }]
                sv["objects"]["categoryLabels"] = [{
                    "properties": {
                        "show": {"expr": {"Literal": {"Value": "false"}}}
                    }
                }]
                v["config"] = json.dumps(cfg, ensure_ascii=False)
                print(f"  ✓ Gán tiêu đề thẻ [{name}]: {title_text}")

            elif name in OTHER_TITLES:
                title_text = OTHER_TITLES[name]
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

            # --- Đa dạng hóa Trang 1: Treemap Tỷ Trọng Ngành ---
            if name == "donut_industry_val":
                sv["visualType"] = "treemap"
                proj = sv.get("projections", {})
                if "Category" in proj:
                    proj["Group"] = proj.pop("Category")
                if "Y" in proj:
                    proj["Values"] = proj.pop("Y")
                sv["projections"] = proj
                v["config"] = json.dumps(cfg, ensure_ascii=False)
                print("  ✓ Trang 1: Treemap Tỷ Trọng Giá Trị Giao Dịch Theo Ngành")

            # --- Đa dạng hóa Trang 2: Funnel Thanh Khoản ---
            if name == "bar_val_by_ticker":
                sv["visualType"] = "funnel"
                v["config"] = json.dumps(cfg, ensure_ascii=False)
                print("  ✓ Trang 2: Funnel Chart Phễu Xếp Hạng Thanh Khoản Top Cổ Phiếu")

            # --- Đa dạng hóa Trang 3: Cột Dọc Top Bán Ròng (Đối xứng Top Mua ngang) ---
            if name == "bar_f_top_sell":
                sv["visualType"] = "clusteredColumnChart"
                v["config"] = json.dumps(cfg, ensure_ascii=False)
                print("  ✓ Trang 3: Clustered Column Cột Dọc Top Bán Ròng (Tương phản Top Mua)")

            # --- Đa dạng hóa Trang 4: Funnel Top Lợi Nhuận & Treemap Cơ Cấu Tài Sản ---
            if name == "bar_top_profit_tickers":
                sv["visualType"] = "funnel"
                v["config"] = json.dumps(cfg, ensure_ascii=False)
                print("  ✓ Trang 4: Funnel Chart Top Doanh Nghiệp Lợi Nhuận Lớn Nhất")
            elif name == "donut_asset_by_industry":
                sv["visualType"] = "treemap"
                proj = sv.get("projections", {})
                if "Category" in proj:
                    proj["Group"] = proj.pop("Category")
                if "Y" in proj:
                    proj["Values"] = proj.pop("Y")
                sv["projections"] = proj
                v["config"] = json.dumps(cfg, ensure_ascii=False)
                print("  ✓ Trang 4: Treemap Cơ Cấu Tổng Tài Sản Toàn Ngành")

            # --- Đa dạng hóa Trang 5: Area Chart Dòng Tiền Cổ Tức ---
            if name == "col_dividend_by_year":
                sv["visualType"] = "areaChart"
                v["config"] = json.dumps(cfg, ensure_ascii=False)
                print("  ✓ Trang 5: Area Chart Vùng Diễn Biến Cổ Tức Toàn Thị Trường Theo Năm")

            # --- SỬA LỖI BẢNG TRANG 5 ---
            if name == "tbl_corporate_events":
                fix_table_corporate_events(v)

            # Áp dụng viền đậm rõ nét + đổ bóng + nền trắng nổi bật
            apply_crisp_borders(v)

        sec["visualContainers"] = retained_containers

    return layout

def main():
    print(f"Đọc file PBIX gốc: {PBIX_PATH}")
    with zipfile.ZipFile(PBIX_PATH, 'r') as z:
        raw_layout = z.read("Report/Layout").decode("utf-16-le")
        layout = json.loads(raw_layout)

    # Nâng cấp toàn diện layout
    new_layout = transform_dashboard(layout)
    new_bytes = json.dumps(new_layout, ensure_ascii=False).encode("utf-16-le")

    # Đóng gói lại file PBIX nâng cấp
    print("\nĐang đóng gói file PBIX nâng cấp...")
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
    print(f"\n🎉 HOÀN TẤT NÂNG CẤP PBIX THÀNH CÔNG: {PBIX_PATH}")

    # Đồng bộ sang PBIP report.json
    if os.path.exists(PBIP_REPORT_JSON):
        with open(PBIP_REPORT_JSON, 'w', encoding='utf-8') as f:
            json.dump(new_layout, f, indent=2, ensure_ascii=False)
        print(f"✓ ĐÃ ĐỒNG BỘ SANG PBIP REPORT: {PBIP_REPORT_JSON}")

if __name__ == "__main__":
    main()
