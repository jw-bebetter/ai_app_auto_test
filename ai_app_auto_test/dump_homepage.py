"""快速 dump 已登录首页的页面源码"""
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
    source = driver.page_source
    path = os.path.join(PROJECT_ROOT, "homepage_source.xml")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    print(f"Saved: {path}")

    # 查找所有有文本的 TextView
    print("\n=== 所有有文本的 TextView ===")
    tvs = driver.find_elements(AppiumBy.CLASS_NAME, "android.widget.TextView")
    for i, tv in enumerate(tvs):
        text = tv.get_attribute("text") or ""
        if text.strip():
            bounds = tv.get_attribute("bounds") or ""
            clickable = tv.get_attribute("clickable") or ""
            print(f"  [{i}] text='{text}' bounds={bounds} clickable={clickable}")

finally:
    DriverFactory.quit_driver()
