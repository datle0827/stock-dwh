# -*- coding: utf-8 -*-
"""
Staging Transformation: Dữ liệu giá cổ phiếu (Stock Price).
Làm sạch 2.52M dòng nến giá:
- Lọc bỏ nến giá <= 0, volume < 0.
- Chuẩn hóa thang đo về VNĐ đồng nhất.
- Đảm bảo tính toàn vẹn toán học OHLC: High >= Max(Open, Close), Low <= Min(Open, Close).
- Khử trùng lặp theo (ticker, date_key).
"""
import logging
from pipeline.utils import db

log = logging.getLogger(__name__)

def transform_stock_price(con=None):
    if con is None:
        con = db.connect()

    con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    log.info("Bắt đầu xử lý Staging Stock Price...")

    db.safe_drop(con, "staging.stg_stock_price")

    src_tbl = "raw.raw_stock_price"
    try:
        con.execute(f"SELECT 1 FROM {src_tbl} LIMIT 1")
    except Exception:
        src_tbl = "mart.fact_stock_price"

    con.execute(f"""
        CREATE TABLE staging.stg_stock_price AS
        WITH raw_filtered AS (
            SELECT 
                ticker,
                date_key,
                CASE WHEN open < 1000.0 THEN open * 1000.0 ELSE open END AS open_raw,
                CASE WHEN high < 1000.0 THEN high * 1000.0 ELSE high END AS high_raw,
                CASE WHEN low < 1000.0 THEN low * 1000.0 ELSE low END AS low_raw,
                CASE WHEN close < 1000.0 THEN close * 1000.0 ELSE close END AS close_raw,
                volume,
                source,
                ROW_NUMBER() OVER (PARTITION BY ticker, date_key ORDER BY source DESC) as rn
            FROM {src_tbl}
            WHERE open > 0 AND close > 0 AND high > 0 AND low > 0 AND volume >= 0
        ),
        deduped AS (
            SELECT * EXCLUDE (rn)
            FROM raw_filtered
            WHERE rn = 1
        )
        SELECT 
            ticker,
            date_key,
            ROUND(open_raw, 2) AS open,
            ROUND(GREATEST(high_raw, open_raw, close_raw), 2) AS high,
            ROUND(LEAST(low_raw, open_raw, close_raw), 2) AS low,
            ROUND(close_raw, 2) AS close,
            volume,
            source
        FROM deduped
        ORDER BY ticker, date_key;
    """)

    count_stg = con.execute("SELECT count(*) FROM staging.stg_stock_price").fetchone()[0]
    log.info(f"Đã tạo staging.stg_stock_price với {count_stg:,} bản ghi sạch 100%.")

    # Cập nhật mart.fact_stock_price
    db.safe_drop(con, "mart.fact_stock_price")
    con.execute("""
        CREATE TABLE mart.fact_stock_price AS
        SELECT 
            ticker,
            date_key,
            open,
            high,
            low,
            close,
            volume,
            source,
            CURRENT_TIMESTAMP AS loaded_at
        FROM staging.stg_stock_price;
    """)

    log.info("Đã đồng bộ lại mart.fact_stock_price với dữ liệu chuẩn hóa.")
    return count_stg

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    transform_stock_price()
