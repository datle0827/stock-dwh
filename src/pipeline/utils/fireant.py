# -*- coding: utf-8 -*-
"""
Tiện ích lấy và quản lý Bearer Token của FireAnt một cách tự động và bền bỉ.
Tự động lưu và làm mới vào data/raw/fireant_token.txt khi hết hạn.
"""
import os
import sys
import time
import logging
import asyncio
import requests
from pathlib import Path
from pipeline.config import SRC_ROOT

log = logging.getLogger(__name__)

TOKEN_PATH = SRC_ROOT / "config" / "fireant_token.txt"

def _is_token_valid(token: str) -> bool:
    """Kiểm tra token có còn hiệu lực không bằng một request nhẹ."""
    if not token:
        return False
    try:
        headers = {
            "Authorization": token if token.startswith("Bearer ") else f"Bearer {token}",
            "User-Agent": "Mozilla/5.0"
        }
        r = requests.get("https://restv2.fireant.vn/symbols/VNM/fundamental", headers=headers, timeout=5)
        return r.status_code == 200
    except Exception:
        return False

async def fetch_token_via_playwright() -> str:
    """Sử dụng Playwright headless để hứng Bearer Token tự động từ FireAnt."""
    try:
        from playwright.async_api import async_playwright
        log.info("Đang khởi động Playwright headless để lấy Token FireAnt...")
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            captured_token = None

            def handle_response(response):
                nonlocal captured_token
                if 'fireant.vn' in response.url.lower():
                    try:
                        auth = response.request.headers.get('authorization')
                        if auth and 'Bearer' in auth:
                            captured_token = auth
                    except Exception:
                        pass

            page.on('response', handle_response)
            await page.goto('https://fireant.vn/dashboard', wait_until='networkidle')
            await asyncio.sleep(3)
            await browser.close()
            return captured_token
    except Exception as e:
        log.warning(f"Không thể khởi động Playwright: {e}")
        return None

async def get_fireant_token() -> str:
    """Lấy token hợp lệ: kiểm tra cache file trước, nếu thiếu/hết hạn thì tự động cấp mới."""
    TOKEN_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    # 1. Đọc từ file cache
    if TOKEN_PATH.exists():
        try:
            cached = TOKEN_PATH.read_text(encoding="utf-8").strip()
            if not cached.startswith("Bearer "):
                cached = f"Bearer {cached}"
            if _is_token_valid(cached):
                log.info("Token FireAnt trong cache src/config/fireant_token.txt còn hiệu lực.")
                return cached
            else:
                log.info("Token FireAnt trong cache đã hết hạn. Đang cấp mới...")
        except Exception:
            pass

    # 2. Cấp mới qua Playwright
    new_token = await fetch_token_via_playwright()
    if new_token:
        try:
            TOKEN_PATH.write_text(new_token, encoding="utf-8")
            log.info("Đã lưu FireAnt Token mới vào %s", TOKEN_PATH)
        except Exception as e:
            log.warning("Không thể lưu cache token: %s", e)
        return new_token

    log.error("Không thể lấy FireAnt Token!")
    return None

