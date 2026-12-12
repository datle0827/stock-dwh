# -*- coding: utf-8 -*-
"""
Orchestrator toàn diện cho tầng Staging trong DuckDB.
Chạy toàn bộ các bước làm sạch & biến đổi dữ liệu từ tầng Raw:
1. stg_company_profile: Điền đầy đủ 100% tên, sàn, vốn, ngành nghề cho 729 công ty.
2. stg_stock_price: Làm sạch 2.53M nến giá, đưa về VNĐ đồng nhất, sửa nến High < Low.
3. stg_documents: Phân loại 223k tài liệu PDF thành BCTC, BCTN, BCTHQT, NQ_HDQT...
4. stg_news & stg_bridge_news_ticker: Chuẩn hóa relative path, lọc sạch liên kết rác mã CEO/GAS.
5. stg_financial_reports: Chuẩn hóa 6.6M chỉ số BCTC quý/năm (BS, IS, CF).
6. stg_foreign_trading: Chuẩn hóa 1.9M phiên giao dịch khối ngoại mua/bán ròng.
7. stg_corporate_events: Chuẩn hóa 30k sự kiện chia cổ tức, ĐHCĐ, phát hành.
8. Macro & Indicators: stg_global_macro, stg_exchange_rate, stg_interest_rate, stg_dividends, stg_market_index.
"""
import os
import sys
import time
import logging

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from pipeline.utils import db
from pipeline.staging.stg_company_profile import transform_company_profile
from pipeline.staging.stg_stock_price import transform_stock_price
from pipeline.staging.stg_documents import transform_documents
from pipeline.staging.stg_news import transform_news
from pipeline.staging.stg_financial_indicators import transform_financial_indicators

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)
log = logging.getLogger("run_staging")

def transform_financial_reports(con):
    db.safe_drop(con, "staging.stg_financial_reports")
    con.execute("""
        CREATE TABLE staging.stg_financial_reports AS
        SELECT DISTINCT
            CAST(ticker AS VARCHAR) AS ticker,
            CAST(report_type AS VARCHAR) AS report_type,
            CAST(item_id AS BIGINT) AS item_id,
            CAST(item_name AS VARCHAR) AS item_name,
            CAST(parent_id AS BIGINT) AS parent_id,
            CAST(level AS INTEGER) AS level,
            CAST(year AS INTEGER) AS year,
            CAST(quarter AS INTEGER) AS quarter,
            CAST(value AS DOUBLE) AS value
        FROM raw.raw_financial_reports
        WHERE ticker IS NOT NULL AND year IS NOT NULL;
    """)

    # Đồng bộ lên mart.fact_financial_reports (BASE TABLE)
    db.safe_drop(con, "mart.fact_financial_reports")
    con.execute("""
        CREATE TABLE mart.fact_financial_reports AS
        SELECT * FROM staging.stg_financial_reports;
    """)

    # Tổng hợp mart.fact_financial_summary từ staging.stg_financial_reports
    # Hỗ trợ đồng thời cả 3 chuẩn BCTC VAS: Doanh nghiệp, Ngân hàng (VCB/BID...), Chứng khoán (SSI/VND...)
    db.safe_drop(con, "mart.fact_financial_summary")
    con.execute("""
        CREATE TABLE mart.fact_financial_summary AS
        WITH base AS (
            SELECT
                ticker,
                year,
                quarter,
                CASE WHEN quarter = 0 THEN 'FY/' || CAST(year AS VARCHAR)
                     ELSE 'Q' || CAST(quarter AS VARCHAR) || '/' || CAST(year AS VARCHAR)
                END AS period,
                COALESCE(
                    MAX(CASE WHEN report_type = 'IncomeStatement' AND item_id = 3 AND lower(item_name) LIKE '%doanh thu thuần%' THEN value END),
                    MAX(CASE WHEN report_type = 'IncomeStatement' AND item_id = 112 AND lower(item_name) LIKE '%doanh thu hoạt động%' THEN value END),
                    MAX(CASE WHEN report_type = 'IncomeStatement' AND item_id = 1 THEN value END),
                    0.0
                ) AS rev_raw,
                COALESCE(
                    MAX(CASE WHEN report_type = 'IncomeStatement' AND item_id IN (19, 13, 11)
                              AND lower(item_name) LIKE '%lợi nhuận%' AND lower(item_name) LIKE '%sau thuế%'
                              AND lower(item_name) NOT LIKE '%không kiểm soát%' AND lower(item_name) NOT LIKE '%cổ đông%'
                              AND lower(item_name) NOT LIKE '%toàn diện%' THEN value END),
                    MAX(CASE WHEN report_type = 'IncomeStatement' AND item_id = 21 THEN value END),
                    0.0
                ) AS np_raw,
                COALESCE(MAX(CASE WHEN report_type = 'BalanceSheet' AND item_id = 101 AND lower(item_name) LIKE '%ngắn hạn%' THEN value END), 0.0) AS ca_raw,
                COALESCE(MAX(CASE WHEN report_type = 'BalanceSheet' AND item_id = 102 AND (lower(item_name) LIKE '%dài hạn%' OR lower(item_name) LIKE '%cố định%') THEN value END), 0.0) AS nca_raw,
                COALESCE(MAX(CASE WHEN report_type = 'BalanceSheet' AND item_id = 2 THEN value END), 0.0) AS ta_raw,
                COALESCE(
                    MAX(CASE WHEN report_type = 'BalanceSheet' AND item_id IN (301, 3) AND lower(item_name) LIKE '%nợ phải trả%' AND lower(item_name) NOT LIKE '%ngắn hạn%' AND lower(item_name) NOT LIKE '%dài hạn%' THEN value END),
                    SUM(CASE WHEN report_type = 'BalanceSheet' AND item_id IN (301, 302, 303, 304, 305, 306, 307)
                              AND lower(item_name) NOT LIKE '%vốn chủ sở hữu%' AND lower(item_name) NOT LIKE '%vốn và các quỹ%'
                              AND lower(item_name) NOT LIKE '%nợ phải trả%' THEN value END),
                    0.0
                ) AS tl_raw,
                COALESCE(
                    MAX(CASE WHEN report_type = 'BalanceSheet' AND item_id IN (302, 4, 401) AND lower(item_name) LIKE '%vốn chủ sở hữu%' THEN value END),
                    MAX(CASE WHEN report_type = 'BalanceSheet' AND item_id = 308 AND lower(item_name) LIKE '%vốn và các quỹ%' THEN value END),
                    0.0
                ) AS eq_raw,
                COALESCE(
                    MAX(CASE WHEN report_type IN ('CashFlowIndirect', 'CashFlowDirect') AND lower(item_name) LIKE '%lưu chuyển tiền thuần từ hoạt động kinh doanh%' AND lower(item_name) NOT LIKE '%trước%' THEN value END),
                    0.0
                ) AS ocf_raw
            FROM staging.stg_financial_reports
            WHERE quarter IS NOT NULL
            GROUP BY ticker, year, quarter
        )
        SELECT
            ticker,
            year,
            quarter,
            period,
            ROUND(rev_raw / 1e9, 2) AS revenue_bvnd,
            ROUND(np_raw / 1e9, 2) AS net_profit_bvnd,
            ROUND(ca_raw / 1e9, 2) AS current_assets_bvnd,
            ROUND(nca_raw / 1e9, 2) AS non_current_assets_bvnd,
            ROUND(ta_raw / 1e9, 2) AS total_assets_bvnd,
            ROUND(CASE WHEN tl_raw = 0 AND ta_raw > 0 AND eq_raw > 0 THEN ta_raw - eq_raw ELSE tl_raw END / 1e9, 2) AS total_liabilities_bvnd,
            ROUND(eq_raw / 1e9, 2) AS equity_bvnd,
            ROUND(ocf_raw / 1e9, 2) AS operating_cash_flow_bvnd
        FROM base
        ORDER BY ticker, year, quarter;
    """)
    return con.execute("SELECT count(*) FROM staging.stg_financial_reports").fetchone()[0]

def transform_foreign_trading(con):
    db.safe_drop(con, "staging.stg_foreign_trading")
    con.execute("""
        CREATE TABLE staging.stg_foreign_trading AS
        WITH ranked AS (
            SELECT
                symbol AS ticker,
                CAST(strftime(TRY_CAST(date AS DATE), '%Y%m%d') AS INTEGER) AS date_key,
                COALESCE(TRY_CAST(buyForeignQuantity AS BIGINT), 0) AS foreign_buy_vol,
                COALESCE(TRY_CAST(buyForeignValue AS DOUBLE), 0.0) AS foreign_buy_val,
                COALESCE(TRY_CAST(sellForeignQuantity AS BIGINT), 0) AS foreign_sell_vol,
                COALESCE(TRY_CAST(sellForeignValue AS DOUBLE), 0.0) AS foreign_sell_val,
                COALESCE(TRY_CAST((buyForeignQuantity - sellForeignQuantity) AS BIGINT), 0) AS net_vol,
                COALESCE(TRY_CAST((buyForeignValue - sellForeignValue) AS DOUBLE), 0.0) AS net_val,
                COALESCE(TRY_CAST(currentForeignRoom AS BIGINT), 0) AS room_left,
                CAST(0.0 AS DOUBLE) AS ownership_pct,
                ROW_NUMBER() OVER (
                    PARTITION BY symbol, CAST(strftime(TRY_CAST(date AS DATE), '%Y%m%d') AS INTEGER)
                    ORDER BY (COALESCE(TRY_CAST(buyForeignQuantity AS BIGINT), 0) + COALESCE(TRY_CAST(sellForeignQuantity AS BIGINT), 0)) DESC,
                             ABS(COALESCE(TRY_CAST(buyForeignValue AS DOUBLE), 0.0)) DESC
                ) AS rn
            FROM raw.raw_foreign_trading
            WHERE symbol IS NOT NULL AND TRY_CAST(date AS DATE) IS NOT NULL
        )
        SELECT
            ticker, date_key, foreign_buy_vol, foreign_buy_val,
            foreign_sell_vol, foreign_sell_val, net_vol, net_val,
            room_left, ownership_pct
        FROM ranked
        WHERE rn = 1;
    """)

    db.safe_drop(con, "mart.fact_foreign_trading")
    con.execute("""
        CREATE TABLE mart.fact_foreign_trading AS
        SELECT * FROM staging.stg_foreign_trading;
    """)
    return con.execute("SELECT count(*) FROM staging.stg_foreign_trading").fetchone()[0]

def transform_corporate_events(con):
    db.safe_drop(con, "staging.stg_corporate_events")
    con.execute("""
        CREATE TABLE staging.stg_corporate_events AS
        WITH cleaned AS (
            SELECT
                code AS ticker,
                CAST(CASE
                    WHEN year(TRY_CAST(effectiveDate AS DATE)) > 2026 THEN COALESCE(TRY_CAST(disclosureDate AS DATE), TRY_CAST(effectiveDate AS DATE))
                    ELSE COALESCE(TRY_CAST(effectiveDate AS DATE), TRY_CAST(disclosureDate AS DATE))
                END AS DATE) AS event_date,
                COALESCE(typeDesc, type, 'Khác') AS event_type,
                COALESCE(NULLIF(TRIM(note), ''), NULLIF(TRIM(typeDesc), ''), 'Thông tin sự kiện') AS event_desc,
                COALESCE(TRY_CAST(dividend AS DOUBLE), 0.0) AS dividend,
                COALESCE(TRY_CAST(ratio AS DOUBLE), 0.0) AS ratio,
                'VNDirect' AS source
            FROM raw.raw_corporate_events
            WHERE code IS NOT NULL
              AND COALESCE(locale, 'VN') = 'VN'
              AND (effectiveDate IS NOT NULL OR disclosureDate IS NOT NULL)
        ),
        ranked AS (
            SELECT *,
                ROW_NUMBER() OVER (
                    PARTITION BY ticker, event_date, event_type, event_desc
                    ORDER BY dividend DESC, ratio DESC
                ) AS rn
            FROM cleaned
            WHERE event_date IS NOT NULL
        )
        SELECT ticker, event_date, event_type, event_desc, dividend, ratio, source
        FROM ranked
        WHERE rn = 1;
    """)

    db.safe_drop(con, "mart.fact_corporate_events")
    con.execute("""
        CREATE TABLE mart.fact_corporate_events AS
        SELECT * FROM staging.stg_corporate_events;
    """)
    return con.execute("SELECT count(*) FROM staging.stg_corporate_events").fetchone()[0]

def transform_macro_and_market(con):
    # Global Macro
    db.safe_drop(con, "staging.stg_global_macro")
    con.execute("""
        CREATE TABLE staging.stg_global_macro AS
        WITH ranked AS (
            SELECT
                CAST(strftime(TRY_CAST("Date" AS DATE), '%Y%m%d') AS INTEGER) AS date_key,
                TRY_CAST("Date" AS DATE) AS full_date,
                symbol,
                indicator_name,
                CAST(close_price AS DOUBLE) AS close_price,
                ROW_NUMBER() OVER (
                    PARTITION BY CAST(strftime(TRY_CAST("Date" AS DATE), '%Y%m%d') AS INTEGER), symbol
                    ORDER BY close_price DESC NULLS LAST
                ) AS rn
            FROM raw.raw_global_macro
            WHERE symbol IS NOT NULL AND TRY_CAST("Date" AS DATE) IS NOT NULL
        )
        SELECT date_key, full_date, symbol, indicator_name, close_price
        FROM ranked
        WHERE rn = 1;
    """)
    db.safe_drop(con, "mart.fact_global_macro")
    con.execute("CREATE TABLE mart.fact_global_macro AS SELECT * FROM staging.stg_global_macro;")

    # Exchange Rate (khử trùng lặp theo khóa (date_key, currency, source), giữ bản cập nhật cuối ngày)
    db.safe_drop(con, "staging.stg_exchange_rate")
    con.execute("""
        CREATE TABLE staging.stg_exchange_rate AS
        WITH cleaned AS (
            SELECT
                COALESCE(
                    TRY_CAST(strftime(TRY_CAST(date_time AS DATE), '%Y%m%d') AS INTEGER),
                    TRY_CAST(strftime(TRY_CAST(dt AS DATE), '%Y%m%d') AS INTEGER)
                ) AS date_key,
                currency_code AS currency,
                TRY_CAST(REPLACE(CAST(buy AS VARCHAR), ',', '') AS DOUBLE) AS buy,
                TRY_CAST(REPLACE(CAST(transfer AS VARCHAR), ',', '') AS DOUBLE) AS transfer,
                TRY_CAST(REPLACE(CAST(sell AS VARCHAR), ',', '') AS DOUBLE) AS sell,
                'Vietcombank' AS source,
                TRY_CAST(date_time AS TIMESTAMP) AS ts_order
            FROM raw.raw_exchange_rate
            WHERE currency_code IS NOT NULL AND (date_time IS NOT NULL OR dt IS NOT NULL)
        ),
        ranked AS (
            SELECT *,
                ROW_NUMBER() OVER (
                    PARTITION BY date_key, currency, source
                    ORDER BY ts_order DESC NULLS LAST, sell DESC NULLS LAST
                ) AS rn
            FROM cleaned
            WHERE date_key IS NOT NULL
        )
        SELECT date_key, currency, buy, transfer, sell, source
        FROM ranked
        WHERE rn = 1;
    """)
    db.safe_drop(con, "mart.fact_exchange_rate")
    con.execute("""
        CREATE TABLE mart.fact_exchange_rate AS 
        SELECT * FROM staging.stg_exchange_rate
        WHERE date_key IS NOT NULL
        ORDER BY date_key DESC, currency;
    """)

    # Interest Rate
    db.safe_drop(con, "staging.stg_interest_rate")
    con.execute("""
        CREATE TABLE staging.stg_interest_rate AS
        SELECT DISTINCT
            CAST(date_key AS INTEGER) AS date_key,
            bank,
            term,
            CAST(rate_pct AS DOUBLE) AS rate_pct
        FROM raw.raw_interest_rate
        WHERE bank IS NOT NULL AND date_key IS NOT NULL;
    """)
    db.safe_drop(con, "mart.fact_interest_rate")
    con.execute("CREATE TABLE mart.fact_interest_rate AS SELECT * FROM staging.stg_interest_rate;")

    # Dividends
    db.safe_drop(con, "staging.stg_dividends")
    con.execute("""
        CREATE TABLE staging.stg_dividends AS
        SELECT DISTINCT
            ticker,
            CAST(year AS INTEGER) AS year,
            CAST(cash_dividend AS DOUBLE) AS cash_dividend,
            CAST(stock_dividend AS DOUBLE) AS stock_dividend,
            CAST(total_assets AS DOUBLE) AS total_assets,
            CAST(equity AS DOUBLE) AS equity
        FROM raw.raw_dividends
        WHERE ticker IS NOT NULL AND year IS NOT NULL;
    """)
    db.safe_drop(con, "mart.fact_dividends")
    con.execute("CREATE TABLE mart.fact_dividends AS SELECT * FROM staging.stg_dividends;")

    # Market Index: đọc trực tiếp từ raw.raw_market_index (giữ lại lịch sử UPCOMINDEX cũ từ Gold nếu có)
    from pipeline.lakehouse.config import GOLD_PATH
    gold_idx_path = (GOLD_PATH / "fact_market_index").as_posix()
    has_upcom_sql = ""
    try:
        if os.path.exists(gold_idx_path):
            con.execute("LOAD delta;")
            upcom_cnt = con.execute(f"SELECT count(*) FROM delta_scan('{gold_idx_path}') WHERE symbol = 'UPCOMINDEX'").fetchone()[0]
            if upcom_cnt > 0:
                has_upcom_sql = f"""
                    UNION ALL
                    SELECT symbol, index_name, trade_date, date_key, open, high, low, close, volume, change_val, change_pct
                    FROM delta_scan('{gold_idx_path}')
                    WHERE symbol = 'UPCOMINDEX'
                """
    except Exception:
        pass

    db.safe_drop(con, "staging.stg_market_index")
    con.execute(f"""
        CREATE TABLE staging.stg_market_index AS
        WITH merged AS (
            SELECT
                symbol, index_name, trade_date, date_key,
                open,
                GREATEST(open, high, low, close) AS high,
                LEAST(open, high, low, close) AS low,
                close, volume, change_val, change_pct
            FROM raw.raw_market_index
            WHERE symbol IS NOT NULL AND date_key IS NOT NULL
            {has_upcom_sql}
        ),
        deduped AS (
            SELECT *, ROW_NUMBER() OVER (PARTITION BY symbol, date_key ORDER BY trade_date DESC) AS rn
            FROM merged
        )
        SELECT symbol, index_name, trade_date, date_key, open, high, low, close, volume, change_val, change_pct
        FROM deduped
        WHERE rn = 1
        ORDER BY symbol, date_key;
    """)
    db.safe_drop(con, "mart.fact_market_index")
    con.execute("CREATE TABLE mart.fact_market_index AS SELECT * FROM staging.stg_market_index;")

def run_all_staging():
    t0 = time.time()
    log.info("=" * 65)
    log.info(" BẮT ĐẦU CHẠY TOÀN BỘ PIPELINE TẦNG STAGING TRONG DUCKDB")
    log.info("=" * 65)

    con = db.connect()

    # 0. Khởi tạo schema và nạp dữ liệu thô từ data/raw vào schema raw
    db.init_schema(con)
    try:
        from pipeline.staging.load_raw_to_db import load_all_raw_to_db
        load_all_raw_to_db(con)
    except Exception as e:
        log.warning(f"Lưu ý nạp raw data: {e}")

    # 1. Company Profile
    log.info("\n>>> BƯỚC 1: XỬ LÝ HỒ SƠ DOANH NGHIỆP (stg_company)")
    n_comp = transform_company_profile(con)

    # 2. Stock Prices
    log.info("\n>>> BƯỚC 2: XỬ LÝ NẾN GIÁ CỔ PHIẾU (stg_stock_price)")
    n_price = transform_stock_price(con)

    # 3. Documents
    log.info("\n>>> BƯỚC 3: XỬ LÝ TÀI LIỆU PDF & BÁO CÁO (stg_documents)")
    n_doc = transform_documents(con)

    # 4. News & Bridge
    log.info("\n>>> BƯỚC 4: XỬ LÝ TIN TỨC & LỌC NHIỄU TICKER (stg_news)")
    n_news, n_bridge = transform_news(con)

    # 5. Financial Reports
    log.info("\n>>> BƯỚC 5: XỬ LÝ BÁO CÁO TÀI CHÍNH (stg_financial_reports)")
    n_bctc = transform_financial_reports(con)

    # 6. Foreign Trading
    log.info("\n>>> BƯỚC 6: XỬ LÝ GIAO DỊCH KHỐI NGOẠI (stg_foreign_trading)")
    n_ft = transform_foreign_trading(con)

    # 7. Corporate Events
    log.info("\n>>> BƯỚC 7: XỬ LÝ SỰ KIỆN DOANH NGHIỆP (stg_corporate_events)")
    n_ev = transform_corporate_events(con)

    # 8. Macro & Indicators
    log.info("\n>>> BƯỚC 8: XỬ LÝ DỮ LIỆU VĨ MÔ & CHỈ SỐ THỊ TRƯỜNG")
    transform_macro_and_market(con)

    # 9. Unified Financial Indicators & Valuation
    log.info("\n>>> BƯỚC 9: HỢP NHẤT TOÀN DIỆN CHỈ SỐ TÀI CHÍNH & ĐỊNH GIÁ (dim_financial_indicators)")
    n_fi = transform_financial_indicators(con)

    # 10. Đảm bảo mart.dim_date & mart.dim_source là BASE TABLE chuẩn và dọn view lỗi thời
    try:
        from pipeline.lakehouse.config import GOLD_PATH
        # Chuẩn hóa dim_date phủ từ 2000-01-01 đến 2036-12-31 (13,515 ngày) đồng nhất 100% với Power BI Serving
        db.safe_drop(con, "mart.dim_date")
        con.execute("""
            CREATE TABLE mart.dim_date AS
            WITH dates AS (
                SELECT unnest(generate_series(DATE '2000-01-01', DATE '2036-12-31', INTERVAL 1 DAY))::DATE AS d
            )
            SELECT
                CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key,
                d::TIMESTAMP AS full_date,
                year(d)::SMALLINT AS year,
                quarter(d)::SMALLINT AS quarter,
                month(d)::SMALLINT AS month,
                day(d)::SMALLINT AS day,
                dayofweek(d)::SMALLINT AS day_of_week,
                (dayofweek(d) IN (0, 6)) AS is_weekend
            FROM dates
            ORDER BY date_key;
        """)

        # Chuẩn hóa dim_source từ Delta Gold nếu có
        tbl_type = con.execute(
            "SELECT table_type FROM information_schema.tables WHERE table_schema='mart' AND table_name='dim_source'",
        ).fetchone()
        if not tbl_type or tbl_type[0] == "VIEW":
            g_path = (GOLD_PATH / "dim_source").as_posix()
            if os.path.exists(g_path):
                con.execute("LOAD delta;")
                con.execute(f"CREATE OR REPLACE TEMP TABLE _tmp_dim_source AS SELECT * FROM delta_scan('{g_path}');")
                db.safe_drop(con, "mart.dim_source")
                con.execute("CREATE TABLE mart.dim_source AS SELECT * FROM _tmp_dim_source;")
                con.execute("DROP TABLE IF EXISTS _tmp_dim_source;")
        for stale_v in ("lakehouse_gold.dim_fundamentals", "lakehouse_silver.stg_company_profile"):
            try:
                con.execute(f"DROP VIEW IF EXISTS {stale_v};")
            except Exception:
                pass
    except Exception as e_dim:
        log.warning(f"Lưu ý chuẩn hóa dim_date/dim_source: {e_dim}")

    con.close()

    elapsed = time.time() - t0
    log.info("\n" + "=" * 65)
    log.info(f" TẤT CẢ CÁC BẢNG STAGING ĐÃ ĐƯỢC XỬ LÝ HOÀN TẤT TRONG {elapsed:.2f}s")
    log.info("=" * 65)
    log.info(f"  * staging.stg_company             : {n_comp:,} công ty")
    log.info(f"  * staging.stg_stock_price         : {n_price:,} nến giá chuẩn")
    log.info(f"  * staging.stg_documents           : {n_doc:,} tài liệu phân loại")
    log.info(f"  * staging.stg_news                : {n_news:,} bài báo chuẩn hóa")
    log.info(f"  * staging.stg_bridge_news_ticker  : {n_bridge:,} liên kết mã sạch")
    log.info(f"  * staging.stg_financial_reports   : {n_bctc:,} chỉ mục tài chính")
    log.info(f"  * staging.stg_foreign_trading     : {n_ft:,} phiên khối ngoại")
    log.info(f"  * staging.stg_corporate_events    : {n_ev:,} sự kiện doanh nghiệp")
    log.info(f"  * staging.stg_financial_indicators: {n_fi:,} chỉ số tài chính hợp nhất")
    log.info("=" * 65)

    # Sync Bronze (data/raw/) lên MinIO sau khi toàn bộ dữ liệu thô đã được nạp
    # (Incremental: chỉ upload file chưa tồn tại trên MinIO, không xóa file cũ)
    try:
        from scripts.sync_lakehouse_to_minio import sync_bronze
        log.info("\n--- ĐỒNG BỘ TẦNG BRONZE LÊN MINIO S3 (Incremental) ---")
        sync_bronze()
    except Exception as e:
        log.info(f"Bỏ qua sync Bronze (MinIO offline hoặc chưa bật Docker): {e}")

if __name__ == "__main__":
    run_all_staging()
