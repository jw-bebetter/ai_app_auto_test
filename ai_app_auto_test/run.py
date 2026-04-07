"""
运行入口脚本 - 一键启动测试。
用法:
    python run.py                    # 运行所有测试
    python run.py -m homepage        # 只运行首页测试
    python run.py -m card            # 只运行卡片测试
    python run.py -k test_app_launch # 运行指定测试
"""
import os
import sys

import pytest

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(PROJECT_ROOT)

if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)


def main():
    # 确保 reports 目录存在
    os.makedirs(os.path.join(PROJECT_ROOT, "reports"), exist_ok=True)

    args = [
        "-v",
        "-s",
        "--tb=short",
        f"--html={os.path.join(PROJECT_ROOT, 'reports', 'report.html')}",
        "--self-contained-html",
    ]

    # 传入命令行额外参数（如 -m homepage, -k xxx）
    if len(sys.argv) > 1:
        args.extend(sys.argv[1:])

    exit_code = pytest.main(args)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
