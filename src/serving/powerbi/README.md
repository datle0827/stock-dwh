# 📊 Hướng Dẫn Sử Dụng Báo Cáo Power BI - Toàn Thị Trường & VN30 Analytics

Bộ giải pháp Power BI đã được nâng cấp toàn diện cho **toàn bộ 1.122 mã cổ phiếu đã cào từ ngày IPO đến hiện tại** từ kho dữ liệu (`vn30.duckdb`), tập trung **100% vào các loại dữ liệu định lượng có cấu trúc (Structured Data)**, loại bỏ hoàn toàn dữ liệu văn bản/phi cấu trúc (tin tức, PDF).

Báo cáo bao gồm 5 Sheets phân tích chuyên sâu, mô hình dữ liệu hình sao (Star Schema), bộ công thức DAX chuẩn mực, dữ liệu VertiPaq nhúng sẵn (không lỗi DBCC) và tích hợp các bộ lọc linh hoạt cho phép chuyển đổi 1 chạm giữa **Rổ VN30** và **Toàn Thị Trường**.

---

## 📁 Cấu Trúc Thư Mục Power BI

```text
powerbi/
├── VN30_Analytics_Dashboard.pbix       # File Power BI chính thức (đã nhúng VertiPaq sạch, 10.34 MB)
├── VN30_Analytics_Project/             # Dự án Power BI Project (.pbip) chuẩn CI/CD và Git
│   ├── VN30_Analytics_Project.pbip     # Pointer project file
│   ├── VN30_Analytics_Project.Report/  # Cấu hình Layout và các Visuals (PBIR / report.json)
│   └── VN30_Analytics_Project.SemanticModel/ # Mô hình dữ liệu TMSL (model.bim)
├── data/                               # 8 bảng dữ liệu Star-Schema sạch 100% (0 NAs)
│   ├── Dim_Company.csv                 # 1,122 doanh nghiệp: Mã, Tên, Ngành ICB, Sàn (HOSE/HNX), Vốn điều lệ, Is_VN30
│   ├── Dim_Date.csv                    # 13,515 ngày (2000 - 2036): Toàn bộ mốc thời gian từ ngày IPO đến tương lai
│   ├── Fact_Stock_Price.csv            # 2,529,500 dòng: Lịch sử giá (OHLCV), KL & Giá trị từ phiên giao dịch đầu tiên năm 2000
│   ├── Fact_Foreign_Trading.csv        # 1,899,107 dòng: Dòng tiền khối ngoại Mua / Bán / Mua ròng từ năm 2015
│   ├── Fact_Financial_Summary.csv      # 40,195 kỳ BCTC Quý: Doanh thu, LNST, Tài sản, Nợ, Vốn CSH, Dòng tiền HĐKD từ IPO
│   ├── Dim_Financial_Indicators.csv    # 705 doanh nghiệp: P/E, P/B, P/S, ROE, ROA, EPS, Biên lãi ròng, Nợ/VCSH
│   ├── Fact_Dividends.csv              # 2,897 dòng: Lịch sử chi trả cổ tức tiền mặt (VNĐ) & cổ tức cổ phiếu (%)
│   └── Fact_Corporate_Events.csv       # 30,616 sự kiện: ĐHCĐ, trả cổ tức, phát hành thêm, niêm yết bổ sung (2017 - 2036)
├── DAX_Measures.dax                    # Danh mục các công thức DAX chuẩn mực
└── PowerQuery_ETL.m                    # Mã nguồn Power Query M kết nối dữ liệu tự động
```

---

## 🚀 Cách Mở Báo Cáo

### Cách 1: Mở trực tiếp file Native `.pbix` (Khuyên dùng)
1. Cài đặt **Microsoft Power BI Desktop** (tải miễn phí từ Microsoft Store hoặc website chính thức của Microsoft).
2. Nhấp đúp chuột vào file:
   👉 `d:\Downloads\stock-dwh\src\serving\powerbi\stock_Analytics_Dashboard.pbix`
3. Power BI Desktop sẽ mở ngay lập tức với **toàn bộ dữ liệu của 729 mã (HOSE & HNX) từ ngày IPO và 5 Sheets báo cáo đã hiển thị đầy đủ**. Dữ liệu được đồng bộ trực tiếp từ tầng Gold Delta Lake.

### Cách 2: Tải lại dữ liệu mới nhất từ tầng Gold (Data Refresh)
1. Toàn bộ 19 bảng Star Schema đã được tự động kết xuất từ tầng Gold sang thư mục:
   👉 `d:\Downloads\stock-dwh\src\serving\powerbi\data\`
2. Trong Power BI Desktop, chỉ cần bấm nút **Refresh** (hoặc `Home -> Refresh`) để cập nhật toàn bộ báo cáo với dữ liệu mới nhất từ tầng Gold.

---

## 📑 Chi Tiết 5 Sheets Báo Cáo Trực Quan Hóa

### Sheet 1: 📊 Tổng Quan Thị Trường & VN30 (Market & VN30 Overview)
- **Mục tiêu**: Nắm bắt nhanh quy mô, tình hình giao dịch và thanh khoản toàn thị trường cũng như rổ VN30.
- **KPI Cards**:
  - `Tổng Giá Trị GD (Tỷ VNĐ)`: Tổng thanh khoản thị trường.
  - `Tổng Khối Lượng GD (Triệu CP)`: Tổng số lượng cổ phiếu giao dịch.
  - `Giá Đóng Cửa Trung Bình (Nghìn VNĐ)`: Mức định giá trung bình.
  - `Tổng Vốn Điều Lệ (Tỷ VNĐ)`: Quy mô vốn các doanh nghiệp niêm yết.
  - `Số Mã Cổ Phiếu`: 1.122 mã (tự động cập nhật thành 30 mã khi chọn lọc VN30).
- **Bộ lọc đa chiều (Slicers)**:
  - **Slicer `Is_VN30`**: Bấm 1 chạm để chọn `VN30` hoặc `Ngoài VN30` hoặc `Tất cả`.
  - **Slicer `Exchange`**: Lọc theo sàn `HOSE` hoặc `HNX`.
  - **Slicer `Industry`**: Lọc theo 19 nhóm ngành ICB (Ngân hàng, Bất động sản, Thép, Bán lẻ, Công nghệ...).
  - **Slicer `Ticker`**: Chọn hoặc tìm kiếm nhanh bất kỳ mã nào trong 1.122 mã.
- **Biểu đồ**:
  - *Donut Chart*: Tỷ trọng thanh khoản theo từng Nhóm Ngành.
  - *Clustered Bar Chart*: Xếp hạng Top cổ phiếu có giá trị giao dịch cao nhất thị trường.
  - *Table*: Bảng tổng hợp chi tiết từng mã cổ phiếu (Mã, Tên, Sàn, Rổ VN30, Ngành, Giá đóng cửa TB, Khối lượng, P/E, ROE).

---

### Sheet 2: 📈 Biến Động Giá & Volume (Price Action & Volume Dynamics)
- **Mục tiêu**: Phân tích kỹ thuật chuyên sâu về xu hướng biến động giá và khối lượng giao dịch từ thời điểm IPO.
- **KPI Cards**: Giá đóng cửa cao nhất, thấp nhất, biên độ biến động trung bình (%) và khối lượng giao dịch bình quân phiên.
- **Bộ lọc (Slicers)**: Slicer Rổ VN30, Slicer Mã cổ phiếu và Slicer Năm giao dịch (**2000 - 2026**).
- **Biểu đồ**:
  - *Line Chart*: Xu hướng biến động giá đóng cửa theo các mốc thời gian (Tháng/Năm).
  - *Clustered Column Chart*: Khối lượng giao dịch qua từng giai đoạn thị trường.
  - *Clustered Bar Chart*: Cơ cấu phân bổ giá trị giao dịch theo từng cổ phiếu.

---

### Sheet 3: 🌐 Dòng Tiền Khối Ngoại (Foreign Trading Flows)
- **Mục tiêu**: Theo dõi hành vi mua/bán của nhà đầu tư nước ngoài trên hơn 1.000 mã cổ phiếu từ năm 2015 đến nay.
- **KPI Cards**: Tổng GT mua ngoại, Tổng GT bán ngoại, Tổng GT mua ròng và Khối lượng mua ròng (Triệu CP).
- **Bộ lọc (Slicers)**: Slicer Rổ VN30, Slicer Mã cổ phiếu và Slicer Năm giao dịch (2015 - 2026).
- **Biểu đồ**:
  - *Clustered Bar Chart (Top Buy)*: Top cổ phiếu được khối ngoại gom ròng nhiều nhất.
  - *Clustered Bar Chart (Top Sell)*: Top cổ phiếu bị khối ngoại xả ròng nhiều nhất.
  - *Area Chart*: Diễn biến giá trị mua/bán ròng theo dòng thời gian (Tháng/Năm).
  - *Table*: Thống kê chi tiết Giá trị mua - Giá trị bán - Mua ròng của từng mã.

---

### Sheet 4: 📑 Sức Khỏe Tài Chính & Định Giá (Fundamentals & Valuation Ratios)
- **Mục tiêu**: Đánh giá sức khỏe tài chính, kết quả kinh doanh và mặt bằng định giá của hơn 700 doanh nghiệp qua hơn 40.000 kỳ báo cáo từ ngày IPO đến nay.
- **KPI Cards**: Tổng Doanh thu thuần, Tổng Lợi nhuận sau thuế, P/E trung bình, P/B trung bình, ROE trung bình (%).
- **Bộ lọc (Slicers)**: Slicer Rổ VN30, Slicer Nhóm ngành và Slicer Năm báo cáo.
- **Biểu đồ**:
  - *Clustered Column Chart (Multi-Y)*: Tăng trưởng Doanh thu thuần và Lợi nhuận sau thuế qua các năm.
  - *Clustered Bar Chart*: Bảng xếp hạng các doanh nghiệp có LNST cao nhất thị trường.
  - *Donut Chart*: Cơ cấu tổng tài sản theo các nhóm ngành kinh doanh.
  - *Table*: Bảng tra cứu định giá và hiệu quả sinh lời (P/E, P/B, ROE, ROA, Biên lãi ròng, Tỷ lệ Nợ/VCSH).

---

### Sheet 5: 🎁 Cổ Tức & Sự Kiện (Corporate Actions & Dividends)
- **Mục tiêu**: Phân tích chính sách chia cổ tức và theo dõi hơn 30.000 sự kiện doanh nghiệp.
- **KPI Cards**: Tổng cổ tức tiền mặt chi trả, Cổ tức tiền mặt bình quân (VNĐ/CP), Tổng số sự kiện, Số lượng mã trả cổ tức.
- **Bộ lọc (Slicers)**: Slicer Rổ VN30, Slicer Mã cổ phiếu và Slicer Loại sự kiện (ĐHCĐ, Cổ tức bằng tiền, Cổ tức cổ phiếu, GD bổ sung...).
- **Biểu đồ**:
  - *Clustered Bar Chart*: Top doanh nghiệp chi trả cổ tức tiền mặt cao nhất thị trường.
  - *Clustered Column Chart*: Lịch sử chi trả cổ tức bình quân qua các năm.
  - *Table*: Bảng tra cứu chi tiết sự kiện doanh nghiệp (Ngày sự kiện, Loại sự kiện, Mô tả chi tiết, Nguồn công bố).

---

## 🔄 Cách Cập Nhật Dữ Liệu Mới (Refresh Data)

Khi bạn tiếp tục cào hoặc nạp thêm dữ liệu mới vào kho `data/warehouse/vn30.duckdb`:
1. Chạy lệnh xuất bản lại các bảng dữ liệu Star Schema:
   ```bash
   python scripts/export_powerbi_tables.py
   ```
2. Cập nhật lại file PBIX nhúng VertiPaq và PBIP:
   ```bash
   python scripts/build_vn30_powerbi.py
   python scripts/export_pbip.py
   ```
   *Hoặc trong Power BI Desktop, bạn chỉ cần bấm nút **Refresh** trên thanh công cụ Home, Power BI sẽ tự động nạp toàn bộ lịch sử từ file CSV mới nhất!*
