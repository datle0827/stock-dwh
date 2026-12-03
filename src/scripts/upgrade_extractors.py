# -*- coding: utf-8 -*-
"""
Script nâng cấp toàn bộ logic cào dữ liệu cho 2 sàn HOSE & HNX và chế độ cào tăng dần (Incremental CDC).
"""
import re
from pathlib import Path

ROOT = Path("D:/Downloads/stock-dwh/src")

def upgrade_market_prices():
    p = ROOT / "pipeline/extractors/market_prices.py"
    text = p.read_text(encoding="utf-8")

    # 1. get_all_tickers
    old_tickers = re.search(r'def get_all_tickers\(\) -> pd\.DataFrame:.*?return df\[\[\'ticker\', \'exchange\'\]\]\.drop_duplicates\(\)', text, re.DOTALL)
    if old_tickers:
        new_tickers = '''def get_all_tickers() -> pd.DataFrame:
    """Lấy danh sách toàn bộ mã trên 2 sàn HOSE và HNX (729+ mã)."""
    from pipeline.config import get_all_market_tickers
    return get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))'''
        text = text[:old_tickers.start()] + new_tickers + text[old_tickers.end():]

    # 2. max_date incremental logic
    old_max = re.search(r'max_date = con\.execute\("SELECT max\(date_key\) FROM mart\.fact_stock_price.*?:4\]\}-{max_date_str\[4:6\]}-{max_date_str\[6:\]}"', text, re.DOTALL)
    if old_max:
        new_max = '''# 1. Truy vấn ngày cào gần nhất từ Lakehouse Gold (Incremental CDC)
        max_date = None
        try:
            from pipeline.lakehouse.catalog import get_lakehouse_con
            lake_con = get_lakehouse_con(in_memory=True)
            res = lake_con.execute("SELECT max(date_key) FROM lakehouse_gold.fact_stock_price WHERE ticker=?", [ticker]).fetchone()
            if res and res[0]:
                max_date = res[0]
        except Exception:
            pass
        if not max_date:
            try:
                res = con.execute("SELECT max(date_key) FROM mart.fact_stock_price WHERE ticker=?", [ticker]).fetchone()
                if res and res[0]:
                    max_date = res[0]
            except Exception:
                pass

        today_key = int(end.replace("-", ""))
        ticker_start = start
        if max_date:
            if max_date >= today_key:
                log.info("  -> [%s] Đã có dữ liệu đến ngày %s. Bỏ qua.", ticker, max_date)
                continue
            max_dt = pd.to_datetime(str(max_date), format='%Y%m%d') + pd.Timedelta(days=1)
            ticker_start = max_dt.strftime('%Y-%m-%d')
            if ticker_start > end:
                log.info("  -> [%s] Đã có phiên mới nhất (%s). Bỏ qua.", ticker, max_date)
                continue'''
        text = text[:old_max.start()] + new_max + text[old_max.end():]

    p.write_text(text, encoding="utf-8")
    print("✅ Upgraded market_prices.py")

def upgrade_foreign_trading():
    p = ROOT / "pipeline/extractors/foreign_trading.py"
    text = p.read_text(encoding="utf-8")

    # 1. df_tickers
    old_df = 'df_tickers = con.execute("SELECT ticker, exchange FROM raw.market_price_checkpoint WHERE exchange IN (\'HOSE\', \'HNX\')").df()'
    new_df = '''from pipeline.config import get_all_market_tickers
    df_tickers = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))'''
    if old_df in text:
        text = text.replace(old_df, new_df)

    # 2. Incremental start_date
    old_start = 'start_date = "2015-01-01"'
    new_start = '''# Kiểm tra ngày gần nhất trong Lakehouse để cào tăng dần
        start_date = "2015-01-01"
        try:
            from pipeline.lakehouse.catalog import get_lakehouse_con
            lake_con = get_lakehouse_con(in_memory=True)
            res = lake_con.execute("SELECT max(date_key) FROM lakehouse_gold.fact_foreign_trading WHERE ticker=?", [ticker]).fetchone()
            if res and res[0]:
                max_dt = pd.to_datetime(str(res[0]), format='%Y%m%d') + pd.Timedelta(days=1)
                start_date = max_dt.strftime('%Y-%m-%d')
        except Exception:
            pass'''
    if old_start in text:
        text = text.replace(old_start, new_start)

    p.write_text(text, encoding="utf-8")
    print("✅ Upgraded foreign_trading.py")

def upgrade_corporate_events():
    p = ROOT / "pipeline/extractors/corporate_events.py"
    text = p.read_text(encoding="utf-8")

    old_tickers = re.search(r'try:\s+from pipeline\.config import tickers.*?fetchall\(\)\]', text, re.DOTALL)
    if old_tickers:
        new_tickers = '''from pipeline.config import get_all_market_tickers
    df_market = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))
    all_tickers = df_market['ticker'].dropna().unique().tolist()'''
        text = text[:old_tickers.start()] + new_tickers + text[old_tickers.end():]

    p.write_text(text, encoding="utf-8")
    print("✅ Upgraded corporate_events.py")

def upgrade_news():
    p = ROOT / "pipeline/extractors/news.py"
    text = p.read_text(encoding="utf-8")

    old_uni = "universe = tickers().ticker.tolist()"
    new_uni = """from pipeline.config import get_all_market_tickers
    universe = get_all_market_tickers()['ticker'].tolist()"""
    if old_uni in text:
        text = text.replace(old_uni, new_uni)

    p.write_text(text, encoding="utf-8")
    print("✅ Upgraded news.py (Now recognizes all 729+ HOSE/HNX tickers in news)")

def upgrade_documents():
    p = ROOT / "pipeline/extractors/documents.py"
    text = p.read_text(encoding="utf-8")

    old_tickers = re.search(r'try:\s+from pipeline\.config import tickers.*?fetchall\(\)\]', text, re.DOTALL)
    if old_tickers:
        new_tickers = '''from pipeline.config import get_all_market_tickers
    df_market = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))
    all_tickers = df_market['ticker'].dropna().unique().tolist()'''
        text = text[:old_tickers.start()] + new_tickers + text[old_tickers.end():]

    p.write_text(text, encoding="utf-8")
    print("✅ Upgraded documents.py")

def upgrade_bctc_fireant():
    p = ROOT / "pipeline/extractors/bctc_fireant.py"
    text = p.read_text(encoding="utf-8")

    old_df = 'df_tickers = con.execute("SELECT ticker, exchange FROM raw.market_price_checkpoint WHERE exchange IN (\'HOSE\', \'HNX\')").df()'
    new_df = '''from pipeline.config import get_all_market_tickers
    df_tickers = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))'''
    if old_df in text:
        text = text.replace(old_df, new_df)

    p.write_text(text, encoding="utf-8")
    print("✅ Upgraded bctc_fireant.py")

def upgrade_metadata_fireant():
    p = ROOT / "pipeline/extractors/metadata_fireant.py"
    text = p.read_text(encoding="utf-8")

    old_df = 'df_tickers = con.execute("SELECT ticker, exchange FROM raw.market_price_checkpoint WHERE exchange IN (\'HOSE\', \'HNX\')").df()'
    new_df = '''from pipeline.config import get_all_market_tickers
    df_tickers = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))'''
    if old_df in text:
        text = text.replace(old_df, new_df)

    p.write_text(text, encoding="utf-8")
    print("✅ Upgraded metadata_fireant.py")

if __name__ == "__main__":
    upgrade_market_prices()
    upgrade_foreign_trading()
    upgrade_corporate_events()
    upgrade_news()
    upgrade_documents()
    upgrade_bctc_fireant()
    upgrade_metadata_fireant()
    print("🎉 ALL EXTRACTORS UPGRADED TO FULL HOSE + HNX AND INCREMENTAL CDC!")

