"""
登录流程测试用例：
1. 处理隐私协议 + 自动化登录
2. 关闭引导弹框
3. 确认/切换到目标账套
"""
import logging
import time

import pytest

from pages.login_page import LoginPage
from pages.home_page import HomePage

logger = logging.getLogger(__name__)

TARGET_ACCOUNT = "APP接口自动化测试_feat"


# @pytest.fixture
# def login_page(driver, config):
#     return LoginPage(driver, config)


@pytest.fixture
def home_page(driver, config):
    return HomePage(driver, config)


@pytest.mark.smoke
class TestLogin:
    """登录流程 & 账套切换测试"""

    def test_01_handle_privacy_and_login(self, driver, config, login_page: LoginPage):
        """处理隐私协议 + 自动化登录"""
        time.sleep(3)

        phone = config.get("login", {}).get("phone", "")
        password = config.get("login", {}).get("password", "")

        login_success = login_page.login(phone, password)
        assert login_success, "登录失败：超时后仍在登录页面"
        logger.info("登录流程完成")

    def test_02_dismiss_guide_if_exists(self, home_page: HomePage):
        """关闭可能出现的新手指引弹框"""
        time.sleep(2)
        home_page.dismiss_overlay()
        home_page.dismiss_guide_popup()
        time.sleep(1)
        home_page.screenshot("after_dismiss_guide")

    def test_03_check_and_switch_account(self, home_page: HomePage):
        """检查账套并切换到目标账套"""
        home_page.ensure_target_account(TARGET_ACCOUNT)
        home_page.screenshot("final_account_check")

        # 验证最终账套
        current_name = home_page.get_current_account_name()
        logger.info(f"最终账套: {current_name}")
        assert current_name, "无法获取当前账套名称"
        assert TARGET_ACCOUNT in current_name or current_name in TARGET_ACCOUNT, \
            f"账套切换失败: 期望包含 '{TARGET_ACCOUNT}', 实际 '{current_name}'"
