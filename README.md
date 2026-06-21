# DS Tool - Hướng dẫn cài đặt và sử dụng

## 1. Yêu cầu

* Windows 10 hoặc Windows 11
* Microsoft Edge đã cài đặt
* Python 3.12 trở lên
* Kết nối Internet (chỉ cần khi cài đặt lần đầu)

---

## 2. Cấu trúc thư mục

```text
ds_tool
│
├── app.py
├── data.xlsx
├── msedgedriver.exe
├── requirements.txt
└── edge_profile
```

Trong đó:

* `app.py`: Chương trình chính
* `data.xlsx`: File dữ liệu cần nhập
* `msedgedriver.exe`: Edge WebDriver
* `edge_profile`: Profile Edge dùng riêng cho tool

---

## 3. Cài đặt Python

Tải và cài Python:

https://www.python.org/downloads/

Khi cài đặt nhớ tích chọn:

```text
Add Python to PATH
```

Kiểm tra:

```bash
py --version
```

---

## 4. Cài đặt thư viện

Mở Command Prompt hoặc PowerShell trong thư mục tool:

```bash
pip install -r requirements.txt
```

Hoặc cài thủ công:

```bash
pip install pandas selenium openpyxl
```

---

## 5. Đăng nhập lần đầu

Chạy chương trình:

```bash
py app.py
```

Tool sẽ mở Microsoft Edge.

Đăng nhập tài khoản Teko.

Sau khi đăng nhập thành công:

1. Đóng Edge.
2. Thư mục `edge_profile` sẽ lưu lại phiên đăng nhập.

Những lần sau sẽ không cần đăng nhập lại.

---

## 6. Chuẩn bị dữ liệu Excel

File Excel phải đặt tên:

```text
data.xlsx
```

Các cột bắt buộc:

| Mã giao dịch | Số Điện Thoại | Tổng tiền | Kênh đặt hàng |
| ------------ | ------------- | --------- | ------------- |

Ví dụ:

| Mã giao dịch | Số Điện Thoại | Tổng tiền | Kênh đặt hàng |
| ------------ | ------------- | --------- | ------------- |
| GD001        | 0901234567    | 150000    | Zalo          |
| GD002        | 0912345678    | 200000    | Điện thoại    |

---

## 7. Chạy chương trình

Mở terminal tại thư mục tool:

```bash
py app.py
```

Chờ website mở.

Mở popup "Nhập dữ liệu" trên website.

Quay lại terminal và nhấn:

```text
ENTER
```

Tool sẽ tự động nhập dữ liệu từ file Excel.

---

## 8. Lỗi thường gặp

### Thiếu pandas

```text
ModuleNotFoundError: No module named 'pandas'
```

Khắc phục:

```bash
pip install pandas
```

---

### Thiếu openpyxl

```text
ImportError: No module named 'openpyxl'
```

Khắc phục:

```bash
pip install openpyxl
```

---

### Không tìm thấy msedgedriver.exe

```text
Unable to obtain driver for MicrosoftEdge
```

Kiểm tra file:

```text
msedgedriver.exe
```

đã nằm cùng thư mục với `app.py`.

---

### Edge đang sử dụng profile khác

Đóng toàn bộ Microsoft Edge rồi chạy lại tool.

---

## 9. Chuyển sang máy khác

Copy toàn bộ thư mục:

```text
ds_tool
```

sang máy mới.

Sau đó:

1. Cài Python.
2. Chạy:

```bash
pip install -r requirements.txt
```

3. Chạy:

```bash
py app.py
```

4. Đăng nhập Teko lần đầu nếu cần.

---

## 10. Liên hệ hỗ trợ

Nếu gặp lỗi:

* Chụp ảnh màn hình lỗi
* Hoặc gửi toàn bộ nội dung terminal

để kiểm tra và hỗ trợ xử lý.
