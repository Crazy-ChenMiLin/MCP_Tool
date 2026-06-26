"""
调试日志模块
============
让用户在控制台看到 AI 从思考到执行的每一步操作。

默认关闭（DEBUG=False），CLI 启动时打开。
测试不受影响（测试不打开 DEBUG）。
"""
from __future__ import annotations

# 全局开关
DEBUG: bool = False


def enable_debug() -> None:
    """打开调试日志"""
    global DEBUG
    DEBUG = True


def disable_debug() -> None:
    """关闭调试日志"""
    global DEBUG
    DEBUG = False


def is_debug() -> bool:
    """当前是否开启调试"""
    return DEBUG


def log(stage: str, message: str) -> None:
    """打印一条调试日志"""
    if DEBUG:
        print(f"  [{stage}] {message}")


def separator(title: str = "") -> None:
    """打印分隔线，标记流程阶段切换"""
    if DEBUG:
        if title:
            print(f"\n  -- {title} {'-' * max(0, 40 - len(title))}")
        else:
            print(f"  {'-' * 44}")
