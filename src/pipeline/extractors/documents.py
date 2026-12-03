import asyncio
import json
import logging
from typing import List, Dict, Any
import pandas as pd
from datetime import datetime
from playwright.async_api import async_playwright

from pipeline.utils import db
logger = logging.getLogger(__name__)

async def fetch_documents_page(page, token: str, ticker: str, page_num: int) -> List[Dict[str, Any]]:
    data = await page.evaluate(f'''async () => {{
        let formData = new URLSearchParams();
        formData.append('code', '{ticker}'); 
        formData.append('page', '{page_num}');
        formData.append('pageSize', '50');
        formData.append('__RequestVerificationToken', '{token}');
        
        try {{
            let res = await fetch('https://finance.vietstock.vn/data/GetDocument', {{
                method: 'POST',
                headers: {{
                    'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
                    'X-Requested-With': 'XMLHttpRequest'
                }},
                body: formData.toString()
            }});
            if (!res.ok) return null;
            return await res.json();
        }} catch(e) {{
            return null;
        }}
    }}''')
    
    await asyncio.sleep(0.2) # small delay
    return data

def parse_vietstock_date(date_str):
    if not date_str:
        return None
    # /Date(1785807813773)/
    try:
        timestamp = int(date_str.replace('/Date(', '').replace(')/', ''))
        return datetime.fromtimestamp(timestamp / 1000).strftime('%Y-%m-%d')
    except:
        return None

async def run_documents_crawler():
    con = db.connect()
    
    # Init table if not exists
    con.execute("""
        CREATE TABLE IF NOT EXISTS mart.fact_documents (
            ticker VARCHAR,
            title VARCHAR,
            document_url VARCHAR,
            published_date DATE,
            file_info_id BIGINT,
            UNIQUE(ticker, file_info_id)
        )
    """)
    
    from pipeline.config import get_all_market_tickers
    df_market = get_all_market_tickers(exchanges=('HOSE', 'HNX', 'HSX'))
    all_tickers = df_market['ticker'].dropna().unique().tolist()
    
    processed = con.execute("SELECT DISTINCT ticker FROM mart.fact_documents").df()['ticker'].tolist()
    pending = [t for t in all_tickers if t not in processed]
    
    if not pending:
        logger.info("Tất cả mã đã được cào link tài liệu PDF.")
        return
        
    logger.info(f"Cần cào Tài liệu cho {len(pending)} mã.")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64)')
        page = await context.new_page()
        
        logger.info("Mở trang Vietstock để lấy Token...")
        await page.goto('https://finance.vietstock.vn/SSI/tai-chinh.htm', wait_until='domcontentloaded', timeout=60000)
        await page.wait_for_timeout(3000)
        
        token = await page.evaluate("() => { let el = document.querySelector('input[name=__RequestVerificationToken]'); return el ? el.value : ''; }")
        if not token:
            logger.error("Không lấy được token Vietstock.")
            await browser.close()
            return
            
        for ticker in pending:
            page_num = 1
            records = []
            logger.info(f"Đang lấy tài liệu cho {ticker}...")
            
            while True:
                data = await fetch_documents_page(page, token, ticker, page_num)
                if not data or len(data) == 0:
                    break
                    
                for item in data:
                    records.append({
                        'ticker': ticker,
                        'title': item.get('Title', ''),
                        'document_url': item.get('Url', ''),
                        'published_date': parse_vietstock_date(item.get('LastUpdate')),
                        'file_info_id': item.get('FileInfoID')
                    })
                
                # Check pagination
                total_row = data[0].get('TotalRow', 0) if len(data) > 0 else 0
                if page_num * 50 >= total_row:
                    break
                    
                page_num += 1
                
            if records:
                df = pd.DataFrame(records)
                con.register('temp_docs', df)
                con.execute('''
                    INSERT INTO mart.fact_documents (ticker, title, document_url, published_date, file_info_id)
                    SELECT ticker, title, document_url, CAST(published_date AS DATE), file_info_id FROM temp_docs
                    ON CONFLICT (ticker, file_info_id) DO NOTHING
                ''')
                con.unregister('temp_docs')
                logger.info(f"Đã lưu {len(records)} tài liệu cho {ticker}")
            else:
                logger.info(f"Không có tài liệu cho {ticker}")
                
        await browser.close()

if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO, format='%(message)s')
    asyncio.run(run_documents_crawler())
