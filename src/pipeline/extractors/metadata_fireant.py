# -*- coding: utf-8 -*-
"""
Cào thông tin cơ bản, hồ sơ doanh nghiệp, cổ tức, và chỉ số tài chính từ FireAnt.
Extractor chỉ ghi vào data/raw/ — KHÔNG mở DuckDB để ghi.
Checkpoint lưu tại data/raw/companies/.checkpoint.json
"""
import sys
import json
import asyncio
import aiohttp
import logging
from datetime import date

import pandas as pd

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
    ckpt_file = SRC_ROOT / "config" / "checkpoints" / "companies.json"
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
    ckpt_file = ckpt_dir / "companies.json"
    ckpt_file.write_text(json.dumps(ckpt, ensure_ascii=False, indent=2), encoding="utf-8")


async def fetch_endpoint(session, url, headers):
    for _ in range(3):
        try:
            async with session.get(url, headers=headers) as r:
                if r.status == 200:
                    return await r.json()
                elif r.status == 429:
                    await asyncio.sleep(2)
                else:
                    await asyncio.sleep(1)
        except Exception:
            await asyncio.sleep(1)
    return None


async def fetch_ticker_metadata(session, ticker, exchange, token, semaphore, ckpt: dict):
    async with semaphore:
        from pipeline.config import path
        companies_dir = path("raw") / "companies"

        headers = {'Authorization': token, 'User-Agent': 'Mozilla/5.0'}
        base_url = f"https://restv2.fireant.vn/symbols/{ticker}"

        # 1. Fundamental → lưu JSON
        fund = await fetch_endpoint(session, f"{base_url}/fundamental", headers)
        if fund:
            fund_dir = companies_dir / "fundamentals"
            fund_dir.mkdir(parents=True, exist_ok=True)
            (fund_dir / f"{ticker}.json").write_text(json.dumps(fund, ensure_ascii=False), encoding="utf-8")

        # 2. Profile → lưu JSON
        prof = await fetch_endpoint(session, f"{base_url}/profile", headers)
        if prof:
            prof_dir = companies_dir / "profile"
            prof_dir.mkdir(parents=True, exist_ok=True)
            (prof_dir / f"{ticker}.json").write_text(json.dumps(prof, ensure_ascii=False), encoding="utf-8")

        # 3. Financial Indicators → lưu JSON
        inds = await fetch_endpoint(session, f"{base_url}/financial-indicators", headers)
        if inds:
            ind_dir = companies_dir / "financial_indicators"
            ind_dir.mkdir(parents=True, exist_ok=True)
            (ind_dir / f"{ticker}.json").write_text(json.dumps(inds, ensure_ascii=False), encoding="utf-8")

        # 4. Dividends → lưu JSON
        divs = await fetch_endpoint(session, f"{base_url}/dividends", headers)
        if divs and isinstance(divs, list):
            div_dir = companies_dir / "dividends"
            div_dir.mkdir(parents=True, exist_ok=True)
            (div_dir / f"{ticker}.json").write_text(json.dumps(divs, ensure_ascii=False), encoding="utf-8")

        ckpt[ticker] = {"exchange": exchange, "status": "done", "crawled_at": date.today().isoformat()}
        log.info(f"[{ticker}] Đã cào xong 4 mảng metadata và lưu JSON.")


def _flatten_json_to_csv():
    """Sau khi cào xong, gộp các file JSON thành CSV để load_raw_to_db.py đọc dễ."""
    from pipeline.config import path
    companies_dir = path("raw") / "companies"

    # Profile
    prof_dir = companies_dir / "profile"
    if prof_dir.exists():
        rows = []
        for f in prof_dir.glob("*.json"):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                flat = {"ticker": f.stem}
                flat.update(data)
                rows.append(flat)
            except Exception:
                pass
        if rows:
            df = pd.json_normalize(rows)
            df.to_csv(companies_dir / "profile.csv", index=False)
            log.info(f"Xuất profile.csv: {len(df)} dòng")

    # Fundamentals
    fund_dir = companies_dir / "fundamentals"
    if fund_dir.exists():
        rows = []
        for f in fund_dir.glob("*.json"):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                flat = {"ticker": f.stem}
                flat.update(data)
                rows.append(flat)
            except Exception:
                pass
        if rows:
            df = pd.json_normalize(rows)
            df.to_csv(companies_dir / "fundamentals.csv", index=False)
            log.info(f"Xuất fundamentals.csv: {len(df)} dòng")

    # Financial Indicators
    ind_dir = companies_dir / "financial_indicators"
    if ind_dir.exists():
        rows = []
        for f in ind_dir.glob("*.json"):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                flat = {"ticker": f.stem}
                flat.update(data)
                rows.append(flat)
            except Exception:
                pass
        if rows:
            df = pd.json_normalize(rows)
            df.to_csv(companies_dir / "financial_indicators.csv", index=False)
            log.info(f"Xuất financial_indicators.csv: {len(df)} dòng")

    # Dividends
    div_dir = companies_dir / "dividends"
    if div_dir.exists():
        all_rows = []
        for f in div_dir.glob("*.json"):
            try:
                divs = json.loads(f.read_text(encoding="utf-8"))
                if isinstance(divs, list):
                    for d in divs:
                        all_rows.append({
                            "ticker": f.stem,
                            "year": d.get("year"),
                            "cash_dividend": d.get("cashDividend"),
                            "stock_dividend": d.get("stockDividend"),
                            "total_assets": d.get("totalAssets"),
                            "equity": d.get("stockHolderEquity"),
                        })
            except Exception:
                pass
        if all_rows:
            df = pd.DataFrame(all_rows)
            df.to_csv(companies_dir / "dividends.csv", index=False)
            log.info(f"Xuất dividends.csv: {len(df)} dòng")


async def run_async():
    # Nạp checkpoint hiện tại
    ckpt = _load_checkpoint()

    token = await get_fireant_token()
    if not token:
        log.error("Không lấy được Token Fireant!")
        return

    from pipeline.config import get_all_market_tickers
    df_tickers = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))

    today_str = date.today().isoformat()
    done_tickers = {
        t for t, v in ckpt.items()
        if v.get("status") == "done" and v.get("crawled_at") == today_str
    }
    tickers_to_crawl = df_tickers[~df_tickers['ticker'].isin(done_tickers)]

    log.info(f"Cần lấy metadata cho {len(tickers_to_crawl)} mã (Đã xong {len(done_tickers)} mã).")
    if not tickers_to_crawl.empty:
        semaphore = asyncio.Semaphore(10)
        async with aiohttp.ClientSession() as session:
            tasks = [
                fetch_ticker_metadata(session, row['ticker'], row['exchange'], token, semaphore, ckpt)
                for _, row in tickers_to_crawl.iterrows()
            ]
            await asyncio.gather(*tasks)

    # Lưu checkpoint
    _save_checkpoint(ckpt)

    # Gộp JSON → CSV để staging đọc
    log.info("Đang gộp JSON → CSV cho các bảng Company Metadata...")
    _flatten_json_to_csv()

    log.info("HOÀN THÀNH CÀO METADATA TỪ FIREANT!")


def run():
    asyncio.run(run_async())


if __name__ == "__main__":
    run()
