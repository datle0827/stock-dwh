# Cấu Hình Hệ Thống (System Configuration)

Thư mục này quản lý toàn bộ các thông số cấu hình hoạt động của pipeline, nguồn dữ liệu và danh mục chứng khoán.

---

## 📁 Danh sách tệp tin

* **`settings.yaml`**: Cấu hình đường dẫn lưu trữ (`paths.raw`, `paths.warehouse`), vũ trụ cổ phiếu (`universe`), ngày bắt đầu lịch sử (`start_date`), và các tham số scraping an toàn (delay, số lần thử lại, timeout).
* **`sources.yaml`**: Danh mục và URL API / Sitemap / RSS của các nguồn thu thập dữ liệu (FireAnt, Vietstock, CafeF, VnExpress, VNDirect, World Bank, Vietcombank...).
* **`vn30_tickers.csv`**: Danh sách chi tiết các mã cổ phiếu trong rổ chỉ số VN30 cùng trọng số, sàn niêm yết và ngành ICB tương ứng.
