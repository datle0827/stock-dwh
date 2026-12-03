import os
import sys
import re
import html
import json
import duckdb
import pandas as pd

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

def export_all():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    project_root = os.path.dirname(base_dir) if os.path.basename(base_dir) == "src" else base_dir
    data_dir = os.path.join(project_root, "data", "serving", "powerbi")
    os.makedirs(data_dir, exist_ok=True)
    
    # 1. Primary: Data Lakehouse (Delta Lake direct scan, in-memory DuckDB, ZERO file lock)
    try:
        if base_dir not in sys.path:
            sys.path.insert(0, base_dir)
        from pipeline.lakehouse.catalog import get_lakehouse_con
        con = get_lakehouse_con(in_memory=True)
        print("Connected to Data Lakehouse (Delta Lake Gold/Silver Star Schema in-memory)...")
    except Exception:
        db_path = os.path.join(project_root, "data", "warehouse", "vn30.duckdb")
        print(f"Connecting to DuckDB warehouse file: {db_path}...")
        con = duckdb.connect(db_path, read_only=True)
    
    # -------------------------------------------------------------
    # 1. Dim_Company (All 1,122 tickers across DWH)
    # -------------------------------------------------------------
    print("1. Exporting Dim_Company (All tickers with structured metadata)...")
    all_tickers_query = """
        SELECT DISTINCT ticker FROM mart.fact_stock_price
        UNION SELECT DISTINCT ticker FROM mart.dim_profile
        UNION SELECT DISTINCT ticker FROM mart.dim_company_profile
        UNION SELECT DISTINCT ticker FROM mart.dim_company
        ORDER BY ticker
    """
    all_tickers = [r[0] for r in con.execute(all_tickers_query).fetchall() if r[0]]
    print(f"  -> Found {len(all_tickers):,} unique tickers")
    
    profiles = {}
    for t, d in con.execute("SELECT ticker, data FROM mart.dim_profile WHERE data IS NOT NULL").fetchall():
        try:
            profiles[t] = json.loads(d)
        except Exception:
            pass
            
    vn30_tickers = set(con.execute("SELECT ticker FROM mart.dim_company WHERE is_vn30=TRUE").df()['ticker'].tolist())
    hnx30_tickers = set(con.execute("SELECT ticker FROM mart.dim_company WHERE is_hnx30=TRUE").df()['ticker'].tolist())
    
    cfg_path = os.path.join(base_dir, "config", "vn30_tickers.csv")
    cfg_dict = {}
    if os.path.exists(cfg_path):
        try:
            cfg_df = pd.read_csv(cfg_path)
            cfg_dict = cfg_df.set_index('ticker').to_dict('index')
        except Exception:
            pass
            
    icb_map = {
        '05': 'Dầu khí',
        '13': 'Hóa chất',
        '17': 'Tài nguyên Cơ bản',
        '23': 'Xây dựng & Vật liệu',
        '27': 'Hàng & Dịch vụ Công nghiệp',
        '33': 'Thực phẩm & Đồ uống',
        '35': 'Thực phẩm & Đồ uống',
        '37': 'Hàng cá nhân & Gia dụng',
        '45': 'Y tế & Dược phẩm',
        '53': 'Bán lẻ',
        '55': 'Truyền thông',
        '57': 'Du lịch & Giải trí',
        '65': 'Viễn thông',
        '75': 'Điện, Nước & Khí đốt',
        '83': 'Ngân hàng',
        '85': 'Bảo hiểm',
        '86': 'Bất động sản',
        '87': 'Dịch vụ Tài chính & Chứng khoán',
        '95': 'Công nghệ Thông tin'
    }

    company_rows = []
    for t in all_tickers:
        prof = profiles.get(t, {})
        cfg = cfg_dict.get(t, {})
        
        c_name = cfg.get('company_name') or prof.get('companyName') or t
        s_name = prof.get('shortName') or cfg.get('company_name') or t
        
        exch = cfg.get('exchange') or prof.get('exchange') or 'HOSE'
        if exch in ('HSX', 'HOSE'):
            exch = 'HOSE'
        elif exch in ('HNX', 'HASTC'):
            exch = 'HNX'
            
        ind = cfg.get('industry')
        if not ind:
            icb = str(prof.get('icbCode') or '').zfill(4)
            ind = icb_map.get(icb[:2], 'Khác')
            
        cap = prof.get('charterCapital')
        cap_bvnd = round(float(cap) / 1e9, 2) if cap and pd.notna(cap) else 0.0
        
        vol = prof.get('listingVolume')
        vol_mil = round(float(vol) / 1e6, 2) if vol and pd.notna(vol) else 0.0
        
        is_vn30 = 'VN30' if t in vn30_tickers else 'Ngoài VN30'
        is_hnx30 = 'HNX30' if t in hnx30_tickers else 'Ngoài HNX30'
        basket = 'VN30' if t in vn30_tickers else ('HNX30' if t in hnx30_tickers else 'Khác')
        
        company_rows.append({
            'Ticker': t,
            'CompanyName': str(c_name).strip(),
            'ShortName': str(s_name).strip(),
            'Industry': str(ind).strip(),
            'Exchange': str(exch).strip(),
            'CharterCapital_BVND': cap_bvnd,
            'IssueShare_Million': vol_mil,
            'OutstandingShare_Million': vol_mil,
            'Is_VN30': is_vn30,
            'Is_HNX30': is_hnx30,
            'Index_Basket': basket
        })
        
    dim_company_df = pd.DataFrame(company_rows)
    company_csv = os.path.join(data_dir, "Dim_Company.csv")
    dim_company_df.to_csv(company_csv, index=False, encoding='utf-8-sig')
    print(f"  -> {company_csv} ({len(dim_company_df):,} companies: {len(vn30_tickers)} VN30, {len(dim_company_df)-len(vn30_tickers)} Other)")

    # -------------------------------------------------------------
    # 2. Dim_Date (Full Range: 2000 to 2036 - covers all IPO dates)
    # -------------------------------------------------------------
    print("2. Exporting Dim_Date (2000 - 2036 full timeline)...")
    date_csv = os.path.join(data_dir, "Dim_Date.csv")
    dates = pd.date_range("2000-01-01", "2036-12-31")
    day_map = {
        0: 'Thứ Hai', 1: 'Thứ Ba', 2: 'Thứ Tư', 3: 'Thứ Năm',
        4: 'Thứ Sáu', 5: 'Thứ Bảy', 6: 'Chủ Nhật'
    }
    dim_date_df = pd.DataFrame({
        'DateKey': dates.strftime('%Y%m%d').astype(int),
        'Date': dates.strftime('%Y-%m-%d'),
        'Year': dates.year,
        'Quarter': 'Q' + dates.quarter.astype(str),
        'Month': dates.month,
        'Day': dates.day,
        'MonthYear': dates.strftime('%m/%Y'),
        'YearQuarter': dates.strftime('%Y-Q') + dates.quarter.astype(str),
        'DayOfWeek': dates.dayofweek.map(day_map),
        'IsWeekend': dates.dayofweek >= 5
    })
    dim_date_df.to_csv(date_csv, index=False, encoding='utf-8-sig')
    print(f"  -> {date_csv} ({len(dim_date_df):,} rows)")

    # -------------------------------------------------------------
    # 3. Fact_Stock_Price (All tickers from IPO 2000 to 2026)
    # -------------------------------------------------------------
    print("3. Exporting Fact_Stock_Price (All tickers from inception)...")
    price_csv = os.path.join(data_dir, "Fact_Stock_Price.csv")
    con.execute(f"""
        COPY (
            SELECT 
                ticker AS Ticker,
                date_key AS DateKey,
                ROUND(CASE WHEN open IS NULL OR isnan(open) THEN 0.0 ELSE open END, 2) AS OpenPrice,
                ROUND(CASE WHEN high IS NULL OR isnan(high) THEN 0.0 ELSE high END, 2) AS HighPrice,
                ROUND(CASE WHEN low IS NULL OR isnan(low) THEN 0.0 ELSE low END, 2) AS LowPrice,
                ROUND(CASE WHEN close IS NULL OR isnan(close) THEN 0.0 ELSE close END, 2) AS ClosePrice,
                CASE WHEN volume IS NULL OR isnan(volume) THEN 0 ELSE volume END AS Volume,
                ROUND(CASE WHEN close IS NULL OR isnan(close) OR volume IS NULL OR isnan(volume) THEN 0.0 ELSE (close * volume) / 1e9 END, 3) AS TradeValue_BVND,
                ROUND(CASE WHEN close IS NULL OR isnan(close) OR open IS NULL OR isnan(open) THEN 0.0 ELSE close - open END, 2) AS PriceChange,
                ROUND(CASE WHEN open IS NULL OR isnan(open) OR open <= 0 OR close IS NULL OR isnan(close) THEN 0.0 ELSE ((close - open) / open) * 100 END, 2) AS PriceChangePct
            FROM mart.fact_stock_price
            ORDER BY ticker, date_key
        ) TO '{price_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    price_count = con.execute("SELECT count(*) FROM mart.fact_stock_price").fetchone()[0]
    print(f"  -> {price_csv} ({price_count:,} rows)")

    # -------------------------------------------------------------
    # 4. Fact_Foreign_Trading (All tickers from inception)
    # -------------------------------------------------------------
    print("4. Exporting Fact_Foreign_Trading (All tickers from inception)...")
    foreign_csv = os.path.join(data_dir, "Fact_Foreign_Trading.csv")
    con.execute(f"""
        COPY (
            SELECT 
                ticker AS Ticker,
                date_key AS DateKey,
                COALESCE(foreign_buy_vol, 0) AS ForeignBuyVol,
                ROUND(COALESCE(foreign_buy_val, 0.0) / 1e9, 3) AS ForeignBuyVal_BVND,
                COALESCE(foreign_sell_vol, 0) AS ForeignSellVol,
                ROUND(COALESCE(foreign_sell_val, 0.0) / 1e9, 3) AS ForeignSellVal_BVND,
                COALESCE(net_vol, 0) AS NetForeignVol,
                ROUND(COALESCE(net_val, 0.0) / 1e9, 3) AS NetForeignVal_BVND,
                COALESCE(room_left, 0) AS RoomLeft,
                ROUND(COALESCE(ownership_pct, 0.0), 2) AS OwnershipPct
            FROM mart.fact_foreign_trading
            ORDER BY ticker, date_key
        ) TO '{foreign_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    foreign_count = con.execute("SELECT count(*) FROM mart.fact_foreign_trading").fetchone()[0]
    print(f"  -> {foreign_csv} ({foreign_count:,} rows)")

    # -------------------------------------------------------------
    # 5. Fact_Financial_Summary (From mart.fact_financial_summary view)
    # -------------------------------------------------------------
    print("5. Exporting Fact_Financial_Summary (Full history of quarterly financial statements)...")
    fin_csv = os.path.join(data_dir, "Fact_Financial_Summary.csv")
    con.execute(f"""
        COPY (
            SELECT 
                ticker AS Ticker,
                year AS Year,
                quarter AS Quarter,
                period AS Period,
                revenue_bvnd AS Revenue_BVND,
                net_profit_bvnd AS NetProfit_BVND,
                current_assets_bvnd AS CurrentAssets_BVND,
                non_current_assets_bvnd AS NonCurrentAssets_BVND,
                total_assets_bvnd AS TotalAssets_BVND,
                total_liabilities_bvnd AS TotalLiabilities_BVND,
                equity_bvnd AS Equity_BVND,
                operating_cash_flow_bvnd AS OperatingCashFlow_BVND
            FROM mart.fact_financial_summary
            ORDER BY ticker, year, quarter
        ) TO '{fin_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    fin_count = con.execute("SELECT count(*) FROM mart.fact_financial_summary").fetchone()[0]
    print(f"  -> {fin_csv} ({fin_count:,} quarterly financial statements)")

    # -------------------------------------------------------------
    # 6. Dim_Financial_Indicators (All tickers, 0.0 for missing)
    # -------------------------------------------------------------
    print("6. Exporting Dim_Financial_Indicators (P/E, P/B, ROE, ROA, EPS...)...")
    ind_records = []
    ind_rows = con.execute("SELECT ticker, data FROM mart.dim_financial_indicators WHERE data IS NOT NULL").fetchall()
    for t, raw_json in ind_rows:
        try:
            items = json.loads(raw_json)
            row = {
                "Ticker": t,
                "PE": 0.0, "PB": 0.0, "PS": 0.0, "EPS": 0.0,
                "ROE": 0.0, "ROA": 0.0, "NetMargin": 0.0, "GrossMargin": 0.0,
                "DebtToEquity": 0.0, "CurrentRatio": 0.0
            }
            for it in items:
                name = it.get('shortName') or it.get('name')
                val = it.get('value')
                if val is None or pd.isna(val): continue
                val = round(float(val), 2)
                if name == 'P/E': row['PE'] = val
                elif name == 'P/B': row['PB'] = val
                elif name == 'P/S': row['PS'] = val
                elif name == 'EPS': row['EPS'] = val
                elif name == 'ROE': row['ROE'] = val
                elif name == 'ROA': row['ROA'] = val
                elif name == '%Lãi ròng': row['NetMargin'] = val
                elif name == '%Lãi gộp': row['GrossMargin'] = val
                elif name == 'Nợ/VCSH': row['DebtToEquity'] = val
                elif name in ('TT Hiện hành', 'CurrentRatio'): row['CurrentRatio'] = val
            ind_records.append(row)
        except Exception:
            pass
            
    ind_df = pd.DataFrame(ind_records)
    ind_csv = os.path.join(data_dir, "Dim_Financial_Indicators.csv")
    ind_df.to_csv(ind_csv, index=False, encoding='utf-8-sig')
    print(f"  -> {ind_csv} ({len(ind_df):,} rows)")

    # -------------------------------------------------------------
    # 7. Fact_Dividends (Zero NaN guarantee)
    # -------------------------------------------------------------
    print("7. Exporting Fact_Dividends (Clean numeric values, 0.0 for NaNs)...")
    div_csv = os.path.join(data_dir, "Fact_Dividends.csv")
    con.execute(f"""
        COPY (
            SELECT 
                ticker AS Ticker,
                year AS Year,
                COALESCE(cash_dividend, 0.0) AS CashDividend_VND,
                COALESCE(stock_dividend, 0.0) AS StockDividend_Pct,
                ROUND(COALESCE(total_assets, 0.0) / 1e9, 2) AS TotalAssets_BVND,
                ROUND(COALESCE(equity, 0.0) / 1e9, 2) AS Equity_BVND
            FROM mart.fact_dividends
            ORDER BY ticker, year DESC
        ) TO '{div_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    div_count = con.execute("SELECT count(*) FROM mart.fact_dividends").fetchone()[0]
    print(f"  -> {div_csv} ({div_count:,} rows)")

    # -------------------------------------------------------------
    # 8. Fact_Corporate_Events (Zero NaN guarantee)
    # -------------------------------------------------------------
    print("8. Exporting Fact_Corporate_Events (Clean text and values)...")
    events_csv = os.path.join(data_dir, "Fact_Corporate_Events.csv")
    con.execute(f"""
        COPY (
            SELECT 
                ticker AS Ticker,
                COALESCE(CAST(strftime(TRY_CAST(event_date AS DATE), '%Y%m%d') AS INTEGER), 20240101) AS DateKey,
                CAST(event_date AS VARCHAR) AS EventDate,
                COALESCE(event_type, 'Khác') AS EventType,
                REGEXP_REPLACE(REGEXP_REPLACE(COALESCE(NULLIF(TRIM(event_desc), ''), 'Thông tin sự kiện'), '[\\r\\n\\t]+', ' ', 'g'), '\\s+', ' ', 'g') AS EventDescription,
                COALESCE(dividend, 0.0) AS Dividend,
                COALESCE(ratio, 0.0) AS Ratio,
                COALESCE(source, 'Hệ thống') AS Source
            FROM mart.fact_corporate_events
            ORDER BY event_date DESC
        ) TO '{events_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    events_count = con.execute("SELECT count(*) FROM mart.fact_corporate_events").fetchone()[0]
    print(f"  -> {events_csv} ({events_count:,} rows)")
    # -------------------------------------------------------------
    # 9. Fact_Global_Macro (Gold, Oil, Forex, Global Indexes)
    # -------------------------------------------------------------
    print("9. Exporting Fact_Global_Macro (Vĩ mô thế giới & Tỷ giá)...")
    macro_csv = os.path.join(data_dir, "Fact_Global_Macro.csv")
    con.execute(f"""
        COPY (
            SELECT 
                date_key AS DateKey,
                CAST(full_date AS VARCHAR) AS FullDate,
                symbol AS Symbol,
                COALESCE(indicator_name, symbol) AS IndicatorName,
                COALESCE(close_price, 0.0) AS ClosePrice
            FROM mart.fact_global_macro
            ORDER BY date_key DESC, symbol
        ) TO '{macro_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    macro_count = con.execute("SELECT count(*) FROM mart.fact_global_macro").fetchone()[0]
    print(f"  -> {macro_csv} ({macro_count:,} rows)")

    # -------------------------------------------------------------
    # 10. Fact_Vietnam_Macro (GDP, CPI, FDI...)
    # -------------------------------------------------------------
    print("10. Exporting Fact_Vietnam_Macro (Chỉ số kinh tế Việt Nam)...")
    vn_macro_csv = os.path.join(data_dir, "Fact_Vietnam_Macro.csv")
    con.execute(f"""
        COPY (
            SELECT 
                year AS Year,
                indicator AS Indicator,
                COALESCE(value, 0.0) AS Value
            FROM mart.fact_vietnam_macro
            ORDER BY year DESC, indicator
        ) TO '{vn_macro_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    vn_macro_count = con.execute("SELECT count(*) FROM mart.fact_vietnam_macro").fetchone()[0]
    print(f"  -> {vn_macro_csv} ({vn_macro_count:,} rows)")

    # Helper cleaning functions to prevent multiline CSV corruption in Power BI
    def clean_html_text(text):
        if not text or pd.isna(text):
            return ""
        s = str(text)
        s = html.unescape(s)
        s = re.sub(r'</?(?:li|p|br|div|tr|h\d)\b[^>]*>', ' ', s, flags=re.IGNORECASE)
        s = re.sub(r'<[^>]+>', '', s)
        s = re.sub(r'[\r\n\t]+', ' ', s)
        s = re.sub(r'\s{2,}', ' ', s)
        return s.strip()

    def clean_json_str(data_str):
        if not data_str or pd.isna(data_str):
            return "{}"
        try:
            obj = json.loads(data_str)
            return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))
        except Exception:
            return str(data_str).replace('\r', ' ').replace('\n', ' ').strip()

    # -------------------------------------------------------------
    # 11. Dim_Profile (Flattened with clean Vietnamese text + RawData compatibility)
    # -------------------------------------------------------------
    print("11. Exporting Dim_Profile (Flattened with clean Vietnamese text)...")
    p_profile_raw = os.path.join(project_root, "data", "raw", "companies", "profile.csv")
    if os.path.exists(p_profile_raw):
        raw_prof = pd.read_csv(p_profile_raw)
        # Fetch raw JSON from mart.dim_profile to preserve RawData compatibility
        raw_dict = dict(con.execute("SELECT ticker, data FROM mart.dim_profile WHERE data IS NOT NULL").fetchall())
        clean_prof = pd.DataFrame({
            'Ticker': raw_prof['ticker'],
            'RawData': raw_prof['ticker'].map(raw_dict).apply(clean_json_str),
            'CompanyName': raw_prof['companyName'].apply(clean_html_text),
            'ShortName': raw_prof['shortName'].apply(clean_html_text),
            'InternationalName': raw_prof['internationalName'].apply(clean_html_text),
            'HeadQuarters': raw_prof['headQuarters'].apply(clean_html_text),
            'Phone': raw_prof['phone'].apply(clean_html_text),
            'Email': raw_prof['email'].apply(clean_html_text),
            'Website': raw_prof['webAddress'].apply(clean_html_text),
            'Overview': raw_prof['overview'].apply(clean_html_text),
            'History': raw_prof['history'].apply(clean_html_text),
            'BusinessAreas': raw_prof['businessAreas'].apply(clean_html_text)
        })
        prof_csv = os.path.join(data_dir, "Dim_Profile.csv")
        clean_prof.to_csv(prof_csv, index=False, encoding='utf-8-sig')
        print(f"  -> {prof_csv} ({len(clean_prof):,} rows, 12 columns)")

    # -------------------------------------------------------------
    # 12. Dim_Fundamentals (Clean tabular fundamentals + RawData compatibility)
    # -------------------------------------------------------------
    print("12. Exporting Dim_Fundamentals (Clean tabular fundamentals)...")
    p_fund_raw = os.path.join(project_root, "data", "raw", "companies", "fundamentals.csv")
    if os.path.exists(p_fund_raw):
        raw_fund = pd.read_csv(p_fund_raw)
        fund_dict = dict(con.execute("SELECT ticker, fundamentals_data AS data FROM mart.dim_financial_indicators WHERE fundamentals_data IS NOT NULL").fetchall())
        clean_fund = pd.DataFrame({
            'Ticker': raw_fund['ticker'],
            'RawData': raw_fund['ticker'].map(fund_dict).apply(clean_json_str),
            'SharesOutstanding': raw_fund['sharesOutstanding'],
            'FreeShares': raw_fund['freeShares'],
            'Beta': raw_fund['beta'],
            'Dividend': raw_fund['dividend'],
            'DividendYield': raw_fund['dividendYield'],
            'MarketCap': raw_fund['marketCap'],
            'Low52Week': raw_fund['low52Week'],
            'High52Week': raw_fund['high52Week'],
            'PE': raw_fund['pe']
        })
        fund_csv = os.path.join(data_dir, "Dim_Fundamentals.csv")
        clean_fund.to_csv(fund_csv, index=False, encoding='utf-8-sig')
        print(f"  -> {fund_csv} ({len(clean_fund):,} rows, 11 columns)")
    
    con.close()
    print("\n✅ All Star Schema tables successfully exported to:", data_dir)

if __name__ == "__main__":
    export_all()
