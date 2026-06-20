"""
文件板块包（model/file/）
========================
统一 re-export 文件操作全部函数，外部只需 from model.file import xxx 即可调用。

子模块：
- io      文件内容读写：read_text, write_text, append_text
- ops     文件/目录管理：list_dir, make_dir, delete_path, move_path, copy_path
- query   查询统计：get_info, get_tree, get_stats
- search  搜索：search_by_name, search_by_content, search_by_regex
- edit    文本编辑：replace_text, replace_lines, insert_lines, delete_lines, replace_regex
"""
from model.file.io import (
    read_text,
    write_text,
    append_text,
)
from model.file.ops import (
    list_dir,
    make_dir,
    delete_path,
    move_path,
    copy_path,
)
from model.file.query import (
    get_info,
    get_tree,
    get_stats,
)
from model.file.search import (
    search_by_name,
    search_by_content,
    search_by_regex,
)
from model.file.edit import (
    replace_text,
    replace_lines,
    insert_lines,
    delete_lines,
    replace_regex,
)

__all__ = [
    # io
    "read_text", "write_text", "append_text",
    # ops
    "list_dir", "make_dir", "delete_path", "move_path", "copy_path",
    # query
    "get_info", "get_tree", "get_stats",
    # search
    "search_by_name", "search_by_content", "search_by_regex",
    # edit
    "replace_text", "replace_lines", "insert_lines", "delete_lines", "replace_regex",
]
