"""
Android Studio AVD 无头运行 App 测试 Demo
==========================================

AVD 模拟器原生支持无头模式，比夜神更稳定：
1. 使用 -no-window -no-audio -no-boot-anim 参数
2. adb 版本一致，无冲突
3. arm64-v8a 架构兼容性更好

前置条件：
1. 安装 Android Studio
2. 创建 AVD: 设备名 Pixel_6, 系统 Android 12 (API 31) arm64-v8a
3. 设置环境变量 ANDROID_HOME

使用方法：
    python demo_avd_headless.py
"""

import os
import sys
import time
import subprocess
import logging
import shutil

# 设置项目路径
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

# 设置 ANDROID_HOME
ANDROID_HOME = os.environ.get("ANDROID_HOME", r"D:\SDK")
os.environ.setdefault("ANDROID_HOME", ANDROID_HOME)
os.environ.setdefault("ANDROID_SDK_ROOT", ANDROID_HOME)

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)


class AVDHeadlessManager:
    """Android Studio AVD 无头模式管理器"""

    def __init__(self, avd_name: str = "Pixel_6_Android36", adb_port: int = 5554):
        self.avd_name = avd_name
        self.adb_port = adb_port
        self.adb_serial = f"emulator-{adb_port}"
        self._emulator_process = None
        self._emulator_path = None

    def get_emulator_path(self) -> str:
        """获取 emulator 命令路径"""
        if self._emulator_path:
            return self._emulator_path
            
        # 优先使用 ANDROID_HOME (D:\SDK)
        emulator_path = os.path.join(ANDROID_HOME, "emulator", "emulator.exe")
        if os.path.exists(emulator_path):
            self._emulator_path = emulator_path
            logger.info(f"找到 emulator: {emulator_path}")
            return emulator_path
        
        # 尝试 Android Studio 默认路径
        default_paths = [
            os.path.expanduser(r"~\AppData\Local\Android\Sdk\emulator\emulator.exe"),
            os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\emulator\emulator.exe"),
        ]
        for p in default_paths:
            if os.path.exists(p):
                self._emulator_path = p
                logger.info(f"找到 emulator: {p}")
                return p
        
        raise FileNotFoundError("找不到 Android SDK emulator，请确保 ANDROID_HOME 已正确设置")

    def get_adb_path(self) -> str:
        """获取 ADB 路径"""
        return os.path.join(ANDROID_HOME, "platform-tools", "adb.exe")

    def list_avds(self) -> list:
        """列出所有可用的 AVD"""
        emulator = self.get_emulator_path()
        try:
            result = subprocess.run(
                [emulator, "-list-avds"],
                capture_output=True, encoding="utf-8", timeout=30
            )
            avds = [line.strip() for line in result.stdout.strip().split("\n") if line.strip()]
            logger.info(f"可用 AVD: {avds}")
            return avds
        except Exception as e:
            logger.error(f"获取 AVD 列表失败: {e}")
            return []

    def is_device_online(self) -> bool:
        """检查设备是否在线"""
        adb = self.get_adb_path()
        try:
            result = subprocess.run([adb, "devices"],
                                   capture_output=True, encoding="utf-8", timeout=10)
            return self.adb_serial in result.stdout
        except Exception:
            return False

    def start_headless(self, timeout: int = 180) -> bool:
        """
        以无头模式启动 AVD 模拟器
        
        关键参数（真正的无头模式）：
        -no-window: 无界面模式（核心参数）
        -no-audio: 禁用音频
        -no-boot-anim: 跳过启动动画，加速启动
        -gpu swiftshader_indirect: 软件 GPU 渲染（无需物理 GPU）
        -port: 指定 ADB 端口
        """
        # 检查是否已在线
        if self.is_device_online():
            logger.info(f"AVD {self.adb_serial} 已在线，无需启动")
            return True

        # 检查 AVD 是否存在
        avds = self.list_avds()
        if self.avd_name not in avds:
            logger.error(f"AVD '{self.avd_name}' 不存在，可用: {avds}")
            logger.info(f"创建 AVD 命令: sdkmanager 'system-images;android-31;google_apis;x86_64'")
            logger.info(f"             avdmanager create avd -n {self.avd_name} -k 'system-images;android-31;google_apis;x86_64'")
            return False

        emulator = self.get_emulator_path()
        
        # 无头模式启动命令（核心：-no-window 实现真正的无界面）
        cmd = [
            emulator,
            "-avd", self.avd_name,
            "-no-window",              # 核心：无界面模式
            "-no-audio",                # 禁用音频
            "-no-boot-anim",            # 跳过启动动画
            "-no-snapshot",             # 不使用快照
            "-skin", "900x1600",        # 设置分辨率
            "-gpu", "swiftshader_indirect",  # 软件 GPU（无需物理显卡）
            "-port", str(self.adb_port),
            "-writable-system",          # 允许修改系统分区
        ]
        
        logger.info("=" * 60)
        logger.info("【无头模式】启动 AVD 模拟器")
        logger.info(f"AVD 名称: {self.avd_name}")
        logger.info(f"ADB 序列号: {self.adb_serial}")
        logger.info(f"无界面: -no-window (不显示任何窗口)")
        logger.info("=" * 60)

        try:
            # 后台启动（使用 CREATE_NO_WINDOW 隐藏控制台窗口）
            self._emulator_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                stdin=subprocess.PIPE,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            logger.info(f"模拟器进程已启动 (PID: {self._emulator_process.pid})")
            logger.info("等待模拟器启动（无头模式，无窗口显示）...")
            return self._wait_boot_completed(timeout)

        except Exception as e:
            logger.error(f"启动 AVD 失败: {e}")
            return False

    def _wait_boot_completed(self, timeout: int = 180) -> bool:
        """等待模拟器完全启动"""
        adb = self.get_adb_path()
        logger.info(f"等待 AVD 启动完成 (超时: {timeout}s)...")
        
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                # 检查设备是否出现
                result = subprocess.run([adb, "devices"],
                                       capture_output=True, encoding="utf-8", timeout=10)
                if self.adb_serial in result.stdout and "device" in result.stdout:
                    # 等待系统启动完成
                    boot_result = subprocess.run(
                        [adb, "-s", self.adb_serial, "shell", "getprop", "sys.boot_completed"],
                        capture_output=True, encoding="utf-8", timeout=10
                    )
                    if boot_result.stdout.strip() == "1":
                        logger.info(f"AVD {self.adb_serial} 启动完成")
                        time.sleep(5)  # 额外等待应用就绪
                        return True
                    else:
                        logger.debug(f"等待 boot_completed... ({boot_result.stdout.strip()})")
            except Exception as e:
                logger.debug(f"等待设备: {e}")
            time.sleep(5)
        
        logger.error(f"等待 AVD 启动超时 ({timeout}s)")
        return False

    def stop(self):
        """关闭模拟器"""
        if self._emulator_process:
            logger.info("正在关闭 AVD 模拟器...")
            self._emulator_process.terminate()
            try:
                self._emulator_process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self._emulator_process.kill()
            logger.info("AVD 已关闭")


class AVDHeadlessTest:
    """AVD 无头测试执行器"""

    def __init__(self):
        self.avd_manager = None
        self.driver = None

    def setup(self) -> bool:
        """初始化测试环境"""
        # 1. 启动 AVD 无头模式（使用 Android 36 以避免 16KB 页面对齐问题）
        self.avd_manager = AVDHeadlessManager(avd_name="Pixel_6_Android36")
        if not self.avd_manager.start_headless():
            logger.error("AVD 启动失败")
            return False

        # 2. 启动 Appium Server
        self._start_appium_server()

        # 3. 创建 Driver
        return self._create_driver()

    def _start_appium_server(self, port: int = 4724):
        """启动 Appium Server"""
        import socket

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            sock.close()
            logger.info(f"Appium Server 已在端口 {port} 运行")
            return
        sock.close()

        appium_cmd = shutil.which("appium") or shutil.which("appium.cmd")
        if not appium_cmd:
            npm_global = os.path.join(os.environ.get("APPDATA", ""), "npm", "appium.cmd")
            if os.path.exists(npm_global):
                appium_cmd = npm_global

        if not appium_cmd:
            raise FileNotFoundError("找不到 appium 命令")

        logger.info(f"启动 Appium Server (端口: {port})...")
        subprocess.Popen(
            [appium_cmd, "-p", str(port), "--relaxed-security"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        for _ in range(30):
            time.sleep(1)
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                s.close()
                logger.info("Appium Server 启动成功")
                return
            s.close()

        raise RuntimeError("Appium Server 启动超时")

    def _create_driver(self) -> bool:
        """创建 Appium Driver"""
        import yaml
        from appium import webdriver
        from appium.options.android import UiAutomator2Options

        # 加载配置
        config_path = os.path.join(PROJECT_ROOT, "config", "config.yaml")
        with open(config_path, "r", encoding="utf-8") as f:
            config = yaml.safe_load(f)

        caps_cfg = config["caps"]

        options = UiAutomator2Options()
        options.platform_name = "Android"
        options.automation_name = "UiAutomator2"
        options.device_name = self.avd_manager.adb_serial  # 使用 AVD 设备
        options.app_package = caps_cfg.get("appPackage")
        options.app_activity = caps_cfg.get("appActivity")
        options.no_reset = caps_cfg.get("noReset", True)
        options.auto_grant_permissions = True
        options.new_command_timeout = 300

        # AVD 无头模式特有配置
        options.set_capability("skipServerInstallation", False)  # 确保安装 UiAutomator2
        options.set_capability("disableWindowAnimation", True)   # 禁用动画加速

        appium_url = f"http://127.0.0.1:4724"

        logger.info("=" * 60)
        logger.info("连接 Appium Server")
        logger.info(f"Appium URL: {appium_url}")
        logger.info(f"设备: {options.device_name}")
        logger.info(f"包名: {options.app_package}")
        logger.info("=" * 60)

        try:
            self.driver = webdriver.Remote(appium_url, options=options)
            self.driver.implicitly_wait(10)
            logger.info("Driver 创建成功")
            
            # 安装 APK（如果需要）
            apk_path = os.path.join(PROJECT_ROOT, config.get("apk", {}).get("path", "AIxingchen_3.1.1.apk"))
            if os.path.exists(apk_path):
                try:
                    self.driver.install_app(apk_path)
                    logger.info(f"APK 安装成功: {apk_path}")
                except Exception as e:
                    logger.warning(f"APK 安装失败（可能已安装）: {e}")
            
            return True
        except Exception as e:
            logger.error(f"创建 Driver 失败: {e}")
            return False

    def run_test(self):
        """运行测试"""
        if not self.driver:
            return False

        logger.info("=" * 50)
        logger.info("开始执行 AVD 无头测试...")
        logger.info("=" * 50)

        try:
            logger.info(f"当前 Activity: {self.driver.current_activity}")
            logger.info(f"窗口大小: {self.driver.get_window_size()}")

            screenshot_path = os.path.join(PROJECT_ROOT, "screenshots", "avd_headless_test.png")
            os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
            self.driver.save_screenshot(screenshot_path)
            logger.info(f"截图已保存: {screenshot_path}")

            logger.info("AVD 无头测试完成!")
            return True
        except Exception as e:
            logger.error(f"测试失败: {e}")
            return False

    def teardown(self):
        """清理资源"""
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Driver 已关闭")
            except Exception:
                pass

        # 可选：关闭模拟器
        # if self.avd_manager:
        #     self.avd_manager.stop()


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("Android Studio AVD 无头运行测试 Demo")
    logger.info("=" * 60)

    test = AVDHeadlessTest()

    try:
        if not test.setup():
            return 1

        success = test.run_test()
        return 0 if success else 1

    except Exception as e:
        logger.error(f"执行异常: {e}")
        import traceback
        traceback.print_exc()
        return 1

    finally:
        test.teardown()


if __name__ == "__main__":
    sys.exit(main())
