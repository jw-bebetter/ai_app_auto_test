"""调试脚本：用 ADB shell tap 模拟点击密码区域，再尝试输入"""
import os
import sys
import time
import subprocess
import re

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

def adb_cmd(*args):
    return subprocess.run(
        [adb, "-s", DEVICE] + list(args),
        capture_output=True, text=True, timeout=15, encoding='utf-8', errors='replace'
    )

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
    print(f"  [{label}] 密码占位: {has_placeholder}, EditText数: {count}, 键盘: {kb}")
    if count > 1:
        edits = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
        for i, et in enumerate(edits):
            t = et.get_attribute("text") or ""
            h = et.get_attribute("hint") or ""
            p = et.get_attribute("password") or ""
            print(f"    EditText[{i}]: text='{t}', hint='{h}', pwd='{p}'")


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

    # 2. 点击密码登录 Tab
    print("=== 2. 点击密码登录 ===")
    tab = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("密码登录")')
    tab.click()
    time.sleep(2)
    print("OK")

    # 3. 用 ADB tap 点击手机号输入框区域 (bounds [236,594][818,650], center ~527,622)
    print("=== 3. ADB tap 点击手机号区域 ===")
    adb_cmd("shell", "input", "tap", "527", "622")
    time.sleep(1)
    check_state("ADB tap手机号")

    # 4. 用 ADB 输入手机号
    print("=== 4. ADB 输入手机号 ===")
    adb_cmd("shell", "input", "text", "13686805851")
    time.sleep(2)
    check_state("ADB输入手机号后")

    # 5. 用 ADB tap 点击密码区域 (bounds [56,686][844,782], center ~450,734)
    print("\n=== 5. ADB tap 点击密码区域 ===")
    adb_cmd("shell", "input", "tap", "450", "734")
    time.sleep(2)
    check_state("ADB tap密码后")

    # 6. 再用 ADB 输入密码
    print("=== 6. ADB 输入密码 ===")
    adb_cmd("shell", "input", "text", "A1234567.")
    time.sleep(2)
    check_state("ADB输入密码后")

    # 7. 检查 dumpsys 的焦点信息
    print("\n=== 7. ADB dumpsys 焦点 ===")
    r = adb_cmd("shell", "dumpsys", "window")
    if r.stdout:
        for line in r.stdout.split('\n'):
            if 'mCurrentFocus' in line or 'mFocusedApp' in line:
                print(f"  {line.strip()}")

    # 8. 尝试先双击密码区域再输入
    print("\n=== 8. 双击密码区域 ===")
    adb_cmd("shell", "input", "tap", "450", "734")
    time.sleep(0.3)
    adb_cmd("shell", "input", "tap", "450", "734")
    time.sleep(2)
    check_state("双击密码后")

    # 9. 尝试点击密码区域左边（cursor位置附近 [82,688]）
    print("\n=== 9. 点击 cursor 位置 (82, 734) ===")
    adb_cmd("shell", "input", "tap", "82", "734")
    time.sleep(2)
    check_state("点击cursor后")

    # 10. Dump 完整页面源码用于分析
    print("\n=== 10. 保存最终页面源码 ===")
    source = driver.page_source
    with open(os.path.join(PROJECT_ROOT, "final_debug_source.xml"), "w", encoding="utf-8") as f:
        f.write(source)
    print("已保存")

    # 11. 尝试查看所有 clickable 元素
    print("\n=== 11. 所有可点击元素及其文本 ===")
    clickables = driver.find_elements(AppiumBy.XPATH, '//*[@clickable="true"]')
    for i, el in enumerate(clickables):
        cls = el.get_attribute("className") or ""
        text = el.get_attribute("text") or ""
        bounds = el.get_attribute("bounds") or ""
        enabled = el.get_attribute("enabled") or ""
        # Try to get child text
        children_text = ""
        try:
            children = el.find_elements(AppiumBy.XPATH, './/android.widget.TextView')
            children_text = ", ".join([c.text for c in children if c.text])
        except:
            pass
        if text or children_text:
            print(f"  [{i}] {cls} bounds={bounds} text='{text}' children='{children_text}' enabled={enabled}")

finally:
    DriverFactory.quit_driver()
    print("\nDriver 已关闭")
