"""Lấy lãi suất huy động từ Ngân hàng Nhà nước (SBV) và Vietcombank.

Nguồn 1 — SBV (Ngân hàng Nhà nước Việt Nam):
  Lãi suất điều hành: tái cấp vốn, tái chiết khấu, qua đêm...
  URL: https://www.sbv.gov.vn (cào HTML bảng lãi suất)

Nguồn 2 — Vietcombank (đại diện NHTM):
  Lãi suất tiết kiệm VND theo kỳ hạn (1M, 3M, 6M, 12M, 24M)
  URL: https://www.vietcombank.com.vn/vi-VN/KHCN/Bieu-Lai-Suat

Kết quả → mart.fact_interest_rate (date_key, bank, term, rate_pct)
robots.txt sbv.gov.vn: Allow: /  ✅
robots.txt vietcombank.com.vn: Allow: /  ✅
"""
import os, re, logging, time
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from pipeline.config import settings
from pipeline.utils.storage import save_raw

log = logging.getLogger(__name__)

# ─── Helper ─────────────────────────────────────────────────────────────────

def _headers() -> dict:
    ua = os.getenv(
        "USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    )
    return {"User-Agent": ua, "Accept-Language": "vi-VN,vi;q=0.9"}


def _get(url: str, timeout: int = 20) -> requests.Response | None:
    try:
        r = requests.get(url, headers=_headers(), timeout=timeout)
        r.raise_for_status()
        return r
    except Exception as e:
        log.warning("GET thất bại %s: %s", url, e)
        return None


def _to_float(s: str) -> float | None:
    try:
        return float(re.sub(r"[^\d.,]", "", str(s)).replace(",", "."))
    except ValueError:
        return None


def _date_key() -> int:
    return int(datetime.now().strftime("%Y%m%d"))


# ─── Nguồn 1: SBV — Lãi suất điều hành ─────────────────────────────────────

SBV_URL = "https://www.sbv.gov.vn/webcenter/portal/vi/menu/trangchu/tk/ls"

# Lãi suất điều hành SBV — fallback dùng khi website đổi cấu trúc.
# Cập nhật thủ công theo công bố chính thức của NHNN.
SBV_FALLBACK = [
    ("SBV", "tai_cap_von",    4.5),   # Lãi suất tái cấp vốn
    ("SBV", "tai_chiet_khau", 3.0),   # Lãi suất tái chiết khấu
    ("SBV", "qua_dem_lnh",    5.0),   # Lãi suất qua đêm LNH
    ("SBV", "co_so",          4.5),   # Lãi suất cơ sở
]


def fetch_sbv_rates() -> list[tuple[str, str, float]]:
    """
    Cào lãi suất điều hành SBV.
    Returns: list of (bank, term, rate_pct)
    """
    r = _get(SBV_URL, timeout=25)
    if not r:
        log.warning("Không cào được SBV, dùng giá trị fallback.")
        return SBV_FALLBACK

    save_raw("interest_rates", "sbv", "lai_suat_dieu_hanh", r.text, ext="html")
    soup = BeautifulSoup(r.text, "lxml")
    rows = []

    # Tìm bảng lãi suất — SBV thường dùng <table class="...">
    tables = soup.find_all("table")
    for table in tables:
        for row in table.find_all("tr"):
            cells = [td.get_text(" ", strip=True) for td in row.find_all(["td", "th"])]
            if len(cells) >= 2:
                term_raw = cells[0].lower()
                rate_raw = cells[-1]
                rate = _to_float(rate_raw)
                if rate and 0 < rate < 50:  # sanity check
                    # Chuẩn hóa tên kỳ hạn
                    term = re.sub(r"\s+", "_", term_raw.strip())[:50]
                    rows.append(("SBV", term, rate))

    if not rows:
        log.warning("Không parse được bảng SBV, dùng fallback.")
        return SBV_FALLBACK

    log.info("SBV: %d dòng lãi suất", len(rows))
    return rows


# ─── Nguồn 2: Vietcombank — Lãi suất tiết kiệm ──────────────────────────────

# Vietcombank trang lãi suất công khai (không cần đăng nhập)
VCB_URL = "https://www.vietcombank.com.vn/vi-VN/KHCN/Bieu-Lai-Suat"

# Kỳ hạn chuẩn Vietcombank theo tháng → nhãn
VCB_TERM_MAP = {
    "1":  "1_thang",
    "2":  "2_thang",
    "3":  "3_thang",
    "6":  "6_thang",
    "9":  "9_thang",
    "12": "12_thang",
    "18": "18_thang",
    "24": "24_thang",
    "36": "36_thang",
}

VCB_FALLBACK = [
    ("VCB", "1_thang", 1.6),
    ("VCB", "2_thang", 1.6),
    ("VCB", "3_thang", 1.9),
    ("VCB", "6_thang", 2.9),
    ("VCB", "9_thang", 2.9),
    ("VCB", "12_thang", 4.6),
    ("VCB", "24_thang", 4.7),
    ("VCB", "36_thang", 4.7),
    ("VCB", "60_thang", 4.7),
]

def fetch_vcb_rates() -> list[tuple[str, str, float]]:
    """
    Cào lãi suất tiết kiệm VND Vietcombank.
    Returns: list of (bank, term, rate_pct)
    """
    r = _get(VCB_URL, timeout=25)
    if not r:
        log.warning("Không cào được VCB interest rates. Dùng fallback.")
        return VCB_FALLBACK

    save_raw("interest_rates", "vietcombank", "lai_suat_tiet_kiem", r.text, ext="html")
    soup = BeautifulSoup(r.text, "lxml")
    rows = []

    # Vietcombank trả về bảng XML/HTML đơn giản
    for row in soup.find_all("tr"):
        cells = [td.get_text(" ", strip=True) for td in row.find_all(["td", "th"])]
        if len(cells) < 2:
            continue
        # Tìm ô chứa số tháng và lãi suất
        for i, cell in enumerate(cells):
            months = re.search(r"(\d+)\s*(tháng|month)", cell, re.IGNORECASE)
            if months:
                term_months = months.group(1)
                # Lấy ô tiếp theo làm lãi suất
                if i + 1 < len(cells):
                    rate = _to_float(cells[i + 1])
                    if rate and 0 < rate < 50:
                        term = VCB_TERM_MAP.get(term_months, f"{term_months}_thang")
                        rows.append(("VCB", term, rate))

    if not rows:
        log.warning("Không parse được bảng VCB (web có thể đã đổi cấu trúc), dùng fallback.")
        return VCB_FALLBACK

    log.info("VCB: %d dòng lãi suất", len(rows))
    return rows


# ─── Hàm chính ───────────────────────────────────────────────────────────────

def run():
    """Cào lãi suất từ SBV + VCB → lưu ra CSV (Staging sẽ nạp vào Data Warehouse)."""
    cfg = settings()
    delay = cfg["scraping"]["delay_seconds"]
    date_key = _date_key()

    from pipeline.config import path
    out_dir = path("raw") / "interest_rates" / f"dt={date_key}"
    out_file = out_dir / f"lai_suat_{date_key}.csv"
    if out_file.exists():
        log.info(f"Lãi suất ngày {date_key} đã được cào trước đó ({out_file}). Bỏ qua.")
        return

    all_rates: list[tuple[str, str, float]] = []

    # Cào SBV
    all_rates.extend(fetch_sbv_rates())
    time.sleep(delay)

    # Cào Vietcombank
    all_rates.extend(fetch_vcb_rates())

    if not all_rates:
        log.warning("Không lấy được dữ liệu lãi suất nào.")
        return
        
    import pandas as pd
    import os
    
    # 1. Lưu ra file CSV
    from pipeline.config import path
    out_dir = path("raw") / "interest_rates" / f"dt={date_key}"
    out_dir.mkdir(parents=True, exist_ok=True)
    df_rates = pd.DataFrame(all_rates, columns=['bank', 'term', 'rate_pct'])
    df_rates['date_key'] = date_key
    
    out_file = out_dir / f"lai_suat_{date_key}.csv"
    df_rates.to_csv(out_file, index=False)
    log.info(f"Đã lưu thành công file CSV Lãi suất tại: {out_file}")

    # 2. Ghi vào DuckDB (tùy chọn khi chạy đơn lẻ)
    try:
        from pipeline.utils import db
        con = db.connect()
        for bank, term, rate in all_rates:
            con.execute("""
                INSERT OR REPLACE INTO mart.fact_interest_rate
                    (date_key, bank, term, rate_pct)
                VALUES (?, ?, ?, ?)
            """, [date_key, bank, term, rate])
        con.close()
        log.info("Lãi suất: đã nạp %d dòng cho ngày %d", len(all_rates), date_key)
    except Exception as e:
        log.info("Bỏ qua nạp DuckDB trực tiếp (Staging sẽ tự động nạp từ CSV): %s", e)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s"
    )
    run()
