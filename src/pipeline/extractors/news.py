# -*- coding: utf-8 -*-
"""
Unified Stock News Crawler (CafeF, Vietstock, VnExpress) - Async & Medallion Compliant.

Tính năng:
1. Đồng nhất 1 file cào duy nhất cho cả:
   - Chạy hàng ngày tự động (Airflow DAG): Quét bài mới từ Google News Sitemap & RSS.
   - Tự động phát hiện và cào bù khoảng trống (Auto Gap-Healing): Tự động quét sitemap lịch sử CafeF nếu phát hiện thiếu ngày.
   - Cào lịch sử backfill dài hạn (CLI): python -m pipeline.extractors.news --from 2026-10-04 --to 2026-11-04
2. Bất đồng bộ (Async/Concurrent) với aiohttp + asyncio.Semaphore: Tốc độ cao (~100-200 bài/phút), an toàn, có rate-limiting.
3. Nhận diện mã cổ phiếu siêu tốc (Fast Regex & Relevance Scoring) trên 729 mã sàn HOSE & HNX.
4. Chuẩn Medallion:
   - Extractor chỉ lưu dữ liệu thô JSON vào data/raw/news/json/{source}/dt=YYYY-MM-DD/{nid}.json.
   - Tuyệt đối không mở hay ghi đè vào DuckDB trong bước cào thô.
   - File checkpoint lưu ngoài thư mục data: src/config/checkpoints/news.json.
5. Idempotent: Bỏ qua trong 0.0001s nếu bài viết đã tồn tại trên đĩa.
"""
import asyncio
import hashlib
import json
import logging
import os
import re
import argparse
import calendar
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

VN_TZ = timezone(timedelta(hours=7))


def _now_vn() -> datetime:
    """Trả về thời gian hiện tại theo múi giờ Việt Nam (UTC+7, naive wall-clock)."""
    return datetime.now(VN_TZ).replace(tzinfo=None)


def _parse_iso_to_vn(raw_val: str) -> datetime | None:
    """Parse chuỗi ISO8601 về thời gian chuẩn Việt Nam (UTC+7, naive).
    - Nếu chuỗi có offset (+07:00, Z, +00:00...): quy đổi chính xác sang UTC+7.
    - Nếu chuỗi không có offset (các báo VN thường ghi sẵn giờ VN): giữ nguyên giờ VN.
    """
    if not raw_val:
        return None
    s = str(raw_val).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is not None:
            return dt.astimezone(VN_TZ).replace(tzinfo=None)
        return dt
    except Exception:
        try:
            return datetime.fromisoformat(s[:19])
        except Exception:
            return None
from bs4 import BeautifulSoup
from lxml import etree as lxml_et
import aiohttp
import requests
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")

_SRC_DIR = Path(__file__).resolve().parents[2]
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from pipeline.config import settings, path as cfg_path, get_all_market_tickers, SRC_ROOT

log = logging.getLogger("news_crawler")

# --- Namespaces XML ---
NS_SM   = "http://www.sitemaps.org/schemas/sitemap/0.9"
NS_NEWS = "http://www.google.com/schemas/sitemap-news/0.9"
NS_IMG  = "http://www.google.com/schemas/sitemap-image/1.1"

SITEMAP_INDEX_URL = "https://cafef.vn/sitemap.xml"
GOOGLE_NEWS_SITEMAP = "https://cafef.vn/google-news-sitemap.xml"

# Nguồn tin tức
SOURCES = {
    "cafef_chungkhoan": {
        "sitemap_daily": GOOGLE_NEWS_SITEMAP,
        "rss": "https://cafef.vn/thi-truong-chung-khoan.rss",
        "content_selector": ("div", {"class": re.compile(r"detail-content|article-body|maincontent|contentdetail")}),
        "domain": "cafef.vn",
    },
    "vietstock_chungkhoan": {
        "sitemap_daily": None,
        "rss": "https://vietstock.vn/830/chung-khoan.rss",
        "content_selector": ("div", {"class": re.compile(r"content-detail|article-content|channel-content|pBody|view-detail")}),
        "domain": "vietstock.vn",
    },
    "vnexpress_kinhdoanh": {
        "sitemap_daily": None,
        "rss": "https://vnexpress.net/rss/kinh-doanh.rss",
        "content_selector": ("article", {"class": re.compile(r"fck_detail|sidebar-1|article-detail")}),
        "domain": "vnexpress.net",
    },
}

# Từ khóa lọc URL tài chính & chứng khoán
FINANCE_URL_KEYWORDS: set[str] = {
    "chung-khoan", "co-phieu", "trai-phieu", "thi-truong-chung",
    "khoi-ngoai", "giao-dich", "phien-giao", "vn-index", "vnindex",
    "upcom", "hnx", "hose", "etf", "quy-dau-tu",
    "ngan-hang", "lai-suat", "tin-dung",
    "vietcombank", "vietinbank", "techcombank", "mbbank", "sacombank",
    "tai-chinh", "tien-te", "ty-gia", "ngoai-te",
    "doanh-nghiep", "ket-qua-kinh-doanh", "bao-cao-tai-chinh",
    "loi-nhuan", "doanh-thu", "co-tuc", "phat-hanh", "tang-von",
    "niem-yet", "huy-von", "ipo", "thoai-von",
    "vi-mo", "gdp", "lam-phat", "smart-money", "dau-tu",
    "tai-chinh-quoc-te", "fed",
    "gia-vang", "vang-sjc", "bat-dong-san",
    "dau-mo", "hang-hoa", "nang-luong"
}

# Bộ lọc ngữ cảnh cho các mã dễ nhận diện sai (False Positives)
SENSITIVE_TICKERS: dict[str, list[str]] = {
    'HCM': ['chứng khoán hcm', 'chứng khoán thành phố hồ chí minh', 'hsc', 'cổ phiếu hcm', 'mã hcm', 'chứng khoán tp.hcm'],
    'CEO': ['c.e.o', 'tập đoàn ceo', 'tap doan ceo', 'cổ phiếu ceo', 'co phieu ceo', 
            'mã ceo', 'ma ceo', 'mã ck ceo', 'ceo group', 'bất động sản ceo', 'bds ceo'],
    'GAS': ['cổ phiếu gas', 'co phieu gas', 'mã gas', 'ma gas', 'pv gas', 'pvgas', 
            'tổng công ty khí việt nam', 'tong cong ty khi viet nam'],
    'OIL': ['cổ phiếu oil', 'co phieu oil', 'mã oil', 'ma oil', 'pvoil', 'pv oil', 
            'tổng công ty dầu việt nam', 'tong cong ty dau viet nam'],
    'POM': ['cổ phiếu pom', 'co phieu pom', 'mã pom', 'ma pom', 'thép pomina', 'thep pomina', 'pomina'],
    'V':   ['cổ phiếu v', 'mã v'],
}

CHECKPOINT_DIR = SRC_ROOT / "config" / "checkpoints"
CHECKPOINT_FILE = CHECKPOINT_DIR / "news.json"


def _headers(referer: str = "") -> dict:
    ua = os.getenv("USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36")
    h = {"User-Agent": ua, "Accept-Language": "vi-VN,vi;q=0.9"}
    if referer:
        h["Referer"] = referer
    return h


def _is_finance_url(url: str) -> bool:
    slug = url.lower().replace("https://", "").replace("http://", "").split("?")[0]
    return any(kw in slug for kw in FINANCE_URL_KEYWORDS)


def _load_checkpoint() -> dict:
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    if CHECKPOINT_FILE.exists():
        try:
            with open(CHECKPOINT_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            log.warning("Không đọc được checkpoint file: %s", e)
    return {
        "last_crawled_date": None,
        "completed_sitemaps": [],
        "updated_at": None,
    }


def _save_checkpoint(data: dict):
    CHECKPOINT_DIR.mkdir(parents=True, exist_ok=True)
    data["updated_at"] = datetime.now().isoformat()
    with open(CHECKPOINT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# --- Relevance Score Ticker Detection (Siêu tốc với Compiled Regex) ---
def _build_ticker_detector():
    df_t = get_all_market_tickers()
    universe = sorted(df_t["ticker"].dropna().unique().tolist(), key=len, reverse=True)
    pattern = re.compile(r"\b(" + "|".join(re.escape(t) for t in universe) + r")\b", re.IGNORECASE)
    return universe, pattern

_UNIVERSE, _TICKER_PATTERN = _build_ticker_detector()


def detect_tickers(text: str, universe: list[str] = None) -> list[str]:
    """Trả về danh sách ticker xuất hiện trong văn bản."""
    if not text:
        return []
    matches = _TICKER_PATTERN.findall(text)
    return sorted(list(set(m.upper() for m in matches)))


def detect_tickers_with_score(title: str, body: str, universe: list[str] = None) -> list[tuple[str, float]]:
    """Tính relevance score = (số lần trong title * 3) + (số lần trong body * 1). Cap tại 10.0."""
    full_text = f"{title} {body}"
    matched = detect_tickers(full_text)
    if not matched:
        return []

    title_upper = title.upper()
    body_upper = body.upper()

    results = []
    text_lower = full_text.lower()
    for t in matched:
        # Khử nhiễu cho các mã nhạy cảm (HCM, CEO, GAS, OIL, POM, V...)
        if t in SENSITIVE_TICKERS:
            keywords = SENSITIVE_TICKERS[t]
            if not any(k in text_lower for k in keywords):
                continue

        t_pat = re.compile(rf"\b{re.escape(t)}\b")
        t_count = len(t_pat.findall(title_upper))
        b_count = len(t_pat.findall(body_upper))
        score = min(t_count * 3.0 + b_count * 1.0, 10.0)
        if score > 0:
            results.append((t, round(score, 2)))

    results.sort(key=lambda x: x[1], reverse=True)
    return results


# --- XML & Sitemap Helpers ---
def _parse_xml(content: bytes) -> lxml_et._Element:
    parser = lxml_et.XMLParser(recover=True, encoding="utf-8")
    return lxml_et.fromstring(content, parser=parser)


def _get_sync(url: str, timeout: int = 20) -> bytes | None:
    try:
        r = requests.get(url, headers=_headers(), timeout=timeout)
        r.raise_for_status()
        return r.content
    except Exception as e:
        log.warning("GET thất bại %s: %s", url, e)
        return None


def _get_archive_sitemap_list(date_from: date, date_to: date) -> list[tuple[str, date]]:
    """Lấy danh sách các sub-sitemap 5 ngày/lần từ sitemap.xml của CafeF."""
    content = _get_sync(SITEMAP_INDEX_URL)
    if not content:
        return []
    root = _parse_xml(content)
    result = []
    for child in root:
        loc = child.find(f"{{{NS_SM}}}loc")
        lastmod = child.find(f"{{{NS_SM}}}lastmod")
        if loc is None or not loc.text or "sitemaps-" not in loc.text:
            continue
        url = loc.text.strip()
        lm_date = None
        if lastmod is not None and lastmod.text:
            try:
                lm_date = datetime.fromisoformat(lastmod.text[:10]).date()
            except Exception:
                pass

        bucket_start = None
        bucket_end = None
        m = re.search(r"sitemaps-(\d{4})-(\d{1,2})-(\d{1,2})-(\d{1,2})", url)
        if m:
            y, mo, d1, d2 = int(m.group(1)), int(m.group(2)), int(m.group(3)), int(m.group(4))
            last_day = ((date(y, mo, 28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)).day
            bucket_start = date(y, mo, min(d1, last_day))
            bucket_end = date(y, mo, min(d2, last_day))

        if bucket_start and bucket_end:
            if bucket_start <= date_to and bucket_end >= date_from:
                result.append((url, lm_date or bucket_end))
        elif lm_date and date_from <= lm_date <= date_to + timedelta(days=5):
            result.append((url, lm_date))
    result.sort(key=lambda x: x[1])
    log.info("Tìm thấy %d file sub-sitemap CafeF từ %s đến %s", len(result), date_from, date_to)
    return result


def _parse_sitemap_entries(sitemap_url: str) -> list[dict]:
    """Parse sitemap XML → danh sách bài viết tài chính."""
    content = _get_sync(sitemap_url)
    if not content:
        return []
    root = _parse_xml(content)
    entries = []
    for url_el in root.iter(f"{{{NS_SM}}}url"):
        loc     = url_el.find(f"{{{NS_SM}}}loc")
        img_loc = url_el.find(f"{{{NS_IMG}}}image/{{{NS_IMG}}}loc")
        img_cap = url_el.find(f"{{{NS_IMG}}}image/{{{NS_IMG}}}caption")
        pub_el  = url_el.find(f"{{{NS_NEWS}}}news/{{{NS_NEWS}}}publication_date")
        url = loc.text.strip() if loc is not None and loc.text else ""
        if not url or not _is_finance_url(url):
            continue
        entries.append({
            "url":           url,
            "image_url":     img_loc.text.strip() if img_loc is not None and img_loc.text else "",
            "image_caption": img_cap.text.strip() if img_cap is not None and img_cap.text else "",
            "pub_date_raw":  pub_el.text.strip() if pub_el is not None and pub_el.text else "",
        })
    return entries


def _parse_google_news_sitemap(sitemap_url: str) -> list[dict]:
    """Parse Google News Sitemap cho tin tức nóng hàng ngày."""
    content = _get_sync(sitemap_url)
    if not content:
        return []
    root = _parse_xml(content)
    entries = []
    for url_el in root.iter(f"{{{NS_SM}}}url"):
        loc = url_el.find(f"{{{NS_SM}}}loc")
        pub_el = url_el.find(f".//{{{NS_NEWS}}}publication_date")
        title_el = url_el.find(f".//{{{NS_NEWS}}}title")
        url = loc.text.strip() if loc is not None and loc.text else ""
        if not url or not _is_finance_url(url):
            continue
        entries.append({
            "url": url,
            "title": title_el.text.strip() if title_el is not None and title_el.text else "",
            "pub_date_raw": pub_el.text.strip() if pub_el is not None and pub_el.text else "",
            "image_url": "",
        })
    return entries


def _parse_rss_entries(rss_url: str) -> list[dict]:
    """Parse RSS feed cho Vietstock, VnExpress."""
    import feedparser
    parsed = feedparser.parse(rss_url)
    entries = []
    for e in parsed.entries:
        link = e.get("link", "").strip()
        if not link:
            continue
        title = e.get("title", "").strip()
        summary = ""
        if e.get("summary"):
            summary = BeautifulSoup(e.get("summary", ""), "lxml").get_text(" ", strip=True)
        pub_dt = None
        if getattr(e, "published_parsed", None):
            try:
                # feedparser luôn chuẩn hóa published_parsed về UTC -> quy đổi chính xác sang giờ Việt Nam (UTC+7)
                utc_ts = calendar.timegm(e.published_parsed)
                pub_dt = datetime.fromtimestamp(utc_ts, tz=timezone.utc).astimezone(VN_TZ).replace(tzinfo=None)
            except Exception:
                pass
        entries.append({
            "url": link,
            "title": title,
            "summary": summary,
            "pub_date_raw": pub_dt.isoformat() if pub_dt else "",
            "image_url": "",
        })
    return entries


# --- Lưu trữ JSON chuẩn Medallion ---
def _save_article_json(source_name: str, data: dict, nid: str, pub_dt: datetime) -> Path:
    """Lưu raw JSON: data/raw/news/json/{source}/dt=YYYY-MM-DD/{nid}.json"""
    base = cfg_path("raw") / "news" / "json" / source_name
    dt_str = pub_dt.strftime("dt=%Y-%m-%d")
    folder = base / dt_str
    folder.mkdir(parents=True, exist_ok=True)
    fp = folder / f"{nid}.json"
    with open(fp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
    return fp


def _is_article_crawled(source_name: str, nid: str, pub_dt: datetime | None) -> bool:
    """Kiểm tra nhanh file JSON đã tồn tại trên ổ cứng chưa (không tốn kết nối DB)."""
    base = cfg_path("raw") / "news" / "json" / source_name
    if pub_dt:
        dt_str = pub_dt.strftime("dt=%Y-%m-%d")
        return (base / dt_str / f"{nid}.json").exists()
    # Nếu chưa rõ ngày, kiểm tra trên toàn bộ folder
    return len(list(base.glob(f"*/{nid}.json"))) > 0


def _load_crawled_ids(source_name: str) -> set[str]:
    """Quét một lần toàn bộ news_id đã lưu trên đĩa của một nguồn để chống trùng lặp O(1)."""
    base = cfg_path("raw") / "news" / "json" / source_name
    if not base.exists():
        return set()
    crawled: set[str] = set()
    for folder in base.iterdir():
        if not folder.is_dir():
            continue
        for f in folder.iterdir():
            if f.suffix == ".json":
                crawled.add(f.stem)
    return crawled


# --- Async Article Scraper ---
async def _scrape_article_async(
    session: aiohttp.ClientSession,
    semaphore: asyncio.Semaphore,
    entry: dict,
    content_sel: tuple,
    delay: float = 0.15,
) -> dict | None:
    url = entry["url"]
    async with semaphore:
        await asyncio.sleep(delay)
        try:
            async with session.get(url, headers=_headers(referer="https://cafef.vn/"),
                                   timeout=aiohttp.ClientTimeout(total=20)) as resp:
                if resp.status != 200:
                    return None
                html = await resp.text(errors="replace")
        except Exception as e:
            return None

    soup = BeautifulSoup(html, "lxml")

    # Title
    title = entry.get("title", "")
    if not title:
        h1 = soup.find("h1")
        title = h1.get_text(" ", strip=True) if h1 else ""
    if not title:
        og = soup.find("meta", property="og:title")
        title = og["content"].strip() if og and og.get("content") else ""
    if not title:
        return None

    # Full text extraction with robust fallbacks
    tag, attrs = content_sel
    block = soup.find(tag, attrs)
    full_text = ""
    if block:
        for unwanted in block.find_all(["script", "style", "iframe", "video", "button"]):
            unwanted.decompose()
        full_text = block.get_text(" ", strip=True)

    # Fallback trích xuất đoạn văn cho VnExpress (p.Normal) hoặc Vietstock
    if not full_text or len(full_text) < 80:
        paras = [
            p.get_text(" ", strip=True) for p in soup.select("article p, .fck_detail p, p.Normal, .pBody p, .content-detail p, .detail-content p")
        ]
        paras = [p for p in paras if len(p) > 20 and not re.search(r"video|bình luận|chia sẻ|theo dõi|tải app|copyright|nguồn:", p, re.I)]
        if paras:
            full_text = " ".join(paras)
        elif not full_text:
            all_p = [p.get_text(" ", strip=True) for p in soup.find_all("p") if len(p.get_text(strip=True)) > 25]
            if len(all_p) >= 2:
                full_text = " ".join(all_p)

    clean_ft = (full_text or "").strip()
    # Yêu cầu: Những bài báo nào cào về mà không có full-text (hoặc quá ngắn < 80 ký tự) thì bỏ qua luôn
    if not clean_ft or len(clean_ft) < 80:
        return None

    # Image
    og_img = soup.find("meta", property="og:image")
    image_url = og_img["content"].strip() if og_img and og_img.get("content") else entry.get("image_url", "")

    # Published date (luôn chuẩn hóa về giờ Việt Nam UTC+7, naive wall-clock)
    pub_dt = None
    for attr in ["article:published_time", "datePublished", "pubdate"]:
        tag_m = soup.find("meta", property=attr) or soup.find("meta", attrs={"name": attr})
        if tag_m and tag_m.get("content"):
            pub_dt = _parse_iso_to_vn(tag_m["content"])
            if pub_dt:
                break

    if not pub_dt and entry.get("pub_date_raw"):
        pub_dt = _parse_iso_to_vn(entry["pub_date_raw"])

    # Author
    author = ""
    og_auth = soup.find("meta", property="article:author")
    if og_auth and og_auth.get("content"):
        author = og_auth["content"].strip()
    if not author:
        author_tag = soup.find("p", class_=re.compile(r"author|normal", re.I))
        if author_tag:
            author = author_tag.get_text(strip=True)

    # Category
    category = ""
    bc = soup.select(".breadcrumb a, .bc a, [class*='breadcrumb'] a")
    if len(bc) >= 2:
        category = bc[1].get_text(strip=True)

    summary = entry.get("summary", "")
    if not summary:
        summary = (full_text[:500] + "...") if len(full_text) > 500 else full_text

    return {
        "url":          url,
        "title":        title,
        "summary":      summary,
        "full_text":    full_text,
        "author":       author,
        "published_at": pub_dt.isoformat() if pub_dt else "",
        "image_url":    image_url,
        "category":     category,
        "_pub_dt_obj":  pub_dt,
    }


# --- Trình cào sub-sitemap CafeF (Lịch sử hoặc cào bù) ---
async def _crawl_sitemaps_async(
    sitemap_list: list[tuple[str, date]],
    concurrency: int = 6,
    delay: float = 0.15,
    max_per_sitemap: int | None = None,
) -> int:
    source_name = "cafef_chungkhoan"
    content_sel = SOURCES[source_name]["content_selector"]
    checkpoint = _load_checkpoint()
    completed_sitemaps = set(checkpoint.get("completed_sitemaps", []))

    semaphore = asyncio.Semaphore(concurrency)
    connector = aiohttp.TCPConnector(limit=concurrency + 4, ssl=False)
    timeout = aiohttp.ClientTimeout(total=25)

    total_new = 0

    crawled_ids = _load_crawled_ids(source_name)

    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        for sitemap_url, lm_date in sitemap_list:
            is_recent_bucket = lm_date >= date.today() - timedelta(days=2)
            if sitemap_url in completed_sitemaps and not is_recent_bucket:
                log.info("Bỏ qua sitemap đã cào: %s", sitemap_url.split("/")[-1])
                continue

            log.info("--> Xử lý sitemap: %s (%s)", sitemap_url.split("/")[-1], lm_date)
            entries = _parse_sitemap_entries(sitemap_url)
            if not entries:
                if not is_recent_bucket:
                    completed_sitemaps.add(sitemap_url)
                continue

            if max_per_sitemap:
                entries = entries[:max_per_sitemap]

            # Lọc bỏ bài đã có file trên đĩa (trên mọi thư mục dt=*)
            new_entries = []
            for e in entries:
                nid = hashlib.sha1(e["url"].encode()).hexdigest()
                if nid not in crawled_ids:
                    new_entries.append(e)

            log.info("  %d bài mới cần cào (đã có %d bài trên đĩa)",
                     len(new_entries), len(entries) - len(new_entries))

            if not new_entries:
                if not is_recent_bucket:
                    completed_sitemaps.add(sitemap_url)
                continue

            # Cào đồng thời bằng Semaphore
            tasks = [
                _scrape_article_async(session, semaphore, entry, content_sel, delay)
                for entry in new_entries
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            ok = 0
            for entry, res in zip(new_entries, results):
                if res is None or isinstance(res, Exception):
                    continue

                nid = hashlib.sha1(res["url"].encode()).hexdigest()
                pub_dt = res["_pub_dt_obj"] or datetime(lm_date.year, lm_date.month, lm_date.day)
                detected = detect_tickers_with_score(res["title"], res["full_text"])

                payload = {
                    "news_id": nid,
                    "url": res["url"],
                    "title": res["title"],
                    "summary": res["summary"],
                    "full_text": res["full_text"],
                    "author": res["author"],
                    "published_at": res["published_at"] or pub_dt.isoformat(),
                    "image_url": res["image_url"],
                    "category": res["category"],
                    "source": source_name,
                    "detected_tickers": detected,
                }
                _save_article_json(source_name, payload, nid, pub_dt)
                crawled_ids.add(nid)
                ok += 1

            total_new += ok
            log.info("  ✓ Đã lưu %d bài vào data/raw/news/json/%s", ok, source_name)
            if not is_recent_bucket:
                completed_sitemaps.add(sitemap_url)

            # Cập nhật checkpoint từng bước
            checkpoint["completed_sitemaps"] = list(completed_sitemaps)
            _save_checkpoint(checkpoint)

    return total_new


# --- Trình cào tin tức hàng ngày (Daily Incremental) ---
async def _crawl_daily_sources_async(
    concurrency: int = 4,
    delay: float = 0.2,
    max_per_source: int = 500,
) -> int:
    semaphore = asyncio.Semaphore(concurrency)
    connector = aiohttp.TCPConnector(limit=concurrency + 2, ssl=False)
    timeout = aiohttp.ClientTimeout(total=25)

    total_new = 0

    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        for source_name, cfg_src in SOURCES.items():
            log.info("=== Quét nguồn hàng ngày: %s ===", source_name)
            entries = []

            # 1. Thử lấy từ Google News Sitemap
            if cfg_src["sitemap_daily"]:
                entries = _parse_google_news_sitemap(cfg_src["sitemap_daily"])[:max_per_source]

            # 2. Bổ sung từ RSS feed
            if cfg_src.get("rss"):
                rss_entries = _parse_rss_entries(cfg_src["rss"])
                existing_urls = {e["url"] for e in entries}
                for re_e in rss_entries:
                    if re_e["url"] not in existing_urls:
                        entries.append(re_e)
                        existing_urls.add(re_e["url"])

            entries = entries[:max_per_source]
            log.info("Nguồn %s: tìm thấy %d bài trong feed", source_name, len(entries))

            # Lọc bỏ bài đã có trên đĩa (trên mọi thư mục dt=*)
            crawled_ids = _load_crawled_ids(source_name)
            new_entries = []
            for e in entries:
                nid = hashlib.sha1(e["url"].encode()).hexdigest()
                if nid not in crawled_ids:
                    new_entries.append(e)

            log.info("Nguồn %s: %d bài mới cần cào", source_name, len(new_entries))
            if not new_entries:
                continue

            tasks = [
                _scrape_article_async(session, semaphore, entry, cfg_src["content_selector"], delay)
                for entry in new_entries
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            ok = 0
            for entry, res in zip(new_entries, results):
                if res is None or isinstance(res, Exception):
                    continue

                nid = hashlib.sha1(res["url"].encode()).hexdigest()
                pub_dt = res["_pub_dt_obj"] or _now_vn()
                detected = detect_tickers_with_score(res["title"], res["full_text"])

                payload = {
                    "news_id": nid,
                    "url": res["url"],
                    "title": res["title"],
                    "summary": res["summary"],
                    "full_text": res["full_text"],
                    "author": res["author"],
                    "published_at": res["published_at"] or pub_dt.isoformat(),
                    "image_url": res["image_url"],
                    "category": res["category"],
                    "source": source_name,
                    "detected_tickers": detected,
                }
                _save_article_json(source_name, payload, nid, pub_dt)
                ok += 1

            total_new += ok
            log.info("✓ Nguồn %s: đã cào và lưu %d bài mới", source_name, ok)

    return total_new


def get_latest_news_date(source_name: str = "cafef_chungkhoan") -> date:
    """Xác định ngày cào gần nhất có bài trong thư mục raw."""
    base = cfg_path("raw") / "news" / "json" / source_name
    if not base.exists():
        return date(2016, 1, 1)

    folders = [f.name.replace("dt=", "") for f in base.iterdir() if f.is_dir() and f.name.startswith("dt=")]
    valid_dates = []
    for d in folders:
        try:
            valid_dates.append(date.fromisoformat(d))
        except ValueError:
            pass

    if not valid_dates:
        return date(2016, 1, 1)
    return max(valid_dates)


# --- Hàm thực thi chính (Entry Point) ---
def run(
    date_from: date | None = None,
    date_to: date | None = None,
    concurrency: int = 6,
    delay: float = 0.15,
    auto_heal_gap: bool = True,
):
    """
    Điểm vào duy nhất cho Pipeline Tin tức:
    1. Nếu date_from & date_to được chỉ định: Chạy cào lịch sử CafeF sub-sitemaps cho khoảng ngày đó.
    2. Nếu không chỉ định (Chế độ DAG tự động):
       - Tự động kiểm tra khoảng trống (gap) giữa ngày cào gần nhất và hôm nay.
       - Nếu phát hiện gap > 1 ngày: Tự động gọi cào bù sub-sitemaps lịch sử để khép kín khoảng trống!
       - Sau đó quét feed Google News + RSS hàng ngày cho tất cả các nguồn.
    """
    today = date.today()
    log.info("=" * 65)
    log.info(" BẮT ĐẦU CÀO TIN TỨC CHỨNG KHOÁN (UNIFIED NEWS PIPELINE)")
    log.info("=" * 65)

    # Chế độ 1: Chỉ định khoảng ngày cụ thể (Backfill thủ công)
    if date_from and date_to:
        log.info("Chế độ BACKFILL LỊCH SỬ: %s ➔ %s", date_from, date_to)
        sitemaps = _get_archive_sitemap_list(date_from, date_to)
        if sitemaps:
            total = asyncio.run(_crawl_sitemaps_async(sitemaps, concurrency, delay))
            log.info("Hoàn tất backfill: %d bài mới đã được lưu trữ.", total)
        else:
            log.info("Không có sitemap nào trong khoảng ngày đã chọn.")
        return

    # Chế độ 2: Tự động chạy hàng ngày (Airflow DAG)
    checkpoint = _load_checkpoint()
    last_dt = get_latest_news_date("cafef_chungkhoan")
    log.info("Ngày tin tức gần nhất trên đĩa: %s (Hôm nay: %s)", last_dt, today)

    # Quét bù khoảng trống + cửa sổ 48h lùi lại (Rolling 48h Lookback)
    # Giúp luôn gom đủ các bài đăng buổi tối (18:00–24:00) của ngày hôm trước
    if auto_heal_gap:
        lookback_start = min(last_dt, today - timedelta(days=2))
        if (today - last_dt).days > 1:
            log.warning("⚠️ Phát hiện khoảng trống tin tức từ %s đến %s (%d ngày)!",
                        last_dt, today, (today - last_dt).days)
            log.info("⚡ Tự động kích hoạt cơ chế Auto Gap-Healing qua sitemap lưu trữ...")
        else:
            log.info("🔄 Quét rà soát archive 48h (%s -> %s) để không sót tin tối 18h-24h...",
                     lookback_start, today)
        heal_sitemaps = _get_archive_sitemap_list(lookback_start, today)
        if heal_sitemaps:
            n_healed = asyncio.run(_crawl_sitemaps_async(heal_sitemaps, concurrency, delay))
            log.info("✓ Quét archive & lấp khoảng trống hoàn tất: đã cào bù %d bài viết!", n_healed)

    # Quét cập nhật các bài mới nhất qua Google News Sitemap & RSS (cửa sổ rộng đến 500 bài/nguồn)
    log.info("Tiến hành cập nhật tin tức hàng ngày (Realtime Daily Ingestion)...")
    daily_count = asyncio.run(_crawl_daily_sources_async(concurrency=concurrency, delay=delay))
    log.info("✓ Cập nhật hàng ngày hoàn tất: %d bài mới được nạp.", daily_count)

    # Cập nhật checkpoint ngày kết thúc
    checkpoint["last_crawled_date"] = today.isoformat()
    _save_checkpoint(checkpoint)
    log.info("=" * 65)
    log.info(" HOÀN THÀNH TOÀN BỘ TIẾN TRÌNH CÀO TIN TỨC")
    log.info("=" * 65)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(description="Unified Stock News Crawler - Medallion Compliant")
    parser.add_argument("--from", dest="date_from", default=None, help="Ngày bắt đầu (YYYY-MM-DD)")
    parser.add_argument("--to", dest="date_to", default=None, help="Ngày kết thúc (YYYY-MM-DD)")
    parser.add_argument("--concurrency", type=int, default=8, help="Số kết nối async đồng thời (default: 8)")
    parser.add_argument("--delay", type=float, default=0.15, help="Độ trễ giữa các request giây (default: 0.15)")
    args = parser.parse_args()

    d_from = date.fromisoformat(args.date_from) if args.date_from else None
    d_to = date.fromisoformat(args.date_to) if args.date_to else None

    run(date_from=d_from, date_to=d_to, concurrency=args.concurrency, delay=args.delay)
