"""调试脚本：输入手机号后点击密码区域，分析密码输入框的真实元素"""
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
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import subprocess

config = load_config()

adb = os.path.join(os.environ["ANDROID_HOME"], "platform-tools", "adb.exe")
subprocess.run([adb, "connect", "127.0.0.1:62025"], capture_output=True, timeout=10)

DriverFactory.start_appium_server()
driver = DriverFactory.create_driver(config)

try:
    time.sleep(5)

    # 1. 点击同意
    print("=== 点击同意 ===")
    try:
        agree = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("同意")')
        agree.click()
        time.sleep(3)
        print("OK")
    except Exception as e:
        print(f"跳过: {e}")

    # 2. 点击密码登录
    print("=== 点击密码登录 ===")
    tab = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("密码登录")')
    tab.click()
    time.sleep(2)
    print("OK")

    # 3. 输入手机号
    print("=== 输入手机号 ===")
    phone_input = driver.find_element(AppiumBy.XPATH, '//android.widget.EditText[contains(@text, "请输入手机号")]')
    phone_input.clear()
    phone_input.send_keys("13686805851")
    time.sleep(1)
    print("OK")

    # 4. 点击密码区域（ViewGroup that contains "请输入密码" text）
    print("=== 点击密码区域 ===")
    # 定位包含"请输入密码"文本的可点击ViewGroup
    pwd_area = driver.find_element(AppiumBy.XPATH,
        '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]'
    )
    pwd_area.click()
    time.sleep(2)
    print("OK - 已点击密码区域")

    # 5. Dump 页面源码看密码区域变成了什么
    print("\n=== Dump 点击后的页面源码 ===")
    source = driver.page_source
    dump_path = os.path.join(PROJECT_ROOT, "password_focused_source.xml")
    with open(dump_path, "w", encoding="utf-8") as f:
        f.write(source)
    print(f"页面源码已保存: {dump_path}")

    # 6. 查找所有 EditText
    print("\n=== 所有 EditText 元素 ===")
    edits = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
    for i, el in enumerate(edits):
        text = el.get_attribute("text") or ""
        hint = el.get_attribute("hint") or ""
        res_id = el.get_attribute("resourceId") or ""
        pwd = el.get_attribute("password") or ""
        focused = el.get_attribute("focused") or ""
        print(f"  EditText[{i}]: text='{text}', hint='{hint}', password='{pwd}', focused='{focused}'")

    # 7. 查找所有 focused 元素
    print("\n=== 当前焦点元素 ===")
    try:
        focused = driver.find_elements(AppiumBy.XPATH, '//*[@focused="true"]')
        for i, el in enumerate(focused):
            cls = el.get_attribute("className") or el.tag_name
            text = el.get_attribute("text") or ""
            pwd = el.get_attribute("password") or ""
            print(f"  Focused[{i}]: class='{cls}', text='{text}', password='{pwd}'")
    except Exception as e:
        print(f"  查找失败: {e}")

finally:
    DriverFactory.quit_driver()
    print("\nDriver 已关闭")
