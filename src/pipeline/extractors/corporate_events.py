import asyncio
import pandas as pd
from pathlib import Path
from datetime import datetime
import logging
import aiohttp
import json

from pipeline.config import settings

logger = logging.getLogger(__name__)

async def fetch_vnd_events(ticker: str, session: aiohttp.ClientSession) -> pd.DataFrame:
    """Lấy dữ liệu Sự kiện từ VNDirect API (api-finfo) tốc độ cao"""
    url = f'https://api-finfo.vndirect.com.vn/v4/events?q=code:{ticker}&size=1000'
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    try:
        async with session.get(url, headers=headers, timeout=10) as response:
            if response.status == 200:
                data = await response.json()
                items = data.get('data', [])
                if items:
                    df = pd.DataFrame(items)
                    return df
            else:
                logger.error(f"Lỗi API cho {ticker}: HTTP {response.status}")
    except Exception as e:
        logger.error(f"Lỗi mạng khi cào sự kiện {ticker}: {e}")
        
    return pd.DataFrame()

async def run_events_crawler():
    from pipeline.config import get_all_market_tickers, path, SRC_ROOT
    df_market = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))
    all_tickers = df_market['ticker'].dropna().unique().tolist()
    
    today = datetime.now().strftime("%Y-%m-%d")
    export_dir = path("raw") / "events" / f"dt={today}"
    export_dir.mkdir(parents=True, exist_ok=True)

    # Checkpoint trong src/config/checkpoints/ (không lưu trong /data/)
    ckpt_dir = SRC_ROOT / "config" / "checkpoints"
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    ckpt_file = ckpt_dir / "corporate_events.json"
    ckpt = {}
    if ckpt_file.exists():
        try:
            ckpt = json.loads(ckpt_file.read_text(encoding="utf-8"))
        except Exception:
            pass

    if ckpt.get("last_crawled_date") == today and ckpt.get("status") == "done":
        logger.info(f"Sự kiện doanh nghiệp đã cào xong trong phiên hôm nay ({today}). Bỏ qua.")
        return
    
    # Lọc bỏ các mã đã có file CSV hôm nay
    pending_tickers = [t for t in all_tickers if not (export_dir / f"{t}_events.csv").exists()]
    if not pending_tickers:
        logger.info(f"Tất cả {len(all_tickers)} mã đã có file sự kiện hôm nay ({today}).")
        ckpt["last_crawled_date"] = today
        ckpt["status"] = "done"
        ckpt_file.write_text(json.dumps(ckpt, indent=2), encoding="utf-8")
        return

    logger.info(f"Bắt đầu cào siêu tốc Sự kiện Doanh nghiệp qua VNDirect API cho {len(pending_tickers)} mã (đã bỏ qua {len(all_tickers)-len(pending_tickers)} mã)...")
    
    saved_count = 0
    async with aiohttp.ClientSession() as session:
        for i in range(0, len(pending_tickers), 20):  # Batch 20 mã mỗi lần
            batch_tickers = pending_tickers[i:i+20]
            tasks = [fetch_vnd_events(t, session) for t in batch_tickers]
            results = await asyncio.gather(*tasks)
            
            for ticker, df in zip(batch_tickers, results):
                if not df.empty:
                    # Xuất Raw CSV
                    csv_path = export_dir / f"{ticker}_events.csv"
                    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
                    saved_count += len(df)
                    
            await asyncio.sleep(1) # Chống spam API
            
    ckpt["last_crawled_date"] = today
    ckpt["status"] = "done"
    ckpt["updated_at"] = datetime.now().isoformat()
    ckpt_file.write_text(json.dumps(ckpt, indent=2), encoding="utf-8")
    logger.info(f"Hoàn tất lưu {saved_count} sự kiện Doanh nghiệp ra Raw: {export_dir}")

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    asyncio.run(run_events_crawler())
