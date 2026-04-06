import logging
import os
import re
import time
from typing import List, Optional, Tuple

from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    StaleElementReferenceException,
)
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

logger = logging.getLogger(__name__)


class BasePage:
    """
    安卓 APP 基础页面类，统一封装所有元素交互方法。
    所有 Page Object 均应继承此类。
    """

    def __init__(self, driver, config: dict):
        self.driver = driver
        self.config = config
        timeout_cfg = config.get("timeout", {})
        self.explicit_wait = timeout_cfg.get("explicit_wait", 15)
        self.screenshot_dir = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            config.get("screenshot_dir", "screenshots"),
        )
        os.makedirs(self.screenshot_dir, exist_ok=True)

    # ==================== 定位方式快捷方法 ====================

    @staticmethod
    def by_id(resource_id: str) -> Tuple[str, str]:
        """通过 resource-id 定位"""
        return AppiumBy.ID, resource_id

    @staticmethod
    def by_xpath(xpath: str) -> Tuple[str, str]:
        """通过 XPath 定位"""
        return AppiumBy.XPATH, xpath

    @staticmethod
    def by_text(text: str) -> Tuple[str, str]:
        """通过文本精确匹配定位 (UiAutomator)"""
        return AppiumBy.ANDROID_UIAUTOMATOR, f'new UiSelector().text("{text}")'

    @staticmethod
    def by_text_contains(text: str) -> Tuple[str, str]:
        """通过文本模糊匹配定位 (UiAutomator)"""
        return AppiumBy.ANDROID_UIAUTOMATOR, f'new UiSelector().textContains("{text}")'

    @staticmethod
    def by_desc(desc: str) -> Tuple[str, str]:
        """通过 content-desc 定位"""
        return AppiumBy.ACCESSIBILITY_ID, desc

    @staticmethod
    def by_class(class_name: str) -> Tuple[str, str]:
        """通过 class 名定位"""
        return AppiumBy.CLASS_NAME, class_name

    # ==================== 等待方法 ====================

    def wait_for_element(
        self, locator: Tuple[str, str], timeout: int = None, condition="visible"
    ) -> WebElement:
        """
        显式等待元素。
        :param locator: (定位方式, 定位值) 元组
        :param timeout: 超时秒数
        :param condition: visible / clickable / present
        :return: WebElement
        """
        timeout = timeout or self.explicit_wait
        wait = WebDriverWait(self.driver, timeout)
        conditions = {
            "visible": EC.visibility_of_element_located,
            "clickable": EC.element_to_be_clickable,
            "present": EC.presence_of_element_located,
        }
        cond_func = conditions.get(condition, EC.visibility_of_element_located)
        desc = f"{locator[0]}={locator[1]}"
        logger.info(f"等待元素 [{condition}]: {desc} (超时: {timeout}s)")
        try:
            element = wait.until(cond_func(locator))
            return element
        except TimeoutException:
            raise TimeoutException(f"等待元素超时: {desc}")

    def wait_for_elements(
        self, locator: Tuple[str, str], timeout: int = None
    ) -> List[WebElement]:
        """等待多个元素出现"""
        timeout = timeout or self.explicit_wait
        wait = WebDriverWait(self.driver, timeout)
        return wait.until(EC.presence_of_all_elements_located(locator))

    # ==================== 基础操作 ====================

    def find(self, locator: Tuple[str, str], timeout: int = None) -> WebElement:
        """查找单个元素（带显式等待）"""
        return self.wait_for_element(locator, timeout, condition="present")

    def finds(self, locator: Tuple[str, str], timeout: int = None) -> List[WebElement]:
        """查找多个元素"""
        return self.wait_for_elements(locator, timeout)

    def click(self, locator: Tuple[str, str], timeout: int = None):
        """点击元素"""
        desc = f"{locator[0]}={locator[1]}"
        logger.info(f"点击元素: {desc}")
        try:
            element = self.wait_for_element(locator, timeout, condition="clickable")
            element.click()
        except Exception:
            self.screenshot(f"click_failed_{self._safe_name(desc)}")
            raise

    def input_text(self, locator: Tuple[str, str], text: str, timeout: int = None, clear: bool = True):
        """
        输入文本。
        :param locator: 定位器
        :param text: 输入内容
        :param timeout: 超时
        :param clear: 是否先清空
        """
        desc = f"{locator[0]}={locator[1]}"
        logger.info(f"输入文本: {desc} <- '{text}'")
        try:
            element = self.wait_for_element(locator, timeout, condition="visible")
            if clear:
                element.clear()
            element.send_keys(text)
        except Exception:
            self.screenshot(f"input_failed_{self._safe_name(desc)}")
            raise

    def long_press_at(self, x: int, y: int, duration: int = 5000):
        """
        在指定坐标长按。
        :param x: x 坐标
        :param y: y 坐标
        :param duration: 长按时长（毫秒），默认 5000ms
        """
        logger.info(f"长按坐标: ({x}, {y}), 持续 {duration}ms")
        self.driver.execute_script('mobile: longClickGesture', {
            'x': x, 'y': y, 'duration': duration
        })

    def get_text(self, locator: Tuple[str, str], timeout: int = None) -> str:
        """获取元素文本"""
        element = self.wait_for_element(locator, timeout, condition="visible")
        return (element.text or "").strip()

    def get_attribute(self, locator: Tuple[str, str], attr: str, timeout: int = None) -> Optional[str]:
        """获取元素属性"""
        element = self.wait_for_element(locator, timeout, condition="present")
        return element.get_attribute(attr)

    def get_texts(self, locator: Tuple[str, str], timeout: int = None) -> List[str]:
        """获取多个元素的文本列表"""
        elements = self.wait_for_elements(locator, timeout)
        return [(el.text or "").strip() for el in elements if (el.text or "").strip()]

    # ==================== 判断方法 ====================

    def is_element_visible(self, locator: Tuple[str, str], timeout: int = 3) -> bool:
        """判断元素是否可见（不抛异常）"""
        try:
            self.wait_for_element(locator, timeout, condition="visible")
            return True
        except (TimeoutException, NoSuchElementException):
            return False

    def is_text_displayed(self, text: str, timeout: int = 3) -> bool:
        """判断页面上是否显示指定文本"""
        return self.is_element_visible(self.by_text(text), timeout)

    def is_toast_displayed(self, text: str, timeout: int = 5) -> bool:
        """判断 Toast 是否出现"""
        locator = (AppiumBy.XPATH, f"//*[contains(@text, '{text}')]")
        try:
            self.wait_for_element(locator, timeout, condition="present")
            return True
        except TimeoutException:
            return False

    # ==================== 滑动操作 ====================

    def swipe_up(self, duration: int = 800, ratio: float = 0.6):
        """向上滑动（滚动页面向下）"""
        size = self.driver.get_window_size()
        x = size["width"] // 2
        start_y = int(size["height"] * (0.5 + ratio / 2))
        end_y = int(size["height"] * (0.5 - ratio / 2))
        logger.info(f"向上滑动: ({x}, {start_y}) -> ({x}, {end_y})")
        self.driver.swipe(x, start_y, x, end_y, duration)

    def swipe_down(self, duration: int = 800, ratio: float = 0.6):
        """向下滑动（滚动页面向上）"""
        size = self.driver.get_window_size()
        x = size["width"] // 2
        start_y = int(size["height"] * (0.5 - ratio / 2))
        end_y = int(size["height"] * (0.5 + ratio / 2))
        logger.info(f"向下滑动: ({x}, {start_y}) -> ({x}, {end_y})")
        self.driver.swipe(x, start_y, x, end_y, duration)

    def swipe_left(self, duration: int = 800, ratio: float = 0.6):
        """向左滑动"""
        size = self.driver.get_window_size()
        y = size["height"] // 2
        start_x = int(size["width"] * (0.5 + ratio / 2))
        end_x = int(size["width"] * (0.5 - ratio / 2))
        logger.info(f"向左滑动: ({start_x}, {y}) -> ({end_x}, {y})")
        self.driver.swipe(start_x, y, end_x, y, duration)

    def swipe_right(self, duration: int = 800, ratio: float = 0.6):
        """向右滑动"""
        size = self.driver.get_window_size()
        y = size["height"] // 2
        start_x = int(size["width"] * (0.5 - ratio / 2))
        end_x = int(size["width"] * (0.5 + ratio / 2))
        logger.info(f"向右滑动: ({start_x}, {y}) -> ({end_x}, {y})")
        self.driver.swipe(start_x, y, end_x, y, duration)

    def swipe_to_find_text(self, text: str, max_swipes: int = 5, direction: str = "up") -> bool:
        """
        滑动查找包含指定文本的元素。
        :param text: 目标文本
        :param max_swipes: 最大滑动次数
        :param direction: 滑动方向 up/down
        :return: 是否找到
        """
        for i in range(max_swipes):
            if self.is_text_displayed(text, timeout=2):
                logger.info(f"第 {i + 1} 次滑动后找到文本: {text}")
                return True
            if direction == "up":
                self.swipe_up()
            else:
                self.swipe_down()
            time.sleep(0.5)
        logger.warning(f"滑动 {max_swipes} 次后未找到文本: {text}")
        return False

    # ==================== 截图 ====================

    def screenshot(self, name: str) -> str:
        """
        截图并保存到 screenshots 目录。
        :param name: 截图名称
        :return: 截图文件路径（截图失败时返回空字符串）
        """
        safe_name = self._safe_name(name)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        filename = f"{safe_name}_{timestamp}.png"
        path = os.path.join(self.screenshot_dir, filename)
        try:
            self.driver.save_screenshot(path)
            logger.info(f"截图已保存: {path}")
        except Exception as e:
            logger.warning(f"截图失败 (可能页面有 secure 标志): {e}")
            return ""
        return path

    # ==================== 系统操作 ====================

    def press_back(self):
        """按返回键"""
        logger.info("按下返回键")
        self.driver.back()

    def get_page_source(self) -> str:
        """获取当前页面 XML 源码（调试用）"""
        return self.driver.page_source

    def get_current_activity(self) -> str:
        """获取当前 Activity 名称"""
        return self.driver.current_activity

    def wait_activity(self, activity: str, timeout: int = 10) -> bool:
        """等待指定 Activity 出现"""
        return self.driver.wait_activity(activity, timeout)

    # ==================== 工具方法 ====================

    @staticmethod
    def _safe_name(name: str) -> str:
        """清理文件名中的非法字符"""
        return re.sub(r'[<>:"/\\|?*\s=]', '_', name)[:80]
