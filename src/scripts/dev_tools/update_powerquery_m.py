import os
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
pbi_dir = os.path.join(base_dir, "serving", "powerbi")
out_path = os.path.join(pbi_dir, "PowerQuery_ETL.m")

content = """// ==============================================================================
// POWER QUERY (M) ETL SCRIPTS CHO TOÀN BỘ 20 BẢNG TẦNG MART (KHO DỮ LIỆU CHỨNG KHOÁN)
// Đường dẫn thư mục dữ liệu mặc định: d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\
// ==============================================================================

// 1. Dim_Company (1.123 doanh nghiệp niêm yết HOSE, HNX, UPCOM, VN30, HNX30)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Dim_Company.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"CompanyName", type text}, {"ShortName", type text},
        {"Industry", type text}, {"Exchange", type text}, {"CharterCapital_BVND", type number},
        {"IssueShare_Million", type number}, {"OutstandingShare_Million", type number},
        {"Is_VN30", type text}, {"Is_HNX30", type text}, {"Index_Basket", type text}
    })
in
    #"Changed Type"


// 2. Dim_Date (13.515 ngày chuẩn hóa từ 2000 - 2036)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Dim_Date.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"DateKey", Int64.Type}, {"Date", type text}, {"Year", Int64.Type},
        {"Quarter", type text}, {"Month", Int64.Type}, {"Day", Int64.Type},
        {"MonthYear", type text}, {"YearQuarter", type text}, {"DayOfWeek", type text},
        {"IsWeekend", type logical}
    })
in
    #"Changed Type"


// 3. Dim_Source (8 nhà cung cấp dữ liệu: VNDirect, CafeF, Vietstock, TCBS, SSI, VCB, SBV, GSO)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Dim_Source.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"SourceId", Int64.Type}, {"SourceName", type text}, {"SourceType", type text},
        {"Coverage", type text}, {"CanonicalUrl", type text}
    })
in
    #"Changed Type"


// 4. Dim_Financial_Indicators (Chỉ số định giá & hiệu quả: PE, PB, ROE, ROA, EPS)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Dim_Financial_Indicators.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"PE", type number}, {"PB", type number}, {"PS", type number},
        {"EPS", type number}, {"ROE", type number}, {"ROA", type number},
        {"NetMargin", type number}, {"GrossMargin", type number}, {"DebtToEquity", type number},
        {"CurrentRatio", type number}
    })
in
    #"Changed Type"


// 5. Fact_Stock_Price (2,53 triệu dòng khớp lệnh giá & khối lượng từ ngày chào sàn)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Stock_Price.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"DateKey", Int64.Type}, {"OpenPrice", type number},
        {"HighPrice", type number}, {"LowPrice", type number}, {"ClosePrice", type number},
        {"Volume", Int64.Type}, {"TradeValue_BVND", type number}, {"PriceChange", type number},
        {"PriceChangePct", type number}
    })
in
    #"Changed Type"


// 6. Fact_Foreign_Trading (1,90 triệu dòng dòng tiền mua bán khối ngoại)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Foreign_Trading.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"DateKey", Int64.Type}, {"ForeignBuyVol", Int64.Type},
        {"ForeignBuyVal_BVND", type number}, {"ForeignSellVol", Int64.Type},
        {"ForeignSellVal_BVND", type number}, {"NetForeignVol", Int64.Type},
        {"NetForeignVal_BVND", type number}, {"RoomLeft", Int64.Type}, {"OwnershipPct", type number}
    })
in
    #"Changed Type"


// 7. Fact_Financial_Summary (40.195 Báo cáo tài chính tóm tắt theo quý & năm)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Financial_Summary.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"Year", Int64.Type}, {"Quarter", Int64.Type}, {"Period", type text},
        {"Revenue_BVND", type number}, {"NetProfit_BVND", type number}, {"CurrentAssets_BVND", type number},
        {"NonCurrentAssets_BVND", type number}, {"TotalAssets_BVND", type number},
        {"TotalLiabilities_BVND", type number}, {"Equity_BVND", type number},
        {"OperatingCashFlow_BVND", type number}
    })
in
    #"Changed Type"


// 8. Fact_Financial_Reports (6,63 triệu dòng chi tiết từng khoản mục BCTC)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Financial_Reports.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"ReportType", type text}, {"ItemId", Int64.Type},
        {"ItemName", type text}, {"ParentId", Int64.Type}, {"Level", Int64.Type},
        {"Year", Int64.Type}, {"Quarter", Int64.Type}, {"Value", type number}
    })
in
    #"Changed Type"


// 9. Fact_Dividends (2.373 đợt chi trả cổ tức tiền mặt & cổ phiếu)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Dividends.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"Year", Int64.Type}, {"CashDividend_VND", type number},
        {"StockDividend_Pct", type number}, {"TotalAssets_BVND", type number}, {"Equity_BVND", type number}
    })
in
    #"Changed Type"


// 10. Fact_Corporate_Events (18.880 sự kiện doanh nghiệp 100% tiếng Việt)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Corporate_Events.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"DateKey", Int64.Type}, {"EventDate", type text},
        {"EventType", type text}, {"EventDescription", type text}, {"Dividend", type number},
        {"Ratio", type number}, {"Source", type text}
    })
in
    #"Changed Type"


// 11. Fact_Documents (223.489 tài liệu công bố thông tin, Nghị quyết, BCTC)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Documents.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"DocId", type text}, {"Ticker", type text}, {"Title", type text}, {"Source", type text},
        {"Category", type text}, {"InfoType", type text}, {"DocType", type text},
        {"FiscalYear", Int64.Type}, {"FiscalPeriod", type text}, {"IsConsolidated", type logical},
        {"IsAudited", type logical}, {"DateKey", Int64.Type}, {"PublishedDate", type text},
        {"DocumentUrl", type text}
    })
in
    #"Changed Type"


// 12. Fact_News (178.708 bài viết tin tức & điểm tin tài chính)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_News.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"NewsId", type text}, {"Title", type text}, {"Author", type text}, {"Source", type text},
        {"Category", type text}, {"InfoType", type text}, {"DateKey", Int64.Type},
        {"PublishedAt", type text}, {"Sentiment", type number}, {"Url", type text}
    })
in
    #"Changed Type"


// 13. Bridge_News_Ticker (144.649 quan hệ liên kết tin tức - mã cổ phiếu)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Bridge_News_Ticker.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"NewsId", type text}, {"Ticker", type text}
    })
in
    #"Changed Type"


// 14. Fact_Market_Index (Chỉ số thị trường: VN-Index, HNX-Index, VN30)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Market_Index.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Symbol", type text}, {"IndexName", type text}, {"TradeDate", type text},
        {"DateKey", Int64.Type}, {"OpenPrice", type number}, {"HighPrice", type number},
        {"LowPrice", type number}, {"ClosePrice", type number}, {"Volume", Int64.Type},
        {"ChangeVal", type number}, {"ChangePct", type number}
    })
in
    #"Changed Type"


// 15. Fact_Global_Macro (12.629 bản ghi chỉ số vĩ mô toàn cầu: S&P500, DXY, Dầu, Vàng)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Global_Macro.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"DateKey", Int64.Type}, {"FullDate", type text}, {"Symbol", type text},
        {"IndicatorName", type text}, {"ClosePrice", type number}
    })
in
    #"Changed Type"


// 16. Fact_Vietnam_Macro (Chỉ số vĩ mô Việt Nam theo năm: GDP, CPI, FDI, Tăng trưởng tín dụng)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Vietnam_Macro.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Year", Int64.Type}, {"Indicator", type text}, {"Value", type number}
    })
in
    #"Changed Type"


// 17. Fact_Exchange_Rate (Tỷ giá ngoại tệ USD/VND, EUR/VND ngân hàng VCB)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Exchange_Rate.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"DateKey", Int64.Type}, {"Currency", type text}, {"BuyRate", type number},
        {"TransferRate", type number}, {"SellRate", type number}, {"Source", type text}
    })
in
    #"Changed Type"


// 18. Fact_Interest_Rate (Lãi suất liên ngân hàng & biểu lãi suất huy động)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Fact_Interest_Rate.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"DateKey", Int64.Type}, {"Bank", type text}, {"Term", type text}, {"RatePct", type number}
    })
in
    #"Changed Type"


// 19. Dim_Fundamentals (Dữ liệu nền tảng doanh nghiệp dạng JSON)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Dim_Fundamentals.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"RawData", type text}
    })
in
    #"Changed Type"


// 20. Dim_Profile (Hồ sơ ban lãnh đạo & lịch sử doanh nghiệp dạng JSON)
let
    Source = Csv.Document(File.Contents("d:\\Downloads\\stock-dwh\\src\\serving\\powerbi\\data\\Dim_Profile.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{
        {"Ticker", type text}, {"RawData", type text}
    })
in
    #"Changed Type"
"""

with open(out_path, "w", encoding="utf-8") as f:
    f.write(content)

print("✅ Updated PowerQuery_ETL.m with all 20 tables at:", out_path)
