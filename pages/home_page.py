import logging
import time

from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class HomePage(BasePage):
    """
    APP 首页 Page Object。
    封装首页「体验新版」入口、账套切换及新版首页卡片相关操作。
    """

    # ==================== 定位器 ====================

    # 「体验新版」入口按钮（旧版首页有此入口）
    LOC_TRY_NEW_VERSION = BasePage.by_text("体验新版")

    # 「返回旧版」按钮（新版首页右上角）
    LOC_BACK_TO_OLD = BasePage.by_text("返回旧版")

    # 新版首页的卡片容器
    LOC_CARD_LIST = BasePage.by_xpath(
        '//android.widget.ScrollView//android.view.View | '
        '//androidx.recyclerview.widget.RecyclerView//android.view.ViewGroup'
    )

    # 首页标题 / 底部Tab标识
    LOC_HOME_TITLE = BasePage.by_text_contains("首页")

    # 账套名称文本 — 首页左上角第一个有实际文本的 TextView
    LOC_ACCOUNT_NAME_TEXT = BasePage.by_xpath(
        '(//android.widget.TextView[string-length(@text) > 2])[1]'
    )

    # 指引弹框关闭按钮（常见的关闭/跳过/我知道了）
    LOC_GUIDE_CLOSE = BasePage.by_text("我知道了")
    LOC_GUIDE_SKIP = BasePage.by_text("社区")
    LOC_GUIDE_CLOSE_X = BasePage.by_xpath(
        '//android.widget.TextView[@text=""] | //android.view.ViewGroup[@content-desc="关闭"]'
    )

    # 首页蒙层提示（点击可关闭蒙层）
    LOC_OVERLAY_HINT = BasePage.by_text_contains("社区等服务功能搬至帮助中心")

    # ==================== 账套相关操作 ====================

    def get_current_account_name(self, timeout: int = 10) -> str:
        """获取当前首页左上角的账套名称"""
        try:
            text = self.get_text(self.LOC_ACCOUNT_NAME_TEXT, timeout=timeout)
            logger.info(f"当前账套名称: {text}")
            return text
        except Exception:
            logger.warning("无法获取账套名称")
            return ""

    def is_target_account(self, target_name: str) -> bool:
        """判断当前账套是否为目标账套"""
        current = self.get_current_account_name()
        if not current:
            logger.warning("无法获取账套名称，视为不匹配")
            return False
        is_match = target_name in current or current in target_name
        logger.info(f"账套匹配: 当前='{current}', 目标='{target_name}', 匹配={is_match}")
        return is_match

    def click_account_name(self):
        """点击左上角账套名称，进入账套列表"""
        logger.info("点击账套名称区域")
        try:
            el = self.find(self.LOC_ACCOUNT_NAME_TEXT, timeout=5)
            el.click()
        except Exception:
            logger.info("元素点击失败，使用坐标点击")
            self.driver.tap([(300, 126)])
        time.sleep(2)

    def dismiss_overlay(self):
        """
        关闭首页蒙层（点击底部「社区等服务功能搬至帮助中心啦」提示区域）。
        蒙层的 TextView 元素 clickable=false，直接 find 后调用 .click() 跳过 clickable 等待。
        """
        if self.is_element_visible(self.LOC_OVERLAY_HINT, timeout=5):
            logger.info("发现首页蒙层，点击提示文字关闭")
            try:
                el = self.find(self.LOC_OVERLAY_HINT, timeout=5)
                el.click()
            except Exception:
                logger.warning("直接点击蒙层元素失败，跳过")
            time.sleep(2)
        else:
            logger.info("未发现首页蒙层，跳过")

    def dismiss_guide_popup(self):
        """尝试关闭各种指引弹框（「我知道了」「跳过」等）"""
        for loc, name in [
            (self.LOC_GUIDE_CLOSE, "我知道了"),
            (self.LOC_GUIDE_SKIP, "跳过"),
        ]:
            if self.is_element_visible(loc, timeout=3):
                logger.info(f"发现指引弹框，点击【{name}】关闭")
                self.click(loc)
                time.sleep(1)

    def select_account(self, target_name: str):
        """
        在账套列表中选择目标账套。
        :param target_name: 目标账套名称
        """
        logger.info(f"选择账套: {target_name}")
        # 先尝试关闭蒙层“我知道了”
        self.dismiss_guide_popup()
        time.sleep(1)

        # 滑动查找并点击目标账套
        locator = self.by_text_contains(target_name)
        if self.is_element_visible(locator, timeout=5):
            self.click(locator)
        elif self.swipe_to_find_text(target_name, max_swipes=5):
            self.click(locator)
        else:
            self.screenshot("account_not_found")
            raise Exception(f"未找到目标账套: {target_name}")

        time.sleep(5)

    def ensure_target_account(self, target_name: str):
        """
        确保当前处于目标账套下。
        如果不是，则切换到目标账套。
        """
        logger.info(f"确保目标账套: {target_name}")

        if self.is_target_account(target_name):
            logger.info("当前已在目标账套，无需切换")
            return

        logger.info(f"当前账套不是目标账套，开始切换到: {target_name}")
        self.click_account_name()
        self.select_account(target_name)

        # 验证切换是否成功
        time.sleep(3)
        if self.is_target_account(target_name):
            logger.info("账套切换成功")
        else:
            current = self.get_current_account_name()
            logger.warning(f"账套切换可能未成功，当前: {current}")

    # ==================== 页面判断 ====================

    def is_home_page(self, timeout: int = 15) -> bool:
        """判断是否在首页"""
        return self.is_element_visible(self.LOC_HOME_TITLE, timeout=timeout)

    def click_try_new_version(self):
        """点击「体验新版」按钮"""
        logger.info("点击【体验新版】按钮")
        self.click(self.LOC_TRY_NEW_VERSION)

    def is_new_version_entry_visible(self, timeout: int = 10) -> bool:
        """检查「体验新版」入口是否可见"""
        return self.is_element_visible(self.LOC_TRY_NEW_VERSION, timeout=timeout)

    def get_card_elements(self, timeout: int = 10):
        """获取新版首页中的所有卡片元素"""
        try:
            return self.finds(self.LOC_CARD_LIST, timeout=timeout)
        except Exception:
            logger.warning("未找到卡片元素，尝试滑动后重试...")
            self.swipe_up()
            return self.finds(self.LOC_CARD_LIST, timeout=timeout)

    def get_card_count(self) -> int:
        """获取卡片数量"""
        cards = self.get_card_elements()
        count = len(cards)
        logger.info(f"当前页面卡片数量: {count}")
        return count

    def click_card_by_index(self, index: int = 0):
        """
        按索引点击卡片。
        :param index: 卡片索引（从 0 开始）
        """
        cards = self.get_card_elements()
        if index >= len(cards):
            self.screenshot(f"card_index_out_of_range_{index}")
            raise IndexError(f"卡片索引 {index} 超出范围，当前共 {len(cards)} 张卡片")
        logger.info(f"点击第 {index + 1} 张卡片")
        cards[index].click()

    def click_card_by_text(self, text: str):
        """通过卡片文本点击指定卡片"""
        logger.info(f"点击文本为【{text}】的卡片")
        locator = self.by_text_contains(text)
        self.click(locator)

    def is_card_text_displayed(self, text: str, timeout: int = 5) -> bool:
        """检查某个卡片文本是否在页面中展示"""
        return self.is_text_displayed(text, timeout=timeout)

    def swipe_to_find_card(self, text: str, max_swipes: int = 5) -> bool:
        """滑动查找指定文本的卡片"""
        return self.swipe_to_find_text(text, max_swipes=max_swipes)

    def get_all_visible_card_texts(self) -> list:
        """
        获取当前屏幕上所有可见卡片的文本。
        通过 page_source 解析所有可见文本节点。
        """
        cards = self.get_card_elements()
        texts = []
        for card in cards:
            text = (card.text or "").strip()
            if text:
                texts.append(text)
        logger.info(f"当前可见卡片文本: {texts}")
        return texts

    def screenshot_homepage(self) -> str:
        """首页截图"""
        return self.screenshot("homepage")
