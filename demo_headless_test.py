"""
无头运行 App 测试 Demo
======================

演示如何以无界面模式运行 Appium 自动化测试：
1. 夜神模拟器无头模式启动 (-noWindow)
2. Appium Server 后台运行
3. 测试执行完毕后清理资源

使用方法：
    python demo_headless_test.py

注意：
    - 夜神模拟器 6.x 版本支持 -noWindow 参数
    - 首次运行需要确保设备已配置完成
"""

import os
import sys
import time
import subprocess
import logging

# 设置项目路径
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

# 设置 ANDROID_HOME
os.environ.setdefault("ANDROID_HOME", r"D:\SDK")
os.environ.setdefault("ANDROID_SDK_ROOT", r"D:\SDK")

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger(__name__)


class HeadlessNoxManager:
    """夜神模拟器无头模式管理器"""

    def __init__(self, nox_install_dir: str = r"D:\yeshen\Nox\bin", instance_index: int = 1):
        self.install_dir = nox_install_dir
        self.instance_index = instance_index
        self.nox_console = os.path.join(nox_install_dir, "NoxConsole.exe")
        self.nox_exe = os.path.join(nox_install_dir, "Nox.exe")
        self.adb_host = f"127.0.0.1:{62001 + (instance_index - 1) * 10 + 24}"
        self._process = None

    def get_adb_path(self) -> str:
        """获取 ADB 路径"""
        android_home = os.environ.get("ANDROID_HOME", r"D:\SDK")
        return os.path.join(android_home, "platform-tools", "adb.exe")

    def is_device_online(self) -> bool:
        """检查设备是否在线"""
        adb = self.get_adb_path()
        try:
            # 先尝试连接
            subprocess.run([adb, "connect", self.adb_host],
                         capture_output=True, timeout=10)
            # 检查设备列表
            result = subprocess.run([adb, "devices"],
                                   capture_output=True, encoding="utf-8", timeout=10)
            return self.adb_host in result.stdout and "device" in result.stdout
        except Exception as e:
            logger.warning(f"检查设备状态失败: {e}")
            return False

    def start_headless(self) -> bool:
        """
        以无头模式启动夜神模拟器
        返回: 是否成功启动
        """
        # 检查是否已在线
        if self.is_device_online():
            logger.info(f"设备 {self.adb_host} 已在线，无需启动")
            return True

        # 方案1: 使用 NoxConsole.exe + -noWindow 参数
        if os.path.exists(self.nox_console):
            logger.info(f"无头模式启动夜神模拟器 (NoxConsole)...")
            cmd = [self.nox_console, "launch", f"-index:{self.instance_index}", "-noWindow"]
            logger.info(f"执行命令: {' '.join(cmd)}")
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            
            if result.returncode == 0 or "success" in result.stdout.lower():
                logger.info("无头模式启动命令已发送")
                return self._wait_device_online()
            else:
                logger.warning(f"NoxConsole 启动失败: {result.stderr}")

        # 方案2: 使用 Nox.exe 直接启动（带虚拟显示器参数）
        if os.path.exists(self.nox_exe):
            logger.info(f"尝试使用 Nox.exe 无头模式...")
            # Nox.exe 支持 -noWindow 参数（需要夜神 6.x+ 版本）
            cmd = [self.nox_exe, "-noWindow", f"-index:{self.instance_index}"]
            logger.info(f"执行命令: {' '.join(cmd)}")
            
            # 使用 CREATE_NO_WINDOW 隐藏控制台
            self._process = subprocess.Popen(
                cmd,
                creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
                close_fds=True
            )
            logger.info(f"Nox.exe 已后台启动 (PID: {self._process.pid})")
            return self._wait_device_online()

        logger.error("找不到夜神模拟器可执行文件")
        return False

    def _wait_device_online(self, timeout: int = 120) -> bool:
        """等待设备上线"""
        adb = self.get_adb_path()
        logger.info(f"等待设备 {self.adb_host} 上线 (超时: {timeout}s)...")
        
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                # 尝试连接
                subprocess.run([adb, "connect", self.adb_host],
                             capture_output=True, timeout=10)
                time.sleep(2)
                
                # 检查是否在线
                result = subprocess.run([adb, "devices"],
                                       capture_output=True, encoding="utf-8", timeout=10)
                if self.adb_host in result.stdout and "device" in result.stdout:
                    logger.info(f"设备 {self.adb_host} 已上线")
                    
                    # 等待系统启动完成
                    self._wait_boot_completed()
                    return True
            except Exception as e:
                logger.debug(f"等待设备: {e}")
            
            time.sleep(5)
        
        logger.error(f"等待设备上线超时 ({timeout}s)")
        return False

    def _wait_boot_completed(self, timeout: int = 60):
        """等待 Android 系统启动完成"""
        adb = self.get_adb_path()
        deadline = time.time() + timeout
        
        while time.time() < deadline:
            try:
                result = subprocess.run(
                    [adb, "-s", self.adb_host, "shell", "getprop", "sys.boot_completed"],
                    capture_output=True, encoding="utf-8", timeout=5
                )
                if result.stdout.strip() == "1":
                    logger.info("Android 系统启动完成")
                    time.sleep(2)
                    return
            except Exception:
                pass
            time.sleep(2)

    def stop(self):
        """停止模拟器"""
        if os.path.exists(self.nox_console):
            logger.info("正在关闭夜神模拟器...")
            subprocess.run(
                [self.nox_console, "quit", f"-index:{self.instance_index}"],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            logger.info("模拟器已关闭")


class HeadlessAppiumTest:
    """无头 Appium 测试执行器"""

    def __init__(self, config_path: str = None):
        self.config = self._load_config(config_path)
        self.driver = None
        self.nox_manager = None

    def _load_config(self, config_path: str) -> dict:
        """加载配置"""
        import yaml
        if config_path is None:
            config_path = os.path.join(PROJECT_ROOT, "config", "config.yaml")
        
        with open(config_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    def setup(self) -> bool:
        """
        初始化测试环境
        1. 启动无头模拟器
        2. 启动 Appium Server
        3. 创建 Driver
        """
        # 1. 启动无头模拟器
        nox_cfg = self.config.get("nox", {})
        self.nox_manager = HeadlessNoxManager(
            nox_install_dir=nox_cfg.get("install_dir", r"D:\yeshen\Nox\bin"),
            instance_index=nox_cfg.get("instance_index", 1)
        )
        
        if not self.nox_manager.start_headless():
            logger.error("无头模拟器启动失败")
            return False

        # 2. 启动 Appium Server
        self._start_appium_server()

        # 3. 创建 Driver
        return self._create_driver()

    def _start_appium_server(self, port: int = 4723):
        """启动 Appium Server"""
        import socket
        import shutil

        # 检查是否已运行
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            sock.close()
            logger.info(f"Appium Server 已在端口 {port} 运行")
            return
        
        sock.close()

        # 查找 appium 命令
        appium_cmd = shutil.which("appium") or shutil.which("appium.cmd")
        if not appium_cmd:
            npm_global = os.path.join(os.environ.get("APPDATA", ""), "npm", "appium.cmd")
            if os.path.exists(npm_global):
                appium_cmd = npm_global
        
        if not appium_cmd:
            raise FileNotFoundError("找不到 appium 命令")

        logger.info(f"启动 Appium Server (端口: {port})...")
        
        # 后台启动
        subprocess.Popen(
            [appium_cmd, "-p", str(port), "--relaxed-security"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW
        )

        # 等待就绪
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
        from appium import webdriver
        from appium.options.android import UiAutomator2Options

        caps_cfg = self.config["caps"]
        appium_url = self.config["appium"]["server"]

        options = UiAutomator2Options()
        options.platform_name = caps_cfg.get("platformName", "Android")
        options.automation_name = caps_cfg.get("automationName", "UiAutomator2")
        options.device_name = caps_cfg.get("deviceName", "127.0.0.1:62025")
        options.app_package = caps_cfg.get("appPackage")
        options.app_activity = caps_cfg.get("appActivity")
        options.no_reset = caps_cfg.get("noReset", True)
        options.auto_grant_permissions = caps_cfg.get("autoGrantPermissions", True)
        options.new_command_timeout = caps_cfg.get("newCommandTimeout", 300)

        # 无头模式特有配置
        options.set_capability("disableWindowAnimation", True)  # 禁用窗口动画加速执行

        logger.info(f"连接 Appium: {appium_url}")
        logger.info(f"设备: {options.device_name}, 包名: {options.app_package}")

        try:
            self.driver = webdriver.Remote(appium_url, options=options)
            self.driver.implicitly_wait(10)
            logger.info("Driver 创建成功")
            
            # 启动 APP (使用 mobile: startActivity 命令)
            if caps_cfg.get("noReset", True):
                try:
                    self.driver.execute_script('mobile: startActivity', {
                        'component': f"{caps_cfg.get('appPackage')}/{caps_cfg.get('appActivity')}"
                    })
                    time.sleep(3)
                except Exception as e:
                    logger.warning(f"启动 Activity 失败: {e}")
            
            return True
        except Exception as e:
            logger.error(f"创建 Driver 失败: {e}")
            return False

    def run_simple_test(self):
        """运行简单测试示例"""
        if not self.driver:
            logger.error("Driver 未初始化")
            return False

        logger.info("=" * 50)
        logger.info("开始执行简单测试...")
        logger.info("=" * 50)

        try:
            # 获取设备信息
            logger.info(f"当前 Activity: {self.driver.current_activity}")
            logger.info(f"窗口大小: {self.driver.get_window_size()}")

            # 截图保存
            screenshot_path = os.path.join(PROJECT_ROOT, "screenshots", "headless_test.png")
            os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
            self.driver.save_screenshot(screenshot_path)
            logger.info(f"截图已保存: {screenshot_path}")

            # 获取页面源码
            source = self.driver.page_source
            source_path = os.path.join(PROJECT_ROOT, "screenshots", "headless_source.xml")
            with open(source_path, "w", encoding="utf-8") as f:
                f.write(source)
            logger.info(f"页面源码已保存: {source_path}")

            logger.info("简单测试完成!")
            return True

        except Exception as e:
            logger.error(f"测试执行失败: {e}")
            return False

    def teardown(self):
        """清理资源"""
        # 关闭 Driver
        if self.driver:
            try:
                self.driver.quit()
                logger.info("Driver 已关闭")
            except Exception as e:
                logger.warning(f"关闭 Driver 异常: {e}")

        # 关闭模拟器（可选，默认保持运行以便下次测试）
        # if self.nox_manager:
        #     self.nox_manager.stop()


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("无头运行 App 测试 Demo")
    logger.info("=" * 60)

    test = HeadlessAppiumTest()

    try:
        # 初始化环境
        if not test.setup():
            logger.error("环境初始化失败")
            return 1

        # 运行测试
        success = test.run_simple_test()

        return 0 if success else 1

    except KeyboardInterrupt:
        logger.info("用户中断")
        return 130

    except Exception as e:
        logger.error(f"执行异常: {e}")
        import traceback
        traceback.print_exc()
        return 1

    finally:
        # 清理资源
        test.teardown()
        logger.info("测试结束")


if __name__ == "__main__":
    sys.exit(main())
