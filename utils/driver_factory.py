import logging
from math import fabs
import os
import socket
import subprocess
import time

from appium import webdriver
from appium.options.android import UiAutomator2Options

from utils import load_config

logger = logging.getLogger(__name__)


class DriverFactory:
    """Appium Driver 工厂类"""

    _driver = None

    # ──────────────────────────────────────────────────────
    #  工具方法
    # ──────────────────────────────────────────────────────

    @staticmethod
    def _get_adb() -> str:
        android_home = os.environ.get("ANDROID_HOME", r"D:\SDK")
        return os.path.join(android_home, "platform-tools", "adb.exe")

    @staticmethod
    def _list_devices() -> list:
        """返回当前在线设备序列号列表"""
        adb = DriverFactory._get_adb()
        try:
            result = subprocess.run(
                [adb, "devices"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=10
            )
            devices = []
            for line in result.stdout.splitlines()[1:]:
                line = line.strip()
                if "\t" in line:
                    serial, status = line.split("\t", 1)
                    if status.strip() in ("device", "online"):
                        devices.append(serial.strip())
            logger.info(f"在线设备: {devices}")
            return devices
        except Exception as e:
            logger.warning(f"获取设备列表失败: {e}")
            return []

    # ──────────────────────────────────────────────────────
    #  夜神模拟器管理
    # ──────────────────────────────────────────────────────

    @staticmethod
    def _launch_nox(nox_cfg: dict):
        """启动夜神模拟器"""
        install_dir = nox_cfg.get("install_dir", r"D:\yeshen\Nox\bin")
        instance_index = nox_cfg.get("instance_index", 1)

        nox_console = os.path.join(install_dir, "NoxConsole.exe")
        if not os.path.exists(nox_console):
            raise FileNotFoundError(f"找不到 NoxConsole.exe: {nox_console}")

        # 使用 -index:x 格式启动（比 -name 更可靠）
        cmd = [nox_console, "launch", f"-index:{instance_index}"]
        logger.info(f"启动夜神模拟器: {' '.join(cmd)}")
        result = subprocess.run(
            cmd,
            capture_output=True, encoding="utf-8", errors="replace",
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
        )
        if result.stdout:
            logger.info(f"NoxConsole: {result.stdout.strip()}")
        if result.stderr:
            logger.warning(f"NoxConsole 错误: {result.stderr.strip()}")
        logger.info("夜神模拟器启动命令已发送，等待初始化...")
        time.sleep(15)

    @staticmethod
    def _wait_boot_completed(serial: str, timeout: int = 120):
        """等待 Android 系统完全启动"""
        adb = DriverFactory._get_adb()
        logger.info(f"等待设备 {serial} 系统启动完成...")
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                result = subprocess.run(
                    [adb, "-s", serial, "shell", "getprop", "sys.boot_completed"],
                    capture_output=True, encoding="utf-8", errors="replace", timeout=5
                )
                if (result.stdout or "").strip() == "1":
                    logger.info("系统启动完成")
                    time.sleep(3)
                    return
            except Exception:
                pass
            time.sleep(3)
        logger.warning("等待 boot_completed 超时，继续...")

    # ──────────────────────────────────────────────────────
    #  设备就绪
    # ──────────────────────────────────────────────────────

    @staticmethod
    def ensure_device(config: dict = None) -> str:
        """
        确保有可用设备在线并返回其序列号。
        流程：
          1. 重启 adb server（kill-server + start-server），清除设备缓存
          2. 尝试连接模拟器 ADB 端口
          3. 检测是否有在线设备
          4. 若无设备 → 自动启动夜神模拟器
          5. 等待设备上线并 boot 完成
        """
        if config is None:
            config = load_config()

        adb = DriverFactory._get_adb()
        nox_cfg = config.get("nox", {})
        nox_adb_host = nox_cfg.get("adb_host", "127.0.0.1:62001")

        # 重启 adb server，清除旧连接缓存，确保设备列表准确
        logger.info("重启 adb server（kill-server + start-server）...")
        subprocess.run([adb, "kill-server"],
                       capture_output=True, encoding="utf-8", errors="replace", timeout=10)
        time.sleep(1)
        subprocess.run([adb, "start-server"],
                       capture_output=True, encoding="utf-8", errors="replace", timeout=15)
        time.sleep(1)

        # 尝试连接夜神模拟器 ADB 端口
        logger.info(f"尝试连接夜神模拟器: {nox_adb_host}")
        subprocess.run([adb, "connect", nox_adb_host],
                       capture_output=True, encoding="utf-8", errors="replace", timeout=10)
        time.sleep(2)

        # 检测在线设备
        devices = DriverFactory._list_devices()
        if devices:
            preferred = nox_adb_host if nox_adb_host in devices else devices[0]
            logger.info(f"检测到在线设备: {preferred}")
            return preferred

        # 无设备 → 启动夜神模拟器
        logger.info("未检测到在线设备，正在启动夜神模拟器...")
        DriverFactory._launch_nox(nox_cfg)

        # 等待设备上线
        boot_timeout = nox_cfg.get("boot_timeout", 180)
        logger.info(f"等待模拟器启动（最长 {boot_timeout}s）...")
        deadline = time.time() + boot_timeout
        while time.time() < deadline:
            # 重新尝试连接
            subprocess.run([adb, "connect", nox_adb_host],
                           capture_output=True, timeout=10)
            devices = DriverFactory._list_devices()
            if devices:
                serial = nox_adb_host if nox_adb_host in devices else devices[0]
                logger.info(f"模拟器已上线: {serial}")
                DriverFactory._wait_boot_completed(serial)
                DriverFactory.ensure_apks_installed(serial, config)
                return serial
            time.sleep(5)

        raise RuntimeError(f"等待 {boot_timeout}s 后模拟器仍未上线")

    # ──────────────────────────────────────────────────────
    #  Appium Server
    # ──────────────────────────────────────────────────────

    @staticmethod
    def start_appium_server(port: int = 4723):
        """后台启动 Appium Server（如果未运行）"""
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sock.connect_ex(("127.0.0.1", port)) == 0:
            sock.close()
            logger.info(f"Appium Server 已在端口 {port} 运行")
            return
        sock.close()

        import shutil
        appium_cmd = shutil.which("appium") or shutil.which("appium.cmd")
        if not appium_cmd:
            npm_global = os.path.join(os.environ.get("APPDATA", ""), "npm", "appium.cmd")
            if os.path.exists(npm_global):
                appium_cmd = npm_global
        if not appium_cmd:
            raise FileNotFoundError("找不到 appium 命令，请执行: npm install -g appium")

        # 确保子进程能找到正确的 adb
        env = os.environ.copy()
        android_home = env.get("ANDROID_HOME", r"D:\SDK")
        env.setdefault("ANDROID_HOME", android_home)
        env.setdefault("ANDROID_SDK_ROOT", android_home)
        sdk_tools = os.path.join(android_home, "platform-tools")
        if sdk_tools not in env.get("PATH", ""):
            env["PATH"] = sdk_tools + os.pathsep + env.get("PATH", "")

        logger.info(f"正在启动 Appium Server (端口: {port})...")
        subprocess.Popen(
            [appium_cmd, "-p", str(port), "--relaxed-security"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW if hasattr(subprocess, "CREATE_NO_WINDOW") else 0,
        )

        for _ in range(30):
            time.sleep(1)
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                s.close()
                logger.info("Appium Server 启动成功")
                return
            s.close()
        raise RuntimeError(f"Appium Server 在 30 秒内未启动 (端口: {port})")

    # ──────────────────────────────────────────────────────
    #  Driver 创建
    # ──────────────────────────────────────────────────────

    @classmethod
    def create_driver(cls, config: dict = None):
        if config is None:
            config = load_config()

        caps_cfg = config["caps"]
        appium_url = config["appium"]["server"]
        timeout_cfg = config.get("timeout", {})

        options = UiAutomator2Options()
        options.platform_name = caps_cfg.get("platformName", "Android")
        options.automation_name = caps_cfg.get("automationName", "UiAutomator2")
        options.device_name = caps_cfg.get("deviceName", "127.0.0.1:62001")
        options.app_package = caps_cfg.get("appPackage")
        options.app_activity = caps_cfg.get("appActivity")
        options.no_reset = caps_cfg.get("noReset", True)

        # noReset=false 时需要提供 app 路径，Appium 才会执行卸载重装
        if not options.no_reset:
            apk_cfg = config.get("apk", {})
            apk_path = apk_cfg.get("path", "")
            if apk_path and not os.path.isabs(apk_path):
                project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                apk_path = os.path.join(project_root, apk_path)
            if apk_path and os.path.exists(apk_path):
                options.app = apk_path
                logger.info(f"noReset=false，设置 app 路径: {apk_path}")
            else:
                logger.warning(f"noReset=false 但 APK 不存在: {apk_path}，将跳过重装")
        options.auto_grant_permissions = caps_cfg.get("autoGrantPermissions", True)
        options.new_command_timeout = caps_cfg.get("newCommandTimeout", 300)

        if caps_cfg.get("skipServerInstallation"):
            options.set_capability("skipServerInstallation", True)
        if caps_cfg.get("unicodeKeyboard"):
            options.set_capability("unicodeKeyboard", True)
        if caps_cfg.get("resetKeyboard"):
            options.set_capability("resetKeyboard", True)
        if caps_cfg.get("appWaitDuration"):
            options.set_capability("appWaitDuration", caps_cfg["appWaitDuration"])

        logger.info(f"正在连接 Appium Server: {appium_url}")
        logger.info(f"设备: {caps_cfg.get('deviceName')}, 包名: {caps_cfg.get('appPackage')}")

        driver = webdriver.Remote(appium_url, options=options)
        driver.implicitly_wait(timeout_cfg.get("implicit_wait", 10))

        # noReset=true 不会自动启动 APP，手动激活
        if caps_cfg.get("noReset", True):
            app_package = caps_cfg.get("appPackage")
            app_activity = caps_cfg.get("appActivity")
            if app_package and app_activity:
                logger.info(f"启动 APP: {app_package}/{app_activity}")
                try:
                    driver.start_activity(app_package, app_activity)
                    time.sleep(3)
                except Exception as e:
                    logger.warning(f"启动 Activity 失败: {e}")

        cls._driver = driver
        logger.info("Appium Driver 创建成功")
        return driver

    @classmethod
    def quit_driver(cls):
        if cls._driver:
            try:
                cls._driver.quit()
                logger.info("Appium Driver 已关闭")
            except Exception as e:
                logger.warning(f"关闭 Driver 异常: {e}")
            finally:
                cls._driver = None

    # ──────────────────────────────────────────────────────
    #  APK 安装
    # ──────────────────────────────────────────────────────

    @staticmethod
    def _is_package_installed(serial: str, package_name: str) -> bool:
        adb = DriverFactory._get_adb()
        result = subprocess.run(
            [adb, "-s", serial, "shell", "pm", "list", "packages", package_name],
            capture_output=True, encoding="utf-8", errors="replace", timeout=15
        )
        installed = f"package:{package_name}" in (result.stdout or "")
        logger.info(f"包 {package_name} 已安装: {installed}")
        return installed

    @staticmethod
    def _install_apk(serial: str, apk_path: str, label: str = "") -> bool:
        adb = DriverFactory._get_adb()
        if not os.path.exists(apk_path):
            logger.warning(f"APK 不存在，跳过: {apk_path}")
            return False
        label = label or os.path.basename(apk_path)
        logger.info(f"安装 {label}: {apk_path}")
        result = subprocess.run(
            [adb, "-s", serial, "install", "-r", "-g", apk_path],
            capture_output=True, encoding="utf-8", errors="replace", timeout=120
        )
        output = ((result.stdout or "") + (result.stderr or "")).strip()
        if "Success" in output or result.returncode == 0:
            logger.info(f"{label} 安装成功")
            return True
        logger.error(f"{label} 安装失败: {output}")
        return False

    @classmethod
    def ensure_apks_installed(cls, serial: str, config: dict = None):
        """新启动的模拟器上自动安装必要 APK"""
        if config is None:
            config = load_config()

        caps_cfg = config.get("caps", {})
        app_package = caps_cfg.get("appPackage", "")
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        # 1. 目标 APP
        apk_cfg = config.get("apk", {})
        app_apk = apk_cfg.get("path", "")
        if app_apk and not os.path.isabs(app_apk):
            app_apk = os.path.join(project_root, app_apk)
        if not app_apk or not os.path.exists(app_apk):
            for f in os.listdir(project_root):
                if f.endswith(".apk") and app_package.split(".")[-1].lower() in f.lower():
                    app_apk = os.path.join(project_root, f)
                    break

        if app_apk and app_package:
            if not cls._is_package_installed(serial, app_package):
                cls._install_apk(serial, app_apk, "目标 APP")
            else:
                logger.info(f"目标 APP 已安装，跳过")

        # 2. Appium Settings
        home = os.path.expanduser("~")
        settings_apk = os.path.join(
            home, ".appium", "node_modules",
            "appium-uiautomator2-driver", "node_modules",
            "io.appium.settings", "apks", "settings_apk-debug.apk"
        )
        if not cls._is_package_installed(serial, "io.appium.settings"):
            if os.path.exists(settings_apk):
                cls._install_apk(serial, settings_apk, "Appium Settings")

        # 3. UiAutomator2 Server
        server_apks_dir = os.path.join(
            home, ".appium", "node_modules",
            "appium-uiautomator2-driver", "node_modules",
            "appium-uiautomator2-server", "apks"
        )
        if not cls._is_package_installed(serial, "io.appium.uiautomator2.server"):
            if os.path.isdir(server_apks_dir):
                for f in os.listdir(server_apks_dir):
                    if f.endswith(".apk"):
                        cls._install_apk(serial, os.path.join(server_apks_dir, f), f)
