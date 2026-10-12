from selenium.webdriver.support.ui import Select
import os
import time
import pandas as pd
from selenium.webdriver.edge.service import Service
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.edge.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException
# =====================================================
# 1. CẤU HÌNH
# =====================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
EXCEL_FILE = os.path.join(BASE_DIR, "data.xlsx")
PROFILE_DIR = os.path.join(BASE_DIR, "edge_profile")
URL = "https://admin-sgc.teko.vn/orders/external-order"
# Thay bằng tài khoản thực tế để thử
USERNAME = "0911801218"
PASSWORD = "12345678"
WAIT_TIMEOUT = 20
driver = None
def log(message):
    print(message, flush=True)
def export_failed_orders():
    """Ghi ngay danh sách mã đơn lỗi ra TXT để không mất dữ liệu nếu script dừng."""
    txt_path = os.path.join(BASE_DIR, "ma_don_khong_nhap_duoc.txt")
    try:
        with open(txt_path, "w", encoding="utf-8-sig", newline="") as txt_file:
            if failed_orders:
                txt_file.write("Mã đơn hàng không nhập được / cần kiểm tra\n")
                txt_file.write("==============================================\n")
                for code in failed_orders:
                    txt_file.write(f"{code}\n")
            else:
                txt_file.write("Chưa ghi nhận mã đơn thất bại hoặc cần kiểm tra.\n")
        return txt_path
    except OSError as file_error:
        log(f"Không ghi được file TXT: {file_error}")
        return None

# =====================================================
# 2. KHỞI TẠO EDGE HEADLESS
# =====================================================
def create_driver():
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-notifications")
    options.add_argument(f"--user-data-dir={PROFILE_DIR}")
    return webdriver.Edge(options=options)
# def create_driver():
#     options = Options()
#     options.add_argument("--headless=new")
#     options.add_argument("--disable-gpu")
#     options.add_argument("--window-size=1920,1080")
#     options.add_argument("--disable-notifications")
#     options.add_argument("--no-first-run")
#     options.add_argument("--no-default-browser-check")
#     options.add_argument(f"--user-data-dir={PROFILE_DIR}")
#     # Sử dụng EdgeDriver nằm cùng thư mục với file Python
#     driver_path = os.path.join(BASE_DIR, "msedgedriver.exe")
#     service = Service(executable_path=driver_path)
#     return webdriver.Edge(
#         service=service,
#         options=options
#     )
# =====================================================
# 3. ĐĂNG NHẬP TỰ ĐỘNG
# =====================================================
def login_if_needed():
    wait = WebDriverWait(driver, WAIT_TIMEOUT)
    # Đợi trang React tải xong
    time.sleep(2)
    password_fields = driver.find_elements(
        By.CSS_SELECTOR, "input[type='password']"
    )
    # Không có form mật khẩu: có thể đã đăng nhập
    if not password_fields:
        log("Không thấy form đăng nhập hoặc đã đăng nhập trước đó; tiếp tục kiểm tra trang.")
        return
    if USERNAME == "YOUR_USERNAME" or PASSWORD == "YOUR_PASSWORD":
        raise RuntimeError(
            "Bạn chưa thay USERNAME và PASSWORD trong code."
        )
    log("Phát hiện trang đăng nhập. Đang nhập tài khoản...")
    # HTML đã gửi: input tài khoản type=text,
    # input mật khẩu type=password
    username_input = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "input[type='text']")
        )
    )
    password_input = wait.until(
        EC.visibility_of_element_located(
            (By.CSS_SELECTOR, "input[type='password']")
        )
    )
    username_input.clear()
    username_input.send_keys(USERNAME)
    password_input.clear()
    password_input.send_keys(PASSWORD)
    login_button = wait.until(
        EC.element_to_be_clickable(
            (
                By.XPATH,
                "//button[contains(., 'Đăng nhập')]"
            )
        )
    )
    login_button.click()
    log("Đã bấm Đăng nhập, đang chờ kết quả...")
    # Chờ form đăng nhập biến mất
    try:
        wait.until(
            EC.invisibility_of_element_located(
                (By.CSS_SELECTOR, "input[type='password']")
            )
        )
    except TimeoutException:
        raise RuntimeError(
            "Đăng nhập chưa thành công hoặc trang yêu cầu "
            "xác thực bổ sung. Hãy kiểm tra thông tin tài khoản."
        )
    log("Form đăng nhập đã biến mất.")
# =====================================================
# 4. TÌM ELEMENT TRONG TRANG HOẶC IFRAME
# =====================================================
def find_element_anywhere(css_selector):
    driver.switch_to.default_content()
    for element in driver.find_elements(
        By.CSS_SELECTOR, css_selector
    ):
        if element.is_displayed():
            return element
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    for iframe in iframes:
        try:
            driver.switch_to.default_content()
            driver.switch_to.frame(iframe)
            for element in driver.find_elements(
                By.CSS_SELECTOR, css_selector
            ):
                if element.is_displayed():
                    return element
        except WebDriverException:
            continue
    driver.switch_to.default_content()
    return None
def wait_for_element(css_selector, timeout=WAIT_TIMEOUT):
    end_time = time.time() + timeout
    while time.time() < end_time:
        element = find_element_anywhere(css_selector)
        if element is not None:
            return element
        time.sleep(0.3)
    raise TimeoutException(
        f"Không tìm thấy element: {css_selector}"
    )
def clear_and_type(element, value):
    element.click()
    element.send_keys(Keys.CONTROL, "a")
    element.send_keys(Keys.BACKSPACE)
    element.send_keys(str(value))
# =====================================================
# 5. TỰ ĐỘNG MỞ POPUP NHẬP DỮ LIỆU
# =====================================================

def open_import_popup():
    popup_selector = ".ant-modal-content #transactionCode"

    # Nếu popup đã mở thì không mở lại.
    popup = find_element_anywhere(popup_selector)
    if popup:
        log("Popup nhập dữ liệu đã mở.")
        return

    button_selector = (
        "button[data-content-region-name='ListSection']"
        "[data-content-name='AddButton']"
    )

    def find_import_button(d):
        d.switch_to.default_content()

        # Thử tìm nút ở trang chính trước.
        buttons = d.find_elements(By.CSS_SELECTOR, button_selector)
        for button in buttons:
            if button.is_displayed() and button.is_enabled():
                return button

        # Thử tìm trong iframe của ứng dụng.
        iframes = d.find_elements(By.TAG_NAME, "iframe")

        for iframe in iframes:
            try:
                d.switch_to.default_content()
                d.switch_to.frame(iframe)

                buttons = d.find_elements(
                    By.CSS_SELECTOR, button_selector
                )

                for button in buttons:
                    if button.is_displayed() and button.is_enabled():
                        log("Đã tìm thấy nút trong iframe.")
                        return button

            except WebDriverException:
                continue

        d.switch_to.default_content()
        return False

    log("Đang chờ nút Nhập dữ liệu xuất hiện...")

    try:
        # Tự động tìm lại mỗi 0,3 giây, tối đa 30 giây.
        button = WebDriverWait(
            driver, 30, poll_frequency=0.3
        ).until(find_import_button)

        log("Đã tìm thấy nút Nhập dữ liệu.")

        driver.execute_script(
            "arguments[0].click();", button
        )

        log("Đã bấm nút Nhập dữ liệu.")

        # Chờ popup xuất hiện.
        wait_for_element(
            popup_selector, timeout=WAIT_TIMEOUT
        )

        log("Đã mở popup nhập dữ liệu.")

    except TimeoutException:
        driver.switch_to.default_content()
        log("Không tìm thấy nút Nhập dữ liệu sau 30 giây.")
        raise RuntimeError(
            "Không tìm thấy nút Nhập dữ liệu. "
            "Có thể trang chưa tải xong hoặc phiên đăng nhập có vấn đề."
        )

# =====================================================
# 6. CHỌN KÊNH ĐẶT HÀNG
# =====================================================
def select_order_channel(channel):
    channel = str(channel).strip()
    if not channel:
        raise RuntimeError("Kênh đặt hàng trong Excel đang trống.")
    # Tìm đúng vùng Select trong popup
    selector = wait_for_element(
        ".ant-modal-content .ant-select:has(#orderChannel) "
        ".ant-select-selector"
    )
    # Click vùng selector để mở danh sách
    driver.execute_script(
        "arguments[0].scrollIntoView({block: 'center'});",
        selector
    )
    selector.click()
    # Chờ danh sách xổ xuống
    wait = WebDriverWait(driver, WAIT_TIMEOUT)
    def find_matching_option(d):
        options = d.find_elements(
            By.CSS_SELECTOR,
            ".ant-select-item-option"
        )
        for option in options:
            try:
                if (
                    option.is_displayed()
                    and option.text.strip().casefold()
                    == channel.casefold()
                ):
                    return option
            except WebDriverException:
                continue
        return False
    try:
        option = wait.until(find_matching_option)
    except TimeoutException:
        # In các lựa chọn thực tế để dễ kiểm tra tên trong Excel
        options = driver.find_elements(
            By.CSS_SELECTOR,
            ".ant-select-item-option"
        )
        available = [
            option.text.strip()
            for option in options
            if option.is_displayed()
        ]
        raise RuntimeError(
            f"Không tìm thấy kênh '{channel}'. "
            f"Các lựa chọn đang hiển thị: {available}"
        )
    # Chọn đúng option
    option.click()
    # Xác minh giá trị đã được chọn
    selected = wait.until(
        lambda d: (
            d.find_element(
                By.CSS_SELECTOR,
                ".ant-modal-content "
                ".ant-select:has(#orderChannel) "
                ".ant-select-selection-item"
            )
            if d.find_elements(
                By.CSS_SELECTOR,
                ".ant-modal-content "
                ".ant-select:has(#orderChannel) "
                ".ant-select-selection-item"
            )
            else False
        )
    )
    actual_channel = selected.text.strip()
    if actual_channel.casefold() != channel.casefold():
        raise RuntimeError(
            f"Kênh đã chọn không khớp: "
            f"Excel='{channel}', website='{actual_channel}'"
        )
    log(f"Đã chọn và xác minh kênh đặt hàng: {actual_channel}")
# =====================================================
# 7. XỬ LÝ MỘT DÒNG EXCEL
# =====================================================
def process_row(index, row):
    row_number = index + 1
    ma_gd = str(row["Mã giao dịch"]).strip()
    sdt = str(row["Số Điện Thoại"]).strip()
    tong_tien = (
        str(row["Tổng tiền"])
        .replace(",", "")
        .replace(".", "")
        .strip()
    )
    kenh = str(row["Kênh đặt hàng"]).strip()
    log(f"\n--- Đang xử lý dòng {row_number}: {ma_gd} ---")
    try:
        input_ma_gd = wait_for_element(
            ".ant-modal-content #transactionCode"
        )
        clear_and_type(input_ma_gd, ma_gd)
        select_order_channel(kenh)
        input_sdt = wait_for_element(
            ".ant-modal-content #phone"
        )
        clear_and_type(input_sdt, sdt)
        input_tong_tien = wait_for_element(
            ".ant-modal-content #grandTotal"
        )
        clear_and_type(input_tong_tien, tong_tien)
        # Đọc lại dữ liệu trên form
        web_ma_gd = input_ma_gd.get_attribute("value") or ""
        web_sdt = input_sdt.get_attribute("value") or ""
        web_tong_tien = input_tong_tien.get_attribute("value") or ""
        log(f"Mã giao dịch : {web_ma_gd}")
        log(f"Kênh đặt hàng: {kenh}")
        log(f"Số điện thoại: {web_sdt}")
        log(f"Tổng tiền    : {web_tong_tien}")
        # Kiểm tra trước khi bấm xác nhận
        def normalize_number(value):
            # Chỉ dùng khi Tổng tiền là số nguyên.
            return "".join(ch for ch in str(value) if ch.isdigit())
        log(f"Mã giao dịch Excel : {ma_gd!r}")
        log(f"Mã giao dịch Web   : {web_ma_gd!r}")
        log(f"SĐT Excel           : {sdt!r}")
        log(f"SĐT Web             : {web_sdt!r}")
        log(f"Tổng tiền Excel     : {tong_tien!r}")
        log(f"Tổng tiền Web       : {web_tong_tien!r}")
        if web_ma_gd.strip() != ma_gd:
          raise RuntimeError("Mã giao dịch trên form không khớp Excel.")
        if web_sdt.strip() != sdt:
            raise RuntimeError("Số điện thoại trên form không khớp Excel.")
        if normalize_number(web_tong_tien) != normalize_number(tong_tien):
            raise RuntimeError(
                f"Tổng tiền không khớp: Excel={tong_tien!r}, "
                f"Website={web_tong_tien!r}"
            )
        btn_submit = wait_for_element(
            ".ant-modal-content "
            "button[data-content-name='AddButton']"
        )
        if not btn_submit.is_enabled():
            raise RuntimeError("Nút xác nhận đang bị vô hiệu hóa.")
        driver.execute_script(
            "arguments[0].click();", btn_submit
        )
        log("Đã bấm xác nhận. Đang chờ website làm mới các ô nhập...")
        # Popup vẫn mở; website tự xóa dữ liệu sau khi lưu thành công.
        # Chờ các ô nhập được reset thay vì chờ popup đóng.
        def form_was_reset(d):
            try:
                code_value = d.find_element(
                    By.CSS_SELECTOR, ".ant-modal-content #transactionCode"
                ).get_attribute("value") or ""
                phone_value = d.find_element(
                    By.CSS_SELECTOR, ".ant-modal-content #phone"
                ).get_attribute("value") or ""
                amount_value = d.find_element(
                    By.CSS_SELECTOR, ".ant-modal-content #grandTotal"
                ).get_attribute("value") or ""
                return (
                    code_value.strip() == ""
                    and phone_value.strip() == ""
                    and normalize_number(amount_value) == ""
                )
            except WebDriverException:
                return False
        try:
            # WebDriverWait(driver, WAIT_TIMEOUT).until(form_was_reset)
            WebDriverWait(driver, 5, poll_frequency=0.2).until(form_was_reset)
            log("Website đã làm mới các ô nhập; xác nhận dòng này thành công.")
        except TimeoutException:
            # Đọc các thông báo lỗi thường gặp của Ant Design.
            try:
                error_selectors = [
                    ".ant-message-error",
                    ".ant-notification-notice-message",
                    ".ant-form-item-explain-error",
                ]
                messages = []
                for selector in error_selectors:
                    for element in driver.find_elements(By.CSS_SELECTOR, selector):
                        if element.is_displayed() and element.text.strip():
                            messages.append(element.text.strip())
                if messages:
                    log("Thông báo website: " + " | ".join(messages))
            except WebDriverException:
                pass
            log(
                "Form không được làm mới. Theo quy tắc bạn mô tả, "
                "đơn có thể đã tồn tại hoặc website từ chối dữ liệu. "
                "Đánh dấu dòng này cần kiểm tra và tiếp tục dòng Excel kế tiếp."
            )
            # Lưu mã đơn dạng văn bản để cuối chương trình có thể sao chép.
            failed_orders.append(ma_gd)
            # Trả về trạng thái riêng để vòng lặp tiếp tục dòng kế tiếp.
            return "not_reset"
        log(f"Hoàn tất dòng {row_number}.")
        return "success"
    except Exception as error:
        reason = str(error).strip() or type(error).__name__
        log(f"LỖI dòng {row_number}, mã đơn {ma_gd}: {reason}")
        failed_orders.append(ma_gd)
        export_failed_orders()
        return "failed"
# =====================================================
# 8. CHƯƠNG TRÌNH CHÍNH
# =====================================================
def main():
    global driver, failed_orders
    failed_orders = []
    try:
        if not os.path.exists(EXCEL_FILE):
            raise FileNotFoundError(
                f"Không tìm thấy file: {EXCEL_FILE}"
            )
        df = pd.read_excel(EXCEL_FILE, dtype=str)
        required_columns = [
            "Mã giao dịch",
            "Số Điện Thoại",
            "Tổng tiền",
            "Kênh đặt hàng",
        ]
        missing = [
            col for col in required_columns
            if col not in df.columns
        ]
        if missing:
            raise ValueError(
                f"Excel thiếu cột: {', '.join(missing)}"
            )
        df[required_columns] = df[required_columns].fillna("")
        log(f"Đã đọc Excel: {len(df)} dòng.")
        log("Đang khởi động Edge Headless...")
        driver = create_driver()
        driver.set_page_load_timeout(60)
        log("Đang mở trang đơn hàng...")
        driver.get(URL)
        login_if_needed()
        # Điều hướng lại trang đơn hàng sau đăng nhập
        driver.get(URL)
        time.sleep(3)
        log(f"URL hiện tại: {driver.current_url}")
        # Nếu vẫn ở trang đăng nhập thì dừng
        if driver.find_elements(
            By.CSS_SELECTOR, "input[type='password']"
        ):
            raise RuntimeError(
                "Vẫn còn form đăng nhập sau khi điều hướng."
            )
        open_import_popup()
        success_count = 0
        failed_count = 0
        not_reset_count = 0
        for index, row in df.iterrows():
            if all(
                not str(row[col]).strip()
                for col in required_columns
            ):
                log(f"Bỏ qua dòng trống: {index + 2}")
                continue
            result = process_row(index, row)
            if result == "success":
                success_count += 1
            elif result == "not_reset":
                not_reset_count += 1
                log("Bỏ qua trạng thái chưa xác nhận; tiếp tục dòng tiếp theo.")
            else:
                failed_count += 1
                log("Đánh dấu mã đơn lỗi và tiếp tục dòng Excel kế tiếp.")
        log("\n========== KẾT QUẢ ==========")
        log(f"Tổng dòng Excel: {len(df)}")
        log(f"Thành công: {success_count}")
        log(f"Không làm mới / cần kiểm tra: {not_reset_count}")
        log(f"Lỗi thao tác: {failed_count}")
        log(f"Tổng mã thất bại/cần kiểm tra: {len(failed_orders)}")
        if failed_orders:
            log("\n========== DANH SÁCH MÃ ĐƠN KHÔNG NHẬP ĐƯỢC / CẦN KIỂM TRA ==========")
            for code in failed_orders:
                log(f"{code}")
            log("====================================================")
        else:
            log("Không có mã đơn nào thất bại hoặc cần kiểm tra.")
        txt_path = export_failed_orders()
        if txt_path:
            log(f"Đã xuất danh sách mã đơn ra file: {txt_path}")
        log("=============================")
    except Exception as error:
        log(f"\nCHƯƠNG TRÌNH GẶP LỖI: {error}")
    finally:
        # Ghi lại file TXT cả khi chương trình kết thúc sớm vì lỗi.
        txt_path = export_failed_orders()
        if txt_path:
            log(f"File TXT danh sách mã đơn: {txt_path}")
        if driver is not None:
            driver.quit()
            log("Đã đóng Edge Headless.")
if __name__ == "__main__":
    main()
