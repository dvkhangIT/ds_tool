
import os
import time
import pandas as pd
import app as app

from tkinter import Tk, filedialog

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
    ElementClickInterceptedException,
)


# =====================================================
# CẤU HÌNH
# =====================================================

driver = None

WAIT_TIMEOUT = 20

DELETE_SUCCESS = []
DELETE_FAILED = []
DELETE_NOT_FOUND = []

SEARCH_BUTTON = (
    "button[data-content-region-name='FilterSection']"
    "[data-content-name='SearchButton']"
)

TRANSACTION_INPUT = "input#transactionCode"

DELETE_ICON = "span[role='img'][aria-label='delete']"

MODAL_SELECTOR = ".ant-modal-content"

CONFIRM_MESSAGE = (
    "Bạn có chắc chắn muốn xóa dữ liệu đơn ngoài hệ thống này không?"
)


# =====================================================
# CHỌN FILE EXCEL
# =====================================================

def choose_excel_file(title="Chọn file Excel"):

    root = Tk()
    root.withdraw()
    root.attributes("-topmost", True)

    file_path = filedialog.askopenfilename(
        title=title,
        filetypes=[
            ("Excel files", "*.xlsx *.xls"),
            ("All files", "*.*"),
        ],
    )

    root.destroy()

    return file_path


# =====================================================
# TÌM ELEMENT TRONG TRANG VÀ IFRAME
# =====================================================

def find_in_all_frames(css_selector):

    driver.switch_to.default_content()

    def search_current_frame():

        elements = driver.find_elements(
            By.CSS_SELECTOR,
            css_selector
        )

        for element in elements:

            try:
                if element.is_displayed():
                    return element

            except StaleElementReferenceException:
                continue

        frames = driver.find_elements(
            By.CSS_SELECTOR,
            "iframe, frame"
        )

        for frame in frames:

            try:

                driver.switch_to.frame(frame)

                result = search_current_frame()

                if result:
                    return result

                driver.switch_to.parent_frame()

            except Exception:

                try:
                    driver.switch_to.parent_frame()
                except Exception:
                    pass

        return None

    return search_current_frame()


# =====================================================
# CHỜ ELEMENT
# =====================================================

def wait_for_element(css_selector, timeout=WAIT_TIMEOUT):

    return WebDriverWait(driver, timeout).until(
        lambda d: find_in_all_frames(css_selector)
    )


# =====================================================
# CHỜ MODAL ĐÓNG
# =====================================================

def wait_for_modal_closed(timeout=15):

    def modal_closed(d):

        modal = find_in_all_frames(MODAL_SELECTOR)

        if modal is None:
            return True

        try:
            return not modal.is_displayed()

        except StaleElementReferenceException:
            return True

    WebDriverWait(driver, timeout).until(
        modal_closed
    )


# =====================================================
# CHỜ THÔNG BÁO WEBSITE BIẾN MẤT
# =====================================================

def wait_notifications_closed(timeout=20):

    def notifications_gone(d):

        notification = find_in_all_frames(
            ".ant-notification, .ant-message"
        )

        if notification is None:
            return True

        try:
            return not notification.is_displayed()

        except StaleElementReferenceException:
            return True

    WebDriverWait(driver, timeout).until(
        notifications_gone
    )


# =====================================================
# TÌM Ô NHẬP MÃ TỪ NÚT TÌM KIẾM
# =====================================================

def get_search_input(search_button):

    # Tìm input trong form chứa nút tìm kiếm
    try:

        search_form = search_button.find_element(
            By.XPATH,
            "./ancestor::form[1]"
        )

        input_code = search_form.find_element(
            By.CSS_SELECTOR,
            TRANSACTION_INPUT
        )

        if input_code.is_displayed():
            return input_code

    except NoSuchElementException:
        pass

    # Tìm input trong FilterSection
    try:

        filter_section = search_button.find_element(
            By.XPATH,
            "./ancestor::*[@data-content-region-name='FilterSection'][1]"
        )

        input_code = filter_section.find_element(
            By.CSS_SELECTOR,
            TRANSACTION_INPUT
        )

        if input_code.is_displayed():
            return input_code

    except NoSuchElementException:
        pass

    raise Exception(
        "Không tìm thấy ô nhập Mã giao dịch trong bộ lọc."
    )


# =====================================================
# XÓA SẠCH Ô NHẬP MÃ
# =====================================================

def clear_search_input(input_code):

    input_code.click()

    input_code.send_keys(Keys.CONTROL, "a")

    input_code.send_keys(Keys.BACKSPACE)

    WebDriverWait(driver, 5).until(
        lambda d: input_code.get_attribute("value") == ""
    )

    actual_value = input_code.get_attribute("value")

    if actual_value != "":
        raise Exception(
            f"Không xóa được mã cũ: {actual_value}"
        )


# =====================================================
# TÌM KIẾM ĐƠN HÀNG
# =====================================================

def search_order(transaction_code):

    # Chờ giao diện ổn định
    wait_for_modal_closed()
    wait_notifications_closed()

    # Tìm nút tìm kiếm
    search_button = wait_for_element(
        SEARCH_BUTTON,
        timeout=WAIT_TIMEOUT
    )

    # Tìm ô nhập mã
    input_code = get_search_input(search_button)

    # Xóa mã cũ
    clear_search_input(input_code)

    # Nhập mã mới
    input_code.send_keys(transaction_code)

    # Kiểm tra mã
    actual_value = input_code.get_attribute("value")

    if actual_value != transaction_code:

        raise Exception(
            f"Mã nhập không chính xác.\n"
            f"Mong muốn: {transaction_code}\n"
            f"Thực tế: {actual_value}"
        )

    print(f"ĐÃ NHẬP ĐÚNG MÃ: {actual_value}")

    # Chờ một chút để giao diện cập nhật
    time.sleep(0.5)

    # Thử nhấn tìm kiếm tối đa 3 lần
    for attempt in range(1, 4):

        wait_notifications_closed()

        # Tìm lại nút để tránh element cũ
        search_button = wait_for_element(
            SEARCH_BUTTON,
            timeout=WAIT_TIMEOUT
        )

        try:

            search_button.click()

            print(f"ĐANG TÌM KIẾM: {transaction_code}")

            # Đợi website xử lý tìm kiếm
            time.sleep(1.5)

            return

        except ElementClickInterceptedException:

            print(
                f"NÚT TÌM KIẾM BỊ CHE. "
                f"THỬ LẠI {attempt}/3"
            )

            if attempt == 3:
                raise

            time.sleep(2)

    raise Exception("Không thể nhấn nút tìm kiếm.")


# =====================================================
# TÌM ĐÚNG DÒNG ĐƠN HÀNG
# =====================================================

def find_exact_order(transaction_code):

    row_selector = (
        f'tr[data-row-key="{transaction_code}"]'
    )

    try:

        return wait_for_element(
            row_selector,
            timeout=10
        )

    except TimeoutException:

        return None


# =====================================================
# CLICK BIỂU TƯỢNG THÙNG RÁC
# =====================================================

def click_delete_button(row):

    # Cuộn dòng đơn hàng vào giữa màn hình
    driver.execute_script(
        """
        arguments[0].scrollIntoView({
            behavior: 'instant',
            block: 'center',
            inline: 'center'
        });
        """,
        row
    )

    # Tìm biểu tượng xóa trong đúng dòng
    delete_button = row.find_element(
        By.CSS_SELECTOR,
        DELETE_ICON
    )

    if not delete_button.is_displayed():
        raise Exception("Biểu tượng xóa không hiển thị.")

    # Click đúng biểu tượng
    driver.execute_script(
        "arguments[0].click();",
        delete_button
    )

    print("ĐÃ NHẤN BIỂU TƯỢNG XÓA")


# =====================================================
# XÁC NHẬN XÓA BẰNG NÚT CÓ
# =====================================================

def confirm_delete_if_needed():

    print("ĐANG CHỜ HỘP THOẠI XÁC NHẬN...")

    # Chờ modal xuất hiện
    modal = wait_for_element(
        MODAL_SELECTOR,
        timeout=15
    )

    # Kiểm tra nội dung
    modal_text = modal.text

    if CONFIRM_MESSAGE not in modal_text:

        raise Exception(
            "Hộp thoại không đúng nội dung xác nhận xóa.\n"
            f"Nội dung: {modal_text}"
        )

    print("ĐÃ TÌM THẤY HỘP THOẠI XÁC NHẬN XÓA")

    # Tìm nút Có
    confirm_button = modal.find_element(
        By.CSS_SELECTOR,
        ".ant-modal-footer button.ant-btn-primary"
    )

    if not confirm_button.is_displayed():
        raise Exception("Nút Có không hiển thị.")

    if not confirm_button.is_enabled():
        raise Exception("Nút Có đang bị vô hiệu hóa.")

    # Nhấn nút Có
    confirm_button.click()

    print("ĐÃ NHẤN NÚT CÓ")


# =====================================================
# CHỜ ĐƠN HÀNG BIẾN MẤT
# =====================================================

def wait_order_disappeared(transaction_code):

    row_selector = (
        f'tr[data-row-key="{transaction_code}"]'
    )

    def row_is_gone(d):

        row = find_in_all_frames(row_selector)

        return row is None

    WebDriverWait(driver, 20).until(
        row_is_gone
    )


# =====================================================
# XÓA MỘT ĐƠN HÀNG
# =====================================================

def delete_one_order(transaction_code):

    print("\n" + "=" * 55)
    print(f"ĐANG XỬ LÝ MÃ: {transaction_code}")

    confirmation_clicked = False

    try:

        # Bước 1: Tìm kiếm
        search_order(transaction_code)

        # Bước 2: Tìm đúng dòng đơn hàng
        row = find_exact_order(transaction_code)

        if row is None:

            print(f"KHÔNG TÌM THẤY: {transaction_code}")

            DELETE_NOT_FOUND.append(transaction_code)

            return "not_found"

        print("ĐÃ TÌM THẤY ĐƠN HÀNG")

        # Bước 3: Nhấn thùng rác
        click_delete_button(row)

        # Bước 4: Xác nhận bằng nút Có
        confirm_delete_if_needed()

        confirmation_clicked = True

        # Bước 5: Chờ modal đóng
        wait_for_modal_closed(timeout=15)

        print("HỘP THOẠI XÁC NHẬN ĐÃ ĐÓNG")

        # Bước 6: Chờ dòng đơn hàng biến mất
        wait_order_disappeared(transaction_code)

        print(f"XÓA THÀNH CÔNG: {transaction_code}")

        # Chỉ lưu mã đã xác nhận xóa
        DELETE_SUCCESS.append(transaction_code)

        # Chờ website xử lý xong
        print("ĐANG CHỜ WEBSITE CẬP NHẬT...")

        time.sleep(3)

        # Chờ thông báo nổi biến mất nếu có
        try:
            wait_notifications_closed(timeout=15)
        except TimeoutException:
            print("THÔNG BÁO CHƯA BIẾN MẤT, TIẾP TỤC SAU KHI CHỜ THÊM.")
            time.sleep(3)

        return "success"

    except Exception as e:

        print(f"LỖI MÃ: {transaction_code}")
        print(str(e))

        # Nếu đã nhấn Có nhưng bị lỗi ở bước chờ,
        # kiểm tra lại xem đơn hàng thực tế đã biến mất chưa.
        if confirmation_clicked:

            try:

                wait_order_disappeared(transaction_code)

                print(
                    f"ĐƠN ĐÃ BIẾN MẤT SAU LỖI CHỜ: "
                    f"{transaction_code}"
                )

                DELETE_SUCCESS.append(transaction_code)

                time.sleep(3)

                return "success"

            except Exception:
                pass

        # Nếu chưa xác nhận được xóa thì ghi lỗi
        DELETE_FAILED.append({
            "Mã giao dịch": transaction_code,
            "Lỗi": str(e)
        })

        print("BỎ QUA MÃ NÀY, TIẾP TỤC MÃ TIẾP THEO.")

        # Chờ giao diện ổn định trước khi xử lý mã mới
        time.sleep(3)

        try:
            wait_for_modal_closed(timeout=10)
        except TimeoutException:
            print("CẢNH BÁO: MODAL VẪN ĐANG MỞ.")

        return "failed"


# =====================================================
# XUẤT FILE CHỈ CHỨA MÃ ĐÃ XÓA THÀNH CÔNG
# =====================================================

def export_delete_result(file_path):

    output_file = os.path.join(
        os.path.dirname(file_path),
        "ma_da_xoa.xlsx"
    )

    result_df = pd.DataFrame({
        "Mã giao dịch": DELETE_SUCCESS
    })

    try:
        result_df.to_excel(
            output_file,
            index=False,
            engine="openpyxl"
        )
    except PermissionError:
        output_file = os.path.join(
            os.path.dirname(file_path),
            "ma_da_xoa_moi.xlsx"
        )
        result_df.to_excel(
            output_file,
            index=False,
            engine="openpyxl"
        )

    print("\nĐÃ XUẤT DANH SÁCH MÃ ĐÃ XÓA:")
    print(output_file)

    return output_file


# =====================================================
# CHẠY CHỨC NĂNG XÓA ĐƠN HÀNG
# =====================================================

def run_delete():

    global driver

    DELETE_SUCCESS.clear()
    DELETE_FAILED.clear()
    DELETE_NOT_FOUND.clear()

    # Chọn file Excel
    file_path = choose_excel_file(
        "Chọn file Excel chứa mã giao dịch cần xóa"
    )

    if not file_path:
        print("BẠN CHƯA CHỌN FILE EXCEL.")
        return

    # Đọc file
    print("\nĐANG ĐỌC FILE EXCEL...")

    try:

        df = pd.read_excel(
            file_path,
            dtype={"Mã giao dịch": str}
        )

    except Exception as e:

        print(f"KHÔNG ĐỌC ĐƯỢC FILE EXCEL: {e}")
        return

    # Kiểm tra cột
    if "Mã giao dịch" not in df.columns:

        print("FILE EXCEL KHÔNG CÓ CỘT Mã giao dịch.")
        return

    # Lấy danh sách mã
    codes = (
        df["Mã giao dịch"]
        .dropna()
        .astype(str)
        .str.strip()
    )

    codes = codes[codes != ""]
    codes = codes.drop_duplicates().tolist()

    if not codes:

        print("KHÔNG CÓ MÃ GIAO DỊCH.")
        return

    print(f"TỔNG SỐ MÃ CẦN XỬ LÝ: {len(codes)}")

    try:

        # Khởi động Edge
        print("\nĐANG KHỞI ĐỘNG EDGE...")

        driver = app.create_driver()

        app.driver = driver

        # Đăng nhập
        app.login_if_needed()

        # Mở trang quản lý đơn hàng
        driver.get(app.URL)

        WebDriverWait(driver, WAIT_TIMEOUT).until(
            lambda d: d.execute_script(
                "return document.readyState"
            ) == "complete"
        )

        print("ĐÃ MỞ TRANG QUẢN LÝ ĐƠN HÀNG")

        # Xử lý tất cả mã
        for index, code in enumerate(codes, start=1):

            print("\n")
            print(f"TIẾN ĐỘ: {index}/{len(codes)}")

            # Mỗi mã được xử lý độc lập.
            # Nếu lỗi sẽ bỏ qua và tiếp tục mã sau.
            delete_one_order(code)

        # Xuất danh sách thành công
        export_delete_result(file_path)

    except Exception as e:

        print(f"\nLỖI CHƯƠNG TRÌNH: {e}")

        # Cố gắng xuất những mã đã xóa thành công
        if file_path:
            try:
                export_delete_result(file_path)
            except Exception as export_error:
                print(f"LỖI XUẤT EXCEL: {export_error}")

    finally:

        print("\n========== KẾT QUẢ XÓA ==========")

        print(f"Tổng mã: {len(codes)}")
        print(f"Đã xóa thành công: {len(DELETE_SUCCESS)}")
        print(f"Không tìm thấy: {len(DELETE_NOT_FOUND)}")
        print(f"Lỗi: {len(DELETE_FAILED)}")

        if driver:

            try:
                driver.quit()
            except Exception:
                pass

            driver = None


# =====================================================
# MENU CHÍNH
# =====================================================

def main():

    while True:

        print("\n")
        print("=" * 45)
        print("       CHƯƠNG TRÌNH QUẢN LÝ ĐƠN HÀNG")
        print("=" * 45)

        print("1. NHẬP ĐƠN HÀNG")
        print("2. XÓA ĐƠN HÀNG")
        print("0. THOÁT")

        print("=" * 45)

        choice = input(
            "VUI LÒNG CHỌN CHỨC NĂNG: "
        ).strip()

        if choice == "1":

            print("\nĐANG CHỌN FILE EXCEL NHẬP ĐƠN HÀNG...")

            file_path = choose_excel_file(
                "Chọn file Excel cần nhập đơn hàng"
            )

            if not file_path:
                print("BẠN CHƯA CHỌN FILE EXCEL. HỦY CHỨC NĂNG NHẬP.")
                continue

            print(f"FILE EXCEL ĐÃ CHỌN: {file_path}")
            app.main(file_path)

        elif choice == "2":

            print("\nĐANG CHẠY CHỨC NĂNG XÓA ĐƠN HÀNG...")

            run_delete()

        elif choice == "0":

            print("ĐÃ THOÁT CHƯƠNG TRÌNH.")
            break

        else:

            print("LỰA CHỌN KHÔNG HỢP LỆ!")


# =====================================================
# KHỞI CHẠY
# =====================================================

if __name__ == "__main__":
    main()
