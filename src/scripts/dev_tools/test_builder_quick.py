import os
import sys
import time
import zipfile
import json
import pandas as pd
from pbix_mcp.builder import PBIXBuilder

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

print("Testing PBIXBuilder with Mart tables...")
t0 = time.time()
builder = PBIXBuilder()

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
data_dir = os.path.join(base_dir, "serving", "powerbi", "data")

# Dim_Company
df_company = pd.read_csv(os.path.join(data_dir, "Dim_Company.csv")).fillna({
    'CompanyName': '', 'ShortName': '', 'Industry': 'Khác',
    'Exchange': 'HOSE', 'CharterCapital_BVND': 0.0,
    'IssueShare_Million': 0.0, 'OutstandingShare_Million': 0.0,
    'Is_VN30': 'Ngoài VN30', 'Is_HNX30': 'Ngoài HNX30', 'Index_Basket': 'Khác'
})
builder.add_table(
    name="Dim_Company",
    columns=[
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
    ],
    rows=df_company.to_dict('records'),
    source_csv=os.path.join(data_dir, "Dim_Company.csv").replace("\\", "/")
)

# Dim_Date
df_date = pd.read_csv(os.path.join(data_dir, "Dim_Date.csv")).fillna('')
builder.add_table(
    name="Dim_Date",
    columns=[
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
    ],
    rows=df_date.to_dict('records'),
    source_csv=os.path.join(data_dir, "Dim_Date.csv").replace("\\", "/")
)

print(f"Added 2 tables in {time.time()-t0:.2f}s")
