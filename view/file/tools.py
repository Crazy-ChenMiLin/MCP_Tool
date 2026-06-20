"""
文件板块 MCP 工具模块
====================
注册 19 个文件相关工具，命名规范：板块前缀 + 动作

  文件IO (3):    file_read, file_write, file_append
  文件管理 (5):  dir_list, dir_make, file_delete, file_move, file_copy
  查询统计 (3):  file_info, dir_tree, dir_stats
  内容搜索 (3):  search_name, search_content, search_regex
  文本编辑 (5):  edit_replace, edit_lines, edit_insert, edit_delete, edit_regex
"""
from view.server import mcp
from config.settings import safe_check_path

# 从 file 子包统一导入（不需要知道具体在哪个子模块）
from model.file import (
    read_text, write_text, append_text,
    list_dir, make_dir, delete_path, move_path, copy_path,
    get_info, get_tree, get_stats,
    search_by_name, search_by_content, search_by_regex,
    replace_text, replace_lines, insert_lines, delete_lines, replace_regex,
)


# ========== 文件IO ==========

@mcp.tool()
def file_read(file_path: str) -> str:
    """读取MCP_Test内文本文件"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return read_text(data)

@mcp.tool()
def file_write(file_path: str, content: str) -> str:
    """覆盖写入MCP_Test内文件，不存在自动创建，原有内容清空"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return write_text(data, content)

@mcp.tool()
def file_append(file_path: str, content: str) -> str:
    """向MCP_Test内文件末尾追加文字，保留原有内容"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return append_text(data, content)


# ========== 文件管理 ==========

@mcp.tool()
def dir_list(dir_path: str) -> str:
    """列出MCP_Test内指定文件夹内容"""
    ok, data = safe_check_path(dir_path)
    if not ok:
        return data
    return list_dir(data)

@mcp.tool()
def dir_make(dir_path: str) -> str:
    """在MCP_Test内部新建子文件夹"""
    ok, data = safe_check_path(dir_path)
    if not ok:
        return data
    return make_dir(data)

@mcp.tool()
def file_delete(file_path: str) -> str:
    """删除MCP_Test内的文件或空文件夹（非空目录不允许直接删除）"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return delete_path(data)

@mcp.tool()
def file_move(src_path: str, dst_path: str) -> str:
    """移动或重命名MCP_Test内的文件/文件夹"""
    ok1, src_data = safe_check_path(src_path)
    if not ok1:
        return src_data
    ok2, dst_data = safe_check_path(dst_path)
    if not ok2:
        return dst_data
    return move_path(src_data, dst_data)

@mcp.tool()
def file_copy(src_path: str, dst_path: str) -> str:
    """复制MCP_Test内的文件或整个目录"""
    ok1, src_data = safe_check_path(src_path)
    if not ok1:
        return src_data
    ok2, dst_data = safe_check_path(dst_path)
    if not ok2:
        return dst_data
    return copy_path(src_data, dst_data)


# ========== 查询统计 ==========

@mcp.tool()
def file_info(file_path: str) -> str:
    """获取文件的详细信息：大小、类型、修改时间、创建时间、行数等"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return get_info(data)

@mcp.tool()
def dir_tree(dir_path: str, max_depth: int = 3) -> str:
    """生成目录树结构，max_depth 控制最大深度（默认3层）"""
    ok, data = safe_check_path(dir_path)
    if not ok:
        return data
    return get_tree(data, max_depth)

@mcp.tool()
def dir_stats(root_dir: str) -> str:
    """统计目录下所有文件的总大小、数量和类型分布"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return get_stats(data)


# ========== 内容搜索 ==========

@mcp.tool()
def search_name(root_dir: str, keyword: str) -> str:
    """在MCP_Test内递归搜索文件名含关键词的文件"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return search_by_name(data, keyword)

@mcp.tool()
def search_content(root_dir: str, pattern: str, file_exts: str = "") -> str:
    """在文件内容中搜索关键词，file_exts 用逗号分隔扩展名过滤（如 py,txt）"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return search_by_content(data, pattern, file_exts)

@mcp.tool()
def search_regex(root_dir: str, pattern: str, search_content: bool = True) -> str:
    """用正则表达式在文件名或文件内容中搜索，search_content=False 时仅搜索文件名"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return search_by_regex(data, pattern, search_content)


# ========== 文本编辑 ==========

@mcp.tool()
def edit_replace(file_path: str, old_text: str, new_text: str) -> str:
    """精准替换文件内指定文本，只修改匹配片段，其余内容完全保留"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return replace_text(data, old_text, new_text)

@mcp.tool()
def edit_lines(file_path: str, start_line: int, end_line: int, new_lines: str) -> str:
    """按行号区间精准修改，只替换start_line到end_line之间的内容"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return replace_lines(data, start_line, end_line, new_lines)

@mcp.tool()
def edit_insert(file_path: str, line_num: int, new_lines: str) -> str:
    """在第line_num行之后插入新内容，原第line_num行之后的内容自动下移"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return insert_lines(data, line_num, new_lines)

@mcp.tool()
def edit_delete(file_path: str, start_line: int, end_line: int) -> str:
    """删除start_line到end_line之间的所有行，后续行号自动上移"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return delete_lines(data, start_line, end_line)

@mcp.tool()
def edit_regex(file_path: str, pattern: str, replacement: str, count: int = 0) -> str:
    """用正则表达式替换文件中的匹配文本，count=0 替换全部，count>0 仅替换前N次匹配"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return replace_regex(data, pattern, replacement, count)
