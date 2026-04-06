"""调试脚本：验证 ADB input text 方式输入密码"""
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
    phone_input = driver.find_element(AppiumBy.XPATH, '//android.widget.EditText[contains(@text, "请输入手机号")]')
    phone_input.clear()
    phone_input.send_keys("13686805851")
    time.sleep(1)
    print("OK")

    # 4. 点击密码区域
    print("=== 4. 点击密码区域 ===")
    pwd_area = driver.find_element(AppiumBy.XPATH,
        '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]'
    )
    pwd_area.click()
    time.sleep(1)
    print("OK - 已点击密码区域")

    # 5. 使用 ADB input text 输入密码
    print("=== 5. 使用 ADB 输入密码 ===")
    result = subprocess.run(
        [adb, "-s", "127.0.0.1:62025", "shell", "input", "text", "A1234567."],
        capture_output=True, text=True, timeout=10
    )
    print(f"ADB input result: stdout='{result.stdout.strip()}', stderr='{result.stderr.strip()}'")
    time.sleep(2)

    # 6. Dump 页面源码看密码是否已输入
    print("\n=== 6. 检查密码区域变化 ===")
    source = driver.page_source
    dump_path = os.path.join(PROJECT_ROOT, "after_password_input.xml")
    with open(dump_path, "w", encoding="utf-8") as f:
        f.write(source)
    print(f"页面源码已保存: {dump_path}")

    # 查看密码区域文本
    try:
        pwd_texts = driver.find_elements(AppiumBy.XPATH,
            '//android.widget.TextView[@text="请输入密码"]'
        )
        if pwd_texts:
            print("密码占位符仍然显示 - 密码可能未输入成功")
        else:
            print("密码占位符已消失 - 密码可能已输入成功")
    except:
        pass

    # 检查登录按钮状态
    try:
        login_btn_parent = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="登录"]/parent::android.view.ViewGroup'
        )
        enabled = login_btn_parent.get_attribute("enabled")
        print(f"登录按钮 enabled: {enabled}")
    except Exception as e:
        print(f"登录按钮查找失败: {e}")

    # 7. 点击登录
    print("\n=== 7. 点击登录 ===")
    try:
        login_btn = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("登录")')
        login_btn.click()
        print("已点击登录")
        time.sleep(10)
    except Exception as e:
        print(f"点击登录失败: {e}")

    # 8. 检查登录后状态
    print("\n=== 8. 登录后页面状态 ===")
    source = driver.page_source
    dump_path = os.path.join(PROJECT_ROOT, "after_login_click.xml")
    with open(dump_path, "w", encoding="utf-8") as f:
        f.write(source)
    print(f"登录后页面源码已保存: {dump_path}")

    # 查找关键元素
    texts_to_check = ["体验新版", "首页", "同意", "登录", "密码登录"]
    for t in texts_to_check:
        try:
            els = driver.find_elements(AppiumBy.ANDROID_UIAUTOMATOR, f'new UiSelector().text("{t}")')
            print(f"  文本 '{t}': 找到 {len(els)} 个")
        except:
            print(f"  文本 '{t}': 查找异常")

finally:
    DriverFactory.quit_driver()
    print("\nDriver 已关闭")
