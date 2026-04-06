"""辅助脚本：清除APP数据后重启，抓取登录页面元素"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("ANDROID_HOME", r"D:\SDK")
os.environ.setdefault("ANDROID_SDK_ROOT", r"D:\SDK")

from utils import load_config
from utils.driver_factory import DriverFactory

config = load_config()
driver = DriverFactory.create_driver(config)

# 清除APP数据并重启
print("清除APP数据...")
driver.execute_script("mobile: clearApp", {"appId": "com.kdcloudapp"})
time.sleep(1)

print("重新启动APP...")
driver.activate_app("com.kdcloudapp")
time.sleep(8)  # 等待APP启动和加载

# 截图
driver.save_screenshot("screenshots/login_page.png")
print("截图已保存: screenshots/login_page.png")

# 保存 page_source
source = driver.page_source
with open("screenshots/login_page_source.xml", "w", encoding="utf-8") as f:
    f.write(source)
print("page_source 已保存: screenshots/login_page_source.xml")
print(f"当前 Activity: {driver.current_activity}")

driver.quit()
