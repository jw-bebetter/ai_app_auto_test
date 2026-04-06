"""调试脚本：performEditorAction + 查看密码区域真实结构"""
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

def adb_shell(*args):
    return subprocess.run(
        [adb, "-s", DEVICE, "shell"] + list(args),
        capture_output=True, text=True, timeout=15, encoding='utf-8', errors='replace'
    )

subprocess.run([adb, "connect", DEVICE], capture_output=True, timeout=10)

DriverFactory.start_appium_server()
driver = DriverFactory.create_driver(config)


def check_state(label):
    source = driver.page_source
    has_placeholder = source.count('请输入密码')
    count = len(re.findall(r'<android\.widget\.EditText', source))
    try:
        kb = driver.is_keyboard_shown()
    except:
        kb = "?"
    print(f"  [{label}] '请输入密码'出现: {has_placeholder}次, EditText数: {count}, 键盘: {kb}")
    if count > 1:
        edits = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.EditText")
        for i, et in enumerate(edits):
            t = et.get_attribute("text") or ""
            h = et.get_attribute("hint") or ""
            p = et.get_attribute("password") or ""
            f = et.get_attribute("focused") or ""
            print(f"    EditText[{i}]: text='{t}', hint='{h}', pwd='{p}', focused='{f}'")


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
    check_state("初始")

    # 3. 点击手机号并输入
    print("\n=== 3. 输入手机号 ===")
    phone = driver.find_element(AppiumBy.XPATH, '//android.widget.EditText')
    phone.click()
    time.sleep(0.5)
    phone.clear()
    phone.send_keys("13686805851")
    time.sleep(1)
    print("OK")

    # 4. performEditorAction next
    print("\n=== 4. performEditorAction('next') ===")
    try:
        driver.execute_script('mobile: performEditorAction', {'action': 'next'})
        time.sleep(2)
        check_state("next后")
    except Exception as e:
        print(f"  失败: {e}")

    # 5. performEditorAction go
    print("\n=== 5. performEditorAction('go') ===")
    # 先重新聚焦手机号
    phone2 = driver.find_element(AppiumBy.XPATH, '//android.widget.EditText')
    phone2.click()
    time.sleep(0.5)
    try:
        driver.execute_script('mobile: performEditorAction', {'action': 'go'})
        time.sleep(2)
        check_state("go后")
    except Exception as e:
        print(f"  失败: {e}")

    # 6. 使用 press_keycode DPAD_DOWN(20) 模拟方向键下
    print("\n=== 6. DPAD_DOWN 移动焦点 ===")
    phone3 = driver.find_element(AppiumBy.XPATH, '//android.widget.EditText')
    phone3.click()
    time.sleep(0.5)
    driver.press_keycode(20)  # KEYCODE_DPAD_DOWN
    time.sleep(2)
    check_state("DPAD_DOWN后")

    # 7. 检查密码区域的内部结构 - 特别是 input-type
    print("\n=== 7. 密码区域的所有属性 ===")
    try:
        pwd_vg = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]')
        attrs = ['className', 'text', 'resourceId', 'clickable', 'focusable', 'focused',
                 'enabled', 'scrollable', 'bounds', 'selected', 'checked', 'long-clickable',
                 'content-desc', 'package']
        for attr in attrs:
            val = pwd_vg.get_attribute(attr)
            if val and val != 'false' and val != '':
                print(f"  {attr}: {val}")

        # 检查所有子元素
        print("\n  子元素:")
        children = pwd_vg.find_elements(AppiumBy.XPATH, './/*')
        for i, ch in enumerate(children):
            cls = ch.get_attribute("className") or ch.tag_name
            text = ch.get_attribute("text") or ""
            clickable = ch.get_attribute("clickable") or ""
            bounds = ch.get_attribute("bounds") or ""
            if text or clickable == "true":
                print(f"    [{i}] {cls}: text='{text}', clickable={clickable}, bounds={bounds}")
    except Exception as e:
        print(f"  失败: {e}")

    # 8. 尝试用 set_value (Appium 特有) 直接设置值
    print("\n=== 8. 尝试 set_value ===")
    try:
        pwd_vg2 = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]')
        driver.execute_script('mobile: setValue', {'elementId': pwd_vg2.id, 'text': 'A1234567.'})
        time.sleep(1)
        check_state("setValue后")
    except Exception as e:
        print(f"  set_value 失败: {e}")

    # 9. 尝试用 mobile: type 在点击密码区域后
    print("\n=== 9. 点击密码区域 + mobile: type ===")
    try:
        pwd_vg3 = driver.find_element(AppiumBy.XPATH,
            '//android.widget.TextView[@text="请输入密码"]/ancestor::android.view.ViewGroup[@clickable="true"][1]')
        pwd_vg3.click()
        time.sleep(1)
        # 使用 pressKey 模拟键盘输入
        driver.execute_script('mobile: type', {'text': 'A1234567.'})
        time.sleep(1)
        check_state("type后")
    except Exception as e:
        print(f"  失败: {e}")

    # 10. 检查是否有 android.view.View 类型的元素（可能是 WebView 内元素）
    print("\n=== 10. 检查 android.view.View 元素 ===")
    views = driver.find_elements(AppiumBy.CLASS_NAME, "android.view.View")
    print(f"  找到 {len(views)} 个 android.view.View 元素")
    for i, v in enumerate(views):
        text = v.get_attribute("text") or ""
        if text:
            print(f"    [{i}] text='{text}'")

finally:
    DriverFactory.quit_driver()
    print("\nDriver 已关闭")
