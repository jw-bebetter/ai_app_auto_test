"""调试脚本：修改 UiAutomator2 设置显示隐藏元素"""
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

subprocess.run([adb, "connect", DEVICE], capture_output=True, timeout=10)

DriverFactory.start_appium_server()
driver = DriverFactory.create_driver(config)

try:
    time.sleep(5)

    # 查看当前 settings
    print("=== 当前 UiAutomator2 Settings ===")
    settings = driver.get_settings()
    for k, v in settings.items():
        print(f"  {k}: {v}")

    # 修改设置：显示不可见元素、启用多窗口
    print("\n=== 修改 Settings ===")
    driver.update_settings({
        'allowInvisibleElements': True,
        'enableMultiWindows': True,
        'includeExtrasInPageSource': True,
    })
    print("Settings updated")

    # 1. 点击同意
    print("\n=== 1. Agree ===")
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

    # 3. 检查有多少 EditText（修改设置后）
    print("\n=== 3. 检查 EditText 数量 (设置修改后) ===")
    source = driver.page_source
    edittext_count = len(re.findall(r'<android\.widget\.EditText', source))
    print(f"EditText 数量: {edittext_count}")

    # 查找所有 EditText
    edits = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
    print(f"find_elements 找到: {len(edits)} 个 EditText")
    for i, et in enumerate(edits):
        t = et.get_attribute("text") or ""
        h = et.get_attribute("hint") or ""
        p = et.get_attribute("password") or ""
        d = et.get_attribute("displayed") or ""
        bounds = et.get_attribute("bounds") or ""
        print(f"  [{i}] text='{t}', hint='{h}', pwd='{p}', displayed='{d}', bounds={bounds}")

    # 保存修改后的页面源码
    with open(os.path.join(PROJECT_ROOT, "settings_modified_source.xml"), "w", encoding="utf-8") as f:
        f.write(source)
    print("Page source saved")

    # 4. 搜索密码相关的元素（扩大搜索范围）
    print("\n=== 4. 搜索密码相关元素 ===")
    # 找所有包含 password 属性为 true 的元素
    pwd_elements = driver.find_elements(AppiumBy.XPATH, '//*[@password="true"]')
    print(f"password=true 的元素: {len(pwd_elements)}")
    for i, el in enumerate(pwd_elements):
        cls = el.get_attribute("className") or ""
        text = el.get_attribute("text") or ""
        bounds = el.get_attribute("bounds") or ""
        print(f"  [{i}] {cls}: text='{text}', bounds={bounds}")

    # 找 bounds 在密码区域范围内的所有元素（y: 686-782）
    print("\n密码区域范围内的元素:")
    all_elements = driver.find_elements(AppiumBy.XPATH, '//*')
    for el in all_elements:
        try:
            bounds = el.get_attribute("bounds") or ""
            if not bounds:
                continue
            # Parse bounds like [56,686][844,782]
            m = re.match(r'\[(\d+),(\d+)\]\[(\d+),(\d+)\]', bounds)
            if m:
                y1, y2 = int(m.group(2)), int(m.group(4))
                if 680 <= y1 <= 790 or 680 <= y2 <= 790:
                    cls = el.get_attribute("className") or ""
                    text = el.get_attribute("text") or ""
                    clickable = el.get_attribute("clickable") or ""
                    focusable = el.get_attribute("focusable") or ""
                    displayed = el.get_attribute("displayed") or ""
                    itype = el.get_attribute("input-type") or ""
                    print(f"  {cls} bounds={bounds} text='{text}' click={clickable} focus={focusable} disp={displayed} input-type='{itype}'")
        except:
            continue

    # 5. 输入手机号后再检查
    print("\n=== 5. 输入手机号后检查 ===")
    phone = driver.find_element(AppiumBy.XPATH, '//android.widget.EditText')
    phone.click()
    phone.clear()
    phone.send_keys("13686805851")
    time.sleep(2)

    # 点击密码区域
    pwd_area = driver.find_element(AppiumBy.XPATH,
        '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]')
    pwd_area.click()
    time.sleep(2)

    # 再次检查
    source2 = driver.page_source
    edittext_count2 = len(re.findall(r'<android\.widget\.EditText', source2))
    print(f"点击密码区域后 EditText 数量: {edittext_count2}")

    edits2 = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
    print(f"find_elements: {len(edits2)}")
    for i, et in enumerate(edits2):
        t = et.get_attribute("text") or ""
        h = et.get_attribute("hint") or ""
        p = et.get_attribute("password") or ""
        f = et.get_attribute("focused") or ""
        bounds = et.get_attribute("bounds") or ""
        print(f"  [{i}] text='{t}', hint='{h}', pwd='{p}', focused='{f}', bounds={bounds}")

    # 保存
    with open(os.path.join(PROJECT_ROOT, "after_pwd_click_settings.xml"), "w", encoding="utf-8") as f:
        f.write(source2)

    # 6. 尝试 replaceElementValue
    print("\n=== 6. mobile: replaceElementValue ===")
    try:
        pwd_area2 = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]')
        driver.execute_script('mobile: replaceElementValue', {
            'elementId': pwd_area2.id,
            'text': 'A1234567.'
        })
        time.sleep(1)
        source3 = driver.page_source
        print(f"  placeholder still: {'请输入密码' in source3}")
    except Exception as e:
        err_str = str(e)
        if len(err_str) > 200:
            err_str = err_str[:200] + "..."
        print(f"  FAIL: {err_str}")

finally:
    DriverFactory.quit_driver()
    print("\nDriver closed")
