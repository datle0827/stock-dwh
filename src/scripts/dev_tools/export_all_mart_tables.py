import os
import sys
import json
import time
import duckdb
import pandas as pd

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

from pathlib import Path

def export_all() -> bool:
    src_root = Path(__file__).resolve().parents[2]
    serving_root = src_root / "serving"
    if not serving_root.exists():
        print(f"[!] Bỏ qua export Power BI CSV vì chưa mount thư mục serving tại: {serving_root}")
        return False

    pbi_dir = str(serving_root / "powerbi")
    data_dir = os.path.join(pbi_dir, "data")
    os.makedirs(data_dir, exist_ok=True)

    src_dir = str(src_root)
    if src_dir not in sys.path:
        sys.path.insert(0, src_dir)
    from pipeline.lakehouse.catalog import get_lakehouse_con
    print(f"Connecting to Lakehouse Gold via in-memory DuckDB (zero lock, direct Delta Scan)...")
    con = get_lakehouse_con(in_memory=True)
    
    # -------------------------------------------------------------
    # 0. Check mart.fact_corporate_events in DuckDB first
    # -------------------------------------------------------------
    print("\n--- 0. Checking mart.fact_corporate_events ---")
    try:
        ev_cnt = con.execute("SELECT count(*) FROM mart.fact_corporate_events").fetchone()[0]
        print(f"  -> mart.fact_corporate_events: {ev_cnt:,} rows")
    except Exception as e:
        print(f"  -> mart.fact_corporate_events error: {e}")
    
    # -------------------------------------------------------------
    # 1. Dim_Company
    # -------------------------------------------------------------
    print("\n--- 1. Dim_Company ---")
    all_tickers_query = """
        SELECT DISTINCT ticker FROM mart.dim_company
        ORDER BY ticker
    """
    all_tickers = [r[0] for r in con.execute(all_tickers_query).fetchall() if r[0]]
    dim_comp_map = {}
    for row in con.execute("""
        SELECT ticker, company_name, short_name, industry, exchange, index_basket
        FROM mart.dim_company
    """).fetchall():
        dim_comp_map[row[0]] = {
            'company_name': row[1],
            'short_name': row[2],
            'industry': row[3],
            'exchange': row[4],
            'index_basket': row[5],
        }
    
    profiles = {}
    for t, d in con.execute("SELECT ticker, data FROM mart.dim_profile WHERE data IS NOT NULL").fetchall():
        try:
            profiles[t] = json.loads(d)
        except Exception:
            pass
            
    vn30_tickers = set(con.execute("SELECT ticker FROM mart.dim_company WHERE is_vn30=TRUE").df()['ticker'].tolist())
    hnx30_tickers = set(con.execute("SELECT ticker FROM mart.dim_company WHERE is_hnx30=TRUE").df()['ticker'].tolist())
    
    cfg_path = os.path.join(src_dir, "config", "vn30_tickers.csv")
    cfg_dict = {}
    if os.path.exists(cfg_path):
        try:
            cfg_df = pd.read_csv(cfg_path)
            cfg_dict = cfg_df.set_index('ticker').to_dict('index')
        except Exception:
            pass
            
    icb_map = {
        '05': 'Dầu khí', '13': 'Hóa chất', '17': 'Tài nguyên Cơ bản',
        '23': 'Xây dựng & Vật liệu', '27': 'Hàng & Dịch vụ Công nghiệp',
        '33': 'Thực phẩm & Đồ uống', '35': 'Thực phẩm & Đồ uống',
        '37': 'Hàng cá nhân & Gia dụng', '45': 'Y tế & Dược phẩm',
        '53': 'Bán lẻ', '55': 'Truyền thông', '57': 'Du lịch & Giải trí',
        '65': 'Viễn thông', '75': 'Điện, Nước & Khí đốt', '83': 'Ngân hàng',
        '85': 'Bảo hiểm', '86': 'Bất động sản',
        '87': 'Dịch vụ Tài chính & Chứng khoán', '95': 'Công nghệ Thông tin'
    }

    company_rows = []
    for t in all_tickers:
        prof = profiles.get(t, {})
        cfg = cfg_dict.get(t, {})
        dc = dim_comp_map.get(t, {})
        c_name = cfg.get('company_name') or dc.get('company_name') or prof.get('companyName') or t
        s_name = prof.get('shortName') or dc.get('short_name') or cfg.get('company_name') or t
        exch = cfg.get('exchange') or dc.get('exchange') or prof.get('exchange') or 'HOSE'
        if exch in ('HSX', 'HOSE'): exch = 'HOSE'
        elif exch in ('HNX', 'HASTC'): exch = 'HNX'
        ind = cfg.get('industry') or dc.get('industry')
        if not ind:
            icb = str(prof.get('icbCode') or '').zfill(4)
            ind = icb_map.get(icb[:2], 'Khác')
            
        cap = prof.get('charterCapital')
        cap_bvnd = round(float(cap) / 1e9, 2) if cap and pd.notna(cap) else 0.0
        vol = prof.get('listingVolume')
        vol_mil = round(float(vol) / 1e6, 2) if vol and pd.notna(vol) else 0.0
        
        is_vn30 = 'VN30' if t in vn30_tickers else 'Ngoài VN30'
        is_hnx30 = 'HNX30' if t in hnx30_tickers else 'Ngoài HNX30'
        basket = dc.get('index_basket') or ('VN30' if t in vn30_tickers else ('HNX30' if t in hnx30_tickers else 'Khác'))
        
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
    print(f"  -> {company_csv} ({len(dim_company_df):,} rows)")

    # -------------------------------------------------------------
    # 2. Dim_Date
    # -------------------------------------------------------------
    print("\n--- 2. Dim_Date ---")
    date_csv = os.path.join(data_dir, "Dim_Date.csv")
    dates = pd.date_range("2000-01-01", "2036-12-31")
    day_map = {0: 'Thứ Hai', 1: 'Thứ Ba', 2: 'Thứ Tư', 3: 'Thứ Năm', 4: 'Thứ Sáu', 5: 'Thứ Bảy', 6: 'Chủ Nhật'}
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
    # 3. Dim_Source
    # -------------------------------------------------------------
    print("\n--- 3. Dim_Source ---")
    source_csv = os.path.join(data_dir, "Dim_Source.csv")
    con.execute(f"""
        COPY (
            SELECT 
                source_id AS SourceId,
                source_name AS SourceName,
                COALESCE(source_type, 'API/Crawler') AS SourceType,
                COALESCE(coverage, 'Toàn thị trường') AS Coverage,
                COALESCE(canonical_url, '') AS CanonicalUrl
            FROM mart.dim_source
            ORDER BY source_id
        ) TO '{source_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    src_cnt = con.execute("SELECT count(*) FROM mart.dim_source").fetchone()[0]
    print(f"  -> {source_csv} ({src_cnt:,} rows)")

    # -------------------------------------------------------------
    # 4. Dim_Financial_Indicators (Hợp nhất toàn diện: Chỉ số tài chính & Định giá)
    # -------------------------------------------------------------
    print("\n--- 4. Dim_Financial_Indicators (Unified comprehensive indicators) ---")
    ind_df = con.execute("""
        SELECT 
            ticker AS Ticker,
            COALESCE(ROUND(pe, 2), 0.0) AS PE,
            COALESCE(ROUND(pb, 2), 0.0) AS PB,
            COALESCE(ROUND(ps, 2), 0.0) AS PS,
            COALESCE(ROUND(eps, 2), 0.0) AS EPS,
            COALESCE(ROUND(roe, 2), 0.0) AS ROE,
            COALESCE(ROUND(roa, 2), 0.0) AS ROA,
            COALESCE(ROUND(roic, 2), 0.0) AS ROIC,
            COALESCE(ROUND(roce, 2), 0.0) AS ROCE,
            COALESCE(ROUND(net_profit_margin, 2), 0.0) AS NetMargin,
            COALESCE(ROUND(gross_margin, 2), 0.0) AS GrossMargin,
            COALESCE(ROUND(ebit_margin, 2), 0.0) AS EBITMargin,
            COALESCE(ROUND(operating_margin, 2), 0.0) AS OperatingMargin,
            COALESCE(ROUND(debt_to_equity, 2), 0.0) AS DebtToEquity,
            COALESCE(ROUND(current_ratio, 2), 0.0) AS CurrentRatio,
            COALESCE(ROUND(quick_ratio, 2), 0.0) AS QuickRatio,
            COALESCE(ROUND(interest_coverage, 2), 0.0) AS InterestCoverage,
            COALESCE(ROUND(asset_turnover, 2), 0.0) AS AssetTurnover,
            COALESCE(ROUND(inventory_turnover, 2), 0.0) AS InventoryTurnover,
            COALESCE(ROUND(receivables_turnover, 2), 0.0) AS ReceivablesTurnover,
            COALESCE(ROUND(current_asset_turnover, 2), 0.0) AS CurrentAssetTurnover,
            COALESCE(ROUND(market_cap / 1e9, 2), 0.0) AS MarketCap_BVND,
            COALESCE(ROUND(beta, 2), 0.0) AS Beta,
            COALESCE(ROUND(dividend, 2), 0.0) AS Dividend_VND,
            COALESCE(ROUND(dividend_yield * 100, 2), 0.0) AS DividendYield_Pct,
            COALESCE(ROUND(shares_outstanding / 1e6, 2), 0.0) AS SharesOutstanding_Million,
            COALESCE(ROUND(free_shares / 1e6, 2), 0.0) AS FreeShares_Million,
            COALESCE(ROUND(foreign_ownership * 100, 2), 0.0) AS ForeignOwnership_Pct,
            COALESCE(ROUND(insider_ownership * 100, 2), 0.0) AS InsiderOwnership_Pct,
            COALESCE(ROUND(institution_ownership * 100, 2), 0.0) AS InstitutionOwnership_Pct
        FROM mart.dim_financial_indicators
        ORDER BY ticker
    """).df()
    ind_csv = os.path.join(data_dir, "Dim_Financial_Indicators.csv")
    ind_df.to_csv(ind_csv, index=False, encoding='utf-8-sig')
    print(f"  -> {ind_csv} ({len(ind_df):,} rows, {len(ind_df.columns)} columns)")

    # -------------------------------------------------------------
    # 5. Dim_Profile (Raw dimension table)
    # -------------------------------------------------------------
    print("\n--- 5. Dim_Profile ---")
    prof_csv = os.path.join(data_dir, "Dim_Profile.csv")
    con.execute(f"""
        COPY (
            SELECT ticker AS Ticker, data AS RawData
            FROM mart.dim_profile
            ORDER BY ticker
        ) TO '{prof_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    print(f"  -> {prof_csv} exported")

    # -------------------------------------------------------------
    # 6. Fact_Stock_Price
    # -------------------------------------------------------------
    print("\n--- 6. Fact_Stock_Price ---")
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
    cnt = con.execute("SELECT count(*) FROM mart.fact_stock_price").fetchone()[0]
    print(f"  -> {price_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 7. Fact_Foreign_Trading
    # -------------------------------------------------------------
    print("\n--- 7. Fact_Foreign_Trading ---")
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
    cnt = con.execute("SELECT count(*) FROM mart.fact_foreign_trading").fetchone()[0]
    print(f"  -> {foreign_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 8. Fact_Financial_Summary
    # -------------------------------------------------------------
    print("\n--- 8. Fact_Financial_Summary ---")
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
    cnt = con.execute("SELECT count(*) FROM mart.fact_financial_summary").fetchone()[0]
    print(f"  -> {fin_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 9. Fact_Dividends
    # -------------------------------------------------------------
    print("\n--- 9. Fact_Dividends ---")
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
    cnt = con.execute("SELECT count(*) FROM mart.fact_dividends").fetchone()[0]
    print(f"  -> {div_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 10. Fact_Corporate_Events (100% VN & Normalized Dates)
    # -------------------------------------------------------------
    print("\n--- 10. Fact_Corporate_Events (100% Vietnamese, Capped to 2026) ---")
    events_csv = os.path.join(data_dir, "Fact_Corporate_Events.csv")
    con.execute(f"""
        COPY (
            SELECT 
                ticker AS Ticker,
                COALESCE(CAST(strftime(TRY_CAST(event_date AS DATE), '%Y%m%d') AS INTEGER), 20240101) AS DateKey,
                CAST(event_date AS VARCHAR) AS EventDate,
                COALESCE(event_type, 'Khác') AS EventType,
                COALESCE(NULLIF(TRIM(event_desc), ''), 'Thông tin sự kiện') AS EventDescription,
                COALESCE(dividend, 0.0) AS Dividend,
                COALESCE(ratio, 0.0) AS Ratio,
                COALESCE(source, 'Hệ thống') AS Source
            FROM mart.fact_corporate_events
            ORDER BY event_date DESC
        ) TO '{events_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    cnt = con.execute("SELECT count(*) FROM mart.fact_corporate_events").fetchone()[0]
    print(f"  -> {events_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 11. Fact_Market_Index
    # -------------------------------------------------------------
    print("\n--- 11. Fact_Market_Index ---")
    index_csv = os.path.join(data_dir, "Fact_Market_Index.csv")
    con.execute(f"""
        COPY (
            SELECT 
                symbol AS Symbol,
                index_name AS IndexName,
                CAST(trade_date AS VARCHAR) AS TradeDate,
                date_key AS DateKey,
                COALESCE(open, 0.0) AS OpenPrice,
                COALESCE(high, 0.0) AS HighPrice,
                COALESCE(low, 0.0) AS LowPrice,
                COALESCE(close, 0.0) AS ClosePrice,
                COALESCE(volume, 0) AS Volume,
                COALESCE(change_val, 0.0) AS ChangeVal,
                COALESCE(change_pct, 0.0) AS ChangePct
            FROM mart.fact_market_index
            ORDER BY symbol, date_key
        ) TO '{index_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    cnt = con.execute("SELECT count(*) FROM mart.fact_market_index").fetchone()[0]
    print(f"  -> {index_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 12. Fact_Global_Macro
    # -------------------------------------------------------------
    print("\n--- 12. Fact_Global_Macro ---")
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
    cnt = con.execute("SELECT count(*) FROM mart.fact_global_macro").fetchone()[0]
    print(f"  -> {macro_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 13. Fact_Vietnam_Macro
    # -------------------------------------------------------------
    print("\n--- 13. Fact_Vietnam_Macro ---")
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
    cnt = con.execute("SELECT count(*) FROM mart.fact_vietnam_macro").fetchone()[0]
    print(f"  -> {vn_macro_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 14. Fact_Exchange_Rate
    # -------------------------------------------------------------
    print("\n--- 14. Fact_Exchange_Rate ---")
    fx_csv = os.path.join(data_dir, "Fact_Exchange_Rate.csv")
    con.execute(f"""
        COPY (
            SELECT 
                date_key AS DateKey,
                currency AS Currency,
                COALESCE(buy, 0.0) AS BuyRate,
                COALESCE(transfer, 0.0) AS TransferRate,
                COALESCE(sell, 0.0) AS SellRate,
                COALESCE(source, 'VCB') AS Source
            FROM mart.fact_exchange_rate
            ORDER BY date_key DESC, currency
        ) TO '{fx_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    cnt = con.execute("SELECT count(*) FROM mart.fact_exchange_rate").fetchone()[0]
    print(f"  -> {fx_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 15. Fact_Interest_Rate
    # -------------------------------------------------------------
    print("\n--- 15. Fact_Interest_Rate ---")
    ir_csv = os.path.join(data_dir, "Fact_Interest_Rate.csv")
    con.execute(f"""
        COPY (
            SELECT 
                date_key AS DateKey,
                bank AS Bank,
                term AS Term,
                COALESCE(rate_pct, 0.0) AS RatePct
            FROM mart.fact_interest_rate
            ORDER BY date_key DESC, bank, term
        ) TO '{ir_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    cnt = con.execute("SELECT count(*) FROM mart.fact_interest_rate").fetchone()[0]
    print(f"  -> {ir_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 16. Bridge_News_Ticker
    # -------------------------------------------------------------
    print("\n--- 16. Bridge_News_Ticker ---")
    bridge_csv = os.path.join(data_dir, "Bridge_News_Ticker.csv")
    con.execute(f"""
        COPY (
            SELECT 
                news_id AS NewsId,
                ticker AS Ticker
            FROM mart.bridge_news_ticker
            ORDER BY news_id, ticker
        ) TO '{bridge_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    cnt = con.execute("SELECT count(*) FROM mart.bridge_news_ticker").fetchone()[0]
    print(f"  -> {bridge_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 17. Fact_News (Cleaned, essential metadata)
    # -------------------------------------------------------------
    print("\n--- 17. Fact_News ---")
    news_csv = os.path.join(data_dir, "Fact_News.csv")
    con.execute(f"""
        COPY (
            SELECT 
                news_id AS NewsId,
                COALESCE(REPLACE(title, '\n', ' '), '') AS Title,
                COALESCE(author, '') AS Author,
                COALESCE(source, '') AS Source,
                COALESCE(category, '') AS Category,
                COALESCE(info_type, '') AS InfoType,
                COALESCE(CAST(strftime(TRY_CAST(published_at AS TIMESTAMP), '%Y%m%d') AS INTEGER), 20240101) AS DateKey,
                CAST(published_at AS VARCHAR) AS PublishedAt,
                COALESCE(sentiment, 0.0) AS Sentiment,
                COALESCE(url, '') AS Url
            FROM mart.fact_news
            ORDER BY published_at DESC
        ) TO '{news_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    cnt = con.execute("SELECT count(*) FROM mart.fact_news").fetchone()[0]
    print(f"  -> {news_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 18. Fact_Documents
    # -------------------------------------------------------------
    print("\n--- 18. Fact_Documents ---")
    doc_csv = os.path.join(data_dir, "Fact_Documents.csv")
    con.execute(f"""
        COPY (
            SELECT 
                doc_id AS DocId,
                ticker AS Ticker,
                COALESCE(REPLACE(title, '\n', ' '), '') AS Title,
                COALESCE(source, '') AS Source,
                COALESCE(category, '') AS Category,
                COALESCE(info_type, '') AS InfoType,
                COALESCE(doc_type, '') AS DocType,
                COALESCE(fiscal_year, 0) AS FiscalYear,
                COALESCE(fiscal_period, '') AS FiscalPeriod,
                COALESCE(is_consolidated, FALSE) AS IsConsolidated,
                COALESCE(is_audited, FALSE) AS IsAudited,
                COALESCE(CAST(strftime(TRY_CAST(published_date AS DATE), '%Y%m%d') AS INTEGER), 20240101) AS DateKey,
                CAST(published_date AS VARCHAR) AS PublishedDate,
                COALESCE(document_url, '') AS DocumentUrl
            FROM mart.fact_documents
            ORDER BY published_date DESC
        ) TO '{doc_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    cnt = con.execute("SELECT count(*) FROM mart.fact_documents").fetchone()[0]
    print(f"  -> {doc_csv} ({cnt:,} rows)")

    # -------------------------------------------------------------
    # 19. Fact_Financial_Reports (Granular BCTC line items)
    # -------------------------------------------------------------
    print("\n--- 19. Fact_Financial_Reports ---")
    rpt_csv = os.path.join(data_dir, "Fact_Financial_Reports.csv")
    t0 = time.time()
    con.execute(f"""
        COPY (
            SELECT 
                ticker AS Ticker,
                report_type AS ReportType,
                item_id AS ItemId,
                COALESCE(item_name, '') AS ItemName,
                COALESCE(parent_id, 0) AS ParentId,
                COALESCE(level, 0) AS Level,
                year AS Year,
                quarter AS Quarter,
                COALESCE(value, 0.0) AS Value
            FROM mart.fact_financial_reports
            ORDER BY ticker, report_type, year DESC, quarter DESC, item_id
        ) TO '{rpt_csv.replace(chr(92), "/")}' (HEADER, DELIMITER ',')
    """)
    cnt = con.execute("SELECT count(*) FROM mart.fact_financial_reports").fetchone()[0]
    print(f"  -> {rpt_csv} ({cnt:,} rows exported in {time.time()-t0:.2f}s)")

    con.close()
    print("\n==================================================================")
    print("✅ ALL 19+ MART TABLES SUCCESSFULLY EXPORTED TO:", data_dir)
    print("==================================================================")
    return True

if __name__ == "__main__":
    export_all()
