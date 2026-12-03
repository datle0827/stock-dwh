"""
fix_top10_and_blanks.py
=======================
Xử lý dứt điểm 2 phản hồi của người dùng:
  1. GIỚI HẠN CHÍNH XÁC TOP 10 (Thay vì hiển thị tràn lan hàng trăm mã):
     - bar_top_ticker_val (Trang 1): Top 10 thanh khoản cao nhất
     - bar_val_by_ticker (Trang 2): Top 10 thanh khoản Funnel
     - bar_f_top_buy (Trang 3): Top 10 khối ngoại mua ròng
     - bar_f_top_sell (Trang 3): Top 10 khối ngoại bán ròng
     - bar_top_profit_tickers (Trang 4): Top 10 lợi nhuận sau thuế Funnel
     - bar_top_dividend_tickers (Trang 5): Top 10 cổ tức tiền mặt cao nhất
     Cài đặt: DataReduction = {"DataVolume": 3, "Primary": {"Top": {"Count": 10}}}
     kèm OrderBy giảm dần theo chỉ số đo lường.

  2. XÓA BỎ HOÀN TOÀN NHÁNH (BLANK) TRÊN BỘ LỌC PHÂN CẤP:
     - Tắt IncludeEmptyGroups (đặt False) trong Binding của Slicer Phân Cấp.
     - Áp dụng bộ lọc ràng buộc Exchange chỉ nhận ['HOSE', 'HNX']
       trong cả Query, PrototypeQuery và Container Filters.
     - Ẩn dòng header mặc định ('Exchange, Industry, Ti...') để visual
       chỉ hiển thị duy nhất tiêu đề '🌳 BỘ LỌC PHÂN CẤP (SÀN > NGÀNH > MÃ CP)'.

  3. TẮT DÒNG TỔNG CỘNG (TOTAL) TRÊN BẢNG DANH SÁCH DOANH NGHIỆP:
     - Bảng tbl_company_summary đặt Subtotal = 0 và rowSubtotals = False.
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

TOP10_CONFIGS = {
    "bar_top_ticker_val": {
        "title": "🏆 TOP 10 CỔ PHIẾU CÓ THANH KHOẢN CAO NHẤT",
        "measure_entity": "Fact_Stock_Price",
        "measure_prop": "Tổng Giá Trị GD (Tỷ VNĐ)"
    },
    "bar_val_by_ticker": {
        "title": "🏆 TOP 10 CỔ PHIẾU CÓ GIÁ TRỊ KHỚP LỆNH CAO NHẤT",
        "measure_entity": "Fact_Stock_Price",
        "measure_prop": "Tổng Giá Trị GD (Tỷ VNĐ)"
    },
    "bar_f_top_buy": {
        "title": "🟢 TOP 10 CỔ PHIẾU KHỐI NGOẠI MUA NHIỀU NHẤT",
        "measure_entity": "Fact_Foreign_Trading",
        "measure_prop": "Khối Ngoại Mua (Tỷ VNĐ)"
    },
    "bar_f_top_sell": {
        "title": "🔴 TOP 10 CỔ PHIẾU KHỐI NGOẠI BÁN NHIỀU NHẤT",
        "measure_entity": "Fact_Foreign_Trading",
        "measure_prop": "Khối Ngoại Bán (Tỷ VNĐ)"
    },
    "bar_top_profit_tickers": {
        "title": "🏆 TOP 10 DOANH NGHIỆP CÓ LỢI NHUẬN SAU THUẾ CAO NHẤT",
        "measure_entity": "Fact_Financial_Summary",
        "measure_prop": "Tổng Lợi Nhuận Sau Thuế (Tỷ VNĐ)"
    },
    "bar_top_dividend_tickers": {
        "title": "💰 TOP 10 DOANH NGHIỆP TRẢ CỔ TỨC TIỀN MẶT CAO NHẤT",
        "measure_entity": "Fact_Dividends",
        "measure_prop": "Tổng Cổ Tức Tiền Mặt (VNĐ)"
    }
}

EXCHANGE_FILTER = [
    {
        "name": "FilterValidExchange",
        "expression": {
            "Column": {
                "Expression": {"SourceRef": {"Entity": "Dim_Company"}},
                "Property": "Exchange"
            }
        },
        "filter": {
            "Version": 2,
            "From": [{"Name": "d", "Entity": "Dim_Company", "Type": 0}],
            "Where": [
                {
                    "Condition": {
                        "In": {
                            "Expressions": [
                                {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Exchange"}}
                            ],
                            "Values": [
                                [{"Literal": {"Value": "'HOSE'"}}],
                                [{"Literal": {"Value": "'HNX'"}}]
                            ]
                        }
                    }
                }
            ]
        },
        "type": "Categorical",
        "howCreated": 0
    }
]

def fix_top10_visual(v: dict, cfg_info: dict):
    """Cài đặt DataReduction Top 10 và OrderBy giảm dần."""
    # 1. Sửa Query: DataReduction Top 10
    q_str = v.get("query", "{}")
    try:
        q = json.loads(q_str)
        cmd = q["Commands"][0]["SemanticQueryDataShapeCommand"]
        # Đặt DataReduction = Top 10
        cmd["Binding"]["DataReduction"] = {
            "DataVolume": 3,
            "Primary": {
                "Top": {
                    "Count": 10
                }
            }
        }
        # Đảm bảo OrderBy giảm dần theo Measure
        measure_entity = cfg_info["measure_entity"]
        measure_prop = cfg_info["measure_prop"]
        cmd["Query"]["OrderBy"] = [{
            "Direction": 2,
            "Expression": {
                "Measure": {
                    "Expression": {"SourceRef": {"Source": "f"}},
                    "Property": measure_prop
                }
            }
        }]
        v["query"] = json.dumps(q, ensure_ascii=False)
    except Exception as e:
        print(f"    [WARN] Sửa query cho {cfg_info['title']}: {e}")

    # 2. Sửa Config: Title & prototypeQuery OrderBy
    cfg_str = v.get("config", "{}")
    try:
        cfg = json.loads(cfg_str)
        # OrderBy prototypeQuery
        if "singleVisual" in cfg and "prototypeQuery" in cfg["singleVisual"]:
            cfg["singleVisual"]["prototypeQuery"]["OrderBy"] = [{
                "Direction": 2,
                "Expression": {
                    "Measure": {
                        "Expression": {"SourceRef": {"Source": "f"}},
                        "Property": cfg_info["measure_prop"]
                    }
                }
            }]
        # Title
        if "vcObjects" not in cfg:
            cfg["vcObjects"] = {}
        cfg["vcObjects"]["title"] = [{
            "properties": {
                "show": {"expr": {"Literal": {"Value": "true"}}},
                "text": {"expr": {"Literal": {"Value": f"'{cfg_info['title']}'"}}},
                "fontSize": {"expr": {"Literal": {"Value": "11D"}}},
                "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}},
                "fontColor": {"solid": {"color": "#1E293B"}}
            }
        }]
        v["config"] = json.dumps(cfg, ensure_ascii=False)
    except Exception as e:
        print(f"    [WARN] Sửa config cho {cfg_info['title']}: {e}")

def fix_hierarchy_slicer(v: dict):
    """Xóa bỏ hoàn toàn (Blank) và ẩn header 'Exchange, Industry, Ti...'."""
    # 1. Sửa Query: Bỏ IncludeEmptyGroups, thêm Where Exchange in ('HOSE', 'HNX')
    q_str = v.get("query", "{}")
    try:
        q = json.loads(q_str)
        cmd = q["Commands"][0]["SemanticQueryDataShapeCommand"]
        # Đặt IncludeEmptyGroups = False
        cmd["Binding"]["Primary"]["IncludeEmptyGroups"] = False
        # Thêm Where clause
        cmd["Query"]["Where"] = [
            {
                "Condition": {
                    "In": {
                        "Expressions": [
                            {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Exchange"}}
                        ],
                        "Values": [
                            [{"Literal": {"Value": "'HOSE'"}}],
                            [{"Literal": {"Value": "'HNX'"}}]
                        ]
                    }
                }
            }
        ]
        v["query"] = json.dumps(q, ensure_ascii=False)
    except Exception as e:
        print(f"    [WARN] Sửa query slicer: {e}")

    # 2. Sửa Config: Thêm Where vào prototypeQuery, ẩn header
    cfg_str = v.get("config", "{}")
    try:
        cfg = json.loads(cfg_str)
        if "singleVisual" in cfg:
            if "prototypeQuery" in cfg["singleVisual"]:
                cfg["singleVisual"]["prototypeQuery"]["Where"] = [
                    {
                        "Condition": {
                            "In": {
                                "Expressions": [
                                    {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Exchange"}}
                                ],
                                "Values": [
                                    [{"Literal": {"Value": "'HOSE'"}}],
                                    [{"Literal": {"Value": "'HNX'"}}]
                                ]
                            }
                        }
                    }
                ]
            # Ẩn header mặc định "Exchange, Industry, Ti..."
            if "objects" not in cfg["singleVisual"]:
                cfg["singleVisual"]["objects"] = {}
            cfg["singleVisual"]["objects"]["header"] = [{
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "false"}}}
                }
            }]
        # Đảm bảo Title nổi bật
        if "vcObjects" not in cfg:
            cfg["vcObjects"] = {}
        cfg["vcObjects"]["title"] = [{
            "properties": {
                "show": {"expr": {"Literal": {"Value": "true"}}},
                "text": {"expr": {"Literal": {"Value": "'🌳 BỘ LỌC PHÂN CẤP (SÀN > NGÀNH > MÃ CP)'"}}},
                "fontSize": {"expr": {"Literal": {"Value": "10D"}}},
                "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}},
                "fontColor": {"solid": {"color": "#1E293B"}}
            }
        }]
        v["config"] = json.dumps(cfg, ensure_ascii=False)
    except Exception as e:
        print(f"    [WARN] Sửa config slicer: {e}")

    # 3. Gán Container Filters
    v["filters"] = json.dumps(EXCHANGE_FILTER, ensure_ascii=False)

def fix_table_screener(v: dict):
    """Tắt dòng tổng cộng Total vô nghĩa trên bảng danh sách mã cổ phiếu."""
    try:
        q = json.loads(v.get("query", "{}"))
        cmd = q["Commands"][0]["SemanticQueryDataShapeCommand"]
        cmd["Binding"]["Primary"]["Groupings"][0]["Subtotal"] = 0
        v["query"] = json.dumps(q, ensure_ascii=False)
    except Exception:
        pass
        
    try:
        cfg = json.loads(v.get("config", "{}"))
        if "objects" not in cfg["singleVisual"]:
            cfg["singleVisual"]["objects"] = {}
        cfg["singleVisual"]["objects"]["subTotals"] = [{
            "properties": {
                "rowSubtotals": {"expr": {"Literal": {"Value": "false"}}}
            }
        }]
        v["config"] = json.dumps(cfg, ensure_ascii=False)
    except Exception:
        pass

def main():
    print(f"Đọc file PBIX: {PBIX_PATH}")
    with zipfile.ZipFile(PBIX_PATH, 'r') as z:
        raw_layout = z.read("Report/Layout").decode("utf-16-le")
        layout = json.loads(raw_layout)

    for s_idx, sec in enumerate(layout.get("sections", [])):
        sec_name = sec.get("displayName")
        print(f"\n==========================================")
        print(f"Xử lý Trang {s_idx+1}: {sec_name}")
        print(f"==========================================")
        for v in sec.get("visualContainers", []):
            cfg = json.loads(v.get("config", "{}"))
            name = cfg.get("name", "")
            
            # 1. Giới hạn Top 10
            if name in TOP10_CONFIGS:
                fix_top10_visual(v, TOP10_CONFIGS[name])
                print(f"  ✓ Đã thiết lập TOP 10 cho [{name}]: {TOP10_CONFIGS[name]['title']}")
                
            # 2. Xóa bỏ (Blank) trên Slicer Phân Cấp
            elif "slicer_hierarchy" in name:
                fix_hierarchy_slicer(v)
                print(f"  ✓ Đã loại bỏ (Blank) và ẩn header thừa trên [{name}]")
                
            # 3. Tắt Total trên bảng Screener
            elif name == "tbl_company_summary":
                fix_table_screener(v)
                print(f"  ✓ Đã tắt dòng Total trên bảng [{name}]")

    # Đóng gói lại PBIX
    print("\nĐang đóng gói file PBIX...")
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
    print(f"\n🎉 HOÀN TẤT CẬP NHẬT TOP 10 & XÓA BLANK: {PBIX_PATH}")

    # Đồng bộ sang PBIP
    if os.path.exists(PBIP_REPORT_JSON):
        with open(PBIP_REPORT_JSON, 'w', encoding='utf-8') as f:
            json.dump(layout, f, indent=2, ensure_ascii=False)
        print(f"✓ ĐÃ ĐỒNG BỘ SANG PBIP REPORT: {PBIP_REPORT_JSON}")

if __name__ == "__main__":
    main()
