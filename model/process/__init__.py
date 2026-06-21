"""
进程管理板块包（model/process/）
===============================
统一 re-export 进程管理函数。

子模块：
- manager  启动/查询/关闭进程、打开URL/文件：launch_app, list_processes, kill_process, open_url, open_file
"""
from model.process.manager import (
    launch_app,
    list_processes,
    kill_process,
    open_url,
    open_file,
)

__all__ = [
    "launch_app",
    "list_processes",
    "kill_process",
    "open_url",
    "open_file",
]
