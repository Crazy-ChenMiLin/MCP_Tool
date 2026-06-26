"""
工具注册表
==========
把 model 层所有业务函数按名称注册到一个字典里，
供实施 Agent 在执行计划时按 tool_name 查找并调用。

也注册了 agent 自身的三个函数（make_plan / execute_plan / get_last_record），
这样 agent 工具也可以被计划引用。
"""
from __future__ import annotations

from typing import Callable, Any

# ---- 文件板块（19 个） ----
from model.file import (
    read_text, write_text, append_text,
    list_dir, make_dir, delete_path, move_path, copy_path,
    get_info, get_tree, get_stats,
    search_by_name, search_by_content, search_by_regex,
    replace_text, replace_lines, insert_lines, delete_lines, replace_regex,
)

# ---- 计算板块（2 个） ----
from model.calc import add, multiply

# ---- 视觉板块（5 个） ----
from model.screen import (
    take_screenshot, get_active_window_info, get_mouse_position,
    ocr_screen_region, ocr_with_location,
)

# ---- 输入板块（5 个） ----
from model.input import (
    mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_press,
)

# ---- 进程管理板块（7 个） ----
from model.process import (
    launch_app, list_processes, kill_process, open_url, open_file,
    run_command, run_command_check,
)

# ============================================================
# 注册表：model 层函数名 -> 函数对象
# ============================================================
_TOOL_REGISTRY: dict[str, Callable[..., Any]] = {
    # 文件板块
    "read_text": read_text,
    "write_text": write_text,
    "append_text": append_text,
    "list_dir": list_dir,
    "make_dir": make_dir,
    "delete_path": delete_path,
    "move_path": move_path,
    "copy_path": copy_path,
    "get_info": get_info,
    "get_tree": get_tree,
    "get_stats": get_stats,
    "search_by_name": search_by_name,
    "search_by_content": search_by_content,
    "search_by_regex": search_by_regex,
    "replace_text": replace_text,
    "replace_lines": replace_lines,
    "insert_lines": insert_lines,
    "delete_lines": delete_lines,
    "replace_regex": replace_regex,
    # 计算板块
    "add": add,
    "multiply": multiply,
    # 视觉板块
    "take_screenshot": take_screenshot,
    "get_active_window_info": get_active_window_info,
    "get_mouse_position": get_mouse_position,
    "ocr_screen_region": ocr_screen_region,
    "ocr_with_location": ocr_with_location,
    # 输入板块
    "mouse_move": mouse_move,
    "mouse_click": mouse_click,
    "mouse_scroll": mouse_scroll,
    "keyboard_type": keyboard_type,
    "keyboard_press": keyboard_press,
    # 进程管理板块
    "launch_app": launch_app,
    "list_processes": list_processes,
    "kill_process": kill_process,
    "open_url": open_url,
    "open_file": open_file,
    "run_command": run_command,
    "run_command_check": run_command_check,
}


def get_tool(tool_name: str) -> Callable[..., Any] | None:
    """根据名称获取工具函数，不存在返回 None"""
    return _TOOL_REGISTRY.get(tool_name)


def get_all_tool_names() -> list[str]:
    """获取所有已注册工具的名称列表"""
    return list(_TOOL_REGISTRY.keys())


def get_tool_count() -> int:
    """获取已注册工具数量"""
    return len(_TOOL_REGISTRY)


def register_tool(name: str, func: Callable[..., Any]) -> None:
    """注册一个新工具（供 agent 工具注册自身使用）"""
    _TOOL_REGISTRY[name] = func
