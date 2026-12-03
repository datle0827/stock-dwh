# -*- coding: utf-8 -*-
"""
Chuẩn hóa và làm giàu dữ liệu Company Profile cho toàn bộ 729+ công ty trên 2 sàn HOSE và HNX.
Đặc biệt đánh dấu rõ các rổ chỉ số:
- VN30: 30 cổ phiếu vốn hóa lớn nhất HOSE
- HNX30: 30 cổ phiếu đại diện sàn HNX
- VN-Index: Toàn bộ cổ phiếu sàn HOSE
- HNX-Index: Toàn bộ cổ phiếu sàn HNX
"""
import os
import sys
import re
import json
import logging
import pandas as pd

from pipeline.utils import db

log = logging.getLogger("stg_company_profile")

# Danh sách chuẩn VN30
VN30_TICKERS = {
    'ACB', 'BCM', 'BID', 'BVH', 'CTG', 'FPT', 'GAS', 'GVR', 'HDB', 'HPG', 
    'MBB', 'MSN', 'MWG', 'PLX', 'POW', 'SAB', 'SHB', 'SSB', 'SSI', 'STB', 
    'TCB', 'TPB', 'VCB', 'VHM', 'VIB', 'VIC', 'VJC', 'VNM', 'VPB', 'VRE'
}

# Danh sách chuẩn HNX30
HNX30_TICKERS = {
    'BVS', 'CAP', 'CEO', 'DTD', 'DXP', 'HUT', 'IDC', 'IDV', 'LAS', 'L14', 
    'MBS', 'NBC', 'NTP', 'NVB', 'PLC', 'PSD', 'PVC', 'PVI', 'PVS', 'PVB', 
    'SHS', 'SLS', 'SZB', 'TIG', 'TNG', 'TVD', 'VCS', 'VGS', 'VKC', 'VNT'
}

# Ánh xạ ngành ICB 2 chữ số sang Tên ngành tiếng Việt
ICB_MAP = {
    '05': 'Dầu khí',
    '13': 'Hóa chất',
    '17': 'Tài nguyên Cơ bản (Thép, Khai khoáng)',
    '23': 'Xây dựng & Vật liệu',
    '27': 'Hàng & Dịch vụ Công nghiệp',
    '33': 'Ô tô & Phụ tùng',
    '35': 'Thực phẩm & Đồ uống',
    '37': 'Hàng cá nhân & Gia dụng',
    '45': 'Y tế & Dược phẩm',
    '53': 'Bán lẻ',
    '55': 'Truyền thông',
    '57': 'Du lịch & Giải trí',
    '65': 'Viễn thông',
    '75': 'Điện, Nước & Tiện ích',
    '83': 'Ngân hàng',
    '85': 'Bảo hiểm',
    '86': 'Bất động sản',
    '87': 'Dịch vụ Tài chính & Chứng khoán',
    '95': 'Công nghệ Thông tin'
}

def transform_company_profile(con=None):
    if con is None:
        con = db.connect()

    con.execute("CREATE SCHEMA IF NOT EXISTS staging;")
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    log.info("Bắt đầu xử lý Staging Hợp nhất Company Profile & Chỉ số (VN30, HNX30, VNIndex, HNXIndex)...")

    # 1. Đọc dữ liệu từ raw schema hoặc CSV
    df_prof = None
    try:
        df_prof = con.execute("SELECT * FROM raw.raw_company_profile").df()
    except Exception:
        pass
    if df_prof is None or df_prof.empty:
        from pipeline.lakehouse.config import RAW_DATA_PATH
        p_csv = RAW_DATA_PATH / "companies" / "profile.csv"
        if p_csv.exists():
            df_prof = pd.read_csv(p_csv)

    df_fund = None
    try:
        df_fund = con.execute("SELECT * FROM raw.raw_fundamentals").df()
    except Exception:
        pass
    if df_fund is None or df_fund.empty:
        from pipeline.lakehouse.config import RAW_DATA_PATH
        f_csv = RAW_DATA_PATH / "companies" / "fundamentals.csv"
        if f_csv.exists():
            df_fund = pd.read_csv(f_csv)

    funds = {}
    if df_fund is not None and not df_fund.empty:
        for _, frow in df_fund.iterrows():
            t = frow.get('ticker')
            if t and pd.notna(t):
                if 'data' in frow and pd.notna(frow['data']):
                    try:
                        funds[t] = json.loads(frow['data'])
                    except Exception:
                        funds[t] = frow.to_dict()
                else:
                    funds[t] = frow.to_dict()

    rows = []
    if df_prof is not None and not df_prof.empty:
        for _, prow in df_prof.iterrows():
            t = prow.get('ticker')
            if not t or pd.isna(t):
                continue
            t = str(t).strip().upper()

            p = {}
            if 'data' in prow and pd.notna(prow['data']):
                try:
                    p = json.loads(prow['data'])
                except Exception:
                    p = prow.to_dict()
            else:
                p = prow.to_dict()

            f = funds.get(t, {})

            c_name = p.get('companyName') or p.get('company_name') or t
            s_name = p.get('shortName') or p.get('short_name') or c_name

            exch = p.get('exchange') or 'HOSE'
            exch = str(exch).upper().strip()
            if exch in ('HSX', 'HOSE'):
                exch = 'HOSE'
            elif exch in ('HNX', 'HASTC'):
                exch = 'HNX'
            elif 'UP' in exch:
                exch = 'UPCOM'

            icb = str(p.get('icbCode') or p.get('icb_code') or '').zfill(4)
            industry = ICB_MAP.get(icb[:2], 'Khác')

            charter_cap = float(p.get('charterCapital') or p.get('charter_capital') or 0.0)
            issue_share = float(p.get('listingVolume') or p.get('listing_volume') or f.get('sharesListed') or 0.0)
            out_share = float(f.get('sharesOutstanding') or f.get('shares_outstanding') or issue_share or 0.0)

            est_year = None
            est_date = p.get('establishmentDate') or p.get('establishment_date')
            if est_date and pd.notna(est_date):
                try:
                    est_year = int(str(est_date)[:4])
                except Exception:
                    pass

            employees = None
            raw_emp = p.get('employees') or p.get('no_employees')
            if raw_emp is not None and pd.notna(raw_emp):
                try:
                    employees = int(float(raw_emp))
                except Exception:
                    pass

            listing_date = p.get('dateOfListing') or p.get('date_of_listing')
            if listing_date and pd.notna(listing_date):
                listing_date = str(listing_date)[:10]
            else:
                listing_date = None

            # Phân loại rổ chỉ số
            is_vn30 = t in VN30_TICKERS
            is_hnx30 = t in HNX30_TICKERS
            is_vnindex = (exch == 'HOSE')
            is_hnxindex = (exch == 'HNX')
            is_upcom = (exch == 'UPCOM')

            if is_vn30:
                basket = 'VN30'
            elif is_hnx30:
                basket = 'HNX30'
            elif is_vnindex:
                basket = 'HOSE Khác'
            elif is_hnxindex:
                basket = 'HNX Khác'
            else:
                basket = 'UPCOM'

            rows.append({
                'ticker': t,
                'company_name': c_name,
                'short_name': s_name,
                'industry': industry,
                'exchange': exch,
                'is_vn30': is_vn30,
                'is_hnx30': is_hnx30,
                'is_vnindex': is_vnindex,
                'is_hnxindex': is_hnxindex,
                'is_upcom': is_upcom,
                'index_basket': basket,
                'charter_capital': charter_cap,
                'issue_share': issue_share,
                'outstanding_share': out_share,
                'established_year': est_year,
                'no_employees': employees,
                'listing_date': listing_date,
                'macrs': None
            })

    # Bổ sung phân loại các mã Chứng quyền có bảo đảm (CW) & Trái phiếu doanh nghiệp từ dữ liệu giao dịch thô
    existing_tickers = {r['ticker'] for r in rows}
    extra_tickers = set()
    for sql_q in (
        "SELECT DISTINCT UPPER(TRIM(ticker)) FROM raw.raw_stock_price WHERE ticker IS NOT NULL",
        "SELECT DISTINCT UPPER(TRIM(symbol)) FROM raw.raw_foreign_trading WHERE symbol IS NOT NULL",
    ):
        try:
            for (tk,) in con.execute(sql_q).fetchall():
                if tk and tk not in existing_tickers:
                    extra_tickers.add(tk)
        except Exception:
            pass

    cw_cnt = bond_cnt = other_cnt = 0
    for tk in sorted(extra_tickers):
        if re.match(r'^C[A-Z]{3}\d{4}$', tk):
            underlying = tk[1:4]
            c_name = f"Chứng quyền {tk} (CS: {underlying})"
            industry = "Chứng quyền có bảo đảm"
            exch = "HOSE"
            basket = "Chứng quyền"
            cw_cnt += 1
        elif re.match(r'^[A-Z]{3}\d{6}$', tk):
            issuer = tk[:3]
            c_name = f"Trái phiếu {tk} (TCPH: {issuer})"
            industry = "Trái phiếu doanh nghiệp"
            exch = "HNX"
            basket = "Trái phiếu"
            bond_cnt += 1
        else:
            c_name = tk
            industry = "Chứng khoán khác"
            exch = "HOSE"
            basket = "Khác"
            other_cnt += 1

        rows.append({
            'ticker': tk,
            'company_name': c_name,
            'short_name': tk,
            'industry': industry,
            'exchange': exch,
            'is_vn30': False,
            'is_hnx30': False,
            'is_vnindex': False,
            'is_hnxindex': False,
            'is_upcom': False,
            'index_basket': basket,
            'charter_capital': 0.0,
            'issue_share': 0.0,
            'outstanding_share': 0.0,
            'established_year': None,
            'no_employees': None,
            'listing_date': None,
            'macrs': None
        })
    if extra_tickers:
        log.info(f"  -> Đã phân loại bổ sung {len(extra_tickers)} mã phi cổ phiếu: {cw_cnt} Chứng quyền (CW), {bond_cnt} Trái phiếu, {other_cnt} Khác.")

    df = pd.DataFrame(rows)
    con.register('temp_stg_comp', df)

    # 1. Tạo bảng staging.stg_company (dọn bảng stg_company_profile cũ nếu còn)
    db.safe_drop(con, "staging.stg_company_profile")
    db.safe_drop(con, "staging.stg_company")
    con.execute("""
        CREATE TABLE staging.stg_company AS 
        SELECT * FROM temp_stg_comp ORDER BY ticker;
    """)

    # 2. HỢP NHẤT THÀNH BẢNG MART.DIM_COMPANY CHUẨN
    db.safe_drop(con, "mart.dim_company")
    con.execute("""
        CREATE TABLE mart.dim_company AS 
        SELECT * FROM staging.stg_company;
    """)

    con.unregister('temp_stg_comp')

    # 3. Cập nhật mart.dim_profile (BASE TABLE) từ JSON gốc
    try:
        from pipeline.lakehouse.config import RAW_DATA_PATH
        prof_dir = RAW_DATA_PATH / "companies" / "profile"
        if prof_dir.exists():
            prof_rows = []
            for fp in sorted(prof_dir.glob("*.json")):
                try:
                    prof_rows.append({"ticker": fp.stem.upper(), "data": fp.read_text(encoding="utf-8")})
                except Exception:
                    pass
            if prof_rows:
                df_prof_json = pd.DataFrame(prof_rows)
                con.register("temp_dim_profile", df_prof_json)
                db.safe_drop(con, "mart.dim_profile")
                con.execute("CREATE TABLE mart.dim_profile AS SELECT ticker, data FROM temp_dim_profile ORDER BY ticker;")
                con.unregister("temp_dim_profile")
    except Exception as e_prof:
        log.warning(f"Lưu ý cập nhật mart.dim_profile: {e_prof}")

    count = con.execute("SELECT count(*) FROM mart.dim_company").fetchone()[0]
    vn30_cnt = con.execute("SELECT count(*) FROM mart.dim_company WHERE is_vn30=TRUE").fetchone()[0]
    hnx30_cnt = con.execute("SELECT count(*) FROM mart.dim_company WHERE is_hnx30=TRUE").fetchone()[0]
    vnidx_cnt = con.execute("SELECT count(*) FROM mart.dim_company WHERE is_vnindex=TRUE").fetchone()[0]
    hnxidx_cnt = con.execute("SELECT count(*) FROM mart.dim_company WHERE is_hnxindex=TRUE").fetchone()[0]

    log.info(f"Hoàn thành Hợp nhất dim_company: {count} công ty.")
    log.info(f"  -> VN30: {vn30_cnt} mã | HNX30: {hnx30_cnt} mã | VNIndex (HOSE): {vnidx_cnt} mã | HNXIndex: {hnxidx_cnt} mã")
    return count

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    transform_company_profile()
