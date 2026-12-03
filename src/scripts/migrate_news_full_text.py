# -*- coding: utf-8 -*-
"""
Script di chuyển & nâng cấp dữ liệu News lên kiến trúc Full-Text:
1. Quét toàn bộ 181.000+ file raw JSON tin tức trên đĩa bằng đa luồng tốc độ cao.
2. Trích xuất nội dung toàn văn 'full_text'.
3. Lọc bỏ 100% các bài viết không có full-text (hoặc quá ngắn < 80 ký tự) theo yêu cầu.
4. Cập nhật bảng raw.raw_news, staging.stg_news, mart.fact_news trong DuckDB.
5. Ghi đè vào Delta Lake Gold (fact_news và bridge_news_ticker) với Parquet nén Snappy.
6. Xuất CSV tối ưu cho Power BI (loại bỏ full_text để giữ file nhẹ).
"""
import os
import sys
import glob
import json
import time
import hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

import duckdb
from pipeline.utils import db
from pipeline.lakehouse.config import GOLD_PATH
from pipeline.staging.stg_news import transform_news

def parse_single_file(fpath):
    try:
        with open(fpath, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        
        title = (data.get("title") or "").strip()
        if not title:
            return None
            
        ft = (data.get("full_text") or data.get("content") or "").strip()
        # LOẠI BỎ các bài không có toàn văn hoặc quá ngắn < 80 ký tự
        if not ft or len(ft) < 80:
            return None

        url = (data.get("url") or "").strip()
        nid = (data.get("news_id") or "").strip()
        if not nid:
            nid = hashlib.sha1((url or fpath).encode("utf-8")).hexdigest()

        src = (data.get("source") or "").strip()
        norm_fp = fpath.replace("\\", "/")
        if not src:
            if "cafef" in norm_fp.lower():
                src = "CafeF"
            elif "vietstock" in norm_fp.lower():
                src = "Vietstock"
            elif "vnexpress" in norm_fp.lower():
                src = "VnExpress"
            else:
                src = "CafeF"

        summary = (data.get("summary") or data.get("description") or "").strip()
        if not summary:
            summary = ft[:300].strip() + "..." if len(ft) > 300 else ft

        pub_at = data.get("published_at") or data.get("published_date") or None
        img_url = data.get("image_url") or ""
        cat = data.get("category") or ""
        auth = data.get("author") or ""
        sentiment = data.get("sentiment")

        # Chuẩn hóa path tương đối
        rel_path = norm_fp
        if "data/raw/news/" in rel_path:
            rel_path = "data/raw/news/" + rel_path.split("data/raw/news/")[1]

        tickers = json.dumps(data.get("detected_tickers") or [], ensure_ascii=False)

        return {
            "news_id": nid,
            "title": title,
            "summary": summary,
            "full_text": ft,
            "url": url,
            "image_url": img_url,
            "published_at": str(pub_at)[:19] if pub_at else None,
            "source": src,
            "category": cat,
            "author": auth,
            "sentiment": float(sentiment) if sentiment is not None else None,
            "raw_file_path": rel_path,
            "tickers": tickers
        }
    except Exception:
        return None

def main():
    t0 = time.time()
    print("=" * 70)
    print("BẮT ĐẦU NÂNG CẤP DỮ LIỆU TIN TỨC LÊN FULL-TEXT (DELTA GOLD & WAREHOUSE)")
    print("=" * 70)

    raw_news_dir = PROJECT_ROOT / "data" / "raw" / "news" / "json"
    print(f"Quét thư mục raw JSON: {raw_news_dir}")

    all_files = []
    for root, _, files in os.walk(raw_news_dir):
        for f in files:
            if f.endswith(".json"):
                all_files.append(os.path.join(root, f))

    total_files = len(all_files)
    print(f"-> Tìm thấy tổng cộng {total_files:,} file JSON.")

    print("Bắt đầu đọc và lọc song song với 16 worker...")
    t_read = time.time()
    with ThreadPoolExecutor(max_workers=16) as pool:
        parsed_records = list(pool.map(parse_single_file, all_files))

    valid_records = [r for r in parsed_records if r is not None]
    skipped_count = total_files - len(valid_records)
    print(f"-> Hoàn tất phân tích trong {time.time()-t_read:.2f}s:")
    print(f"   ✓ Bài có FULL-TEXT hợp lệ: {len(valid_records):,}")
    print(f"   ✗ Bài không có full-text đã loại bỏ: {skipped_count:,}")

    # Chuyển đổi thành DataFrame
    df = pd.DataFrame(valid_records).drop_duplicates(subset=["news_id"], keep="last")
    print(f"-> Số bài duy nhất sau dedup: {len(df):,}")

    # Kết nối DuckDB
    con = db.connect()
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")
    con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    print("Ghi vào raw.raw_news...")
    con.register("_tmp_valid_news", df)
    db.safe_drop(con, "raw.raw_news")
    con.execute("""
        CREATE TABLE raw.raw_news AS
        SELECT * FROM _tmp_valid_news;
    """)
    con.unregister("_tmp_valid_news")

    raw_cnt = con.execute("SELECT count(*) FROM raw.raw_news").fetchone()[0]
    print(f"✓ Đã nạp thành công raw.raw_news: {raw_cnt:,} bài.")

    # Chạy staging & mart
    print("\nChạy transform_news (Staging & Mart)...")
    n_news, n_bridge = transform_news(con)
    print(f"✓ Hoàn thành Mart: fact_news={n_news:,} bài, bridge_news_ticker={n_bridge:,} liên kết.")

    # Ghi đè vào Delta Lake Gold
    print("\nGhi đè vào Delta Lake Gold (Parquet Snappy)...")
    con.execute("LOAD delta;")
    gold_news_dir = GOLD_PATH / "fact_news"
    gold_bridge_dir = GOLD_PATH / "bridge_news_ticker"

    # Export delta fact_news
    gold_news_posix = gold_news_dir.as_posix()
    con.execute(f"COPY (SELECT * FROM mart.fact_news) TO '{gold_news_posix}' (FORMAT DELTA, OVERWRITE true);")
    print(f"✓ Delta Gold fact_news đã lưu tại: {gold_news_posix}")

    # Export delta bridge_news_ticker
    gold_bridge_posix = gold_bridge_dir.as_posix()
    con.execute(f"COPY (SELECT * FROM mart.bridge_news_ticker) TO '{gold_bridge_posix}' (FORMAT DELTA, OVERWRITE true);")
    print(f"✓ Delta Gold bridge_news_ticker đã lưu tại: {gold_bridge_posix}")

    # Xuất CSV phục vụ Power BI (loại bỏ cột full_text để file CSV nhẹ ~60MB)
    pbi_dir = PROJECT_ROOT / "src" / "serving" / "powerbi" / "data"
    pbi_dir.mkdir(parents=True, exist_ok=True)
    pbi_news_csv = pbi_dir / "Fact_News.csv"
    pbi_bridge_csv = pbi_dir / "Bridge_News_Ticker.csv"

    print("\nXuất file CSV tối ưu cho Power BI Desktop...")
    con.execute(f"""
        COPY (
            SELECT news_id, title, author, source, category, info_type, published_at, crawled_at, summary, url, image_url, sentiment, payload_path, raw_file_path
            FROM mart.fact_news
        ) TO '{pbi_news_csv.as_posix()}' (HEADER, DELIMITER ',');
    """)
    con.execute(f"""
        COPY (SELECT * FROM mart.bridge_news_ticker) TO '{pbi_bridge_csv.as_posix()}' (HEADER, DELIMITER ',');
    """)
    pbi_size_mb = pbi_news_csv.stat().st_size / (1024 * 1024)
    print(f"✓ Fact_News.csv cho Power BI: {pbi_size_mb:.2f} MB (giữ nhẹ, không chứa full_text thô)")

    con.close()
    print("=" * 70)
    print(f"HOÀN TẤT TOÀN BỘ QUÁ TRÌNH NÂNG CẤP FULL-TEXT TRONG {time.time()-t0:.2f}s!")
    print("=" * 70)

if __name__ == "__main__":
    main()
