"""
Model 层 — 纯业务逻辑（无 MCP 依赖，可单独单元测试）

子模块索引
==========
file_read.py    — 读取操作：list_dir, search_file, read_text, get_file_info, get_file_tree
file_write.py   — 写入操作：write_full, append_text, make_dir
file_manage.py  — 管理操作：delete_file, move_file, copy_file
file_search.py  — 搜索操作：grep_in_files, regex_search_files, get_file_stats
file_edit.py    — 编辑操作：replace_text_content, replace_line_range, insert_at_line, delete_lines, regex_replace_in_file
calc_ops.py     — 计算操作：add, multiply

统一 re-export，外部只需 from model import xxx 即可调用
"""

# 读取类
from model.file_read import (
    list_dir,
    search_file,
    read_text,
    get_file_info,
    get_file_tree,
)

# 写入类
from model.file_write import (
    write_full,
    append_text,
    make_dir,
)

# 管理类
from model.file_manage import (
    delete_file,
    move_file,
    copy_file,
)

# 搜索类
from model.file_search import (
    grep_in_files,
    regex_search_files,
    get_file_stats,
)

# 编辑类
from model.file_edit import (
    replace_text_content,
    replace_line_range,
    insert_at_line,
    delete_lines,
    regex_replace_in_file,
)

# 计算类
from model.calc_ops import (
    add,
    multiply,
)

__all__ = [
    # file_read
    "list_dir", "search_file", "read_text", "get_file_info", "get_file_tree",
    # file_write
    "write_full", "append_text", "make_dir",
    # file_manage
    "delete_file", "move_file", "copy_file",
    # file_search
    "grep_in_files", "regex_search_files", "get_file_stats",
    # file_edit
    "replace_text_content", "replace_line_range", "insert_at_line", "delete_lines", "regex_replace_in_file",
    # calc_ops
    "add", "multiply",
]
