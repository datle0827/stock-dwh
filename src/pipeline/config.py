from pathlib import Path
import yaml, pandas as pd
from dotenv import load_dotenv

SRC_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = SRC_ROOT.parent if (SRC_ROOT.parent / "data").is_dir() else SRC_ROOT
ROOT = SRC_ROOT

if (SRC_ROOT / ".env").exists():
    load_dotenv(SRC_ROOT / ".env")
elif (PROJECT_ROOT / ".env").exists():
    load_dotenv(PROJECT_ROOT / ".env")

def settings() -> dict:
    cfg = SRC_ROOT / "config/settings.yaml"
    if not cfg.exists():
        cfg = PROJECT_ROOT / "config/settings.yaml"
    return yaml.safe_load(cfg.read_text(encoding="utf-8"))

def sources() -> dict:
    src_cfg = SRC_ROOT / "config/sources.yaml"
    if not src_cfg.exists():
        src_cfg = PROJECT_ROOT / "config/sources.yaml"
    return yaml.safe_load(src_cfg.read_text(encoding="utf-8"))

def tickers() -> pd.DataFrame:
    t_path = SRC_ROOT / settings()["paths"]["tickers"]
    if not t_path.exists():
        t_path = PROJECT_ROOT / settings()["paths"]["tickers"]
    return pd.read_csv(t_path)

def get_all_market_tickers(exchanges=("HOSE", "HNX", "HSX")) -> pd.DataFrame:
    """Trả về toàn bộ danh sách mã cổ phiếu niêm yết trên 2 sàn HOSE và HNX."""
    # 1. Đọc từ hồ sơ công ty toàn thị trường
    profile_path = path("raw") / "companies" / "profile.csv"
    if profile_path.exists():
        try:
            df = pd.read_csv(profile_path)
            if 'exchange' in df.columns:
                df['exchange'] = df['exchange'].replace({'HSX': 'HOSE'})
                if exchanges:
                    valid_ex = [e.upper() for e in exchanges]
                    if 'HSX' in valid_ex and 'HOSE' not in valid_ex:
                        valid_ex.append('HOSE')
                    df = df[df['exchange'].str.upper().isin(valid_ex)]
                return df[['ticker', 'exchange']].dropna().drop_duplicates()
        except Exception:
            pass

    # 2. Truy vấn từ Lakehouse Gold dim_company
    try:
        from pipeline.lakehouse.catalog import get_lakehouse_con
        con = get_lakehouse_con(in_memory=True)
        df = con.execute("SELECT ticker, exchange FROM lakehouse_gold.dim_company WHERE exchange IN ('HOSE', 'HNX') AND (is_vnindex = TRUE OR is_hnxindex = TRUE)").df()
        if len(df) > 0:
            return df[['ticker', 'exchange']].dropna().drop_duplicates()
    except Exception:
        pass

    # 3. Fallback
    df_t = tickers()
    if 'exchange' not in df_t.columns:
        df_t['exchange'] = 'HOSE'
    return df_t[['ticker', 'exchange']].dropna().drop_duplicates()

def path(key: str) -> Path:
    rel = settings()["paths"][key]
    if key in ("raw", "staging", "warehouse") or rel.startswith("data"):
        return PROJECT_ROOT / rel
    return SRC_ROOT / rel
