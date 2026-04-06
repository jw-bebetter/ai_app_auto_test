"""
登录到目标账套完整流程测试：
处理隐私协议 -> 自动化登录 -> 关闭引导弹框 -> 确认/切换目标账套
"""
import logging
import time

import pytest

from pages.login_page import LoginPage
from pages.home_page import HomePage

logger = logging.getLogger(__name__)


@pytest.mark.smoke
class TestLoginToAccount:
    """登录并切换到目标账套完整流程"""

    def test_login_to_target_account(self, driver, config, login_page: LoginPage):
        """
        完整流程：
        1. 处理隐私协议 + 自动化登录
        2. 关闭可能出现的新手指引弹框
        3. 确认/切换到目标账套
        """
        start_time = time.time()
        target_account = config.get("account", {}).get("target_name", "")
        phone = config.get("login", {}).get("phone", "")
        password = config.get("login", {}).get("password", "")

        # 1. 登录
        time.sleep(3)
        login_success = login_page.login(phone, password)
        assert login_success, "登录失败：超时后仍在登录页面"
        logger.info("登录流程完成")

        # 2. 等待首页加载，处理蒙层和指引弹框
        time.sleep(3)
        home_page = HomePage(driver, config)
        
        # 2-1. 关闭首页蒙层（「社区等服务功能搬至帮助中心啦」提示）
        home_page.dismiss_overlay()

        time.sleep(1)

        # 3. 切换到目标账套
        if target_account:
            home_page.ensure_target_account(target_account)

            current_name = home_page.get_current_account_name()
            logger.info(f"最终账套: {current_name}")
            assert current_name, "无法获取当前账套名称"
            assert target_account in current_name or current_name in target_account, \
                f"账套切换失败: 期望包含 '{target_account}', 实际 '{current_name}'"
        else:
            logger.warning("未配置目标账套 (account.target_name)，跳过账套切换验证")

        elapsed = time.time() - start_time
        logger.info(f"===== 用例执行完成，总耗时: {elapsed:.2f}s =====")
