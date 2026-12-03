# -*- coding: utf-8 -*-
"""
Per-Layer Sync for Medallion Lakehouse to MinIO S3 Object Storage.

Three independent functions, each called at the end of its corresponding pipeline stage:
  - sync_bronze() : called after extractors/staging  → uploads data/raw/ as bronze/
  - sync_silver() : called after build_silver_layer  → 1:1 mirror of data/lakehouse/silver/
  - sync_gold()   : called after build_gold_layer    → 1:1 mirror of data/lakehouse/gold/

Usage (manual):
    python scripts/sync_lakehouse_to_minio.py               # sync all 3 layers (incremental 14d for partitioned bronze)
    python scripts/sync_lakehouse_to_minio.py bronze        # sync bronze recent 14 days + mutable files
    python scripts/sync_lakehouse_to_minio.py bronze --full # backfill ALL historical bronze partitions
    python scripts/sync_lakehouse_to_minio.py silver        # sync silver only
    python scripts/sync_lakehouse_to_minio.py gold          # sync gold only
"""
import os
import re
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError, EndpointConnectionError

if sys.platform == "win32" and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from pipeline.lakehouse.config import LAKEHOUSE_ROOT, RAW_DATA_PATH

S3_ENDPOINT   = os.getenv("S3_ENDPOINT",           "http://127.0.0.1:9000")
S3_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID",     "minioadmin")
S3_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "minioadmin")
S3_BUCKET     = os.getenv("LAKEHOUSE_BUCKET",      "stock-lakehouse")

MAX_WORKERS = 25

_DT_DASH_RE = re.compile(r"^dt=(\d{4}-\d{2}-\d{2})$")
_DT_COMP_RE = re.compile(r"^dt=(\d{8})$")


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _get_s3(max_pool_connections: int = 64):
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        config=Config(
            signature_version="s3v4",
            max_pool_connections=max_pool_connections,
        ),
    )


def _ensure_bucket(s3) -> bool:
    """Return True if bucket is ready, False if MinIO is unreachable."""
    try:
        s3.head_bucket(Bucket=S3_BUCKET)
        return True
    except EndpointConnectionError:
        print(f"[-] KHÔNG THỂ KẾT NỐI MINIO tại {S3_ENDPOINT} — bỏ qua sync.", flush=True)
        return False
    except ClientError:
        try:
            s3.create_bucket(Bucket=S3_BUCKET)
            print(f"[+] Đã tạo bucket '{S3_BUCKET}'.", flush=True)
            return True
        except Exception as e:
            print(f"[-] Lỗi tạo bucket: {e}", flush=True)
            return False


def _upload_one(s3, local_path: Path, s3_key: str) -> tuple[str, float]:
    s3.upload_file(str(local_path), S3_BUCKET, s3_key)
    return s3_key, local_path.stat().st_size / (1024 * 1024)


def _parallel_upload(s3, file_key_pairs: list[tuple[Path, str]], label: str, max_workers: int = MAX_WORKERS):
    """Upload list of (local_path, s3_key) in parallel, print progress."""
    total = len(file_key_pairs)
    if total == 0:
        print(f"  -> {label}: Tất cả tệp đã đồng bộ, không có tệp mới.", flush=True)
        return

    # Tránh stat() hàng loạt trước khi upload nếu số lượng file lớn (chậm qua Docker bind-mount)
    if total <= 500:
        total_mb = sum(p.stat().st_size for p, _ in file_key_pairs) / (1024 * 1024)
        print(f"[+] {label}: {total:,} tệp ({total_mb:.2f} MB) — bắt đầu upload song song...", flush=True)
    else:
        print(f"[+] {label}: {total:,} tệp — bắt đầu upload song song ({max_workers} luồng)...", flush=True)

    t0 = time.time()
    done = 0
    done_mb = 0.0
    failed = 0

    with ThreadPoolExecutor(max_workers=max_workers) as ex:
        futures = {ex.submit(_upload_one, s3, fp, key): (fp, key) for fp, key in file_key_pairs}
        for fut in as_completed(futures):
            fp, key = futures[fut]
            try:
                _, sz = fut.result()
                done += 1
                done_mb += sz
                if done % max(1, total // 20) == 0 or done == total:
                    pct = done / total * 100
                    print(f"  -> [{done}/{total}] {pct:5.1f}%  {key}  ({sz:.2f} MB)", flush=True)
            except Exception as e:
                failed += 1
                print(f"  [!] LỖI {fp}: {e}", flush=True)

    elapsed = time.time() - t0
    rate = done_mb / elapsed if elapsed > 0 else 0
    msg = f"[+] {label} hoàn tất: {done}/{total} tệp ({done_mb:.2f} MB) trong {elapsed:.1f}s ({rate:.2f} MB/s)"
    if failed:
        msg += f" | Lỗi: {failed}"
    print(msg, flush=True)


def _prune_remote(s3, prefix: str, local_keys: set[str]):
    """Delete remote objects under prefix that are no longer local."""
    paginator = s3.get_paginator("list_objects_v2")
    obsolete = []
    try:
        for page in paginator.paginate(Bucket=S3_BUCKET, Prefix=prefix):
            for obj in page.get("Contents", []):
                if obj["Key"] not in local_keys:
                    obsolete.append({"Key": obj["Key"]})
        if obsolete:
            print(f"[+] Dọn dẹp {len(obsolete)} tệp lỗi thời trên MinIO ({prefix})...", flush=True)
            for chunk in [obsolete[i:i+1000] for i in range(0, len(obsolete), 1000)]:
                s3.delete_objects(Bucket=S3_BUCKET, Delete={"Objects": chunk})
    except Exception as e:
        print(f"[!] Cảnh báo dọn dẹp {prefix}: {e}", flush=True)


def _parse_dt_dir(dirname: str) -> date | None:
    """Parse date from dt=YYYY-MM-DD or dt=YYYYMMDD folder names; return None if not dated."""
    m = _DT_DASH_RE.match(dirname)
    if m:
        return datetime.strptime(m.group(1), "%Y-%m-%d").date()
    m = _DT_COMP_RE.match(dirname)
    if m:
        return datetime.strptime(m.group(1), "%Y%m%d").date()
    return None


def _collect_bronze_files(recent_days: int | None) -> tuple[list[tuple[Path, str, bool]], set[str]]:
    """
    Walk data/raw domains with fast os.walk + partition pruning.
    Returns:
      - candidates: list of (local_path, s3_key, is_partitioned_dt)
      - prefixes_to_check: set of S3 directory prefixes covering candidates
    """
    cutoff = (date.today() - timedelta(days=recent_days)) if recent_days is not None else None
    candidates: list[tuple[Path, str, bool]] = []
    prefixes_to_check: set[str] = set()

    for domain in BRONZE_DOMAINS:
        dom_path = RAW_DATA_PATH / domain
        if not dom_path.exists():
            continue

        for root_str, dirs, files in os.walk(dom_path):
            # Bỏ qua file ẩn giữ chỗ
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))

            if cutoff is not None:
                kept_dirs = []
                for d in dirs:
                    if d.startswith("dt="):
                        dt_val = _parse_dt_dir(d)
                        # Chỉ giữ phân vùng trong cửa sổ recent_days (bỏ qua phân vùng cũ & dt=unknown)
                        if dt_val is not None and dt_val >= cutoff:
                            kept_dirs.append(d)
                    else:
                        kept_dirs.append(d)
                dirs[:] = kept_dirs

            if not files:
                continue

            root_path = Path(root_str)
            rel_dir = root_path.relative_to(RAW_DATA_PATH).as_posix()
            in_dt_partition = any(part.startswith("dt=") for part in root_path.parts)
            s3_dir_prefix = f"bronze/{rel_dir}/" if rel_dir != "." else "bronze/"
            prefixes_to_check.add(s3_dir_prefix)

            for fname in files:
                if fname.startswith("."):
                    continue
                fp = root_path / fname
                s3_key = f"{s3_dir_prefix}{fname}"
                candidates.append((fp, s3_key, in_dt_partition))

    return candidates, prefixes_to_check


# ---------------------------------------------------------------------------
# Bronze sync  — incremental (append-only, never deletes remote files)
# Source:  data/raw/<domain>/...
# Target:  s3://stock-lakehouse/bronze/<domain>/...
# ---------------------------------------------------------------------------

BRONZE_DOMAINS = [
    "market_prices", "market_indices", "foreign_trading", "financial_reports",
    "news", "documents", "events", "macro", "companies", "interest_rates",
]


def sync_bronze(max_workers: int = MAX_WORKERS, recent_days: int | None = 14) -> bool:
    """
    Incremental sync: data/raw/ → s3://stock-lakehouse/bronze/
    - With recent_days=14 (default): skips dt= partitions older than 14 days so daily runs stay <10s,
      while still checking mutable snapshot files (companies, financial_reports, documents, macro, indices).
    - With recent_days=None (--full): scans all historical dt= partitions from 2016 onward.
    Never deletes remote files (raw data is immutable / append-only).
    """
    mode_label = f"gần nhất {recent_days} ngày" if recent_days is not None else "FULL lịch sử"
    print(f"\n--- SYNC BRONZE (RAW → MinIO bronze/ | Chế độ: {mode_label}) ---", flush=True)
    s3 = _get_s3(max_pool_connections=max(max_workers * 2, 64))
    if not _ensure_bucket(s3):
        return False

    t_scan = time.time()
    candidates, prefixes_to_check = _collect_bronze_files(recent_days=recent_days)
    if not candidates:
        print("  [!] Không tìm thấy tệp raw nào.", flush=True)
        return True

    # Liệt kê object trên MinIO theo đúng các prefix cần kiểm tra thay vì quét toàn bộ >200k file cũ
    remote_sizes: dict[str, int] = {}
    try:
        if recent_days is None:
            paginator = s3.get_paginator("list_objects_v2")
            for page in paginator.paginate(Bucket=S3_BUCKET, Prefix="bronze/"):
                for obj in page.get("Contents", []):
                    remote_sizes[obj["Key"]] = obj["Size"]
        else:
            def _list_prefix(pfx: str) -> dict[str, int]:
                res: dict[str, int] = {}
                pg = s3.get_paginator("list_objects_v2")
                for page in pg.paginate(Bucket=S3_BUCKET, Prefix=pfx, Delimiter="/"):
                    for obj in page.get("Contents", []):
                        res[obj["Key"]] = obj["Size"]
                return res

            with ThreadPoolExecutor(max_workers=12) as list_ex:
                for sub_map in list_ex.map(_list_prefix, sorted(prefixes_to_check)):
                    remote_sizes.update(sub_map)
    except Exception as e:
        print(f"[!] Không thể liệt kê remote bronze: {e} — sẽ upload lại ứng viên.", flush=True)

    to_upload: list[tuple[Path, str]] = []
    for fp, s3_key, in_dt_partition in candidates:
        if s3_key not in remote_sizes:
            to_upload.append((fp, s3_key))
        elif not in_dt_partition:
            # File snapshot ngoài dt= (vd profile.csv, BCTC *.csv, history/*.csv) có thể được ghi đè tại chỗ
            try:
                if fp.stat().st_size != remote_sizes[s3_key]:
                    to_upload.append((fp, s3_key))
            except OSError:
                to_upload.append((fp, s3_key))

    skipped = len(candidates) - len(to_upload)
    print(
        f"  -> Đã quét {len(candidates):,} tệp trong {time.time() - t_scan:.2f}s "
        f"(bỏ qua {skipped:,} tệp không đổi, cần tải {len(to_upload):,} tệp).",
        flush=True,
    )

    _parallel_upload(s3, to_upload, "Bronze", max_workers=max_workers)
    return True


# ---------------------------------------------------------------------------
# Silver sync  — 1:1 mirror (Delta Lake tables)
# Source:  data/lakehouse/silver/
# Target:  s3://stock-lakehouse/silver/
# ---------------------------------------------------------------------------

def sync_silver(max_workers: int = MAX_WORKERS) -> bool:
    """
    Mirror sync: data/lakehouse/silver/ → s3://stock-lakehouse/silver/
    Uploads all local files; prunes obsolete remote files for a 1:1 mirror.
    """
    print("\n--- SYNC SILVER (Delta Lake → MinIO silver/) ---", flush=True)
    s3 = _get_s3(max_pool_connections=max(max_workers * 2, 64))
    if not _ensure_bucket(s3):
        return False

    silver_path = LAKEHOUSE_ROOT / "silver"
    if not silver_path.exists():
        print("  [!] Thư mục silver chưa tồn tại.", flush=True)
        return True

    local_files = [p for p in silver_path.rglob("*") if p.is_file()]
    file_key_map: dict[Path, str] = {
        fp: f"silver/{fp.relative_to(silver_path).as_posix()}"
        for fp in local_files
    }

    _prune_remote(s3, "silver/", set(file_key_map.values()))
    _parallel_upload(s3, list(file_key_map.items()), "Silver", max_workers=max_workers)
    return True


# ---------------------------------------------------------------------------
# Gold sync  — 1:1 mirror (Delta Lake tables)
# Source:  data/lakehouse/gold/
# Target:  s3://stock-lakehouse/gold/
# ---------------------------------------------------------------------------

def sync_gold(max_workers: int = MAX_WORKERS) -> bool:
    """
    Mirror sync: data/lakehouse/gold/ → s3://stock-lakehouse/gold/
    Uploads all local files; prunes obsolete remote files for a 1:1 mirror.
    """
    print("\n--- SYNC GOLD (Delta Lake → MinIO gold/) ---", flush=True)
    s3 = _get_s3(max_pool_connections=max(max_workers * 2, 64))
    if not _ensure_bucket(s3):
        return False

    gold_path = LAKEHOUSE_ROOT / "gold"
    if not gold_path.exists():
        print("  [!] Thư mục gold chưa tồn tại.", flush=True)
        return True

    local_files = [p for p in gold_path.rglob("*") if p.is_file()]
    file_key_map: dict[Path, str] = {
        fp: f"gold/{fp.relative_to(gold_path).as_posix()}"
        for fp in local_files
    }

    _prune_remote(s3, "gold/", set(file_key_map.values()))
    _parallel_upload(s3, list(file_key_map.items()), "Gold", max_workers=max_workers)
    return True


# ---------------------------------------------------------------------------
# Legacy wrapper  — kept for backward compatibility
# ---------------------------------------------------------------------------

def sync_to_minio(layers=("bronze", "silver", "gold"), **kwargs):
    """Sync all requested layers sequentially. Kept for backward compat."""
    if "bronze" in layers:
        sync_bronze()
    if "silver" in layers:
        sync_silver()
    if "gold" in layers:
        sync_gold()


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    args = [a.lower() for a in sys.argv[1:]]
    full_bronze = "--full" in args
    positional = [a for a in args if not a.startswith("-")]
    layer_arg = positional[0] if positional else "all"

    print("=" * 70, flush=True)
    print("   ĐỒNG BỘ DATA LAKEHOUSE LÊN MINIO S3", flush=True)
    print(f"   Endpoint: {S3_ENDPOINT}  |  Bucket: {S3_BUCKET}", flush=True)
    print("=" * 70, flush=True)

    if layer_arg in ("all", "bronze"):
        sync_bronze(recent_days=None if full_bronze else 14)
    if layer_arg in ("all", "silver"):
        sync_silver()
    if layer_arg in ("all", "gold"):
        sync_gold()

    print("\n✅ Hoàn tất đồng bộ MinIO.", flush=True)
