import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.lakehouse.catalog import get_lakehouse_con

def test_staging_quality():
    con = get_lakehouse_con(in_memory=True)

    # 1. Test Stock Prices
    price_res = con.execute("""
        SELECT 
            COUNT(CASE WHEN high < low THEN 1 END) as invalid_hl,
            COUNT(CASE WHEN high < open OR high < close THEN 1 END) as invalid_high,
            COUNT(CASE WHEN low > open OR low > close THEN 1 END) as invalid_low,
            COUNT(CASE WHEN open <= 0 OR close <= 0 OR high <= 0 OR low <= 0 THEN 1 END) as invalid_price
        FROM lakehouse_silver.stg_stock_price
    """).fetchone()
    assert price_res[0] == 0, f"Còn {price_res[0]} nến có High < Low!"
    assert price_res[1] == 0, f"Còn {price_res[1]} nến có High < Open/Close!"
    assert price_res[2] == 0, f"Còn {price_res[2]} nến có Low > Open/Close!"
    assert price_res[3] == 0, f"Còn {price_res[3]} nến có giá non-positive!"

    # 2. Test Company Profile
    comp_res = con.execute("""
        SELECT 
            COUNT(*) as total,
            COUNT(CASE WHEN company_name IS NULL OR company_name = '' THEN 1 END) as null_name,
            COUNT(CASE WHEN exchange IS NULL OR exchange = '' THEN 1 END) as null_exchange,
            COUNT(CASE WHEN exchange NOT IN ('HOSE', 'HNX', 'UPCOM') THEN 1 END) as invalid_exchange
        FROM lakehouse_silver.stg_company
    """).fetchone()
    assert comp_res[0] >= 700, f"Số lượng công ty quá ít ({comp_res[0]})"
    assert comp_res[1] == 0, f"Còn {comp_res[1]} công ty không có tên!"
    assert comp_res[2] == 0, f"Còn {comp_res[2]} công ty không có sàn!"
    assert comp_res[3] == 0, f"Còn {comp_res[3]} sàn không hợp lệ!"

    # 3. Test Documents
    doc_res = con.execute("""
        SELECT 
            COUNT(*) as total,
            COUNT(CASE WHEN doc_type IS NULL OR doc_type = '' THEN 1 END) as null_dtype,
            COUNT(CASE WHEN doc_type = 'BCTC' AND fiscal_year IS NULL THEN 1 END) as bctc_no_year,
            COUNT(CASE WHEN doc_id IS NULL OR doc_id = '' THEN 1 END) as null_doc_id,
            COUNT(CASE WHEN category IS NULL OR category = '' THEN 1 END) as null_cat,
            COUNT(CASE WHEN info_type IS NULL OR info_type = '' THEN 1 END) as null_info_type
        FROM lakehouse_silver.stg_documents
    """).fetchone()
    assert doc_res[0] > 200000, "Số lượng tài liệu không đủ"
    assert doc_res[1] == 0, "Còn tài liệu chưa có doc_type"
    assert doc_res[3] == 0, "Còn tài liệu chưa có doc_id"
    assert doc_res[4] == 0, "Còn tài liệu chưa có category"
    assert doc_res[5] == 0, "Còn tài liệu chưa có info_type"

    # 4. Test News Relative Path & Domain Metadata
    news_res = con.execute("""
        SELECT 
            COUNT(*) as total,
            COUNT(CASE WHEN raw_file_path IS NOT NULL AND raw_file_path NOT LIKE 'data/raw/news/%' THEN 1 END) as invalid_path,
            COUNT(CASE WHEN author IS NULL OR author = '' THEN 1 END) as null_author,
            COUNT(CASE WHEN category IS NULL OR category = '' THEN 1 END) as null_cat,
            COUNT(CASE WHEN info_type IS NULL OR info_type = '' THEN 1 END) as null_info_type,
            COUNT(CASE WHEN crawled_at IS NULL THEN 1 END) as null_crawled_at
        FROM lakehouse_silver.stg_news
    """).fetchone()
    assert news_res[0] > 0, "Số lượng bài báo không đủ"
    assert news_res[1] == 0, f"Còn {news_res[1]} bài báo chưa chuyển sang relative path!"
    assert news_res[2] == 0, "Còn bài báo thiếu author"
    assert news_res[3] == 0, "Còn bài báo thiếu category"
    assert news_res[4] == 0, "Còn bài báo thiếu info_type"
    assert news_res[5] == 0, "Còn bài báo thiếu crawled_at"

    # 5. Test CEO ticker in Bridge
    ceo_count = con.execute("""
        SELECT COUNT(*) FROM lakehouse_silver.stg_bridge_news_ticker WHERE ticker = 'CEO'
    """).fetchone()[0]
    assert ceo_count < 1000, f"Mã CEO vẫn còn quá nhiều bài rác ({ceo_count} bài)!"

    # 6. Test Unified dim_company & Index Baskets
    idx_res = con.execute("""
        SELECT 
            COUNT(*) as total,
            COUNT(CASE WHEN is_vn30 THEN 1 END) as vn30_cnt,
            COUNT(CASE WHEN is_hnx30 THEN 1 END) as hnx30_cnt,
            COUNT(CASE WHEN is_vnindex THEN 1 END) as vnidx_cnt,
            COUNT(CASE WHEN is_hnxindex THEN 1 END) as hnxidx_cnt
        FROM mart.dim_company
    """).fetchone()
    assert idx_res[0] >= 720, f"Số lượng công ty trong mart.dim_company không đủ ({idx_res[0]})"
    assert idx_res[1] == 30, f"VN30 không đúng 30 mã ({idx_res[1]} mã)!"
    assert 25 <= idx_res[2] <= 30, f"HNX30 có số mã bất thường ({idx_res[2]} mã)!"
    assert idx_res[3] > 400, f"VN-Index HOSE quá ít ({idx_res[3]} mã)!"
    assert idx_res[4] > 250, f"HNX-Index HNX quá ít ({idx_res[4]} mã)!"

    # 7. Test Macro Data in mart
    macro_cnt = con.execute("SELECT COUNT(*) FROM mart.fact_global_macro").fetchone()[0]
    assert macro_cnt > 10000, f"Thiếu dữ liệu vĩ mô toàn cầu ({macro_cnt} dòng)!"
    
    vn_macro_cnt = con.execute("SELECT COUNT(*) FROM mart.fact_vietnam_macro").fetchone()[0]
    assert vn_macro_cnt > 50, f"Thiếu dữ liệu vĩ mô Việt Nam ({vn_macro_cnt} dòng)!"

    print(" ALL DATA QUALITY & UNIFICATION TESTS PASSED!")

if __name__ == "__main__":
    test_staging_quality()
