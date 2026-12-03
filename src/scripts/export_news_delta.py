# -*- coding: utf-8 -*-
import sys
import time
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from pipeline.utils import db
from pipeline.lakehouse.delta_ops import write_delta
from pipeline.lakehouse.config import GOLD_PATH, SILVER_PATH

def main():
    t0 = time.time()
    print("Bắt đầu ghi dữ liệu News vào Silver & Gold Delta Lake...")
    con = db.connect()

    # 1. Silver Delta Lake: stg_news
    print("1. Ghi Silver Delta Table: stg_news...")
    silver_reader = con.sql("SELECT * FROM staging.stg_news").to_arrow_reader(batch_size=50_000)
    write_delta(silver_reader, layer="silver", table_name="stg_news", mode="overwrite")
    print("   ✓ Silver stg_news ghi thành công.")

    # 2. Gold Delta Lake: fact_news (có full_text)
    print("2. Ghi Gold Delta Table: fact_news (chứa FULL-TEXT)...")
    gold_news_reader = con.sql("SELECT * FROM mart.fact_news").to_arrow_reader(batch_size=50_000)
    write_delta(gold_news_reader, layer="gold", table_name="fact_news", mode="overwrite")
    print("   ✓ Gold fact_news ghi thành công.")

    # 3. Gold Delta Lake: bridge_news_ticker
    print("3. Ghi Gold Delta Table: bridge_news_ticker...")
    gold_bridge_reader = con.sql("SELECT * FROM mart.bridge_news_ticker").to_arrow_reader(batch_size=50_000)
    write_delta(gold_bridge_reader, layer="gold", table_name="bridge_news_ticker", mode="overwrite")
    print("   ✓ Gold bridge_news_ticker ghi thành công.")

    # 4. Xuất CSV cho Power BI Serving (loại bỏ full_text để file nhẹ tối ưu cho Power BI Desktop)
    pbi_dir = PROJECT_ROOT / "src" / "serving" / "powerbi" / "data"
    pbi_dir.mkdir(parents=True, exist_ok=True)
    pbi_news_csv = pbi_dir / "Fact_News.csv"
    pbi_bridge_csv = pbi_dir / "Bridge_News_Ticker.csv"

    print("4. Xuất CSV tối ưu cho Power BI Desktop...")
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
    print(f"   ✓ Fact_News.csv: {pbi_size_mb:.2f} MB")
    print(f"   ✓ Bridge_News_Ticker.csv: {pbi_bridge_csv.stat().st_size / (1024 * 1024):.2f} MB")

    con.close()
    print(f"Hoàn thành toàn bộ trong {time.time()-t0:.2f}s!")

if __name__ == "__main__":
    main()
