import os
import sys
import json
import zipfile

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

def create_pbip_project():
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    base_dir = os.path.join(root_dir, "serving", "powerbi")
    proj_dir = os.path.join(base_dir, "VN30_Analytics_Project")
    os.makedirs(proj_dir, exist_ok=True)
    
    report_dir = os.path.join(proj_dir, "VN30_Analytics_Project.Report")
    model_dir = os.path.join(proj_dir, "VN30_Analytics_Project.SemanticModel")
    os.makedirs(report_dir, exist_ok=True)
    os.makedirs(model_dir, exist_ok=True)
    
    # 1. Root .pbip
    pbip_path = os.path.join(proj_dir, "VN30_Analytics_Project.pbip")
    pbip_content = {
        "version": "1.0",
        "artifacts": [
            {
                "report": {
                    "path": "VN30_Analytics_Project.Report"
                }
            }
        ],
        "settings": {
            "enableAutoRecovery": True
        }
    }
    with open(pbip_path, "w", encoding="utf-8") as f:
        json.dump(pbip_content, f, indent=2, ensure_ascii=False)
        
    # 2. Report definition.pbir
    pbir_path = os.path.join(report_dir, "definition.pbir")
    pbir_content = {
        "version": "4.0",
        "datasetReference": {
            "byPath": {
                "path": "../VN30_Analytics_Project.SemanticModel"
            },
            "byConnection": None
        }
    }
    with open(pbir_path, "w", encoding="utf-8") as f:
        json.dump(pbir_content, f, indent=2, ensure_ascii=False)
        
    # 3. SemanticModel definition.pbism
    pbism_path = os.path.join(model_dir, "definition.pbism")
    pbism_content = {
        "version": "4.0"
    }
    with open(pbism_path, "w", encoding="utf-8") as f:
        json.dump(pbism_content, f, indent=2, ensure_ascii=False)
        
    # Extract Report/Layout from .pbix to report.json
    pbix_file = os.path.join(base_dir, "VN30_Analytics_Dashboard.pbix")
    with zipfile.ZipFile(pbix_file, 'r') as z:
        layout_bytes = z.read("Report/Layout")
        layout_json = json.loads(layout_bytes.decode('utf-16-le'))
        
    with open(os.path.join(report_dir, "report.json"), "w", encoding="utf-8") as f:
        json.dump(layout_json, f, indent=2, ensure_ascii=False)
        
    # 4. Construct model.bim
    abs_data_dir = os.path.abspath(os.path.join(base_dir, "data")).replace("\\", "/")
    
    tables = [
        {
            "name": "Dim_Company",
            "columns": [
                {"name": "Ticker", "dataType": "string", "sourceColumn": "Ticker"},
                {"name": "CompanyName", "dataType": "string", "sourceColumn": "CompanyName"},
                {"name": "ShortName", "dataType": "string", "sourceColumn": "ShortName"},
                {"name": "Industry", "dataType": "string", "sourceColumn": "Industry"},
                {"name": "Exchange", "dataType": "string", "sourceColumn": "Exchange"},
                {"name": "CharterCapital_BVND", "dataType": "double", "sourceColumn": "CharterCapital_BVND"},
                {"name": "IssueShare_Million", "dataType": "double", "sourceColumn": "IssueShare_Million"},
                {"name": "OutstandingShare_Million", "dataType": "double", "sourceColumn": "OutstandingShare_Million"},
                {"name": "Is_VN30", "dataType": "string", "sourceColumn": "Is_VN30"}
            ],
            "measures": [
                {"name": "Total_Charter_Capital", "expression": "SUM(Dim_Company[CharterCapital_BVND])"}
            ],
            "partitions": [
                {
                    "name": "Dim_Company-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{abs_data_dir}/Dim_Company.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        },
        {
            "name": "Dim_Date",
            "columns": [
                {"name": "DateKey", "dataType": "int64", "sourceColumn": "DateKey"},
                {"name": "Date", "dataType": "string", "sourceColumn": "Date"},
                {"name": "Year", "dataType": "int64", "sourceColumn": "Year"},
                {"name": "Quarter", "dataType": "string", "sourceColumn": "Quarter"},
                {"name": "Month", "dataType": "int64", "sourceColumn": "Month"},
                {"name": "Day", "dataType": "int64", "sourceColumn": "Day"},
                {"name": "MonthYear", "dataType": "string", "sourceColumn": "MonthYear"},
                {"name": "YearQuarter", "dataType": "string", "sourceColumn": "YearQuarter"},
                {"name": "DayOfWeek", "dataType": "string", "sourceColumn": "DayOfWeek"},
                {"name": "IsWeekend", "dataType": "boolean", "sourceColumn": "IsWeekend"}
            ],
            "partitions": [
                {
                    "name": "Dim_Date-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{abs_data_dir}/Dim_Date.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        },
        {
            "name": "Fact_Stock_Price",
            "columns": [
                {"name": "Ticker", "dataType": "string", "sourceColumn": "Ticker"},
                {"name": "DateKey", "dataType": "int64", "sourceColumn": "DateKey"},
                {"name": "OpenPrice", "dataType": "double", "sourceColumn": "OpenPrice"},
                {"name": "HighPrice", "dataType": "double", "sourceColumn": "HighPrice"},
                {"name": "LowPrice", "dataType": "double", "sourceColumn": "LowPrice"},
                {"name": "ClosePrice", "dataType": "double", "sourceColumn": "ClosePrice"},
                {"name": "Volume", "dataType": "int64", "sourceColumn": "Volume"},
                {"name": "TradeValue_BVND", "dataType": "double", "sourceColumn": "TradeValue_BVND"},
                {"name": "PriceChange", "dataType": "double", "sourceColumn": "PriceChange"},
                {"name": "PriceChangePct", "dataType": "double", "sourceColumn": "PriceChangePct"}
            ],
            "measures": [
                {"name": "Total_Volume", "expression": "SUM(Fact_Stock_Price[Volume])"},
                {"name": "Total_Volume_Million", "expression": "DIVIDE(SUM(Fact_Stock_Price[Volume]), 1000000, 0)"},
                {"name": "Total_Trade_Value_BVND", "expression": "SUM(Fact_Stock_Price[TradeValue_BVND])"},
                {"name": "Avg_Close_Price", "expression": "AVERAGE(Fact_Stock_Price[ClosePrice])"},
                {"name": "Max_Close_Price", "expression": "MAX(Fact_Stock_Price[HighPrice])"},
                {"name": "Min_Close_Price", "expression": "MIN(Fact_Stock_Price[LowPrice])"},
                {"name": "Avg_Price_Change_Pct", "expression": "AVERAGE(Fact_Stock_Price[PriceChangePct])"},
                {"name": "Avg_Volume", "expression": "AVERAGE(Fact_Stock_Price[Volume])"},
                {"name": "Total_Tickers", "expression": "DISTINCTCOUNT(Fact_Stock_Price[Ticker])"}
            ],
            "partitions": [
                {
                    "name": "Fact_Stock_Price-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{abs_data_dir}/Fact_Stock_Price.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        },
        {
            "name": "Fact_Foreign_Trading",
            "columns": [
                {"name": "Ticker", "dataType": "string", "sourceColumn": "Ticker"},
                {"name": "DateKey", "dataType": "int64", "sourceColumn": "DateKey"},
                {"name": "ForeignBuyVol", "dataType": "int64", "sourceColumn": "ForeignBuyVol"},
                {"name": "ForeignBuyVal_BVND", "dataType": "double", "sourceColumn": "ForeignBuyVal_BVND"},
                {"name": "ForeignSellVol", "dataType": "int64", "sourceColumn": "ForeignSellVol"},
                {"name": "ForeignSellVal_BVND", "dataType": "double", "sourceColumn": "ForeignSellVal_BVND"},
                {"name": "NetForeignVol", "dataType": "int64", "sourceColumn": "NetForeignVol"},
                {"name": "NetForeignVal_BVND", "dataType": "double", "sourceColumn": "NetForeignVal_BVND"}
            ],
            "measures": [
                {"name": "Foreign_Buy_Val_BVND", "expression": "SUM(Fact_Foreign_Trading[ForeignBuyVal_BVND])"},
                {"name": "Foreign_Sell_Val_BVND", "expression": "SUM(Fact_Foreign_Trading[ForeignSellVal_BVND])"},
                {"name": "Total_Foreign_Buy_Val", "expression": "SUM(Fact_Foreign_Trading[ForeignBuyVal_BVND])"},
                {"name": "Total_Foreign_Sell_Val", "expression": "SUM(Fact_Foreign_Trading[ForeignSellVal_BVND])"},
                {"name": "Net_Foreign_Val_BVND", "expression": "SUM(Fact_Foreign_Trading[NetForeignVal_BVND])"},
                {"name": "Net_Foreign_Vol_Million", "expression": "DIVIDE(SUM(Fact_Foreign_Trading[NetForeignVol]), 1000000, 0)"}
            ],
            "partitions": [
                {
                    "name": "Fact_Foreign_Trading-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{abs_data_dir}/Fact_Foreign_Trading.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        },
        {
            "name": "Fact_Financial_Summary",
            "columns": [
                {"name": "Ticker", "dataType": "string", "sourceColumn": "Ticker"},
                {"name": "Year", "dataType": "int64", "sourceColumn": "Year"},
                {"name": "Quarter", "dataType": "int64", "sourceColumn": "Quarter"},
                {"name": "Period", "dataType": "string", "sourceColumn": "Period"},
                {"name": "Revenue_BVND", "dataType": "double", "sourceColumn": "Revenue_BVND"},
                {"name": "NetProfit_BVND", "dataType": "double", "sourceColumn": "NetProfit_BVND"},
                {"name": "CurrentAssets_BVND", "dataType": "double", "sourceColumn": "CurrentAssets_BVND"},
                {"name": "NonCurrentAssets_BVND", "dataType": "double", "sourceColumn": "NonCurrentAssets_BVND"},
                {"name": "TotalAssets_BVND", "dataType": "double", "sourceColumn": "TotalAssets_BVND"},
                {"name": "TotalLiabilities_BVND", "dataType": "double", "sourceColumn": "TotalLiabilities_BVND"},
                {"name": "Equity_BVND", "dataType": "double", "sourceColumn": "Equity_BVND"},
                {"name": "OperatingCashFlow_BVND", "dataType": "double", "sourceColumn": "OperatingCashFlow_BVND"}
            ],
            "measures": [
                {"name": "Total_Revenue_BVND", "expression": "SUM(Fact_Financial_Summary[Revenue_BVND])"},
                {"name": "Total_Net_Profit_BVND", "expression": "SUM(Fact_Financial_Summary[NetProfit_BVND])"},
                {"name": "Total_Assets_BVND", "expression": "AVERAGE(Fact_Financial_Summary[TotalAssets_BVND])"},
                {"name": "Total_Liabilities_BVND", "expression": "AVERAGE(Fact_Financial_Summary[TotalLiabilities_BVND])"},
                {"name": "Total_Equity_BVND", "expression": "AVERAGE(Fact_Financial_Summary[Equity_BVND])"}
            ],
            "partitions": [
                {
                    "name": "Fact_Financial_Summary-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{abs_data_dir}/Fact_Financial_Summary.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        },
        {
            "name": "Dim_Financial_Indicators",
            "columns": [
                {"name": "Ticker", "dataType": "string", "sourceColumn": "Ticker"},
                {"name": "PE", "dataType": "double", "sourceColumn": "PE"},
                {"name": "PB", "dataType": "double", "sourceColumn": "PB"},
                {"name": "PS", "dataType": "double", "sourceColumn": "PS"},
                {"name": "EPS", "dataType": "double", "sourceColumn": "EPS"},
                {"name": "ROE", "dataType": "double", "sourceColumn": "ROE"},
                {"name": "ROA", "dataType": "double", "sourceColumn": "ROA"},
                {"name": "NetMargin", "dataType": "double", "sourceColumn": "NetMargin"},
                {"name": "GrossMargin", "dataType": "double", "sourceColumn": "GrossMargin"},
                {"name": "DebtToEquity", "dataType": "double", "sourceColumn": "DebtToEquity"},
                {"name": "CurrentRatio", "dataType": "double", "sourceColumn": "CurrentRatio"}
            ],
            "measures": [
                {"name": "Avg_PE", "expression": "AVERAGE(Dim_Financial_Indicators[PE])"},
                {"name": "Avg_PB", "expression": "AVERAGE(Dim_Financial_Indicators[PB])"},
                {"name": "Avg_ROE", "expression": "AVERAGE(Dim_Financial_Indicators[ROE])"},
                {"name": "Avg_ROA", "expression": "AVERAGE(Dim_Financial_Indicators[ROA])"},
                {"name": "Avg_Net_Margin", "expression": "AVERAGE(Dim_Financial_Indicators[NetMargin])"},
                {"name": "Avg_Debt_To_Equity", "expression": "AVERAGE(Dim_Financial_Indicators[DebtToEquity])"}
            ],
            "partitions": [
                {
                    "name": "Dim_Financial_Indicators-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{abs_data_dir}/Dim_Financial_Indicators.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        },
        {
            "name": "Fact_Dividends",
            "columns": [
                {"name": "Ticker", "dataType": "string", "sourceColumn": "Ticker"},
                {"name": "Year", "dataType": "int64", "sourceColumn": "Year"},
                {"name": "CashDividend_VND", "dataType": "double", "sourceColumn": "CashDividend_VND"},
                {"name": "StockDividend_Pct", "dataType": "double", "sourceColumn": "StockDividend_Pct"},
                {"name": "TotalAssets_BVND", "dataType": "double", "sourceColumn": "TotalAssets_BVND"},
                {"name": "Equity_BVND", "dataType": "double", "sourceColumn": "Equity_BVND"}
            ],
            "measures": [
                {"name": "Total_Cash_Dividend", "expression": "SUM(Fact_Dividends[CashDividend_VND])"},
                {"name": "Avg_Cash_Dividend", "expression": "AVERAGE(Fact_Dividends[CashDividend_VND])"},
                {"name": "Dividend_Paying_Tickers", "expression": "DISTINCTCOUNT(Fact_Dividends[Ticker])"}
            ],
            "partitions": [
                {
                    "name": "Fact_Dividends-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{abs_data_dir}/Fact_Dividends.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        },
        {
            "name": "Fact_Corporate_Events",
            "columns": [
                {"name": "Ticker", "dataType": "string", "sourceColumn": "Ticker"},
                {"name": "EventDate", "dataType": "string", "sourceColumn": "EventDate"},
                {"name": "EventType", "dataType": "string", "sourceColumn": "EventType"},
                {"name": "EventDescription", "dataType": "string", "sourceColumn": "EventDescription"},
                {"name": "Dividend", "dataType": "double", "sourceColumn": "Dividend"},
                {"name": "Ratio", "dataType": "double", "sourceColumn": "Ratio"},
                {"name": "Source", "dataType": "string", "sourceColumn": "Source"}
            ],
            "measures": [
                {"name": "Total_Events_Count", "expression": "COUNTROWS(Fact_Corporate_Events)"}
            ],
            "partitions": [
                {
                    "name": "Fact_Corporate_Events-Partition",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": f'let\n    Source = Csv.Document(File.Contents("{abs_data_dir}/Fact_Corporate_Events.csv"),[Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),\n    #\"Promoted Headers\" = Table.PromoteHeaders(Source, [PromoteAllScalars=true])\nin\n    #\"Promoted Headers\"'
                    }
                }
            ]
        }
    ]

    relationships = [
        {"fromTable": "Fact_Stock_Price", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Stock_Price", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Foreign_Trading", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Foreign_Trading", "fromColumn": "DateKey", "toTable": "Dim_Date", "toColumn": "DateKey"},
        {"fromTable": "Fact_Financial_Summary", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Dim_Financial_Indicators", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Dividends", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"},
        {"fromTable": "Fact_Corporate_Events", "fromColumn": "Ticker", "toTable": "Dim_Company", "toColumn": "Ticker"}
    ]

    model_bim = {
        "name": "Market_Analytics_Model",
        "compatibilityLevel": 1550,
        "model": {
            "culture": "vi-VN",
            "tables": tables,
            "relationships": relationships
        }
    }

    with open(os.path.join(model_dir, "model.bim"), "w", encoding="utf-8") as f:
        json.dump(model_bim, f, indent=2, ensure_ascii=False)

    print("✅ Successfully updated Power BI Project folder at:", proj_dir)

if __name__ == "__main__":
    create_pbip_project()
