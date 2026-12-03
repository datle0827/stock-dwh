import os
import sys
import json
import uuid

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

def build_bim():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pbi_dir = os.path.join(base_dir, "serving", "powerbi")
    data_dir = os.path.join(pbi_dir, "data").replace("\\", "/")
    
    # We update both VN30_Analytics_Project and create a dedicated Mart_Data_Model if desired
    model_dir = os.path.join(pbi_dir, "VN30_Analytics_Project", "VN30_Analytics_Project.SemanticModel")
    os.makedirs(model_dir, exist_ok=True)
    
    table_defs = [
        # --- DIMENSIONS ---
        {
            "name": "Dim_Company",
            "csv": "Dim_Company.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "CompanyName", "dataType": "string"},
                {"name": "ShortName", "dataType": "string"},
                {"name": "Industry", "dataType": "string"},
                {"name": "Exchange", "dataType": "string"},
                {"name": "CharterCapital_BVND", "dataType": "double"},
                {"name": "IssueShare_Million", "dataType": "double"},
                {"name": "OutstandingShare_Million", "dataType": "double"},
                {"name": "Is_VN30", "dataType": "string"},
                {"name": "Is_HNX30", "dataType": "string"},
                {"name": "Index_Basket", "dataType": "string"}
            ],
            "measures": [
                {"name": "Total_Charter_Capital", "expression": "SUM(Dim_Company[CharterCapital_BVND])"},
                {"name": "Company_Count", "expression": "DISTINCTCOUNT(Dim_Company[Ticker])"}
            ]
        },
        {
            "name": "Dim_Date",
            "csv": "Dim_Date.csv",
            "columns": [
                {"name": "DateKey", "dataType": "int64"},
                {"name": "Date", "dataType": "string"},
                {"name": "Year", "dataType": "int64"},
                {"name": "Quarter", "dataType": "string"},
                {"name": "Month", "dataType": "int64"},
                {"name": "Day", "dataType": "int64"},
                {"name": "MonthYear", "dataType": "string"},
                {"name": "YearQuarter", "dataType": "string"},
                {"name": "DayOfWeek", "dataType": "string"},
                {"name": "IsWeekend", "dataType": "boolean"}
            ],
            "measures": []
        },
        {
            "name": "Dim_Source",
            "csv": "Dim_Source.csv",
            "columns": [
                {"name": "SourceId", "dataType": "int64"},
                {"name": "SourceName", "dataType": "string"},
                {"name": "SourceType", "dataType": "string"},
                {"name": "Coverage", "dataType": "string"},
                {"name": "CanonicalUrl", "dataType": "string"}
            ],
            "measures": []
        },
        {
            "name": "Dim_Financial_Indicators",
            "csv": "Dim_Financial_Indicators.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "PE", "dataType": "double"},
                {"name": "PB", "dataType": "double"},
                {"name": "PS", "dataType": "double"},
                {"name": "EPS", "dataType": "double"},
                {"name": "ROE", "dataType": "double"},
                {"name": "ROA", "dataType": "double"},
                {"name": "NetMargin", "dataType": "double"},
                {"name": "GrossMargin", "dataType": "double"},
                {"name": "DebtToEquity", "dataType": "double"},
                {"name": "CurrentRatio", "dataType": "double"}
            ],
            "measures": [
                {"name": "Avg_PE", "expression": "AVERAGE(Dim_Financial_Indicators[PE])"},
                {"name": "Avg_PB", "expression": "AVERAGE(Dim_Financial_Indicators[PB])"},
                {"name": "Avg_ROE", "expression": "AVERAGE(Dim_Financial_Indicators[ROE])"}
            ]
        },
        {
            "name": "Dim_Fundamentals",
            "csv": "Dim_Fundamentals.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "RawData", "dataType": "string"}
            ],
            "measures": []
        },
        {
            "name": "Dim_Profile",
            "csv": "Dim_Profile.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "RawData", "dataType": "string"}
            ],
            "measures": []
        },

        # --- FACTS: EQUITIES & TRADING ---
        {
            "name": "Fact_Stock_Price",
            "csv": "Fact_Stock_Price.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "DateKey", "dataType": "int64"},
                {"name": "OpenPrice", "dataType": "double"},
                {"name": "HighPrice", "dataType": "double"},
                {"name": "LowPrice", "dataType": "double"},
                {"name": "ClosePrice", "dataType": "double"},
                {"name": "Volume", "dataType": "int64"},
                {"name": "TradeValue_BVND", "dataType": "double"},
                {"name": "PriceChange", "dataType": "double"},
                {"name": "PriceChangePct", "dataType": "double"}
            ],
            "measures": [
                {"name": "Total_Trade_Value_BVND", "expression": "SUM(Fact_Stock_Price[TradeValue_BVND])"},
                {"name": "Total_Volume", "expression": "SUM(Fact_Stock_Price[Volume])"},
                {"name": "Avg_Close_Price", "expression": "AVERAGE(Fact_Stock_Price[ClosePrice])"}
            ]
        },
        {
            "name": "Fact_Foreign_Trading",
            "csv": "Fact_Foreign_Trading.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "DateKey", "dataType": "int64"},
                {"name": "ForeignBuyVol", "dataType": "int64"},
                {"name": "ForeignBuyVal_BVND", "dataType": "double"},
                {"name": "ForeignSellVol", "dataType": "int64"},
                {"name": "ForeignSellVal_BVND", "dataType": "double"},
                {"name": "NetForeignVol", "dataType": "int64"},
                {"name": "NetForeignVal_BVND", "dataType": "double"},
                {"name": "RoomLeft", "dataType": "int64"},
                {"name": "OwnershipPct", "dataType": "double"}
            ],
            "measures": [
                {"name": "Total_Net_Foreign_Val_BVND", "expression": "SUM(Fact_Foreign_Trading[NetForeignVal_BVND])"},
                {"name": "Total_Foreign_Buy_Val_BVND", "expression": "SUM(Fact_Foreign_Trading[ForeignBuyVal_BVND])"},
                {"name": "Total_Foreign_Sell_Val_BVND", "expression": "SUM(Fact_Foreign_Trading[ForeignSellVal_BVND])"}
            ]
        },

        # --- FACTS: FINANCIALS & DIVIDENDS ---
        {
            "name": "Fact_Financial_Summary",
            "csv": "Fact_Financial_Summary.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "Year", "dataType": "int64"},
                {"name": "Quarter", "dataType": "int64"},
                {"name": "Period", "dataType": "string"},
                {"name": "Revenue_BVND", "dataType": "double"},
                {"name": "NetProfit_BVND", "dataType": "double"},
                {"name": "CurrentAssets_BVND", "dataType": "double"},
                {"name": "NonCurrentAssets_BVND", "dataType": "double"},
                {"name": "TotalAssets_BVND", "dataType": "double"},
                {"name": "TotalLiabilities_BVND", "dataType": "double"},
                {"name": "Equity_BVND", "dataType": "double"},
                {"name": "OperatingCashFlow_BVND", "dataType": "double"}
            ],
            "measures": [
                {"name": "Total_Revenue_BVND", "expression": "SUM(Fact_Financial_Summary[Revenue_BVND])"},
                {"name": "Total_Net_Profit_BVND", "expression": "SUM(Fact_Financial_Summary[NetProfit_BVND])"}
            ]
        },
        {
            "name": "Fact_Financial_Reports",
            "csv": "Fact_Financial_Reports.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "ReportType", "dataType": "string"},
                {"name": "ItemId", "dataType": "int64"},
                {"name": "ItemName", "dataType": "string"},
                {"name": "ParentId", "dataType": "int64"},
                {"name": "Level", "dataType": "int64"},
                {"name": "Year", "dataType": "int64"},
                {"name": "Quarter", "dataType": "int64"},
                {"name": "Value", "dataType": "double"}
            ],
            "measures": [
                {"name": "Report_Items_Count", "expression": "COUNTROWS(Fact_Financial_Reports)"}
            ]
        },
        {
            "name": "Fact_Dividends",
            "csv": "Fact_Dividends.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "Year", "dataType": "int64"},
                {"name": "CashDividend_VND", "dataType": "double"},
                {"name": "StockDividend_Pct", "dataType": "double"},
                {"name": "TotalAssets_BVND", "dataType": "double"},
                {"name": "Equity_BVND", "dataType": "double"}
            ],
            "measures": [
                {"name": "Total_Cash_Dividend", "expression": "SUM(Fact_Dividends[CashDividend_VND])"},
                {"name": "Avg_Cash_Dividend", "expression": "AVERAGE(Fact_Dividends[CashDividend_VND])"}
            ]
        },

        # --- FACTS: CORPORATE ACTIONS & DOCUMENTS ---
        {
            "name": "Fact_Corporate_Events",
            "csv": "Fact_Corporate_Events.csv",
            "columns": [
                {"name": "Ticker", "dataType": "string"},
                {"name": "DateKey", "dataType": "int64"},
                {"name": "EventDate", "dataType": "string"},
                {"name": "EventType", "dataType": "string"},
                {"name": "EventDescription", "dataType": "string"},
                {"name": "Dividend", "dataType": "double"},
                {"name": "Ratio", "dataType": "double"},
                {"name": "Source", "dataType": "string"}
            ],
            "measures": [
                {"name": "Total_Events_Count", "expression": "COUNTROWS(Fact_Corporate_Events)"}
            ]
        },
        {
            "name": "Fact_Documents",
            "csv": "Fact_Documents.csv",
            "columns": [
                {"name": "DocId", "dataType": "string"},
                {"name": "Ticker", "dataType": "string"},
                {"name": "Title", "dataType": "string"},
                {"name": "Source", "dataType": "string"},
                {"name": "Category", "dataType": "string"},
                {"name": "InfoType", "dataType": "string"},
                {"name": "DocType", "dataType": "string"},
                {"name": "FiscalYear", "dataType": "int64"},
                {"name": "FiscalPeriod", "dataType": "string"},
                {"name": "IsConsolidated", "dataType": "boolean"},
                {"name": "IsAudited", "dataType": "boolean"},
                {"name": "DateKey", "dataType": "int64"},
                {"name": "PublishedDate", "dataType": "string"},
                {"name": "DocumentUrl", "dataType": "string"}
            ],
            "measures": [
                {"name": "Total_Documents_Count", "expression": "COUNTROWS(Fact_Documents)"}
            ]
        },

        # --- FACTS: NEWS & BRIDGE ---
        {
            "name": "Fact_News",
            "csv": "Fact_News.csv",
            "columns": [
                {"name": "NewsId", "dataType": "string"},
                {"name": "Title", "dataType": "string"},
                {"name": "Author", "dataType": "string"},
                {"name": "Source", "dataType": "string"},
                {"name": "Category", "dataType": "string"},
                {"name": "InfoType", "dataType": "string"},
                {"name": "DateKey", "dataType": "int64"},
                {"name": "PublishedAt", "dataType": "string"},
                {"name": "Sentiment", "dataType": "double"},
                {"name": "Url", "dataType": "string"}
            ],
            "measures": [
                {"name": "Total_News_Count", "expression": "COUNTROWS(Fact_News)"},
                {"name": "Avg_Sentiment", "expression": "AVERAGE(Fact_News[Sentiment])"}
            ]
        },
        {
            "name": "Bridge_News_Ticker",
            "csv": "Bridge_News_Ticker.csv",
            "columns": [
                {"name": "NewsId", "dataType": "string"},
                {"name": "Ticker", "dataType": "string"}
            ],
            "measures": []
        },

        # --- FACTS: MACRO & MARKET INDEX ---
        {
            "name": "Fact_Market_Index",
            "csv": "Fact_Market_Index.csv",
            "columns": [
                {"name": "Symbol", "dataType": "string"},
                {"name": "IndexName", "dataType": "string"},
                {"name": "TradeDate", "dataType": "string"},
                {"name": "DateKey", "dataType": "int64"},
                {"name": "OpenPrice", "dataType": "double"},
                {"name": "HighPrice", "dataType": "double"},
                {"name": "LowPrice", "dataType": "double"},
                {"name": "ClosePrice", "dataType": "double"},
                {"name": "Volume", "dataType": "int64"},
                {"name": "ChangeVal", "dataType": "double"},
                {"name": "ChangePct", "dataType": "double"}
            ],
            "measures": [
                {"name": "Avg_Index_Close", "expression": "AVERAGE(Fact_Market_Index[ClosePrice])"}
            ]
        },
        {
            "name": "Fact_Global_Macro",
            "csv": "Fact_Global_Macro.csv",
            "columns": [
                {"name": "DateKey", "dataType": "int64"},
                {"name": "FullDate", "dataType": "string"},
                {"name": "Symbol", "dataType": "string"},
                {"name": "IndicatorName", "dataType": "string"},
                {"name": "ClosePrice", "dataType": "double"}
            ],
            "measures": []
        },
        {
            "name": "Fact_Vietnam_Macro",
            "csv": "Fact_Vietnam_Macro.csv",
            "columns": [
                {"name": "Year", "dataType": "int64"},
                {"name": "Indicator", "dataType": "string"},
                {"name": "Value", "dataType": "double"}
            ],
            "measures": []
        },
        {
            "name": "Fact_Exchange_Rate",
            "csv": "Fact_Exchange_Rate.csv",
            "columns": [
                {"name": "DateKey", "dataType": "int64"},
                {"name": "Currency", "dataType": "string"},
                {"name": "BuyRate", "dataType": "double"},
                {"name": "TransferRate", "dataType": "double"},
                {"name": "SellRate", "dataType": "double"},
                {"name": "Source", "dataType": "string"}
            ],
            "measures": []
        },
        {
            "name": "Fact_Interest_Rate",
            "csv": "Fact_Interest_Rate.csv",
            "columns": [
                {"name": "DateKey", "dataType": "int64"},
                {"name": "Bank", "dataType": "string"},
                {"name": "Term", "dataType": "string"},
                {"name": "RatePct", "dataType": "double"}
            ],
            "measures": []
        }
    ]

    relationships = [
        # Company foreign keys
        {"fromTable": "Fact_Stock_Price", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Foreign_Trading", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Financial_Summary", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Financial_Reports", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Dim_Financial_Indicators", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Dim_Fundamentals", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Dim_Profile", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Dividends", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Corporate_Events", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Documents", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Bridge_News_Ticker", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},

        # Date foreign keys
        {"fromTable": "Fact_Stock_Price", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Foreign_Trading", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Corporate_Events", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Documents", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_News", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Market_Index", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Global_Macro", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Exchange_Rate", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Interest_Rate", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},

        # Bridge relationships
        {"fromTable": "Bridge_News_Ticker", "fromColumn": "NewsId", "toTable": "Fact_News", "toColumn": "NewsId"}
    ]

    tables = []
    for tdef in table_defs:
        tname = tdef["name"]
        csv_file = tdef["csv"]
        cols = []
        for c in tdef["columns"]:
            cols.append({
                "name": c["name"],
                "dataType": c["dataType"],
                "sourceColumn": c["name"]
            })
            
        t_entry = {
            "name": tname,
            "columns": cols,
            "partitions": [
                {
                    "name": f"{tname}-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{data_dir}/{csv_file}"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        }
        if tdef.get("measures"):
            t_entry["measures"] = tdef["measures"]
            
        tables.append(t_entry)

    model_bim = {
        "name": "Stock_DWH_Mart_Model",
        "compatibilityLevel": 1550,
        "model": {
            "culture": "vi-VN",
            "tables": tables,
            "relationships": relationships
        }
    }

    bim_path = os.path.join(model_dir, "model.bim")
    with open(bim_path, "w", encoding="utf-8") as f:
        json.dump(model_bim, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Generated {len(tables)} tables and {len(relationships)} relationships in {bim_path}")

    # Also create a dedicated clean Power BI Project: serving/powerbi/Stock_DWH_Mart_Model
    ded_dir = os.path.join(pbi_dir, "Stock_DWH_Mart_Model")
    os.makedirs(ded_dir, exist_ok=True)
    ded_rep = os.path.join(ded_dir, "Stock_DWH_Mart_Model.Report")
    ded_sem = os.path.join(ded_dir, "Stock_DWH_Mart_Model.SemanticModel")
    os.makedirs(ded_rep, exist_ok=True)
    os.makedirs(ded_sem, exist_ok=True)

    with open(os.path.join(ded_dir, "Stock_DWH_Mart_Model.pbip"), "w", encoding="utf-8") as f:
        json.dump({
            "version": "1.0",
            "artifacts": [{"report": {"path": "Stock_DWH_Mart_Model.Report"}}],
            "settings": {"enableAutoRecovery": True}
        }, f, indent=2)

    with open(os.path.join(ded_rep, "definition.pbir"), "w", encoding="utf-8") as f:
        json.dump({
            "version": "4.0",
            "datasetReference": {"byPath": {"path": "../Stock_DWH_Mart_Model.SemanticModel"}, "byConnection": None}
        }, f, indent=2)

    with open(os.path.join(ded_sem, "definition.pbism"), "w", encoding="utf-8") as f:
        json.dump({"version": "4.0"}, f, indent=2)

    with open(os.path.join(ded_sem, "model.bim"), "w", encoding="utf-8") as f:
        json.dump(model_bim, f, indent=2, ensure_ascii=False)

    print(f"✅ Also created dedicated Mart Data Model project at: {ded_dir}")

if __name__ == "__main__":
    build_bim()
