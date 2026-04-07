"""调试脚本：尝试多种方式输入密码"""
import os
import sys
import time
import subprocess

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

os.environ["ANDROID_HOME"] = r"D:\SDK"
os.environ["ANDROID_SDK_ROOT"] = r"D:\SDK"

from utils import load_config
from utils.driver_factory import DriverFactory
from appium.webdriver.common.appiumby import AppiumBy

config = load_config()
adb = os.path.join(os.environ["ANDROID_HOME"], "platform-tools", "adb.exe")
subprocess.run([adb, "connect", "127.0.0.1:62025"], capture_output=True, timeout=10)

DriverFactory.start_appium_server()
driver = DriverFactory.create_driver(config)


def check_password_state():
    """检查密码是否已输入"""
    source = driver.page_source
    has_placeholder = '请输入密码' in source
    try:
        login_parent = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="登录"]/parent::android.view.ViewGroup')
        enabled = login_parent.get_attribute('enabled')
    except:
        enabled = "unknown"
    print(f"  密码占位符存在: {has_placeholder}, 登录按钮 enabled: {enabled}")
    try:
        kb = driver.is_keyboard_shown()
        print(f"  键盘状态: {kb}")
    except:
        pass
    return not has_placeholder


try:
    time.sleep(5)

    # 1. 点击同意
    print("=== 1. 点击同意 ===")
    try:
        agree = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("同意")')
        agree.click()
        time.sleep(3)
        print("OK")
    except:
        print("跳过")

    # 2. 点击密码登录
    print("=== 2. 点击密码登录 ===")
    tab = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("密码登录")')
    tab.click()
    time.sleep(2)
    print("OK")

    # 3. 输入手机号
    print("=== 3. 输入手机号 ===")
    phone_input = driver.find_element(AppiumBy.XPATH,
        '//android.widget.EditText[contains(@text, "请输入手机号")]')
    phone_input.clear()
    phone_input.send_keys("13686805851")
    time.sleep(1)
    print("OK")

    # 隐藏键盘
    try:
        driver.hide_keyboard()
        time.sleep(1)
        print("已隐藏键盘")
    except:
        print("隐藏键盘失败/键盘未显示")

    # === 尝试方式 A: 直接对密码 ViewGroup 发送 send_keys ===
    print("\n=== 方式A: ViewGroup send_keys ===")
    try:
        pwd_vg = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]')
        pwd_vg.send_keys("A1234567.")
        time.sleep(1)
        check_password_state()
    except Exception as e:
        print(f"  失败: {e}")

    # === 尝试方式 B: 点击密码 TextView 后 send_keys ===
    print("\n=== 方式B: 点击 TextView 后 send_keys ===")
    try:
        pwd_tv = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR,
            'new UiSelector().text("请输入密码")')
        pwd_tv.click()
        time.sleep(1)
        pwd_tv.send_keys("A1234567.")
        time.sleep(1)
        check_password_state()
    except Exception as e:
        print(f"  失败: {e}")

    # === 尝试方式 C: 使用 TouchAction 长按密码区域后输入 ===
    print("\n=== 方式C: TouchAction 长按 + ADB input ===")
    try:
        from appium.webdriver.common.touch_action import TouchAction
        action = TouchAction(driver)
        action.long_press(x=450, y=734, duration=1000).release().perform()
        time.sleep(2)
        kb = driver.is_keyboard_shown()
        print(f"  长按后键盘状态: {kb}")
        if kb:
            subprocess.run(
                [adb, "-s", "127.0.0.1:62025", "shell", "input", "text", "A1234567."],
                capture_output=True, timeout=10)
            time.sleep(1)
            check_password_state()
    except Exception as e:
        print(f"  失败: {e}")

    # === 尝试方式 D: 通过 Tab 键从手机号跳转到密码框 ===
    print("\n=== 方式D: 手机号输入框 Tab 跳转 ===")
    try:
        phone_input2 = driver.find_element(AppiumBy.XPATH,
            '//android.widget.EditText[contains(@text, "136")]')
        phone_input2.click()
        time.sleep(0.5)
        # 按 Tab / Enter 键跳转到下一个输入框
        from selenium.webdriver.common.keys import Keys
        phone_input2.send_keys(Keys.TAB)
        time.sleep(1)
        kb = driver.is_keyboard_shown()
        print(f"  Tab后键盘状态: {kb}")
        # 检查是否有新的 EditText 出现
        edits = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
        print(f"  EditText 数量: {len(edits)}")
        for i, et in enumerate(edits):
            text = et.get_attribute("text") or ""
            focused = et.get_attribute("focused") or ""
            pwd = et.get_attribute("password") or ""
            print(f"    [{i}] text='{text}', focused='{focused}', password='{pwd}'")
        check_password_state()
    except Exception as e:
        print(f"  失败: {e}")

    # === 尝试方式 E: 使用 ADB keyevent 输入 ===
    print("\n=== 方式E: 点击密码区域后使用 ADB keyevent 逐字输入 ===")
    try:
        pwd_vg2 = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]')
        pwd_vg2.click()
        time.sleep(1)

        # A=29, 1=8, 2=9, 3=10, 4=11, 5=12, 6=13, 7=14, .=56
        # 对于大写字母A, 需要用 META_SHIFT_ON
        # KEYCODE_A=29 + shift
        key_map = {
            'A': ('29', '--longpress'),  # shift+a for uppercase
            '1': ('8', ''),
            '2': ('9', ''),
            '3': ('10', ''),
            '4': ('11', ''),
            '5': ('12', ''),
            '6': ('13', ''),
            '7': ('14', ''),
            '.': ('56', ''),
        }

        password = "A1234567."
        for ch in password:
            if ch == 'A':
                # Use Appium keycode
                driver.press_keycode(29, 1)  # KEYCODE_A with META_SHIFT_ON
            elif ch == '.':
                driver.press_keycode(56)
            elif ch.isdigit():
                driver.press_keycode(int(ch) + 7)  # KEYCODE_0=7, KEYCODE_1=8, etc
            time.sleep(0.2)

        time.sleep(1)
        print("  逐字输入完成")
        check_password_state()
    except Exception as e:
        print(f"  失败: {e}")

finally:
    DriverFactory.quit_driver()
    print("\nDriver 已关闭")
