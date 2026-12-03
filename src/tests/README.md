# Bộ Kiểm Thử Chất Lượng Kho Dữ Liệu (Data Quality Test Suite)

Thư mục này chứa bộ kiểm thử tự động bằng **Pytest** nhằm đảm bảo chất lượng, tính toàn vẹn và độ tin cậy của toàn bộ hệ thống Data Warehouse.

---

## 📋 Danh sách các bài kiểm thử

### 1. `test_schema.py` (Kiểm thử Schema & DDL)
* Chạy tự động toàn bộ các file SQL DDL trong thư mục `sql/` trên môi trường DuckDB In-Memory.
* Đảm bảo cú pháp SQL luôn hợp lệ, không bị lỗi gõ phím hoặc xung đột khóa chính/khóa ngoại.
* Kiểm tra sự tồn tại của các bảng trọng yếu: `fact_stock_price`, `fact_financial_reports`, `fact_news`, `dim_company`.

### 2. `test_staging_quality.py` (Kiểm thử Chất lượng Dữ liệu Staging & Mart)
* **Giá cổ phiếu**: Đảm bảo 100% nến giá hợp lệ toán học ($High \ge Low$, $High \ge Open/Close$, $Low \le Open/Close$, $Price > 0$).
* **Hồ sơ doanh nghiệp**: Đảm bảo toàn bộ 729+ công ty có đầy đủ tên, sàn giao dịch hợp lệ (HOSE, HNX, UPCOM) và phân rổ chỉ số chuẩn xác (30 mã VN30, 30 mã HNX30).
* **Tài liệu & Báo cáo PDF**: Đảm bảo phân loại chuẩn 100% danh mục (`doc_type`, `category`, `info_type`, `fiscal_year`).
* **Tin tức & Khử nhiễu**: Đảm bảo đường dẫn relative path chuẩn và khử nhiễu triệt để mã cổ phiếu (CEO, GAS, OIL, POM...).
* **Dữ liệu vĩ mô**: Đảm bảo dữ liệu vĩ mô thế giới và Việt Nam đầy đủ chuỗi thời gian.

---

## 🚀 Hướng dẫn chạy kiểm thử

Chạy toàn bộ test suite từ thư mục gốc của dự án:

```bash
pytest tests/
```

Hoặc chạy chi tiết từng file:
```bash
pytest tests/test_staging_quality.py -v
```
