# -*- coding: utf-8 -*-
"""
Unified Corporate Documents & PDF Metadata Crawler (Vietstock Finance) - Async, Incremental & Medallion Compliant.

Tính năng:
1. Chuẩn Medallion 100%:
   - Chỉ lưu metadata thô vào data/raw/documents/metadata/{ticker}_documents.csv (4 cột chuẩn: ticker, published_date, title, document_url).
   - Tuyệt đối không mở hoặc ghi đè trực tiếp vào DuckDB trong bước cào thô.
2. Cào tăng dần siêu tốc (Incremental CDC + Checkpoint):
   - Checkpoint lưu tại src/config/checkpoints/documents.json (theo dõi ngày cào gần nhất & ngày tài liệu mới nhất của từng mã).
   - Quét trang 1 (sắp xếp mới nhất trước) cho từng mã bằng aiohttp song song (Semaphore(10)); dừng ngay khi gặp document_url đã có trong CSV cục bộ hoặc cũ hơn mốc đã cào -> toàn thị trường 729 mã chạy trong ~15-30 giây!
   - Tự động bỏ qua các mã đã quét trong ngày hôm nay (giờ Việt Nam UTC+7) khi chạy lại (dùng --force để quét lại).
3. Lấy CSRF Token (__RequestVerificationToken) nhanh bằng HTTP thuần (~1.5s), tự động fallback sang Playwright nếu cần.
"""
import argparse
import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import aiohttp
import pandas as pd
import requests
from bs4 import BeautifulSoup

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

_SRC_DIR = Path(__file__).resolve().parents[2]
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pipeline.config import SRC_ROOT, get_all_market_tickers, path as cfg_path

log = logging.getLogger("documents_crawler")

VN_TZ = timezone(timedelta(hours=7))
CHECKPOINT_DIR = SRC_ROOT / "config" / "checkpoints"
CHECKPOINT_FILE = CHECKPOINT_DIR / "documents.json"
METADATA_DIR = cfg_path("raw") / "documents" / "metadata"

TOKEN_URL = "https://finance.vietstock.vn/FPT/tai-chinh.htm"
DOC_API_URL = "https://finance.vietstock.vn/data/GetDocument"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


def _now_vn() -> datetime:
    return datetime.now(VN_TZ).replace(tzinfo=None)


def _today_vn_str() -> str:
    return _now_vn().strftime("%Y-%m-%d")


def parse_vietstock_date(date_str: Any) -> Optional[str]:
    """Chuyển chuỗi /Date(ms)/ của Vietstock sang YYYY-MM-DD theo múi giờ Việt Nam (UTC+7)."""
    if not date_str:
        return None
    try:
        ms = int(str(date_str).replace("/Date(", "").replace(")/", "").strip())
        return datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc).astimezone(VN_TZ).strftime("%Y-%m-%d")
    except Exception:
        return None


def _load_checkpoint() -> dict:
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    if CHECKPOINT_FILE.exists():
        try:
            return json.loads(CHECKPOINT_FILE.read_text(encoding="utf-8"))
        except Exception as e:
            log.warning("Không đọc được checkpoint documents.json: %s", e)
    return {
        "last_crawled_date": None,
        "updated_at": None,
        "checked_on_date": {},
        "total_new_last_run": 0,
    }


def _save_checkpoint(data: dict) -> None:
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = _now_vn().isoformat(timespec="seconds")
    CHECKPOINT_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _acquire_vietstock_session_http() -> Tuple[str, Dict[str, str]]:
    """Lấy CSRF token & cookies qua HTTP thuần (~1.5s, không cần mở Chromium)."""
    sess = requests.Session()
    sess.headers.update({"User-Agent": USER_AGENT, "Accept-Language": "vi-VN,vi;q=0.9"})
    resp = sess.get(TOKEN_URL, timeout=20)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")
    inp = soup.find("input", {"name": "__RequestVerificationToken"})
    token = inp.get("value", "").strip() if inp else ""
    cookies = {c.name: c.value for c in sess.cookies}
    return token, cookies


async def _acquire_vietstock_session_playwright() -> Tuple[str, Dict[str, str]]:
    """Fallback Playwright headless nếu Vietstock bật challenge HTML."""
    from playwright.async_api import async_playwright

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent=USER_AGENT)
        page = await context.new_page()
        await page.goto(TOKEN_URL, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(2500)
        token = await page.evaluate(
            "() => { const el = document.querySelector('input[name=__RequestVerificationToken]'); return el ? el.value : ''; }"
        )
        raw_cookies = await context.cookies()
        cookies = {c["name"]: c["value"] for c in raw_cookies}
        await browser.close()
        return (token or "").strip(), cookies


async def acquire_vietstock_session() -> Tuple[str, Dict[str, str]]:
    try:
        tok, cookies = _acquire_vietstock_session_http()
        if tok:
            log.info("✓ Lấy CSRF token Vietstock thành công qua HTTP thuần.")
            return tok, cookies
    except Exception as e:
        log.warning("HTTP lấy token Vietstock thất bại (%s), chuyển sang Playwright fallback...", e)

    try:
        tok, cookies = await _acquire_vietstock_session_playwright()
        if tok:
            log.info("✓ Lấy CSRF token Vietstock thành công qua Playwright.")
            return tok, cookies
    except Exception as e:
        log.error("Playwright fallback lấy token thất bại: %s", e)
    return "", {}


def _load_existing_ticker_docs(ticker: str) -> Tuple[pd.DataFrame, set[str], Optional[str]]:
    """Đọc CSV hiện có của 1 mã để biết tập URL đã cào và ngày mới nhất (CDC stop condition)."""
    fp = METADATA_DIR / f"{ticker}_documents.csv"
    if not fp.exists():
        return pd.DataFrame(columns=["ticker", "published_date", "title", "document_url"]), set(), None
    try:
        df = pd.read_csv(fp, dtype=str).fillna("")
        for col in ("ticker", "published_date", "title", "document_url"):
            if col not in df.columns:
                df[col] = ""
        df = df[["ticker", "published_date", "title", "document_url"]]
        known_urls = set(u.strip() for u in df["document_url"].tolist() if u.strip())
        valid_dates = [d.strip() for d in df["published_date"].tolist() if len(d.strip()) == 10]
        max_date = max(valid_dates) if valid_dates else None
        return df, known_urls, max_date
    except Exception as e:
        log.warning("Không đọc được file cũ %s: %s", fp.name, e)
        return pd.DataFrame(columns=["ticker", "published_date", "title", "document_url"]), set(), None


async def _fetch_page(
    session: aiohttp.ClientSession,
    token: str,
    ticker: str,
    page_num: int,
    page_size: int = 50,
) -> Optional[List[Dict[str, Any]]]:
    payload = {
        "code": ticker,
        "page": str(page_num),
        "pageSize": str(page_size),
        "__RequestVerificationToken": token,
    }
    headers = {
        "User-Agent": USER_AGENT,
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": f"https://finance.vietstock.vn/{ticker}/tai-chinh.htm",
        "Origin": "https://finance.vietstock.vn",
    }
    for attempt in range(2):
        try:
            async with session.post(DOC_API_URL, data=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=20)) as resp:
                if resp.status != 200:
                    if attempt == 0:
                        await asyncio.sleep(0.5)
                        continue
                    return None
                data = await resp.json(content_type=None)
                return data if isinstance(data, list) else None
        except Exception:
            if attempt == 0:
                await asyncio.sleep(0.5)
    return None


async def _crawl_ticker_incremental(
    session: aiohttp.ClientSession,
    semaphore: asyncio.Semaphore,
    token: str,
    ticker: str,
    max_pages: int = 20,
    delay: float = 0.08,
) -> Tuple[str, int, bool]:
    """Cào tăng dần tài liệu mới cho 1 mã, dừng ngay khi chạm URL đã có hoặc ngày cũ hơn mốc đã cào."""
    existing_df, known_urls, max_known_date = _load_existing_ticker_docs(ticker)
    is_new_ticker = len(known_urls) == 0
    # Nếu là mã đã có lịch sử, chỉ cần tối đa 5 trang incremental; mã hoàn toàn mới lấy tối đa max_pages
    page_cap = max_pages if is_new_ticker else min(max_pages, 5)
    # Lùi nhẹ 7 ngày so với max_known_date để không sót tài liệu công bố muộn
    stop_date_floor = None
    if max_known_date:
        try:
            stop_date_floor = (datetime.strptime(max_known_date, "%Y-%m-%d") - timedelta(days=7)).strftime("%Y-%m-%d")
        except Exception:
            stop_date_floor = None

    new_rows: List[Dict[str, str]] = []
    seen_in_run: set[str] = set()
    ok = False

    async with semaphore:
        for page_num in range(1, page_cap + 1):
            if delay > 0:
                await asyncio.sleep(delay)
            items = await _fetch_page(session, token, ticker, page_num, page_size=50)
            if items is None:
                break
            ok = True
            if not items:
                break

            hit_known = False
            for it in items:
                url = str(it.get("Url") or "").strip()
                title = str(it.get("Title") or "").strip()
                pub_date = parse_vietstock_date(it.get("LastUpdate")) or ""
                if not url or not title:
                    continue
                if url in known_urls:
                    hit_known = True
                    continue
                if url in seen_in_run:
                    continue
                seen_in_run.add(url)
                new_rows.append({
                    "ticker": ticker,
                    "published_date": pub_date,
                    "title": title,
                    "document_url": url,
                })

            total_row = items[0].get("TotalRow", 0) if items else 0
            # Dừng sớm ngay khi đã chạm bài cũ (tiết kiệm >95% số request hàng ngày)
            if not is_new_ticker and hit_known:
                break
            if not is_new_ticker and stop_date_floor:
                page_dates = [parse_vietstock_date(it.get("LastUpdate")) for it in items]
                valid_pd = [d for d in page_dates if d]
                if valid_pd and min(valid_pd) < stop_date_floor:
                    break
            if page_num * 50 >= int(total_row or 0):
                break

    if new_rows:
        METADATA_DIR.mkdir(parents=True, exist_ok=True)
        df_new = pd.DataFrame(new_rows, columns=["ticker", "published_date", "title", "document_url"])
        combined = pd.concat([df_new, existing_df], ignore_index=True)
        combined = combined.drop_duplicates(subset=["document_url"], keep="first")
        combined = combined.sort_values(by="published_date", ascending=False, na_position="last")
        out_path = METADATA_DIR / f"{ticker}_documents.csv"
        combined.to_csv(out_path, index=False, encoding="utf-8-sig")

    return ticker, len(new_rows), ok


async def run_documents_crawler(
    concurrency: int = 10,
    delay: float = 0.08,
    max_pages: int = 20,
    force: bool = False,
    tickers_filter: Optional[List[str]] = None,
) -> int:
    today_str = _today_vn_str()
    checkpoint = _load_checkpoint()
    checked_map: Dict[str, str] = checkpoint.get("checked_on_date") or {}

    if tickers_filter:
        all_tickers = [t.strip().upper() for t in tickers_filter if t.strip()]
    else:
        df_market = get_all_market_tickers(exchanges=("HOSE", "HNX", "HSX"))
        # Chỉ quét các mã cổ phiếu chuẩn (3 ký tự), bỏ qua chứng quyền/trái phiếu không có BCTC trên Vietstock
        raw_tickers = df_market["ticker"].dropna().astype(str).str.strip().str.upper().unique().tolist()
        all_tickers = sorted([t for t in raw_tickers if len(t) == 3 and t.isalpha()])

    if force:
        pending = all_tickers
    else:
        pending = [t for t in all_tickers if checked_map.get(t) != today_str]

    log.info("=" * 65)
    log.info(" CÀO TÀI LIỆU & BÁO CÁO PDF TĂNG DẦN (VIETSTOCK INCREMENTAL CDC)")
    log.info(" Tổng mã: %d | Cần kiểm tra hôm nay (%s): %d | Đã qua checkpoint: %d",
             len(all_tickers), today_str, len(pending), len(all_tickers) - len(pending))
    log.info("=" * 65)

    if not pending:
        log.info("✓ Toàn bộ mã đã được kiểm tra tài liệu trong ngày %s. Bỏ qua.", today_str)
        return 0

    token, cookies = await acquire_vietstock_session()
    if not token:
        log.error("Không lấy được __RequestVerificationToken từ Vietstock. Hủy lượt cào.")
        return 0

    semaphore = asyncio.Semaphore(concurrency)
    connector = aiohttp.TCPConnector(limit=concurrency + 4, ssl=False)
    total_new = 0
    ok_count = 0
    updated_tickers = 0

    async with aiohttp.ClientSession(connector=connector, cookies=cookies) as session:
        # Chạy theo lô 80 mã để lưu checkpoint định kỳ, an toàn nếu bị ngắt giữa chừng
        batch_size = 80
        for i in range(0, len(pending), batch_size):
            batch = pending[i : i + batch_size]
            tasks = [
                _crawl_ticker_incremental(session, semaphore, token, tk, max_pages=max_pages, delay=delay)
                for tk in batch
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            for res in results:
                if isinstance(res, Exception):
                    continue
                tk, n_added, ok = res
                if ok:
                    ok_count += 1
                    checked_map[tk] = today_str
                if n_added > 0:
                    total_new += n_added
                    updated_tickers += 1

            checkpoint["checked_on_date"] = checked_map
            checkpoint["last_crawled_date"] = today_str
            checkpoint["total_new_last_run"] = total_new
            _save_checkpoint(checkpoint)
            log.info("  [%d/%d] Tiến độ kiểm tra: +%d tài liệu mới (%d mã có cập nhật)",
                     min(i + batch_size, len(pending)), len(pending), total_new, updated_tickers)

    log.info("=" * 65)
    log.info("✓ HOÀN TẤT CÀO TÀI LIỆU: +%d tài liệu mới trên %d mã (thành công %d/%d mã)",
             total_new, updated_tickers, ok_count, len(pending))
    log.info("=" * 65)
    return total_new


def run(concurrency: int = 10, delay: float = 0.08, max_pages: int = 20, force: bool = False, tickers: Optional[List[str]] = None) -> int:
    return asyncio.run(
        run_documents_crawler(
            concurrency=concurrency,
            delay=delay,
            max_pages=max_pages,
            force=force,
            tickers_filter=tickers,
        )
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(description="Incremental Corporate Documents Crawler (Medallion Compliant)")
    parser.add_argument("--concurrency", type=int, default=10, help="Số request async đồng thời (mặc định: 10)")
    parser.add_argument("--delay", type=float, default=0.08, help="Độ trễ mỗi request giây (mặc định: 0.08)")
    parser.add_argument("--max-pages", type=int, default=20, help="Số trang tối đa cho mã mới hoàn toàn (mặc định: 20)")
    parser.add_argument("--force", action="store_true", help="Bỏ qua checkpoint hôm nay để quét lại")
    parser.add_argument("--tickers", default="", help="Danh sách mã cách nhau bởi dấu phẩy (tùy chọn, VD: FPT,VCB)")
    args = parser.parse_args()

    tk_list = [t.strip() for t in args.tickers.split(",") if t.strip()] if args.tickers else None
    run(concurrency=args.concurrency, delay=args.delay, max_pages=args.max_pages, force=args.force, tickers=tk_list)
