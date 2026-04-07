"""
首页 - 体验新版 - 卡片测试用例
"""
import logging
import time

import pytest

from pages.home_page import HomePage
from pages.login_page import LoginPage
logger = logging.getLogger(__name__)


@pytest.fixture
def home_page(driver, config):
    """首页 Page Object fixture"""
    return HomePage(driver, config)


@pytest.mark.homepage
@pytest.mark.smoke
class TestHomepageNewVersion:
    """首页 - 体验新版入口及卡片测试"""

    def test_app_launch_successfully(self, home_page: HomePage):
        """验证 APP 能正常启动"""
        # 等待 APP 加载完成（给予较长等待时间）
        time.sleep(5)
        home_page.screenshot("app_launched")
        logger.info(f"当前 Activity: {home_page.get_current_activity()}")

    def test_new_version_entry_visible(self,config, login_page: LoginPage, home_page: HomePage):



        phone = config.get("login", {}).get("phone", "")
        password = config.get("login", {}).get("password", "")

        login_success = login_page.login(phone, password)
        assert login_success, "登录失败：超时后仍在登录页面"
        logger.info("登录流程完成")

        """验证首页「体验新版」入口可见"""
        visible = home_page.is_new_version_entry_visible(timeout=15)
        if visible:
            home_page.screenshot("new_version_entry_visible")
        assert visible, "首页未找到【体验新版】入口"

    def test_click_try_new_version(self, home_page: HomePage):
        """点击「体验新版」进入新版首页"""
        if home_page.is_new_version_entry_visible(timeout=10):
            home_page.click_try_new_version()
            time.sleep(3)  # 等待页面切换动画
            home_page.screenshot("after_click_new_version")
            logger.info("已点击【体验新版】，进入新版首页")
        else:
            logger.info("未找到【体验新版】入口，已在新版首页")
            home_page.screenshot("already_new_version")


@pytest.mark.homepage
@pytest.mark.card
class TestHomepageCards:
    """新版首页卡片相关测试"""

    def test_cards_displayed(self, home_page: HomePage):
        """验证新版首页卡片正常展示"""
        time.sleep(2)
        home_page.screenshot("cards_overview")
        # 获取所有可见的卡片文本
        card_texts = home_page.get_all_visible_card_texts()
        logger.info(f"首页卡片文本: {card_texts}")
        home_page.screenshot("cards_displayed")

    def test_card_count(self, home_page: HomePage):
        """验证首页卡片数量大于 0"""
        count = home_page.get_card_count()
        home_page.screenshot(f"card_count_{count}")
        assert count > 0, "首页卡片数量为 0，页面可能加载异常"

    def test_card_clickable(self, home_page: HomePage):
        """验证首页第一张卡片可点击"""
        home_page.click_card_by_index(0)
        time.sleep(2)
        home_page.screenshot("after_click_first_card")
        # 点击后返回首页
        home_page.press_back()
        time.sleep(1)
        home_page.screenshot("back_to_homepage")

    def test_swipe_cards(self, home_page: HomePage):
        """验证首页卡片可滑动浏览"""
        home_page.screenshot("before_swipe")
        # 先获取滑动前的卡片文本
        texts_before = home_page.get_all_visible_card_texts()
        logger.info(f"滑动前卡片: {texts_before}")

        # 向上滑动
        home_page.swipe_up()
        time.sleep(1)
        home_page.screenshot("after_swipe_up")

        texts_after = home_page.get_all_visible_card_texts()
        logger.info(f"滑动后卡片: {texts_after}")
