import os
import sys
import time
import pandas as pd
from pbix_mcp.builder import PBIXBuilder

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

def make_title(text):
    return {
        "title": [{
            "properties": {
                "show": {"expr": {"Literal": {"Value": "true"}}},
                "text": {"expr": {"Literal": {"Value": f"'{text}'"}}}
            }
        }]
    }

def build_powerbi_report():
    print("=========================================================")
    print("  BẮT ĐẦU XÂY DỰNG FILE POWER BI CHO TOÀN BỘ KHO DỮ LIỆU")
    print("  (Đổ 100% dữ liệu: Cổ phiếu, BCTC, Cổ tức, Sự kiện, Vĩ mô)")
    print("=========================================================")
    t_start = time.time()
    
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    data_dir = os.path.join(base_dir, "serving", "powerbi", "data")
    output_pbix = os.path.join(base_dir, "serving", "powerbi", "VN30_Analytics_Dashboard.pbix")
    
    builder = PBIXBuilder()

    # =========================================================
    # 1. LOAD & ADD TABLES
    # =========================================================
    
    # 1.1 Dim_Company
    print("1. Đang nạp Dim_Company (1,122 mã)...")
    df_company = pd.read_csv(os.path.join(data_dir, "Dim_Company.csv"))
    df_company = df_company.fillna({
        'CompanyName': '', 'ShortName': '', 'Industry': 'Khác',
        'Exchange': 'HOSE', 'CharterCapital_BVND': 0.0,
        'IssueShare_Million': 0.0, 'OutstandingShare_Million': 0.0,
        'Is_VN30': 'Ngoài VN30',
        'Is_HNX30': 'Ngoài HNX30',
        'Index_Basket': 'Khác'
    })
    company_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "CompanyName", "data_type": "String"},
        {"name": "ShortName", "data_type": "String"},
        {"name": "Industry", "data_type": "String"},
        {"name": "Exchange", "data_type": "String"},
        {"name": "CharterCapital_BVND", "data_type": "Double"},
        {"name": "IssueShare_Million", "data_type": "Double"},
        {"name": "OutstandingShare_Million", "data_type": "Double"},
        {"name": "Is_VN30", "data_type": "String"},
        {"name": "Is_HNX30", "data_type": "String"},
        {"name": "Index_Basket", "data_type": "String"}
    ]
    builder.add_table(
        name="Dim_Company",
        columns=company_cols,
        rows=df_company.to_dict('records'),
        source_csv=os.path.join(data_dir, "Dim_Company.csv")
    )
    
    # 1.2 Dim_Date
    print("2. Đang nạp Dim_Date (2000 - 2036)...")
    df_date = pd.read_csv(os.path.join(data_dir, "Dim_Date.csv")).fillna('')
    date_cols = [
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "Date", "data_type": "String"},
        {"name": "Year", "data_type": "Int64"},
        {"name": "Quarter", "data_type": "String"},
        {"name": "Month", "data_type": "Int64"},
        {"name": "Day", "data_type": "Int64"},
        {"name": "MonthYear", "data_type": "String"},
        {"name": "YearQuarter", "data_type": "String"},
        {"name": "DayOfWeek", "data_type": "String"},
        {"name": "IsWeekend", "data_type": "Boolean"}
    ]
    builder.add_table(
        name="Dim_Date",
        columns=date_cols,
        rows=df_date.to_dict('records'),
        source_csv=os.path.join(data_dir, "Dim_Date.csv")
    )

    # 1.3 Fact_Stock_Price
    print("3. Đang nạp Fact_Stock_Price...")
    price_csv_path = os.path.join(data_dir, "Fact_Stock_Price.csv")
    df_price = pd.read_csv(price_csv_path).fillna(0.0)
    price_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "OpenPrice", "data_type": "Double"},
        {"name": "HighPrice", "data_type": "Double"},
        {"name": "LowPrice", "data_type": "Double"},
        {"name": "ClosePrice", "data_type": "Double"},
        {"name": "Volume", "data_type": "Int64"},
        {"name": "TradeValue_BVND", "data_type": "Double"},
        {"name": "PriceChange", "data_type": "Double"},
        {"name": "PriceChangePct", "data_type": "Double"}
    ]
    df_price_snap = df_price[df_price['DateKey'] >= 20250101]
    print(f"  -> Nhúng {len(df_price_snap):,} dòng gần nhất (tổng file CSV: {len(df_price):,} dòng)...")
    builder.add_table(
        name="Fact_Stock_Price",
        columns=price_cols,
        rows=df_price_snap.to_dict('records'),
        source_csv=price_csv_path
    )

    # 1.4 Fact_Foreign_Trading
    print("4. Đang nạp Fact_Foreign_Trading...")
    foreign_csv_path = os.path.join(data_dir, "Fact_Foreign_Trading.csv")
    df_foreign = pd.read_csv(foreign_csv_path).fillna(0.0)
    foreign_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "ForeignBuyVol", "data_type": "Int64"},
        {"name": "ForeignBuyVal_BVND", "data_type": "Double"},
        {"name": "ForeignSellVol", "data_type": "Int64"},
        {"name": "ForeignSellVal_BVND", "data_type": "Double"},
        {"name": "NetForeignVol", "data_type": "Int64"},
        {"name": "NetForeignVal_BVND", "data_type": "Double"}
    ]
    df_foreign_snap = df_foreign[df_foreign['DateKey'] >= 20250101]
    print(f"  -> Nhúng {len(df_foreign_snap):,} dòng gần nhất (tổng file CSV: {len(df_foreign):,} dòng)...")
    builder.add_table(
        name="Fact_Foreign_Trading",
        columns=foreign_cols,
        rows=df_foreign_snap.to_dict('records'),
        source_csv=foreign_csv_path
    )

    # 1.5 Fact_Financial_Summary
    print("5. Đang nạp Fact_Financial_Summary (40k+ kỳ BCTC từ IPO)...")
    df_fin = pd.read_csv(os.path.join(data_dir, "Fact_Financial_Summary.csv")).fillna(0.0)
    fin_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "Year", "data_type": "Int64"},
        {"name": "Quarter", "data_type": "Int64"},
        {"name": "Period", "data_type": "String"},
        {"name": "Revenue_BVND", "data_type": "Double"},
        {"name": "NetProfit_BVND", "data_type": "Double"},
        {"name": "CurrentAssets_BVND", "data_type": "Double"},
        {"name": "NonCurrentAssets_BVND", "data_type": "Double"},
        {"name": "TotalAssets_BVND", "data_type": "Double"},
        {"name": "TotalLiabilities_BVND", "data_type": "Double"},
        {"name": "Equity_BVND", "data_type": "Double"},
        {"name": "OperatingCashFlow_BVND", "data_type": "Double"}
    ]
    builder.add_table(
        name="Fact_Financial_Summary",
        columns=fin_cols,
        rows=df_fin.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Financial_Summary.csv")
    )

    # 1.6 Dim_Financial_Indicators
    print("6. Đang nạp Dim_Financial_Indicators (705 mã)...")
    df_ind = pd.read_csv(os.path.join(data_dir, "Dim_Financial_Indicators.csv")).fillna(0.0)
    ind_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "PE", "data_type": "Double"},
        {"name": "PB", "data_type": "Double"},
        {"name": "PS", "data_type": "Double"},
        {"name": "EPS", "data_type": "Double"},
        {"name": "ROE", "data_type": "Double"},
        {"name": "ROA", "data_type": "Double"},
        {"name": "NetMargin", "data_type": "Double"},
        {"name": "GrossMargin", "data_type": "Double"},
        {"name": "DebtToEquity", "data_type": "Double"},
        {"name": "CurrentRatio", "data_type": "Double"}
    ]
    builder.add_table(
        name="Dim_Financial_Indicators",
        columns=ind_cols,
        rows=df_ind.to_dict('records'),
        source_csv=os.path.join(data_dir, "Dim_Financial_Indicators.csv")
    )

    # 1.7 Fact_Dividends (Đầy đủ 2.375 dòng)
    print("7. Đang nạp Fact_Dividends (2,375 dòng cổ tức chi trả)...")
    df_div = pd.read_csv(os.path.join(data_dir, "Fact_Dividends.csv")).fillna(0.0)
    div_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "Year", "data_type": "Int64"},
        {"name": "CashDividend_VND", "data_type": "Double"},
        {"name": "StockDividend_Pct", "data_type": "Double"},
        {"name": "TotalAssets_BVND", "data_type": "Double"},
        {"name": "Equity_BVND", "data_type": "Double"}
    ]
    builder.add_table(
        name="Fact_Dividends",
        columns=div_cols,
        rows=df_div.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Dividends.csv")
    )

    # 1.8 Fact_Corporate_Events
    print("8. Đang nạp Fact_Corporate_Events (30k+ sự kiện)...")
    df_ev = pd.read_csv(os.path.join(data_dir, "Fact_Corporate_Events.csv"))
    df_ev['EventType'] = df_ev['EventType'].fillna('Khác').astype(str).str.strip()
    df_ev['EventDescription'] = df_ev['EventDescription'].fillna('Thông tin sự kiện').astype(str).str.strip()
    df_ev['Source'] = df_ev['Source'].fillna('Hệ thống').astype(str).str.strip()
    df_ev['Dividend'] = df_ev['Dividend'].fillna(0.0).astype(float)
    df_ev['Ratio'] = df_ev['Ratio'].fillna(0.0).astype(float)
    if 'DateKey' not in df_ev.columns:
        df_ev['DateKey'] = 20240101
    else:
        df_ev['DateKey'] = df_ev['DateKey'].fillna(20240101).astype(int)
    ev_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "EventDate", "data_type": "String"},
        {"name": "EventType", "data_type": "String"},
        {"name": "EventDescription", "data_type": "String"},
        {"name": "Dividend", "data_type": "Double"},
        {"name": "Ratio", "data_type": "Double"},
        {"name": "Source", "data_type": "String"}
    ]
    builder.add_table(
        name="Fact_Corporate_Events",
        columns=ev_cols,
        rows=df_ev.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Corporate_Events.csv")
    )

    # 1.9 Fact_Global_Macro (Vàng, Dầu, Tỷ giá, Chỉ số CK quốc tế)
    print("9. Đang nạp Fact_Global_Macro (12,629 dòng vĩ mô quốc tế)...")
    df_macro = pd.read_csv(os.path.join(data_dir, "Fact_Global_Macro.csv")).fillna(0.0)
    macro_cols = [
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "FullDate", "data_type": "String"},
        {"name": "Symbol", "data_type": "String"},
        {"name": "IndicatorName", "data_type": "String"},
        {"name": "ClosePrice", "data_type": "Double"}
    ]
    df_macro_snap = df_macro[df_macro['DateKey'] >= 20240101]
    builder.add_table(
        name="Fact_Global_Macro",
        columns=macro_cols,
        rows=df_macro_snap.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Global_Macro.csv")
    )

    # 1.10 Fact_Vietnam_Macro (GDP, CPI, FDI...)
    print("10. Đang nạp Fact_Vietnam_Macro (90 dòng chỉ số vĩ mô VN)...")
    df_vn_macro = pd.read_csv(os.path.join(data_dir, "Fact_Vietnam_Macro.csv")).fillna(0.0)
    vn_macro_cols = [
        {"name": "Year", "data_type": "Int64"},
        {"name": "Indicator", "data_type": "String"},
        {"name": "Value", "data_type": "Double"}
    ]
    builder.add_table(
        name="Fact_Vietnam_Macro",
        columns=vn_macro_cols,
        rows=df_vn_macro.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Vietnam_Macro.csv")
    )

    # =========================================================
    # 2. ADD RELATIONSHIPS (STAR SCHEMA)
    # =========================================================
    print("11. Đang thiết lập Star-Schema Relationships...")
    builder.add_relationship("Fact_Stock_Price", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Stock_Price", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Foreign_Trading", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Foreign_Trading", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Financial_Summary", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Dim_Financial_Indicators", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Dividends", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Corporate_Events", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Corporate_Events", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Global_Macro", "DateKey", "Dim_Date", "DateKey")

    # =========================================================
    # 3. ADD DAX MEASURES (TIẾNG VIỆT 100%)
    # =========================================================
    print("12. Đang tạo các DAX Measures phân tích (Tiếng Việt)...")
    # Giá & Khối lượng
    builder.add_measure("Fact_Stock_Price", "Tổng Giá Trị GD (Tỷ VNĐ)", "SUM(Fact_Stock_Price[TradeValue_BVND])")
    builder.add_measure("Fact_Stock_Price", "Tổng Khối Lượng (Triệu CP)", "DIVIDE(SUM(Fact_Stock_Price[Volume]), 1000000, 0)")
    builder.add_measure("Fact_Stock_Price", "Giá Đóng Cửa TB (VNĐ)", "AVERAGE(Fact_Stock_Price[ClosePrice])")
    builder.add_measure("Fact_Stock_Price", "Giá Cao Nhất (VNĐ)", "MAX(Fact_Stock_Price[HighPrice])")
    builder.add_measure("Fact_Stock_Price", "Giá Thấp Nhất (VNĐ)", "MIN(Fact_Stock_Price[LowPrice])")
    builder.add_measure("Fact_Stock_Price", "Tỷ Lệ Tăng Giảm TB (%)", "AVERAGE(Fact_Stock_Price[PriceChangePct])")
    builder.add_measure("Fact_Stock_Price", "Khối Lượng Khớp Lệnh TB", "AVERAGE(Fact_Stock_Price[Volume])")
    builder.add_measure("Fact_Stock_Price", "Số Mã Giao Dịch", "DISTINCTCOUNT(Fact_Stock_Price[Ticker])")
    
    # Doanh nghiệp
    builder.add_measure("Dim_Company", "Tổng Vốn Điều Lệ (Tỷ VNĐ)", "SUM(Dim_Company[CharterCapital_BVND])")
    
    # Khối ngoại
    builder.add_measure("Fact_Foreign_Trading", "Khối Ngoại Mua (Tỷ VNĐ)", "SUM(Fact_Foreign_Trading[ForeignBuyVal_BVND])")
    builder.add_measure("Fact_Foreign_Trading", "Khối Ngoại Bán (Tỷ VNĐ)", "SUM(Fact_Foreign_Trading[ForeignSellVal_BVND])")
    builder.add_measure("Fact_Foreign_Trading", "Khối Ngoại Mua Ròng (Tỷ VNĐ)", "SUM(Fact_Foreign_Trading[NetForeignVal_BVND])")
    builder.add_measure("Fact_Foreign_Trading", "Khối Ngoại Mua Ròng (Triệu CP)", "DIVIDE(SUM(Fact_Foreign_Trading[NetForeignVol]), 1000000, 0)")

    # Báo cáo tài chính
    builder.add_measure("Fact_Financial_Summary", "Tổng Doanh Thu (Tỷ VNĐ)", "SUM(Fact_Financial_Summary[Revenue_BVND])")
    builder.add_measure("Fact_Financial_Summary", "Tổng Lợi Nhuận Sau Thuế (Tỷ VNĐ)", "SUM(Fact_Financial_Summary[NetProfit_BVND])")
    builder.add_measure("Fact_Financial_Summary", "Tổng Tài Sản TB (Tỷ VNĐ)", "AVERAGE(Fact_Financial_Summary[TotalAssets_BVND])")
    builder.add_measure("Fact_Financial_Summary", "Vốn Chủ Sở Hữu TB (Tỷ VNĐ)", "AVERAGE(Fact_Financial_Summary[Equity_BVND])")
    
    # Định giá & Hiệu quả
    builder.add_measure("Dim_Financial_Indicators", "Chỉ Số P/E Trung Bình", "AVERAGE(Dim_Financial_Indicators[PE])")
    builder.add_measure("Dim_Financial_Indicators", "Chỉ Số P/B Trung Bình", "AVERAGE(Dim_Financial_Indicators[PB])")
    builder.add_measure("Dim_Financial_Indicators", "Chỉ Số ROE TB (%)", "AVERAGE(Dim_Financial_Indicators[ROE])")
    builder.add_measure("Dim_Financial_Indicators", "Chỉ Số ROA TB (%)", "AVERAGE(Dim_Financial_Indicators[ROA])")
    builder.add_measure("Dim_Financial_Indicators", "Biên Lãi Ròng TB (%)", "AVERAGE(Dim_Financial_Indicators[NetMargin])")
    builder.add_measure("Dim_Financial_Indicators", "Nợ / VCSH Trung Bình", "AVERAGE(Dim_Financial_Indicators[DebtToEquity])")

    # Cổ tức
    builder.add_measure("Fact_Dividends", "Tổng Cổ Tức Tiền Mặt (VNĐ)", "SUM(Fact_Dividends[CashDividend_VND])")
    builder.add_measure("Fact_Dividends", "Cổ Tức Tiền Mặt TB (VNĐ)", "AVERAGE(Fact_Dividends[CashDividend_VND])")
    builder.add_measure("Fact_Dividends", "Tỷ Lệ Cổ Tức Cổ Phiếu TB (%)", "AVERAGE(Fact_Dividends[StockDividend_Pct])")
    builder.add_measure("Fact_Dividends", "Số Mã Trả Cổ Tức", "DISTINCTCOUNT(Fact_Dividends[Ticker])")
    
    # Sự kiện doanh nghiệp
    builder.add_measure("Fact_Corporate_Events", "Tổng Số Sự Kiện", "COUNTROWS(Fact_Corporate_Events)")

    # Vĩ mô
    builder.add_measure("Fact_Global_Macro", "Giá Đóng Cửa Chỉ Số Vĩ Mô", "AVERAGE(Fact_Global_Macro[ClosePrice])")

    # =========================================================
    # 4. REPORT PAGES & VISUALS (6 SHEETS TIẾNG VIỆT HOÀN TOÀN)
    # =========================================================
    print("13. Đang thiết kế 6 Sheets trực quan hóa với tiêu đề tiếng Việt...")

    # ---------------------------------------------------------
    # SHEET 1: 📊 Tổng Quan Thị Trường & VN30
    # ---------------------------------------------------------
    builder.add_page(
        name="1. Tổng Quan Thị Trường",
        visuals=[
            {"type": "card", "name": "kpi_trade_val", "x": 20, "y": 20, "width": 230, "height": 110, "config": {"measure": "Tổng Giá Trị GD (Tỷ VNĐ)"}},
            {"type": "card", "name": "kpi_volume", "x": 270, "y": 20, "width": 230, "height": 110, "config": {"measure": "Tổng Khối Lượng (Triệu CP)"}},
            {"type": "card", "name": "kpi_avg_price", "x": 520, "y": 20, "width": 230, "height": 110, "config": {"measure": "Giá Đóng Cửa TB (VNĐ)"}},
            {"type": "card", "name": "kpi_capital", "x": 770, "y": 20, "width": 230, "height": 110, "config": {"measure": "Tổng Vốn Điều Lệ (Tỷ VNĐ)"}},
            {"type": "card", "name": "kpi_tickers", "x": 1020, "y": 20, "width": 230, "height": 110, "config": {"measure": "Số Mã Giao Dịch"}},
            
            # Left Slicers
            {"type": "slicer", "name": "slicer_vn30", "x": 20, "y": 150, "width": 230, "height": 110, "config": {"column": {"table": "Dim_Company", "column": "Is_VN30"}}},
            {"type": "slicer", "name": "slicer_exchange", "x": 20, "y": 270, "width": 230, "height": 110, "config": {"column": {"table": "Dim_Company", "column": "Exchange"}}},
            {"type": "slicer", "name": "slicer_industry", "x": 20, "y": 390, "width": 230, "height": 140, "config": {"column": {"table": "Dim_Company", "column": "Industry"}}},
            {"type": "slicer", "name": "slicer_ticker", "x": 20, "y": 540, "width": 230, "height": 150, "config": {"column": {"table": "Dim_Company", "column": "Ticker"}}},
            
            # Donut & Bar Chart
            {
                "type": "donutChart",
                "name": "donut_industry_val",
                "x": 270, "y": 150, "width": 460, "height": 260,
                "config": {
                    "category": {"table": "Dim_Company", "column": "Industry"},
                    "measure": "Tổng Giá Trị GD (Tỷ VNĐ)"
                },
                "objects": make_title("Cơ Cấu Giá Trị Giao Dịch Theo Nhóm Ngành")
            },
            {
                "type": "clusteredBarChart",
                "name": "bar_top_ticker_val",
                "x": 750, "y": 150, "width": 500, "height": 260,
                "config": {
                    "category": {"table": "Fact_Stock_Price", "column": "Ticker"},
                    "measure": "Tổng Giá Trị GD (Tỷ VNĐ)",
                    "sort": "Tổng Giá Trị GD (Tỷ VNĐ)"
                },
                "objects": make_title("Top Cổ Phiếu Có Thanh Khoản Giao Dịch Lớn Nhất")
            },
            
            # Detail Table
            {
                "type": "tableEx",
                "name": "tbl_company_summary",
                "x": 270, "y": 430, "width": 980, "height": 260,
                "config": {
                    "columns": [
                        {"table": "Dim_Company", "column": "Ticker"},
                        {"table": "Dim_Company", "column": "CompanyName"},
                        {"table": "Dim_Company", "column": "Exchange"},
                        {"table": "Dim_Company", "column": "Is_VN30"},
                        {"table": "Dim_Company", "column": "Industry"},
                        {"measure": "Giá Đóng Cửa TB (VNĐ)"},
                        {"measure": "Tổng Khối Lượng (Triệu CP)"},
                        {"measure": "Tổng Giá Trị GD (Tỷ VNĐ)"},
                        {"measure": "Chỉ Số P/E Trung Bình"},
                        {"measure": "Chỉ Số ROE TB (%)"}
                    ]
                },
                "objects": make_title("Danh Sách Chi Tiết Doanh Nghiệp Niêm Yết & Chỉ Số Cơ Bản")
            }
        ]
    )

    # ---------------------------------------------------------
    # SHEET 2: 📈 Biến Động Giá & Khối Lượng
    # ---------------------------------------------------------
    builder.add_page(
        name="2. Biến Động Giá & Khối Lượng",
        visuals=[
            {"type": "card", "name": "kpi_max_close", "x": 20, "y": 20, "width": 290, "height": 110, "config": {"measure": "Giá Cao Nhất (VNĐ)"}},
            {"type": "card", "name": "kpi_min_close", "x": 330, "y": 20, "width": 290, "height": 110, "config": {"measure": "Giá Thấp Nhất (VNĐ)"}},
            {"type": "card", "name": "kpi_avg_change", "x": 640, "y": 20, "width": 290, "height": 110, "config": {"measure": "Tỷ Lệ Tăng Giảm TB (%)"}},
            {"type": "card", "name": "kpi_avg_volume", "x": 950, "y": 20, "width": 290, "height": 110, "config": {"measure": "Khối Lượng Khớp Lệnh TB"}},

            # Left Slicers
            {"type": "slicer", "name": "slicer_p_vn30", "x": 20, "y": 150, "width": 220, "height": 110, "config": {"column": {"table": "Dim_Company", "column": "Is_VN30"}}},
            {"type": "slicer", "name": "slicer_price_ticker", "x": 20, "y": 270, "width": 220, "height": 200, "config": {"column": {"table": "Dim_Company", "column": "Ticker"}}},
            {"type": "slicer", "name": "slicer_price_year", "x": 20, "y": 480, "width": 220, "height": 210, "config": {"column": {"table": "Dim_Date", "column": "Year"}}},

            # Price Trend Line Chart
            {
                "type": "lineChart",
                "name": "line_close_trend",
                "x": 260, "y": 150, "width": 980, "height": 260,
                "config": {
                    "category": {"table": "Dim_Date", "column": "MonthYear"},
                    "measure": "Giá Đóng Cửa TB (VNĐ)"
                },
                "objects": make_title("Xu Hướng Diễn Biến Giá Đóng Cửa Bình Quân Theo Tháng")
            },
            # Volume Column Chart
            {
                "type": "clusteredColumnChart",
                "name": "col_volume_trend",
                "x": 260, "y": 430, "width": 580, "height": 260,
                "config": {
                    "category": {"table": "Dim_Date", "column": "MonthYear"},
                    "measure": "Tổng Khối Lượng (Triệu CP)"
                },
                "objects": make_title("Tổng Khối Lượng Khớp Lệnh Theo Tháng (Triệu CP)")
            },
            # Bar Chart: Trade Value Distribution
            {
                "type": "clusteredBarChart",
                "name": "bar_val_by_ticker",
                "x": 860, "y": 430, "width": 380, "height": 260,
                "config": {
                    "category": {"table": "Fact_Stock_Price", "column": "Ticker"},
                    "measure": "Tổng Giá Trị GD (Tỷ VNĐ)",
                    "sort": "Tổng Giá Trị GD (Tỷ VNĐ)"
                },
                "objects": make_title("Phân Bổ Giá Trị Giao Dịch Theo Cổ Phiếu")
            }
        ]
    )

    # ---------------------------------------------------------
    # SHEET 3: 🌐 Dòng Tiền Khối Ngoại
    # ---------------------------------------------------------
    builder.add_page(
        name="3. Dòng Tiền Khối Ngoại",
        visuals=[
            {"type": "card", "name": "kpi_f_buy_val", "x": 20, "y": 20, "width": 290, "height": 110, "config": {"measure": "Khối Ngoại Mua (Tỷ VNĐ)"}},
            {"type": "card", "name": "kpi_f_sell_val", "x": 330, "y": 20, "width": 290, "height": 110, "config": {"measure": "Khối Ngoại Bán (Tỷ VNĐ)"}},
            {"type": "card", "name": "kpi_f_net_val", "x": 640, "y": 20, "width": 290, "height": 110, "config": {"measure": "Khối Ngoại Mua Ròng (Tỷ VNĐ)"}},
            {"type": "card", "name": "kpi_f_net_vol", "x": 950, "y": 20, "width": 290, "height": 110, "config": {"measure": "Khối Ngoại Mua Ròng (Triệu CP)"}},

            # Left Slicers
            {"type": "slicer", "name": "slicer_f_vn30", "x": 20, "y": 150, "width": 220, "height": 110, "config": {"column": {"table": "Dim_Company", "column": "Is_VN30"}}},
            {"type": "slicer", "name": "slicer_f_ticker", "x": 20, "y": 270, "width": 220, "height": 200, "config": {"column": {"table": "Dim_Company", "column": "Ticker"}}},
            {"type": "slicer", "name": "slicer_f_year", "x": 20, "y": 480, "width": 220, "height": 210, "config": {"column": {"table": "Dim_Date", "column": "Year"}}},

            # Top Buy Bar Chart
            {
                "type": "clusteredBarChart",
                "name": "bar_f_top_buy",
                "x": 260, "y": 150, "width": 480, "height": 260,
                "config": {
                    "category": {"table": "Fact_Foreign_Trading", "column": "Ticker"},
                    "measure": "Khối Ngoại Mua (Tỷ VNĐ)",
                    "sort": "Khối Ngoại Mua (Tỷ VNĐ)"
                },
                "objects": make_title("Top Cổ Phiếu Được Khối Ngoại Mua Vào Nhiều Nhất")
            },
            # Top Sell Bar Chart
            {
                "type": "clusteredBarChart",
                "name": "bar_f_top_sell",
                "x": 760, "y": 150, "width": 480, "height": 260,
                "config": {
                    "category": {"table": "Fact_Foreign_Trading", "column": "Ticker"},
                    "measure": "Khối Ngoại Bán (Tỷ VNĐ)",
                    "sort": "Khối Ngoại Bán (Tỷ VNĐ)"
                },
                "objects": make_title("Top Cổ Phiếu Bị Khối Ngoại Bán Ra Nhiều Nhất")
            },
            # Net Value Trend Area/Line
            {
                "type": "areaChart",
                "name": "area_f_net_trend",
                "x": 260, "y": 430, "width": 580, "height": 260,
                "config": {
                    "category": {"table": "Dim_Date", "column": "MonthYear"},
                    "measure": "Khối Ngoại Mua Ròng (Tỷ VNĐ)"
                },
                "objects": make_title("Diễn Biến Giá Trị Mua / Bán Ròng Của Khối Ngoại Theo Tháng")
            },
            # Detail Table
            {
                "type": "tableEx",
                "name": "tbl_f_summary",
                "x": 860, "y": 430, "width": 380, "height": 260,
                "config": {
                    "columns": [
                        {"table": "Fact_Foreign_Trading", "column": "Ticker"},
                        {"measure": "Khối Ngoại Mua (Tỷ VNĐ)"},
                        {"measure": "Khối Ngoại Bán (Tỷ VNĐ)"},
                        {"measure": "Khối Ngoại Mua Ròng (Tỷ VNĐ)"}
                    ]
                },
                "objects": make_title("Bảng Tổng Hợp Khối Ngoại Chi Tiết Theo Mã")
            }
        ]
    )

    # ---------------------------------------------------------
    # SHEET 4: 📑 Sức Khỏe Tài Chính & Định Giá
    # ---------------------------------------------------------
    builder.add_page(
        name="4. Tài Chính & Định Giá",
        visuals=[
            {"type": "card", "name": "kpi_fin_rev", "x": 20, "y": 20, "width": 230, "height": 110, "config": {"measure": "Tổng Doanh Thu (Tỷ VNĐ)"}},
            {"type": "card", "name": "kpi_fin_profit", "x": 270, "y": 20, "width": 230, "height": 110, "config": {"measure": "Tổng Lợi Nhuận Sau Thuế (Tỷ VNĐ)"}},
            {"type": "card", "name": "kpi_fin_pe", "x": 520, "y": 20, "width": 230, "height": 110, "config": {"measure": "Chỉ Số P/E Trung Bình"}},
            {"type": "card", "name": "kpi_fin_pb", "x": 770, "y": 20, "width": 230, "height": 110, "config": {"measure": "Chỉ Số P/B Trung Bình"}},
            {"type": "card", "name": "kpi_fin_roe", "x": 1020, "y": 20, "width": 230, "height": 110, "config": {"measure": "Chỉ Số ROE TB (%)"}},

            # Left Slicers
            {"type": "slicer", "name": "slicer_fin_vn30", "x": 20, "y": 150, "width": 230, "height": 110, "config": {"column": {"table": "Dim_Company", "column": "Is_VN30"}}},
            {"type": "slicer", "name": "slicer_fin_ind", "x": 20, "y": 270, "width": 230, "height": 200, "config": {"column": {"table": "Dim_Company", "column": "Industry"}}},
            {"type": "slicer", "name": "slicer_fin_year", "x": 20, "y": 480, "width": 230, "height": 210, "config": {"column": {"table": "Fact_Financial_Summary", "column": "Year"}}},

            # Multi-Y Revenue & Profit Chart
            {
                "type": "clusteredColumnChart",
                "name": "col_fin_growth",
                "x": 270, "y": 150, "width": 580, "height": 260,
                "config": {
                    "roles": {
                        "Category": [{"table": "Fact_Financial_Summary", "column": "Year"}],
                        "Y": [{"measure": "Tổng Doanh Thu (Tỷ VNĐ)"}, {"measure": "Tổng Lợi Nhuận Sau Thuế (Tỷ VNĐ)"}]
                    }
                },
                "objects": make_title("Tăng Trưởng Doanh Thu và Lợi Nhuận Sau Thuế Qua Các Năm")
            },
            # Top Profit Bar Chart
            {
                "type": "clusteredBarChart",
                "name": "bar_top_profit_tickers",
                "x": 870, "y": 150, "width": 380, "height": 260,
                "config": {
                    "category": {"table": "Fact_Financial_Summary", "column": "Ticker"},
                    "measure": "Tổng Lợi Nhuận Sau Thuế (Tỷ VNĐ)",
                    "sort": "Tổng Lợi Nhuận Sau Thuế (Tỷ VNĐ)"
                },
                "objects": make_title("Top Doanh Nghiệp Có Lợi Nhuận Sau Thuế Cao Nhất")
            },
            # Asset structure donut
            {
                "type": "donutChart",
                "name": "donut_asset_by_industry",
                "x": 270, "y": 430, "width": 460, "height": 260,
                "config": {
                    "category": {"table": "Dim_Company", "column": "Industry"},
                    "measure": "Tổng Tài Sản TB (Tỷ VNĐ)"
                },
                "objects": make_title("Cơ Cấu Tổng Tài Sản Theo Nhóm Ngành")
            },
            # Valuation detail table
            {
                "type": "tableEx",
                "name": "tbl_valuation_ranking",
                "x": 750, "y": 430, "width": 500, "height": 260,
                "config": {
                    "columns": [
                        {"table": "Dim_Financial_Indicators", "column": "Ticker"},
                        {"measure": "Chỉ Số P/E Trung Bình"},
                        {"measure": "Chỉ Số P/B Trung Bình"},
                        {"measure": "Chỉ Số ROE TB (%)"},
                        {"measure": "Chỉ Số ROA TB (%)"},
                        {"measure": "Biên Lãi Ròng TB (%)"},
                        {"measure": "Nợ / VCSH Trung Bình"}
                    ]
                },
                "objects": make_title("Bảng Định Giá & Tỷ Suất Sinh Lời Theo Cổ Phiếu")
            }
        ]
    )

    # ---------------------------------------------------------
    # SHEET 5: 🎁 Cổ Tức & Sự Kiện Doanh Nghiệp (Đầy đủ dữ liệu)
    # ---------------------------------------------------------
    builder.add_page(
        name="5. Cổ Tức & Sự Kiện",
        visuals=[
            {"type": "card", "name": "kpi_div_total", "x": 20, "y": 20, "width": 290, "height": 110, "config": {"measure": "Tổng Cổ Tức Tiền Mặt (VNĐ)"}},
            {"type": "card", "name": "kpi_div_avg", "x": 330, "y": 20, "width": 290, "height": 110, "config": {"measure": "Cổ Tức Tiền Mặt TB (VNĐ)"}},
            {"type": "card", "name": "kpi_ev_count", "x": 640, "y": 20, "width": 290, "height": 110, "config": {"measure": "Tổng Số Sự Kiện"}},
            {"type": "card", "name": "kpi_div_tickers", "x": 950, "y": 20, "width": 290, "height": 110, "config": {"measure": "Số Mã Trả Cổ Tức"}},

            # Left Slicers
            {"type": "slicer", "name": "slicer_ev_vn30", "x": 20, "y": 150, "width": 220, "height": 110, "config": {"column": {"table": "Dim_Company", "column": "Is_VN30"}}},
            {"type": "slicer", "name": "slicer_ev_ticker", "x": 20, "y": 270, "width": 220, "height": 200, "config": {"column": {"table": "Dim_Company", "column": "Ticker"}}},
            {"type": "slicer", "name": "slicer_ev_type", "x": 20, "y": 480, "width": 220, "height": 210, "config": {"column": {"table": "Fact_Corporate_Events", "column": "EventType"}}},

            # Top Dividend Bar Chart
            {
                "type": "clusteredBarChart",
                "name": "bar_top_dividend_tickers",
                "x": 260, "y": 150, "width": 480, "height": 260,
                "config": {
                    "category": {"table": "Fact_Dividends", "column": "Ticker"},
                    "measure": "Tổng Cổ Tức Tiền Mặt (VNĐ)",
                    "sort": "Tổng Cổ Tức Tiền Mặt (VNĐ)"
                },
                "objects": make_title("Top Doanh Nghiệp Trả Cổ Tức Tiền Mặt Cao Nhất (VNĐ/CP)")
            },
            # Dividend History Column Chart
            {
                "type": "clusteredColumnChart",
                "name": "col_dividend_by_year",
                "x": 760, "y": 150, "width": 480, "height": 260,
                "config": {
                    "category": {"table": "Fact_Dividends", "column": "Year"},
                    "measure": "Cổ Tức Tiền Mặt TB (VNĐ)"
                },
                "objects": make_title("Lịch Sử Mức Chi Trả Cổ Tức Tiền Mặt Bình Quân Qua Các Năm")
            },
            # Events Detail Table
            {
                "type": "tableEx",
                "name": "tbl_corporate_events",
                "x": 260, "y": 430, "width": 980, "height": 260,
                "config": {
                    "columns": [
                        {"table": "Fact_Corporate_Events", "column": "Ticker"},
                        {"table": "Fact_Corporate_Events", "column": "EventDate"},
                        {"table": "Fact_Corporate_Events", "column": "EventType"},
                        {"table": "Fact_Corporate_Events", "column": "EventDescription"},
                        {"table": "Fact_Corporate_Events", "column": "Source"}
                    ]
                },
                "objects": make_title("Nhật Ký Sự Kiện Doanh Nghiệp, ĐHCĐ & Lịch Chốt Quyền")
            }
        ]
    )

    # ---------------------------------------------------------
    # SHEET 6: 🌍 Kinh Tế Vĩ Mô & Thị Trường Quốc Tế (MỚI)
    # ---------------------------------------------------------
    builder.add_page(
        name="6. Vĩ Mô & Quốc Tế",
        visuals=[
            {"type": "card", "name": "kpi_macro_avg", "x": 20, "y": 20, "width": 380, "height": 110, "config": {"measure": "Giá Đóng Cửa Chỉ Số Vĩ Mô"}},
            
            # Left Slicers
            {"type": "slicer", "name": "slicer_macro_ind", "x": 20, "y": 150, "width": 220, "height": 260, "config": {"column": {"table": "Fact_Global_Macro", "column": "IndicatorName"}}},
            {"type": "slicer", "name": "slicer_macro_year", "x": 20, "y": 430, "width": 220, "height": 260, "config": {"column": {"table": "Dim_Date", "column": "Year"}}},

            # Macro Trend Line Chart
            {
                "type": "lineChart",
                "name": "line_macro_trend",
                "x": 260, "y": 150, "width": 980, "height": 260,
                "config": {
                    "category": {"table": "Fact_Global_Macro", "column": "FullDate"},
                    "measure": "Giá Đóng Cửa Chỉ Số Vĩ Mô"
                },
                "objects": make_title("Biến Động Giá Hàng Hóa, Tỷ Giá Ngoại Tệ & Chỉ Số Chứng Khoán Toàn Cầu")
            },
            # Macro Detail Table
            {
                "type": "tableEx",
                "name": "tbl_macro_detail",
                "x": 260, "y": 430, "width": 980, "height": 260,
                "config": {
                    "columns": [
                        {"table": "Fact_Global_Macro", "column": "FullDate"},
                        {"table": "Fact_Global_Macro", "column": "Symbol"},
                        {"table": "Fact_Global_Macro", "column": "IndicatorName"},
                        {"measure": "Giá Đóng Cửa Chỉ Số Vĩ Mô"}
                    ]
                },
                "objects": make_title("Bảng Chi Tiết Chỉ Số Vĩ Mô Toàn Cầu (Vàng, Dầu WTI, USD/VND, S&P 500...)")
            }
        ]
    )

    # =========================================================
    # 5. COMPILE & SAVE NATIVE PBIX
    # =========================================================
    print("14. Đang đóng gói và lưu file PBIX native...")
    builder.save(output_pbix)
    
    size_mb = os.path.getsize(output_pbix) / (1024 * 1024)
    print(f"\n🎉 TẠO THÀNH CÔNG FILE POWER BI: {output_pbix}")
    print(f"📊 Dung lượng file: {size_mb:.2f} MB")
    print(f"⏱️ Tổng thời gian thực hiện: {time.time() - t_start:.2f} giây")

if __name__ == "__main__":
    build_powerbi_report()
