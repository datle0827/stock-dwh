# -*- coding: utf-8 -*-
"""
Script nạp toàn bộ dữ liệu thô từ đĩa (data/raw/) vào schema `raw` trong DuckDB.
Tạo nên kiến trúc 3 tầng Medallion chuẩn chỉnh:
  Raw (Dữ liệu gốc nguyên bản) -> Staging (Làm sạch & khử nhiễu) -> Mart (Kho phân tích)
"""
import os
import sys
import glob
import time
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pipeline.utils import db
from pipeline.lakehouse.config import RAW_DATA_PATH

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("load_raw")

def load_all_raw_to_db(con=None):
    if con is None:
        con = db.connect()
    
    raw_str = RAW_DATA_PATH.as_posix()
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
    log.info("=" * 65)
    log.info(" BẮT ĐẦU ĐỔ DỮ LIỆU TẦNG RAW VÀO DUCKDB (SCHEMA: raw)")
    log.info("=" * 65)

    # 1. raw.raw_company_profile
    t0 = time.time()
    p_profile = f"{raw_str}/companies/profile.csv"
    if os.path.exists(p_profile):
        con.execute(f"CREATE OR REPLACE TABLE raw.raw_company_profile AS SELECT * FROM read_csv_auto('{p_profile}')")
        cnt = con.execute("SELECT count(*) FROM raw.raw_company_profile").fetchone()[0]
        log.info(f"-> raw.raw_company_profile: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    # 2. raw.raw_dividends
    t0 = time.time()
    p_div = f"{raw_str}/companies/dividends.csv"
    if os.path.exists(p_div):
        con.execute(f"CREATE OR REPLACE TABLE raw.raw_dividends AS SELECT * FROM read_csv_auto('{p_div}')")
        cnt = con.execute("SELECT count(*) FROM raw.raw_dividends").fetchone()[0]
        log.info(f"-> raw.raw_dividends: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    # 3. raw.raw_fundamentals & financial_indicators
    t0 = time.time()
    p_fund = f"{raw_str}/companies/fundamentals.csv"
    if os.path.exists(p_fund):
        con.execute(f"CREATE OR REPLACE TABLE raw.raw_fundamentals AS SELECT * FROM read_csv_auto('{p_fund}')")
        cnt = con.execute("SELECT count(*) FROM raw.raw_fundamentals").fetchone()[0]
        log.info(f"-> raw.raw_fundamentals: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    t0 = time.time()
    p_ind = f"{raw_str}/companies/financial_indicators.csv"
    if os.path.exists(p_ind):
        con.execute(f"CREATE OR REPLACE TABLE raw.raw_financial_indicators AS SELECT * FROM read_csv_auto('{p_ind}')")
        cnt = con.execute("SELECT count(*) FROM raw.raw_financial_indicators").fetchone()[0]
        log.info(f"-> raw.raw_financial_indicators: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    # 4. raw.raw_global_macro, exchange_rates
    t0 = time.time()
    p_gmac = f"{raw_str}/macro/global_macro/global_macro_history.csv"
    if not os.path.exists(p_gmac):
        p_gmac = f"{raw_str}/macro/global_macro_history.csv"
    if os.path.exists(p_gmac):
        con.execute(f"CREATE OR REPLACE TABLE raw.raw_global_macro AS SELECT * FROM read_csv_auto('{p_gmac}')")
        cnt = con.execute("SELECT count(*) FROM raw.raw_global_macro").fetchone()[0]
        log.info(f"-> raw.raw_global_macro: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    t0 = time.time()
    try:
        fx_files = glob.glob(f"{raw_str}/macro/exchange_rates/**/*.csv", recursive=True)
        if fx_files:
            con.execute(f"CREATE OR REPLACE TABLE raw.raw_exchange_rate AS SELECT * FROM read_csv_auto('{raw_str}/macro/exchange_rates/**/*.csv', union_by_name=True, types={{'date_time': 'VARCHAR'}})")
            cnt = con.execute("SELECT count(*) FROM raw.raw_exchange_rate").fetchone()[0]
            log.info(f"-> raw.raw_exchange_rate: {cnt:,} dòng từ {len(fx_files)} files ({time.time()-t0:.2f}s)")
        elif os.path.exists(f"{raw_str}/macro/exchange_rates.csv"):
            con.execute(f"CREATE OR REPLACE TABLE raw.raw_exchange_rate AS SELECT * FROM read_csv_auto('{raw_str}/macro/exchange_rates.csv', types={{'date_time': 'VARCHAR'}})")
            cnt = con.execute("SELECT count(*) FROM raw.raw_exchange_rate").fetchone()[0]
            log.info(f"-> raw.raw_exchange_rate: {cnt:,} dòng ({time.time()-t0:.2f}s)")
    except Exception as e_fx:
        log.warning(f"Lưu ý nạp raw_exchange_rate: {e_fx}")

    # 5. raw.raw_interest_rate
    t0 = time.time()
    ir_files = glob.glob(f"{raw_str}/interest_rates/**/*.csv", recursive=True)
    if ir_files:
        con.execute(f"CREATE OR REPLACE TABLE raw.raw_interest_rate AS SELECT * FROM read_csv_auto('{raw_str}/interest_rates/**/*.csv', union_by_name=True)")
        cnt = con.execute("SELECT count(*) FROM raw.raw_interest_rate").fetchone()[0]
        log.info(f"-> raw.raw_interest_rate: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    # 6. raw.raw_corporate_events — chỉ load partition dt= mới nhất để tránh trùng lặp
    t0 = time.time()
    ev_dirs = sorted(glob.glob(f"{raw_str}/events/dt=*"))
    if ev_dirs:
        latest_ev_dir = ev_dirs[-1].replace("\\", "/")
        ev_files_latest = glob.glob(f"{latest_ev_dir}/*.csv")
        if ev_files_latest:
            con.execute(f"CREATE OR REPLACE TABLE raw.raw_corporate_events AS SELECT * FROM read_csv_auto('{latest_ev_dir}/*.csv', union_by_name=True)")
            cnt = con.execute("SELECT count(*) FROM raw.raw_corporate_events").fetchone()[0]
            log.info(f"-> raw.raw_corporate_events: {cnt:,} dòng (partition: {ev_dirs[-1].split('=')[-1]}) ({time.time()-t0:.2f}s)")

    # 7. raw.raw_documents (226k+ documents metadata)
    t0 = time.time()
    doc_files = glob.glob(f"{raw_str}/documents/metadata/*.csv")
    if doc_files:
        con.execute(f"""
            CREATE OR REPLACE TABLE raw.raw_documents AS
            WITH dedup_docs AS (
                SELECT
                    upper(trim(CAST(ticker AS VARCHAR))) AS ticker,
                    trim(CAST(title AS VARCHAR)) AS title,
                    TRY_CAST(published_date AS DATE) AS published_date,
                    trim(CAST(document_url AS VARCHAR)) AS document_url
                FROM read_csv_auto('{raw_str}/documents/metadata/*.csv', union_by_name=True, all_varchar=True)
                WHERE document_url IS NOT NULL AND trim(CAST(document_url AS VARCHAR)) != ''
                  AND ticker IS NOT NULL AND trim(CAST(ticker AS VARCHAR)) != ''
                QUALIFY ROW_NUMBER() OVER (
                    PARTITION BY upper(trim(CAST(ticker AS VARCHAR))), trim(CAST(document_url AS VARCHAR))
                    ORDER BY TRY_CAST(published_date AS DATE) DESC NULLS LAST, length(trim(CAST(title AS VARCHAR))) DESC
                ) = 1
            ),
            numbered AS (
                SELECT
                    *,
                    row_number() OVER (PARTITION BY ticker ORDER BY published_date DESC NULLS LAST, document_url DESC) AS rn
                FROM dedup_docs
            )
            SELECT 
                'DOC_' || ticker || '_' || 
                CASE
                    WHEN lower(title) LIKE '%quản trị%' OR lower(title) LIKE '%quan tri%' THEN 'BCTHQT'
                    WHEN lower(title) LIKE '%thường niên%' OR lower(title) LIKE '%thuong nien%' THEN 'BCTN'
                    WHEN (lower(title) LIKE '%nghị quyết%' OR lower(title) LIKE '%nghi quyet%' OR lower(title) LIKE '%nq%') 
                         AND (lower(title) LIKE '%đhcđ%' OR lower(title) LIKE '%dhcd%' OR lower(title) LIKE '%cổ đông%' OR lower(title) LIKE '%co dong%') THEN 'NQ_DHDCD'
                    WHEN lower(title) LIKE '%nghị quyết%' OR lower(title) LIKE '%nghi quyet%' OR lower(title) LIKE '%nq%' THEN 'NQ_HDQT'
                    WHEN lower(title) LIKE '%điều lệ%' OR lower(title) LIKE '%dieu le%' THEN 'DIEU_LE'
                    WHEN lower(title) LIKE '%giải trình%' OR lower(title) LIKE '%giai trinh%' THEN 'GIAI_TRINH'
                    WHEN lower(title) LIKE '%bản cáo bạch%' OR lower(title) LIKE '%ban cao bach%' THEN 'BCB'
                    WHEN lower(title) LIKE '%bctc%' OR lower(title) LIKE '%tài chính%' OR lower(title) LIKE '%tai chinh%' THEN 'BCTC'
                    ELSE 'OTHER'
                END || '_' || 
                COALESCE(CAST(CASE
                    WHEN TRY_CAST(regexp_extract(title, '(20[0-2]\\d)') AS INTEGER) BETWEEN 2000 AND 2026
                        THEN TRY_CAST(regexp_extract(title, '(20[0-2]\\d)') AS INTEGER)
                    WHEN TRY_CAST(regexp_extract(title, '(199\\d)') AS INTEGER) BETWEEN 1995 AND 1999
                        THEN TRY_CAST(regexp_extract(title, '(199\\d)') AS INTEGER)
                    ELSE NULL
                END AS VARCHAR), 'NA') || '_' ||
                CASE
                    WHEN lower(title) LIKE '%quý 1%' OR lower(title) LIKE '%quy 1%' OR lower(title) LIKE '%q1%' THEN 'Q1'
                    WHEN lower(title) LIKE '%quý 2%' OR lower(title) LIKE '%quy 2%' OR lower(title) LIKE '%q2%' THEN 'Q2'
                    WHEN lower(title) LIKE '%quý 3%' OR lower(title) LIKE '%quy 3%' OR lower(title) LIKE '%q3%' THEN 'Q3'
                    WHEN lower(title) LIKE '%quý 4%' OR lower(title) LIKE '%quy 4%' OR lower(title) LIKE '%q4%' THEN 'Q4'
                    WHEN lower(title) LIKE '%6 tháng%' OR lower(title) LIKE '%6 thang%' OR lower(title) LIKE '%bán niên%' OR lower(title) LIKE '%ban nien%' THEN '6T'
                    WHEN lower(title) LIKE '%9 tháng%' OR lower(title) LIKE '%9 thang%' THEN '9T'
                    ELSE 'FY'
                END || '_' ||
                CAST(rn AS VARCHAR) AS doc_id,
                ticker,
                title,
                'VIETSTOCK' AS source,
                CASE 
                    WHEN lower(title) LIKE '%bctc%' OR lower(title) LIKE '%tài chính%' THEN 'BÁO CÁO TÀI CHÍNH'
                    WHEN lower(title) LIKE '%thường niên%' THEN 'BÁO CÁO THƯỜNG NIÊN'
                    WHEN lower(title) LIKE '%quản trị%' THEN 'QUẢN TRỊ CÔNG TY'
                    WHEN lower(title) LIKE '%nghị quyết%' AND lower(title) LIKE '%đhcđ%' THEN 'ĐẠI HỘI ĐỒNG CỔ ĐÔNG'
                    WHEN lower(title) LIKE '%nghị quyết%' THEN 'HỘI ĐỒNG QUẢN TRỊ'
                    WHEN lower(title) LIKE '%điều lệ%' THEN 'ĐIỀU LỆ & QUY CHẾ'
                    WHEN lower(title) LIKE '%giải trình%' THEN 'GIẢI TRÌNH KINH DOANH'
                    WHEN lower(title) LIKE '%bản cáo bạch%' THEN 'BẢN CÁO BẠCH'
                    ELSE 'CÔNG BỐ THÔNG TIN KHÁC'
                END AS category,
                CASE 
                    WHEN lower(title) LIKE '%bctc%' OR lower(title) LIKE '%thường niên%' OR lower(title) LIKE '%quản trị%' THEN 'DINH_KY'
                    ELSE 'BAT_THUONG'
                END AS info_type,
                CASE
                    WHEN lower(title) LIKE '%quản trị%' OR lower(title) LIKE '%quan tri%' THEN 'BCTHQT'
                    WHEN lower(title) LIKE '%thường niên%' OR lower(title) LIKE '%thuong nien%' THEN 'BCTN'
                    WHEN (lower(title) LIKE '%nghị quyết%' OR lower(title) LIKE '%nghi quyet%' OR lower(title) LIKE '%nq%') 
                         AND (lower(title) LIKE '%đhcđ%' OR lower(title) LIKE '%dhcd%' OR lower(title) LIKE '%cổ đông%' OR lower(title) LIKE '%co dong%') THEN 'NQ_DHDCD'
                    WHEN lower(title) LIKE '%nghị quyết%' OR lower(title) LIKE '%nghi quyet%' OR lower(title) LIKE '%nq%' THEN 'NQ_HDQT'
                    WHEN lower(title) LIKE '%điều lệ%' OR lower(title) LIKE '%dieu le%' THEN 'DIEU_LE'
                    WHEN lower(title) LIKE '%giải trình%' OR lower(title) LIKE '%giai trinh%' THEN 'GIAI_TRINH'
                    WHEN lower(title) LIKE '%bản cáo bạch%' OR lower(title) LIKE '%ban cao bach%' THEN 'BCB'
                    WHEN lower(title) LIKE '%bctc%' OR lower(title) LIKE '%tài chính%' OR lower(title) LIKE '%tai chinh%' THEN 'BCTC'
                    ELSE 'OTHER'
                END AS doc_type,
                CASE
                    WHEN TRY_CAST(regexp_extract(title, '(20[0-2]\\d)') AS INTEGER) BETWEEN 2000 AND 2026
                        THEN TRY_CAST(regexp_extract(title, '(20[0-2]\\d)') AS INTEGER)
                    WHEN TRY_CAST(regexp_extract(title, '(199\\d)') AS INTEGER) BETWEEN 1995 AND 1999
                        THEN TRY_CAST(regexp_extract(title, '(199\\d)') AS INTEGER)
                    ELSE NULL
                END AS fiscal_year,
                CASE
                    WHEN lower(title) LIKE '%quý 1%' OR lower(title) LIKE '%quy 1%' OR lower(title) LIKE '%q1%' THEN 'Q1'
                    WHEN lower(title) LIKE '%quý 2%' OR lower(title) LIKE '%quy 2%' OR lower(title) LIKE '%q2%' THEN 'Q2'
                    WHEN lower(title) LIKE '%quý 3%' OR lower(title) LIKE '%quy 3%' OR lower(title) LIKE '%q3%' THEN 'Q3'
                    WHEN lower(title) LIKE '%quý 4%' OR lower(title) LIKE '%quy 4%' OR lower(title) LIKE '%q4%' THEN 'Q4'
                    WHEN lower(title) LIKE '%6 tháng%' OR lower(title) LIKE '%6 thang%' OR lower(title) LIKE '%bán niên%' OR lower(title) LIKE '%ban nien%' THEN '6T'
                    WHEN lower(title) LIKE '%9 tháng%' OR lower(title) LIKE '%9 thang%' THEN '9T'
                    ELSE 'FY'
                END AS fiscal_period,
                (lower(title) LIKE '%hợp nhất%' OR lower(title) LIKE '%hop nhat%') AS is_consolidated,
                (lower(title) LIKE '%kiểm toán%' OR lower(title) LIKE '%soát xét%') AS is_audited,
                CASE 
                    WHEN lower(document_url) LIKE '%.pdf%' THEN 'PDF'
                    WHEN lower(document_url) LIKE '%.zip%' THEN 'ZIP'
                    WHEN lower(document_url) LIKE '%.doc%' OR lower(document_url) LIKE '%.docx%' THEN 'DOC'
                    WHEN lower(document_url) LIKE '%.xls%' OR lower(document_url) LIKE '%.xlsx%' THEN 'EXCEL'
                    ELSE 'OTHER'
                END AS file_format,
                published_date,
                CAST(published_date AS TIMESTAMP) AS crawled_at,
                rn AS file_info_id,
                document_url,
                CAST(NULL AS VARCHAR) AS payload_path
            FROM numbered
            ORDER BY published_date DESC NULLS LAST;
        """)
        cnt = con.execute("SELECT count(*) FROM raw.raw_documents").fetchone()[0]
        log.info(f"-> raw.raw_documents: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    # 8. raw.raw_financial_reports (CSV files)
    t0 = time.time()
    bctc_files = glob.glob(f"{raw_str}/financial_reports/*.csv")
    if bctc_files:
        con.execute(f"CREATE OR REPLACE TABLE raw.raw_financial_reports AS SELECT * FROM read_csv_auto('{raw_str}/financial_reports/*.csv', union_by_name=True)")
        cnt = con.execute("SELECT count(*) FROM raw.raw_financial_reports").fetchone()[0]
        log.info(f"-> raw.raw_financial_reports: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    # 9. raw.raw_stock_price (CSV từ extractor market_prices)
    t0 = time.time()
    price_csv = glob.glob(f"{raw_str}/market_prices/**/*.csv", recursive=True)
    # Lọc bỏ các file checkpoint ẩn
    price_csv = [f for f in price_csv if not os.path.basename(f).startswith(".")]
    if price_csv:
        con.execute(f"""
            CREATE OR REPLACE TABLE raw.raw_stock_price AS
            SELECT 
                COALESCE(NULLIF(upper(regexp_extract(filename, '([^/\\\\]+)\\.csv$', 1)), ''), 'UNKNOWN') AS ticker,
                COALESCE(
                    TRY_CAST(strftime(TRY_CAST(time AS DATE), '%Y%m%d') AS INTEGER),
                    TRY_CAST(replace(cast(time as varchar)[:10], '-', '') AS INTEGER)
                ) AS date_key,
                open, high, low, close, volume,
                'vnstock' AS source
            FROM read_csv_auto('{raw_str}/market_prices/**/*.csv', union_by_name=True, filename=true)
            WHERE time IS NOT NULL
        """)
        cnt = con.execute("SELECT count(*) FROM raw.raw_stock_price").fetchone()[0]
        log.info(f"-> raw.raw_stock_price: {cnt:,} dòng ({time.time()-t0:.2f}s)")
    else:
        # Fallback: đọc từ Delta Lake Gold nếu chưa có raw CSV
        try:
            from pipeline.lakehouse.catalog import get_lakehouse_con
            lake_con = get_lakehouse_con(in_memory=True)
            cnt_lake = lake_con.execute("SELECT count(*) FROM lakehouse_gold.fact_stock_price").fetchone()[0]
            if cnt_lake > 0:
                df_price = lake_con.execute("SELECT ticker, date_key, open, high, low, close, volume, 'vnstock' AS source FROM lakehouse_gold.fact_stock_price").df()
                con.register("_tmp_sp", df_price)
                con.execute("CREATE OR REPLACE TABLE raw.raw_stock_price AS SELECT * FROM _tmp_sp")
                con.unregister("_tmp_sp")
                lake_con.close()
                log.info(f"-> raw.raw_stock_price: {cnt_lake:,} dòng (từ Delta Lake Gold) ({time.time()-t0:.2f}s)")
        except Exception as ex:
            log.warning(f"Không nạp được raw_stock_price: {ex}")

    # 10. raw.raw_foreign_trading (fireant partitioned CSVs)
    t0 = time.time()
    ft_files = glob.glob(f"{raw_str}/foreign_trading/fireant/**/*.csv", recursive=True)
    if ft_files:
        con.execute(f"CREATE OR REPLACE TABLE raw.raw_foreign_trading AS SELECT * FROM read_csv_auto('{raw_str}/foreign_trading/fireant/**/*.csv', union_by_name=True)")
        cnt = con.execute("SELECT count(*) FROM raw.raw_foreign_trading").fetchone()[0]
        log.info(f"-> raw.raw_foreign_trading: {cnt:,} dòng ({time.time()-t0:.2f}s)")

    # 11. raw.raw_market_index (đọc từ history/*.csv & vndirect/dt=*/*.csv kèm tên file để lấy đúng symbol)
    t0 = time.time()
    idx_hist_files = glob.glob(f"{raw_str}/market_indices/history/*.csv")
    idx_part_files = glob.glob(f"{raw_str}/market_indices/vndirect/**/*.csv", recursive=True)
    if idx_hist_files or idx_part_files:
        parts_sql = []
        if idx_hist_files:
            parts_sql.append(f"""
                SELECT
                    upper(regexp_extract(filename, '([^/\\\\]+)\\.csv$', 1)) AS symbol,
                    TRY_CAST(trade_date AS DATE) AS trade_date,
                    CAST(open AS DOUBLE) AS open,
                    CAST(high AS DOUBLE) AS high,
                    CAST(low AS DOUBLE) AS low,
                    CAST(close AS DOUBLE) AS close,
                    COALESCE(TRY_CAST(volume AS BIGINT), 0) AS volume,
                    COALESCE(TRY_CAST(change_val AS DOUBLE), 0.0) AS change_val,
                    COALESCE(TRY_CAST(change_pct AS DOUBLE), 0.0) AS change_pct,
                    1 AS prio
                FROM read_csv_auto('{raw_str}/market_indices/history/*.csv', union_by_name=True, filename=true)
                WHERE trade_date IS NOT NULL
            """)
        if idx_part_files:
            parts_sql.append(f"""
                SELECT
                    upper(regexp_extract(filename, '([^/\\\\]+)\\.csv$', 1)) AS symbol,
                    COALESCE(TRY_CAST(trade_date_str AS DATE), TRY_CAST(time AS DATE)) AS trade_date,
                    CAST(open AS DOUBLE) AS open,
                    CAST(high AS DOUBLE) AS high,
                    CAST(low AS DOUBLE) AS low,
                    CAST(close AS DOUBLE) AS close,
                    COALESCE(TRY_CAST(volume AS BIGINT), 0) AS volume,
                    COALESCE(TRY_CAST(change_val AS DOUBLE), 0.0) AS change_val,
                    COALESCE(TRY_CAST(change_pct AS DOUBLE), 0.0) AS change_pct,
                    2 AS prio
                FROM read_csv_auto('{raw_str}/market_indices/vndirect/**/*.csv', union_by_name=True, filename=true)
                WHERE COALESCE(TRY_CAST(trade_date_str AS DATE), TRY_CAST(time AS DATE)) IS NOT NULL
            """)
        union_sql = " UNION ALL ".join(parts_sql)
        con.execute(f"""
            CREATE OR REPLACE TABLE raw.raw_market_index AS
            WITH combined AS ({union_sql}),
            ranked AS (
                SELECT
                    symbol,
                    CASE symbol
                        WHEN 'VNINDEX' THEN 'VN-INDEX'
                        WHEN 'VN30' THEN 'VN30-INDEX'
                        WHEN 'HNXINDEX' THEN 'HNX-INDEX'
                        WHEN 'HNX30' THEN 'HNX30-INDEX'
                        WHEN 'UPCOMINDEX' THEN 'UPCOM-INDEX'
                        ELSE symbol || '-INDEX'
                    END AS index_name,
                    trade_date,
                    CAST(strftime(trade_date, '%Y%m%d') AS INTEGER) AS date_key,
                    open, high, low, close, volume, change_val, change_pct,
                    ROW_NUMBER() OVER (PARTITION BY symbol, CAST(strftime(trade_date, '%Y%m%d') AS INTEGER) ORDER BY prio DESC) AS rn
                FROM combined
                WHERE trade_date IS NOT NULL
            )
            SELECT symbol, index_name, trade_date, date_key, open, high, low, close, volume, change_val, change_pct
            FROM ranked
            WHERE rn = 1
            ORDER BY symbol, date_key;
        """)
        cnt = con.execute("SELECT count(*) FROM raw.raw_market_index").fetchone()[0]
        log.info(f"-> raw.raw_market_index: {cnt:,} dòng ({time.time()-t0:.2f}s)")
    else:
        try:
            cnt_idx = con.execute("SELECT count(*) FROM mart.fact_market_index").fetchone()[0]
            if cnt_idx > 0:
                con.execute("CREATE OR REPLACE TABLE raw.raw_market_index AS SELECT * FROM mart.fact_market_index")
                log.info(f"-> raw.raw_market_index: {cnt_idx:,} dòng (từ fact_market_index) ({time.time()-t0:.2f}s)")
        except Exception:
            pass

    # 12. raw.raw_news (Tích hợp tăng dần: Nền tảng từ Delta Gold + Upsert JSON mới từ disk)
    t0 = time.time()
    from pipeline.lakehouse.config import GOLD_PATH
    gold_news_path_posix = (GOLD_PATH / "fact_news").as_posix()

    try:
        if os.path.exists(gold_news_path_posix):
            con.execute("LOAD delta;")
            # Kiểm tra xem Delta Gold đã có cột full_text chưa
            gold_cols = [c[0] for c in con.execute(f"DESCRIBE SELECT * FROM delta_scan('{gold_news_path_posix}') LIMIT 0").fetchall()]
            ft_select = "full_text," if "full_text" in gold_cols else "summary AS full_text,"
            con.execute(f"""
                CREATE OR REPLACE TABLE raw.raw_news AS 
                SELECT 
                    COALESCE(NULLIF(trim(news_id), ''), md5(coalesce(url, raw_file_path, title))) AS news_id,
                    title, summary, {ft_select} url, image_url, 
                    strftime(CAST(published_at AS TIMESTAMP), '%Y-%m-%dT%H:%M:%S') AS published_at, 
                    source, category, author, sentiment, 
                    raw_file_path, 
                    '[]' AS tickers
                FROM delta_scan('{gold_news_path_posix}')
                WHERE title IS NOT NULL AND trim(title) != ''
                  AND (({ft_select.replace(',', '')}) IS NOT NULL AND length(trim({ft_select.replace(',', '')})) >= 80)
            """)
        else:
            con.execute("""
                CREATE TABLE IF NOT EXISTS raw.raw_news (
                    news_id VARCHAR, title VARCHAR, summary VARCHAR, full_text VARCHAR, url VARCHAR, image_url VARCHAR,
                    published_at VARCHAR, source VARCHAR, category VARCHAR, author VARCHAR,
                    sentiment DOUBLE, raw_file_path VARCHAR, tickers VARCHAR
                )
            """)

        # Đọc tăng dần các file JSON mới theo TỪNG nguồn tin (tránh lỗi sort theo chữ cái bỏ sót CafeF/Vietstock)
        recent_files = []
        for src_dir in sorted(glob.glob(f"{raw_str}/news/json/*")):
            if not os.path.isdir(src_dir):
                continue
            dt_dirs = sorted(glob.glob(f"{src_dir}/dt=????-??-??"))[-21:]
            for d in dt_dirs:
                recent_files.extend(glob.glob(f"{d}/*.json"))

        if recent_files:
            import hashlib
            import json
            import pandas as pd
            records = []
            for fpath in recent_files:
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    title_val = (data.get("title") or "").strip()
                    if not title_val:
                        continue
                    ft_val = (data.get("full_text") or data.get("content") or "").strip()
                    # Loại bỏ các bài báo không có full-text (hoặc quá ngắn < 80 ký tự)
                    if not ft_val or len(ft_val) < 80:
                        continue
                    nid_val = (data.get("news_id") or "").strip()
                    if not nid_val:
                        nid_val = hashlib.sha1((data.get("url") or fpath).encode("utf-8")).hexdigest()
                    src_val = (data.get("source") or "").strip() or os.path.basename(os.path.dirname(os.path.dirname(fpath)))
                    records.append({
                        "news_id":       nid_val,
                        "title":         title_val,
                        "summary":       data.get("summary") or ft_val[:500],
                        "full_text":     ft_val,
                        "url":           data.get("url") or "",
                        "image_url":     data.get("image_url") or "",
                        "published_at":  data.get("published_at") or None,
                        "source":        src_val,
                        "category":      data.get("category") or "",
                        "author":        data.get("author") or "",
                        "sentiment":     data.get("sentiment") or None,
                        "raw_file_path": fpath.replace("\\", "/"),
                        "tickers":       json.dumps(data.get("detected_tickers") or [], ensure_ascii=False),
                    })
                except Exception:
                    pass

            if records:
                df_news = pd.DataFrame(records).drop_duplicates(subset=["news_id"], keep="last")
                con.register("_tmp_raw_news_recent", df_news)
                con.execute("DELETE FROM raw.raw_news WHERE news_id IN (SELECT news_id FROM _tmp_raw_news_recent)")
                con.execute("""
                    INSERT INTO raw.raw_news
                    SELECT
                        news_id, title, summary, full_text, url, image_url,
                        CAST(published_at AS VARCHAR) AS published_at,
                        source, category, author,
                        TRY_CAST(sentiment AS DOUBLE) AS sentiment,
                        raw_file_path, tickers
                    FROM _tmp_raw_news_recent
                """)
                con.unregister("_tmp_raw_news_recent")

        cnt = con.execute("SELECT count(*) FROM raw.raw_news").fetchone()[0]
        log.info(f"-> raw.raw_news: {cnt:,} bài ({time.time()-t0:.2f}s)")
    except Exception as e_news:
        log.error(f"Lỗi khi load raw news: {e_news}")

    log.info("=" * 65)
    log.info(" HOÀN THÀNH ĐỔ TOÀN BỘ DỮ LIỆU TẦNG RAW VÀO DUCKDB!")
    log.info("=" * 65)

if __name__ == "__main__":
    load_all_raw_to_db()
