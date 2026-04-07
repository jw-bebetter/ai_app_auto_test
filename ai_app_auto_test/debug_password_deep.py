"""调试脚本：深入分析密码输入的交互方式"""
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

    # 3. 检查 contexts (是否有 WEBVIEW)
    print("\n=== 3. 检查 Contexts ===")
    contexts = driver.contexts
    print(f"可用 Contexts: {contexts}")
    print(f"当前 Context: {driver.current_context}")

    # 4. 输入手机号
    print("\n=== 4. 输入手机号 ===")
    phone_input = driver.find_element(AppiumBy.XPATH,
        '//android.widget.EditText[contains(@text, "请输入手机号")]')
    phone_input.clear()
    phone_input.send_keys("13686805851")
    time.sleep(1)
    print("OK")

    # 5. 点击密码区域 - 使用坐标点击
    print("\n=== 5. 点击密码区域 (坐标方式) ===")
    # 密码区域 bounds: [56,686][844,782], 中心点约 (450, 734)
    driver.tap([(450, 734)])
    time.sleep(2)
    print("OK - 已坐标点击密码区域")

    # 6. 检查键盘状态
    print("\n=== 6. 检查键盘状态 ===")
    try:
        keyboard_shown = driver.is_keyboard_shown()
        print(f"键盘是否显示: {keyboard_shown}")
    except Exception as e:
        print(f"检查键盘失败: {e}")

    # 7. 检查页面源码 - 密码区域变化
    print("\n=== 7. 检查密码区域变化 ===")
    source = driver.page_source

    # 用简单字符串搜索查找关键信息
    import re
    # 找所有 EditText
    edittexts = re.findall(r'<android\.widget\.EditText[^/]*?/>', source)
    print(f"找到 {len(edittexts)} 个 EditText")
    for i, et in enumerate(edittexts):
        text_match = re.search(r'text="([^"]*)"', et)
        hint_match = re.search(r'hint="([^"]*)"', et)
        pwd_match = re.search(r'password="([^"]*)"', et)
        focused_match = re.search(r'focused="([^"]*)"', et)
        print(f"  [{i}] text='{text_match.group(1) if text_match else ''}', "
              f"hint='{hint_match.group(1) if hint_match else ''}', "
              f"password='{pwd_match.group(1) if pwd_match else ''}', "
              f"focused='{focused_match.group(1) if focused_match else ''}'")

    # 找密码相关文本
    pwd_elements = re.findall(r'text="[^"]*密码[^"]*"', source)
    print(f"\n包含'密码'的文本: {pwd_elements}")

    # 8. 尝试切换到 WEBVIEW context（如果存在）
    if len(contexts) > 1:
        for ctx in contexts:
            if 'WEBVIEW' in ctx:
                print(f"\n=== 8. 切换到 {ctx} ===")
                driver.switch_to.context(ctx)
                time.sleep(1)
                # 在 WEBVIEW 中查找密码输入框
                try:
                    pwd_inputs = driver.find_elements(AppiumBy.CSS_SELECTOR, 'input[type="password"]')
                    print(f"找到 {len(pwd_inputs)} 个 password input")
                    for pi in pwd_inputs:
                        print(f"  input: placeholder='{pi.get_attribute('placeholder')}'")
                        pi.send_keys("A1234567.")
                        print("  已输入密码!")
                except Exception as e:
                    print(f"  WEBVIEW 查找失败: {e}")
                finally:
                    driver.switch_to.context('NATIVE_APP')
                break
    else:
        print("\n=== 8. 没有 WEBVIEW context，尝试其他方式 ===")
        # 尝试方式 A: 使用 Actions 在密码区域输入
        print("尝试 Action 方式输入...")
        try:
            from selenium.webdriver.common.action_chains import ActionChains
            from selenium.webdriver.common.keys import Keys
            actions = ActionChains(driver)
            actions.send_keys("A1234567.")
            actions.perform()
            time.sleep(1)
            print("Actions send_keys 完成")
        except Exception as e:
            print(f"Actions 方式失败: {e}")

        # 尝试方式 B: 使用 mobile: type
        print("\n尝试 mobile:type 方式...")
        try:
            driver.execute_script('mobile: type', {'text': 'A1234567.'})
            time.sleep(1)
            print("mobile:type 完成")
        except Exception as e:
            print(f"mobile:type 失败: {e}")

        # 检查结果
        time.sleep(1)
        source2 = driver.page_source
        pwd_still = '请输入密码' in source2
        print(f"\n密码占位符是否仍在: {pwd_still}")

        # 检查登录按钮
        try:
            login_parent = driver.find_element(AppiumBy.XPATH,
                '//android.widget.TextView[@text="登录"]/parent::android.view.ViewGroup')
            print(f"登录按钮 enabled: {login_parent.get_attribute('enabled')}")
        except:
            pass

finally:
    DriverFactory.quit_driver()
    print("\nDriver 已关闭")
