from datetime import datetime, timedelta
import os
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.utils.task_group import TaskGroup

# Đường dẫn tuyệt đối đến thư mục gốc của project trong Docker container
PROJECT_ROOT = "/opt/airflow"

# Cấu hình mặc định cho các task
default_args = {
    'owner': 'data_team',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=3),
}

with DAG(
    'vn30_data_pipeline', # Giữ ID nội bộ vn30_data_pipeline để bảo toàn 100% vệt log & lịch sử chạy trên UI
    default_args=default_args,
    description='Vietnam Stock Data Lakehouse Pipeline - Medallion Architecture (HOSE & HNX)',
    schedule_interval='0 18 * * *', # Chạy lúc 18:00 hàng ngày sau giờ đóng cửa
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=['lakehouse', 'stock_dwh', 'hose_hnx', 'extractors', 'delta'],
) as dag:
    
    # Task command: cd vào thư mục project để chạy script chuẩn module path
    cd_command = f"cd {PROJECT_ROOT} && export PYTHONPATH={PROJECT_ROOT} && "
    
    # ─── BƯỚC 1: DỮ LIỆU THỊ TRƯỜNG & CHỈ SỐ (VCI / TCBS) ───────────────────
    with TaskGroup("market_data_group", tooltip="Cào nến giá & chỉ số HOSE & HNX") as market_group:
        extract_market_prices = BashOperator(
            task_id='extract_market_prices',
            bash_command=f"{cd_command} python -m pipeline.extractors.market_prices",
        )
        extract_market_indices = BashOperator(
            task_id='extract_market_indices',
            bash_command=f"{cd_command} python -m pipeline.extractors.market_indices",
        )

    # ─── BƯỚC 2: DỮ LIỆU DOANH NGHIỆP TỪ FIREANT (QUẢN LÝ TOKEN TUẦN TỰ) ─────
    with TaskGroup("fireant_group", tooltip="Cào FireAnt có kiểm soát Token tuần tự") as fireant_group:
        extract_metadata = BashOperator(
            task_id='extract_metadata_fireant',
            bash_command=f"{cd_command} python -m pipeline.extractors.metadata_fireant",
        )
        extract_foreign_trading = BashOperator(
            task_id='extract_foreign_trading',
            bash_command=f"{cd_command} python -m pipeline.extractors.foreign_trading",
        )
        extract_bctc = BashOperator(
            task_id='extract_bctc_fireant',
            bash_command=f"{cd_command} python -m pipeline.extractors.bctc_fireant",
        )
        extract_metadata >> extract_foreign_trading >> extract_bctc

    # ─── BƯỚC 3: DỮ LIỆU VĨ MÔ & LÃI SUẤT NGÂN HÀNG ─────────────────────────
    with TaskGroup("macro_rates_group", tooltip="Cào vĩ mô toàn cầu & lãi suất") as macro_group:
        extract_macro = BashOperator(
            task_id='extract_macro_extractor',
            bash_command=f"{cd_command} python -m pipeline.extractors.macro_extractor",
        )
        extract_interest_rates = BashOperator(
            task_id='extract_interest_rates',
            bash_command=f"{cd_command} python -m pipeline.extractors.interest_rates",
        )

    # ─── BƯỚC 4: SỰ KIỆN DOANH NGHIỆP, TÀI LIỆU PDF & TIN TỨC ────────────────
    with TaskGroup("events_news_group", tooltip="Cào sự kiện doanh nghiệp, tài liệu PDF (CDC) & tin tức") as events_news_group:
        extract_corporate_events = BashOperator(
            task_id='extract_corporate_events',
            bash_command=f"{cd_command} python -m pipeline.extractors.corporate_events",
        )
        extract_documents = BashOperator(
            task_id='extract_documents',
            bash_command=f"{cd_command} python -m pipeline.extractors.documents",
        )
        extract_news = BashOperator(
            task_id='extract_news',
            bash_command=f"{cd_command} python -m pipeline.extractors.news",
        )

    # ─── BƯỚC 5: TẦNG STAGING: LÀM SẠCH VÀ CHUẨN HÓA TOÀN BỘ 14 BẢNG ─────────
    run_staging = BashOperator(
        task_id='run_staging_transform',
        bash_command=f"{cd_command} python -m pipeline.staging.run_staging",
    )
    
    # ─── BƯỚC 6: TẦNG LAKEHOUSE: XÂY DỰNG DELTA LAKE & SYNC MINIO S3 ─────────
    build_lakehouse = BashOperator(
        task_id='build_delta_lakehouse',
        bash_command=f"{cd_command} python -m pipeline.lakehouse.build_lakehouse",
    )

    # ─── THIẾT LẬP THỨ TỰ LUỒNG END-TO-END ──────────────────────────────────
    market_group >> fireant_group >> macro_group >> events_news_group >> run_staging >> build_lakehouse
