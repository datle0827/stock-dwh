#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
quant_engine.py
═══════════════════════════════════════════════════════════════════════════════
Quant Analytics & Intermarket Modeling Engine for Stock-DWH (High-Performance)
═══════════════════════════════════════════════════════════════════════════════
Provides:
  1. Extensible Strategy Engine (MA Cross, RSI, Bollinger, MACD)
  2. Single-Stock Backtesting (Equity Curve, Max Drawdown, Sharpe, Win Rate, Trades)
  3. Multi-Stock Strategy Screener (Vectorized Batch Execution on Any Basket/Sector)
  4. Macro & Commodity Intermarket Impact (Oil, Gold, USD/VND, S&P 500 <-> Stocks)
     - Cross-Correlation with Lags (-5 to +5)
     - Beta Sensitivity (Beta, Alpha, R^2)
     - Statistical Hypothesis Testing (Pearson, Spearman, P-value)
     - Rolling 60-Day Correlation Series
  5. Peer Stock Correlation Matrix & Lead-Lag Analysis (Predefined Sectors or Custom Baskets)
"""

import sys
import os
import json
import re
import math
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd
import scipy.stats as stats
import duckdb

# Ensure project root is in sys.path
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from pipeline.lakehouse.config import GOLD_PATH

def get_db_con():
    """Fast DuckDB connection mounting only the 3 required Gold Mart tables for ultra-low latency."""
    con = duckdb.connect()
    try:
        con.execute("LOAD delta;")
    except Exception:
        try:
            con.execute("INSTALL delta; LOAD delta;")
        except Exception:
            pass

    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")
    for tbl in ['dim_company', 'fact_stock_price', 'fact_global_macro']:
        p = (GOLD_PATH / tbl).as_posix()
        con.execute(f"CREATE VIEW mart.{tbl} AS SELECT * FROM delta_scan('{p}');")
    return con

def safe_float(val, default=0.0):
    if val is None or pd.isna(val) or math.isnan(val) or math.isinf(val):
        return default
    return round(float(val), 4)

def format_date_str(dk):
    s = str(dk).strip()
    if len(s) == 8:
        return f"{s[6:8]}/{s[4:6]}/{s[:4]}"
    return s

def _subtract_warmup_date(sd_int, calendar_days=240):
    """Steps back `calendar_days` (~160 trading sessions) before `sd_int` to warm up MA100/RSI/BB/MFI/VWAP."""
    try:
        dt = datetime.strptime(str(int(sd_int)), "%Y%m%d") - timedelta(days=calendar_days)
        return int(dt.strftime("%Y%m%d"))
    except Exception:
        return max(19900101, int(sd_int) - 10000)

class NpEncoder(json.JSONEncoder):
    """Custom JSON encoder for NumPy and Pandas data types."""
    def default(self, obj):
        if isinstance(obj, (np.bool_, bool)):
            return bool(obj)
        if isinstance(obj, (np.integer, int)):
            return int(obj)
        if isinstance(obj, (np.floating, float)):
            if math.isnan(obj) or math.isinf(obj):
                return None
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NpEncoder, self).default(obj)

# ═════════════════════════════════════════════════════════════════════════════
# 1. MODEL REGISTRY (ENGINEER-FRIENDLY EXTENSIBLE ARCHITECTURE)
# ═════════════════════════════════════════════════════════════════════════════

STRATEGY_REGISTRY = {
    "ma_cross": {
        "id": "ma_cross",
        "name": "MA Crossover (Đường xu hướng cắt nhau)",
        "category": "Trend Following (Bám theo xu hướng)",
        "description": "Chiến lược bám xu hướng: Mua khi đường trung bình ngắn hạn cắt lên đường dài hạn (Golden Cross), Bán khi cắt xuống (Death Cross). Không chặn chốt lời cứng để giữ trọn sóng tăng, bảo vệ cắt lỗ cố định -7%.",
        "params": [
            {"id": "fast_period", "label": "MA Nhanh", "type": "int", "default": 5, "min": 1, "max": 50, "tooltip": "Số phiên tính trung bình ngắn hạn (1 = Giá đóng cửa cắt MA Chậm; mặc định 5)"},
            {"id": "slow_period", "label": "MA Chậm", "type": "int", "default": 20, "min": 2, "max": 200, "tooltip": "Số phiên tính trung bình trung/dài hạn (luôn lớn hơn MA Nhanh; thường là 20, 50, 100 phiên)"}
        ]
    },
    "rsi_pullback": {
        "id": "rsi_pullback",
        "name": "RSI Mean-Reversion (Chuẩn Wilder's RMA)",
        "category": "Mean Reversion (Đảo chiều hồi quy)",
        "description": "Chỉ số sức mạnh tương đối RSI theo chuẩn Wilder's RMA (khớp TradingView/FireAnt): Mua khi RSI cắt ngược lên thoát vùng quá bán, Bán khi RSI quay đầu cắt xuống khỏi vùng quá mua (quản trị rủi ro chuẩn SL -7% / TP +20%).",
        "params": [
            {"id": "period", "label": "Chu kỳ RSI", "type": "int", "default": 14, "min": 5, "max": 30, "tooltip": "Chu kỳ Wilder's RMA tính chỉ số sức mạnh tương đối RSI (chuẩn 14 phiên)"},
            {"id": "oversold", "label": "Vùng Quá Bán", "type": "int", "default": 30, "min": 15, "max": 40, "tooltip": "Mua khi RSI cắt từ dưới ngưỡng này hướng lên"},
            {"id": "overbought", "label": "Vùng Quá Mua", "type": "int", "default": 70, "min": 60, "max": 85, "tooltip": "Bán khi RSI quay đầu cắt từ trên ngưỡng này xuống dưới"}
        ]
    },
    "bollinger_bands": {
        "id": "bollinger_bands",
        "name": "Bollinger Bands Rebound (Bật nảy dải biên độ)",
        "category": "Volatility Reversal (Biến động & Hồi quy)",
        "description": "Dải Bollinger chuẩn độ lệch chuẩn tổng thể (khớp TradingView): Mua khi giá xuyên dải dưới rồi đóng cửa bật vào trong dải, Bán khi giá chạm dải trên rồi quay đầu đóng cửa trở lại trong dải (quản trị rủi ro chuẩn SL -7% / TP +20%).",
        "params": [
            {"id": "period", "label": "Chu kỳ BB", "type": "int", "default": 20, "min": 10, "max": 50, "tooltip": "Chu kỳ tính đường SMA trung tâm và độ lệch chuẩn dải Bollinger"},
            {"id": "std_dev", "label": "Độ lệch chuẩn (σ)", "type": "float", "default": 2.0, "min": 1.0, "max": 3.0, "tooltip": "Hệ số nhân độ lệch chuẩn (chuẩn 2.0σ)"}
        ]
    },
    "mfi_nonlinear": {
        "id": "mfi_nonlinear",
        "name": "MFI Dòng Tiền × Độ Lệch Giá (Volume-Weighted Z-Score)",
        "category": "Non-Linear Volume (Đảo chiều có Khối lượng)",
        "description": "Kết hợp chỉ số dòng tiền MFI có trọng số khối lượng với độ lệch giá Z-Score (≤ -0.8σ), nến xanh xác nhận và lực cầu vượt ngưỡng trung bình 20 phiên để lọc nhiễu bắt đáy (quản trị rủi ro chuẩn SL -7% / TP +20%).",
        "params": [
            {"id": "period", "label": "Chu kỳ MFI", "type": "int", "default": 14, "min": 7, "max": 28, "tooltip": "Số phiên tính dòng tiền MFI theo giá điển hình × khối lượng"},
            {"id": "oversold", "label": "MFI Quá Bán", "type": "int", "default": 28, "min": 15, "max": 45, "tooltip": "Ngưỡng MFI quá bán thực tế (không cộng ẩn): chỉ mua khi MFI vừa ở dưới ngưỡng này rồi bật tăng"},
            {"id": "overbought", "label": "MFI Quá Mua", "type": "int", "default": 78, "min": 65, "max": 90, "tooltip": "Bán khi MFI quay đầu cắt xuống khỏi vùng quá mua hoặc Z-Score đạt cực trị"},
            {"id": "vol_mult", "label": "Xác nhận Vol", "type": "float", "default": 1.1, "min": 0.7, "max": 2.5, "tooltip": "Yêu cầu lực cầu tối thiểu so với trung bình 20 phiên"}
        ]
    },
    "vwap_keltner_breakout": {
        "id": "vwap_keltner_breakout",
        "name": "Rolling VWAP × Keltner Breakout (Đột Phá Kênh ATR)",
        "category": "Non-Linear Breakout (Đột phá & Trailing Stop)",
        "description": "Chiến lược đột phá thuận xu hướng: Mua khi giá phá vỡ đóng cửa vượt kênh trên Rolling VWAP + k×ATR (Wilder ATR) kèm bùng nổ khối lượng; Thoát khi gãy đường giá vốn Rolling VWAP hoặc chạm Trailing Stop -7% (SL cố định -7%, không chặn TP).",
        "params": [
            {"id": "period", "label": "Chu kỳ VWAP/ATR", "type": "int", "default": 20, "min": 10, "max": 50, "tooltip": "Số phiên tính giá vốn dòng tiền Rolling VWAP và biên độ Wilder ATR"},
            {"id": "atr_mult", "label": "Hệ số Kênh ATR", "type": "float", "default": 1.5, "min": 0.5, "max": 3.0, "tooltip": "Hệ số chính xác cho kênh đột phá VWAP + k×ATR (mặc định 1.5×ATR)"},
            {"id": "vol_mult", "label": "Hệ số Bùng nổ Vol", "type": "float", "default": 1.3, "min": 0.8, "max": 3.0, "tooltip": "Khối lượng phiên đột phá phải đạt tối thiểu N lần trung bình 20 phiên"}
        ]
    }
}

MACRO_ASSETS = [
    {
        "symbol": "CL=F",
        "name": "Dầu thô WTI (Crude Oil)",
        "category": "Năng lượng / Hàng hóa",
        "unit": "USD/thùng",
        "description": "Giá dầu thô chuẩn WTI quốc tế, ảnh hưởng trực tiếp đến nhóm cổ phiếu Dầu khí (PVD, PVS, BSR, GAS, PLX).",
        "suggested_tickers": ["GAS", "PVD", "PVS", "BSR", "PLX"]
    },
    {
        "symbol": "GC=F",
        "name": "Vàng thế giới (Gold Futures)",
        "category": "Kim loại quý",
        "unit": "USD/Ounce",
        "description": "Giá vàng thế giới, thước đo tâm lý phòng thủ toàn cầu và chi phí đầu vào của ngành bán lẻ vàng bạc trang sức (PNJ).",
        "suggested_tickers": ["PNJ"]
    },
    {
        "symbol": "USDVND=X",
        "name": "Tỷ giá USD/VND (Thị trường tự do/liên ngân hàng)",
        "category": "Ngoại hối",
        "unit": "VND",
        "description": "Tỷ giá hối đoái USD/VND. Tỷ giá tăng tạo áp lực cho doanh nghiệp nợ vay USD lớn (HPG, POW, PC1) nhưng hỗ trợ doanh nghiệp xuất khẩu (FPT, Thủy sản, Dệt may).",
        "suggested_tickers": ["HPG", "FPT", "POW", "VNM", "MSN"]
    },
    {
        "symbol": "^GSPC",
        "name": "S&P 500 (Thị trường Mỹ)",
        "category": "Chỉ số toàn cầu",
        "unit": "Điểm",
        "description": "Chỉ số 500 tập đoàn lớn nhất Hoa Kỳ, phong vũ biểu của khẩu vị rủi ro và dòng vốn ngoại đổ vào thị trường mới nổi như Việt Nam.",
        "suggested_tickers": ["VNINDEX", "VN30", "SSI", "FPT"]
    },
    {
        "symbol": "^IXIC",
        "name": "Nasdaq Composite (Công nghệ Mỹ)",
        "category": "Chỉ số toàn cầu",
        "unit": "Điểm",
        "description": "Chỉ số công nghệ Hoa Kỳ, thường có tương quan đồng pha về định giá với các cổ phiếu công nghệ trong nước (FPT, CMG, FOX).",
        "suggested_tickers": ["FPT"]
    },
    {
        "symbol": "SI=F",
        "name": "Bạc thế giới (Silver)",
        "category": "Kim loại quý / Công nghiệp",
        "unit": "USD/Ounce",
        "description": "Giá bạc kim loại quý phục vụ cả công nghiệp điện tử và trang sức.",
        "suggested_tickers": ["PNJ"]
    },
    {
        "symbol": "EURVND=X",
        "name": "Tỷ giá EUR/VND",
        "category": "Ngoại hối",
        "unit": "VND",
        "description": "Tỷ giá đồng Euro so với Đồng Việt Nam, tác động tới thị trường xuất khẩu châu Âu.",
        "suggested_tickers": ["VNM", "FPT"]
    }
]

ECONOMIC_CYCLES = [
    {
        "id": "c1",
        "name": "Uptrend Sóng Thần (2020 - 2021)",
        "start": 20200101,
        "end": 20211231,
        "description": "Giai đoạn dòng tiền F0 bùng nổ, lãi suất thấp kỷ lục, VN-Index vượt đỉnh 1.500 điểm."
    },
    {
        "id": "c2",
        "name": "Downtrend Khốc Liệt (2022)",
        "start": 20220101,
        "end": 20221231,
        "description": "Giai đoạn thắt chặt tiền tệ toàn cầu, lạm phát và thanh khoản khó khăn."
    },
    {
        "id": "c3",
        "name": "Phục Hồi & Tích Lũy (2023 - 2024)",
        "start": 20230101,
        "end": 20241231,
        "description": "Giai đoạn hạ lãi suất điều hành, phân hóa rõ rệt theo từng nhóm ngành."
    },
    {
        "id": "c4",
        "name": "Chu Kỳ Tăng Trưởng Mới (2025 - 2026)",
        "start": 20250101,
        "end": 20261231,
        "description": "Giai đoạn nâng hạng thị trường và chu kỳ mở rộng sản xuất kinh doanh mới."
    }
]

SECTOR_PEERS = {
    "THEP": {
        "code": "THEP",
        "name": "Ngành Thép & Tôn Mạ",
        "leader": "HPG",
        "tickers": ["HPG", "HSG", "NKG"],
        "description": "HPG là mã đầu ngành dẫn dắt vốn hóa lớn. Biến động giá thép HRC tác động đồng pha lên HSG và NKG."
    },
    "NGAN_HANG": {
        "code": "NGAN_HANG",
        "name": "Ngành Ngân Hàng (Bank)",
        "leader": "VCB",
        "tickers": ["VCB", "BID", "CTG", "MBB", "TCB"],
        "description": "Nhóm cổ phiếu vua chiếm hơn 30% vốn hóa. VCB và Big4 giữ vai trò định hướng dòng tiền."
    },
    "CHUNG_KHOAN": {
        "code": "CHUNG_KHOAN",
        "name": "Ngành Chứng Khoán",
        "leader": "SSI",
        "tickers": ["SSI", "VND", "VCI", "HCM"],
        "description": "Nhóm có Beta cao nhất với thị trường. Hưởng lợi trực tiếp khi thanh khoản bùng nổ."
    },
    "BAT_DONG_SAN": {
        "code": "BAT_DONG_SAN",
        "name": "Ngành Bất Động Sản",
        "leader": "VHM",
        "tickers": ["VHM", "VIC", "NVL", "DXG"],
        "description": "Biến động mạnh theo chính sách tín dụng và tháo gỡ pháp lý dự án."
    },
    "CONG_NGHE": {
        "code": "CONG_NGHE",
        "name": "Ngành Công Nghệ - Viễn Thông",
        "leader": "FPT",
        "tickers": ["FPT", "CMG", "FOX"],
        "description": "Tăng trưởng dài hạn theo làn sóng xuất khẩu phần mềm, bán dẫn và hạ tầng AI."
    },
    "DAU_KHI": {
        "code": "DAU_KHI",
        "name": "Ngành Dầu Khí & Năng Lượng",
        "leader": "GAS",
        "tickers": ["GAS", "PVD", "PVS", "BSR", "PLX"],
        "description": "Tương quan trực tiếp với giá dầu thô Brent/WTI thế giới và các đại dự án thượng nguồn."
    }
}

# ═════════════════════════════════════════════════════════════════════════════
# 2. METADATA PROVIDER
# ═════════════════════════════════════════════════════════════════════════════

def get_metadata():
    con = None
    try:
        con = get_db_con()
        tickers_df = con.execute("""
            SELECT ticker, company_name, exchange, industry, is_vn30
            FROM mart.dim_company
            ORDER BY CASE WHEN is_vn30 THEN 0 ELSE 1 END, ticker ASC
        """).df()
        
        tickers_list = []
        for _, r in tickers_df.iterrows():
            tickers_list.append({
                "ticker": r['ticker'],
                "name": r['company_name'] or r['ticker'],
                "exchange": r['exchange'] or "HOSE",
                "industry": r['industry'] or "Chưa phân loại",
                "is_vn30": bool(r['is_vn30'])
            })
            
        return {
            "strategies": list(STRATEGY_REGISTRY.values()),
            "macroAssets": MACRO_ASSETS,
            "tickers": tickers_list,
            "timeframePresets": [
                {"id": "1m", "label": "1 Tháng", "days": 30},
                {"id": "3m", "label": "3 Tháng", "days": 90},
                {"id": "6m", "label": "6 Tháng", "days": 180},
                {"id": "1y", "label": "1 Năm", "days": 365},
                {"id": "3y", "label": "3 Năm", "days": 1095},
                {"id": "5y", "label": "5 Năm", "days": 1825},
                {"id": "all", "label": "Toàn Bộ Lịch Sử", "days": 99999}
            ],
            "economicCycles": ECONOMIC_CYCLES,
            "sectorPeers": list(SECTOR_PEERS.values())
        }
    finally:
        if con:
            try: con.close()
            except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
# 3. FAST VECTOR BACKTEST CORE (IN-MEMORY DATAFRAME EVALUATION)
# ═════════════════════════════════════════════════════════════════════════════

_BINOM_CACHE = {}

def _fast_binom_p(wins, n_trades):
    if n_trades < 5:
        return 1.0
    key = (int(wins), int(n_trades))
    cached = _BINOM_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        pval = round(float(stats.binomtest(key[0], key[1], 0.5, alternative='greater').pvalue), 4)
    except Exception:
        pval = 1.0
    _BINOM_CACHE[key] = pval
    return pval

def _fast_ttest_1samp_zero(vals):
    m = len(vals)
    if m < 3:
        return 0.0, 1.0
    arr = np.asarray(vals, dtype=np.float64)
    sd = float(np.std(arr, ddof=1))
    if sd <= 1e-12:
        return 0.0, 1.0
    t_stat = float(np.mean(arr) / (sd / math.sqrt(m)))
    p_val = float(2.0 * stats.t.sf(abs(t_stat), df=m - 1))
    return safe_float(t_stat), safe_float(p_val)

def _np_sma(arr, window):
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    if window <= 0 or n < window:
        return out
    csum = np.cumsum(arr, dtype=np.float64)
    out[window - 1:] = (csum[window - 1:] - np.concatenate(([0.0], csum[:-window]))) / window
    return out

def _np_ema(arr, span):
    n = len(arr)
    out = np.empty(n, dtype=np.float64)
    if n == 0:
        return out
    alpha = 2.0 / (span + 1.0)
    one_m = 1.0 - alpha
    v = float(arr[0])
    out[0] = v
    for i in range(1, n):
        v = alpha * float(arr[i]) + one_m * v
        out[i] = v
    return out

def _np_rma(arr, period):
    """Wilder's Moving Average (RMA, alpha = 1/period) matching TradingView ta.rma / TA-Lib ATR."""
    n = len(arr)
    out = np.full(n, np.nan, dtype=np.float64)
    if period <= 0 or n < period:
        return out
    v = float(np.mean(arr[:period]))
    out[period - 1] = v
    inv_p = 1.0 / period
    keep = (period - 1.0) * inv_p
    for i in range(period, n):
        v = v * keep + float(arr[i]) * inv_p
        out[i] = v
    return out

def _np_wilder_rsi(closes, period):
    """Standard Wilder's RSI (1978) matching TradingView ta.rsi & FireAnt."""
    n = len(closes)
    rsi = np.full(n, 50.0, dtype=np.float64)
    if period <= 0 or n <= period:
        return rsi
    delta = np.diff(closes)
    up = np.maximum(delta, 0.0)
    down = np.maximum(-delta, 0.0)
    avg_g = float(np.mean(up[:period]))
    avg_l = float(np.mean(down[:period]))

    def _calc(g, l):
        if l <= 1e-12:
            return 100.0 if g > 1e-12 else 50.0
        return 100.0 - (100.0 / (1.0 + g / l))

    rsi[period] = _calc(avg_g, avg_l)
    inv_p = 1.0 / period
    keep = (period - 1.0) * inv_p
    for k in range(period, n - 1):
        avg_g = avg_g * keep + float(up[k]) * inv_p
        avg_l = avg_l * keep + float(down[k]) * inv_p
        rsi[k + 1] = _calc(avg_g, avg_l)
    return rsi

def _fast_welch_ttest_greater(in_rets, out_rets):
    """
    Welch's 2-sample t-test (1-sided right-tailed):
      H0: mean(daily return while holding) <= mean(daily return while out in cash)
      H1: mean(daily return while holding) >  mean(daily return while out in cash)
    Tests whether the strategy truly captures upward trend sessions and avoids down sessions.
    """
    n1 = len(in_rets)
    n0 = len(out_rets)
    if n1 < 5 or n0 < 5:
        m1 = float(np.mean(in_rets)) * 100.0 if n1 > 0 else 0.0
        m0 = float(np.mean(out_rets)) * 100.0 if n0 > 0 else 0.0
        return 0.0, 1.0, safe_float(m1), safe_float(m0)
    m1 = float(np.mean(in_rets))
    m0 = float(np.mean(out_rets))
    v1 = float(np.var(in_rets, ddof=1))
    v0 = float(np.var(out_rets, ddof=1))
    se2 = v1 / n1 + v0 / n0
    if se2 <= 1e-16:
        return 0.0, 1.0, safe_float(m1 * 100.0), safe_float(m0 * 100.0)
    t_stat = (m1 - m0) / math.sqrt(se2)
    denom = ((v1 / n1) ** 2) / (n1 - 1) + ((v0 / n0) ** 2) / (n0 - 1)
    df = (se2 ** 2) / denom if denom > 1e-18 else max(1.0, min(n1, n0) - 1.0)
    p_val = float(stats.t.sf(t_stat, df=df))
    return safe_float(t_stat), safe_float(p_val), safe_float(m1 * 100.0), safe_float(m0 * 100.0)

def _fast_paired_ttest_greater(active_rets):
    """
    Paired 1-sided t-test on daily active returns d_t = r_strategy,t - r_stock,t:
      H0: mean(d_t) <= 0 (net of fees, model does not outperform Buy & Hold)
      H1: mean(d_t) >  0 (model generates positive daily Alpha)
    """
    m = len(active_rets)
    if m < 10:
        return 0.0, 1.0
    sd = float(np.std(active_rets, ddof=1))
    if sd <= 1e-12:
        return 0.0, 1.0
    t_stat = float(np.mean(active_rets) / (sd / math.sqrt(m)))
    p_val = float(stats.t.sf(t_stat, df=m - 1))
    return safe_float(t_stat), safe_float(p_val)

CONSENSUS_SHORT_LABELS = {
    "ma_cross": "MA Cross",
    "rsi_pullback": "RSI",
    "bollinger_bands": "Bollinger",
    "mfi_nonlinear": "MFI",
    "vwap_keltner_breakout": "VWAP",
}

# Canonical standard parameters shared across Tab I (default), Tab II (Matrix standard preset), and Tab III (Screener)
# Trend-Following strategies (MA Cross, VWAP Keltner Breakout) use TP = 0 (unlimited, let winners run);
# Mean-Reversion strategies (RSI, Bollinger, MFI) use SL -7% / TP +20%.
DEFAULT_MODEL_PARAMS = {
    "ma_cross": {"fast_period": 5, "slow_period": 20, "stop_loss": 7.0, "take_profit": 0.0},
    "rsi_pullback": {"period": 14, "oversold": 30, "overbought": 70, "stop_loss": 7.0, "take_profit": 20.0},
    "bollinger_bands": {"period": 20, "std_dev": 2.0, "stop_loss": 7.0, "take_profit": 20.0},
    "mfi_nonlinear": {"period": 14, "oversold": 28, "overbought": 78, "vol_mult": 1.1, "stop_loss": 7.0, "take_profit": 20.0},
    "vwap_keltner_breakout": {"period": 20, "atr_mult": 1.5, "vol_mult": 1.3, "trailing_stop": 7.0, "stop_loss": 7.0, "take_profit": 0.0},
}

def _fmt_vnd(price):
    try:
        return f"{int(round(float(price))):,}".replace(",", ".") + " đ"
    except Exception:
        return f"{price} đ"


def _compute_model_signals(closes, highs, lows, opens, volumes, vol_ma20, model_id="ma_cross", params=None, need_candlesticks=False):
    """Vectorized indicator & raw BUY/SELL signal generator shared across single backtest and 5-indicator consensus."""
    merged = {**DEFAULT_MODEL_PARAMS.get(model_id, {}), **(params or {})}
    params = merged
    n = len(closes)
    buy_signals = np.zeros(n, dtype=bool)
    sell_signals = np.zeros(n, dtype=bool)
    indicator1 = [None] * n
    indicator2 = [None] * n
    indicator1_name = "Chỉ báo 1"
    indicator2_name = "Chỉ báo 2"
    default_trailing_stop_pct = None

    if model_id == "ma_cross":
        fast_p = max(1, int(params.get("fast_period", 5)))
        slow_p = max(fast_p + 1, int(params.get("slow_period", 20)))
        indicator1_name = "Giá đóng cửa" if fast_p == 1 else f"MA {fast_p}"
        indicator2_name = f"MA {slow_p}"

        ma_f = closes if fast_p == 1 else _np_sma(closes, fast_p)
        ma_s = _np_sma(closes, slow_p)

        if need_candlesticks:
            indicator1 = [None] * n if fast_p == 1 else [round(float(v), 2) if not np.isnan(v) else None for v in ma_f]
            indicator2 = [round(float(v), 2) if not np.isnan(v) else None for v in ma_s]

        valid_mask = (~np.isnan(ma_f)) & (~np.isnan(ma_s))
        cross_up = (ma_f > ma_s) & (np.roll(ma_f, 1) <= np.roll(ma_s, 1)) & valid_mask & np.roll(valid_mask, 1)
        cross_down = (ma_f < ma_s) & (np.roll(ma_f, 1) >= np.roll(ma_s, 1)) & valid_mask & np.roll(valid_mask, 1)
        cross_up[0] = False
        cross_down[0] = False
        buy_signals = cross_up
        sell_signals = cross_down

    elif model_id == "rsi_pullback":
        period = int(params.get("period", 14))
        oversold = float(params.get("oversold", 30))
        overbought = float(params.get("overbought", 70))
        indicator1_name = f"RSI({period})"
        indicator2_name = f"Ngưỡng ({int(oversold)}/{int(overbought)})"

        # Standard Wilder's RMA RSI (matches TradingView / FireAnt)
        rsi = _np_wilder_rsi(closes, period)

        if need_candlesticks:
            indicator1 = [round(float(v), 2) for v in rsi]
            indicator2 = [None] * len(rsi)

        prev_rsi = np.roll(rsi, 1)
        # Symmetric crossover: buy rebounding out of oversold, sell turning down out of overbought
        buy_signals = (prev_rsi <= oversold) & (rsi > oversold)
        sell_signals = (prev_rsi >= overbought) & (rsi < overbought)
        buy_signals[:min(n, period + 1)] = False
        sell_signals[:min(n, period + 1)] = False

    elif model_id == "bollinger_bands":
        period = int(params.get("period", 20))
        std_mult = float(params.get("std_dev", 2.0))
        indicator1_name = "Dải Trên (Upper)"
        indicator2_name = "Dải Dưới (Lower)"

        # Population std (ddof=0) matching TradingView standard Bollinger Bands
        mid = _np_sma(closes, period)
        sq_sma = _np_sma(closes * closes, period)
        sig = np.sqrt(np.maximum(0.0, sq_sma - mid * mid))
        upper = mid + std_mult * sig
        lower = mid - std_mult * sig

        if need_candlesticks:
            indicator1 = [round(float(v), 2) if not np.isnan(v) else None for v in upper]
            indicator2 = [round(float(v), 2) if not np.isnan(v) else None for v in lower]

        prev_closes = np.roll(closes, 1)
        prev_lower = np.roll(lower, 1)
        prev_upper = np.roll(upper, 1)
        valid = (~np.isnan(lower)) & (~np.isnan(prev_lower)) & (~np.isnan(upper)) & (~np.isnan(prev_upper))
        # Symmetric band re-entry: buy bouncing back inside Lower Band, sell rejecting back inside Upper Band
        buy_signals = (prev_closes <= prev_lower) & (closes > lower) & valid
        sell_signals = (prev_closes >= prev_upper) & (closes < upper) & valid
        buy_signals[:min(n, period + 1)] = False
        sell_signals[:min(n, period + 1)] = False

    elif model_id == "mfi_nonlinear":
        period = int(params.get("period", 14))
        oversold = float(params.get("oversold", 28))
        overbought = float(params.get("overbought", 78))
        vol_mult = float(params.get("vol_mult", 1.1))
        indicator1_name = f"MFI({period})"
        indicator2_name = f"Ngưỡng ({int(oversold)}/{int(overbought)})"

        tp = (highs + lows + closes) / 3.0
        tp_diff = np.diff(tp, prepend=tp[0])
        raw_mf = tp * volumes
        pos_mf = np.cumsum(np.where(tp_diff > 0, raw_mf, 0.0))
        neg_mf = np.cumsum(np.where(tp_diff < 0, raw_mf, 0.0))
        pos_win = pos_mf - np.roll(pos_mf, period)
        neg_win = neg_mf - np.roll(neg_mf, period)
        with np.errstate(divide='ignore', invalid='ignore'):
            mr = np.where(neg_win > 1e-9, pos_win / neg_win, np.nan)
            mfi = np.where(
                neg_win <= 1e-9,
                np.where(pos_win > 1e-9, 100.0, 50.0),
                100.0 - (100.0 / (1.0 + mr)),
            )
        mfi[:min(n, period)] = 50.0

        mid20 = _np_sma(closes, 20)
        sq20 = _np_sma(closes * closes, 20)
        std20 = np.sqrt(np.maximum(0.0, sq20 - mid20 * mid20))
        with np.errstate(divide='ignore', invalid='ignore'):
            z_score = np.where(std20 > 1e-8, (closes - mid20) / std20, 0.0)

        if need_candlesticks:
            indicator1 = [round(float(v), 2) for v in mfi]
            indicator2 = [None] * len(mfi)

        prev_mfi = np.roll(mfi, 1)
        prev_c = np.roll(closes, 1)
        prev_z = np.roll(z_score, 1)
        vol_ok = np.where(~np.isnan(vol_ma20) & (vol_ma20 > 0), volumes >= vol_mult * vol_ma20, True)
        # Strict confluence (no hidden +6 offset): MFI genuinely oversold + price stretched below SMA20 + green bounce + volume
        bull_bounce = (closes > prev_c) & (closes >= opens) & (mfi > prev_mfi)
        oversold_confluence = (prev_mfi <= oversold) & (prev_z <= -0.8)
        buy_signals = bull_bounce & oversold_confluence & vol_ok
        sell_signals = ((prev_mfi >= overbought) & (mfi < overbought)) | ((prev_z >= 2.0) & (mfi < prev_mfi) & (closes < prev_c))
        buy_signals[:min(n, max(period, 20) + 1)] = False
        sell_signals[:min(n, max(period, 20) + 1)] = False

    elif model_id == "vwap_keltner_breakout":
        period = int(params.get("period", 20))
        atr_mult = float(params.get("atr_mult", 1.5))
        vol_mult = float(params.get("vol_mult", 1.3))
        default_trailing_stop_pct = 0.07
        indicator1_name = f"Kênh Đột Phá VWAP+{atr_mult}ATR"
        indicator2_name = f"Rolling VWAP({period})"

        tp = (highs + lows + closes) / 3.0
        pv_sma = _np_sma(tp * volumes, period)
        v_sma = _np_sma(volumes, period)
        with np.errstate(divide='ignore', invalid='ignore'):
            vwap = np.where(~np.isnan(v_sma) & (v_sma > 0), pv_sma / v_sma, _np_sma(closes, period))

        prev_c = np.roll(closes, 1)
        tr = np.maximum(highs - lows, np.maximum(np.abs(highs - prev_c), np.abs(lows - prev_c)))
        tr[0] = highs[0] - lows[0]
        # Standard Wilder's ATR (matches TradingView / Keltner Channel)
        atr = _np_rma(tr, period)

        # Exact upper breakout channel = VWAP + atr_mult * ATR (zero hidden offset)
        upper_k = vwap + atr_mult * atr

        if need_candlesticks:
            indicator1 = [round(float(v), 2) if not np.isnan(v) else None for v in upper_k]
            indicator2 = [round(float(v), 2) if not np.isnan(v) else None for v in vwap]

        prev_upper_k = np.roll(upper_k, 1)
        prev_vwap = np.roll(vwap, 1)
        valid = (~np.isnan(upper_k)) & (~np.isnan(prev_upper_k)) & (~np.isnan(vwap)) & (~np.isnan(prev_vwap))
        vol_ok = np.where(~np.isnan(vol_ma20) & (vol_ma20 > 0), volumes >= vol_mult * vol_ma20, True)
        vwap_rising = vwap >= np.roll(vwap, 5)
        # True Breakout BUY: close crosses above Upper Keltner with rising Rolling VWAP & volume expansion
        buy_signals = valid & vwap_rising & (prev_c <= prev_upper_k) & (closes > upper_k) & (closes >= opens) & vol_ok
        # Breakdown SELL: close crosses down below Rolling VWAP (loses volume-weighted support)
        sell_signals = valid & (prev_c >= prev_vwap) & (closes < vwap)
        buy_signals[:min(n, period + 5)] = False
        sell_signals[:min(n, period + 5)] = False

    return buy_signals, sell_signals, indicator1, indicator2, indicator1_name, indicator2_name, default_trailing_stop_pct


def _compute_5model_consensus(pre, lookback=10, override_model_id=None, override_signal=None):
    """Counts how many of the 5 standard indicators signal BUY or SELL within the last `lookback` sessions."""
    closes = pre['closes']
    highs = pre['highs']
    lows = pre['lows']
    opens = pre['opens']
    volumes = pre['volumes']
    vol_ma20 = pre['vol_ma20']
    n = pre['n']
    start_idx = max(0, n - lookback)

    buy_models = []
    sell_models = []
    for m_id in STRATEGY_REGISTRY.keys():
        lbl = CONSENSUS_SHORT_LABELS.get(m_id, m_id)
        if override_model_id == m_id and override_signal is not None:
            if str(override_signal).startswith("MUA"):
                buy_models.append(lbl)
            elif str(override_signal).startswith("BÁN"):
                sell_models.append(lbl)
            continue

        buys, sells, *_ = _compute_model_signals(
            closes, highs, lows, opens, volumes, vol_ma20,
            model_id=m_id, params=None, need_candlesticks=False
        )
        sig = "HOLD"
        for idx in range(n - 1, start_idx - 1, -1):
            if buys[idx]:
                sig = "BUY"
                break
            if sells[idx]:
                sig = "SELL"
                break
        if sig == "BUY":
            buy_models.append(lbl)
        elif sig == "SELL":
            sell_models.append(lbl)

    b_cnt = len(buy_models)
    s_cnt = len(sell_models)
    total = len(STRATEGY_REGISTRY)
    h_cnt = max(0, total - b_cnt - s_cnt)

    if b_cnt >= 2 and b_cnt > s_cnt:
        direction = "BUY_STRONG"
        text = f"{b_cnt}/{total} MUA"
    elif s_cnt >= 2 and s_cnt > b_cnt:
        direction = "SELL_STRONG"
        text = f"{s_cnt}/{total} BÁN"
    elif b_cnt > s_cnt and b_cnt > 0:
        direction = "BUY"
        text = f"{b_cnt}/{total} MUA"
    elif s_cnt > b_cnt and s_cnt > 0:
        direction = "SELL"
        text = f"{s_cnt}/{total} BÁN"
    elif b_cnt > 0 and s_cnt > 0:
        direction = "MIXED"
        text = f"{b_cnt}M / {s_cnt}B"
    else:
        direction = "NEUTRAL"
        text = f"0/{total}"

    return {
        "buyCount": b_cnt,
        "sellCount": s_cnt,
        "holdCount": h_cnt,
        "totalModels": total,
        "direction": direction,
        "label": text,
        "buyModels": buy_models,
        "sellModels": sell_models,
    }


def run_backtest_core(df, model_id="ma_cross", params=None, need_candlesticks=True, initial_capital=100_000_000, pre=None, eval_start_idx=0):
    """
    Realistic Vietnam-market quantitative strategy evaluation on an in-memory DataFrame or pre-extracted NumPy dict.
    - Indicator warm-up: indicators & signals computed on full pre-window history, then simulation runs cleanly from eval_start_idx
    - Next-session ATO execution: signal observed at close[i-1] fills at open[i] (zero same-bar close look-ahead)
    - T+2 settlement guard: shares bought at session T cannot exit until i - entry_idx >= 2
    - Round-lot 100 shares (when affordable)
    - 0.40% round-trip fee & tax (0.15% buy brokerage + 0.15% sell brokerage + 0.10% VN personal income tax)
    - Clean mark-to-market accounting at period end (no artificial forced close violating T+2)
    - ATO-aligned (open-to-open) Welch t-test & per-session classification metrics
    """
    params = {**DEFAULT_MODEL_PARAMS.get(model_id, {}), **(params or {})}

    if pre is not None:
        closes = pre['closes']
        highs = pre['highs']
        lows = pre['lows']
        volumes = pre['volumes']
        opens = pre['opens']
        dates = pre['dates']
        date_keys = pre['date_keys']
        n_full = pre['n']
    else:
        n_full = len(df)
        if n_full < 15:
            return {"error": "Không đủ phiên giao dịch để tính toán chỉ báo (cần tối thiểu 15 phiên)."}
        closes = df['close'].to_numpy(dtype=np.float64)
        highs = df['high'].to_numpy(dtype=np.float64) if 'high' in df.columns else closes
        lows = df['low'].to_numpy(dtype=np.float64) if 'low' in df.columns else closes
        opens = df['open'].to_numpy(dtype=np.float64) if 'open' in df.columns else closes
        volumes = df['volume'].to_numpy(dtype=np.float64) if 'volume' in df.columns else np.ones(n_full, dtype=np.float64)
        dates = df['date'].values if 'date' in df.columns else [format_date_str(dk) for dk in df['date_key'].values]
        date_keys = df['date_key'].values

    eval_start_idx = max(0, int(eval_start_idx or 0))
    if (n_full - eval_start_idx) < 15:
        return {"error": "Không đủ phiên giao dịch để tính toán chỉ báo (cần tối thiểu 15 phiên)."}

    sl_val = params.get("stop_loss", 7.0)
    stop_loss_pct = float(sl_val) / 100.0 if sl_val and float(sl_val) > 0 else None

    tp_val = params.get("take_profit", 20.0)
    take_profit_pct = float(tp_val) / 100.0 if tp_val and float(tp_val) > 0 else None

    ts_val = params.get("trailing_stop", None)
    trailing_stop_pct = float(ts_val) / 100.0 if ts_val and float(ts_val) > 0 else None

    vol_ma20 = pre['vol_ma20'] if (pre is not None and 'vol_ma20' in pre) else _np_sma(volumes, 20)
    last_vol_ma = float(vol_ma20[-1]) if not np.isnan(vol_ma20[-1]) and vol_ma20[-1] > 0 else float(np.mean(volumes[-20:]) or 1.0)
    latest_vol_ratio = round(float(volumes[-1] / last_vol_ma), 2) if last_vol_ma > 0 else 1.0

    # Compute indicators & signals on FULL warmed-up history before slicing to evaluation window
    buy_signals, sell_signals, indicator1, indicator2, indicator1_name, indicator2_name, default_ts = _compute_model_signals(
        closes, highs, lows, opens, volumes, vol_ma20,
        model_id=model_id, params=params, need_candlesticks=need_candlesticks
    )
    if trailing_stop_pct is None and default_ts is not None:
        trailing_stop_pct = default_ts

    if eval_start_idx > 0:
        closes = closes[eval_start_idx:]
        highs = highs[eval_start_idx:]
        lows = lows[eval_start_idx:]
        opens = opens[eval_start_idx:]
        volumes = volumes[eval_start_idx:]
        dates = dates[eval_start_idx:]
        date_keys = date_keys[eval_start_idx:]
        buy_signals = buy_signals[eval_start_idx:]
        sell_signals = sell_signals[eval_start_idx:]
        if need_candlesticks:
            indicator1 = indicator1[eval_start_idx:]
            indicator2 = indicator2[eval_start_idx:]
    n = len(closes)

    # Realistic Trade Simulation: Next-Session ATO Execution + T+2 Settlement + Round-Lot 100 + 0.40% Fee/Tax
    in_position = False
    pending_buy = False
    pending_exit_reason = None
    entry_price = 0.0
    entry_cost_total = 0.0
    peak_price = 0.0
    entry_idx = 0
    shares = 0
    cash = float(initial_capital)
    trades = []
    equity_curve = []
    candlestick_items = []
    benchmark_shares = float(initial_capital) / closes[0]

    port_vals = np.zeros(n)
    bench_vals = closes * benchmark_shares
    held_after_ato = np.zeros(n, dtype=bool)

    opens_list = opens.tolist()
    closes_list = closes.tolist()
    buy_list = buy_signals.tolist()
    sell_list = sell_signals.tolist()
    sl_bound = -stop_loss_pct if stop_loss_pct else None
    ts_bound = -trailing_stop_pct if trailing_stop_pct else None
    tp_bound = take_profit_pct if take_profit_pct else None

    for i in range(n):
        current_open = opens_list[i] if opens_list[i] and opens_list[i] > 0 else closes_list[i]
        current_price = closes_list[i]
        sig_type = None
        sig_text = None

        # 1. Execute queued orders from previous session's close at today's ATO open[i]
        if in_position and pending_exit_reason is not None:
            exit_price = current_open
            gross_revenue = shares * exit_price
            net_revenue = gross_revenue * 0.9975  # 0.15% brokerage + 0.10% VN sale tax
            cash += net_revenue
            pnl_val = net_revenue - entry_cost_total
            net_trade_return = pnl_val / entry_cost_total if entry_cost_total > 0 else 0.0

            trades.append({
                "entryIdx": int(entry_idx),
                "exitIdx": int(i),
                "entryDate": dates[entry_idx],
                "entryPrice": round(entry_price, 2),
                "exitDate": dates[i],
                "exitPrice": round(exit_price, 2),
                "returnPct": round(net_trade_return * 100, 2),
                "pnl": round(pnl_val, 0),
                "durationDays": int(i - entry_idx),
                "exitReason": pending_exit_reason,
                "isWin": bool(pnl_val > 0)
            })
            in_position = False
            shares = 0
            entry_cost_total = 0.0
            peak_price = 0.0
            sig_type = "SELL"
            sig_text = pending_exit_reason
            pending_exit_reason = None

        elif not in_position and pending_buy:
            exec_price = current_open
            cost_per_share = exec_price * 1.0015  # 0.15% buy brokerage
            raw_shares = int(cash // cost_per_share) if cost_per_share > 0 else 0
            lot_shares = (raw_shares // 100) * 100 if raw_shares >= 100 else raw_shares
            if lot_shares > 0:
                total_cost = lot_shares * cost_per_share
                cash -= total_cost
                shares = lot_shares
                entry_price = exec_price
                entry_cost_total = total_cost
                peak_price = max(exec_price, current_price)
                entry_idx = i
                in_position = True
                sig_type = "BUY"
                if need_candlesticks:
                    sig_text = f"Mua ATO @ {_fmt_vnd(exec_price)}"
            pending_buy = False
        else:
            pending_buy = False

        # Exact ATO-aligned position state carried from open[i] to open[i+1] (strictly causal: decided at close[i-1])
        held_after_ato[i] = in_position

        # 2. End-of-session i evaluation (queue orders for session i+1 ATO; enforce T+2 settlement; no forced final-bar sell)
        if in_position:
            if current_price > peak_price:
                peak_price = current_price

            if i < n - 1 and (i - entry_idx) >= 2:
                # T+2 settlement satisfied: shares available to sell at next session's ATO
                unrealized_pnl = (current_price - entry_price) / entry_price if entry_price > 0 else 0.0
                drawdown_from_peak = (current_price - peak_price) / peak_price if peak_price > 0 else 0.0

                if sl_bound is not None and unrealized_pnl <= sl_bound:
                    pending_exit_reason = f"Cắt lỗ ({round(unrealized_pnl*100, 1)}%)"
                elif ts_bound is not None and peak_price > entry_price * 1.04 and drawdown_from_peak <= ts_bound:
                    pending_exit_reason = f"Trailing Stop ({round(unrealized_pnl*100, 1)}%)"
                elif tp_bound is not None and unrealized_pnl >= tp_bound:
                    pending_exit_reason = f"Chốt lời ({round(unrealized_pnl*100, 1)}%)"
                elif sell_list[i]:
                    pending_exit_reason = "Tín hiệu Bán chỉ báo"
        else:
            if buy_list[i] and i < n - 1:
                # Signal observed at close[i] -> queue buy for open[i+1]
                pending_buy = True

        port_val = cash + (shares * current_price if in_position else 0.0)
        port_vals[i] = port_val

        if need_candlesticks:
            current_date = dates[i]
            current_dk = int(date_keys[i])
            equity_curve.append({
                "date": current_date,
                "dateKey": current_dk,
                "portfolio": round(port_val, 0),
                "benchmark": round(bench_vals[i], 0),
                "inPosition": in_position
            })

            item_obj = {
                "idx": int(i),
                "date": current_date,
                "dateKey": current_dk,
                "open": round(safe_float(opens[i]), 2),
                "high": round(safe_float(highs[i]), 2),
                "low": round(safe_float(lows[i]), 2),
                "close": round(safe_float(current_price), 2),
                "volume": int(volumes[i]),
                "ind1": indicator1[i],
                "ind2": indicator2[i],
                "signal": sig_type,
                "signalText": sig_text
            }
            if buy_list[i]:
                item_obj["rawBuy"] = True
            if sell_list[i]:
                item_obj["rawSell"] = True
            candlestick_items.append(item_obj)

    open_position = None
    if in_position and shares > 0:
        cur_p = float(closes[-1])
        open_position = {
            "entryIdx": int(entry_idx),
            "entryDate": dates[entry_idx],
            "entryPrice": round(entry_price, 2),
            "currentPrice": round(cur_p, 2),
            "unrealizedPct": round((cur_p - entry_price) / entry_price * 100, 2) if entry_price > 0 else 0.0,
            "holdingDays": int((n - 1) - entry_idx)
        }

    final_portfolio = port_vals[-1]
    final_benchmark = bench_vals[-1]

    strat_return = (final_portfolio - initial_capital) / initial_capital * 100
    bench_return = (final_benchmark - initial_capital) / initial_capital * 100

    years = max(0.1, n / 250.0)
    cagr = ((final_portfolio / initial_capital) ** (1.0 / years) - 1.0) * 100 if final_portfolio > 0 else -100.0

    total_trades = len(trades)
    winning_trades = sum(1 for t in trades if t["isWin"])
    losing_trades = total_trades - winning_trades
    win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0

    total_gains = sum(t["pnl"] for t in trades if t["pnl"] > 0)
    total_losses = abs(sum(t["pnl"] for t in trades if t["pnl"] < 0))
    profit_factor = (total_gains / total_losses) if total_losses > 0 else (99.0 if total_gains > 0 else 1.0)

    # Max Drawdown
    peak_vals = np.maximum.accumulate(port_vals)
    drawdowns = (port_vals - peak_vals) / peak_vals * 100
    max_drawdown = abs(float(np.min(drawdowns)))

    bench_peaks = np.maximum.accumulate(bench_vals)
    bench_dds = (bench_vals - bench_peaks) / bench_peaks * 100
    bench_mdd = abs(float(np.min(bench_dds)))

    if need_candlesticks:
        for idx, dd in enumerate(drawdowns):
            equity_curve[idx]["drawdown"] = round(float(dd), 2)

    # Exact ATO-aligned Open-to-Open returns for Welch t-test & Binary Classification
    eff_opens = np.where(opens > 0, opens, closes)
    o2o_returns = np.diff(eff_opens) / np.where(eff_opens[:-1] > 0, eff_opens[:-1], 1.0)
    held_mask = held_after_ato[:-1]  # True iff position is held from open[i] to open[i+1]
    in_rets = o2o_returns[held_mask]
    out_rets = o2o_returns[~held_mask]
    trend_t_stat, trend_p_val, trend_mean_in_d, trend_mean_out_d = _fast_welch_ttest_greater(in_rets, out_rets)
    trend_in_days = int(np.sum(held_mask))
    trend_out_days = int(np.sum(~held_mask))
    trend_edge_annual = round((trend_mean_in_d - trend_mean_out_d) * 250.0 / 100.0 * 100.0, 2)
    is_trend_sig = bool(trend_p_val < 0.05 and trend_mean_in_d > trend_mean_out_d)

    has_exposure = (total_trades > 0) or (trend_in_days > 0) or in_position

    # Sharpe ratio & Information Ratio (standard sample std ddof=1, consistent with client window calc)
    port_returns = np.diff(port_vals) / np.where(port_vals[:-1] > 0, port_vals[:-1], 1.0)
    bench_returns = np.diff(bench_vals) / np.where(bench_vals[:-1] > 0, bench_vals[:-1], 1.0)
    port_std = float(np.std(port_returns, ddof=1)) if len(port_returns) > 1 else 0.0
    volatility_annual = float(port_std * np.sqrt(250) * 100) if port_std > 1e-8 else 0.0

    rf_daily = 0.05 / 250.0
    excess_returns = port_returns - rf_daily
    std_excess = float(np.std(excess_returns, ddof=1)) if len(excess_returns) > 1 else 0.0
    if (not has_exposure) or port_std < 1e-8 or std_excess < 1e-8:
        sharpe_ratio = 0.0
    else:
        sharpe_ratio = float(np.mean(excess_returns) / std_excess * np.sqrt(250))

    active_returns = port_returns - bench_returns
    tracking_error = float(np.std(active_returns, ddof=1) * np.sqrt(250)) if len(active_returns) > 1 else 0.0
    info_ratio = float(np.mean(active_returns) * 250 / tracking_error) if tracking_error > 1e-8 else 0.0

    # Textbook Target Semi-Deviation & Sortino Ratio (rf = 5%/yr): sqrt(mean(min(r - rf, 0)^2)) * sqrt(250)
    if (not has_exposure) or port_std < 1e-8 or len(excess_returns) <= 1:
        sortino_ratio = 0.0
    else:
        downside_sq = np.minimum(excess_returns, 0.0) ** 2
        downside_dev_annual = float(np.sqrt(np.mean(downside_sq)) * np.sqrt(250))
        sortino_ratio = float(np.mean(excess_returns) * 250 / downside_dev_annual) if downside_dev_annual > 1e-8 else (2.0 if sharpe_ratio > 0 else 0.0)

    # Calmar Ratio = CAGR / Max Drawdown
    calmar_ratio = float(cagr / max_drawdown) if max_drawdown > 1e-6 and has_exposure else 0.0

    # 2. Paired t-test vs Buy & Hold (Daily active return d_t = r_strategy - r_stock)
    alpha_t_stat, alpha_p_val = _fast_paired_ttest_greater(active_returns)
    is_alpha_sig = bool(alpha_p_val < 0.05 and (strat_return - bench_return) > 0)

    # 3. Legacy trade-level tests (kept in drilldown detail)
    trade_rets = [t["returnPct"] for t in trades]
    t_stat, p_val = _fast_ttest_1samp_zero(trade_rets)
    binom_p_val = _fast_binom_p(winning_trades, total_trades)

    # 4. Per-Session Binary Classification Metrics (ATO-aligned Open-to-Open)
    n_eval = len(o2o_returns)
    if n_eval > 0:
        up_mask = o2o_returns > 0
        down_mask = ~up_mask
        cls_tp = int(np.sum(held_mask & up_mask))
        cls_fp = int(np.sum(held_mask & down_mask))
        cls_tn = int(np.sum((~held_mask) & down_mask))
        cls_fn = int(np.sum((~held_mask) & up_mask))
        cls_accuracy = (cls_tp + cls_tn) / n_eval * 100.0
        cls_precision = (cls_tp / (cls_tp + cls_fp) * 100.0) if (cls_tp + cls_fp) > 0 else 0.0
        cls_recall = (cls_tp / (cls_tp + cls_fn) * 100.0) if (cls_tp + cls_fn) > 0 else 0.0
        cls_f1 = (2.0 * cls_precision * cls_recall / (cls_precision + cls_recall)) if (cls_precision + cls_recall) > 0 else 0.0
    else:
        cls_tp = cls_fp = cls_tn = cls_fn = 0
        cls_accuracy = cls_precision = cls_recall = cls_f1 = 0.0

    # Latest Signal in last 10 sessions (Vietnamese price formatting)
    latest_signal = "NẮM GIỮ / TRUNG LẬP"
    signal_date = dates[-1]
    lookback = min(10, n)
    for idx in range(n - 1, n - lookback - 1, -1):
        if buy_signals[idx]:
            latest_signal = f"MUA (@ {_fmt_vnd(closes[idx])})"
            signal_date = dates[idx]
            break
        elif sell_signals[idx]:
            latest_signal = f"BÁN (@ {_fmt_vnd(closes[idx])})"
            signal_date = dates[idx]
            break

    # Strategy Explanation
    model_meta = STRATEGY_REGISTRY.get(model_id, {})
    m_name = model_meta.get("name", model_id)
    if strat_return > bench_return:
        verdict = f"Chiến lược {m_name} mang lại hiệu suất vượt trội (+{round(strat_return - bench_return, 2)}% so với Buy & Hold) nhờ khả năng né tránh các đợt sụt giảm lớn trong thị trường điều chỉnh."
    else:
        verdict = f"Chiến lược {m_name} có tỷ suất sinh lời thấp hơn Buy & Hold ({round(strat_return - bench_return, 2)}%), thường do ảnh hưởng bởi hiện tượng whipsaw (tín hiệu giả) khi thị trường đi ngang hoặc sideway kéo dài."

    return {
        "modelId": model_id,
        "modelName": m_name,
        "indicator1Name": indicator1_name,
        "indicator2Name": indicator2_name,
        "riskParams": {
            "stopLoss": stop_loss_pct,
            "takeProfit": take_profit_pct,
            "trailingStop": trailing_stop_pct
        },
        "openPosition": open_position,
        "metrics": {
            "strategyReturn": round(strat_return, 2),
            "benchmarkReturn": round(bench_return, 2),
            "cagr": round(cagr, 2),
            "winRate": round(win_rate, 1),
            "totalTrades": total_trades,
            "winningTrades": winning_trades,
            "losingTrades": losing_trades,
            "profitFactor": round(profit_factor, 2),
            "maxDrawdown": round(max_drawdown, 2),
            "benchmarkDrawdown": round(bench_mdd, 2),
            "volatility": round(volatility_annual, 2),
            "sharpeRatio": round(sharpe_ratio, 2),
            "sortinoRatio": round(sortino_ratio, 2),
            "calmarRatio": round(calmar_ratio, 2),
            "informationRatio": round(info_ratio, 2),
            "tStat": round(t_stat, 2),
            "pValue": round(p_val, 4),
            "binomPValue": round(binom_p_val, 4),
            "trendTStat": round(trend_t_stat, 2),
            "trendPValue": round(trend_p_val, 4),
            "trendMeanInPct": round(trend_mean_in_d, 3),
            "trendMeanOutPct": round(trend_mean_out_d, 3),
            "trendEdgeAnnual": trend_edge_annual,
            "trendInDays": trend_in_days,
            "trendOutDays": trend_out_days,
            "isTrendSignificant": is_trend_sig,
            "alphaTStat": round(alpha_t_stat, 2),
            "alphaPValue": round(alpha_p_val, 4),
            "isAlphaSignificant": is_alpha_sig,
            "isStatSignificant": bool(is_trend_sig and strat_return > 0),
            "tp": cls_tp,
            "fp": cls_fp,
            "tn": cls_tn,
            "fn": cls_fn,
            "evalSessions": n_eval,
            "accuracy": round(cls_accuracy, 1),
            "precision": round(cls_precision, 1),
            "recall": round(cls_recall, 1),
            "f1Score": round(cls_f1, 1)
        },
        "latestSignal": latest_signal,
        "signalDate": signal_date,
        "lastPrice": closes[-1],
        "volumeRatio": latest_vol_ratio,
        "equityCurve": equity_curve,
        "candlesticks": candlestick_items,
        "trades": trades,
        "explanation": verdict
    }

# ═════════════════════════════════════════════════════════════════════════════
# 4. SINGLE-STOCK BACKTEST (1 TICKER X 1 MODEL)
# ═════════════════════════════════════════════════════════════════════════════

def run_backtest(ticker="FPT", model_id="ma_cross", params=None, start_date=None, end_date=None, initial_capital=100_000_000, con=None):
    if params is None:
        params = {}
    owned_con = False
    if con is None:
        con = get_db_con()
        owned_con = True

    try:
        where_clauses = ["ticker = ?"]
        query_params = [ticker]
        sd_int = None

        if start_date and str(start_date).lower() != 'all':
            try:
                sd_int = int(str(start_date).replace("-", ""))
                warmup_sd = _subtract_warmup_date(sd_int, calendar_days=240)
                where_clauses.append("date_key >= ?")
                query_params.append(warmup_sd)
            except Exception:
                sd_int = None

        if end_date and str(end_date).lower() != 'all':
            try:
                ed_int = int(str(end_date).replace("-", ""))
                where_clauses.append("date_key <= ?")
                query_params.append(ed_int)
            except Exception:
                pass

        sql = f"""
            SELECT date_key, open, high, low, close, volume,
                   CAST(date_key AS VARCHAR) AS ds
            FROM mart.fact_stock_price
            WHERE {" AND ".join(where_clauses)}
            ORDER BY date_key ASC
        """
        df = con.execute(sql, query_params).df()
        if df.empty or len(df) < 15:
            return {"error": f"Không đủ dữ liệu lịch sử giá cho mã {ticker} trong khoảng thời gian đã chọn (cần tối thiểu 15 phiên)."}

        eval_start_idx = 0
        if sd_int is not None:
            dks = df['date_key'].to_numpy()
            eval_start_idx = int(np.searchsorted(dks, sd_int, side='left'))
            if (len(df) - eval_start_idx) < 15:
                return {"error": f"Không đủ dữ liệu lịch sử giá cho mã {ticker} trong khoảng thời gian đã chọn (cần tối thiểu 15 phiên)."}

        df['date'] = df['ds'].apply(format_date_str)
        res = run_backtest_core(df, model_id=model_id, params=params, need_candlesticks=True, initial_capital=initial_capital, eval_start_idx=eval_start_idx)
        res["ticker"] = ticker
        return res
    finally:
        if owned_con and con:
            try: con.close()
            except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
# 5. MULTI-MODEL COMPARISON (1 TICKER X MULTI MODELS) - ULTRA FAST
# ═════════════════════════════════════════════════════════════════════════════

def run_compare_models(ticker="FPT", start_date=None, end_date=None):
    """Fetches stock data ONCE from DuckDB (with warm-up buffer) and computes all 5 models in-memory (< 0.25s)."""
    con = None
    try:
        con = get_db_con()
        where_clauses = ["ticker = ?"]
        query_params = [ticker]
        sd_int = None

        if start_date and str(start_date).lower() != 'all':
            try:
                sd_int = int(str(start_date).replace("-", ""))
                warmup_sd = _subtract_warmup_date(sd_int, calendar_days=240)
                where_clauses.append("date_key >= ?")
                query_params.append(warmup_sd)
            except Exception:
                sd_int = None

        if end_date and str(end_date).lower() != 'all':
            try:
                ed_int = int(str(end_date).replace("-", ""))
                where_clauses.append("date_key <= ?")
                query_params.append(ed_int)
            except Exception:
                pass

        sql = f"""
            SELECT date_key, open, high, low, close, volume,
                   CAST(date_key AS VARCHAR) AS ds
            FROM mart.fact_stock_price
            WHERE {" AND ".join(where_clauses)}
            ORDER BY date_key ASC
        """
        df = con.execute(sql, query_params).df()
        if df.empty or len(df) < 15:
            return {"error": f"Không đủ dữ liệu lịch sử giá cho mã {ticker} (cần tối thiểu 15 phiên)."}

        eval_start_idx = 0
        if sd_int is not None:
            eval_start_idx = int(np.searchsorted(df['date_key'].to_numpy(), sd_int, side='left'))
            if (len(df) - eval_start_idx) < 15:
                return {"error": f"Không đủ dữ liệu lịch sử giá cho mã {ticker} (cần tối thiểu 15 phiên)."}

        df['date'] = df['ds'].apply(format_date_str)

        results = []
        for m_id, s in STRATEGY_REGISTRY.items():
            bt = run_backtest_core(df, model_id=m_id, need_candlesticks=False, eval_start_idx=eval_start_idx)
            if "error" in bt:
                continue
            m = bt["metrics"]
            results.append({
                "modelId": m_id,
                "name": s["name"],
                "shortName": s["name"].split(" (")[0],
                "category": s["category"],
                "strategyReturn": m["strategyReturn"],
                "benchmarkReturn": m["benchmarkReturn"],
                "winRate": m["winRate"],
                "totalTrades": m["totalTrades"],
                "winningTrades": m["winningTrades"],
                "losingTrades": m["losingTrades"],
                "maxDrawdown": m["maxDrawdown"],
                "sharpeRatio": m["sharpeRatio"],
                "profitFactor": m["profitFactor"],
                "isStatSignificant": m["isStatSignificant"],
                "verdict": "Vượt trội (+{:.1f}%)".format(m["strategyReturn"] - m["benchmarkReturn"]) if m["strategyReturn"] > m["benchmarkReturn"] else "Thấp hơn ({:.1f}%)".format(m["strategyReturn"] - m["benchmarkReturn"])
            })

        results.sort(key=lambda x: x["strategyReturn"], reverse=True)
        return {
            "ticker": ticker,
            "startDate": start_date or "Toàn bộ",
            "endDate": end_date or "Hiện tại",
            "models": results
        }
    finally:
        if con:
            try: con.close()
            except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
# 6. ECONOMIC CYCLE BACKTEST (1 TICKER X 1 MODEL X 4 CYCLES) - ULTRA FAST
# ═════════════════════════════════════════════════════════════════════════════

def run_cycle_backtest(ticker="FPT", model_id="ma_cross"):
    """Fetches history ONCE (with pre-2020 warm-up buffer) and evaluates 4 economic cycles cleanly (< 0.20s)."""
    con = None
    try:
        con = get_db_con()
        warmup_2020 = _subtract_warmup_date(20200101, calendar_days=240)
        sql = """
            SELECT date_key, open, high, low, close, volume,
                   CAST(date_key AS VARCHAR) AS ds
            FROM mart.fact_stock_price
            WHERE ticker = ? AND date_key >= ?
            ORDER BY date_key ASC
        """
        df = con.execute(sql, [ticker, warmup_2020]).df()
        if df.empty or len(df) < 15:
            return {"error": f"Không đủ dữ liệu cho mã {ticker} từ năm 2020 đến nay."}

        df['date'] = df['ds'].apply(format_date_str)

        results = []
        for c in ECONOMIC_CYCLES:
            warmup_c = _subtract_warmup_date(c["start"], calendar_days=240)
            sub_df = df[(df['date_key'] >= warmup_c) & (df['date_key'] <= c["end"])].reset_index(drop=True)
            if len(sub_df) < 15:
                continue
            eval_idx = int(np.searchsorted(sub_df['date_key'].to_numpy(), c["start"], side='left'))
            if (len(sub_df) - eval_idx) < 15:
                continue
            bt = run_backtest_core(sub_df, model_id=model_id, need_candlesticks=False, eval_start_idx=eval_idx)
            if "error" in bt:
                continue
            m = bt["metrics"]
            results.append({
                "cycleId": c["id"],
                "cycleName": c["name"],
                "description": c["description"],
                "strategyReturn": m["strategyReturn"],
                "benchmarkReturn": m["benchmarkReturn"],
                "winRate": m["winRate"],
                "totalTrades": m["totalTrades"],
                "maxDrawdown": m["maxDrawdown"],
                "sharpeRatio": m["sharpeRatio"]
            })

        return {
            "ticker": ticker,
            "modelId": model_id,
            "modelName": STRATEGY_REGISTRY.get(model_id, {}).get("name", model_id),
            "cycles": results
        }
    finally:
        if con:
            try: con.close()
            except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
# 7. MULTI-STOCK STRATEGY SCREENER (ALL BASKETS & SECTORS) - ULTRA FAST
# ═════════════════════════════════════════════════════════════════════════════

def _classify_verdict(is_trend_sig, is_alpha_sig, trend_p_val, alpha_p_val, strat_ret, alpha, sharpe, total_trades=1):
    """
    Strict, transparent statistical + risk-adjusted validation classification:
    - Never labels a losing (strat_ret <= 0), negative/zero-Sharpe (sharpe <= 0), or 0-trade model as 'Khả quan' or 'Đạt chuẩn'.
    - top ('Đạt chuẩn'): Welch Trend t-test p_trend < 0.05 (holds up > cash), net profit > 0%, Sharpe >= 0.4, >= 2 completed trades.
    - ok ('Khả quan'): Net profit > 0% & Sharpe > 0 with statistical edge (p_trend < 0.15 or p_alpha < 0.10 or Alpha > 0 & Sharpe >= 0.2).
    - poor ('Chưa đạt'): Fails net profitability, positive risk-adjusted return, or statistical edge.
    """
    if total_trades <= 0 or strat_ret <= 0 or sharpe <= 0:
        return "poor", "Chưa đạt"
    if is_trend_sig and strat_ret > 0 and sharpe >= 0.4 and total_trades >= 2:
        return "top", "Đạt chuẩn"
    if (
        is_trend_sig
        or is_alpha_sig
        or trend_p_val < 0.15
        or (alpha_p_val < 0.10 and alpha > 0)
        or (alpha > 0 and sharpe >= 0.2)
    ):
        return "ok", "Khả quan"
    return "poor", "Chưa đạt"


def _rank_eval_tuple(verdict, total_trades, is_trend_sig, is_alpha_sig, sharpe, alpha, trend_p):
    """Shared ranking key matching Tab II Matrix so Auto-Best Screener picks the exact same winning preset."""
    vr = 2 if verdict == "top" else (1 if verdict == "ok" else 0)
    has_trades = 1 if int(total_trades or 0) > 0 else 0
    return (
        vr,
        has_trades,
        1 if is_trend_sig else 0,
        1 if is_alpha_sig else 0,
        round(float(sharpe), 3),
        round(float(alpha), 2),
        round(-float(trend_p), 4),
    )


def run_multi_stock_screener(model_id="ma_cross", params=None, basket="VN30", start_date=None, end_date=None, limit_stocks=50):
    """
    Executes 1 SINGLE batch SQL query for the entire basket, then evaluates in memory (< 0.35s).
    Supports auto_best=True (picks best of the 3 Matrix parameter presets per stock for the selected indicator)
    or fixed/custom indicator params across all stocks.
    """
    if params is None:
        params = {}
    auto_best = bool(params.get("auto_best", False))
    clean_params = {k: v for k, v in params.items() if k != "auto_best"}
    con = None
    try:
        con = get_db_con()

        # Identify target tickers by basket
        basket_str = str(basket).strip()
        b_upper = basket_str.upper()
        if basket_str.startswith("IND:"):
            ind_name = basket_str[4:].strip()
            tickers_df = con.execute(
                "SELECT ticker, company_name, industry, exchange FROM mart.dim_company WHERE industry = ? ORDER BY is_vn30 DESC, ticker ASC",
                [ind_name]
            ).df()
        elif b_upper == "VN30":
            tickers_df = con.execute("SELECT ticker, company_name, industry, exchange FROM mart.dim_company WHERE is_vn30 = true ORDER BY ticker ASC").df()
        elif b_upper == "TOP50":
            tickers_df = con.execute("SELECT ticker, company_name, industry, exchange FROM mart.dim_company ORDER BY is_vn30 DESC, charter_capital DESC NULLS LAST, ticker ASC LIMIT 50").df()
        elif b_upper in ["NGAN_HANG", "BANK"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry, exchange FROM mart.dim_company
                WHERE industry LIKE '%Ngân hàng%' OR industry LIKE '%Bank%' OR ticker IN ('VCB','BID','CTG','MBB','TCB','VPB','ACB','HDB','VIB','STB','SHB','TPB','MSB','LPB','EIB','OCB')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["BAT_DONG_SAN", "BDS"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry, exchange FROM mart.dim_company
                WHERE industry LIKE '%Bất động sản%' OR ticker IN ('VHM','VIC','NVL','DXG','DIG','PDR','KDH','NLG','VRE','KBC','CEO','HQC','SZC')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["CHUNG_KHOAN", "CK"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry, exchange FROM mart.dim_company
                WHERE industry LIKE '%Chứng khoán%' OR ticker IN ('SSI','VND','VCI','HCM','SHS','MBS','FTS','BSI','CTS','AGR','VIX')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["THEP", "STEEL"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry, exchange FROM mart.dim_company
                WHERE industry LIKE '%Thép%' OR industry LIKE '%Kim loại%' OR industry LIKE '%Tài nguyên Cơ bản%' OR ticker IN ('HPG','HSG','NKG','TLH','POM','VGS')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["DAU_KHI", "OIL"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry, exchange FROM mart.dim_company
                WHERE industry LIKE '%Dầu khí%' OR industry LIKE '%Năng lượng%' OR ticker IN ('GAS','PVD','PVS','BSR','PLX','PVT','PVC','PVB')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["CONG_NGHE", "TECH"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry, exchange FROM mart.dim_company
                WHERE industry LIKE '%Công nghệ%' OR ticker IN ('FPT','CMG','FOX','ELC','SAM','ITD')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["BAN_LE", "RETAIL"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry, exchange FROM mart.dim_company
                WHERE industry LIKE '%Bán lẻ%' OR ticker IN ('MWG','PNJ','FRT','DGW','PET')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper == "HOSE":
            tickers_df = con.execute("SELECT ticker, company_name, industry, exchange FROM mart.dim_company WHERE exchange = 'HOSE' ORDER BY is_vn30 DESC, ticker ASC").df()
        elif b_upper == "HNX30":
            tickers_df = con.execute("SELECT ticker, company_name, industry, exchange FROM mart.dim_company WHERE is_hnx30 = true ORDER BY ticker ASC").df()
        elif b_upper in ["ALL", "TOAN_BO", "MARKET"]:
            tickers_df = con.execute("SELECT ticker, company_name, industry, exchange FROM mart.dim_company ORDER BY is_vn30 DESC, is_hnx30 DESC, ticker ASC").df()
        elif "," in basket_str or " " in basket_str or ";" in basket_str:
            # Custom list of tickers separated by comma, space or semicolon
            raw_tokens = re.split(r'[,;\s]+', basket_str)
            custom_list = [t.strip().upper() for t in raw_tokens if t.strip()]
            if custom_list:
                placeholders = ','.join(['?'] * len(custom_list))
                tickers_df = con.execute(f"SELECT ticker, company_name, industry, exchange FROM mart.dim_company WHERE ticker IN ({placeholders}) ORDER BY ticker ASC", custom_list).df()
            else:
                tickers_df = con.execute("SELECT ticker, company_name, industry, exchange FROM mart.dim_company ORDER BY is_vn30 DESC, ticker ASC LIMIT ?", [limit_stocks]).df()
        else:
            # Check if basket is a single specific ticker
            single_match = con.execute("SELECT ticker, company_name, industry, exchange FROM mart.dim_company WHERE ticker = ?", [b_upper]).df()
            if not single_match.empty:
                tickers_df = single_match
            else:
                tickers_df = con.execute("SELECT ticker, company_name, industry, exchange FROM mart.dim_company ORDER BY is_vn30 DESC, ticker ASC LIMIT ?", [limit_stocks]).df()

        if tickers_df.empty:
            return {"error": f"Không tìm thấy cổ phiếu nào thuộc danh mục {basket}."}

        comp_dict = dict(zip(tickers_df['ticker'], tickers_df['company_name'].fillna('')))
        ind_dict = dict(zip(tickers_df['ticker'], tickers_df['industry'].fillna('Chưa phân loại'))) if 'industry' in tickers_df.columns else {}
        exch_dict = dict(zip(tickers_df['ticker'], tickers_df['exchange'].fillna('HOSE'))) if 'exchange' in tickers_df.columns else {}
        target_tickers = tickers_df['ticker'].tolist()

        sd_int = 20200101
        if start_date and str(start_date).lower() != 'all':
            try:
                sd_int = int(str(start_date).replace("-", ""))
            except Exception:
                pass

        ed_int = None
        if end_date and str(end_date).lower() != 'all':
            try:
                ed_int = int(str(end_date).replace("-", ""))
            except Exception:
                pass

        # 1 Single SQL query for all target tickers (with 240-calendar-day indicator warm-up buffer)
        warmup_sd = _subtract_warmup_date(sd_int, calendar_days=240)
        placeholders = ','.join(['?'] * len(target_tickers))
        end_clause = " AND date_key <= ?" if ed_int is not None else ""
        sql = f"""
            SELECT ticker, date_key, open, high, low, close, volume,
                   CAST(date_key AS VARCHAR) AS ds
            FROM mart.fact_stock_price
            WHERE ticker IN ({placeholders}) AND date_key >= ?{end_clause}
            ORDER BY ticker, date_key ASC
        """
        q_args = [*target_tickers, warmup_sd] + ([ed_int] if ed_int is not None else [])
        all_prices_df = con.execute(sql, q_args).df()
        if all_prices_df.empty:
            return {"error": "Không tìm thấy dữ liệu giá cho danh mục này."}

        all_prices_df['date'] = all_prices_df['ds'].apply(format_date_str)

        prepared_tickers = []
        eval_min_dk = None
        eval_max_dk = None
        for t, grp in all_prices_df.groupby('ticker'):
            dks_arr = grp['date_key'].to_numpy()
            eval_idx = int(np.searchsorted(dks_arr, sd_int, side='left'))
            if (len(grp) - eval_idx) < 15:
                continue
            cur_min_dk = int(dks_arr[eval_idx])
            cur_max_dk = int(dks_arr[-1])
            if eval_min_dk is None or cur_min_dk < eval_min_dk:
                eval_min_dk = cur_min_dk
            if eval_max_dk is None or cur_max_dk > eval_max_dk:
                eval_max_dk = cur_max_dk
            closes_arr = grp['close'].to_numpy(dtype=np.float64)
            vols_arr = grp['volume'].to_numpy(dtype=np.float64)
            pre = {
                'closes': closes_arr,
                'highs': grp['high'].to_numpy(dtype=np.float64),
                'lows': grp['low'].to_numpy(dtype=np.float64),
                'opens': grp['open'].to_numpy(dtype=np.float64),
                'volumes': vols_arr,
                'dates': grp['date'].values,
                'date_keys': dks_arr,
                'n': len(grp),
                'vol_ma20': _np_sma(vols_arr, 20),
            }
            prepared_tickers.append((t, grp, pre, eval_idx))

        def _eval_basket_with_params(run_params):
            rows_out = []
            for t, grp, pre, eval_idx in prepared_tickers:
                bt = run_backtest_core(
                    grp, model_id=model_id, params=run_params,
                    need_candlesticks=False, pre=pre, eval_start_idx=eval_idx
                )
                if "error" in bt:
                    continue
                m = bt["metrics"]
                strat_ret = float(m["strategyReturn"])
                alpha = round(strat_ret - float(m["benchmarkReturn"]), 2)
                sharpe = float(m["sharpeRatio"])
                trend_p = float(m.get("trendPValue", 1.0))
                alpha_p = float(m.get("alphaPValue", 1.0))
                is_trend_sig = bool(m.get("isTrendSignificant", False))
                is_alpha_sig = bool(m.get("isAlphaSignificant", False))
                verdict, verdict_label = _classify_verdict(
                    is_trend_sig, is_alpha_sig, trend_p, alpha_p, strat_ret, alpha, sharpe, int(m.get("totalTrades", 0))
                )
                rows_out.append((t, pre, bt, verdict, verdict_label, strat_ret, alpha, sharpe, is_trend_sig, is_alpha_sig))
            return rows_out

        selected_preset_meta = None
        if auto_best:
            presets = MATRIX_PARAM_PRESETS.get(model_id, [])
            best_score = (-999.0, -999.0, -999.0, -999.0, -999.0)
            chosen_rows = []
            for p_meta in presets:
                cand_rows = _eval_basket_with_params(p_meta["params"])
                if not cand_rows:
                    continue
                n_c = len(cand_rows)
                top_pct = (sum(1 for r in cand_rows if r[3] == "top") / n_c) * 100.0
                sig_pct = (sum(1 for r in cand_rows if r[8]) / n_c) * 100.0
                avg_sh = float(np.mean([r[7] for r in cand_rows]))
                avg_al = float(np.mean([r[6] for r in cand_rows]))
                avg_rt = float(np.mean([r[5] for r in cand_rows]))
                # Exact same basket-level ranking order as Tab II Matrix paramSummary
                score = (round(top_pct, 1), round(sig_pct, 1), round(avg_sh, 2), round(avg_al, 2), round(avg_rt, 2))
                if score > best_score:
                    best_score = score
                    selected_preset_meta = p_meta
                    chosen_rows = cand_rows
            active_params = dict(selected_preset_meta["params"]) if selected_preset_meta else {**DEFAULT_MODEL_PARAMS.get(model_id, {})}
        else:
            active_params = {**DEFAULT_MODEL_PARAMS.get(model_id, {}), **clean_params}
            chosen_rows = _eval_basket_with_params(clean_params)

        results = []
        dist = {"buy": 0, "hold": 0, "sell": 0}
        override_consensus = bool(auto_best or bool(clean_params))
        for t, pre, bt, verdict, verdict_label, strat_ret, alpha, sharpe, is_trend_sig, is_alpha_sig in chosen_rows:
            m = bt["metrics"]
            sig = bt["latestSignal"]
            is_buy = sig.startswith("MUA")
            is_sell = sig.startswith("BÁN")

            if is_buy:
                dist["buy"] += 1
            elif is_sell:
                dist["sell"] += 1
            else:
                dist["hold"] += 1

            consensus = _compute_5model_consensus(
                pre,
                lookback=10,
                override_model_id=model_id if override_consensus else None,
                override_signal=sig if override_consensus else None,
            )

            results.append({
                "ticker": t,
                "companyName": comp_dict.get(t, t),
                "industry": ind_dict.get(t, "Chưa phân loại") or "Chưa phân loại",
                "exchange": exch_dict.get(t, "HOSE") or "HOSE",
                "params": active_params,
                "latestPrice": bt["lastPrice"],
                "latestSignal": sig,
                "signalDate": bt["signalDate"],
                "volumeRatio": bt.get("volumeRatio", 1.0),
                "consensus": consensus,
                "consensusBuyCount": consensus["buyCount"],
                "consensusSellCount": consensus["sellCount"],
                "consensusScore": consensus["buyCount"] - consensus["sellCount"],
                "returnPct": m["strategyReturn"],
                "benchmarkPct": m["benchmarkReturn"],
                "alpha": alpha,
                "winRate": m["winRate"],
                "totalTrades": m["totalTrades"],
                "profitFactor": m["profitFactor"],
                "maxDrawdown": m["maxDrawdown"],
                "sharpeRatio": m["sharpeRatio"],
                "pValue": m["pValue"],
                "trendPValue": m["trendPValue"],
                "trendMeanInPct": m.get("trendMeanInPct", 0.0),
                "trendMeanOutPct": m.get("trendMeanOutPct", 0.0),
                "tp": int(m.get("tp", 0)),
                "fp": int(m.get("fp", 0)),
                "tn": int(m.get("tn", 0)),
                "fn": int(m.get("fn", 0)),
                "evalSessions": int(m.get("evalSessions", 0)),
                "accuracy": safe_float(m.get("accuracy", 0.0)),
                "precision": safe_float(m.get("precision", 0.0)),
                "recall": safe_float(m.get("recall", 0.0)),
                "f1Score": safe_float(m.get("f1Score", 0.0)),
                "alphaPValue": m["alphaPValue"],
                "isTrendSig": is_trend_sig,
                "isStatSig": m["isStatSignificant"],
                "verdict": verdict,
                "verdictLabel": verdict_label,
            })

        results.sort(key=lambda x: (x["sharpeRatio"], x["returnPct"]), reverse=True)
        return {
            "modelId": model_id,
            "autoBest": auto_best,
            "selectedPreset": (
                {
                    "key": selected_preset_meta["key"],
                    "label": selected_preset_meta["label"],
                    "regime": selected_preset_meta["regime"],
                    "params": dict(selected_preset_meta["params"]),
                }
                if selected_preset_meta is not None
                else None
            ),
            "basket": basket,
            "startDate": format_date_str(str(eval_min_dk if eval_min_dk is not None else all_prices_df['date_key'].min())),
            "endDate": format_date_str(str(eval_max_dk if eval_max_dk is not None else all_prices_df['date_key'].max())),
            "count": len(results),
            "distribution": dist,
            "screenerResults": results
        }
    finally:
        if con:
            try: con.close()
            except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
# 8. MACRO & COMMODITY INTERMARKET IMPACT ENGINE (ANY STOCK X ANY MACRO)
# ═════════════════════════════════════════════════════════════════════════════

def run_macro_impact(ticker="GAS", macro_symbol="CL=F", start_date=None, end_date=None):
    con = None
    try:
        con = get_db_con()
        date_clauses = []
        date_params = []

        if start_date and str(start_date).lower() != 'all':
            try:
                sd_int = int(str(start_date).replace("-", ""))
                date_clauses.append("date_key >= ?")
                date_params.append(sd_int)
            except Exception:
                pass

        if end_date and str(end_date).lower() != 'all':
            try:
                ed_int = int(str(end_date).replace("-", ""))
                date_clauses.append("date_key <= ?")
                date_params.append(ed_int)
            except Exception:
                pass

        extra_filter = (" AND " + " AND ".join(date_clauses)) if date_clauses else ""
        sql = f"""
            WITH macro AS (
                SELECT date_key, close_price AS macro_price
                FROM mart.fact_global_macro
                WHERE symbol = ?{extra_filter}
            ),
            stock AS (
                SELECT date_key, close AS stock_price
                FROM mart.fact_stock_price
                WHERE ticker = ?{extra_filter}
            )
            SELECT m.date_key, m.macro_price, s.stock_price,
                   CAST(m.date_key AS VARCHAR) AS ds
            FROM macro m
            JOIN stock s ON m.date_key = s.date_key
            ORDER BY m.date_key ASC
        """
        df = con.execute(sql, [macro_symbol, *date_params, ticker, *date_params]).df()
        if df.empty or len(df) < 10:
            return {"error": f"Không đủ phiên giao dịch trùng khớp giữa mã {ticker} và tài sản vĩ mô {macro_symbol} (cần tối thiểu 10 phiên)."}

        df['date'] = df['ds'].apply(format_date_str)
        df['macro_ret'] = df['macro_price'].pct_change()
        df['stock_ret'] = df['stock_price'].pct_change()

        clean = df.dropna().copy()
        n = len(clean)

        p_price, p_price_pval = stats.pearsonr(clean['macro_price'], clean['stock_price'])
        s_price, s_price_pval = stats.spearmanr(clean['macro_price'], clean['stock_price'])
        p_ret, p_ret_pval = stats.pearsonr(clean['macro_ret'], clean['stock_ret'])
        s_ret, s_ret_pval = stats.spearmanr(clean['macro_ret'], clean['stock_ret'])

        slope, intercept, r_value, p_value, std_err = stats.linregress(clean['macro_ret'], clean['stock_ret'])
        beta = safe_float(slope)
        alpha = safe_float(intercept * 250 * 100)
        r_squared = safe_float(r_value ** 2)

        # Lead-Lag Cross Correlation (-5 to +5 lags)
        lags_data = []
        max_corr = -999.0
        optimal_lag = 0

        for k in range(-5, 6):
            if k >= 0:
                shifted_macro = clean['macro_ret'].shift(k)
                sub_df = pd.concat([shifted_macro, clean['stock_ret']], axis=1).dropna()
                c = sub_df.iloc[:, 0].corr(sub_df.iloc[:, 1])
            else:
                shifted_stock = clean['stock_ret'].shift(-k)
                sub_df = pd.concat([clean['macro_ret'], shifted_stock], axis=1).dropna()
                c = sub_df.iloc[:, 0].corr(sub_df.iloc[:, 1])

            c_val = safe_float(c)
            lags_data.append({
                "lag": k,
                "label": f"Lag {k:+d}" if k != 0 else "Cùng ngày (0)",
                "correlation": c_val,
                "isOptimal": False
            })
            if abs(c_val) > max_corr:
                max_corr = abs(c_val)
                optimal_lag = k

        for item in lags_data:
            if item["lag"] == optimal_lag:
                item["isOptimal"] = True

        # 60-Day Rolling Correlation
        rolling_corr = clean['stock_ret'].rolling(60).corr(clean['macro_ret'])
        rolling_series = []
        for d, rc in zip(clean['date'], rolling_corr):
            if not np.isnan(rc):
                rolling_series.append({"date": d, "correlation": round(float(rc), 3)})

        # Normalized Price Comparison (Base 100)
        base_macro = clean['macro_price'].iloc[0]
        base_stock = clean['stock_price'].iloc[0]
        norm_series = []
        for i in range(n):
            norm_series.append({
                "date": clean['date'].iloc[i],
                "dateKey": int(clean['date_key'].iloc[i]),
                "stockNorm": round(float(clean['stock_price'].iloc[i] / base_stock * 100), 2),
                "macroNorm": round(float(clean['macro_price'].iloc[i] / base_macro * 100), 2),
                "stockPrice": round(float(clean['stock_price'].iloc[i]), 2),
                "macroPrice": round(float(clean['macro_price'].iloc[i]), 2)
            })

        # Scatter sample
        scatter_sample = []
        step = max(1, n // 150)
        for i in range(0, n, step):
            m_r = round(float(clean['macro_ret'].iloc[i] * 100), 2)
            s_r = round(float(clean['stock_ret'].iloc[i] * 100), 2)
            scatter_sample.append({
                "macroReturn": m_r,
                "stockReturn": s_r,
                "date": clean['date'].iloc[i]
            })

        macro_info = next((m for m in MACRO_ASSETS if m["symbol"] == macro_symbol), {"name": macro_symbol, "unit": ""})
        is_significant = p_ret_pval < 0.05
        if is_significant:
            if p_ret > 0.2:
                verdict_status = "positive_strong"
                verdict_title = f"Tương quan Thuận Mạnh (r = {round(p_ret, 2)}, p < 0.05)"
                verdict_desc = f"Cổ phiếu {ticker} có xu hướng biến động cùng chiều rõ rệt với {macro_info['name']}. Khi tài sản này tăng 1%, cổ phiếu trung bình tăng {round(beta, 2)}%."
            elif p_ret < -0.2:
                verdict_status = "negative_strong"
                verdict_title = f"Tương quan Nghịch Mạnh (r = {round(p_ret, 2)}, p < 0.05)"
                verdict_desc = f"Cổ phiếu {ticker} có xu hướng biến động ngược chiều với {macro_info['name']}. Tài sản này tăng thường tạo áp lực điều chỉnh cho cổ phiếu."
            else:
                verdict_status = "moderate"
                verdict_title = f"Tương quan Yếu có ý nghĩa (r = {round(p_ret, 2)})"
                verdict_desc = f"Có mối liên hệ thống kê giữa {ticker} và {macro_info['name']}, nhưng không phải yếu tố chi phối độc quyền."
        else:
            verdict_status = "neutral"
            verdict_title = f"Không có tương quan đáng kể (p = {round(p_ret_pval, 3)} > 0.05)"
            verdict_desc = f"Biến động của {macro_info['name']} và {ticker} diễn ra độc lập. Các cú giật giá ngẫu nhiên không tạo thành quy luật có thể dự báo."

        if optimal_lag > 0:
            lag_explain = f"Độ trễ tối ưu: Lag +{optimal_lag} phiên (Thị trường Việt Nam phản ứng sau {optimal_lag} ngày giao dịch so với biến động quốc tế)."
        elif optimal_lag < 0:
            lag_explain = f"Độ trễ tối ưu: Lag {optimal_lag} phiên (Cổ phiếu {ticker} có tín hiệu dẫn dắt hoặc đi trước tài sản này)."
        else:
            lag_explain = "Độ trễ tối ưu: Lag 0 (Phản ứng tức thì trong cùng phiên giao dịch)."

        # Shock Scenarios & Event Study
        clean['stock_t1'] = clean['stock_ret'].shift(-1)
        clean['stock_t2'] = clean['stock_ret'].shift(-2)

        shock_tiers = [3.0, 5.0, 10.0, -3.0, -5.0, -10.0]
        shock_scenarios = {}
        for s_tier in shock_tiers:
            if s_tier > 0:
                ev = clean[clean['macro_ret'] >= (s_tier / 100.0)]
            else:
                ev = clean[clean['macro_ret'] <= (s_tier / 100.0)]

            cnt = int(len(ev))
            k_tier = f"{s_tier:+g}%"
            theor_ret = round(float(beta * s_tier), 2)
            if cnt > 0:
                t0_ret = safe_float(ev['stock_ret'].mean() * 100)
                t1_ret = safe_float(ev['stock_t1'].mean() * 100)
                t2_ret = safe_float(ev['stock_t2'].mean() * 100)
                t0_prob = safe_float((ev['stock_ret'] > 0).mean() * 100)
                t1_prob = safe_float((ev['stock_t1'] > 0).mean() * 100)

                recent_ev = []
                for _, r in ev.tail(6).iterrows():
                    recent_ev.append({
                        "date": r['date'],
                        "macroReturn": round(float(r['macro_ret'] * 100), 2),
                        "stockT0Return": round(float(r['stock_ret'] * 100), 2),
                        "stockT1Return": round(float(r['stock_t1'] * 100), 2) if not pd.isna(r['stock_t1']) else 0.0,
                        "stockT2Return": round(float(r['stock_t2'] * 100), 2) if not pd.isna(r['stock_t2']) else 0.0,
                    })

                shock_scenarios[k_tier] = {
                    "tier": s_tier,
                    "label": f"Cú sốc {k_tier}",
                    "theoreticalReturn": theor_ret,
                    "eventsCount": cnt,
                    "t0AvgReturn": t0_ret,
                    "t0ProbUp": t0_prob,
                    "t1AvgReturn": t1_ret,
                    "t1ProbUp": t1_prob,
                    "t2AvgReturn": t2_ret,
                    "recentEvents": recent_ev
                }
            else:
                shock_scenarios[k_tier] = {
                    "tier": s_tier,
                    "label": f"Cú sốc {k_tier}",
                    "theoreticalReturn": theor_ret,
                    "eventsCount": 0,
                    "t0AvgReturn": 0.0,
                    "t0ProbUp": 0.0,
                    "t1AvgReturn": 0.0,
                    "t1ProbUp": 0.0,
                    "t2AvgReturn": 0.0,
                    "recentEvents": []
                }

        shock_analysis = {
            "currentPrice": round(float(clean['stock_price'].iloc[-1]), 2),
            "latestMacroPrice": round(float(clean['macro_price'].iloc[-1]), 2),
            "beta": beta,
            "scenarios": shock_scenarios
        }

        return {
            "ticker": ticker,
            "macroSymbol": macro_symbol,
            "macroName": macro_info["name"],
            "macroUnit": macro_info.get("unit", ""),
            "matchedSessions": n,
            "startDate": clean['date'].iloc[0],
            "endDate": clean['date'].iloc[-1],
            "statistics": {
                "priceCorrelation": safe_float(p_price),
                "pricePValue": safe_float(p_price_pval),
                "returnCorrelation": safe_float(p_ret),
                "returnPValue": safe_float(p_ret_pval),
                "spearmanCorrelation": safe_float(s_ret),
                "beta": beta,
                "alphaAnnual": alpha,
                "rSquared": r_squared,
                "optimalLag": optimal_lag,
                "isSignificant": is_significant
            },
            "verdict": {
                "status": verdict_status,
                "title": verdict_title,
                "description": verdict_desc,
                "lagExplanation": lag_explain
            },
            "leadLagSeries": lags_data,
            "rollingCorrelation": rolling_series,
            "normalizedSeries": norm_series,
            "scatterSample": scatter_sample,
            "shockAnalysis": shock_analysis
        }
    finally:
        if con:
            try: con.close()
            except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
# 8b. CROSS-MARKET MACRO SENSITIVITY SCREENER (ALL EQUITIES X MACRO ASSET)
# ═════════════════════════════════════════════════════════════════════════════

def run_macro_screener(macro_symbol="CL=F", basket="VN30", start_date=None, end_date=None):
    """
    Screens market equities against a selected macro asset (e.g. Oil, Gold, USD/VND, DXY).
    Calculates Beta, Correlation, and T+1 Shock response when macro experiences a +/-3% or 5% shock.
    """
    con = None
    try:
        con = get_db_con()
        date_clauses = []
        date_params = []
        if start_date and str(start_date).lower() != 'all':
            try:
                date_clauses.append("date_key >= ?")
                date_params.append(int(str(start_date).replace("-", "")))
            except Exception:
                pass
        if end_date and str(end_date).lower() != 'all':
            try:
                date_clauses.append("date_key <= ?")
                date_params.append(int(str(end_date).replace("-", "")))
            except Exception:
                pass

        extra_filter = (" AND " + " AND ".join(date_clauses)) if date_clauses else ""

        # 1. Macro series
        macro_df = con.execute(f"""
            SELECT date_key, close_price AS macro_price
            FROM mart.fact_global_macro
            WHERE symbol = ?{extra_filter}
            ORDER BY date_key ASC
        """, [macro_symbol, *date_params]).df()
        if macro_df.empty or len(macro_df) < 10:
            return {"error": f"Không đủ dữ liệu cho tài sản vĩ mô {macro_symbol}."}

        macro_df['m_ret'] = macro_df['macro_price'].pct_change(fill_method=None)
        macro_series = macro_df.dropna().set_index('date_key')['m_ret']
        macro_info = next((m for m in MACRO_ASSETS if m["symbol"] == macro_symbol), {"name": macro_symbol, "unit": ""})

        # 2. Target equities selection
        b_upper = str(basket).upper().strip()
        if b_upper == "VN30":
            cos_df = con.execute("""
                SELECT ticker, company_name, exchange, industry, is_vn30
                FROM mart.dim_company
                WHERE is_vn30 = true
                ORDER BY ticker ASC
            """).df()
        elif b_upper == "TOP100":
            cos_df = con.execute("""
                SELECT ticker, company_name, exchange, industry, is_vn30
                FROM mart.dim_company
                WHERE industry NOT IN ('Chứng quyền có bảo đảm', 'Trái phiếu doanh nghiệp') AND length(ticker) = 3
                ORDER BY is_vn30 DESC, ticker ASC
                LIMIT 100
            """).df()
        elif b_upper in ["DAU_KHI", "OIL"]:
            cos_df = con.execute("""
                SELECT ticker, company_name, exchange, industry, is_vn30
                FROM mart.dim_company
                WHERE industry LIKE '%Dầu khí%' OR ticker IN ('GAS','PVD','PVS','BSR','PLX','PVT','PVC','PVB')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["THEP", "STEEL"]:
            cos_df = con.execute("""
                SELECT ticker, company_name, exchange, industry, is_vn30
                FROM mart.dim_company
                WHERE industry LIKE '%Thép%' OR industry LIKE '%Kim loại%' OR industry LIKE '%Tài nguyên%'
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["NGAN_HANG", "BANK"]:
            cos_df = con.execute("""
                SELECT ticker, company_name, exchange, industry, is_vn30
                FROM mart.dim_company
                WHERE industry LIKE '%Ngân hàng%' OR ticker IN ('VCB','BID','CTG','MBB','TCB','VPB','ACB','HDB','VIB','STB','SHB','TPB','MSB','LPB')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["BAT_DONG_SAN", "BDS"]:
            cos_df = con.execute("""
                SELECT ticker, company_name, exchange, industry, is_vn30
                FROM mart.dim_company
                WHERE industry LIKE '%Bất động sản%'
                ORDER BY is_vn30 DESC, ticker ASC
                LIMIT 80
            """).df()
        elif b_upper in ["CHUNG_KHOAN", "CK"]:
            cos_df = con.execute("""
                SELECT ticker, company_name, exchange, industry, is_vn30
                FROM mart.dim_company
                WHERE industry LIKE '%Chứng khoán%' OR industry LIKE '%Dịch vụ Tài chính%'
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        else:
            cos_df = con.execute("""
                SELECT ticker, company_name, exchange, industry, is_vn30
                FROM mart.dim_company
                WHERE industry NOT IN ('Chứng quyền có bảo đảm', 'Trái phiếu doanh nghiệp') AND length(ticker) = 3
                ORDER BY is_vn30 DESC, ticker ASC
                LIMIT 250
            """).df()

        if cos_df.empty:
            return {"error": "Không tìm thấy danh sách cổ phiếu hợp lệ cho bộ lọc này."}

        tickers = cos_df['ticker'].tolist()
        comp_info = dict(zip(cos_df['ticker'], zip(cos_df['company_name'], cos_df['exchange'], cos_df['industry'], cos_df['is_vn30'])))

        # 3. Pull stock prices in 1 batch query
        placeholders = ','.join(['?'] * len(tickers))
        prices_df = con.execute(f"""
            SELECT ticker, date_key, close
            FROM mart.fact_stock_price
            WHERE ticker IN ({placeholders}){extra_filter}
            ORDER BY date_key ASC
        """, [*tickers, *date_params]).df()

        if prices_df.empty:
            return {"error": "Không có dữ liệu giá cổ phiếu trong thời gian đã chọn."}

        pivoted = prices_df.pivot(index='date_key', columns='ticker', values='close')

        rankings = []
        for t in tickers:
            if t not in pivoted.columns:
                continue
            s_ret = pivoted[t].pct_change(fill_method=None)
            paired = pd.concat([s_ret, macro_series], axis=1).dropna()
            paired.columns = ['s_ret', 'm_ret']
            if len(paired) < 10:
                continue
            s_vals = paired['s_ret'].values
            m_vals = paired['m_ret'].values
            m_var = np.var(m_vals)
            s_std = np.std(s_vals)
            if m_var == 0 or s_std == 0:
                continue
            beta = np.cov(s_vals, m_vals)[0, 1] / m_var
            corr = np.corrcoef(s_vals, m_vals)[0, 1]

            # Shock response when macro >= +3%
            paired['s_t1'] = paired['s_ret'].shift(-1)
            shock_events = paired[paired['m_ret'] >= 0.03]
            prob_up = (shock_events['s_t1'] > 0).mean() * 100 if len(shock_events) > 0 else 50.0
            avg_gain = shock_events['s_t1'].mean() * 100 if len(shock_events) > 0 else 0.0

            c_name, ex, ind, is_vn30 = comp_info.get(t, (t, "HOSE", "", False))
            rankings.append({
                "ticker": t,
                "name": c_name,
                "exchange": ex,
                "industry": ind,
                "is_vn30": bool(is_vn30),
                "beta": round(float(beta), 3),
                "correlation": round(float(corr), 3),
                "shockProbUp": round(float(prob_up), 1),
                "shockAvgGain": round(float(avg_gain), 2),
                "shockEventsCount": int(len(shock_events)),
                "lastPrice": round(float(pivoted[t].dropna().iloc[-1]), 2) if not pivoted[t].dropna().empty else 0.0
            })

        rankings.sort(key=lambda x: x['beta'], reverse=True)
        top_beneficiaries = [r for r in rankings if r['beta'] > 0][:10]
        top_sufferers = [r for r in sorted(rankings, key=lambda x: x['beta']) if r['beta'] < 0][:10]

        macro_dates = set(macro_df['date_key'].tolist())
        stock_dates = set(prices_df['date_key'].tolist())
        overlap_dates = sorted(macro_dates & stock_dates)
        s_dk = str(int(overlap_dates[0])) if overlap_dates else str(int(prices_df['date_key'].min()))
        e_dk = str(int(overlap_dates[-1])) if overlap_dates else str(int(prices_df['date_key'].max()))

        return {
            "macroSymbol": macro_symbol,
            "macroName": macro_info["name"],
            "macroUnit": macro_info.get("unit", ""),
            "basket": basket,
            "startDate": format_date_str(s_dk),
            "endDate": format_date_str(e_dk),
            "totalAnalyzed": len(rankings),
            "topBeneficiaries": top_beneficiaries,
            "topSufferers": top_sufferers,
            "rankings": rankings
        }
    finally:
        if con:
            try: con.close()
            except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
# 9. PEER CONTAGION & CROSS-STOCK CORRELATION (SECTOR OR CUSTOM BASKET)
# ═════════════════════════════════════════════════════════════════════════════

def run_peer_correlation(sector_code="THEP", start_date=None, end_date=None, custom_leader=None, custom_tickers=None):
    con = None
    try:
        con = get_db_con()

        if custom_tickers and len(custom_tickers) >= 2:
            target_tickers = [t.strip().upper() for t in custom_tickers if t.strip()]
            leader_ticker = custom_leader.strip().upper() if custom_leader else target_tickers[0]
            sec_name = "Danh Mục Tự Chọn"
            sec_desc = f"Phân tích tương quan và lan truyền giá tự chọn giữa {len(target_tickers)} cổ phiếu."
        else:
            sec_info = SECTOR_PEERS.get(sector_code, SECTOR_PEERS["THEP"])
            target_tickers = sec_info["tickers"]
            leader_ticker = sec_info["leader"]
            sec_name = sec_info["name"]
            sec_desc = sec_info["description"]

        placeholders = ','.join(['?'] * len(target_tickers))
        where_clauses = [f"ticker IN ({placeholders})"]
        query_params = list(target_tickers)

        if start_date and str(start_date).lower() != 'all':
            where_clauses.append("date_key >= ?")
            query_params.append(int(str(start_date).replace("-", "")))
        if end_date and str(end_date).lower() != 'all':
            where_clauses.append("date_key <= ?")
            query_params.append(int(str(end_date).replace("-", "")))

        sql = f"""
            SELECT date_key, ticker, close, CAST(date_key AS VARCHAR) as ds
            FROM mart.fact_stock_price
            WHERE {" AND ".join(where_clauses)}
            ORDER BY date_key ASC
        """
        df = con.execute(sql, query_params).df()
        if df.empty or len(df) < 10:
            return {"error": "Không đủ dữ liệu cho các mã trong nhóm cổ phiếu đã chọn."}

        pivoted = df.pivot(index='date_key', columns='ticker', values='close').ffill().dropna()
        returns = pivoted.pct_change().dropna()
        corr = returns.corr().round(3)

        matrix = []
        for t1 in target_tickers:
            if t1 in corr.index:
                row = {"ticker": t1}
                for t2 in target_tickers:
                    if t2 in corr.columns:
                        row[t2] = float(corr.loc[t1, t2])
                matrix.append(row)

        lead_lag_pairs = []
        if leader_ticker in returns.columns:
            leader_rets = returns[leader_ticker]
            for follower in target_tickers:
                if follower == leader_ticker or follower not in returns.columns:
                    continue
                follower_rets = returns[follower]
                pair_lags = []
                opt_c = -999.0
                opt_k = 0
                for k in range(-3, 4):
                    if k >= 0:
                        shifted = leader_rets.shift(k)
                        sub = pd.concat([shifted, follower_rets], axis=1).dropna()
                        c = sub.iloc[:, 0].corr(sub.iloc[:, 1])
                    else:
                        shifted = follower_rets.shift(-k)
                        sub = pd.concat([leader_rets, shifted], axis=1).dropna()
                        c = sub.iloc[:, 0].corr(sub.iloc[:, 1])
                    c_val = safe_float(c)
                    pair_lags.append({"lag": k, "label": f"Lag {k:+d}" if k != 0 else "Cùng ngày", "correlation": c_val})
                    if abs(c_val) > opt_c:
                        opt_c = abs(c_val)
                        opt_k = k

                # Probability of follower rising on T+1 when leader rises >= 2%
                big_leader_days = leader_rets >= 0.02
                t1_follower = follower_rets.shift(-1)
                valid_days = pd.concat([big_leader_days, t1_follower], axis=1).dropna()
                valid_days.columns = ['is_big', 'ret']
                sub_big = valid_days[valid_days['is_big']]
                prob_up = float((sub_big['ret'] > 0).mean() * 100) if len(sub_big) > 0 else 50.0
                avg_gain = float(sub_big['ret'].mean() * 100) if len(sub_big) > 0 else 0.0

                lead_lag_pairs.append({
                    "leader": leader_ticker,
                    "follower": follower,
                    "optimalLag": opt_k,
                    "optimalCorr": opt_c,
                    "probabilityFollowT1": round(prob_up, 1),
                    "averageGainT1": round(avg_gain, 2),
                    "lags": pair_lags,
                    "explanation": f"Khi {leader_ticker} tăng ≥ 2%, có {round(prob_up, 1)}% xác suất {follower} sẽ tăng theo vào phiên kế tiếp (T+1) với mức sinh lời trung bình {round(avg_gain, 2)}%."
                })

        # Normalized price series (Base 100)
        norm_series = []
        first_row = pivoted.iloc[0]
        step = max(1, len(pivoted) // 350)
        indices = list(range(0, len(pivoted), step))
        if (len(pivoted) - 1) not in indices:
            indices.append(len(pivoted) - 1)
        for i in indices:
            dk = int(pivoted.index[i])
            dk_str = str(dk)
            d_fmt = f"{dk_str[6:8]}/{dk_str[4:6]}/{dk_str[:4]}" if len(dk_str) == 8 else dk_str
            item = {"date": d_fmt, "dateKey": dk}
            for t in target_tickers:
                if t in pivoted.columns:
                    base_p = first_row[t]
                    item[t] = round(float(pivoted[t].iloc[i] / base_p * 100), 2)
            norm_series.append(item)

        return {
            "sectorCode": sector_code,
            "sectorName": sec_name,
            "leader": leader_ticker,
            "description": sec_desc,
            "startDate": format_date_str(str(int(pivoted.index[0]))),
            "endDate": format_date_str(str(int(pivoted.index[-1]))),
            "sessions": int(len(pivoted)),
            "tickers": target_tickers,
            "correlationMatrix": matrix,
            "leadLagPairs": lead_lag_pairs,
            "normalizedSeries": norm_series
        }
    finally:
        if con:
            try: con.close()
            except Exception: pass

# ═════════════════════════════════════════════════════════════════════════════
# 10. CLI DISPATCHER
# ═════════════════════════════════════════════════════════════════════════════

# ═════════════════════════════════════════════════════════════════════════════
# 9. BATCH MATRIX: ALL MODELS × ALL PARAMS × ALL TICKERS × SECTORS (ULTRA FAST)
# ═════════════════════════════════════════════════════════════════════════════

MATRIX_PARAM_PRESETS = {
    "ma_cross": [
        {"key": "ma_5_20", "label": "MA(5/20)", "regime": "Ngắn hạn", "params": {"fast_period": 5, "slow_period": 20, "stop_loss": 7.0, "take_profit": 0.0}},
        {"key": "ma_10_50", "label": "MA(10/50)", "regime": "Trung hạn", "params": {"fast_period": 10, "slow_period": 50, "stop_loss": 7.0, "take_profit": 0.0}},
        {"key": "ma_20_100", "label": "MA(20/100)", "regime": "Dài hạn", "params": {"fast_period": 20, "slow_period": 100, "stop_loss": 7.0, "take_profit": 0.0}},
    ],
    "rsi_pullback": [
        {"key": "rsi_7", "label": "RSI(7, 25/75)", "regime": "Nhạy ngắn hạn", "params": {"period": 7, "oversold": 25, "overbought": 75, "stop_loss": 7.0, "take_profit": 20.0}},
        {"key": "rsi_14", "label": "RSI(14, 30/70)", "regime": "Tiêu chuẩn", "params": {"period": 14, "oversold": 30, "overbought": 70, "stop_loss": 7.0, "take_profit": 20.0}},
        {"key": "rsi_21", "label": "RSI(21, 35/65)", "regime": "Ổn định", "params": {"period": 21, "oversold": 35, "overbought": 65, "stop_loss": 7.0, "take_profit": 20.0}},
    ],
    "bollinger_bands": [
        {"key": "bb_14_15", "label": "BB(14, 1.5σ)", "regime": "Biên hẹp", "params": {"period": 14, "std_dev": 1.5, "stop_loss": 7.0, "take_profit": 20.0}},
        {"key": "bb_20_20", "label": "BB(20, 2.0σ)", "regime": "Tiêu chuẩn", "params": {"period": 20, "std_dev": 2.0, "stop_loss": 7.0, "take_profit": 20.0}},
        {"key": "bb_20_25", "label": "BB(20, 2.5σ)", "regime": "Biên cực trị", "params": {"period": 20, "std_dev": 2.5, "stop_loss": 7.0, "take_profit": 20.0}},
    ],
    "mfi_nonlinear": [
        {"key": "mfi_10", "label": "MFI(10, 30/75)", "regime": "Bắt cầu nhanh", "params": {"period": 10, "oversold": 30, "overbought": 75, "vol_mult": 1.05, "stop_loss": 7.0, "take_profit": 20.0}},
        {"key": "mfi_14", "label": "MFI(14, 28/78)", "regime": "Chuẩn dòng tiền", "params": {"period": 14, "oversold": 28, "overbought": 78, "vol_mult": 1.1, "stop_loss": 7.0, "take_profit": 20.0}},
        {"key": "mfi_20", "label": "MFI(20, 25/80)", "regime": "Hấp thụ sâu", "params": {"period": 20, "oversold": 25, "overbought": 80, "vol_mult": 1.2, "stop_loss": 7.0, "take_profit": 20.0}},
    ],
    "vwap_keltner_breakout": [
        {"key": "vwap_fast", "label": "VWAP(14, 1.2ATR)", "regime": "Đột phá sớm", "params": {"period": 14, "atr_mult": 1.2, "vol_mult": 1.2, "trailing_stop": 7.0, "stop_loss": 7.0, "take_profit": 0.0}},
        {"key": "vwap_std", "label": "VWAP(20, 1.5ATR)", "regime": "Kênh chuẩn", "params": {"period": 20, "atr_mult": 1.5, "vol_mult": 1.3, "trailing_stop": 7.0, "stop_loss": 7.0, "take_profit": 0.0}},
        {"key": "vwap_wide", "label": "VWAP(30, 1.8ATR)", "regime": "Siêu đột phá", "params": {"period": 30, "atr_mult": 1.8, "vol_mult": 1.4, "trailing_stop": 7.0, "stop_loss": 7.0, "take_profit": 0.0}},
    ],
}

def _build_cell_eval(bt, param_meta):
    m = bt["metrics"]
    strategy_ret = float(m.get("strategyReturn", 0))
    benchmark_ret = float(m.get("benchmarkReturn", 0))
    alpha = strategy_ret - benchmark_ret
    win_rate = float(m.get("winRate", 0))
    total_trades = int(m.get("totalTrades", 0))
    max_dd = float(m.get("maxDrawdown", 0))
    sharpe = float(m.get("sharpeRatio", 0))
    sortino = float(m.get("sortinoRatio", 0))
    calmar = float(m.get("calmarRatio", 0))
    info_ratio = float(m.get("informationRatio", 0))
    profit_factor = float(m.get("profitFactor", 1.0))
    t_stat = float(m.get("tStat", 0.0))
    p_val = float(m.get("pValue", 1.0))
    binom_p_val = float(m.get("binomPValue", 1.0))

    trend_t_stat = float(m.get("trendTStat", 0.0))
    trend_p_val = float(m.get("trendPValue", 1.0))
    trend_mean_in = float(m.get("trendMeanInPct", 0.0))
    trend_mean_out = float(m.get("trendMeanOutPct", 0.0))
    trend_edge_annual = float(m.get("trendEdgeAnnual", 0.0))
    trend_in_days = int(m.get("trendInDays", 0))
    trend_out_days = int(m.get("trendOutDays", 0))
    is_trend_sig = bool(m.get("isTrendSignificant", False))

    alpha_t_stat = float(m.get("alphaTStat", 0.0))
    alpha_p_val = float(m.get("alphaPValue", 1.0))
    is_alpha_sig = bool(m.get("isAlphaSignificant", False))
    is_stat_sig = bool(is_trend_sig and strategy_ret > 0)

    # Strict statistical + risk-adjusted validation verdict (shared with Screener & Tab I)
    verdict, verdict_label = _classify_verdict(
        is_trend_sig, is_alpha_sig, trend_p_val, alpha_p_val, strategy_ret, alpha, sharpe, total_trades
    )

    return {
        "modelId": bt["modelId"],
        "paramKey": param_meta["key"],
        "paramLabel": param_meta["label"],
        "paramRegime": param_meta["regime"],
        "params": param_meta["params"],
        "strategyReturn": safe_float(strategy_ret),
        "benchmarkReturn": safe_float(benchmark_ret),
        "alpha": safe_float(alpha),
        "winRate": safe_float(win_rate),
        "totalTrades": total_trades,
        "maxDrawdown": safe_float(max_dd),
        "sharpeRatio": safe_float(sharpe),
        "sortinoRatio": safe_float(sortino),
        "calmarRatio": safe_float(calmar),
        "informationRatio": safe_float(info_ratio),
        "profitFactor": safe_float(profit_factor),
        "tStat": safe_float(t_stat),
        "pValue": safe_float(p_val),
        "binomPValue": safe_float(binom_p_val),
        "trendTStat": safe_float(trend_t_stat),
        "trendPValue": safe_float(trend_p_val),
        "trendMeanInPct": safe_float(trend_mean_in),
        "trendMeanOutPct": safe_float(trend_mean_out),
        "trendEdgeAnnual": safe_float(trend_edge_annual),
        "trendInDays": trend_in_days,
        "trendOutDays": trend_out_days,
        "isTrendSig": is_trend_sig,
        "alphaTStat": safe_float(alpha_t_stat),
        "alphaPValue": safe_float(alpha_p_val),
        "isAlphaSig": is_alpha_sig,
        "isStatSig": is_stat_sig,
        "verdict": verdict,
        "verdictLabel": verdict_label,
        "latestSignal": bt.get("latestSignal", "NẮM GIỮ"),
        "tp": int(m.get("tp", 0)),
        "fp": int(m.get("fp", 0)),
        "tn": int(m.get("tn", 0)),
        "fn": int(m.get("fn", 0)),
        "evalSessions": int(m.get("evalSessions", 0)),
        "accuracy": safe_float(m.get("accuracy", 0.0)),
        "precision": safe_float(m.get("precision", 0.0)),
        "recall": safe_float(m.get("recall", 0.0)),
        "f1Score": safe_float(m.get("f1Score", 0.0)),
    }


def run_batch_matrix(basket="VN30", start_date=None, end_date=None):
    """
    Runs all 5 optimal strategy models × 3 parameter presets (15 configurations) × all tickers in a basket
    in a single batch DB query and validates them with Welch Trend-Capture t-test & Paired Alpha t-test.
    """
    con = None
    try:
        con = get_db_con()

        # --- 1. Resolve basket or industry to tickers ---
        basket_str = str(basket).strip()
        b_upper = basket_str.upper()
        if basket_str.startswith("IND:"):
            ind_name = basket_str[4:].strip()
            tickers_df = con.execute(
                "SELECT ticker, company_name, industry FROM mart.dim_company WHERE industry = ? ORDER BY is_vn30 DESC, ticker ASC",
                [ind_name]
            ).df()
        elif b_upper == "VN30":
            tickers_df = con.execute("SELECT ticker, company_name, industry FROM mart.dim_company WHERE is_vn30 = true ORDER BY ticker ASC").df()
        elif b_upper == "TOP50":
            tickers_df = con.execute("SELECT ticker, company_name, industry FROM mart.dim_company ORDER BY is_vn30 DESC, ticker ASC LIMIT 50").df()
        elif b_upper in ["NGAN_HANG", "BANK"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry FROM mart.dim_company
                WHERE industry LIKE '%Ngân hàng%' OR industry LIKE '%Bank%'
                   OR ticker IN ('VCB','BID','CTG','MBB','TCB','VPB','ACB','HDB','VIB','STB','SHB','TPB','MSB','LPB','EIB','OCB')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["BAT_DONG_SAN", "BDS"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry FROM mart.dim_company
                WHERE industry LIKE '%Bất động sản%' OR ticker IN ('VHM','VIC','NVL','DXG','DIG','PDR','KDH','NLG','VRE','KBC')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["CHUNG_KHOAN", "CK"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry FROM mart.dim_company
                WHERE industry LIKE '%Chứng khoán%' OR ticker IN ('SSI','VND','VCI','HCM','SHS','MBS','FTS','BSI','VIX')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["THEP", "STEEL"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry FROM mart.dim_company
                WHERE industry LIKE '%Thép%' OR industry LIKE '%Kim loại%' OR industry LIKE '%Tài nguyên Cơ bản%' OR ticker IN ('HPG','HSG','NKG','TLH','POM','VGS')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["DAU_KHI", "OIL"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry FROM mart.dim_company
                WHERE industry LIKE '%Dầu khí%' OR industry LIKE '%Năng lượng%' OR ticker IN ('GAS','PVD','PVS','BSR','PLX','PVT')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["CONG_NGHE", "TECH"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry FROM mart.dim_company
                WHERE industry LIKE '%Công nghệ%' OR ticker IN ('FPT','CMG','FOX','ELC','SAM')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper in ["BAN_LE", "RETAIL"]:
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry FROM mart.dim_company
                WHERE industry LIKE '%Bán lẻ%' OR ticker IN ('MWG','PNJ','FRT','DGW','PET')
                ORDER BY is_vn30 DESC, ticker ASC
            """).df()
        elif b_upper == "HOSE":
            tickers_df = con.execute("SELECT ticker, company_name, industry FROM mart.dim_company WHERE exchange = 'HOSE' ORDER BY is_vn30 DESC, ticker ASC").df()
        elif b_upper == "HNX30":
            tickers_df = con.execute("SELECT ticker, company_name, industry FROM mart.dim_company WHERE is_hnx30 = true ORDER BY ticker ASC").df()
        elif b_upper in ["ALL", "TOAN_BO", "MARKET", "ALL_SECTORS"]:
            # Entire market across HOSE & HNX (769 HOSE + 353 HNX = 1,122 tickers across 21 industries)
            tickers_df = con.execute("""
                SELECT ticker, company_name, industry FROM mart.dim_company
                WHERE exchange IN ('HOSE', 'HNX')
                ORDER BY is_vn30 DESC, is_hnx30 DESC, ticker ASC
            """).df()
        elif "," in basket_str or ";" in basket_str or " " in basket_str:
            raw_tokens = re.split(r'[,;\s]+', basket_str)
            custom_list = [t.strip().upper() for t in raw_tokens if t.strip()]
            if custom_list:
                placeholders = ','.join(['?'] * len(custom_list))
                tickers_df = con.execute(f"SELECT ticker, company_name, industry FROM mart.dim_company WHERE ticker IN ({placeholders}) ORDER BY ticker ASC", custom_list).df()
            else:
                tickers_df = con.execute("SELECT ticker, company_name, industry FROM mart.dim_company WHERE is_vn30 = true ORDER BY ticker ASC").df()
        else:
            single_df = con.execute("SELECT ticker, company_name, industry FROM mart.dim_company WHERE ticker = ?", [b_upper]).df()
            if not single_df.empty:
                tickers_df = single_df
            else:
                tickers_df = con.execute("SELECT ticker, company_name, industry FROM mart.dim_company WHERE is_vn30 = true ORDER BY ticker ASC").df()

        if tickers_df.empty:
            return {"error": f"Không tìm thấy cổ phiếu nào trong danh mục '{basket}'."}

        target_tickers = tickers_df['ticker'].tolist()
        comp_name_map = dict(zip(tickers_df['ticker'], tickers_df['company_name'].fillna('')))
        comp_industry_map = dict(zip(tickers_df['ticker'], tickers_df['industry'].fillna('Chưa phân loại')))

        # --- 2. Single SQL query for all prices ---
        sd_int = 20200101
        if start_date and str(start_date).lower() != 'all':
            try:
                sd_int = int(str(start_date).replace("-", ""))
            except Exception:
                pass

        ed_int = None
        if end_date and str(end_date).lower() != 'all':
            try:
                ed_int = int(str(end_date).replace("-", ""))
            except Exception:
                pass

        warmup_sd = _subtract_warmup_date(sd_int, calendar_days=240)
        placeholders = ','.join(['?'] * len(target_tickers))
        end_clause = " AND date_key <= ?" if ed_int is not None else ""
        sql = f"""
            SELECT ticker, date_key, open, high, low, close, volume,
                   CAST(date_key AS VARCHAR) AS ds
            FROM mart.fact_stock_price
            WHERE ticker IN ({placeholders}) AND date_key >= ?{end_clause}
            ORDER BY ticker, date_key ASC
        """
        q_args = [*target_tickers, warmup_sd] + ([ed_int] if ed_int is not None else [])
        all_prices_df = con.execute(sql, q_args).df()
        if all_prices_df.empty:
            return {"error": "Không tìm thấy dữ liệu giá cho danh mục này."}

        all_prices_df['date'] = all_prices_df['ds'].apply(format_date_str)

        model_ids = list(STRATEGY_REGISTRY.keys())
        model_names = {m: STRATEGY_REGISTRY[m]['name'].split(' (')[0] for m in model_ids}

        # Build flat paramGrid metadata (15 variants)
        param_grid = []
        for m_id in model_ids:
            for p_meta in MATRIX_PARAM_PRESETS.get(m_id, []):
                param_grid.append({
                    "key": p_meta["key"],
                    "modelId": m_id,
                    "modelShortName": model_names[m_id],
                    "label": p_meta["label"],
                    "regime": p_meta["regime"],
                    "params": p_meta["params"]
                })

        # Aggregators
        param_agg = {pg["key"]: {"meta": pg, "cells": []} for pg in param_grid}
        sector_agg = {}  # industry -> { modelId -> [best_cell_for_ticker] }

        # --- 3. Evaluate ALL models × ALL param presets across all tickers ---
        matrix_rows = []
        total_evals = 0
        total_stat_sig = 0
        total_alpha_sig = 0
        total_top_verdict = 0
        eval_min_dk = None
        eval_max_dk = None

        def _cell_rank(c):
            vr = 2 if c["verdict"] == "top" else (1 if c["verdict"] == "ok" else 0)
            has_trades = 1 if int(c.get("totalTrades", 0)) > 0 else 0
            return (
                vr,
                has_trades,
                1 if c["isTrendSig"] else 0,
                1 if c["isAlphaSig"] else 0,
                round(float(c["sharpeRatio"]), 3),
                round(float(c["alpha"]), 2),
                round(-float(c["trendPValue"]), 4),
            )

        for ticker, grp in all_prices_df.groupby('ticker'):
            dks_arr = grp['date_key'].to_numpy()
            eval_idx = int(np.searchsorted(dks_arr, sd_int, side='left'))
            eval_len = len(grp) - eval_idx
            if eval_len < 20:
                continue
            cur_min_dk = int(dks_arr[eval_idx])
            cur_max_dk = int(dks_arr[-1])
            if eval_min_dk is None or cur_min_dk < eval_min_dk:
                eval_min_dk = cur_min_dk
            if eval_max_dk is None or cur_max_dk > eval_max_dk:
                eval_max_dk = cur_max_dk
            closes_arr = grp['close'].to_numpy(dtype=np.float64)
            vols_arr = grp['volume'].to_numpy(dtype=np.float64)
            pre = {
                'closes': closes_arr,
                'highs': grp['high'].to_numpy(dtype=np.float64),
                'lows': grp['low'].to_numpy(dtype=np.float64),
                'opens': grp['open'].to_numpy(dtype=np.float64),
                'volumes': vols_arr,
                'dates': grp['date'].values,
                'date_keys': dks_arr,
                'n': len(grp),
                'vol_ma20': _np_sma(vols_arr, 20),
            }
            industry = comp_industry_map.get(ticker, "Chưa phân loại") or "Chưa phân loại"

            if industry not in sector_agg:
                sector_agg[industry] = {m_id: [] for m_id in model_ids}

            row = {
                "ticker": ticker,
                "companyName": comp_name_map.get(ticker, ticker),
                "industry": industry,
                "sessions": int(eval_len),
                "models": {},     # best variant per modelId
                "variants": {}    # flat key -> eval dict for all param configs
            }

            best_overall_rank = (-999, -999, -999, -999, -999.0, -999.0, -999.0)
            best_model_id = None
            best_param_key = None

            for m_id in model_ids:
                presets = MATRIX_PARAM_PRESETS.get(m_id, [])
                best_m_cell = None
                best_m_rank = (-999, -999, -999, -999, -999.0, -999.0, -999.0)

                for p_meta in presets:
                    bt = run_backtest_core(grp, model_id=m_id, params=p_meta["params"], need_candlesticks=False, pre=pre, eval_start_idx=eval_idx)
                    if "error" in bt:
                        continue
                    cell_eval = _build_cell_eval(bt, p_meta)
                    v_key = p_meta["key"]
                    row["variants"][v_key] = cell_eval
                    param_agg[v_key]["cells"].append(cell_eval)

                    total_evals += 1
                    if cell_eval["isTrendSig"]:
                        total_stat_sig += 1
                    if cell_eval["isAlphaSig"]:
                        total_alpha_sig += 1
                    if cell_eval["verdict"] == "top":
                        total_top_verdict += 1

                    rank_tuple = _cell_rank(cell_eval)
                    if rank_tuple > best_m_rank:
                        best_m_rank = rank_tuple
                        best_m_cell = cell_eval

                if best_m_cell is not None:
                    row["models"][m_id] = best_m_cell
                    sector_agg[industry][m_id].append(best_m_cell)

                    m_rank = _cell_rank(best_m_cell)
                    if m_rank > best_overall_rank:
                        best_overall_rank = m_rank
                        best_model_id = m_id
                        best_param_key = best_m_cell["paramKey"]

            if row["models"]:
                row["bestModelId"] = best_model_id
                row["bestParamKey"] = best_param_key
                matrix_rows.append(row)

        # Sort rows by statistical validation verdict & Sharpe
        matrix_rows.sort(
            key=lambda r: _cell_rank(r["models"][r["bestModelId"]]) if r.get("bestModelId") and r["bestModelId"] in r["models"] else (-999, 0, 0, 0, -999.0, -999.0, -999.0),
            reverse=True
        )

        # --- 4. Parameter Configuration Summary ---
        param_summary = []
        for pg in param_grid:
            cells = param_agg[pg["key"]]["cells"]
            if not cells:
                continue
            n_c = len(cells)
            avg_ret = float(np.mean([c["strategyReturn"] for c in cells]))
            avg_alpha = float(np.mean([c["alpha"] for c in cells]))
            avg_sharpe = float(np.mean([c["sharpeRatio"] for c in cells]))
            avg_sortino = float(np.mean([c["sortinoRatio"] for c in cells]))
            avg_wr = float(np.mean([c["winRate"] for c in cells]))
            avg_mdd = float(np.mean([c["maxDrawdown"] for c in cells]))
            trend_sig_pct = (sum(1 for c in cells if c["isTrendSig"]) / n_c) * 100.0
            alpha_sig_pct = (sum(1 for c in cells if c["isAlphaSig"]) / n_c) * 100.0
            top_verdict_pct = (sum(1 for c in cells if c["verdict"] == "top") / n_c) * 100.0
            beat_bh_pct = (sum(1 for c in cells if c["alpha"] > 0) / n_c) * 100.0
            param_summary.append({
                "key": pg["key"],
                "modelId": pg["modelId"],
                "modelShortName": pg["modelShortName"],
                "label": pg["label"],
                "regime": pg["regime"],
                "params": pg["params"],
                "count": n_c,
                "avgReturn": round(avg_ret, 2),
                "avgAlpha": round(avg_alpha, 2),
                "avgSharpe": round(avg_sharpe, 2),
                "avgSortino": round(avg_sortino, 2),
                "avgWinRate": round(avg_wr, 1),
                "avgMaxDrawdown": round(avg_mdd, 2),
                "trendSigPct": round(trend_sig_pct, 1),
                "alphaSigPct": round(alpha_sig_pct, 1),
                "topVerdictPct": round(top_verdict_pct, 1),
                "statSigPct": round(trend_sig_pct, 1),
                "beatBuyHoldPct": round(beat_bh_pct, 1)
            })
        param_summary.sort(key=lambda x: (x["topVerdictPct"], x["trendSigPct"], x["avgSharpe"], x["avgAlpha"]), reverse=True)

        # --- 5. Sector Summary Matrix (Sector × Model) ---
        sector_summary = []
        for ind_name, model_map in sector_agg.items():
            stock_count = max((len(v) for v in model_map.values()), default=0)
            if stock_count == 0:
                continue
            s_models = {}
            best_s_model = None
            best_s_rank = (-999.0, -999.0)
            for m_id in model_ids:
                c_list = model_map.get(m_id, [])
                if not c_list:
                    continue
                n_s = len(c_list)
                avg_ret = float(np.mean([c["strategyReturn"] for c in c_list]))
                avg_alpha = float(np.mean([c["alpha"] for c in c_list]))
                avg_sharpe = float(np.mean([c["sharpeRatio"] for c in c_list]))
                avg_wr = float(np.mean([c["winRate"] for c in c_list]))
                sig_pct = (sum(1 for c in c_list if c["isTrendSig"]) / n_s) * 100.0
                s_models[m_id] = {
                    "avgReturn": round(avg_ret, 2),
                    "avgAlpha": round(avg_alpha, 2),
                    "avgSharpe": round(avg_sharpe, 2),
                    "avgWinRate": round(avg_wr, 1),
                    "statSigPct": round(sig_pct, 1),
                    "count": n_s
                }
                rank = (sig_pct, avg_sharpe)
                if rank > best_s_rank:
                    best_s_rank = rank
                    best_s_model = m_id
            sector_summary.append({
                "industry": ind_name,
                "stockCount": stock_count,
                "bestModelId": best_s_model,
                "bestModelName": model_names.get(best_s_model, ""),
                "models": s_models
            })
        sector_summary.sort(key=lambda x: x["stockCount"], reverse=True)

        # --- 6. Automatic Statistical Validation Conclusions ---
        stat_pass_pct = round((total_stat_sig / total_evals) * 100.0, 1) if total_evals > 0 else 0.0
        alpha_pass_pct = round((total_alpha_sig / total_evals) * 100.0, 1) if total_evals > 0 else 0.0
        top_verdict_pct = round((total_top_verdict / total_evals) * 100.0, 1) if total_evals > 0 else 0.0
        top_param = param_summary[0] if param_summary else None
        multi_stock_sectors = [s for s in sector_summary if s["stockCount"] >= 2]
        sector_pool = multi_stock_sectors if multi_stock_sectors else sector_summary
        top_sector = max(
            sector_pool,
            key=lambda s: s["models"].get(s.get("bestModelId", ""), {}).get("avgSharpe", -999),
            default=None
        )

        # Compare 3 strategy schools purely by % achieving Welch Trend Test (p < 0.05) & Avg Sharpe
        trend_sigs = [p["trendSigPct"] for p in param_summary if p["modelId"] == "ma_cross"]
        mr_sigs = [p["trendSigPct"] for p in param_summary if p["modelId"] in ("rsi_pullback", "bollinger_bands")]
        nl_sigs = [p["trendSigPct"] for p in param_summary if p["modelId"] in ("mfi_nonlinear", "vwap_keltner_breakout")]
        avg_trend_sig = float(np.mean(trend_sigs)) if trend_sigs else 0.0
        avg_mr_sig = float(np.mean(mr_sigs)) if mr_sigs else 0.0
        avg_nl_sig = float(np.mean(nl_sigs)) if nl_sigs else 0.0
        if avg_nl_sig >= max(avg_trend_sig, avg_mr_sig) + 2.0:
            regime_verdict = "Nhóm Phi tuyến & Dòng tiền Khối lượng (MFI / VWAP Breakout) đang đạt tỷ lệ vượt kiểm định bắt xu hướng (Welch t-test p < 0.05) cao nhất"
        elif avg_trend_sig >= max(avg_mr_sig, avg_nl_sig) + 2.0:
            regime_verdict = "Chiến lược Bám xu hướng (MA Crossover) đang vượt kiểm định bắt xu hướng rõ rệt nhất"
        elif avg_mr_sig >= max(avg_trend_sig, avg_nl_sig) + 2.0:
            regime_verdict = "Chiến lược Đảo chiều Hồi quy (RSI / Bollinger Bands) đang bắt nhịp đảo chiều đạt chuẩn thống kê cao nhất"
        else:
            regime_verdict = "Các trường phái Xu hướng, Đảo chiều và Phi tuyến Khối lượng đạt tỷ lệ kiểm định ngang ngửa, nên chọn theo từng cổ phiếu"

        findings = []
        if top_param:
            findings.append(
                f"Cấu hình dẫn đầu: {top_param['label']} ({top_param['modelShortName']} - {top_param['regime']}) "
                f"với {top_param['trendSigPct']}% mã đạt p_trend < 0.05, Sharpe TB {top_param['avgSharpe']}, "
                f"thắng Buy & Hold {top_param['beatBuyHoldPct']}%."
            )
        findings.append(
            f"Kiểm định Bắt Xu Hướng (Welch t-test p_trend < 0.05): {stat_pass_pct}% tổng số phép thử ({total_stat_sig}/{total_evals} tổ hợp) chứng minh nắm giữ có lợi thế so với đứng ngoài."
        )
        findings.append(regime_verdict + ".")
        if top_sector and top_sector.get("bestModelId"):
            bm = top_sector["models"][top_sector["bestModelId"]]
            findings.append(
                f"Lĩnh vực nổi bật: {top_sector['industry']} ({top_sector['stockCount']} mã) phù hợp với {top_sector['bestModelName']} "
                f"(Sharpe TB {bm['avgSharpe']}, Lợi nhuận TB {bm['avgReturn']}%)."
            )

        return {
            "basket": basket,
            "startDate": format_date_str(str(eval_min_dk if eval_min_dk is not None else all_prices_df['date_key'].min())),
            "endDate": format_date_str(str(eval_max_dk if eval_max_dk is not None else all_prices_df['date_key'].max())),
            "modelIds": model_ids,
            "modelNames": model_names,
            "paramGrid": param_grid,
            "rows": matrix_rows,
            "totalTickers": len(matrix_rows),
            "totalEvaluations": total_evals,
            "sectorSummary": sector_summary,
            "paramSummary": param_summary,
            "overallConclusion": {
                "topParam": top_param,
                "statSigPct": stat_pass_pct,
                "totalStatSig": total_stat_sig,
                "alphaSigPct": alpha_pass_pct,
                "totalAlphaSig": total_alpha_sig,
                "topVerdictPct": top_verdict_pct,
                "totalTopVerdict": total_top_verdict,
                "totalEvaluations": total_evals,
                "avgTrendSigPct": round(avg_trend_sig, 1),
                "avgMeanRevSigPct": round(avg_mr_sig, 1),
                "avgNonLinearSigPct": round(avg_nl_sig, 1),
                "regimeVerdict": regime_verdict,
                "findings": findings
            }
        }
    finally:
        if con:
            try: con.close()
            except Exception: pass


def main():
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Missing action parameter"}))
        return

    action = sys.argv[1].lower()

    try:
        if action == "meta":
            print(json.dumps(get_metadata(), cls=NpEncoder, ensure_ascii=False))

        elif action == "backtest":
            ticker = sys.argv[2] if len(sys.argv) > 2 else "FPT"
            model_id = sys.argv[3] if len(sys.argv) > 3 else "ma_cross"
            params_raw = sys.argv[4] if len(sys.argv) > 4 else "{}"
            start_date = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "all" else None
            end_date = sys.argv[6] if len(sys.argv) > 6 and sys.argv[6] != "all" else None

            try:
                params = json.loads(params_raw)
            except Exception:
                params = {}

            res = run_backtest(ticker, model_id, params, start_date, end_date)
            print(json.dumps(res, cls=NpEncoder, ensure_ascii=False))

        elif action == "multi_stock":
            model_id = sys.argv[2] if len(sys.argv) > 2 else "ma_cross"
            params_raw = sys.argv[3] if len(sys.argv) > 3 else "{}"
            basket = sys.argv[4] if len(sys.argv) > 4 else "VN30"
            start_date = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "all" else None
            end_date = sys.argv[6] if len(sys.argv) > 6 and sys.argv[6] != "all" else None

            try:
                params = json.loads(params_raw)
            except Exception:
                params = {}

            res = run_multi_stock_screener(model_id, params, basket, start_date=start_date, end_date=end_date)
            print(json.dumps(res, cls=NpEncoder, ensure_ascii=False))

        elif action == "macro_impact":
            ticker = sys.argv[2] if len(sys.argv) > 2 else "GAS"
            macro_symbol = sys.argv[3] if len(sys.argv) > 3 else "CL=F"
            start_date = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
            end_date = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "all" else None

            res = run_macro_impact(ticker, macro_symbol, start_date, end_date)
            print(json.dumps(res, cls=NpEncoder, ensure_ascii=False))

        elif action == "macro_screener":
            macro_symbol = sys.argv[2] if len(sys.argv) > 2 else "CL=F"
            basket = sys.argv[3] if len(sys.argv) > 3 else "VN30"
            start_date = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
            end_date = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "all" else None

            res = run_macro_screener(macro_symbol, basket, start_date, end_date)
            print(json.dumps(res, cls=NpEncoder, ensure_ascii=False))

        elif action == "compare_models":
            ticker = sys.argv[2] if len(sys.argv) > 2 else "FPT"
            start_date = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "all" else None
            end_date = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
            res = run_compare_models(ticker, start_date, end_date)
            print(json.dumps(res, cls=NpEncoder, ensure_ascii=False))

        elif action == "cycle_backtest":
            ticker = sys.argv[2] if len(sys.argv) > 2 else "FPT"
            model_id = sys.argv[3] if len(sys.argv) > 3 else "ma_cross"
            res = run_cycle_backtest(ticker, model_id)
            print(json.dumps(res, cls=NpEncoder, ensure_ascii=False))

        elif action == "batch_matrix":
            basket = sys.argv[2] if len(sys.argv) > 2 else "VN30"
            start_date = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "all" else None
            end_date = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
            res = run_batch_matrix(basket, start_date, end_date)
            print(json.dumps(res, cls=NpEncoder, ensure_ascii=False))

        elif action == "peer_correlation":
            sector_code = sys.argv[2] if len(sys.argv) > 2 else "THEP"
            start_date = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] != "all" else None
            end_date = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] != "all" else None
            custom_leader = sys.argv[5] if len(sys.argv) > 5 and sys.argv[5] != "none" else None
            custom_tickers_raw = sys.argv[6] if len(sys.argv) > 6 and sys.argv[6] != "none" else None
            custom_tickers = [t.strip() for t in custom_tickers_raw.split(",")] if custom_tickers_raw else None

            res = run_peer_correlation(sector_code, start_date, end_date, custom_leader, custom_tickers)
            print(json.dumps(res, cls=NpEncoder, ensure_ascii=False))

        else:
            print(json.dumps({"error": f"Unknown action '{action}'"}))

    except Exception as e:
        import traceback
        print(json.dumps({"error": str(e), "traceback": traceback.format_exc()}))

if __name__ == "__main__":
    main()
