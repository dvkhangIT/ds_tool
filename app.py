import pandas as pd
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.edge.options import Options
import time
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# driver_path = os.path.join(BASE_DIR, "msedgedriver.exe")

edge_options = Options()
edge_options.add_experimental_option("detach", True)

profile_dir = os.path.join(BASE_DIR, "edge_profile")
edge_options.add_argument(f"--user-data-dir={profile_dir}")

# service = Service(driver_path)
print("Đang khởi động Edge...")
# driver = webdriver.Edge(
#     service=service,
#     options=edge_options
# )
driver = webdriver.Edge(options=edge_options)
# 2. Đọc Excel
excel_file = "data.xlsx"
df = pd.read_excel(excel_file, dtype=str)

driver.get("https://admin-sgc.teko.vn/orders/external-order")

# --- LƯU Ý QUAN TRỌNG: Hãy mở Popup trên ĐÚNG cái cửa sổ mà tool vừa tự động bật lên ---
input(
    "\n[QUAN TRỌNG] Trang web đã mở. Hãy mở sẵn Popup 'Nhập dữ liệu', rồi nhấn [ENTER] tại đây..."
)

driver.switch_to.window(driver.window_handles[-1])

def scan_for_element(css_selector):
    elements = driver.find_elements(By.CSS_SELECTOR, css_selector)
    if elements:
        return elements[0]
    driver.switch_to.default_content()
    iframes = driver.find_elements(By.TAG_NAME, "iframe")
    for iframe in iframes:
        try:
            driver.switch_to.frame(iframe)
            elements = driver.find_elements(By.CSS_SELECTOR, css_selector)
            if elements:
                return elements[0]  # Bắt được rồi thì cứ ở nguyên trong iFrame này
        except:
            driver.switch_to.default_content()

    # 3. Dùng JavaScript để bắt tận tay (Xuyên thủng mọi rào cản)
    try:
        el = driver.execute_script(f"return document.querySelector('{css_selector}')")
        if el:
            return el
    except:
        pass

    return None


for index, row in df.iterrows():
    ma_gd = str(row["Mã giao dịch"]).strip()
    sdt = str(row["Số Điện Thoại"]).strip()
    tong_tien = str(row["Tổng tiền"]).replace(",", "").replace(".", "").strip()
    kenh_dat_hang = str(row["Kênh đặt hàng"]).strip()

    try:
        print(f"\n--- Đang xử lý dòng {index + 1}: {ma_gd} ---")

        # print("1. Đang điền Mã giao dịch...")
        # THÊM CLASS .ant-modal-content ĐỂ KHÓA MỤC TIÊU VÀO POPUP
        input_ma_gd = scan_for_element(".ant-modal-content #transactionCode")
        if not input_ma_gd:
            raise Exception(
                "Tool bị mù hoàn toàn. Không tìm thấy ô Mã giao dịch ở đâu cả."
            )

        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", input_ma_gd
        )
        # Cách xóa dữ liệu an toàn nhất với React: Ctrl + A rồi Delete
        input_ma_gd.send_keys(Keys.CONTROL + "a")
        input_ma_gd.send_keys(Keys.DELETE)
        input_ma_gd.send_keys(ma_gd)

        # print("2. Điền Kênh đặt hàng...")
        dropdown = scan_for_element(".ant-modal-content #orderChannel")
        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center'});", dropdown
        )

        # 1. Click vào ô để mở Dropdown
        driver.execute_script("arguments[0].click();", dropdown)
        time.sleep(1)

        # 2. Xóa dữ liệu cũ và gõ chính xác kênh đặt hàng (để web tự động lọc danh sách)
        dropdown.send_keys(Keys.CONTROL + "a")
        dropdown.send_keys(Keys.BACKSPACE)
        time.sleep(0.5)
        dropdown.send_keys(kenh_dat_hang)
        time.sleep(
            1.5
        )  # CỰC KỲ QUAN TRỌNG: Chờ 1.5 giây để Ant Design lọc xong kết quả

        # 3. Lùng sục trên TOÀN BỘ trang web cái thẻ có chứa chữ "Zalo" / "Điện thoại"
        try:
            # Tìm thẻ div của danh sách xổ xuống có chứa đoạn text của kênh đặt hàng
            option_xpath = f"//div[contains(@class, 'ant-select-item-option') and contains(., '{kenh_dat_hang}')]"
            options = driver.find_elements(By.XPATH, option_xpath)

            clicked = False
            # Duyệt ngược từ dưới lên (vì các dropdown mới mở luôn nằm ở cuối HTML)
            for opt in reversed(options):
                if opt.is_displayed():
                    driver.execute_script("arguments[0].click();", opt)
                    clicked = True
                    break

            # Nếu tìm thấy mà web báo là không hiển thị, cứ nhắm mắt click đại cái cuối cùng
            if not clicked and options:
                driver.execute_script("arguments[0].click();", options[-1])

        except Exception as e:
            print(f"  ⚠️ Khó chọn quá, đành dùng Enter cho: {kenh_dat_hang}")
            dropdown.send_keys(Keys.ENTER)

        time.sleep(0.5)
        print("3. Điền Số điện thoại và Tổng tiền...")
        # THÊM CLASS .ant-modal-content
        input_sdt = scan_for_element(".ant-modal-content #phone")
        input_sdt.send_keys(Keys.CONTROL + "a")
        input_sdt.send_keys(Keys.DELETE)
        input_sdt.send_keys(sdt)

        input_tong_tien = scan_for_element(".ant-modal-content #grandTotal")
        input_tong_tien.send_keys(Keys.CONTROL + "a")
        input_tong_tien.send_keys(Keys.DELETE)
        input_tong_tien.send_keys(tong_tien)

        # --- ĐOẠN MỚI THÊM: ĐỌC LẠI DỮ LIỆU ĐÃ ĐIỀN TRÊN WEB ---
        time.sleep(0.5)  # Dừng một chút xíu để web load xong chữ

        web_ma_gd = input_ma_gd.get_attribute("value")
        web_sdt = input_sdt.get_attribute("value")
        web_tong_tien = input_tong_tien.get_attribute("value")
        # Với dropdown Ant Design, ô input có thể lưu giá trị hiển thị ở thuộc tính value
        web_kenh = dropdown.get_attribute("value")

        print("\n🔍 KẾT QUẢ TOOL ĐÃ ĐIỀN TRÊN WEB:")
        print(f"   + Mã giao dịch: {web_ma_gd}")
        print(f"   + Kênh đặt hàng: {web_kenh}")
        print(f"   + Số điện thoại: {web_sdt}")
        print(f"   + Tổng cộng: {web_tong_tien}")
        print("----------------------------------\n")

        # print("4. Bấm xác nhận Nhập dữ liệu...")
        # THÊM CLASS .ant-modal-content
        btn_submit = scan_for_element(
            ".ant-modal-content button[data-content-name='AddButton']"
        )
        driver.execute_script("arguments[0].click();", btn_submit)

        print(f"✅ Đã nhập thành công dòng {index + 1}!")
        time.sleep(2.5)

    except Exception as e:
        print(f"❌ Lỗi hệ thống tại dòng {index + 1}: {e}")
        break

print("\n🎉 Tiến trình hoàn tất!")
