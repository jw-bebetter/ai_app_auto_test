"""
AVD 无头设备状态排查命令清单
============================

运行方式: python avd_status_check.py

常见问题说明：
=============
【Android 37 (15) 16KB 页面对齐问题】

问题现象：
  APP 启动后崩溃，显示错误：
  "This app isn't 16 KB compatible. ELF alignment check failed."
  "Kingdee CS keeps stopping"

问题原因：
  Android 15 (API 37) 强制要求所有 native libraries (.so 文件)
  必须符合 16KB 页面大小对齐（16 KB page size alignment）。
  
  金蝶 AI 星辰 APP 的 native libraries 未进行 16KB 对齐：
  - libgojni.so
  - libmapbufferjni.so
  - libreact_native_blob.so
  - libttboringssl.so
  - 等其他 .so 文件
  
  这些库的 LOAD segment 没有按 16KB 边界对齐，导致在 Android 15 上
  无法加载，APP 直接崩溃。

解决方案：
  方案1（推荐）：使用 Android 14 (API 34) 或 Android 15 早期版本 (API 36)
                这些版本不强制要求 16KB 对齐
  
  方案2：联系 APP 开发者，要求重新编译 native libraries，
         添加编译器标志：-Wl,-z,max-page-size=16384
  
  本项目采用方案1，创建了 Pixel_6_Android36 AVD：
  > sdkmanager "system-images;android-36;google_apis_playstore;x86_64"
  > avdmanager create avd -n Pixel_6_Android36 -k "system-images;android-36;google_apis_playstore;x86_64"

参考链接：
  https://developer.android.com/16kb-page-size
"""

import os
import subprocess
import sys

# 配置
ANDROID_HOME = os.environ.get("ANDROID_HOME", r"D:\SDK")
ADB = os.path.join(ANDROID_HOME, "platform-tools", "adb.exe")
EMULATOR = os.path.join(ANDROID_HOME, "emulator", "emulator.exe")
AVD_SERIAL = "emulator-5554"


def run_cmd(cmd: str, description: str = ""):
    """执行命令并打印结果"""
    print(f"\n{'='*60}")
    print(f"【{description}】")
    print(f"命令: {cmd}")
    print("-"*60)
    try:
        result = subprocess.run(
            cmd, shell=True, capture_output=True, encoding="utf-8", 
            errors="replace", timeout=30
        )
        output = result.stdout.strip() or result.stderr.strip() or "(无输出)"
        print(output)
        return output
    except subprocess.TimeoutExpired:
        print("⚠️ 命令超时")
        return ""
    except Exception as e:
        print(f"❌ 执行失败: {e}")
        return ""


def check_all():
    """执行所有检查"""
    print("\n" + "="*60)
    print("       AVD 无头设备状态排查报告")
    print("="*60)

    # 1. 基础设备状态
    run_cmd(f"{ADB} devices", "1. 设备连接状态")
    
    # 2. 设备是否在线
    run_cmd(f"{ADB} -s {AVD_SERIAL} get-state 2>&1", "2. 设备状态")
    
    # 3. 启动完成状态
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell getprop sys.boot_completed", "3. 系统启动完成")
    
    # 4. 屏幕分辨率
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell wm size", "4. 屏幕分辨率")
    
    # 5. 屏幕密度
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell wm density", "5. 屏幕密度")
    
    # 6. Android 版本
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell getprop ro.build.version.release", "6. Android 版本")
    
    # 7. API 级别
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell getprop ro.build.version.sdk", "7. API 级别")
    
    # 8. 设备型号
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell getprop ro.product.model", "8. 设备型号")
    
    # 9. 设备品牌
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell getprop ro.product.brand", "9. 设备品牌")
    
    # 10. CPU 架构
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell getprop ro.product.cpu.abi", "10. CPU 架构")
    
    # 11. 内存信息
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell cat /proc/meminfo | findstr MemTotal", "11. 总内存")
    
    # 12. 磁盘空间
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell df -h | findstr -v tmpfs", "12. 磁盘空间")
    
    # 13. 网络状态
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell ping -c 1 8.8.8.8 2>&1", "13. 网络连通性")
    
    # 14. 当前 Activity
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell dumpsys activity activities | findstr mResumedActivity", "14. 当前 Activity")
    
    # 15. APP 是否安装
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell pm list packages | findstr kdcloud", "15. 目标 APP 安装状态")
    
    # 16. APP 版本
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell dumpsys package com.kdcloudapp | findstr versionName", "16. APP 版本")
    
    # 17. 模拟器进程
    run_cmd('tasklist | findstr /i "qemu emulator"', "17. 模拟器进程")
    
    # 18. 可用 AVD 列表
    run_cmd(f"{EMULATOR} -list-avds", "18. 可用 AVD 列表")
    
    # 19. ADB 版本
    run_cmd(f"{ADB} version", "19. ADB 版本")
    
    # 20. 截图测试
    screenshot_path = os.path.join(os.path.dirname(__file__), "screenshots", "status_check.png")
    os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
    run_cmd(f"{ADB} -s {AVD_SERIAL} shell screencap -p /sdcard/status.png && {ADB} -s {AVD_SERIAL} pull /sdcard/status.png {screenshot_path}", "20. 截图测试")
    
    # 21. 检查 Android 版本是否可能有 16KB 兼容性问题
    api_level = run_cmd(f"{ADB} -s {AVD_SERIAL} shell getprop ro.build.version.sdk", "21. API 级别（检查 16KB 兼容性风险）")
    if api_level.strip().isdigit():
        api = int(api_level.strip())
        print("-" * 60)
        if api >= 37:
            print("[!] 警告: Android API >= 37 可能存在 16KB 页面对齐问题！")
            print("    如果 APP 崩溃，请使用 Android 36 或更低版本的 AVD")
            print("    或联系 APP 开发者重新编译 native libraries")
        elif api == 36:
            print("[OK] Android 36: 无 16KB 强制对齐要求，兼容性良好")
        else:
            print(f"[OK] Android {api}: 无 16KB 强制对齐要求")
    
    print("\n" + "="*60)
    print("       排查完成")
    print("="*60)


def print_quick_commands():
    """打印快速命令清单"""
    print("""
╔══════════════════════════════════════════════════════════════════╗
║                    AVD 无头设备排查命令速查表                      ║
╠══════════════════════════════════════════════════════════════════╣
║ 【设备状态】                                                       ║
║   adb devices                     # 查看连接设备                   ║
║   adb -s emulator-5554 get-state  # 检查设备状态                   ║
║   adb -s emulator-5554 shell getprop sys.boot_completed  # 启动完成║
║                                                                    ║
║ 【设备信息】                                                       ║
║   adb -s emulator-5554 shell wm size              # 分辨率         ║
║   adb -s emulator-5554 shell getprop ro.build.version.release  # 版本║
║   adb -s emulator-5554 shell getprop ro.build.version.sdk  # API   ║
║   adb -s emulator-5554 shell getprop ro.product.cpu.abi  # CPU架构 ║
║                                                                    ║
║ 【APP 状态】                                                       ║
║   adb -s emulator-5554 shell pm list packages | findstr kdcloud    ║
║   adb -s emulator-5554 shell dumpsys package com.kdcloudapp        ║
║                                                                    ║
║ 【网络测试】                                                       ║
║   adb -s emulator-5554 shell ping -c 1 8.8.8.8                     ║
║                                                                    ║
║ 【截图导出】                                                       ║
║   adb -s emulator-5554 shell screencap -p /sdcard/test.png         ║
║   adb -s emulator-5554 pull /sdcard/test.png .                     ║
║                                                                    ║
║ 【进程管理】                                                       ║
║   tasklist | findstr /i "qemu emulator"  # 查看模拟器进程          ║
║   taskkill /F /IM qemu-system-x86_64-headless.exe  # 强制关闭      ║
║   taskkill /F /IM emulator.exe                     # 关闭模拟器    ║
║                                                                    ║
║ 【AVD 管理】                                                       ║
║   D:\\SDK\\emulator\\emulator.exe -list-avds  # 列出 AVD            ║
║   D:\\SDK\\emulator\\emulator.exe -avd Pixel_6_Android36 -no-window ║
║   adb -s emulator-5554 emu kill  # 通过 ADB 关闭模拟器             ║
╚══════════════════════════════════════════════════════════════════╝
""")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--quick":
        print_quick_commands()
    else:
        print_quick_commands()
        check_all()
