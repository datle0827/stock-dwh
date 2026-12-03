"""
split_slicers.py
================
Tách riêng bộ lọc thành 2 slicer độc lập theo đúng yêu cầu người dùng:
  1. Slicer 1: SÀN GIAO DỊCH (HOSE / HNX)
     - Cho phép chọn HOSE, HNX hoặc cả hai sàn
     - Đặt ở vị trí nổi bật phía trên
  2. Slicer 2: PHÂN CẤP NGÀNH & MÃ CỔ PHIẾU (Industry > Ticker)
     - Dạng cây phân cấp: Ngành > Mã CP
     - Tự động lọc theo Sàn đã chọn ở Slicer 1
     - Mặc định thu gọn các ngành, bấm '>' để bung ra các mã CP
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

BORDER_COLOR = "#334155"

def make_exchange_slicer(section_idx: int, y: float = 245.0, height: float = 80.0) -> dict:
    """Tạo Slicer Sàn Giao Dịch (HOSE / HNX)."""
    cfg = {
        "name": f"slicer_exchange_{section_idx}",
        "layouts": [{
            "id": 0,
            "position": {"x": 10.0, "y": y, "z": 6000, "width": 220.0, "height": height}
        }],
        "singleVisual": {
            "visualType": "slicer",
            "projections": {
                "Values": [{"queryRef": "Dim_Company.Exchange", "active": True}]
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "d", "Entity": "Dim_Company", "Type": 0}],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Exchange"}, "Name": "Dim_Company.Exchange"}
                ],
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
            "objects": {
                "general": [{"properties": {}}],
                "header": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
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
                    "text": {"expr": {"Literal": {"Value": "'🏛️ SÀN GIAO DỊCH'"}}},
                    "fontSize": {"expr": {"Literal": {"Value": "10D"}}},
                    "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}},
                    "fontColor": {"solid": {"color": "#1E293B"}}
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
                        {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Exchange"}, "Name": "Dim_Company.Exchange"}
                    ],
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
                "Binding": {
                    "Primary": {
                        "Groupings": [{"Projections": [0]}],
                        "DataReduction": {"DataVolume": 3, "Primary": {"Window": {}}},
                        "IncludeEmptyGroups": False,
                        "Version": 1
                    }
                },
                "ExecutionMetricsKind": 1
            }
        }]
    }
    
    dt = {
        "projectionOrdering": {"Values": [0]},
        "projectionActiveItems": {"Values": [{"queryRef": "Dim_Company.Exchange", "suppressConcat": False}]},
        "queryMetadata": {"Select": [{"Restatement": "Exchange", "Name": "Dim_Company.Exchange", "Type": 2048}]},
        "visualElements": [{"DataRoles": [{"Name": "Values", "Projection": 0, "isActive": True}]}],
        "selects": [
            {"displayName": "Exchange", "queryName": "Dim_Company.Exchange", "roles": {"Values": True}, "type": {"category": None, "underlyingType": 1}, "expr": {"Column": {"Expression": {"SourceRef": {"Entity": "Dim_Company"}}, "Property": "Exchange"}}}
        ]
    }
    
    filters = [
        {
            "name": "FilterValidExchange",
            "expression": {"Column": {"Expression": {"SourceRef": {"Entity": "Dim_Company"}}, "Property": "Exchange"}},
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
    
    return {
        "x": 10.0,
        "y": y,
        "z": 6000,
        "width": 220.0,
        "height": height,
        "config": json.dumps(cfg, ensure_ascii=False),
        "query": json.dumps(query, ensure_ascii=False),
        "dataTransforms": json.dumps(dt, ensure_ascii=False),
        "filters": json.dumps(filters, ensure_ascii=False)
    }

def make_industry_ticker_slicer(section_idx: int, y: float = 330.0, height: float = 380.0) -> dict:
    """Tạo Slicer Phân Cấp Ngành & Mã CP (Industry > Ticker)."""
    cfg = {
        "name": f"slicer_ind_ticker_{section_idx}",
        "layouts": [{
            "id": 0,
            "position": {"x": 10.0, "y": y, "z": 6000, "width": 220.0, "height": height}
        }],
        "singleVisual": {
            "visualType": "slicer",
            "projections": {
                "Values": [
                    {"queryRef": "Dim_Company.Industry", "active": True},
                    {"queryRef": "Dim_Company.Ticker", "active": True}
                ]
            },
            "prototypeQuery": {
                "Version": 2,
                "From": [{"Name": "d", "Entity": "Dim_Company", "Type": 0}],
                "Select": [
                    {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Industry"}, "Name": "Dim_Company.Industry"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Ticker"}, "Name": "Dim_Company.Ticker"}
                ]
            },
            "objects": {
                "general": [{"properties": {}}],
                "header": [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}],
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
                    "text": {"expr": {"Literal": {"Value": "'🌳 PHÂN CẤP NGÀNH & MÃ CP'"}}},
                    "fontSize": {"expr": {"Literal": {"Value": "10D"}}},
                    "fontFamily": {"expr": {"Literal": {"Value": "'Segoe UI Semibold'"}}},
                    "fontColor": {"solid": {"color": "#1E293B"}}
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
                        {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Industry"}, "Name": "Dim_Company.Industry"},
                        {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Ticker"}, "Name": "Dim_Company.Ticker"}
                    ]
                },
                "Binding": {
                    "Primary": {
                        "Groupings": [{"Projections": [0, 1]}],
                        "DataReduction": {"DataVolume": 3, "Primary": {"Window": {}}},
                        "IncludeEmptyGroups": False,
                        "Version": 1
                    }
                },
                "ExecutionMetricsKind": 1
            }
        }]
    }
    
    dt = {
        "projectionOrdering": {"Values": [0, 1]},
        "projectionActiveItems": {
            "Values": [
                {"queryRef": "Dim_Company.Industry", "suppressConcat": False},
                {"queryRef": "Dim_Company.Ticker", "suppressConcat": False}
            ]
        },
        "queryMetadata": {
            "Select": [
                {"Restatement": "Industry", "Name": "Dim_Company.Industry", "Type": 2048},
                {"Restatement": "Ticker", "Name": "Dim_Company.Ticker", "Type": 2048}
            ]
        },
        "visualElements": [{
            "DataRoles": [
                {"Name": "Values", "Projection": 0, "isActive": True},
                {"Name": "Values", "Projection": 1, "isActive": True}
            ]
        }],
        "selects": [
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
        
        # Trang 6 giữ nguyên vĩ mô
        if s_idx == 5:
            continue
            
        containers = sec.get("visualContainers", [])
        retained = []
        has_secondary_slicer = False
        
        for v in containers:
            cfg = json.loads(v.get("config", "{}"))
            name = cfg.get("name", "")
            
            # Xóa bỏ slicer cũ (slicer_hierarchy hoặc slicer phân tách đã tạo trước đó để tránh trùng lặp)
            if "slicer_hierarchy" in name or "slicer_exchange" in name or "slicer_ind_ticker" in name:
                print(f"  -> Loại bỏ Slicer cũ/trùng: {name}")
                continue
                
            # Giữ lại Slicer phụ (Năm / Loại sự kiện) - CHỈ KHI LÀ SLICER
            if "slicer_" in name and ("year" in name or "type" in name):
                has_secondary_slicer = True
                v["x"] = 10.0
                v["y"] = 245.0
                v["width"] = 220.0
                v["height"] = 55.0
                retained.append(v)
                print(f"  ✓ Slicer phụ (Năm/Loại): {name} (y=245, h=55)")
            elif name == "col_dividend_by_year":
                # Khôi phục đúng vị trí của biểu đồ diện tích cổ tức trên Trang 5
                v["x"] = 761.0
                v["y"] = 164.0
                v["width"] = 509.0
                v["height"] = 265.0
                retained.append(v)
            else:
                retained.append(v)
                
        # Thêm 2 Slicer độc lập: Sàn Giao Dịch và Phân Cấp Ngành > Mã
        if not has_secondary_slicer:
            # Trang 1: Không có Year slicer -> Không gian 465px
            # Sàn: y=245, h=80
            # Ngành > Mã: y=330, h=380
            slicer_ex = make_exchange_slicer(s_idx, y=245.0, height=80.0)
            slicer_ind = make_industry_ticker_slicer(s_idx, y=330.0, height=380.0)
        else:
            # Trang 2, 3, 4, 5: Có Year/Type slicer ở y=245, h=55
            # Sàn: y=305, h=75
            # Ngành > Mã: y=385, h=325
            slicer_ex = make_exchange_slicer(s_idx, y=305.0, height=75.0)
            slicer_ind = make_industry_ticker_slicer(s_idx, y=385.0, height=325.0)
            
        retained.append(slicer_ex)
        retained.append(slicer_ind)
        print(f"  ✓ Đã thêm Slicer 1: SÀN GIAO DỊCH (HOSE / HNX)")
        print(f"  ✓ Đã thêm Slicer 2: PHÂN CẤP NGÀNH & MÃ CP (Ngành > Mã)")
        
        sec["visualContainers"] = retained

    # Đóng gói PBIX
    print("\nĐang đóng gói file PBIX mới...")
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
    print(f"\n🎉 HOÀN TẤT TÁCH 2 SLICER THÀNH CÔNG: {PBIX_PATH}")

    # Đồng bộ sang PBIP
    if os.path.exists(PBIP_REPORT_JSON):
        with open(PBIP_REPORT_JSON, 'w', encoding='utf-8') as f:
            json.dump(layout, f, indent=2, ensure_ascii=False)
        print(f"✓ ĐÃ ĐỒNG BỘ SANG PBIP REPORT: {PBIP_REPORT_JSON}")

if __name__ == "__main__":
    main()
