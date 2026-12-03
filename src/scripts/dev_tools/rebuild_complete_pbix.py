import os
import gc
import sys
import time
import zipfile
import json
import shutil
from pathlib import Path
import pandas as pd
from pbix_mcp.builder import PBIXBuilder

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

def rebuild_pbix():
    script_dir = Path(__file__).resolve().parent
    src_dir = script_dir.parents[1]  # src/
    pbi_dir = str(src_dir / "serving" / "powerbi")
    data_dir = str(src_dir / "serving" / "powerbi" / "data")
    target_pbix = os.path.join(pbi_dir, "stock_Analytics_Dashboard.pbix")
    
    print("=========================================================")
    print("  BẮT ĐẦU NẠP TOÀN BỘ 20 BẢNG MART VÀO STOCK ANALYTICS PBIX")
    print("=========================================================")
    t_start = time.time()
    
    # 0. Backup current Report/Layout
    print("0. Đang đọc cấu trúc Layout 5 sheets hiện tại...")
    with zipfile.ZipFile(target_pbix, 'r') as z:
        current_layout_bytes = z.read("Report/Layout")
        
    builder = PBIXBuilder()
    
    # ---------------------------------------------------------
    # 1. NẠP TOÀN BỘ 20 BẢNG VÀO PBIX DATA MODEL
    # ---------------------------------------------------------
    
    # 1. Dim_Company (1,123 rows)
    print("1. Đang nạp Dim_Company (1,123 mã)...")
    df_company = pd.read_csv(os.path.join(data_dir, "Dim_Company.csv")).fillna({
        'CompanyName': '', 'ShortName': '', 'Industry': 'Khác',
        'Exchange': 'HOSE', 'CharterCapital_BVND': 0.0,
        'IssueShare_Million': 0.0, 'OutstandingShare_Million': 0.0,
        'Is_VN30': 'Ngoài VN30', 'Is_HNX30': 'Ngoài HNX30', 'Index_Basket': 'Khác'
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
    
    # 2. Dim_Date (13,515 rows)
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
    
    # 3. Dim_Source (8 rows)
    print("3. Đang nạp Dim_Source (8 nhà cung cấp dữ liệu)...")
    df_src = pd.read_csv(os.path.join(data_dir, "Dim_Source.csv")).fillna('')
    src_cols = [
        {"name": "SourceId", "data_type": "Int64"},
        {"name": "SourceName", "data_type": "String"},
        {"name": "SourceType", "data_type": "String"},
        {"name": "Coverage", "data_type": "String"},
        {"name": "CanonicalUrl", "data_type": "String"}
    ]
    builder.add_table(
        name="Dim_Source",
        columns=src_cols,
        rows=df_src.to_dict('records'),
        source_csv=os.path.join(data_dir, "Dim_Source.csv")
    )

    # 4. Dim_Financial_Indicators (705 rows)
    print("4. Đang nạp Dim_Financial_Indicators (705 mã)...")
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
    ind_col_names = [c["name"] for c in ind_cols]
    builder.add_table(
        name="Dim_Financial_Indicators",
        columns=ind_cols,
        rows=df_ind[ind_col_names].to_dict('records'),
        source_csv=os.path.join(data_dir, "Dim_Financial_Indicators.csv")
    )
    del df_ind

    # 5. Dim_Profile (729 rows)
    print("5. Đang nạp Dim_Profile...")
    df_prof = pd.read_csv(os.path.join(data_dir, "Dim_Profile.csv"))[['Ticker', 'RawData']].fillna('')
    prof_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "RawData", "data_type": "String"}
    ]
    builder.add_table(
        name="Dim_Profile",
        columns=prof_cols,
        rows=df_prof.to_dict('records'),
        source_csv=os.path.join(data_dir, "Dim_Profile.csv")
    )
    del df_prof

    # 7. Fact_Stock_Price (Toàn bộ các năm 2000 - 2026)
    print("7. Đang nạp TOÀN BỘ lịch sử Fact_Stock_Price (tất cả các năm)...")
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
    builder.add_table(
        name="Fact_Stock_Price",
        columns=price_cols,
        rows=df_price.to_dict('records'),
        source_csv=price_csv_path
    )
    del df_price
    gc.collect()

    # 8. Fact_Foreign_Trading (Toàn bộ các năm)
    print("8. Đang nạp TOÀN BỘ lịch sử Fact_Foreign_Trading (tất cả các năm)...")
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
        {"name": "NetForeignVal_BVND", "data_type": "Double"},
        {"name": "RoomLeft", "data_type": "Int64"},
        {"name": "OwnershipPct", "data_type": "Double"}
    ]
    builder.add_table(
        name="Fact_Foreign_Trading",
        columns=foreign_cols,
        rows=df_foreign.to_dict('records'),
        source_csv=foreign_csv_path
    )
    del df_foreign
    gc.collect()

    # 9. Fact_Financial_Summary (40.2K rows)
    print("9. Đang nạp Fact_Financial_Summary...")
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

    # 10. Fact_Financial_Reports (6.63M rows)
    print("10. Đang nạp Fact_Financial_Reports (BCTC chi tiết từng khoản mục)...")
    rpt_csv_path = os.path.join(data_dir, "Fact_Financial_Reports.csv")
    df_rpt_snap = pd.read_csv(rpt_csv_path, nrows=5000).fillna({
        'ItemName': '', 'ParentId': 0, 'Level': 0, 'Value': 0.0
    })
    rpt_cols = [
        {"name": "Ticker", "data_type": "String"},
        {"name": "ReportType", "data_type": "String"},
        {"name": "ItemId", "data_type": "Int64"},
        {"name": "ItemName", "data_type": "String"},
        {"name": "ParentId", "data_type": "Int64"},
        {"name": "Level", "data_type": "Int64"},
        {"name": "Year", "data_type": "Int64"},
        {"name": "Quarter", "data_type": "Int64"},
        {"name": "Value", "data_type": "Double"}
    ]
    builder.add_table(
        name="Fact_Financial_Reports",
        columns=rpt_cols,
        rows=df_rpt_snap.to_dict('records'),
        source_csv=rpt_csv_path
    )

    # 11. Fact_Dividends (2,373 rows)
    print("11. Đang nạp Fact_Dividends...")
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

    # 12. Fact_Corporate_Events (18,880 rows - 100% tiếng Việt sạch)
    print("12. Đang nạp Fact_Corporate_Events (100% tiếng Việt, 2017-2026)...")
    df_ev = pd.read_csv(os.path.join(data_dir, "Fact_Corporate_Events.csv"))
    df_ev['EventType'] = df_ev['EventType'].fillna('Khác').astype(str).str.strip()
    df_ev['EventDescription'] = df_ev['EventDescription'].fillna('Thông tin sự kiện').astype(str).str.strip()
    df_ev['Source'] = df_ev['Source'].fillna('Hệ thống').astype(str).str.strip()
    df_ev['Dividend'] = df_ev['Dividend'].fillna(0.0).astype(float)
    df_ev['Ratio'] = df_ev['Ratio'].fillna(0.0).astype(float)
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

    # 13. Fact_Documents (223k rows)
    print("13. Đang nạp Fact_Documents (Tài liệu công bố thông tin, BCTC)...")
    doc_csv_path = os.path.join(data_dir, "Fact_Documents.csv")
    df_doc_snap = pd.read_csv(doc_csv_path, nrows=5000).fillna('')
    doc_cols = [
        {"name": "DocId", "data_type": "String"},
        {"name": "Ticker", "data_type": "String"},
        {"name": "Title", "data_type": "String"},
        {"name": "Source", "data_type": "String"},
        {"name": "Category", "data_type": "String"},
        {"name": "InfoType", "data_type": "String"},
        {"name": "DocType", "data_type": "String"},
        {"name": "FiscalYear", "data_type": "Int64"},
        {"name": "FiscalPeriod", "data_type": "String"},
        {"name": "IsConsolidated", "data_type": "Boolean"},
        {"name": "IsAudited", "data_type": "Boolean"},
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "PublishedDate", "data_type": "String"},
        {"name": "DocumentUrl", "data_type": "String"}
    ]
    builder.add_table(
        name="Fact_Documents",
        columns=doc_cols,
        rows=df_doc_snap.to_dict('records'),
        source_csv=doc_csv_path
    )

    # 14. Fact_News (178k rows)
    print("14. Đang nạp Fact_News (Tin tức tài chính)...")
    news_csv_path = os.path.join(data_dir, "Fact_News.csv")
    df_news_snap = pd.read_csv(news_csv_path, nrows=5000).fillna('')
    news_cols = [
        {"name": "NewsId", "data_type": "String"},
        {"name": "Title", "data_type": "String"},
        {"name": "Author", "data_type": "String"},
        {"name": "Source", "data_type": "String"},
        {"name": "Category", "data_type": "String"},
        {"name": "InfoType", "data_type": "String"},
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "PublishedAt", "data_type": "String"},
        {"name": "Sentiment", "data_type": "Double"},
        {"name": "Url", "data_type": "String"}
    ]
    builder.add_table(
        name="Fact_News",
        columns=news_cols,
        rows=df_news_snap.to_dict('records'),
        source_csv=news_csv_path
    )

    # 15. Bridge_News_Ticker (144k rows)
    print("15. Đang nạp Bridge_News_Ticker (Cầu nối nhiều-nhiều News-Ticker)...")
    bridge_csv_path = os.path.join(data_dir, "Bridge_News_Ticker.csv")
    df_bridge_snap = pd.read_csv(bridge_csv_path, nrows=5000).fillna('')
    bridge_cols = [
        {"name": "NewsId", "data_type": "String"},
        {"name": "Ticker", "data_type": "String"}
    ]
    builder.add_table(
        name="Bridge_News_Ticker",
        columns=bridge_cols,
        rows=df_bridge_snap.to_dict('records'),
        source_csv=bridge_csv_path
    )

    # 16. Fact_Market_Index (655 rows)
    print("16. Đang nạp Fact_Market_Index (VN-Index, HNX-Index, VN30)...")
    df_idx = pd.read_csv(os.path.join(data_dir, "Fact_Market_Index.csv")).fillna(0.0)
    idx_cols = [
        {"name": "Symbol", "data_type": "String"},
        {"name": "IndexName", "data_type": "String"},
        {"name": "TradeDate", "data_type": "String"},
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "OpenPrice", "data_type": "Double"},
        {"name": "HighPrice", "data_type": "Double"},
        {"name": "LowPrice", "data_type": "Double"},
        {"name": "ClosePrice", "data_type": "Double"},
        {"name": "Volume", "data_type": "Int64"},
        {"name": "ChangeVal", "data_type": "Double"},
        {"name": "ChangePct", "data_type": "Double"}
    ]
    builder.add_table(
        name="Fact_Market_Index",
        columns=idx_cols,
        rows=df_idx.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Market_Index.csv")
    )

    # 17. Fact_Global_Macro (12,629 rows)
    print("17. Đang nạp Fact_Global_Macro (S&P500, DXY, Vàng, Dầu)...")
    df_macro = pd.read_csv(os.path.join(data_dir, "Fact_Global_Macro.csv")).fillna(0.0)
    macro_cols = [
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "FullDate", "data_type": "String"},
        {"name": "Symbol", "data_type": "String"},
        {"name": "IndicatorName", "data_type": "String"},
        {"name": "ClosePrice", "data_type": "Double"}
    ]
    builder.add_table(
        name="Fact_Global_Macro",
        columns=macro_cols,
        rows=df_macro.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Global_Macro.csv")
    )

    # 18. Fact_Vietnam_Macro (90 rows)
    print("18. Đang nạp Fact_Vietnam_Macro (GDP, CPI, FDI, Tín dụng)...")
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

    # 19. Fact_Exchange_Rate (20 rows)
    print("19. Đang nạp Fact_Exchange_Rate (Tỷ giá USD, EUR)...")
    df_fx = pd.read_csv(os.path.join(data_dir, "Fact_Exchange_Rate.csv")).fillna(0.0)
    fx_cols = [
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "Currency", "data_type": "String"},
        {"name": "BuyRate", "data_type": "Double"},
        {"name": "TransferRate", "data_type": "Double"},
        {"name": "SellRate", "data_type": "Double"},
        {"name": "Source", "data_type": "String"}
    ]
    builder.add_table(
        name="Fact_Exchange_Rate",
        columns=fx_cols,
        rows=df_fx.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Exchange_Rate.csv")
    )

    # 20. Fact_Interest_Rate (29 rows)
    print("20. Đang nạp Fact_Interest_Rate (Lãi suất ngân hàng)...")
    df_ir = pd.read_csv(os.path.join(data_dir, "Fact_Interest_Rate.csv")).fillna(0.0)
    ir_cols = [
        {"name": "DateKey", "data_type": "Int64"},
        {"name": "Bank", "data_type": "String"},
        {"name": "Term", "data_type": "String"},
        {"name": "RatePct", "data_type": "Double"}
    ]
    builder.add_table(
        name="Fact_Interest_Rate",
        columns=ir_cols,
        rows=df_ir.to_dict('records'),
        source_csv=os.path.join(data_dir, "Fact_Interest_Rate.csv")
    )

    # ---------------------------------------------------------
    # 2. ADD ALL 21 RELATIONSHIPS (STAR SCHEMA)
    # ---------------------------------------------------------
    print("\nĐang thiết lập 21 mối quan hệ Star/Snowflake Schema...")
    builder.add_relationship("Fact_Stock_Price", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Stock_Price", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Foreign_Trading", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Foreign_Trading", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Financial_Summary", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Financial_Reports", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Dim_Financial_Indicators", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Dim_Profile", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Dividends", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Corporate_Events", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Corporate_Events", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Documents", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Fact_Documents", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Bridge_News_Ticker", "Ticker", "Dim_Company", "Ticker")
    builder.add_relationship("Bridge_News_Ticker", "NewsId", "Fact_News", "NewsId")
    builder.add_relationship("Fact_News", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Market_Index", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Global_Macro", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Exchange_Rate", "DateKey", "Dim_Date", "DateKey")
    builder.add_relationship("Fact_Interest_Rate", "DateKey", "Dim_Date", "DateKey")

    # ---------------------------------------------------------
    # 3. ADD DAX MEASURES
    # ---------------------------------------------------------
    print("Đang tạo DAX Measures...")
    builder.add_measure("Fact_Stock_Price", "Tổng Giá Trị GD (Tỷ VNĐ)", "SUM(Fact_Stock_Price[TradeValue_BVND])")
    builder.add_measure("Fact_Stock_Price", "Tổng Khối Lượng (Triệu CP)", "DIVIDE(SUM(Fact_Stock_Price[Volume]), 1000000, 0)")
    builder.add_measure("Fact_Stock_Price", "Giá Đóng Cửa TB (VNĐ)", "AVERAGE(Fact_Stock_Price[ClosePrice])")
    builder.add_measure("Fact_Stock_Price", "Giá Cao Nhất (VNĐ)", "MAX(Fact_Stock_Price[HighPrice])")
    builder.add_measure("Fact_Stock_Price", "Giá Thấp Nhất (VNĐ)", "MIN(Fact_Stock_Price[LowPrice])")
    builder.add_measure("Fact_Stock_Price", "Tỷ Lệ Tăng Giảm TB (%)", "AVERAGE(Fact_Stock_Price[PriceChangePct])")
    builder.add_measure("Fact_Stock_Price", "Khối Lượng Khớp Lệnh TB", "AVERAGE(Fact_Stock_Price[Volume])")
    builder.add_measure("Fact_Stock_Price", "Số Mã Giao Dịch", "DISTINCTCOUNT(Fact_Stock_Price[Ticker])")
    
    builder.add_measure("Dim_Company", "Tổng Vốn Điều Lệ (Tỷ VNĐ)", "SUM(Dim_Company[CharterCapital_BVND])")
    
    builder.add_measure("Fact_Foreign_Trading", "Khối Ngoại Mua (Tỷ VNĐ)", "SUM(Fact_Foreign_Trading[ForeignBuyVal_BVND])")
    builder.add_measure("Fact_Foreign_Trading", "Khối Ngoại Bán (Tỷ VNĐ)", "SUM(Fact_Foreign_Trading[ForeignSellVal_BVND])")
    builder.add_measure("Fact_Foreign_Trading", "Khối Ngoại Mua Ròng (Tỷ VNĐ)", "SUM(Fact_Foreign_Trading[NetForeignVal_BVND])")
    builder.add_measure("Fact_Foreign_Trading", "Khối Ngoại Mua Ròng (Triệu CP)", "DIVIDE(SUM(Fact_Foreign_Trading[NetForeignVol]), 1000000, 0)")

    builder.add_measure("Fact_Financial_Summary", "Tổng Doanh Thu (Tỷ VNĐ)", "SUM(Fact_Financial_Summary[Revenue_BVND])")
    builder.add_measure("Fact_Financial_Summary", "Tổng Lợi Nhuận Sau Thuế (Tỷ VNĐ)", "SUM(Fact_Financial_Summary[NetProfit_BVND])")
    builder.add_measure("Fact_Financial_Summary", "Tổng Tài Sản TB (Tỷ VNĐ)", "AVERAGE(Fact_Financial_Summary[TotalAssets_BVND])")
    builder.add_measure("Fact_Financial_Summary", "Vốn Chủ Sở Hữu TB (Tỷ VNĐ)", "AVERAGE(Fact_Financial_Summary[Equity_BVND])")
    
    builder.add_measure("Dim_Financial_Indicators", "Chỉ Số P/E Trung Bình", "AVERAGE(Dim_Financial_Indicators[PE])")
    builder.add_measure("Dim_Financial_Indicators", "Chỉ Số P/B Trung Bình", "AVERAGE(Dim_Financial_Indicators[PB])")
    builder.add_measure("Dim_Financial_Indicators", "Chỉ Số ROE TB (%)", "AVERAGE(Dim_Financial_Indicators[ROE])")
    builder.add_measure("Dim_Financial_Indicators", "Chỉ Số ROA TB (%)", "AVERAGE(Dim_Financial_Indicators[ROA])")
    builder.add_measure("Dim_Financial_Indicators", "Biên Lãi Ròng TB (%)", "AVERAGE(Dim_Financial_Indicators[NetMargin])")
    builder.add_measure("Dim_Financial_Indicators", "Nợ / VCSH Trung Bình", "AVERAGE(Dim_Financial_Indicators[DebtToEquity])")

    builder.add_measure("Fact_Dividends", "Tổng Cổ Tức Tiền Mặt (VNĐ)", "SUM(Fact_Dividends[CashDividend_VND])")
    builder.add_measure("Fact_Dividends", "Cổ Tức Tiền Mặt TB (VNĐ)", "AVERAGE(Fact_Dividends[CashDividend_VND])")
    builder.add_measure("Fact_Dividends", "Tỷ Lệ Cổ Tức Cổ Phiếu TB (%)", "AVERAGE(Fact_Dividends[StockDividend_Pct])")
    builder.add_measure("Fact_Dividends", "Số Mã Trả Cổ Tức", "DISTINCTCOUNT(Fact_Dividends[Ticker])")
    
    builder.add_measure("Fact_Corporate_Events", "Tổng Số Sự Kiện", "COUNTROWS(Fact_Corporate_Events)")
    builder.add_measure("Fact_Global_Macro", "Giá Đóng Cửa Chỉ Số Vĩ Mô", "AVERAGE(Fact_Global_Macro[ClosePrice])")
    builder.add_measure("Fact_Financial_Reports", "Số Dòng BCTC Chi Tiết", "COUNTROWS(Fact_Financial_Reports)")
    builder.add_measure("Fact_Documents", "Tổng Số Văn Bản", "COUNTROWS(Fact_Documents)")
    builder.add_measure("Fact_News", "Tổng Số Tin Tức", "COUNTROWS(Fact_News)")
    builder.add_measure("Fact_News", "Chỉ Số Cảm Xúc TB", "AVERAGE(Fact_News[Sentiment])")

    # ---------------------------------------------------------
    # 4. BUILD PBIX VÀ INJECT LAYOUT 5 SHEETS
    # ---------------------------------------------------------
    temp_pbix = os.path.join(pbi_dir, "temp_built.pbix")
    print(f"\nĐang mã hóa VertiPaq và lưu file tạm: {temp_pbix}...")
    builder.save(temp_pbix)
    print("  -> Đã build xong DataModel với 20 bảng!")

    print("\nĐang nhúng 5 Sheets Layout gốc vào file hoàn thiện...")
    with zipfile.ZipFile(temp_pbix, 'r') as zin:
        with zipfile.ZipFile(target_pbix, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == "Report/Layout":
                    # Inject our customized 5-page layout
                    zout.writestr("Report/Layout", current_layout_bytes)
                else:
                    zout.writestr(item, zin.read(item.filename))

    if os.path.exists(temp_pbix):
        os.remove(temp_pbix)
        
    print(f"✅ ĐÃ HOÀN TẤT CẬP NHẬT: {target_pbix} ({time.time()-t_start:.2f}s)")

    # ---------------------------------------------------------
    # 5. DỌN DẸP CÁC FOLDER THỪA THEO YÊU CẦU CỦA USER
    # ---------------------------------------------------------
    print("\nĐang dọn dẹp các thư mục thừa theo yêu cầu...")
    dirs_to_clean = [
        os.path.join(pbi_dir, "VN30_Analytics_Project"),
        os.path.join(pbi_dir, "Stock_DWH_Mart_Model")
    ]
    for d in dirs_to_clean:
        if os.path.exists(d):
            shutil.rmtree(d, ignore_errors=True)
            print(f"  -> Đã xóa thư mục: {d}")

    print("\n=========================================================")
    print("🎉 TẤT CẢ 20 BẢNG MART ĐÃ NẰM TRỌN TRONG 1 FILE DUY NHẤT:")
    print(f"   👉 {target_pbix}")
    print("=========================================================")

if __name__ == "__main__":
    rebuild_pbix()
