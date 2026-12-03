# Vietnam Stock Data Lakehouse (`stock-dwh`)

Hệ thống **Data Lakehouse** phân tích toàn diện thị trường chứng khoán Việt Nam (VN30, HNX30, VN-INDEX, HNX-INDEX, UPCOM) được thiết kế theo chuẩn kiến trúc **Medallion Architecture (Bronze - Silver - Gold)** kết hợp **Delta Lake Table Format (ACID & Time Travel)** và động cơ tính toán OLAP tốc độ cao **DuckDB**.

---

## 🏛️ Kiến Trúc Hệ Thống (Lakehouse Architecture)

```mermaid
flowchart LR
    classDef srcStyle fill:#f8fafc,stroke:#64748b,stroke-width:1.5px,color:#0f172a
    classDef bronzeStyle fill:#fff7ed,stroke:#ea580c,stroke-width:2px,color:#7c2d12
    classDef silverStyle fill:#eff6ff,stroke:#3b82f6,stroke-width:2px,color:#1e3a8a
    classDef goldStyle fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#14532d
    classDef engineStyle fill:#fdf4ff,stroke:#a855f7,stroke-width:2px,color:#581c87
    classDef serveStyle fill:#fff1f2,stroke:#f43f5e,stroke-width:2px,color:#881337

    subgraph INGEST["1. NGUỒN DỮ LIỆU"]
        A1["APIs: FireAnt, vnstock\nyFinance, World Bank"]:::srcStyle
        A2["Web/RSS: CafeF\nVnExpress, Vietstock"]:::srcStyle
    end

    subgraph STORAGE["2. DATA LAKEHOUSE STORAGE (Single Source of Truth)"]
        direction TB
        B1["BRONZE LAYER\nRaw Ingestion Datasets\nParquet, JSON, HTML, PDF"]:::bronzeStyle
        B2["SILVER LAYER (15 Delta Tables)\nCleaned & Normalized\nACID Commit Log, Schema Evolution"]:::silverStyle
        B3["GOLD LAYER (20 Delta Tables)\nStar Schema Dimensional Marts\nFacts & Dimensions, Optimized Parquet"]:::goldStyle
    end

    subgraph COMPUTE["3. COMPUTE & CATALOG ENGINE"]
        C1["DuckDB In-Memory OLAP Engine\n• Native delta_scan() & Views\n• Zero File Locking\n• Concurrent Multi-Reader Querying"]:::engineStyle
    end

    subgraph SERVE["4. SERVING & ANALYTICS"]
        D1["Next.js 16 Web Dashboard\nBCTC, Nến giá, Phân tích kỹ thuật\nTra cứu toàn văn tin tức"]:::serveStyle
        D2["Power BI Reporting\n5 Sheets, 25 DAX Measures\nStar Schema Data Marts"]:::serveStyle
        D3["PostgreSQL (Optional)\nLegacy Replica / Serving Mirror"]:::serveStyle
    end

    INGEST --> B1
    B1 -->|DuckDB Transform| B2
    B2 -->|Star Modeling| B3
    B3 <-->|Direct Delta Scan| C1
    C1 --> D1
    C1 --> D2
    B3 -.->|Sync| D3
```

---

## 📁 Cấu Trúc Thư Mục Dự Án (Project Structure)

```
stock-dwh/
│
├── 📁 config/                       ← [CONFIG LAYER] Cấu hình hệ thống & nguồn thu thập
│   ├── settings.yaml                ← Đường dẫn kho dữ liệu, cấu hình retry/delay
│   ├── sources.yaml                 ← Danh mục endpoint API, Sitemap, RSS nguồn
│   ├── vn30_tickers.csv             ← Danh sách mã cổ phiếu rổ chỉ số VN30
│   └── README.md                    ← Hướng dẫn cấu hình nguồn dữ liệu
│
├── 📁 data/                         ← [STORAGE LAYER] Kho dữ liệu Data Lakehouse
│   ├── 📁 lakehouse/                ← DATA LAKEHOUSE (Single Source of Truth)
│   │   ├── 📁 bronze/               ← Bronze Layer: Dữ liệu thô nguyên bản theo 9 domains
│   │   ├── 📁 silver/               ← Silver Layer: 15 bảng Delta Lake (ACID _delta_log)
│   │   └── 📁 gold/                 ← Gold Layer: 20 bảng Star Schema Delta Lake (ACID _delta_log)
│   ├── 📁 raw/                      ← Dữ liệu thô phân vùng đĩa (JSON, HTML, CSV, PDF)
│   └── 📁 warehouse/                ← DuckDB Warehouse file (vn30.duckdb)
│
├── 📁 pipeline/                     ← [DATA PIPELINE ENGINE] Mã nguồn ETL/ELT & Lakehouse
│   ├── 📁 lakehouse/                ← Quản trị Delta Lakehouse & DuckDB Catalog
│   │   ├── build_lakehouse.py       ← Builder chuyển đổi Medallion: Bronze -> Silver -> Gold
│   │   ├── catalog.py               ← Trình quản lý Catalog & View tự động trong DuckDB
│   │   ├── delta_ops.py             ← Thao tác Delta: write_delta, read_delta, time travel
│   │   └── config.py                ← Cấu hình đường dẫn Lakehouse & MinIO/S3
│   ├── 📁 extractors/               ← Cào dữ liệu từ 12 nguồn (giá, BCTC, vĩ mô, tin tức...)
│   ├── 📁 staging/                  ← Làm sạch dữ liệu, khử nhiễu & tiền xử lý 15 bảng
│   ├── 📁 warehouse/                ← Nạp dimensions & đồng bộ PostgreSQL
│   └── 📁 utils/                    ← db.py (kết nối DuckDB/Lakehouse/PostgreSQL) & storage.py
│
├── 📁 airflow/                      ← [ORCHESTRATION] Lập lịch tự động với Apache Airflow
│   └── 📁 dags/
│       └── vn30_pipeline_dag.py     ← DAG 12 bước: Ingest -> Staging -> Build Lakehouse -> Sync
│
├── 📁 serving/                      ← [SERVING LAYER] Giao diện ứng dụng người dùng
│   ├── 📁 dashboard/                ← Next.js 16 Web Dashboard & News Search Engine
│   │   ├── fetch_data.py            ← Backend API: Truy vấn Delta Lake Gold in-memory
│   │   ├── fetch_news.py            ← Backend Search: Tra cứu 178k tin tức từ Delta Lake
│   │   ├── src/                     ← Mã nguồn giao diện Next.js & Tailwind CSS
│   │   └── package.json
│   ├── 📁 powerbi/                  ← Mô hình báo cáo chuyên sâu Power BI
│   │   ├── stock_Analytics_Dashboard.pbix
│   │   ├── data/                    ← Các bảng CSV Star Schema xuất từ Gold layer
│   │   ├── DAX_Measures.dax         ← 25 công thức DAX tính toán tài chính & định giá
│   │   └── PowerQuery_ETL.m         ← Kịch bản xử lý dữ liệu Power Query M
│   └── lakehouse_catalog.html       ← Giao diện Web tra cứu Data Catalog trực quan
│
├── 📁 sql/                          ← [SCHEMA & DDL] Định nghĩa cấu trúc bảng
│   ├── 01_schemas.sql               ← Khởi tạo 4 schema (meta, raw, staging, mart)
│   ├── 02_dimensions.sql            ← Bảng chiều (dim_company, dim_date, dim_source...)
│   ├── 03_facts.sql                 ← Bảng sự kiện (fact_stock_price, fact_financial_reports...)
│   ├── postgres_ddl.sql             ← DDL cho kho dữ liệu PostgreSQL
│   └── postgres_schema.sql          ← Index & cấu trúc tối ưu truy vấn PostgreSQL
│
├── 📁 scripts/                      ← [MANAGEMENT SCRIPTS] Kịch bản tiện ích & quản trị
│   ├── verify_lakehouse.py          ← Kiểm thử tính toàn vẹn 35 bảng Delta Lake
│   ├── show_lakehouse_catalog.py    ← Hiển thị chi tiết bảng, dòng, cột, schema & tạo HTML catalog
│   ├── export_powerbi_tables.py     ← Xuất bảng từ Gold Lakehouse sang CSV cho Power BI
│   ├── export_pbip.py               ← Xuất định dạng Power BI Project (.pbip)
│   └── migrate_to_postgres.py       ← Đồng bộ dữ liệu sang PostgreSQL
│
├── 📁 tests/                        ← [DATA QUALITY] Bộ kiểm thử tự động với Pytest
│   ├── test_schema.py               ← Kiểm tra tính hợp lệ DDL SQL
│   └── test_staging_quality.py      ← Kiểm thử chất lượng dữ liệu nến giá, công ty
│
├── docker-compose.yaml              ← Cụm container Docker (Airflow Webserver, Scheduler, Postgres)
└── requirements.txt                 ← Danh sách thư viện Python (duckdb, deltalake, boto3...)
```

---

## 📊 Thống Kê Quy Mô Dữ Liệu Lakehouse Hiện Tại

Hệ thống đã chuẩn hóa và lưu trữ hoàn chỉnh trong Delta Lake format:

| Layer | Số bảng | Bảng tiêu biểu | Số bản ghi (Rows) | Định dạng |
|:---|:---:|:---|:---:|:---:|
| **Gold** | 20 bảng | `fact_stock_price` | **2.538.344** nến giá | Delta Lake Parquet |
| **Gold** | 20 bảng | `fact_financial_reports` | **6.637.736** chỉ số BCTC | Delta Lake Parquet |
| **Gold** | 20 bảng | `fact_foreign_trading` | **1.904.601** phiên ngoại | Delta Lake Parquet |
| **Gold** | 20 bảng | `fact_news` | **178.708** bài tin tức | Delta Lake Parquet |
| **Gold** | 20 bảng | `fact_documents` | **223.489** tài liệu PDF | Delta Lake Parquet |
| **Gold** | 20 bảng | `dim_company` | **1.123** mã cổ phiếu | Delta Lake Parquet |
| **Silver**| 15 bảng | Toàn bộ 15 staging tables | Tương ứng | Delta Lake Parquet |

---

## 🚀 Hướng Dẫn Vận Hành Nhanh

### 1. Kiểm tra tính toàn vẹn Data Lakehouse
```bash
# Kiểm tra nhanh 35 bảng Delta Lake
python scripts/verify_lakehouse.py

# Xuất Data Catalog chi tiết và sinh file lakehouse_catalog.html
python scripts/show_lakehouse_catalog.py
```

### 2. Khởi động Web Dashboard & Tra cứu Tin tức
Web Dashboard kết nối trực tiếp đến **Gold Delta Lake tables** thông qua in-memory DuckDB engine, **hoàn toàn không bị lock file** và không phụ thuộc PostgreSQL:
```bash
cd serving/dashboard
npm run dev
```
- **Trang Dashboard Phân Tích**: `http://localhost:3000`
- **Trang Tra Cứu Toàn Văn Tin Tức**: `http://localhost:3000/news`

### 3. Cập nhật dữ liệu & Xây dựng Lakehouse End-to-End
```bash
# 1. Thu thập dữ liệu thô (hoặc qua Airflow)
python -m pipeline.staging.load_raw_to_db

# 2. Làm sạch tầng Staging
python -m pipeline.staging.run_staging

# 3. Chuyển đổi sang chuẩn Medallion Delta Lake (Bronze -> Silver -> Gold)
python -m pipeline.lakehouse.build_lakehouse
```

### 4. Vận hành với Apache Airflow & PostgreSQL (Tùy chọn)
```bash
docker compose up -d
```
Truy cập giao diện Airflow: `http://localhost:8080` (admin/admin) để kích hoạt DAG `vn30_data_pipeline`.
