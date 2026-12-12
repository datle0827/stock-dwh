# -*- coding: utf-8 -*-
"""
Staging Transformation: Tài liệu doanh nghiệp & Báo cáo PDF (Documents).
Chuẩn hóa metadata phi cấu trúc với đầy đủ các trường domain nghiệp vụ:
- doc_id: Khóa chính định danh tài liệu (DOC_{ticker}_{doc_type}_{year}_{period}_{file_info_id})
- ticker, title, source (nguồn cào: VIETSTOCK/HOSE/HNX)
- category: Phân loại nghiệp vụ (BÁO CÁO TÀI CHÍNH, BÁO CÁO THƯỜNG NIÊN, QUẢN TRỊ CÔNG TY...)
- info_type: Phân loại tính chất công bố (DINH_KY - Định kỳ, BAT_THUONG - Bất thường)
- doc_type: Mã loại tài liệu (BCTC, BCTN, BCTHQT, NQ_HDQT, NQ_DHDCD, DIEU_LE, GIAI_TRINH, BCB, OTHER)
- fiscal_year, fiscal_period, is_consolidated, is_audited
- published_date, crawled_at, document_url, file_info_id
- payload_path: Đường dẫn trỏ tới file PDF payload trên disk (nếu đã tải về).
"""
import os
import glob
import logging
from pipeline.utils import db

log = logging.getLogger(__name__)

def transform_documents(con=None):
    if con is None:
        con = db.connect()

    con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    log.info("Bắt đầu xử lý Staging Documents (Chuẩn hóa Domain Metadata & Payload)...")

    # 1. Biến đổi và tạo bảng staging.stg_documents trực tiếp bằng DuckDB SQL
    db.safe_drop(con, "staging.stg_documents")
    # Ưu tiên đọc từ raw.raw_documents, nếu chưa có thì đọc từ mart.fact_documents
    src_table = "raw.raw_documents"
    try:
        con.execute(f"SELECT 1 FROM {src_table} LIMIT 1")
    except Exception:
        src_table = "mart.fact_documents"

    con.execute(rf"""
        CREATE TABLE staging.stg_documents AS
        WITH raw_source AS (
            SELECT 
                ticker,
                trim(title) as clean_title,
                document_url,
                published_date,
                file_info_id,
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
                    WHEN TRY_CAST(regexp_extract(title, '(20[0-2]\d)') AS INTEGER) BETWEEN 2000 AND 2026
                        THEN TRY_CAST(regexp_extract(title, '(20[0-2]\d)') AS INTEGER)
                    WHEN TRY_CAST(regexp_extract(title, '(199\d)') AS INTEGER) BETWEEN 1995 AND 1999
                        THEN TRY_CAST(regexp_extract(title, '(199\d)') AS INTEGER)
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
                (lower(title) LIKE '%hợp nhất%' OR lower(title) LIKE '%hop nhat%' OR lower(title) LIKE '% hn %' OR lower(title) LIKE 'hn %' OR lower(title) LIKE '% hn') AS is_consolidated,
                (lower(title) LIKE '%kiểm toán%' OR lower(title) LIKE '%kiem toan%' OR lower(title) LIKE '%soát xét%' OR lower(title) LIKE '%soat xet%') AS is_audited
            FROM {src_table}
        )
        SELECT 
            'DOC_' || ticker || '_' || doc_type || '_' || COALESCE(CAST(fiscal_year AS VARCHAR), 'NA') || '_' || fiscal_period || '_' || CAST(file_info_id AS VARCHAR) AS doc_id,
            ticker,
            clean_title AS title,
            'VIETSTOCK' AS source,
            CASE doc_type
                WHEN 'BCTC' THEN 'BÁO CÁO TÀI CHÍNH'
                WHEN 'BCTN' THEN 'BÁO CÁO THƯỜNG NIÊN'
                WHEN 'BCTHQT' THEN 'QUẢN TRỊ CÔNG TY'
                WHEN 'NQ_DHDCD' THEN 'ĐẠI HỘI ĐỒNG CỔ ĐÔNG'
                WHEN 'NQ_HDQT' THEN 'HỘI ĐỒNG QUẢN TRỊ'
                WHEN 'DIEU_LE' THEN 'ĐIỀU LỆ & QUY CHẾ'
                WHEN 'GIAI_TRINH' THEN 'GIẢI TRÌNH KINH DOANH'
                WHEN 'BCB' THEN 'BẢN CÁO BẠCH'
                ELSE 'CÔNG BỐ THÔNG TIN KHÁC'
            END AS category,
            CASE 
                WHEN doc_type IN ('BCTC', 'BCTN', 'BCTHQT') THEN 'DINH_KY'
                ELSE 'BAT_THUONG'
            END AS info_type,
            doc_type,
            fiscal_year,
            fiscal_period,
            is_consolidated,
            is_audited,
            published_date,
            CAST(published_date AS TIMESTAMP) AS crawled_at,
            document_url,
            file_info_id,
            CAST(NULL AS VARCHAR) AS payload_path
        FROM raw_source;
    """)

    # 2. Quét map các file PDF tải về local vào payload_path
    from pathlib import Path
    from pipeline.lakehouse.config import PROJECT_ROOT, RAW_DATA_PATH
    local_pdfs = glob.glob(str(RAW_DATA_PATH / "documents" / "pdf" / "**" / "*.pdf"), recursive=True)
    if local_pdfs:
        log.info(f"Phát hiện {len(local_pdfs)} file PDF tải về local, tiến hành map payload_path...")
        for p in local_pdfs:
            try:
                norm_p = Path(p).resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
            except Exception:
                norm_p = p.replace('\\\\', '/').replace('\\', '/')
            fname = os.path.basename(norm_p)
            # Map bằng file name trong document_url
            con.execute("""
                UPDATE staging.stg_documents
                SET payload_path = ?
                WHERE document_url LIKE ?
            """, [norm_p, f"%{fname}%"])

    # 3. Đồng bộ vào mart.fact_documents
    db.safe_drop(con, "mart.fact_documents")
    con.execute("""
        CREATE TABLE mart.fact_documents AS
        SELECT * FROM staging.stg_documents;
    """)

    count = con.execute("SELECT count(*) FROM mart.fact_documents").fetchone()[0]
    log.info(f"Hoàn thành Staging Documents: {count:,} tài liệu đã được chuẩn hóa domain metadata.")
    return count

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    transform_documents()
