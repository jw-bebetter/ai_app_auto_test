"""根 conftest.py - Appium 会话管理和公共 fixture"""
import logging
import os
import subprocess
import sys
import time

import pytest

# 将项目根目录加入 sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# 确保 ANDROID_HOME 环境变量已设置（夜神模拟器 + SDK 场景必须）
if not os.environ.get("ANDROID_HOME"):
    os.environ["ANDROID_HOME"] = r"D:\SDK"
    os.environ["ANDROID_SDK_ROOT"] = r"D:\SDK"

from utils import load_config
from utils.driver_factory import DriverFactory
from pages.login_page import LoginPage
from pages.home_page import HomePage
from pages.dev_settings_page import DevSettingsPage

# 配置日志（控制台 + 文件双输出）
_LOG_DIR = os.path.join(PROJECT_ROOT, "logs")
os.makedirs(_LOG_DIR, exist_ok=True)
_LOG_FILE = os.path.join(
    _LOG_DIR, time.strftime("run_%Y%m%d_%H%M%S.log")
)
_LOG_FORMAT = "[%(asctime)s] [%(levelname)s] [%(name)s:%(lineno)d] %(message)s"
_LOG_DATEFMT = "%Y-%m-%d %H:%M:%S"

# 根 logger
_root_logger = logging.getLogger()
_root_logger.setLevel(logging.INFO)

# 控制台 handler
_console_handler = logging.StreamHandler()
_console_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _LOG_DATEFMT))
_root_logger.addHandler(_console_handler)

# 文件 handler（每次运行新建一个带时间戳的日志文件）
_file_handler = logging.FileHandler(_LOG_FILE, encoding="utf-8")
_file_handler.setFormatter(logging.Formatter(_LOG_FORMAT, _LOG_DATEFMT))
_root_logger.addHandler(_file_handler)

logger = logging.getLogger(__name__)
logger.info(f"日志文件: {_LOG_FILE}")


def _ensure_adb_connected(config: dict) -> str:
    """
    根据 device_mode 确保设备就绪。
    返回设备序列号并写回 config['caps']['deviceName']。
    """
    device = DriverFactory.ensure_device(config)
    config.setdefault("caps", {})["deviceName"] = device
    mode = config.get("device_mode", "nox")
    logger.info(f"设备已就绪: {device} [模式: {mode}]")


@pytest.fixture(scope="session")
def config():
    """加载全局配置"""
    return load_config()


@pytest.fixture(scope="session")
def driver(config):
    """
    Session 级 Appium Driver fixture。
    整个测试会话只创建一次 driver，所有测试用例共享。
    支持 device_mode: nox | avd | real
    """
    # 确保设备就绪（按 device_mode 自动选择设备类型）
    _ensure_adb_connected(config)

    # 自动启动 Appium Server
    DriverFactory.start_appium_server()

    # 创建 driver
    drv = DriverFactory.create_driver(config)
    logger.info("Driver 已就绪")

    # 确保测试模式（session 级只执行一次）
    time.sleep(3)
    dev_settings = DevSettingsPage(drv, config)
    dev_settings.ensure_test_mode()
    logger.info("测试模式已就绪，开始执行测试")

    yield drv

    # 测试结束后关闭
    logger.info("所有测试完成，关闭 Driver")
    DriverFactory.quit_driver()

    # AVD 模式且 auto_quit=true 时自动关闭模拟器
    mode = config.get("device_mode", "nox")
    if mode == "avd":
        avd_cfg = config.get("avd", {})
        if avd_cfg.get("auto_quit", False):
            logger.info("[device_mode=avd] auto_quit=true，关闭 AVD 模拟器")
            DriverFactory.quit_avd(avd_cfg)
        else:
            logger.info("[device_mode=avd] auto_quit=false，保持 AVD 运行")


@pytest.fixture(scope="function")
def login_page(driver, config):
    """
    Function 级 LoginPage fixture。
    为每个测试用例提供 LoginPage 实例。
    """
    return LoginPage(driver, config)


@pytest.fixture(scope="function")
def home_page(driver, config):
    """
    Function 级 HomePage fixture。
    为每个测试用例提供 HomePage 实例。
    """
    return HomePage(driver, config)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """测试失败时自动截图"""
    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        drv = item.funcargs.get("driver")
        if drv:
            screenshot_dir = os.path.join(PROJECT_ROOT, "screenshots")
            os.makedirs(screenshot_dir, exist_ok=True)
            safe_name = item.nodeid.replace("::", "_").replace("/", "_").replace("\\", "_")
            path = os.path.join(screenshot_dir, f"FAIL_{safe_name}.png")
            try:
                drv.save_screenshot(path)
                logger.info(f"失败截图已保存: {path}")
            except Exception as e:
                logger.warning(f"截图失败: {e}")


@pytest.fixture(scope="session")
def logged_in_driver(driver, config):
    """
    Session 级别的登录 fixture。
    检测登录状态：
    - 如果已登录，跳过登录步骤
    - 如果在登录页，自动执行登录流程（轮询等待完成）
    完成：隐私协议处理 -> 登录 -> 确认/切换目标账套。
    后续所有测试用例直接使用已登录的 driver。
    """
    target_account = config.get("account", {}).get("target_name", "")
    login_cfg = config.get("login", {})
    phone = login_cfg.get("phone", "")
    password = login_cfg.get("password", "")

    time.sleep(3)

    login_page = LoginPage(driver, config)
    home_page = HomePage(driver, config)

    # 使用 login() 方法处理完整流程（隐私协议 + 登录 + 轮询等待）
    login_success = login_page.login(phone, password)
    if not login_success:
        raise RuntimeError("自动化登录失败：超时后仍在登录页面")

    # 等待首页加载
    time.sleep(3)

    # 确保目标账套
    if target_account:
        # 先关闭可能出现的指引弹框
        home_page.dismiss_overlay()
        home_page.dismiss_guide_popup()
        time.sleep(1)
        home_page.ensure_target_account(target_account)

    logger.info("登录流程完成，首页已就绪")
    yield driver

    
