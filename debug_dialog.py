"""调试：长按后 dump 开发者口令弹框的页面结构"""
import os
import sys
import time
import subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("ANDROID_HOME", r"D:\SDK")
os.environ.setdefault("ANDROID_SDK_ROOT", r"D:\SDK")

from utils import load_config
from utils.driver_factory import DriverFactory

config = load_config()
device = config["caps"]["deviceName"]
adb = os.path.join(os.environ["ANDROID_HOME"], "platform-tools", "adb.exe")
subprocess.run([adb, "connect", device], capture_output=True)

DriverFactory.start_appium_server()
driver = DriverFactory.create_driver(config)

try:
    time.sleep(3)

    # 长按右上角
    size = driver.get_window_size()
    x = int(size["width"] * 0.89)
    y = int(size["height"] * 0.06)
    print(f"屏幕: {size['width']}x{size['height']}, 长按: ({x}, {y})")
    driver.execute_script('mobile: longClickGesture', {'x': x, 'y': y, 'duration': 5000})
    time.sleep(2)

    # dump 页面源码
    source = driver.page_source
    with open("debug_dialog_source.xml", "w", encoding="utf-8") as f:
        f.write(source)
    print("页面源码已保存到 debug_dialog_source.xml")

    # 解析关键元素
    import xml.etree.ElementTree as ET
    root = ET.fromstring(source)

    print("\n===== 所有 EditText =====")
    for el in root.iter():
        cls = el.attrib.get("class", "")
        if "EditText" in cls:
            print(f"  class={cls}")
            print(f"    text='{el.attrib.get('text', '')}'")
            print(f"    hint='{el.attrib.get('hint', '')}'")
            print(f"    resource-id='{el.attrib.get('resource-id', '')}'")
            print(f"    bounds={el.attrib.get('bounds', '')}")
            print(f"    focused={el.attrib.get('focused', '')}")
            print(f"    package={el.attrib.get('package', '')}")
            # 打印父节点信息
            # 遍历找到 EditText 的 path
            print()

    print("\n===== 弹框相关元素 (含'口令'/'确定'/'取消') =====")
    for el in root.iter():
        text = el.attrib.get("text", "")
        if any(kw in text for kw in ["口令", "确定", "取消", "开发者"]):
            cls = el.attrib.get("class", "")
            rid = el.attrib.get("resource-id", "")
            bounds = el.attrib.get("bounds", "")
            print(f"  {cls} text='{text}' id='{rid}' bounds={bounds}")

finally:
    DriverFactory.quit_driver()
