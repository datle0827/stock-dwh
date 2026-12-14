# -*- coding: utf-8 -*-
"""
Backend service script cho Dashboard News & Document Search Engine.
Hỗ trợ tìm kiếm tin tức thị trường (178k+) và kho tài liệu PDF/công bố thông tin doanh nghiệp (223k+),
lọc theo mã cổ phiếu, phân loại tài liệu, năm tài chính, kỳ báo cáo, và đọc dữ liệu từ Lakehouse Delta Lake.
Tối ưu hóa:
  - Cân bằng độ liên quan (Title/Summary match) với hàm phạt thời gian (Recency Decay Penalty).
  - Khởi tạo kết nối in-memory chuyên biệt (Targeted Delta Mount), giảm thời gian nạp từ 3.4s -> 0.18s.
  - Phân trang siêu tốc với Single-Pass Temp Table khi tìm kiếm từ khóa.
  - Cache thống kê bộ lọc (Dropdown filter metadata cache) để tránh quét trùng lặp.
"""
import os
import sys
import time
import json
import re
import datetime
import argparse
from pathlib import Path

# Đảm bảo UTF-8 cho stdout trên mọi nền tảng
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

import duckdb

DOC_TYPE_LABELS = {
    "BCTC": "Báo cáo tài chính",
    "NQ_HDQT": "Nghị quyết HĐQT",
    "BCTN": "Báo cáo thường niên",
    "BCTHQT": "Báo cáo quản trị",
    "GIAI_TRINH": "Giải trình KQKD",
    "NQ_DHDCD": "Đại hội cổ đông",
    "DIEU_LE": "Điều lệ & Quy chế",
    "BCB": "Bản cáo bạch",
    "OTHER": "Công bố khác",
}

PERIOD_LABELS = {
    "FY": "Cả năm (FY)",
    "6T": "Bán niên (6T)",
    "Q1": "Quý 1",
    "Q2": "Quý 2",
    "Q3": "Quý 3",
    "Q4": "Quý 4",
    "9T": "9 tháng",
}

def _strip_leading_title(text: str, title: str = "") -> str:
    if not text or not title:
        return text
    t = text.strip()
    ct = title.strip()
    for _ in range(2):
        if ct and t.lower().startswith(ct.lower()):
            t = t[len(ct):].lstrip(" \t\n-:–—.|…")
        else:
            break
    return t


def clean_news_text(text: str, title: str = "", preserve_breaks: bool = False) -> str:
    """
    Loại bỏ toàn diện rác / boilerplate crawler (CafeF, Vietstock, VnExpress):
    - Tiêu đề lặp lại đầu bài, header tác giả/ngày giờ/Chia sẻ, dấu thời gian tương đối + ISO
    - Hộp tin liên quan giữa sapo và thân bài ('DD-MM-YYYY ... TIN MỚI')
    - Widget mã cổ phiếu nội tuyến ('XXX: Giá hiện tại Thay đổi Xem hồ sơ doanh nghiệp')
    - Chân trang Copy link / Từ khóa / Cùng chuyên mục / Lịch ngày / FILI / Các kênh đầu tư / Poll
    - Chú thích ảnh mồ côi khi bài gốc có ảnh giữa bài ('(Ảnh minh họa)', '- Ảnh: BTC', 'Ảnh: ...')
    """
    if not text:
        return ""
    t = str(text).replace("\u00a0", " ").strip()
    if not t:
        return ""

    ct = title.strip() if title else ""
    if ct:
        t = _strip_leading_title(t, ct)

    # CafeF top author/date/category/share header
    t = re.sub(
        r"^(?:Theo\s+|Thực hiện:\s*)?[^|]{0,75}\|\s*\d{2}[-/]\d{2}[-/]\d{4}(?:\s*[-–—]\s*\d{1,2}:\d{2}(?:\s*[AP]M)?)?\s*\|\s*[^|]{2,60}?\s*Chia sẻ\s*",
        "",
        t,
        flags=re.IGNORECASE,
    )
    t = re.sub(
        r"^(?:Theo\s+|Thực hiện:\s*)?[^|]{0,75}\|\s*\d{2}[-/]\d{2}[-/]\d{4}(?:\s*[-–—]\s*\d{1,2}:\d{2}(?:\s*[AP]M)?)?\s*\|[^|]*$",
        "",
        t,
        flags=re.IGNORECASE,
    )

    # Vietstock relative + ISO timestamp + second duplicate title
    t = re.sub(
        r"^(?:\d+\s+(?:phút|giờ|ngày|tuần|tháng)\s+trước\s+)?\d{2}[-/]\d{2}[-/]\d{4}\s+\d{1,2}:\d{2}(?::\d{2})?(?:\+07:00)?\s*",
        "",
        t,
        flags=re.IGNORECASE,
    )
    if ct:
        t = _strip_leading_title(t, ct)

    # CafeF inline stock quote widget anywhere
    t = re.sub(
        r"(?:^|\s)[A-Z0-9&/]{2,8}:\s*Giá hiện tại\s*Thay đổi\s*Xem hồ sơ doanh nghiệp(?:\s*TIN MỚI)?\s*",
        " ",
        t,
        flags=re.IGNORECASE,
    )

    # CafeF related-news box between sapo and body
    brk = "\n" if preserve_breaks else " "
    t = re.sub(r"(?:^|\s)\d{2}-\d{2}-\d{4}\s+[\s\S]{10,750}?\bTIN MỚI\b\s*", brk, t, flags=re.IGNORECASE)
    t = re.sub(r"(?<=[.!?…”\"])\s+\d{2}-\d{2}-\d{4}\s+[\s\S]*$", "", t)
    t = re.sub(r"(?:^|\s)(?:TIN MỚI|TIN NHANH|TIN VẮN|TIN NÓNG)\s*[-:–•|]?\s*", " ", t, flags=re.IGNORECASE)

    # CafeF footer junk
    t = re.sub(
        r"\s*(?:Copy\s+link\b|Link\s+bài\s+gốc\b|Lấy\s+link!|Từ\s+[Kk]hóa\s*:|CÙNG\s+CHUYÊN\s+MỤC\b|Xem\s+theo\s+ngày\b|\bNgày(?:\s+\d{1,2}){5,31}\s+Tháng\b)[\s\S]*$",
        "",
        t,
        flags=re.IGNORECASE,
    )

    # Vietstock footer widgets / poll / FILI / Các kênh đầu tư / SEO tags
    # (Case-sensitive for 'Các kênh đầu tư' to never cut prose like "các kênh đầu tư tài chính")
    t = re.sub(
        r"\s*(?:2 phiên\s+3 phiên\s+4 phiên[\s\S]*?|Bạn dự báo hôm nay[\s\S]*?)?FILI\s*[-–—]\s*\d{1,2}:\d{2}\s+\d{2}/\d{2}/\d{4}[\s\S]*$",
        "",
        t,
        flags=re.IGNORECASE,
    )
    t = re.sub(
        r"\s*Các kênh đầu tư\s+[A-ZĐÁÀẢÃẠÂẤẦẨẪẬĂẮẰẲẴẶÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸ][\s\S]*?(?:\d+\s+(?:phút|giờ|ngày)\s+trước)[\s\S]*$",
        "",
        t,
    )
    t = re.sub(r"\s*(?:Tin liên quan\s*:|Bài viết liên quan\s*:)[\s\S]*$", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*2 phiên\s+3 phiên\s+4 phiên\s+5 phiên\s+Giao dịch nhiều[\s\S]*$", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*Bạn dự báo hôm nay\s*\([^)]+\)\s*thị trường sẽ ra sao\?[\s\S]*$", "", t, flags=re.IGNORECASE)

    # Duplicated trailing byline
    t = re.sub(r"(?<=[.!?…”\"])\s+(?:Thực hiện:\s*|Theo\s+)?[^.!?\n]{2,80}\s+Theo\s+[^.!?\n]{2,50}$", "", t, flags=re.IGNORECASE)
    t = re.sub(r"(?<=[.!?…”\"])\s+Theo\s+[^.!?\n]{2,60}$", "", t, flags=re.IGNORECASE)

    # Orphan mid-article photo captions & credits
    t = re.sub(
        r"(?:^|(?<=[.!?…”\"\n]))\s*[^.!?\n]{0,240}?\s*\((?:Ảnh|Hình|Minh họa|Nguồn ảnh)[^)]{0,80}\)\.?\s*",
        brk,
        t,
        flags=re.IGNORECASE,
    )
    credit_tok = (
        r"(?:[a-z0-9.-]+\.(?:vn|com|net|org)(?:/[^\s.,;]+)?|"
        r"[A-ZĐÁÀẢÃẠÂẤẦẨẪẬĂẮẰẲẴẶÉÈẺẼẸÊẾỀỂỄỆÍÌỈĨỊÓÒỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÚÙỦŨỤƯỨỪỬỮỰÝỲỶỸ][\w/.-]*|"
        r"tỉnh|thành|phố|công|an|báo|nhân|vật|cung|cấp|tư|liệu|minh|họa|và|theo|từ|của|hợp|tác|học|thuật|diễn|đàn|[-–—])"
    )
    t = re.sub(
        rf"(?:^|(?<=[.!?…”\"\n]))\s*[^.!?\n]{{0,240}}?(?:\s*[-–—]\s*|[.!?]\s+|\s+Theo\s+|\n|^)[Ảả]nh(?:\s+minh\s+họa)?\s*:\s*{credit_tok}(?:\s+{credit_tok}){{0,8}}\.?\s*",
        brk,
        t,
    )
    t = re.sub(r"\s*\((?:Ảnh|Hình|Minh họa|Nguồn ảnh)[^)]{0,80}\)\.?\s*", brk, t, flags=re.IGNORECASE)
    t = re.sub(
        rf"(?:\s*[-–—]\s*|\s+|^)[Ảả]nh(?:\s+minh\s+họa)?\s*:\s*{credit_tok}(?:\s+{credit_tok}){{0,8}}\.?\s*",
        brk,
        t,
    )

    # Punctuation & quote spacing
    t = re.sub(r"[ \t]+([,.;:!?…])", r"\1", t)
    t = re.sub(r"([“‘(])[ \t]+", r"\1", t)
    t = re.sub(r"[ \t]+([”’)])", r"\1", t)

    if preserve_breaks:
        lines = [re.sub(r"[ \t]{2,}", " ", ln).strip() for ln in t.split("\n")]
        return "\n".join(ln for ln in lines if ln)
    return re.sub(r"\s+", " ", t).strip()

def get_project_root() -> Path:
    script_dir = Path(os.path.dirname(os.path.abspath(__file__)))
    candidate = script_dir.parent.parent
    if (candidate / "data").is_dir():
        return candidate
    return Path("D:/Downloads/stock-dwh")

def get_db_path():
    candidate_paths = [
        Path("data/warehouse/vn30.duckdb"),
        Path("../../data/warehouse/vn30.duckdb"),
        Path("D:/Downloads/stock-dwh/data/warehouse/vn30.duckdb"),
    ]
    for p in candidate_paths:
        if p.exists():
            return str(p.resolve())
    return "data/warehouse/vn30.duckdb"

def get_search_lakehouse_con(mode="news"):
    """
    Tạo kết nối DuckDB in-memory chuyên biệt cho Search Engine,
    chỉ nạp đúng các bảng Delta Lake cần thiết (news hoặc document),
    tiết kiệm >90% thời gian mount so với việc scan toàn bộ 35 bảng Lakehouse.
    """
    project_root = get_project_root()
    gold_path = project_root / "data" / "lakehouse" / "gold"
    
    con = duckdb.connect()
    con.execute("SET threads=4; SET preserve_insertion_order=false;")
    try:
        con.execute("LOAD delta;")
    except Exception:
        try:
            con.execute("INSTALL delta; LOAD delta;")
        except Exception:
            pass
        
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")
    
    if mode == "document":
        p_doc = (gold_path / "fact_documents").as_posix()
        if os.path.exists(p_doc):
            con.execute(f"CREATE OR REPLACE VIEW mart.fact_documents AS SELECT * FROM delta_scan('{p_doc}');")
            return con
    else:
        p_news = (gold_path / "fact_news").as_posix()
        p_bridge = (gold_path / "bridge_news_ticker").as_posix()
        p_stock = (gold_path / "fact_stock_price").as_posix()
        if os.path.exists(p_news) and os.path.exists(p_bridge):
            con.execute(f"CREATE OR REPLACE VIEW mart.fact_news AS SELECT * FROM delta_scan('{p_news}');")
            con.execute(f"CREATE OR REPLACE VIEW mart.bridge_news_ticker AS SELECT * FROM delta_scan('{p_bridge}');")
            if os.path.exists(p_stock):
                con.execute(f"CREATE OR REPLACE VIEW mart.fact_stock_price AS SELECT * FROM delta_scan('{p_stock}');")
            return con

    # Fallback nếu đường dẫn cục bộ chưa tìm thấy
    try:
        if str(project_root) not in sys.path:
            sys.path.insert(0, str(project_root))
        from pipeline.lakehouse.catalog import get_lakehouse_con
        return get_lakehouse_con(in_memory=True)
    except Exception:
        return duckdb.connect(get_db_path(), read_only=True)

# ═════════════════════════════════════════════════════════════════════════════
# METADATA CACHE HELPERS (Dành cho Filter Dropdown)
# ═════════════════════════════════════════════════════════════════════════════

def get_news_filter_meta(con):
    cache_file = Path(os.path.dirname(os.path.abspath(__file__))) / ".cache_news_filters.json"
    if cache_file.exists():
        try:
            mtime = cache_file.stat().st_mtime
            if time.time() - mtime < 3600 * 6:  # Cache 6 giờ
                return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    try:
        source_rows = con.execute("""
            SELECT source, count(*) 
            FROM mart.fact_news 
            WHERE source IS NOT NULL 
            GROUP BY source 
            ORDER BY count(*) DESC
        """).fetchall()
        sources_data = [{"name": s[0], "count": s[1]} for s in source_rows]

        top_ticker_rows = con.execute("""
            SELECT ticker, count(*) 
            FROM mart.bridge_news_ticker 
            GROUP BY ticker 
            ORDER BY count(*) DESC 
            LIMIT 15
        """).fetchall()
        top_tickers_data = [{"ticker": t[0], "count": t[1]} for t in top_ticker_rows]

        result = {"sources": sources_data, "topTickers": top_tickers_data}
        try:
            cache_file.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
        return result
    except Exception:
        return {"sources": [], "topTickers": []}

def get_document_filter_meta(con):
    cache_file = Path(os.path.dirname(os.path.abspath(__file__))) / ".cache_doc_filters.json"
    if cache_file.exists():
        try:
            mtime = cache_file.stat().st_mtime
            if time.time() - mtime < 3600 * 6:  # Cache 6 giờ
                return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    try:
        doc_type_rows = con.execute("""
            SELECT doc_type, count(*) 
            FROM mart.fact_documents 
            WHERE doc_type IS NOT NULL 
            GROUP BY 1 ORDER BY 2 DESC
        """).fetchall()
        doc_types_data = [
            {"code": dt[0], "label": DOC_TYPE_LABELS.get(dt[0], dt[0]), "count": dt[1]}
            for dt in doc_type_rows
        ]

        year_rows = con.execute("""
            SELECT fiscal_year, count(*) 
            FROM mart.fact_documents 
            WHERE fiscal_year BETWEEN 2010 AND 2026 
            GROUP BY 1 ORDER BY 1 DESC
        """).fetchall()
        years_data = [{"year": y[0], "count": y[1]} for y in year_rows]

        period_rows = con.execute("""
            SELECT fiscal_period, count(*) 
            FROM mart.fact_documents 
            WHERE fiscal_period IS NOT NULL 
            GROUP BY 1 ORDER BY 2 DESC
        """).fetchall()
        periods_data = [
            {"code": p[0], "label": PERIOD_LABELS.get(p[0], p[0]), "count": p[1]}
            for p in period_rows
        ]

        top_ticker_rows = con.execute("""
            SELECT ticker, count(*) 
            FROM mart.fact_documents 
            WHERE ticker IS NOT NULL 
            GROUP BY 1 ORDER BY 2 DESC 
            LIMIT 15
        """).fetchall()
        top_tickers_data = [{"ticker": t[0], "count": t[1]} for t in top_ticker_rows]

        result = {
            "docTypes": doc_types_data,
            "years": years_data,
            "periods": periods_data,
            "topTickers": top_tickers_data
        }
        try:
            cache_file.write_text(json.dumps(result, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass
        return result
    except Exception:
        return {"docTypes": [], "years": [], "periods": [], "topTickers": []}

# ═════════════════════════════════════════════════════════════════════════════
# 1. NEWS FUNCTIONS & PRICE IMPACT ENGINE
# ═════════════════════════════════════════════════════════════════════════════

def compute_impact_from_rows(rows, pub_at_str, ticker):
    """
    Tính toán định lượng phản ứng thị giá của cổ phiếu xung quanh thời điểm ra tin.
    Đo lường biến động tại phiên T0, T+1, T+3 (hàng về), T+5 (1 tuần) kèm khối lượng và timeline.
    """
    if not rows or len(rows) < 2:
        return None
    try:
        raw_dt = str(pub_at_str).strip()
        pub_key = int(raw_dt[:10].replace('-', ''))
        hour = 0
        if len(raw_dt) >= 13 and raw_dt[10] in (' ', 'T'):
            hour = int(raw_dt[11:13])
    except Exception:
        return None

    # Xác định phiên phản ứng T0:
    # Nếu tin ra sau 15h00 (đóng cửa), phiên phản ứng đầu tiên là phiên tiếp theo
    t0_idx = None
    if hour >= 15:
        for idx, r in enumerate(rows):
            if r[0] > pub_key:
                t0_idx = idx
                break
    else:
        for idx, r in enumerate(rows):
            if r[0] >= pub_key:
                t0_idx = idx
                break

    if t0_idx is None:
        t0_idx = len(rows) - 1

    base_idx = max(0, t0_idx - 1)
    base_row = rows[base_idx]
    base_close = base_row[4]
    if base_close <= 0:
        return None

    w_start = max(0, t0_idx - 2)
    w_end = min(len(rows), t0_idx + 6)
    window = rows[w_start:w_end]

    t0_row = rows[t0_idx]
    t0_close = t0_row[4]
    chg_t0 = round((t0_close - base_close) / base_close * 100, 2)

    t1_row = rows[t0_idx + 1] if t0_idx + 1 < len(rows) else None
    t3_row = rows[t0_idx + 3] if t0_idx + 3 < len(rows) else None
    t5_row = rows[t0_idx + 5] if t0_idx + 5 < len(rows) else None

    chg_t1 = round((t1_row[4] - base_close) / base_close * 100, 2) if t1_row else None
    chg_t3 = round((t3_row[4] - base_close) / base_close * 100, 2) if t3_row else None
    chg_t5 = round((t5_row[4] - base_close) / base_close * 100, 2) if t5_row else None

    # Khối lượng T0 so với trung bình 5 phiên trước đó
    pre_vols = [r[5] for r in rows[max(0, t0_idx - 5):t0_idx] if r[5] and r[5] > 0]
    avg_pre_vol = sum(pre_vols) / len(pre_vols) if pre_vols else 0
    vol_surge = round(t0_row[5] / avg_pre_vol, 2) if avg_pre_vol > 0 else 1.0

    eval_metric = chg_t3 if chg_t3 is not None else (chg_t1 if chg_t1 is not None else chg_t0)
    if eval_metric >= 5.0:
        verdict = f"Bứt phá mạnh (+{eval_metric}%)"
        tone = "bullish_strong"
    elif eval_metric >= 1.5:
        verdict = f"Tăng tích cực (+{eval_metric}%)"
        tone = "bullish"
    elif eval_metric <= -5.0:
        verdict = f"Bán tháo ({eval_metric}%)"
        tone = "bearish_strong"
    elif eval_metric <= -1.5:
        verdict = f"Điều chỉnh ({eval_metric}%)"
        tone = "bearish"
    else:
        verdict = f"Trung tính ({eval_metric:+0.2f}%)"
        tone = "neutral"

    timeline = []
    for r in window:
        dk = r[0]
        dk_str = str(dk)
        c = r[4]
        v = r[5]
        offset = rows.index(r) - t0_idx
        pct = round((c - base_close) / base_close * 100, 2)
        timeline.append({
            'date_key': dk,
            'date': f"{dk_str[6:8]}/{dk_str[4:6]}",
            'full_date': f"{dk_str[6:8]}/{dk_str[4:6]}/{dk_str[0:4]}",
            'close': c,
            'volume': v,
            'offset': offset,
            'change_pct': pct,
            'is_event': (offset == 0)
        })

    return {
        'ticker': ticker,
        'base_price': base_close,
        'base_date': base_row[0],
        't0_price': t0_close,
        't0_date': t0_row[0],
        'chg_t0': chg_t0,
        'chg_t1': chg_t1,
        'chg_t3': chg_t3,
        'chg_t5': chg_t5,
        'vol_t0': t0_row[5],
        'vol_surge': vol_surge,
        'verdict': verdict,
        'tone': tone,
        'timeline': timeline
    }

def batch_calc_price_impact(con, items):
    """
    Tính nhanh tác động giá cho danh sách tin tức trong trang bằng một truy vấn gộp (Single-Pass Batch).
    """
    try:
        ticker_set = set()
        dates = []
        for it in items:
            for t in (it.get("tickers") or [])[:4]:
                ticker_set.add(t)
            pub = it.get("published_at")
            if pub:
                try:
                    raw_dt = str(pub).strip()[:10].replace('-', '')
                    dates.append(int(raw_dt))
                except Exception:
                    pass

        if not ticker_set or not dates:
            for it in items:
                it["price_impacts"] = {}
            return

        min_date = min(dates)
        max_date = max(dates)
        try:
            dt_min = datetime.datetime.strptime(str(min_date), '%Y%m%d') - datetime.timedelta(days=25)
            dt_max = datetime.datetime.strptime(str(max_date), '%Y%m%d') + datetime.timedelta(days=25)
            start_k = int(dt_min.strftime('%Y%m%d'))
            end_k = int(dt_max.strftime('%Y%m%d'))
        except Exception:
            start_k = min_date - 100
            end_k = max_date + 100

        tickers_list = list(ticker_set)
        placeholders = ','.join(['?'] * len(tickers_list))
        q = f"""
            SELECT ticker, date_key, open, high, low, close, volume 
            FROM mart.fact_stock_price 
            WHERE ticker IN ({placeholders}) AND date_key BETWEEN ? AND ? 
            ORDER BY ticker, date_key ASC
        """
        rows = con.execute(q, tickers_list + [start_k, end_k]).fetchall()
        by_ticker = {}
        for r in rows:
            t = r[0]
            if t not in by_ticker:
                by_ticker[t] = []
            by_ticker[t].append((r[1], r[2], r[3], r[4], r[5], r[6]))

        for it in items:
            pub = it.get("published_at")
            it_impacts = {}
            for t in (it.get("tickers") or [])[:4]:
                t_rows = by_ticker.get(t)
                if t_rows:
                    res = compute_impact_from_rows(t_rows, pub, t)
                    if res:
                        it_impacts[t] = {
                            "ticker": res["ticker"],
                            "chg_t0": res["chg_t0"],
                            "chg_t1": res.get("chg_t1", 0.0),
                            "chg_t3": res["chg_t3"],
                            "chg_t5": res["chg_t5"],
                            "verdict": res["verdict"],
                            "tone": res["tone"],
                            "t0_price": res["t0_price"],
                            "base_price": res["base_price"],
                            "vol_t0": res.get("vol_t0", 0),
                            "vol_surge": res.get("vol_surge", 1.0),
                            "timeline": res.get("timeline", [])
                        }
            it["price_impacts"] = it_impacts
    except Exception:
        for it in items:
            if "price_impacts" not in it:
                it["price_impacts"] = {}

def fetch_single_article(con, article_id):
    row = con.execute("""
        SELECT 
            news_id, title, summary, source, url, 
            CAST(published_at AS VARCHAR), image_url, category, full_text, raw_file_path
        FROM mart.fact_news 
        WHERE news_id = ?
    """, [article_id]).fetchone()

    if not row:
        return {"error": f"Không tìm thấy bài viết với ID: {article_id}"}

    # Lấy các mã liên quan
    tickers = [
        r[0] for r in con.execute(
            "SELECT ticker FROM mart.bridge_news_ticker WHERE news_id = ?", [article_id]
        ).fetchall()
    ]

    nid, title, summary, source, url, pub_at, img, cat, ft_val, raw_path = row
    clean_title = clean_news_text(title or "")
    full_text = clean_news_text(ft_val or summary or "", title=clean_title, preserve_breaks=True)
    summary = clean_news_text(summary or "", title=clean_title)
    title = clean_title

    # Tính chi tiết tác động giá cho từng mã cổ phiếu liên quan
    price_impacts = {}
    if tickers and pub_at:
        try:
            raw_dt = str(pub_at).strip()[:10].replace('-', '')
            dt_pub = datetime.datetime.strptime(raw_dt, '%Y%m%d')
            start_k = int((dt_pub - datetime.timedelta(days=25)).strftime('%Y%m%d'))
            end_k = int((dt_pub + datetime.timedelta(days=30)).strftime('%Y%m%d'))
            placeholders = ','.join(['?'] * len(tickers))
            q = f"""
                SELECT ticker, date_key, open, high, low, close, volume 
                FROM mart.fact_stock_price 
                WHERE ticker IN ({placeholders}) AND date_key BETWEEN ? AND ? 
                ORDER BY ticker, date_key ASC
            """
            rows = con.execute(q, tickers + [start_k, end_k]).fetchall()
            by_ticker = {}
            for r in rows:
                t = r[0]
                if t not in by_ticker:
                    by_ticker[t] = []
                by_ticker[t].append((r[1], r[2], r[3], r[4], r[5], r[6]))

            for t in tickers:
                if t in by_ticker:
                    imp = compute_impact_from_rows(by_ticker[t], pub_at, t)
                    if imp:
                        price_impacts[t] = imp
        except Exception:
            pass

    return {
        "id": nid,
        "title": title or "",
        "summary": summary or "",
        "source": source or "",
        "raw_source": source or "",
        "url": url or "",
        "published_at": str(pub_at) if pub_at else "",
        "image_url": img or "",
        "category": cat or "",
        "tickers": tickers,
        "raw_file_path": raw_path or "",
        "full_text": full_text,
        "price_impacts": price_impacts
    }

def fetch_news_list(con, ticker="ALL", page=1, page_size=12, q="", source="ALL", info_type="ALL", days="ALL", sort="newest"):
    """
    Tìm kiếm tin tức với multi-signal relevance scoring kết hợp Recency Decay Penalty.
    Cân bằng thông minh giữa mức độ liên quan ngữ nghĩa và độ mới của tin tức.
    """
    conditions = []
    where_params = []

    ticker_clean = (ticker or "").strip().upper()
    q_clean = (q or "").strip()
    source_clean = (source or "").strip()
    info_type_clean = (info_type or "").strip().upper()
    days_clean = str(days or "").strip().upper()

    has_ticker = bool(ticker_clean) and ticker_clean != "ALL"
    has_q = bool(q_clean)
    has_source = bool(source_clean) and source_clean.upper() != "ALL"
    has_info_type = bool(info_type_clean) and info_type_clean != "ALL"
    has_days = False
    days_int = None
    if days_clean and days_clean != "ALL":
        try:
            days_int = int(days_clean)
            if days_int > 0:
                has_days = True
        except ValueError:
            pass

    # ── JOIN ─────────────────────────────────────────────────────────────────
    join_clause = ""
    if has_ticker:
        join_clause = "JOIN mart.bridge_news_ticker b ON n.news_id = b.news_id"
        conditions.append("b.ticker = ?")
        where_params.append(ticker_clean)

    # ── WHERE ────────────────────────────────────────────────────────────────
    if has_source:
        conditions.append("lower(n.source) = lower(?)")
        where_params.append(source_clean)

    if has_info_type:
        conditions.append("upper(n.info_type) = ?")
        where_params.append(info_type_clean)

    vn_now_sql = "CAST(CURRENT_TIMESTAMP AT TIME ZONE 'Asia/Ho_Chi_Minh' AS TIMESTAMP)"
    if has_days and days_int is not None:
        conditions.append(f"n.published_at IS NOT NULL AND date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) BETWEEN 0 AND ?")
        where_params.append(days_int)

    if has_q:
        q_like = f"%{q_clean.lower()}%"
        conditions.append("(lower(n.title) LIKE ? OR lower(n.summary) LIKE ?)")
        where_params.extend([q_like, q_like])

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""

    # ── RELEVANCE SCORE & RECENCY DECAY ──────────────────────────────────────
    score_parts = []
    score_params = []

    if has_ticker:
        t_like = f"%{ticker_clean.lower()}%"
        score_parts.append("CASE WHEN lower(n.title) LIKE ? THEN 5.0 ELSE 0.0 END")
        score_params.append(t_like)
        score_parts.append("CASE WHEN lower(n.summary) LIKE ? THEN 2.0 ELSE 0.0 END")
        score_params.append(t_like)
        score_parts.append("CASE WHEN n.info_type = 'TIN_CO_TUC' THEN 3.0 ELSE 0.0 END")
        score_parts.append("CASE WHEN n.info_type = 'TIN_DOANH_NGHIEP' THEN 2.0 ELSE 0.0 END")
        score_parts.append("CASE WHEN n.info_type IN ('TIN_VI_MO', 'TIN_THI_TRUONG') THEN -0.5 ELSE 0.0 END")

    if has_q:
        q_like = f"%{q_clean.lower()}%"
        score_parts.append("CASE WHEN lower(n.title) LIKE ? THEN 5.0 ELSE 0.0 END")
        score_params.append(q_like)
        score_parts.append("CASE WHEN lower(n.summary) LIKE ? THEN 2.0 ELSE 0.0 END")
        score_params.append(q_like)

    # Hàm thưởng/phạt theo thời gian (Recency Decay Penalty):
    # - Rất mới (dưới 14 ngày): Thưởng +3 đến +4 điểm
    # - Trong quý (dưới 90 ngày): Thưởng +1 đến +2 điểm
    # - Cũ dần (1-2 năm): Phạt -2 đến -4.5 điểm
    # - Rất cũ (>2-3 năm): Phạt nặng -7 đến -10 điểm để không đẩy tin cũ lấn át tin mới
    recency_decay_expr = f"""
        CASE 
            WHEN n.published_at IS NULL THEN -10.0
            WHEN date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) <= 3   THEN 4.0
            WHEN date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) <= 14  THEN 3.0
            WHEN date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) <= 30  THEN 2.0
            WHEN date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) <= 90  THEN 1.0
            WHEN date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) <= 180 THEN 0.0
            WHEN date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) <= 365 THEN -2.0
            WHEN date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) <= 730 THEN -4.5
            WHEN date_diff('day', CAST(n.published_at AS TIMESTAMP), {vn_now_sql}) <= 1095 THEN -7.0
            ELSE -10.0
        END
    """

    has_relevance = bool(score_parts)
    if has_relevance:
        score_parts.append(f"({recency_decay_expr.strip()})")

    # ── ORDER ────────────────────────────────────────────────────────────────
    if sort == "oldest":
        order_clause = "ORDER BY n.published_at ASC"
        sort_order_expr = "published_at ASC"
    else:
        order_clause = "ORDER BY n.published_at DESC"
        sort_order_expr = "_score DESC, published_at DESC" if has_relevance else "published_at DESC"

    offset = (page - 1) * page_size

    # ── DATA QUERY & COUNT ───────────────────────────────────────────────────
    if has_q:
        # Tối ưu hóa Single-Pass khi có tìm kiếm từ khóa chuỗi:
        # Lọc và chấm điểm 1 lần duy nhất vào bảng tạm RAM _temp_search_news
        # Giúp tránh quét trùng lặp 178k dòng text 2 lần (giảm 60% thời gian)
        relevance_sql = " + ".join(score_parts)
        con.execute("DROP TABLE IF EXISTS _temp_search_news;")
        con.execute(f"""
            CREATE TEMP TABLE _temp_search_news AS
            SELECT 
                n.news_id, n.title, n.summary, n.source, n.url,
                CAST(n.published_at AS VARCHAR) as published_at,
                n.image_url, n.category, n.raw_file_path,
                ({relevance_sql}) AS _score
            FROM mart.fact_news n
            {join_clause}
            {where_clause};
        """, score_params + where_params)

        total_items = con.execute("SELECT count(DISTINCT news_id) FROM _temp_search_news;").fetchone()[0]
        total_pages = max(1, (total_items + page_size - 1) // page_size)

        rows = con.execute(f"""
            SELECT news_id, title, summary, source, url, published_at, image_url, category, raw_file_path
            FROM _temp_search_news
            ORDER BY {sort_order_expr}
            LIMIT ? OFFSET ?;
        """, [page_size, offset]).fetchall()
        con.execute("DROP TABLE IF EXISTS _temp_search_news;")

    else:
        # Tối ưu hóa phân trang khi duyệt danh sách / theo mã (không search text)
        if not conditions and not join_clause:
            total_items = con.execute("SELECT count(*) FROM mart.fact_news").fetchone()[0]
        elif has_ticker and not has_source and not has_info_type and not has_days:
            total_items = con.execute(
                "SELECT count(*) FROM mart.bridge_news_ticker WHERE ticker = ?", [ticker_clean]
            ).fetchone()[0]
        else:
            count_query = f"SELECT count(DISTINCT n.news_id) FROM mart.fact_news n {join_clause} {where_clause}"
            total_items = con.execute(count_query, where_params).fetchone()[0]

        total_pages = max(1, (total_items + page_size - 1) // page_size)

        if has_relevance:
            relevance_sql = " + ".join(score_parts)
            data_query = f"""
                WITH scored AS (
                    SELECT DISTINCT
                        n.news_id, n.title, n.summary, n.source, n.url,
                        CAST(n.published_at AS VARCHAR) as published_at,
                        n.image_url, n.category, n.raw_file_path,
                        ({relevance_sql}) AS _score
                    FROM mart.fact_news n
                    {join_clause}
                    {where_clause}
                )
                SELECT news_id, title, summary, source, url, published_at, image_url, category, raw_file_path
                FROM scored
                ORDER BY {sort_order_expr}
                LIMIT ? OFFSET ?
            """
            data_params = score_params + where_params + [page_size, offset]
        else:
            data_query = f"""
                SELECT DISTINCT
                    n.news_id, n.title, n.summary, n.source, n.url,
                    CAST(n.published_at AS VARCHAR) as published_at,
                    n.image_url, n.category, n.raw_file_path
                FROM mart.fact_news n
                {join_clause}
                {where_clause}
                {order_clause}
                LIMIT ? OFFSET ?
            """
            data_params = where_params + [page_size, offset]

        rows = con.execute(data_query, data_params).fetchall()

    items = []
    news_ids = [r[0] for r in rows]

    # Ticker Map: Chỉ tra cứu mã cho đúng các bài viết thuộc trang hiện tại (Pushdown)
    ticker_map = {}
    if news_ids:
        placeholders = ",".join(["?"] * len(news_ids))
        t_rows = con.execute(
            f"SELECT news_id, ticker FROM mart.bridge_news_ticker WHERE news_id IN ({placeholders})",
            news_ids
        ).fetchall()
        for nid, t in t_rows:
            ticker_map.setdefault(nid, []).append(t)

    for r in rows:
        nid, title, summary, src, url, pub_at, img, cat, raw_path = r[:9]
        clean_title = clean_news_text(title or "")
        items.append({
            "id": nid,
            "title": clean_title,
            "summary": clean_news_text(summary or "", title=clean_title),
            "source": src or "",
            "raw_source": src or "",
            "url": url or "",
            "published_at": str(pub_at) if pub_at else "",
            "image_url": img or "",
            "category": cat or "",
            "tickers": ticker_map.get(nid, []),
            "raw_file_path": raw_path or ""
        })

    # Tính nhanh tác động giá cho các mã cổ phiếu trong trang hiện tại (Single-Pass Batch)
    batch_calc_price_impact(con, items)

    # Lấy thông tin thống kê bộ lọc từ cache (tránh scan 178k dòng ở mỗi request)
    filter_meta = get_news_filter_meta(con)

    return {
        "items": items,
        "pagination": {
            "page": page,
            "pageSize": page_size,
            "totalItems": total_items,
            "totalPages": total_pages
        },
        "sources": filter_meta.get("sources", []),
        "topTickers": filter_meta.get("topTickers", [])
    }

# ═════════════════════════════════════════════════════════════════════════════
# 2. DOCUMENTS & PDF FUNCTIONS
# ═════════════════════════════════════════════════════════════════════════════

def fetch_single_document(con, doc_id):
    row = con.execute("""
        SELECT 
            doc_id, ticker, title, source, category, info_type, doc_type,
            fiscal_year, fiscal_period, is_consolidated, is_audited,
            CAST(published_date AS VARCHAR) as published_date,
            document_url, payload_path
        FROM mart.fact_documents 
        WHERE doc_id = ?
    """, [doc_id]).fetchone()

    if not row:
        return {"error": f"Không tìm thấy tài liệu với ID: {doc_id}"}

    did, tkr, title, src, cat, itype, dtype, f_yr, f_prd, is_cons, is_aud, pub_dt, url, p_path = row
    dtype_code = dtype or "OTHER"
    prd_code = f_prd or ""
    return {
        "id": did,
        "ticker": tkr or "",
        "title": title or "",
        "source": src or "VIETSTOCK",
        "category": cat or "",
        "info_type": itype or "",
        "doc_type": dtype_code,
        "doc_type_label": DOC_TYPE_LABELS.get(dtype_code, dtype_code),
        "fiscal_year": f_yr,
        "fiscal_period": prd_code,
        "fiscal_period_label": PERIOD_LABELS.get(prd_code, prd_code),
        "is_consolidated": bool(is_cons) if is_cons is not None else False,
        "is_audited": bool(is_aud) if is_aud is not None else False,
        "published_at": pub_dt or "",
        "url": url or "",
        "payload_path": p_path or ""
    }

def fetch_documents_list(con, ticker="ALL", doc_type="ALL", year="ALL", period="ALL",
                         is_audited="ALL", is_consolidated="ALL", q="", sort="newest",
                         page=1, page_size=12):
    """
    Tìm kiếm và lọc danh mục tài liệu & báo cáo tài chính PDF (223k+ records)
    """
    conditions = []
    params = []

    ticker_clean = (ticker or "").strip().upper()
    if ticker_clean and ticker_clean != "ALL":
        conditions.append("ticker = ?")
        params.append(ticker_clean)

    doc_type_clean = (doc_type or "").strip().upper()
    if doc_type_clean and doc_type_clean != "ALL":
        conditions.append("upper(doc_type) = ?")
        params.append(doc_type_clean)

    year_clean = str(year or "").strip()
    if year_clean and year_clean != "ALL":
        try:
            yr_int = int(year_clean)
            conditions.append("fiscal_year = ?")
            params.append(yr_int)
        except ValueError:
            pass

    period_clean = (period or "").strip().upper()
    if period_clean and period_clean != "ALL":
        conditions.append("upper(fiscal_period) = ?")
        params.append(period_clean)

    if is_audited and str(is_audited).lower() in ["true", "1"]:
        conditions.append("is_audited = TRUE")
    elif is_audited and str(is_audited).lower() in ["false", "0"]:
        conditions.append("is_audited = FALSE")

    if is_consolidated and str(is_consolidated).lower() in ["true", "1"]:
        conditions.append("is_consolidated = TRUE")
    elif is_consolidated and str(is_consolidated).lower() in ["false", "0"]:
        conditions.append("is_consolidated = FALSE")

    q_clean = (q or "").strip()
    if q_clean:
        q_like = f"%{q_clean.lower()}%"
        conditions.append("lower(title) LIKE ?")
        params.append(q_like)

    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    order_clause = "ORDER BY published_date ASC NULLS LAST" if sort == "oldest" else "ORDER BY published_date DESC NULLS LAST"

    # Count total
    if not conditions:
        total_items = con.execute("SELECT count(*) FROM mart.fact_documents").fetchone()[0]
    else:
        count_query = f"SELECT count(*) FROM mart.fact_documents {where_clause}"
        total_items = con.execute(count_query, params).fetchone()[0]

    offset = (page - 1) * page_size
    total_pages = max(1, (total_items + page_size - 1) // page_size)

    # Data
    data_query = f"""
        SELECT 
            doc_id, ticker, title, source, category, info_type, doc_type,
            fiscal_year, fiscal_period, is_consolidated, is_audited,
            CAST(published_date AS VARCHAR) as published_date,
            document_url, payload_path
        FROM mart.fact_documents
        {where_clause}
        {order_clause}
        LIMIT ? OFFSET ?
    """
    rows = con.execute(data_query, params + [page_size, offset]).fetchall()

    items = []
    for r in rows:
        did, tkr, title, src, cat, itype, dtype, f_yr, f_prd, is_cons, is_aud, pub_dt, url, p_path = r
        dtype_code = dtype or "OTHER"
        prd_code = f_prd or ""
        items.append({
            "id": did,
            "ticker": tkr or "",
            "title": title or "",
            "source": src or "VIETSTOCK",
            "category": cat or "",
            "info_type": itype or "",
            "doc_type": dtype_code,
            "doc_type_label": DOC_TYPE_LABELS.get(dtype_code, dtype_code),
            "fiscal_year": f_yr,
            "fiscal_period": prd_code,
            "fiscal_period_label": PERIOD_LABELS.get(prd_code, prd_code),
            "is_consolidated": bool(is_cons) if is_cons is not None else False,
            "is_audited": bool(is_aud) if is_aud is not None else False,
            "published_at": pub_dt or "",
            "url": url or "",
            "payload_path": p_path or ""
        })

    # Lấy thông tin filter từ cache
    filter_meta = get_document_filter_meta(con)

    return {
        "items": items,
        "pagination": {
            "page": page,
            "pageSize": page_size,
            "totalItems": total_items,
            "totalPages": total_pages
        },
        "docTypes": filter_meta.get("docTypes", []),
        "years": filter_meta.get("years", []),
        "periods": filter_meta.get("periods", []),
        "topTickers": filter_meta.get("topTickers", [])
    }

# ═════════════════════════════════════════════════════════════════════════════
# 3. CLI ENTRY POINT
# ═════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(description="Query stock news & corporate documents from Lakehouse")
    parser.add_argument("--type", default="news", choices=["news", "document"])
    parser.add_argument("--ticker", default="ALL")
    parser.add_argument("--page", type=int, default=1)
    parser.add_argument("--pageSize", type=int, default=12)
    parser.add_argument("--q", default="")
    parser.add_argument("--source", default="ALL")
    parser.add_argument("--infoType", default="ALL")
    parser.add_argument("--days", default="ALL")
    parser.add_argument("--sort", default="newest")
    parser.add_argument("--id", default="")

    # Document-specific filters
    parser.add_argument("--docType", default="ALL")
    parser.add_argument("--year", default="ALL")
    parser.add_argument("--period", default="ALL")
    parser.add_argument("--isAudited", default="ALL")
    parser.add_argument("--isConsolidated", default="ALL")

    args = parser.parse_args()

    # Khởi tạo DuckDB In-Memory chuyên biệt (Targeted Delta Lake Mount)
    con = get_search_lakehouse_con(mode=args.type)

    try:
        if args.type == "document":
            if args.id:
                result = fetch_single_document(con, args.id)
            else:
                result = fetch_documents_list(
                    con,
                    ticker=args.ticker,
                    doc_type=args.docType,
                    year=args.year,
                    period=args.period,
                    is_audited=args.isAudited,
                    is_consolidated=args.isConsolidated,
                    q=args.q,
                    sort=args.sort,
                    page=args.page,
                    page_size=args.pageSize
                )
        else:
            if args.id:
                result = fetch_single_article(con, args.id)
            else:
                result = fetch_news_list(
                    con,
                    ticker=args.ticker,
                    page=args.page,
                    page_size=args.pageSize,
                    q=args.q,
                    source=args.source,
                    info_type=args.infoType,
                    days=args.days,
                    sort=args.sort
                )
        print(json.dumps(result, ensure_ascii=False))
    except Exception as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
    finally:
        con.close()

if __name__ == "__main__":
    main()
