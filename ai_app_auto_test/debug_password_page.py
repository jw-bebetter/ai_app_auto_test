"""调试脚本：获取密码登录页的页面源码，分析元素定位"""
import os
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

os.environ["ANDROID_HOME"] = r"D:\SDK"
os.environ["ANDROID_SDK_ROOT"] = r"D:\SDK"

from utils import load_config
from utils.driver_factory import DriverFactory
from appium.webdriver.common.appiumby import AppiumBy
import subprocess

config = load_config()

# ADB connect
adb = os.path.join(os.environ["ANDROID_HOME"], "platform-tools", "adb.exe")
subprocess.run([adb, "connect", "127.0.0.1:62025"], capture_output=True, timeout=10)

# Start driver
DriverFactory.start_appium_server()
driver = DriverFactory.create_driver(config)

try:
    time.sleep(5)
    print("=== 第1步：点击同意 ===")
    try:
        agree = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("同意")')
        agree.click()
        print("已点击同意")
        time.sleep(3)
    except Exception as e:
        print(f"未找到同意按钮: {e}")

    print("\n=== 第2步：点击密码登录 Tab ===")
    try:
        tab = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("密码登录")')
        tab.click()
        print("已点击密码登录")
        time.sleep(2)
    except Exception as e:
        print(f"未找到密码登录: {e}")

    print("\n=== 第3步：Dump 页面源码 ===")
    source = driver.page_source
    dump_path = os.path.join(PROJECT_ROOT, "password_page_source.xml")
    with open(dump_path, "w", encoding="utf-8") as f:
        f.write(source)
    print(f"页面源码已保存: {dump_path}")

    # 查找所有 EditText
    print("\n=== 所有 EditText 元素 ===")
    edits = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
    for i, el in enumerate(edits):
        text = el.get_attribute("text") or ""
        hint = el.get_attribute("hint") or ""
        res_id = el.get_attribute("resourceId") or ""
        pwd = el.get_attribute("password") or ""
        print(f"  EditText[{i}]: text='{text}', hint='{hint}', resourceId='{res_id}', password='{pwd}'")

finally:
    DriverFactory.quit_driver()
    print("\nDriver 已关闭")
