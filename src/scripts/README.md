# Kịch Bản Quản Trị & Vận Hành (Management & Operational Scripts)

Thư mục này chứa các kịch bản tiện ích dòng lệnh (CLI scripts) dùng để vận hành Data Lakehouse, đồng bộ MinIO S3, kiểm tra chất lượng dữ liệu và xuất bản báo cáo Power BI.

---

## 📁 Danh sách kịch bản

### 1. Vận hành Data Lakehouse & MinIO S3
* **`sync_lakehouse_to_minio.py`**: Đồng bộ toàn bộ Delta Lake (`data/lakehouse/`) lên MinIO S3 Bucket (`stock-lakehouse`) bằng ThreadPool đa luồng cực nhanh.
* **`verify_lakehouse.py`**: Kiểm tra toàn diện cấu trúc Delta Lake trên đĩa và xác thực truy vấn bằng DuckDB In-Memory Engine.
* **`show_lakehouse_catalog.py`**: Hiển thị bảng mục lục chi tiết kích thước file, số phiên bản và đường dẫn của tất cả Delta Tables.
* **`view_table.py`**: CLI truy vấn nhanh bất kỳ bảng Silver/Gold nào trực tiếp từ terminal.
* **`e2e_check.py`**: Bộ kiểm thử End-to-End toàn diện tính toàn vẹn tham chiếu, ràng buộc khóa chính, tương thích Power BI và cú pháp DAG Airflow.

### 2. Xuất bản Power BI
* **`export_powerbi_tables.py`**: Xuất các bảng chiều và bảng sự kiện từ Lakehouse ra thư mục `serving/powerbi/data/` dưới dạng CSV chuẩn hóa.
* **`build_vn30_powerbi.py`**: Kịch bản tự động khởi tạo và cập nhật file báo cáo Power BI (`VN30_Analytics_Dashboard.pbix`).
* **`export_pbip.py`**: Xuất cấu trúc báo cáo định dạng Power BI Project (`.pbip`) để quản lý phiên bản với Git.

### 3. Công cụ phát triển & Chẩn đoán (`dev_tools/`)
* Thư mục con `dev_tools/` lưu trữ các kịch bản kiểm tra mô hình BIM, kiểm tra layout trực quan, tối ưu slicer và các tác vụ thử nghiệm/debug khi tinh chỉnh Power BI.
