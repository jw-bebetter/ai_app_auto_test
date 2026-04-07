from appium import webdriver
from appium.webdriver.common.appiumby import AppiumBy
from appium.options.android import UiAutomator2Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


# 使用新的 Options API（兼容 Selenium 4.10+）
options = UiAutomator2Options()
options.platform_name = "Android"
options.platform_version = "9"
options.device_name = "127.0.0.1:62025"
options.app_package = "com.kdcloudapp"
options.app_activity = "com.kdcloudapp.StartActivity"
options.no_reset = True
options.auto_grant_permissions = True
options.new_command_timeout = 300
options.app_wait_duration = 30000

# 1. 连接Appium Server
driver = webdriver.Remote(
    command_executor="http://127.0.0.1:4723",
    options=options
)

# 2. 导出页面源码进行调试
import time
time.sleep(8)  # 等待页面完全加载

page_source = driver.page_source
with open("d:/qoder_workspace/app_automation/debug_page_source.xml", "w", encoding="utf-8") as f:
    f.write(page_source)
print("页面源码已导出到 debug_page_source.xml")

# 打印包含"返回"或"设置"的元素
import re
texts = re.findall(r'text="([^"]*)"', page_source)
print("\n页面中的文本元素:")
for t in texts:  # 打印所有
    if t.strip():
        print(f"  - {t}")

# 3. 定位设置按钮（返回旧版右边的 ViewGroup）
wait = WebDriverWait(driver, 10)
settings_btn = wait.until(
    EC.presence_of_element_located((
        AppiumBy.XPATH,
        "//*[@text='返回旧版']/parent::android.view.ViewGroup/following-sibling::android.view.ViewGroup"
    ))
)
print(f"\n找到设置按钮: {settings_btn.get_attribute('bounds')}")


settings_btn.click()
# 4. 点击设置（使用坐标点击，避免 UiAutomator2 崩溃）
# bounds=[804,94][868,158]，中心点约 (836, 126)
# driver.tap([(836, 126)])
print("已点击设置按钮")

time.sleep(2)

# 5. 关闭会话
driver.quit()