"""调试脚本：剪贴板粘贴 + clickGesture + longClickGesture"""
import os
import sys
import time
import subprocess
import re
import base64

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

os.environ["ANDROID_HOME"] = r"D:\SDK"
os.environ["ANDROID_SDK_ROOT"] = r"D:\SDK"

from utils import load_config
from utils.driver_factory import DriverFactory
from appium.webdriver.common.appiumby import AppiumBy

config = load_config()
adb = os.path.join(os.environ["ANDROID_HOME"], "platform-tools", "adb.exe")
DEVICE = "127.0.0.1:62025"

subprocess.run([adb, "connect", DEVICE], capture_output=True, timeout=10)

DriverFactory.start_appium_server()
driver = DriverFactory.create_driver(config)


def check_state(label):
    source = driver.page_source
    has_placeholder = '请输入密码' in source
    count = len(re.findall(r'<android\.widget\.EditText', source))
    try:
        kb = driver.is_keyboard_shown()
    except:
        kb = "?"
    print(f"  [{label}] placeholder: {has_placeholder}, EditText: {count}, keyboard: {kb}")
    if count > 1:
        edits = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
        for i, et in enumerate(edits):
            t = et.get_attribute("text") or ""
            h = et.get_attribute("hint") or ""
            p = et.get_attribute("password") or ""
            f = et.get_attribute("focused") or ""
            print(f"    [{i}] text='{t}', hint='{h}', pwd='{p}', focused='{f}'")


try:
    time.sleep(5)

    # 1. 点击同意
    print("=== 1. Agree ===")
    try:
        agree = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("同意")')
        agree.click()
        time.sleep(3)
    except:
        pass
    print("OK")

    # 2. 点击密码登录
    print("=== 2. Password Login Tab ===")
    tab = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("密码登录")')
    tab.click()
    time.sleep(2)
    print("OK")

    # 3. 输入手机号
    print("=== 3. Phone ===")
    phone = driver.find_element(AppiumBy.XPATH, '//android.widget.EditText')
    phone.click()
    phone.clear()
    phone.send_keys("13686805851")
    time.sleep(1)
    try:
        driver.hide_keyboard()
    except:
        pass
    time.sleep(1)
    print("OK")

    # === 方式 L: mobile: clickGesture 精确点击密码区域 ===
    print("\n=== L: mobile: clickGesture ===")
    try:
        driver.execute_script('mobile: clickGesture', {
            'x': 400, 'y': 734, 'duration': 200
        })
        time.sleep(2)
        check_state("clickGesture")
    except Exception as e:
        print(f"  FAIL: {e}")

    # === 方式 M: mobile: longClickGesture 长按密码区域 ===
    print("\n=== M: mobile: longClickGesture ===")
    try:
        driver.execute_script('mobile: longClickGesture', {
            'x': 400, 'y': 734, 'duration': 2000
        })
        time.sleep(2)
        check_state("longClick")
        # 保存长按后页面源码
        src = driver.page_source
        with open(os.path.join(PROJECT_ROOT, "after_longclick_pwd.xml"), "w", encoding="utf-8") as f:
            f.write(src)
        print("  (page source saved)")
    except Exception as e:
        print(f"  FAIL: {e}")

    # === 方式 N: 剪贴板粘贴 ===
    print("\n=== N: Clipboard paste ===")
    try:
        # 设置剪贴板
        pwd_b64 = base64.b64encode("A1234567.".encode()).decode()
        driver.execute_script('mobile: setClipboard', {
            'content': pwd_b64,
            'contentType': 'plaintext'
        })
        print("  clipboard set")

        # 点击密码区域
        driver.execute_script('mobile: clickGesture', {
            'x': 400, 'y': 734, 'duration': 200
        })
        time.sleep(1)

        # Ctrl+V 粘贴 (KEYCODE_V=50, META_CTRL_ON=4096)
        driver.press_keycode(50, 4096)
        time.sleep(1)
        check_state("paste_ctrlv")

        # 如果没用，试 Shift+Insert (KEYCODE_INSERT=124, META_SHIFT_ON=1)
        driver.press_keycode(124, 1)
        time.sleep(1)
        check_state("paste_shift_insert")

    except Exception as e:
        print(f"  FAIL: {e}")

    # === 方式 O: 双击密码区域 ===
    print("\n=== O: mobile: doubleClickGesture ===")
    try:
        driver.execute_script('mobile: doubleClickGesture', {
            'x': 400, 'y': 734
        })
        time.sleep(2)
        check_state("doubleClick")
    except Exception as e:
        print(f"  FAIL: {e}")

    # === 方式 P: 点击密码区域后立即 pressKey 输入 ===
    print("\n=== P: clickGesture + immediate pressKey ===")
    try:
        driver.execute_script('mobile: clickGesture', {
            'x': 400, 'y': 734, 'duration': 200
        })
        time.sleep(0.3)
        # 立即发送按键
        # A: keycode=29, metaState=META_SHIFT_LEFT_ON(64)
        driver.execute_script('mobile: pressKey', {'keycode': 29, 'metastate': 64})
        time.sleep(0.1)
        for ch in "1234567":
            driver.execute_script('mobile: pressKey', {'keycode': int(ch) + 7})
            time.sleep(0.1)
        # . (PERIOD): keycode=56
        driver.execute_script('mobile: pressKey', {'keycode': 56})
        time.sleep(1)
        check_state("pressKey_after_click")
    except Exception as e:
        print(f"  FAIL: {e}")

    # === 方式 Q: 尝试用 UiObject2 findObject + setText via shell ===
    print("\n=== Q: UiAutomator2 shell approach ===")
    try:
        # 用 adb 检查是否有隐藏的 EditText
        r = subprocess.run(
            [adb, "-s", DEVICE, "shell", "uiautomator", "dump", "/sdcard/ui.xml"],
            capture_output=True, text=True, timeout=15, encoding='utf-8', errors='replace'
        )
        print(f"  uiautomator dump: {r.stdout.strip()}")
        r2 = subprocess.run(
            [adb, "-s", DEVICE, "shell", "cat", "/sdcard/ui.xml"],
            capture_output=True, text=True, timeout=15, encoding='utf-8', errors='replace'
        )
        if r2.stdout:
            # 搜索所有 EditText 和密码相关
            edittext_count = r2.stdout.count('class="android.widget.EditText"')
            pwd_count = r2.stdout.count('请输入密码')
            password_true = r2.stdout.count('password="true"')
            print(f"  uiautomator: EditText={edittext_count}, '请输入密码'={pwd_count}, password=true={password_true}")
            
            # 保存
            with open(os.path.join(PROJECT_ROOT, "uiautomator_dump.xml"), "w", encoding="utf-8") as f:
                f.write(r2.stdout)
            print("  (uiautomator dump saved)")
    except Exception as e:
        print(f"  FAIL: {e}")

finally:
    DriverFactory.quit_driver()
    print("\nDriver closed")
