from mcp.server.fastmcp import FastMCP
from config.settings import safe_check_path
from model.file_ops import (
    list_dir, search_file, read_text, write_full,
    append_text, make_dir, replace_text_content, replace_line_range
)

# 全局MCP实例，由main统一注入
mcp = FastMCP("分层架构文件MCP")

# 1. 浏览目录
@mcp.tool()
def list_directory(dir_path: str) -> str:
    """列出MCP_Test内指定文件夹内容，仅允许操作MCP_Test目录"""
    ok, data = safe_check_path(dir_path)
    if not ok:
        return data
    return list_dir(data)

# 2. 搜索文件
@mcp.tool()
def search_files(root_dir: str, keyword: str) -> str:
    """仅在MCP_Test内递归搜索文件名含关键词的文件"""
    ok, data = safe_check_path(root_dir)
    if not ok:
        return data
    return search_file(data, keyword)

# 3. 读取文件
@mcp.tool()
def read_file(file_path: str) -> str:
    """读取MCP_Test内文本文件"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return read_text(data)

# 4. 覆盖写入
@mcp.tool()
def write_file(file_path: str, content: str) -> str:
    """覆盖写入MCP_Test内文件，不存在自动创建，原有内容清空"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return write_full(data, content)

# 5. 追加内容
@mcp.tool()
def append_file(file_path: str, content: str) -> str:
    """向MCP_Test内文件末尾追加文字，保留原有内容"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return append_text(data, content)

# 6. 新建文件夹
@mcp.tool()
def mkdir_dir(dir_path: str) -> str:
    """在MCP_Test内部新建子文件夹"""
    ok, data = safe_check_path(dir_path)
    if not ok:
        return data
    return make_dir(data)

# 7. 精准片段替换
@mcp.tool()
def replace_text(file_path: str, old_text: str, new_text: str) -> str:
    """精准替换文件内指定文本，只修改匹配片段，其余内容完全保留"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return replace_text_content(data, old_text, new_text)

# 8. 按行精准替换
@mcp.tool()
def replace_lines(file_path: str, start_line: int, end_line: int, new_lines: str) -> str:
    """按行号区间精准修改，只替换start_line到end_line之间的内容"""
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return replace_line_range(data, start_line, end_line, new_lines)

# 额外：计算器工具（单独业务，后续可拆分model/calc_ops.py）
@mcp.tool()
def add(a: float, b: float) -> float:
    """计算两个数字的和"""
    return a + b

@mcp.tool()
def multiply(a: float, b: float) -> float:
    """计算两个数字的乘积"""
    return a * b
