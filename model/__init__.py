"""
业务层（model/）— 纯业务逻辑，无 MCP 依赖，可单独单元测试

板块子包索引
============================
model/file/    — 文件板块（读写/管理/查询/搜索/编辑，共 16 个函数）
model/calc/    — 计算板块（add, multiply）
model/screen/  — 视觉板块（截图/窗口/鼠标/OCR，共 5 个函数）
model/input/   — 输入板块（鼠标/键盘，共 5 个函数）
model/process/ — 进程管理板块（启动/查询/关闭进程、打开URL/文件，共 5 个函数）

统一 re-export，外部只需 from model import xxx 即可调用。
新增板块只需建一个子包，在这里加一行 re-export。
"""

# 文件板块
from model.file import (
    read_text, write_text, append_text,
    list_dir, make_dir, delete_path, move_path, copy_path,
    get_info, get_tree, get_stats,
    search_by_name, search_by_content, search_by_regex,
    replace_text, replace_lines, insert_lines, delete_lines, replace_regex,
)

# 计算板块
from model.calc import (
    add, multiply,
)

# 视觉板块
from model.screen import (
    take_screenshot, get_active_window_info, get_mouse_position,
    ocr_screen_region, ocr_with_location,
)

# 输入板块
from model.input import (
    mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_press,
)

# 进程管理板块
from model.process import (
    launch_app, list_processes, kill_process, open_url, open_file,
)

__all__ = [
    # file 板块
    "read_text", "write_text", "append_text",
    "list_dir", "make_dir", "delete_path", "move_path", "copy_path",
    "get_info", "get_tree", "get_stats",
    "search_by_name", "search_by_content", "search_by_regex",
    "replace_text", "replace_lines", "insert_lines", "delete_lines", "replace_regex",
    # calc 板块
    "add", "multiply",
    # screen 板块
    "take_screenshot", "get_active_window_info", "get_mouse_position",
    "ocr_screen_region", "ocr_with_location",
    # input 板块
    "mouse_move", "mouse_click", "mouse_scroll", "keyboard_type", "keyboard_press",
    # process 板块
    "launch_app", "list_processes", "kill_process", "open_url", "open_file",
]
