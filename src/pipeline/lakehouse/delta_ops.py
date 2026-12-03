# -*- coding: utf-8 -*-
"""
Delta Lake Operations Engine.
Provides high-performance read, write, time travel, and maintenance for Delta Tables.
"""
import os
import logging
from typing import List, Optional, Union
import pandas as pd
from deltalake import DeltaTable, write_deltalake
from pipeline.lakehouse.config import get_table_path, S3_ENDPOINT, S3_ACCESS_KEY, S3_SECRET_KEY, S3_REGION

log = logging.getLogger("lakehouse.delta_ops")

def get_storage_options():
    return {
        "AWS_ENDPOINT_URL": S3_ENDPOINT,
        "AWS_ACCESS_KEY_ID": S3_ACCESS_KEY,
        "AWS_SECRET_ACCESS_KEY": S3_SECRET_KEY,
        "AWS_REGION": S3_REGION,
        "AWS_S3_ALLOW_UNSAFE_RENAME": "true",
        "AWS_ALLOW_HTTP": "true",
    }

def write_delta(
    df: Union[pd.DataFrame, "pa.Table", "pa.RecordBatchReader"],
    layer: str,
    table_name: str,
    mode: str = "overwrite",
    partition_by: Optional[List[str]] = None,
    use_s3: bool = False
) -> str:
    """
    Write DataFrame, Arrow Table, or streaming RecordBatchReader to a Delta Lake table.
    """
    import pyarrow as pa
    if isinstance(df, pd.DataFrame):
        df = pa.Table.from_pandas(df)

    table_uri = get_table_path(layer, table_name, use_s3=use_s3)
    storage_options = get_storage_options() if use_s3 else None

    # Write Delta Lake
    # On Docker bind-mounted filesystems (e.g. Windows host mounts), delta-rs Rust buffered writer
    # can abort or panic on large tables (>100k rows) due to async rename lock collisions on 9P/virtiofs.
    # Staging the write in native container tempfs (/tmp) and copying eliminates this completely.
    if not use_s3 and mode == "overwrite":
        import tempfile
        import shutil
        from pathlib import Path
        
        target_dir = Path(table_uri)
        tmp_base = "/tmp" if os.path.exists("/tmp") else None
        with tempfile.TemporaryDirectory(dir=tmp_base) as tmp_dir:
            tmp_target = os.path.join(tmp_dir, table_name)
            write_deltalake(
                tmp_target,
                df,
                mode="overwrite",
                partition_by=partition_by,
                storage_options=storage_options,
                schema_mode="overwrite"
            )
            target_dir.parent.mkdir(parents=True, exist_ok=True)
            if target_dir.exists():
                shutil.rmtree(target_dir)
            shutil.copytree(tmp_target, target_dir)
    else:
        write_deltalake(
            table_uri,
            df,
            mode=mode,
            partition_by=partition_by,
            storage_options=storage_options,
            schema_mode="overwrite" if mode == "overwrite" else "merge"
        )
    return table_uri

def read_delta(
    layer: str,
    table_name: str,
    version: Optional[int] = None,
    columns: Optional[List[str]] = None,
    use_s3: bool = False
) -> pd.DataFrame:
    """
    Read a Delta Lake table into a Pandas DataFrame, supporting Time Travel.
    """
    table_uri = get_table_path(layer, table_name, use_s3=use_s3)
    storage_options = get_storage_options() if use_s3 else None

    dt = DeltaTable(table_uri, version=version, storage_options=storage_options)
    return dt.to_pandas(columns=columns)

def get_table_history(layer: str, table_name: str, use_s3: bool = False) -> List[dict]:
    """Retrieve full audit log & commit history for a Delta Table."""
    table_uri = get_table_path(layer, table_name, use_s3=use_s3)
    storage_options = get_storage_options() if use_s3 else None

    dt = DeltaTable(table_uri, storage_options=storage_options)
    return dt.history()

def optimize_table(layer: str, table_name: str, use_s3: bool = False):
    """Compact small files and optimize Delta table performance."""
    table_uri = get_table_path(layer, table_name, use_s3=use_s3)
    storage_options = get_storage_options() if use_s3 else None

    dt = DeltaTable(table_uri, storage_options=storage_options)
    dt.optimize.compact()
