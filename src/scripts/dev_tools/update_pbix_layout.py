"""
update_pbix_layout.py
======================
Cập nhật file stock_Analytics_Dashboard.pbix với layout mới nhất từ report.json:
- Giải nén cấu trúc PBIX
- Thay thế Report/Layout bằng layout mới (UTF-16 LE)
- Xóa SecurityBindings để Power BI tự động tạo mới chữ ký hợp lệ
- Cập nhật [Content_Types].xml loại bỏ entry SecurityBindings
- Đóng gói lại thành .pbix hợp lệ
"""

import zipfile
import json
import re
import os
import shutil
import sys

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding='utf-8')

def update_pbix():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pbix_path = os.path.join(base_dir, "serving", "powerbi", "stock_Analytics_Dashboard.pbix")
    backup_path = os.path.join(base_dir, "serving", "powerbi", "stock_Analytics_Dashboard.pbix.original.bak")
    layout_path = os.path.join(base_dir, "serving", "powerbi", "VN30_Analytics_Project", "VN30_Analytics_Project.Report", "report.json")

    print(f"1. Kiểm tra file nguồn: {pbix_path}")
    if not os.path.exists(pbix_path):
        print(f"Lỗi: Không tìm thấy file {pbix_path}")
        return False

    if not os.path.exists(backup_path):
        shutil.copy(pbix_path, backup_path)
        print(f"   -> Đã sao lưu bản gốc sang: {backup_path}")

    print(f"2. Đọc layout mới từ: {layout_path}")
    with open(layout_path, "r", encoding="utf-8") as f:
        layout_obj = json.load(f)

    # Encode sang UTF-16LE đúng chuẩn Power BI Layout
    layout_bytes = json.dumps(layout_obj, ensure_ascii=False).encode('utf-16-le')
    print(f"   -> Layout mới gồm {len(layout_obj.get('sections', []))} trang, kích thước: {len(layout_bytes):,} bytes")

    temp_pbix = pbix_path + ".tmp"
    print("3. Đang đóng gói lại .pbix...")
    with zipfile.ZipFile(pbix_path, 'r') as zin, zipfile.ZipFile(temp_pbix, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            fname = item.filename
            if fname == 'SecurityBindings':
                # Bỏ qua SecurityBindings để Power BI tự cấp mới
                print("   -> Đã loại bỏ SecurityBindings cũ")
                continue
            elif fname == 'Report/Layout':
                print("   -> Đã cập nhật Report/Layout mới")
                zout.writestr('Report/Layout', layout_bytes)
            elif fname == '[Content_Types].xml':
                xml_str = zin.read(fname).decode('utf-8', errors='ignore')
                # Xóa dòng Override của SecurityBindings
                xml_clean = re.sub(r'<Override\s+PartName="/SecurityBindings"[^>]*/>', '', xml_str)
                print("   -> Đã làm sạch [Content_Types].xml")
                zout.writestr('[Content_Types].xml', xml_clean.encode('utf-8'))
            else:
                zout.writestr(item, zin.read(fname))

    if os.path.exists(pbix_path):
        os.remove(pbix_path)
    shutil.move(temp_pbix, pbix_path)
    print(f"\n✅ ĐÃ CẬP NHẬT THÀNH CÔNG: {pbix_path}")
    return True

if __name__ == "__main__":
    update_pbix()
