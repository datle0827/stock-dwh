"""Ghi dữ liệu thô vào data/raw theo quy ước:
data/raw/<dataset>/<source>/dt=YYYY-MM-DD/<name>.<ext>
"""
import hashlib, json
from datetime import datetime
from pathlib import Path
from pipeline.config import path

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def save_raw(dataset: str, source: str, name: str, content, ext: str = "json") -> Path:
    if isinstance(content, (dict, list)):
        content = json.dumps(content, ensure_ascii=False, indent=2, default=str)
    if isinstance(content, str):
        content = content.encode("utf-8")
    today = datetime.now().strftime("%Y-%m-%d")
    folder = path("raw") / dataset / source / f"dt={today}"
    folder.mkdir(parents=True, exist_ok=True)
    fp = folder / f"{name}.{ext}"
    fp.write_bytes(content)
    return fp
