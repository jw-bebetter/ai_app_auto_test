"""辅助脚本：点击同意后抓取登录表单页面"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("ANDROID_HOME", r"D:\SDK")
os.environ.setdefault("ANDROID_SDK_ROOT", r"D:\SDK")

from appium.webdriver.common.appiumby import AppiumBy
from utils import load_config
from utils.driver_factory import DriverFactory

config = load_config()
driver = DriverFactory.create_driver(config)
time.sleep(3)

# 点击同意
try:
    agree = driver.find_element(AppiumBy.ANDROID_UIAUTOMATOR, 'new UiSelector().text("同意")')
    agree.click()
    print("已点击【同意】")
except Exception as e:
    print(f"未找到同意按钮（可能已跳过）: {e}")

time.sleep(8)

# 截图
driver.save_screenshot("screenshots/after_agree.png")
print("截图已保存: screenshots/after_agree.png")

# 保存 page_source
source = driver.page_source
with open("screenshots/after_agree_source.xml", "w", encoding="utf-8") as f:
    f.write(source)
print("page_source 已保存")
print(f"当前 Activity: {driver.current_activity}")

driver.quit()
