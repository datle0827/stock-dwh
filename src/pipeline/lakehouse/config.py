# -*- coding: utf-8 -*-
"""
Configuration for Stock Data Lakehouse (Medallion Architecture).
Manages storage paths, S3/MinIO endpoints, and Delta Lake parameters.
"""
import os
from pathlib import Path

# Base Paths
_CURRENT_DIR = Path(__file__).resolve().parent

def _find_project_root() -> Path:
    src_dir = Path(__file__).resolve().parents[2]
    if src_dir.name == "src" and (src_dir.parent / "data").is_dir():
        return src_dir.parent
    return src_dir

PROJECT_ROOT = _find_project_root()
SRC_ROOT = Path(__file__).resolve().parents[2] if Path(__file__).resolve().parents[1].name == "pipeline" else PROJECT_ROOT
DATA_ROOT = PROJECT_ROOT / "data"
LAKEHOUSE_ROOT = DATA_ROOT / "lakehouse"

BRONZE_PATH = LAKEHOUSE_ROOT / "bronze"
SILVER_PATH = LAKEHOUSE_ROOT / "silver"
GOLD_PATH = LAKEHOUSE_ROOT / "gold"
RAW_DATA_PATH = DATA_ROOT / "raw"
WAREHOUSE_DB_PATH = DATA_ROOT / "warehouse" / "vn30.duckdb"

# S3 / MinIO Configuration
S3_ENDPOINT = os.getenv("S3_ENDPOINT", "http://localhost:9000")
S3_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID", "minioadmin")
S3_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin")
S3_BUCKET = os.getenv("LAKEHOUSE_BUCKET", "stock-lakehouse")
S3_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

# Ensure local directories exist
for p in [BRONZE_PATH, SILVER_PATH, GOLD_PATH]:
    p.mkdir(parents=True, exist_ok=True)

def get_table_path(layer: str, table_name: str, use_s3: bool = False) -> str:
    """Return local or S3 URI for a Delta Lake table."""
    layer = layer.lower()
    if use_s3:
        return f"s3://{S3_BUCKET}/{layer}/{table_name}"
    
    if layer == "bronze":
        return str(BRONZE_PATH / table_name)
    elif layer == "silver":
        return str(SILVER_PATH / table_name)
    elif layer == "gold":
        return str(GOLD_PATH / table_name)
    else:
        raise ValueError(f"Unknown layer: {layer}. Must be bronze, silver, or gold.")
