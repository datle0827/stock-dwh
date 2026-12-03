# -*- coding: utf-8 -*-
"""
Crawl dữ liệu giao dịch Khối Ngoại & Tự Doanh từ FireAnt (10 năm siêu tốc).
Extractor chỉ ghi vào data/raw/ — KHÔNG mở DuckDB để ghi.
Checkpoint lưu tại data/raw/foreign_trading/.checkpoint.json
"""
import sys
import json
import asyncio
import aiohttp
import logging
from datetime import datetime, date
import pandas as pd
from pipeline.utils.storage import save_raw

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from pipeline.utils.fireant import get_fireant_token


def _load_checkpoint() -> dict:
    """Nạp checkpoint từ JSON file trong src/config/checkpoints/ (không lưu trong /data/)."""
    from pipeline.config import SRC_ROOT
    ckpt_file = SRC_ROOT / "config" / "checkpoints" / "foreign_trading.json"
    if ckpt_file.exists():
        try:
            return json.loads(ckpt_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}


def _save_checkpoint(ckpt: dict):
    """Lưu checkpoint vào file JSON trong src/config/checkpoints/."""
    from pipeline.config import SRC_ROOT
    ckpt_dir = SRC_ROOT / "config" / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    ckpt_file = ckpt_dir / "foreign_trading.json"
    ckpt_file.write_text(json.dumps(ckpt, ensure_ascii=False, indent=2), encoding="utf-8")


async def fetch_ticker_data(session, ticker, exchange, token, semaphore, ckpt: dict):
    async with semaphore:
        log.info(f"[{ticker}] Đang cào dữ liệu 10 năm...")

        # Kiểm tra ngày gần nhất trong Lakehouse để cào tăng dần (CDC)
        start_date = "2015-01-01"
        try:
            from pipeline.lakehouse.catalog import get_lakehouse_con
            lake_con = get_lakehouse_con(in_memory=True)
            res = lake_con.execute(
                "SELECT max(date_key) FROM lakehouse_gold.fact_foreign_trading WHERE ticker=?", [ticker]
            ).fetchone()
            if res and res[0]:
                max_dt = pd.to_datetime(str(res[0]), format='%Y%m%d') + pd.Timedelta(days=1)
                start_date = max_dt.strftime('%Y-%m-%d')
            lake_con.close()
        except Exception:
            pass

        end_date = datetime.now().strftime("%Y-%m-%d")
        if start_date > end_date:
            log.info(f"[{ticker}] Đã có dữ liệu đến phiên mới nhất ({start_date}). Bỏ qua.")
            ckpt[ticker] = {"exchange": exchange, "status": "up_to_date", "crawled_at": date.today().isoformat(), "rows": 0}
            return

        url = (f"https://restv2.fireant.vn/symbols/{ticker}/historical-quotes"
               f"?startDate={start_date}&endDate={end_date}&offset=0&limit=5000")
        headers = {
            'Authorization': token,
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
        }

        for attempt in range(3):
            try:
                async with session.get(url, headers=headers) as r:
                    if r.status == 200:
                        data = await r.json()
                        if not data:
                            log.warning(f"[{ticker}] Không có dữ liệu.")
                            ckpt[ticker] = {"exchange": exchange, "status": "empty", "crawled_at": date.today().isoformat(), "rows": 0}
                            return

                        df = pd.DataFrame(data)

                        # Lưu RAW CSV
                        save_raw("foreign_trading", "fireant", ticker, df.to_csv(index=False), ext="csv")

                        # Ghi checkpoint
                        ckpt[ticker] = {"exchange": exchange, "status": "done", "crawled_at": date.today().isoformat(), "rows": len(df)}
                        log.info(f"[{ticker}] Xong! {len(df)} dòng.")
                        return

                    elif r.status == 429:  # Rate limit
                        await asyncio.sleep(2)
                    else:
                        await asyncio.sleep(1)
            except Exception as e:
                log.error(f"[{ticker}] Lỗi: {e}")
                await asyncio.sleep(1)

        ckpt[ticker] = {"exchange": exchange, "status": "error", "crawled_at": date.today().isoformat(), "rows": 0}


async def run_async():
    # Nạp checkpoint hiện tại (file-based)
    ckpt = _load_checkpoint()

    # Lấy token FireAnt
    token = await get_fireant_token()
    if not token:
        log.error("Không lấy được Token Fireant!")
        return

    from pipeline.config import get_all_market_tickers
    df_tickers = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))

    today_str = date.today().isoformat()
    done_tickers = {
        t for t, v in ckpt.items()
        if v.get("status") in ("done", "up_to_date") and v.get("crawled_at") == today_str
    }
    tickers_to_crawl = df_tickers[~df_tickers['ticker'].isin(done_tickers)]

    log.info(f"Cần lấy dữ liệu khối ngoại cho {len(tickers_to_crawl)} mã (Đã xong {len(done_tickers)} mã).")
    if tickers_to_crawl.empty:
        log.info("Tất cả các mã đã được cào xong!")
        return

    # Chạy 5 mã cùng lúc để tránh rate limit
    semaphore = asyncio.Semaphore(5)
    async with aiohttp.ClientSession() as session:
        tasks = [
            fetch_ticker_data(session, row['ticker'], row['exchange'], token, semaphore, ckpt)
            for _, row in tickers_to_crawl.iterrows()
        ]
        await asyncio.gather(*tasks)

    # Lưu checkpoint sau khi hoàn thành
    _save_checkpoint(ckpt)
    log.info("HOÀN THÀNH TOÀN BỘ TIẾN TRÌNH CÀO DỮ LIỆU!")


def run():
    asyncio.run(run_async())


if __name__ == "__main__":
    run()
