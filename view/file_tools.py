"""
文件类 MCP 工具模块
====================
注册 19 个文件相关工具到 mcp 实例：

  目录浏览 (2):  list_directory, mkdir_dir
  文件读写 (3):  read_file, write_file, append_file
  文件管理 (5):  delete_file, move_file, copy_file, file_info, file_tree
  内容搜索 (4):  search_files, grep_in_files, regex_search, file_stats
  文本编辑 (5):  replace_text, replace_lines, insert_at_line, delete_lines, regex_replace
"""
from view.server import mcp
from config.settings import safe_check_path

from model.file_read import (
    list_dir, search_file, read_text, get_file_info, get_file_tree,
)
from model.file_write import (
    write_full, append_text, make_dir,
)
from model.file_manage import (
    delete_file as _delete_file,
    move_file as _move_file,
    copy_file as _copy_file,
)
from model.file_search import (
    grep_in_files as _grep_in_files,
    regex_search_files as _regex_search_files,
    get_file_stats as _get_file_stats,
)
from model.file_edit import (
    replace_text_content as _replace_text_content,
    replace_line_range as _replace_line_range,
    insert_at_line as _insert_at_line,
    delete_lines as _delete_lines,
    regex_replace_in_file as _regex_replace_in_file,
)


# ========== 目录浏览 ==========

@mcp.tool()
def list_directory(dir_path: str) -> str:
    """列出MCP_Test内指定文件夹内容，仅允许操作MCP_Test目录"""
    ok, data = safe_check_path(dir_path)
    if not ok:
        return data
    return list_dir(data)

@mcp.tool()
def mkdir_dir(dir_path: str) -> str:
    """在MCP_Test内部新建子文件夹"""
    ok, data = safe_check_path(dir_path)
    if not ok:
        return data
    return make_dir(data)


# ========== 文件读写 ==========

@mcp.tool()
def read_file(file_path: str) -> str:
    """读取MCP_Test内文本文件"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return read_text(data)

@mcp.tool()
def write_file(file_path: str, content: str) -> str:
    """覆盖写入MCP_Test内文件，不存在自动创建，原有内容清空"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return write_full(data, content)

@mcp.tool()
def append_file(file_path: str, content: str) -> str:
    """向MCP_Test内文件末尾追加文字，保留原有内容"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return append_text(data, content)


# ========== 文件管理 ==========

@mcp.tool()
def delete_file(file_path: str) -> str:
    """删除MCP_Test内的文件或空文件夹（非空目录不允许直接删除）"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return _delete_file(data)

@mcp.tool()
def move_file(src_path: str, dst_path: str) -> str:
    """移动或重命名MCP_Test内的文件/文件夹"""
    ok1, src_data = safe_check_path(src_path)
    if not ok1:
        return src_data
    ok2, dst_data = safe_check_path(dst_path)
    if not ok2:
        return dst_data
    return _move_file(src_data, dst_data)

@mcp.tool()
def copy_file(src_path: str, dst_path: str) -> str:
    """复制MCP_Test内的文件或整个目录"""
    ok1, src_data = safe_check_path(src_path)
    if not ok1:
        return src_data
    ok2, dst_data = safe_check_path(dst_path)
    if not ok2:
        return dst_data
    return _copy_file(src_data, dst_data)

@mcp.tool()
def file_info(file_path: str) -> str:
    """获取文件的详细信息：大小、类型、修改时间、创建时间、行数等"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return get_file_info(data)

@mcp.tool()
def file_tree(dir_path: str, max_depth: int = 3) -> str:
    """生成目录树结构，max_depth 控制最大深度（默认3层）"""
    ok, data = safe_check_path(dir_path)
    if not ok:
        return data
    return get_file_tree(data, max_depth)


# ========== 内容搜索 ==========

@mcp.tool()
def search_files(root_dir: str, keyword: str) -> str:
    """仅在MCP_Test内递归搜索文件名含关键词的文件"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return search_file(data, keyword)

@mcp.tool()
def grep_in_files(root_dir: str, pattern: str, file_exts: str = "") -> str:
    """在所有文件内容中搜索关键词，file_exts 用逗号分隔扩展名过滤（如 py,txt），留空则搜索所有文本文件"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return _grep_in_files(data, pattern, file_exts)

@mcp.tool()
def regex_search(root_dir: str, pattern: str, search_content: bool = True) -> str:
    """用正则表达式在文件名或文件内容中搜索，search_content=False 时仅搜索文件名"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return _regex_search_files(data, pattern, search_content)

@mcp.tool()
def file_stats(root_dir: str) -> str:
    """统计目录下所有文件的总大小、数量和类型分布"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return _get_file_stats(data)


# ========== 文本编辑 ==========

@mcp.tool()
def replace_text(file_path: str, old_text: str, new_text: str) -> str:
    """精准替换文件内指定文本，只修改匹配片段，其余内容完全保留"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return _replace_text_content(data, old_text, new_text)

@mcp.tool()
def replace_lines(file_path: str, start_line: int, end_line: int, new_lines: str) -> str:
    """按行号区间精准修改，只替换start_line到end_line之间的内容"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return _replace_line_range(data, start_line, end_line, new_lines)

@mcp.tool()
def insert_at_line(file_path: str, line_num: int, new_lines: str) -> str:
    """在第line_num行之后插入新内容，原第line_num行之后的内容自动下移"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return _insert_at_line(data, line_num, new_lines)

@mcp.tool()
def delete_lines(file_path: str, start_line: int, end_line: int) -> str:
    """删除start_line到end_line之间的所有行，后续行号自动上移"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return _delete_lines(data, start_line, end_line)

@mcp.tool()
def regex_replace(file_path: str, pattern: str, replacement: str, count: int = 0) -> str:
    """用正则表达式替换文件中的匹配文本，count=0 替换全部，count>0 仅替换前N次匹配"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return _regex_replace_in_file(data, pattern, replacement, count)
