# -*- coding: utf-8 -*-
"""
Cào BCTC siêu sâu (hơn 10 năm) từ FireAnt bằng Guest Token.
Extractor chỉ ghi vào data/raw/ — KHÔNG mở DuckDB để ghi.
Checkpoint lưu tại data/raw/financial_reports/.checkpoint.txt
"""
import asyncio
import aiohttp
import logging
import json

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

from pipeline.utils.fireant import get_fireant_token

import datetime

async def fetch_bctc(session, ticker, type_code, token):
    current_year = datetime.datetime.now().year
    url = f"https://restv2.fireant.vn/symbols/{ticker}/full-financial-reports?type={type_code}&year={current_year}&quarter=4&limit=100"
    headers = {'Authorization': token, 'User-Agent': 'Mozilla/5.0'}
    for _ in range(3):
        try:
            async with session.get(url, headers=headers) as r:
                if r.status == 200:
                    return await r.json()
                elif r.status == 429:
                    await asyncio.sleep(2)
                else:
                    await asyncio.sleep(1)
        except:
            await asyncio.sleep(1)
    return None

async def process_ticker(session, ticker, exchange, token, semaphore):
    async with semaphore:
        types_map = {
            1: 'BalanceSheet',
            2: 'IncomeStatement',
            3: 'CashFlowDirect',
            4: 'CashFlowIndirect'
        }
        
        has_data = False
        all_rows_to_insert = []
        try:
            for type_code, report_name in types_map.items():
                data = await fetch_bctc(session, ticker, type_code, token)
                if data and isinstance(data, list):
                    rows_to_insert = []
                    for row in data:
                        item_id = row.get('id')
                        item_name = row.get('name')
                        parent_id = row.get('parentID')
                        level = row.get('level')
                        
                        for val_obj in row.get('values', []):
                            if val_obj.get('value') is not None:
                                rows_to_insert.append((
                                    ticker, report_name, item_id, item_name, 
                                    parent_id, level, val_obj.get('year'), 
                                    val_obj.get('quarter'), val_obj.get('value')
                                ))
                    
                    if rows_to_insert:
                        has_data = True
                        all_rows_to_insert.extend(rows_to_insert)
            
            if all_rows_to_insert:
                import pandas as pd
                from pipeline.config import path
                out_dir = path("raw") / "financial_reports"
                out_dir.mkdir(parents=True, exist_ok=True)
                df_out = pd.DataFrame(all_rows_to_insert, columns=[
                    'ticker', 'report_type', 'item_id', 'item_name', 'parent_id', 'level', 'year', 'quarter', 'value'
                ])
                df_out.to_csv(out_dir / f"{ticker}.csv", index=False)

            # Checkpoint file-based trong src/config/checkpoints/ (không lưu trong /data/)
            from pipeline.config import SRC_ROOT
            ckpt_file = SRC_ROOT / "config" / "checkpoints" / "financial_reports.txt"
            ckpt_file.parent.mkdir(parents=True, exist_ok=True)
            with open(ckpt_file, "a", encoding="utf-8") as f:
                f.write(f"{ticker}\n")

            if has_data:
                log.info(f"[{ticker}] Đã lưu BCTC thành công ra CSV.")
        except Exception as e:
            log.error(f"[{ticker}] Lỗi: {e}")

async def run_async():
    token = await get_fireant_token()
    if not token:
        log.error("Không lấy được Token!")
        return

    from pipeline.config import get_all_market_tickers, path
    df_tickers = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))

    # Checkpoint file-based trong src/config/checkpoints/ (không dùng DuckDB, không lưu trong /data/)
    from pipeline.config import SRC_ROOT
    done_tickers = set()
    ckpt_file = SRC_ROOT / "config" / "checkpoints" / "financial_reports.txt"
    if ckpt_file.exists():
        with open(ckpt_file, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    done_tickers.add(line.strip())
                    
    tickers_to_crawl = df_tickers[~df_tickers['ticker'].isin(done_tickers)]
    
    log.info(f"Cần lấy BCTC cho {len(tickers_to_crawl)} mã.")
    if tickers_to_crawl.empty: return

    semaphore = asyncio.Semaphore(5)
    async with aiohttp.ClientSession() as session:
        tasks = [process_ticker(session, row['ticker'], row['exchange'], token, semaphore) for _, row in tickers_to_crawl.iterrows()]
        await asyncio.gather(*tasks)
        
    log.info("HOÀN THÀNH CÀO BCTC TỪ FIREANT!")

def run():
    asyncio.run(run_async())

if __name__ == "__main__":
    run()
