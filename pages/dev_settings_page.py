import logging
import os
import subprocess
import time
from datetime import datetime

from pages.base_page import BasePage

logger = logging.getLogger(__name__)


class DevSettingsPage(BasePage):
    """
    开发者设置页 Page Object。
    处理：检测测试模式 -> 长按触发开发者入口 -> 输入口令 -> 配置测试环境 -> 关闭安全键盘 -> 保存
    """

    # ==================== 定位器 ====================

    # 测试环境标识文本（登录页左/右上角 + 配置页选项）
    LOC_TEST_ENV_LABEL = BasePage.by_text("测试环境")

    # 开发者口令弹框
    LOC_DEV_PASSWORD_TITLE = BasePage.by_text_contains("开发者口令")
    LOC_DEV_PASSWORD_INPUT = BasePage.by_class("android.widget.EditText")
    LOC_CONFIRM_BTN = BasePage.by_text("确定")

    # 开发者配置页
    LOC_SAFE_KEYBOARD_LABEL = BasePage.by_text_contains("安全键盘")
    LOC_SAVE_SETTINGS_BTN = BasePage.by_text("保存设置")

    # 隐私协议
    LOC_AGREE_BTN = BasePage.by_text("同意")

    # 登录页标识（用于确认已到达登录页）
    LOC_PASSWORD_LOGIN_TAB = BasePage.by_text("密码登录")

    # ==================== 检测方法 ====================

    def is_test_mode_active(self, timeout: int = 5) -> bool:
        """检查页面上是否已有'测试环境'文本"""
        return self.is_text_displayed("测试环境", timeout=timeout)

    # ==================== 内部方法 ====================

    @staticmethod
    def _calculate_dev_password() -> str:
        """根据当前24小时制时间生成开发者口令，如 13:35 -> '1335'"""
        now = datetime.now()
        password = f"{now.hour:02d}{now.minute:02d}"
        logger.info(f"计算开发者口令: {password}")
        return password

    # def _long_press_top_right(self):
    #     """在登录页右上角边缘区域长按 5 秒，触发开发者口令弹框"""
    #     size = self.driver.get_window_size()
    #     x = int(size["width"] * 0.89)
    #     y = int(size["height"] * 0.06)
    #     logger.info(f"屏幕尺寸: {size['width']}x{size['height']}, 长按位置: ({x}, {y})")
    #     self.long_press_at(x, y, duration=5000)
    #     time.sleep(2)

    def _long_press_top_right(self):
        """金蝶云星辰登录页右上角长按触发开发者弹框（适配APP可视区域）"""
        # 常量抽离，便于维护
        X_RATIO = 0.85  # 横向85%，更靠内，避开边缘
        Y_RATIO = 0.10  # 纵向10%，完全避开状态栏
        DURATION = 5000  # 长按5秒
        WAIT_TIMEOUT = 5  # 等待超时5秒

        # 获取APP可视区域
        rect = self.driver.get_window_rect()
        app_width, app_height = rect["width"], rect["height"]
        app_left, app_top = rect["x"], rect["y"]

        # 计算坐标
        x = app_left + int(app_width * X_RATIO)
        y = app_top + int(app_height * Y_RATIO)

        logger.info(f"金蝶云星辰APP可视区域: {app_width}x{app_height}, 长按位置: ({x}, {y})")
        self.long_press_at(x, y, duration=DURATION)
        time.sleep(2)




    def _input_dev_password(self):
        """在弹框中输入时间口令并点击确定。
        弹框在独立 window 中，page_source 看不到其 EditText，
        但弹框 EditText 已自动聚焦，使用 ADB input text 直接输入。
        """
        # 等待弹框出现（UiAutomator selector 可跨窗口）
        if not self.is_element_visible(self.LOC_DEV_PASSWORD_TITLE, timeout=5):
            self.screenshot("dev_password_dialog_not_found")
            raise RuntimeError("未检测到开发者口令弹框")

        logger.info("开发者口令弹框已出现")
        password = self._calculate_dev_password()

        # 弹框 EditText 在独立 window，标准定位器找不到
        # 弹框 EditText 已自动聚焦，使用 ADB input text 直接输入
        adb = os.path.join(
            os.environ.get("ANDROID_HOME", r"D:\SDK"),
            "platform-tools", "adb.exe"
        )
        device = self.config["caps"]["deviceName"]
        subprocess.run(
            [adb, "-s", device, "shell", "input", "text", password],
            capture_output=True, timeout=10
        )
        logger.info(f"已通过 ADB 输入口令: {password}")
        time.sleep(1)

        # 点击确定（UiAutomator selector 可跨窗口）
        self.click(self.LOC_CONFIRM_BTN)
        logger.info("已点击确定")
        time.sleep(3)

    def _configure_settings(self):
        """在开发者配置页面：切换测试环境 + 关闭安全键盘 + 保存设置"""
        # 等待配置页加载（以"保存设置"按钮为标识）
        if not self.is_element_visible(self.LOC_SAVE_SETTINGS_BTN, timeout=10):
            self.screenshot("dev_settings_page_not_found")
            raise RuntimeError("未检测到开发者配置页面")

        logger.info("开发者配置页面已加载")

        # 1. 点击"测试环境"切换
        logger.info("点击切换到【测试环境】")
        self.click(self.LOC_TEST_ENV_LABEL)
        time.sleep(1)

        # 2. 关闭安全键盘开关（自定义 ViewGroup 控件，非标准 Switch）
        try:
            label_el = self.find(self.LOC_SAFE_KEYBOARD_LABEL, timeout=5)
            label_loc = label_el.location
            label_size = label_el.size
            # 开关在文本同行右侧，点击坐标：屏幕右侧 X=828，与文本同一水平中线
            toggle_y = label_loc["y"] + label_size["height"] // 2
            toggle_x = 828  # 开关中心 X（bounds [780,650][876,706] -> 中心 828）
            logger.info(f"安全键盘文本位置: ({label_loc['x']}, {label_loc['y']}), "
                        f"点击开关坐标: ({toggle_x}, {toggle_y})")
            self.driver.tap([(toggle_x, toggle_y)])
            time.sleep(1)
            logger.info("已点击安全键盘开关")
        except Exception as e:
            logger.warning(f"处理安全键盘开关异常: {e}")

        # 3. 点击保存设置
        logger.info("点击【保存设置】")
        self.click(self.LOC_SAVE_SETTINGS_BTN)
        time.sleep(3)

    def _handle_post_settings_privacy(self):
        """保存设置后处理可能出现的隐私协议弹框"""
        if self.is_element_visible(self.LOC_AGREE_BTN, timeout=5):
            logger.info("保存后发现隐私协议弹框，点击【同意】")
            self.click(self.LOC_AGREE_BTN)
            time.sleep(3)
        else:
            logger.info("保存后未出现隐私协议弹框")

    # ==================== 核心入口 ====================

    def _wait_for_login_page(self, total_timeout: int = 30) -> bool:
        """
        循环等待登录页出现，期间最多处理 3 次隐私协议弹框。
        :param total_timeout: 最长等待秒数
        :return: True 表示登录页已出现
        """
        deadline = time.time() + total_timeout
        agree_click_count = 0
        max_agree_clicks = 2  # 最多点击"同意"次数，防止死循环

        while time.time() < deadline:
            # 检测登录页（优先判断，避免弹框消失后继续循环）
            if self.is_element_visible(self.LOC_PASSWORD_LOGIN_TAB, timeout=2):
                logger.info("登录页面已加载")
                return True

            # 处理隐私协议弹框（有次数限制）
            if agree_click_count < max_agree_clicks and self.is_element_visible(self.LOC_AGREE_BTN, timeout=2):
                logger.info(f"发现隐私协议弹框，点击【同意】（第 {agree_click_count + 1} 次）")
                self.click(self.LOC_AGREE_BTN)
                agree_click_count += 1
                time.sleep(3)  # 等待弹框关闭及页面跳转
                continue

            elapsed = int(time.time() - (deadline - total_timeout))
            logger.info(f"等待登录页面... ({elapsed}s)")
            time.sleep(2)

        logger.warning(f"等待 {total_timeout}s 后仍未检测到登录页面")
        return False

    def ensure_test_mode(self) -> bool:
        """
        确保 APP 处于测试模式。
        流程：处理隐私协议 -> 等待登录页 -> 检测测试模式 -> 如需设置则执行完整流程。
        :return: True 表示测试模式已就绪
        """
        logger.info("===== 检测测试模式 =====")

        # 0. 等待登录页出现，期间自动处理隐私协议弹框（首次启动可能有引导页/动画）
        on_login_page = self._wait_for_login_page(total_timeout=30)
        if not on_login_page:
            self.screenshot("login_page_not_found")
            raise RuntimeError("超时未进入登录页面，无法设置测试模式")

        # 1. 检测测试模式
        if self.is_test_mode_active():
            logger.info("测试模式已激活，跳过设置")
            return True

        logger.info("未检测到测试模式，开始设置...")

        try:
            # 2. 长按右上角触发开发者入口
            self._long_press_top_right()

            # 3. 输入开发者口令
            self._input_dev_password()

            # 4. 配置开发者选项
            self._configure_settings()

            # 5. 处理保存后的隐私协议
            self._handle_post_settings_privacy()

            # 6. 验证测试模式是否设置成功
            if self.is_test_mode_active(timeout=10):
                logger.info("测试模式设置成功！")
                return True
            else:
                self.screenshot("test_mode_verify_failed")
                raise RuntimeError("测试模式设置后验证失败：未检测到'测试环境'文案")

        except RuntimeError:
            raise
        except Exception as e:
            self.screenshot("test_mode_setup_error")
            raise RuntimeError(f"测试模式设置过程中出错: {e}")
