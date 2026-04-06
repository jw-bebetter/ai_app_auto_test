"""调试脚本：尝试从手机号输入框跳转 + mobile:shell + 点击后检查键盘"""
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


def check_state(label):
    source = driver.page_source
    has_placeholder = '请输入密码' in source
    try:
        lp = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="登录"]/parent::android.view.ViewGroup')
        enabled = lp.get_attribute('enabled')
    except:
        enabled = "?"
    try:
        kb = driver.is_keyboard_shown()
    except:
        kb = "?"
    print(f"  [{label}] 密码占位符: {has_placeholder}, 登录enabled: {enabled}, 键盘: {kb}")
    # Count EditText
    import re
    count = len(re.findall(r'<android\.widget\.EditText', source))
    print(f"  [{label}] EditText 数量: {count}")
    if count > 1:
        edits = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
        for i, et in enumerate(edits):
            t = et.get_attribute("text") or ""
            h = et.get_attribute("hint") or ""
            p = et.get_attribute("password") or ""
            f = et.get_attribute("focused") or ""
            print(f"    EditText[{i}]: text='{t}', hint='{h}', pwd='{p}', focused='{f}'")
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

    # 3. 输入手机号 (不隐藏键盘)
    print("=== 3. 输入手机号 ===")
    phone_input = driver.find_element(AppiumBy.XPATH,
        '//android.widget.EditText[contains(@text, "请输入手机号")]')
    phone_input.click()
    time.sleep(0.5)
    phone_input.clear()
    phone_input.send_keys("13686805851")
    time.sleep(1)
    print("OK - 手机号已输入")
    check_state("手机号输入后")

    # === 方式F: 从手机号按 Tab (keycode 61) 跳转 ===
    print("\n=== 方式F: 按 KEYCODE_TAB(61) 跳转 ===")
    driver.press_keycode(61)  # KEYCODE_TAB
    time.sleep(2)
    check_state("Tab后")

    # === 方式G: 按 Enter/Next (keycode 66) 跳转 ===
    print("\n=== 方式G: 按回车(ENTER) 再检查 ===")
    # 先回到手机号
    phone_input2 = driver.find_element(AppiumBy.XPATH, '//android.widget.EditText')
    phone_input2.click()
    time.sleep(0.5)
    driver.press_keycode(66)  # KEYCODE_ENTER
    time.sleep(2)
    check_state("Enter后")

    # === 方式H: 使用 Appium mobile: shell 命令 ===
    print("\n=== 方式H: mobile:shell input ===")
    # 先点击密码区域
    pwd_vg = driver.find_element(AppiumBy.XPATH,
        '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]')
    pwd_vg.click()
    time.sleep(1)
    try:
        result = driver.execute_script('mobile: shell', {
            'command': 'input',
            'args': ['text', 'A1234567.']
        })
        print(f"  mobile:shell result: {result}")
        time.sleep(1)
        check_state("mobile:shell后")
    except Exception as e:
        print(f"  mobile:shell 失败: {e}")

    # === 方式I: dumpsys 检查当前焦点窗口 ===
    print("\n=== 方式I: 检查焦点窗口 ===")
    r = subprocess.run(
        [adb, "-s", "127.0.0.1:62025", "shell", "dumpsys", "window", "windows"],
        capture_output=True, text=True, timeout=10
    )
    for line in r.stdout.split('\n'):
        if 'mCurrentFocus' in line or 'mFocusedApp' in line:
            print(f"  {line.strip()}")

    # === 方式J: 检查 input method 状态 ===
    print("\n=== 方式J: 检查输入法状态 ===")
    r2 = subprocess.run(
        [adb, "-s", "127.0.0.1:62025", "shell", "dumpsys", "input_method"],
        capture_output=True, text=True, timeout=10
    )
    for line in r2.stdout.split('\n'):
        if 'mServedView' in line or 'mActive' in line or 'mInputShown' in line:
            print(f"  {line.strip()}")

    # === 方式K: W3C Actions 点击密码区域 ===
    print("\n=== 方式K: W3C Actions 点击密码 TextView 本身 ===")
    try:
        pwd_tv = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="请输入密码"]')
        # 获取 bounds
        bounds = pwd_tv.get_attribute("bounds")
        print(f"  密码 TextView bounds: {bounds}")
        # 直接 click 这个 TextView
        pwd_tv.click()
        time.sleep(2)
        check_state("点击TextView后")

        # 再试一次 ADB input
        subprocess.run(
            [adb, "-s", "127.0.0.1:62025", "shell", "input", "text", "A1234567."],
            capture_output=True, timeout=10)
        time.sleep(1)
        check_state("ADB input后")

    except Exception as e:
        print(f"  失败: {e}")

finally:
    DriverFactory.quit_driver()
    print("\nDriver 已关闭")
