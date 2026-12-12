# -*- coding: utf-8 -*-
"""
Staging Transformation: Tin tức (News) & Liên kết mã cổ phiếu (Bridge News Ticker).
Chuẩn hóa metadata phi cấu trúc với đầy đủ các trường domain nghiệp vụ:
- news_id, title (làm sạch HTML entities, khoảng trắng)
- author: Tác giả / Phóng viên hoặc Ban Biên Tập nguồn tin
- source: Chuẩn hóa tên nguồn tin (CafeF, Vietstock, VnExpress)
- category: Chuyên mục domain (CHỨNG KHOÁN, DOANH NGHIỆP, THỊ TRƯỜNG, KINH DOANH...)
- info_type: Phân loại nghiệp vụ (TIN_DOANH_NGHIEP, TIN_THI_TRUONG, TIN_VI_MO, TIN_CO_TUC, TIN_QUAN_TRI, TIN_CHUNG)
- published_at: Thời điểm đăng bài
- crawled_at: Thời điểm cào dữ liệu (từ partition dt=YYYY-MM-DD hoặc thời gian thu thập)
- summary: Tóm tắt sạch, loại bỏ hoàn toàn các thẻ HTML tag <a>, <img>...
- url, image_url, sentiment
- payload_path & raw_file_path: Đường dẫn trỏ tới file JSON/HTML payload trên disk
- Khử nhiễu Entity Tagging (False Positives) trong bridge_news_ticker cho các mã: CEO, GAS, OIL, POM, V.
"""
import re
import logging
import pandas as pd
from pipeline.utils import db

log = logging.getLogger(__name__)

# Bộ lọc ngữ cảnh cho các mã dễ bị nhận diện sai (False Positives)
SENSITIVE_TICKERS = {
    'CEO': ['c.e.o', 'tập đoàn ceo', 'tap doan ceo', 'cổ phiếu ceo', 'co phieu ceo', 
            'mã ceo', 'ma ceo', 'mã ck ceo', 'ceo group', 'bất động sản ceo', 'bds ceo'],
    'GAS': ['cổ phiếu gas', 'co phieu gas', 'mã gas', 'ma gas', 'pv gas', 'pvgas', 
            'tổng công ty khí việt nam', 'tong cong ty khi viet nam'],
    'OIL': ['cổ phiếu oil', 'co phieu oil', 'mã oil', 'ma oil', 'pvoil', 'pv oil', 
            'tổng công ty dầu việt nam', 'tong cong ty dau viet nam'],
    'POM': ['cổ phiếu pom', 'co phieu pom', 'mã pom', 'ma pom', 'thép pomina', 'thep pomina', 'pomina'],
    'HCM': ['chứng khoán hcm', 'chứng khoán thành phố hồ chí minh', 'hsc', 'cổ phiếu hcm', 'mã hcm', 'chứng khoán tp.hcm'],
    'V':   ['cổ phiếu v', 'mã v'],
}

def transform_news(con=None):
    if con is None:
        con = db.connect()

    con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    log.info("Bắt đầu xử lý Staging News (Chuẩn hóa Domain Metadata & Payload)...")

    # Đảm bảo mart.bridge_news_ticker trỏ trực tiếp vào Delta Lake Gold (nếu đã có)
    # Chú ý: mart.fact_news KHÔNG trỏ từ Delta nữa — dùng raw.raw_news làm nguồn chính
    from pipeline.lakehouse.config import GOLD_PATH
    gold_bridge_path = (GOLD_PATH / "bridge_news_ticker").as_posix()
    gold_news_path = (GOLD_PATH / "fact_news").as_posix()
    try:
        con.execute("LOAD delta;")
        con.execute(f"CREATE OR REPLACE VIEW mart.bridge_news_ticker AS SELECT * FROM delta_scan('{gold_bridge_path}');")
    except Exception:
        pass

    # Kiểm tra xem raw.raw_news đã có chưa (được nạp bởi load_raw_to_db.py)
    try:
        raw_news_cnt = con.execute("SELECT count(*) FROM raw.raw_news").fetchone()[0]
    except Exception:
        raw_news_cnt = 0

    if raw_news_cnt == 0:
        log.warning("raw.raw_news rỗng hoặc chưa được nạp. Thử fallback từ Delta Lake Gold fact_news...")
        try:
            con.execute("LOAD delta;")
            con.execute(f"CREATE OR REPLACE VIEW _fallback_fact_news AS SELECT * FROM delta_scan('{gold_news_path}');")
            raw_news_cnt = con.execute("SELECT count(*) FROM _fallback_fact_news").fetchone()[0]
            news_source_table = "_fallback_fact_news"
        except Exception as e:
            log.error(f"Không thể đọc fact_news từ Delta Lake: {e}")
            news_source_table = None
    else:
        log.info(f"Đọc news từ raw.raw_news: {raw_news_cnt:,} bài")
        news_source_table = "raw.raw_news"

    if news_source_table is None:
        log.error("Không có nguồn dữ liệu news. Bỏ qua staging news.")
        db.safe_drop(con, "staging.stg_news")
        con.execute("CREATE TABLE staging.stg_news (news_id VARCHAR, title VARCHAR, author VARCHAR, source VARCHAR, category VARCHAR, info_type VARCHAR, published_at TIMESTAMP, crawled_at TIMESTAMP, summary VARCHAR, full_text VARCHAR, url VARCHAR, image_url VARCHAR, sentiment DOUBLE, payload_path VARCHAR, raw_file_path VARCHAR)")
        db.safe_drop(con, "mart.fact_news")
        con.execute("CREATE TABLE mart.fact_news AS SELECT * FROM staging.stg_news")
        return 0, 0

    # 1. Biến đổi và tạo bảng staging.stg_news trực tiếp bằng DuckDB SQL
    db.safe_drop(con, "staging.stg_news")
    con.execute(rf"""
        CREATE TABLE staging.stg_news AS
        WITH cleaned AS (
            SELECT 
                COALESCE(NULLIF(trim(news_id), ''), md5(coalesce(url, raw_file_path, title))) AS news_id,
                trim(regexp_replace(replace(replace(replace(replace(title, '&nbsp;', ' '), '&#160;', ' '), '&quot;', '"'), '&amp;', '&'), '\s+', ' ', 'g')) AS clean_title,
                CASE
                    WHEN lower(coalesce(source, '')) LIKE '%cafef%' OR lower(coalesce(raw_file_path, '')) LIKE '%cafef%' THEN 'Ban Biên Tập CafeF'
                    WHEN lower(coalesce(source, '')) LIKE '%vietstock%' OR lower(coalesce(raw_file_path, '')) LIKE '%vietstock%' THEN 'Ban Biên Tập Vietstock'
                    WHEN lower(coalesce(source, '')) LIKE '%vnexpress%' OR lower(coalesce(raw_file_path, '')) LIKE '%vnexpress%' THEN 'Ban Biên Tập VnExpress'
                    ELSE 'Ban Biên Tập'
                END AS author,
                CASE
                    WHEN lower(coalesce(source, '')) LIKE '%cafef%' OR lower(coalesce(raw_file_path, '')) LIKE '%cafef%' THEN 'CafeF'
                    WHEN lower(coalesce(source, '')) LIKE '%vietstock%' OR lower(coalesce(raw_file_path, '')) LIKE '%vietstock%' THEN 'Vietstock'
                    WHEN lower(coalesce(source, '')) LIKE '%vnexpress%' OR lower(coalesce(raw_file_path, '')) LIKE '%vnexpress%' THEN 'VnExpress'
                    ELSE COALESCE(NULLIF(trim(source), ''), 'CafeF')
                END AS clean_source,
                COALESCE(
                    NULLIF(trim(category), ''),
                    CASE 
                        WHEN lower(coalesce(source, '')) LIKE '%cafef%' OR lower(coalesce(raw_file_path, '')) LIKE '%cafef%' THEN 'CHỨNG KHOÁN'
                        WHEN lower(coalesce(source, '')) LIKE '%vietstock%' OR lower(coalesce(raw_file_path, '')) LIKE '%vietstock%' THEN 'CHỨNG KHOÁN'
                        ELSE 'KINH DOANH'
                    END
                ) AS clean_category,
                CASE
                    WHEN regexp_matches(lower(title || ' ' || coalesce(summary, '')), 'cổ tức|chia thưởng|tạm ứng|trả cổ tức|chia cổ tức|quyền mua') THEN 'TIN_CO_TUC'
                    WHEN regexp_matches(lower(title || ' ' || coalesce(summary, '')), 'lãi suất|lạm phát|ngân hàng nhà nước|gdp|fed|tỷ giá|cpi|chính sách tiền tệ|vĩ mô') THEN 'TIN_VI_MO'
                    WHEN regexp_matches(lower(title || ' ' || coalesce(summary, '')), 'thị trường|vn-index|vnindex|khối ngoại|tự doanh|thanh khoản|phiên giao dịch|sắc xanh|sắc đỏ|chốt phiên|rung lắc|tỷ usd') THEN 'TIN_THI_TRUONG'
                    WHEN regexp_matches(lower(title || ' ' || coalesce(summary, '')), 'đại hội|đhcđ|hđqt|chủ tịch|tổng giám đốc|bổ nhiệm|từ nhiệm|bầu cử|thành viên hđqt') THEN 'TIN_QUAN_TRI'
                    WHEN regexp_matches(lower(title || ' ' || coalesce(summary, '')), 'kết quả kinh doanh|lợi nhuận|doanh thu|bctc|báo cáo tài chính|thâu tóm|mua lại|dự án|khởi công|ký kết|hợp đồng') THEN 'TIN_DOANH_NGHIEP'
                    WHEN lower(coalesce(category, '')) LIKE '%doanh nghiệp%' OR lower(coalesce(category, '')) LIKE '%doanh nghiep%' THEN 'TIN_DOANH_NGHIEP'
                    ELSE 'TIN_CHUNG'
                END AS info_type,
                COALESCE(
                    TRY_CAST(left(replace(trim(CAST(published_at AS VARCHAR)), 'T', ' '), 19) AS TIMESTAMP),
                    CASE 
                        WHEN regexp_matches(raw_file_path, 'dt=\d{{4}}-\d{{2}}-\d{{2}}') 
                            THEN CAST(regexp_extract(raw_file_path, 'dt=(\d{{4}}-\d{{2}}-\d{{2}})', 1) || ' 00:00:00' AS TIMESTAMP)
                        ELSE NULL
                    END,
                    CAST(CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Ho_Chi_Minh' AS TIMESTAMP)
                ) AS published_at,
                COALESCE(
                    CASE 
                        WHEN regexp_matches(raw_file_path, 'dt=\d{{4}}-\d{{2}}-\d{{2}}') 
                            THEN CAST(regexp_extract(raw_file_path, 'dt=(\d{{4}}-\d{{2}}-\d{{2}})', 1) || ' 00:00:00' AS TIMESTAMP)
                        ELSE TRY_CAST(left(replace(trim(CAST(published_at AS VARCHAR)), 'T', ' '), 19) AS TIMESTAMP)
                    END,
                    CAST(CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Ho_Chi_Minh' AS TIMESTAMP)
                ) AS crawled_at,
                trim(regexp_replace(regexp_replace(replace(replace(replace(replace(coalesce(summary, ''), '&nbsp;', ' '), '&#160;', ' '), '&quot;', '"'), '&amp;', '&'), '<[^>]+>', '', 'g'), '\s+', ' ', 'g')) AS clean_summary,
                trim(regexp_replace(replace(replace(replace(replace(coalesce(full_text, ''), '&nbsp;', ' '), '&#160;', ' '), '&quot;', '"'), '&amp;', '&'), '\s+', ' ', 'g')) AS clean_full_text,
                url,
                image_url,
                TRY_CAST(sentiment AS DOUBLE) AS sentiment,
                CASE
                    WHEN raw_file_path IS NULL THEN NULL
                    WHEN contains(replace(raw_file_path, chr(92), '/'), 'data/raw/news/') 
                        THEN 'data/raw/news/' || split_part(replace(raw_file_path, chr(92), '/'), 'data/raw/news/', 2)
                    ELSE replace(raw_file_path, chr(92), '/')
                END AS norm_path
            FROM {news_source_table}
        )
        SELECT 
            news_id,
            clean_title AS title,
            author,
            clean_source AS source,
            clean_category AS category,
            info_type,
            published_at,
            crawled_at,
            clean_summary AS summary,
            clean_full_text AS full_text,
            url,
            image_url,
            sentiment,
            norm_path AS payload_path,
            norm_path AS raw_file_path
        FROM cleaned
        WHERE clean_full_text IS NOT NULL AND length(trim(clean_full_text)) >= 80;
    """)

    db.safe_drop(con, "mart.fact_news")
    con.execute("""
        CREATE TABLE mart.fact_news AS
        SELECT * FROM staging.stg_news;
    """)
    n_news = con.execute("SELECT count(*) FROM mart.fact_news").fetchone()[0]
    log.info(f"Hoàn thành Staging fact_news: {n_news:,} bài báo đã được chuẩn hóa domain metadata.")

    # 2. Xử lý bridge_news_ticker (Khử nhiễu Entity Tagging, giữ nguyên relevance_score)
    log.info("Bắt đầu khử nhiễu mã cổ phiếu trong bridge_news_ticker...")

    # Đọc bridge lịch sử từ Delta Gold (nếu có), sau đó LUÔN hợp nhất thêm detected_tickers từ raw.raw_news
    bridge_rows = []
    try:
        bridge_rows = con.execute("""
            SELECT b.news_id, b.ticker, n.title, n.summary,
                   COALESCE(b.relevance_score, 1.0) AS relevance_score
            FROM mart.bridge_news_ticker b
            JOIN staging.stg_news n ON b.news_id = n.news_id
        """).fetchall()
    except Exception:
        pass

    # Luôn đọc thêm các bài mới/vừa nạp có detected_tickers trong raw.raw_news để không bị đứng dữ liệu bridge
    if news_source_table == "raw.raw_news":
        import json as _json
        raw_rows = con.execute("""
            SELECT r.news_id, r.tickers, COALESCE(n.title, r.title, ''), COALESCE(n.summary, r.summary, '')
            FROM raw.raw_news r
            LEFT JOIN staging.stg_news n ON r.news_id = n.news_id
            WHERE r.tickers IS NOT NULL AND trim(r.tickers) != '' AND trim(r.tickers) != '[]'
        """).fetchall()
        added_raw_links = 0
        for nid, tickers_json, title_ctx, summary_ctx in raw_rows:
            try:
                tickers_list = _json.loads(tickers_json)
                if not isinstance(tickers_list, list):
                    continue
                for item in tickers_list:
                    score = 1.0
                    if isinstance(item, (list, tuple)) and len(item) >= 1:
                        tk = str(item[0]).strip().upper()
                        if len(item) >= 2:
                            try:
                                score = float(item[1])
                            except (TypeError, ValueError):
                                score = 1.0
                    elif isinstance(item, dict) and item.get("ticker"):
                        tk = str(item["ticker"]).strip().upper()
                        try:
                            score = float(item.get("score", item.get("relevance_score", 1.0)))
                        except (TypeError, ValueError):
                            score = 1.0
                    else:
                        tk = str(item).strip().upper()
                    if tk:
                        bridge_rows.append((nid, tk, title_ctx, summary_ctx, score))
                        added_raw_links += 1
            except Exception:
                pass
        log.info(f"  → Hợp nhất {added_raw_links:,} liên kết mới từ detected_tickers trong raw.raw_news.")

    cleaned_bridge = []
    filtered_count = 0
    for row in bridge_rows:
        nid, ticker, title, summary, score = row
        ticker = str(ticker).strip().upper()
        if ticker in SENSITIVE_TICKERS:
            text = f"{title or ''} {summary or ''}".lower()
            keywords = SENSITIVE_TICKERS[ticker]
            if not any(k in text for k in keywords):
                filtered_count += 1
                continue
        cleaned_bridge.append({'news_id': nid, 'ticker': ticker, 'relevance_score': float(score)})

    if cleaned_bridge:
        df_bridge = pd.DataFrame(cleaned_bridge).drop_duplicates(subset=['news_id', 'ticker'], keep='last')
    else:
        df_bridge = pd.DataFrame(columns=['news_id', 'ticker', 'relevance_score'])
    con.register('temp_stg_bridge', df_bridge)

    db.safe_drop(con, "staging.stg_bridge_news_ticker")
    con.execute("""
        CREATE TABLE staging.stg_bridge_news_ticker AS
        SELECT * FROM temp_stg_bridge;
    """)

    db.safe_drop(con, "mart.bridge_news_ticker")
    con.execute("""
        CREATE TABLE mart.bridge_news_ticker AS
        SELECT * FROM staging.stg_bridge_news_ticker;
    """)
    con.unregister('temp_stg_bridge')

    rem_count = con.execute("SELECT count(*) FROM staging.stg_bridge_news_ticker").fetchone()[0]
    log.info(f"Hoàn thành Staging bridge_news_ticker: Đã lọc bỏ {filtered_count:,} liên kết rác, còn lại {rem_count:,} liên kết chuẩn.")
    return n_news, rem_count

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    transform_news()
