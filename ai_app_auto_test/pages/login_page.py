import logging
import time

from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class LoginPage(BasePage):
    """
    登录页 Page Object。
    处理：隐私协议同意 -> 密码登录 -> 输入账号密码 -> 登录
    """

    # ==================== 定位器 ====================

    # 隐私协议弹框
    LOC_AGREE_BTN = BasePage.by_text("同意")
    LOC_DISAGREE_BTN = BasePage.by_text("不同意")

    # 登录 Tab 切换
    LOC_TAB_PASSWORD_LOGIN = BasePage.by_text("密码登录")
    LOC_TAB_SMS_LOGIN = BasePage.by_text("验证码登录")

    # 手机号输入框
    LOC_PHONE_INPUT = BasePage.by_xpath(
        '//android.widget.EditText[contains(@text, "请输入手机号") or contains(@hint, "请输入手机号")]'
    )

    # 密码输入框
    LOC_PASSWORD_INPUT = BasePage.by_xpath(
        '//android.widget.EditText[contains(@text, "请输入密码") or contains(@hint, "请输入密码")]'
    )

    # 登录按钮
    LOC_LOGIN_BTN = BasePage.by_text("登录")

    # 首页底部导航标识（登录成功后必现）
    LOC_HOME_TAB = BasePage.by_text("首页")

    # ==================== 页面操作 ====================

    def handle_privacy_agreement(self):
        """处理隐私协议弹框：如果出现则点击同意"""
        logger.info("检查隐私协议弹框...")
        if self.is_element_visible(self.LOC_AGREE_BTN, timeout=5):
            logger.info("发现隐私协议弹框，点击【同意】")
            self.click(self.LOC_AGREE_BTN)
            time.sleep(3)
        else:
            logger.info("未发现隐私协议弹框，跳过")

    def switch_to_password_login(self):
        """切换到密码登录 Tab"""
        logger.info("切换到【密码登录】Tab")
        self.click(self.LOC_TAB_PASSWORD_LOGIN)
        time.sleep(1)

    def input_phone(self, phone: str):
        """输入手机号"""
        logger.info(f"输入手机号: {phone}")
        self.input_text(self.LOC_PHONE_INPUT, phone)

    def input_password(self, password: str):
        """输入密码"""
        logger.info("输入密码: ******")
        self.input_text(self.LOC_PASSWORD_INPUT, password)

    def click_login(self):
        """点击登录按钮"""
        logger.info("点击【登录】按钮")
        self.click(self.LOC_LOGIN_BTN)

    def is_login_page(self, timeout: int = 5) -> bool:
        """判断当前是否在登录页"""
        return self.is_element_visible(self.LOC_TAB_PASSWORD_LOGIN, timeout=timeout)

    def wait_login_complete(self, max_wait: int = 30) -> bool:
        """
        等待登录完成。
        策略：
          1. 如果出现「同意」弹框，点击后继续正向等待首页。
          2. 检测底部「首页」 Tab 出现 → 登录成功。
          3. 如果首页 Tab 始终不出现，备退判断登录页是否消失。
        返回 True 表示登录成功。
        """
        start = time.time()
        agreed = False  # 是否已处理过「同意」弹框
    
        while time.time() - start < max_wait:
            # 处理登录后可能出现的「同意」弹框（最多处理一次）
            if not agreed and self.is_element_visible(self.LOC_AGREE_BTN, timeout=1):
                logger.info("登录后发现'同意'按钮，点击...")
                self.click(self.LOC_AGREE_BTN)
                agreed = True
                time.sleep(3)  # 等待弹框关闭及页面跳转
                continue
    
            # 正向判断：检测首页底部 Tab（登录成功的确切标志）
            if self.is_element_visible(self.LOC_HOME_TAB, timeout=2):
                logger.info("检测到首页底部 Tab，登录成功")
                return True
    
            # 备退判断：登录页已消失（应对页面过渡期间两者都不展示的情况）
            if not self.is_login_page(timeout=1):
                logger.info("登录页已消失，继续等待首页加载...")
                # 再等一下，确认首页完全出现
                if self.is_element_visible(self.LOC_HOME_TAB, timeout=5):
                    logger.info("首页已加载完成，登录成功")
                    return True
    
            logger.info(f"等待首页加载... ({int(time.time() - start)}s)")
            time.sleep(2)
    
        logger.warning(f"等待 {max_wait}s 后仍未进入首页")
        return False

    def login(self, phone: str, password: str) -> bool:
        """
        完整登录流程：
        1. 处理隐私协议
        2. 切换到密码登录
        3. 输入账号密码
        4. 点击登录
        5. 轮询等待登录完成
        返回 True 表示登录成功。
        """
        # 1. 处理隐私协议
        self.handle_privacy_agreement()

        # 2. 如果在登录页，执行登录
        if self.is_login_page(timeout=5):
            self.switch_to_password_login()
            time.sleep(1)

            # 3. 输入手机号
            self.input_phone(phone)

            # 4. 输入密码
            self.input_password(password)

            # 5. 点击登录
            self.click_login()
            logger.info("登录请求已发送，等待响应...")

            # 6. 轮询等待登录完成
            return self.wait_login_complete(max_wait=30)
        else:
            logger.info("当前不在登录页，可能已登录")
            return True
