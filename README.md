# Vietnam Stock Data Lakehouse & Quantitative Analytics (`stock-dwh`)

Hệ thống **Data Lakehouse** kết hợp **Nền tảng Phân tích Định lượng (Quant Research Lab)** cho thị trường chứng khoán Việt Nam (HOSE, HNX, VN30, HNX30, VN-INDEX, HNX-INDEX, UPCOM), được thiết kế theo chuẩn kiến trúc **Medallion Architecture (Bronze - Silver - Gold)** trên định dạng **Delta Lake (ACID & Time Travel)**, đồng bộ **MinIO S3** và động cơ tính toán OLAP **DuckDB In-Memory (Zero File Locking)**.

---

## Kiến Trúc Hệ Thống (Lakehouse Architecture)

```mermaid
flowchart LR
    classDef srcStyle fill:#f8fafc,stroke:#64748b,stroke-width:1.5px,color:#0f172a
    classDef bronzeStyle fill:#fff7ed,stroke:#ea580c,stroke-width:2px,color:#7c2d12
    classDef silverStyle fill:#eff6ff,stroke:#3b82f6,stroke-width:2px,color:#1e3a8a
    classDef goldStyle fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#14532d
    classDef engineStyle fill:#fdf4ff,stroke:#a855f7,stroke-width:2px,color:#581c87
    classDef serveStyle fill:#fff1f2,stroke:#f43f5e,stroke-width:2px,color:#881337

    subgraph INGEST["1. NGUỒN DỮ LIỆU & ĐIỀU PHỐI"]
        A1["APIs: FireAnt, VNDirect, yFinance\nWorld Bank, Vietcombank"]:::srcStyle
        A2["Web/RSS: CafeF, VnExpress\nVietstock, SBV (Airflow 18:00)"]:::srcStyle
    end

    subgraph STORAGE["2. DATA LAKEHOUSE STORAGE (Delta Lake + MinIO S3)"]
        direction TB
        B1["BRONZE LAYER (10 Domains)\nRaw Ingestion Datasets\nCSV, JSON, HTML, PDF"]:::bronzeStyle
        B2["SILVER LAYER (14 Delta Tables)\nCleaned & Normalized\nACID Commit Log & DQ Rules"]:::silverStyle
        B3["GOLD LAYER (18 Delta Tables)\nStar Schema Dimensional Marts\nFacts, Dimensions & Bridge"]:::goldStyle
    end

    subgraph COMPUTE["3. COMPUTE & CATALOG ENGINE"]
        C1["DuckDB In-Memory OLAP Engine\n• Native delta_scan() & Views\n• Zero File Locking\n• Concurrent Multi-Reader Querying"]:::engineStyle
    end

    subgraph SERVE["4. SERVING & ANALYTICS"]
        D1["Next.js 16 Web App\n• Dashboard BCTC & Nến giá (/)\n• Tin tức & PDF Impact (/news)\n• Quant Research Lab (/quant)"]:::serveStyle
        D2["Power BI Reporting\nStar Schema Data Marts\n35+ DAX Measures & Power Query M"]:::serveStyle
        D3["MinIO S3 Mirror\n1:1 Object Storage Sync"]:::serveStyle
    end

    INGEST --> B1
    B1 -->|DuckDB Transform| B2
    B2 -->|Star Modeling| B3
    B3 <-->|Direct Delta Scan| C1
    C1 --> D1
    B3 -->|Export CSV| D2
    B3 -.->|boto3 Sync| D3
```

---

## Cấu Trúc Thư Mục Dự Án (Project Structure)

```text
stock-dwh/
│
├── data/                              ← [STORAGE LAYER] Khung thư mục dữ liệu (dữ liệu thực chạy local)
│   ├── raw/                           ← Dữ liệu thô phân vùng đĩa (JSON, HTML, CSV, PDF)
│   ├── staging/                       ← Vùng đệm staging
│   └── warehouse/                     ← DuckDB Warehouse file (vn30.duckdb, local)
│
├── src/                               ← [SOURCE CODE] Toàn bộ mã nguồn hệ thống
│   ├── config/                        ← Cấu hình nguồn, checkpoint & rổ mã chứng khoán
│   │   ├── settings.yaml              ← Đường dẫn kho dữ liệu, cấu hình delay/retry
│   │   ├── sources.yaml               ← Danh mục API, Sitemap, RSS nguồn
│   │   ├── vn30_tickers.csv           ← Danh sách mã cổ phiếu đại diện HOSE & HNX
│   │   └── README.md
│   │
│   ├── pipeline/                      ← [DATA PIPELINE ENGINE] ETL/ELT & Lakehouse
│   │   ├── extractors/                ← 10 module thu thập (giá, BCTC, khối ngoại, sự kiện, PDF, vĩ mô, tin tức...)
│   │   ├── staging/                   ← Làm sạch, chuẩn hóa & khử nhiễu 14 bảng Staging
│   │   ├── lakehouse/                 ← Quản trị Delta Lakehouse & DuckDB Catalog
│   │   │   ├── build_lakehouse.py     ← Builder Medallion: Bronze -> Silver -> Gold
│   │   │   ├── catalog.py             ← Đăng ký tự động Delta Views trong DuckDB In-Memory
│   │   │   ├── delta_ops.py           ← write_delta, read_delta, time travel, compact
│   │   │   └── config.py              ← Đường dẫn Lakehouse & MinIO/S3
│   │   └── utils/                     ← db.py, fireant.py (Playwright auto-token), storage.py
│   │
│   ├── airflow/                       ← [ORCHESTRATION] Lập lịch tự động với Apache Airflow
│   │   └── dags/
│   │       └── vn30_pipeline_dag.py   ← DAG chạy 18:00 hằng ngày: Extract -> Staging -> Lakehouse
│   │
│   ├── serving/                       ← [SERVING LAYER] Ứng dụng Web & BI
│   │   ├── dashboard/                 ← Next.js 16 Web App & Python Analytics Backend
│   │   │   ├── fetch_data.py          ← Backend API: Truy vấn Gold Delta Lake cho Dashboard
│   │   │   ├── fetch_news.py          ← Backend Search: Tra cứu tin tức, PDF & Impact Window
│   │   │   ├── quant_engine.py        ← Quant Engine: 5 mô hình, Welch t-test, Macro Shock
│   │   │   └── src/app/               ← Giao diện Next.js (/, /news, /quant)
│   │   ├── powerbi/                   ← Báo cáo Power BI Star Schema
│   │   │   ├── stock_Analytics_Dashboard.pbix
│   │   │   ├── DAX_Measures.dax       ← Bộ công thức DAX tài chính, dòng tiền & định giá
│   │   │   └── PowerQuery_ETL.m       ← Kịch bản nạp dữ liệu Power Query M
│   │   └── lakehouse_catalog.html     ← Giao diện HTML tra cứu Data Catalog trực quan
│   │
│   ├── sql/                           ← [SCHEMA & DDL] Định nghĩa bảng
│   │   ├── 01_schemas.sql             ← Khởi tạo schema (meta, raw, staging, mart)
│   │   ├── 02_dimensions.sql          ← Bảng chiều (dim_company, dim_date, dim_source...)
│   │   └── 03_facts.sql               ← Bảng sự kiện & bridge
│   │
│   ├── scripts/                       ← Kịch bản quản trị, đồng bộ & xuất dữ liệu
│   │   ├── verify_lakehouse.py        ← Kiểm tra tính toàn vẹn Delta Lake
│   │   ├── show_lakehouse_catalog.py  ← Thống kê bảng/cột & sinh lakehouse_catalog.html
│   │   ├── sync_lakehouse_to_minio.py ← Đồng bộ Bronze/Silver/Gold lên MinIO S3
│   │   ├── export_powerbi_tables.py   ← Xuất dữ liệu từ Gold sang CSV cho Power BI
│   │   ├── export_pbip.py             ← Xuất định dạng Power BI Project (.pbip)
│   │   └── e2e_check.py               ← Kiểm tra ràng buộc FK, PK & DAG syntax
│   │
│   ├── .env.example                   ← Mẫu biến môi trường (sao chép thành src/.env)
│   ├── docker-compose.yaml            ← Cụm Docker (Airflow Webserver, Scheduler, Postgres, MinIO)
│   └── requirements.txt               ← Danh sách thư viện Python
│
├── .gitattributes                     ← Chuẩn hóa line-ending & Git LFS cho file .pbix
└── .gitignore                         ← Loại trừ data/, secret (.env, token), cache & log
```

---

## Thống Kê Quy Mô Dữ Liệu Lakehouse

Hệ thống chuẩn hóa và lưu trữ hoàn chỉnh theo định dạng Delta Lake:

| Layer | Số bảng | Bảng tiêu biểu | Số bản ghi (Rows) | Định dạng |
|:---|:---:|:---|---:|:---:|
| **Gold** | 18 bảng | `fact_financial_reports` | **7.504.095** dòng chỉ tiêu BCTC | Delta Lake Parquet |
| **Gold** | 18 bảng | `fact_stock_price` | **2.569.804** nến giá (từ năm 2000) | Delta Lake Parquet |
| **Gold** | 18 bảng | `fact_foreign_trading` | **1.933.636** phiên giao dịch khối ngoại | Delta Lake Parquet |
| **Gold** | 18 bảng | `fact_documents` | **225.908** tài liệu công bố (PDF) | Delta Lake Parquet |
| **Gold** | 18 bảng | `fact_news` | **183.792** bài báo tài chính | Delta Lake Parquet |
| **Gold** | 18 bảng | `dim_company` | **1.122** mã chứng khoán (HOSE & HNX) | Delta Lake Parquet |
| **Silver** | 14 bảng | Toàn bộ 14 bảng staging chuẩn hóa | Tương ứng | Delta Lake Parquet |

---

## Hướng Dẫn Vận Hành Nhanh

### 0. Thiết lập biến môi trường & thư viện
```bash
cp src/.env.example src/.env
# Điền các key cần thiết trong src/.env (VNSTOCK_API_KEY, ...)
pip install -r src/requirements.txt
```

### 1. Kiểm tra tính toàn vẹn Data Lakehouse
```bash
cd src
python scripts/verify_lakehouse.py
python scripts/show_lakehouse_catalog.py
```

### 2. Khởi động Web Dashboard, Tin tức & Quant Research Lab
Web App kết nối trực tiếp đến **Gold Delta Lake tables** thông qua DuckDB in-memory engine, **không bị lock file**:
```bash
cd src/serving/dashboard
npm install
npm run dev
```
- **Dashboard Phân tích Doanh nghiệp & Vĩ mô**: `http://localhost:3000`
- **Tra cứu Toàn văn Tin tức & Tài liệu PDF**: `http://localhost:3000/news`
- **Phòng thí nghiệm Định lượng (Quant Research Lab)**: `http://localhost:3000/quant`

### 3. Cập nhật dữ liệu & Xây dựng Lakehouse End-to-End
```bash
cd src
python -m pipeline.staging.load_raw_to_db
python -m pipeline.staging.run_staging
python -m pipeline.lakehouse.build_lakehouse
```

### 4. Vận hành tự động với Apache Airflow & MinIO S3 (Docker)
```bash
cd src
docker compose up -d
```
Truy cập giao diện Airflow tại `http://localhost:8080` (`admin`/`admin`) để kích hoạt DAG `vn30_data_pipeline`, và MinIO Console tại `http://localhost:9001`.
