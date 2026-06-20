from mcp.server.fastmcp import FastMCP
import os
import shutil
import json
from datetime import datetime

# 统一工作目录，所有文件仅允许在此操作
ALLOW_ROOT = r"C:\Users\26487\Desktop\MCP_Test"

mcp = FastMCP("精准文本修改MCP")

# 启动自动创建工作目录
def init_workspace():
    if not os.path.exists(ALLOW_ROOT):
        os.makedirs(ALLOW_ROOT)
init_workspace()

# ========== 基础计算器工具 ==========
@mcp.tool()
def add(a: float, b: float) -> float:
    """计算两个数字的和"""
    return a + b

@mcp.tool()
def multiply(a: float, b: float) -> float:
    """计算两个数字的乘积"""
    return a * b

# ========== 原有基础文件工具（浏览/搜索/读/覆盖/追加/建文件夹） ==========
@mcp.tool()
def list_directory(dir_path: str) -> str:
    abs_path = os.path.abspath(dir_path)
    root_abs = os.path.abspath(ALLOW_ROOT)
    if not abs_path.startswith(root_abs):
        return f"权限限制：仅允许操作工作目录 {ALLOW_ROOT}"
    try:
        entries = os.listdir(abs_path)
        res = []
        for name in entries:
            full = os.path.join(abs_path, name)
            if os.path.isdir(full):
                res.append(f"[文件夹] {name}")
            else:
                res.append(f"[文件] {name}")
        return "\n".join(res) if res else "文件夹为空"
    except Exception as e:
        return f"浏览失败：{str(e)}"

@mcp.tool()
def search_files(root_dir: str, keyword: str) -> str:
    abs_root = os.path.abspath(root_dir)
    root_abs = os.path.abspath(ALLOW_ROOT)
    if not abs_root.startswith(root_abs):
        return f"权限限制：仅允许在 {ALLOW_ROOT} 内搜索"
    match_files = []
    for dirname, _, filenames in os.walk(abs_root):
        for fname in filenames:
            if keyword in fname:
                match_files.append(os.path.join(dirname, fname))
    return "匹配文件：\n" + "\n".join(match_files) if match_files else "无匹配文件"

@mcp.tool()
def read_file(file_path: str) -> str:
    abs_path = os.path.abspath(file_path)
    root_abs = os.path.abspath(ALLOW_ROOT)
    if not abs_path.startswith(root_abs):
        return f"权限限制：仅允许读取 {ALLOW_ROOT} 内文件"
    try:
        with open(abs_path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "文件不存在"
    except Exception as e:
        return f"读取失败：{str(e)}"

@mcp.tool()
def write_file(file_path: str, content: str) -> str:
    """覆盖写入（慎用，完整重写文件）"""
    abs_path = os.path.abspath(file_path)
    root_abs = os.path.abspath(ALLOW_ROOT)
    if not abs_path.startswith(root_abs):
        return f"权限限制：仅允许操作 {ALLOW_ROOT}"
    try:
        with open(abs_path, "w", encoding="utf-8") as f:
            f.write(content)
        return "完整覆盖写入完成"
    except Exception as e:
        return f"写入失败：{str(e)}"

@mcp.tool()
def append_file(file_path: str, content: str) -> str:
    """文件末尾追加内容"""
    abs_path = os.path.abspath(file_path)
    root_abs = os.path.abspath(ALLOW_ROOT)
    if not abs_path.startswith(root_abs):
        return f"权限限制：仅允许操作 {ALLOW_ROOT}"
    try:
        with open(abs_path, "a", encoding="utf-8") as f:
            f.write(content)
        return "追加内容完成"
    except Exception as e:
        return f"追加失败：{str(e)}"

@mcp.tool()
def mkdir_dir(dir_path: str) -> str:
    abs_path = os.path.abspath(dir_path)
    root_abs = os.path.abspath(ALLOW_ROOT)
    if not abs_path.startswith(root_abs):
        return f"权限限制：仅允许在 {ALLOW_ROOT} 新建文件夹"
    try:
        os.makedirs(abs_path, exist_ok=True)
        return "文件夹创建成功"
    except Exception as e:
        return f"创建失败：{str(e)}"

# ========== 新增：Agent精准定点修改核心工具 replace_text ==========
@mcp.tool()
def replace_text(file_path: str, old_text: str, new_text: str) -> str:
    """
    精准替换文件内指定文本，只修改匹配片段，其余内容完全保留（Agent标准定点修改）
    Args:
        file_path: MCP_Test内目标文件路径
        old_text: 文件中需要被替换的原文（必须和文件内文字完全一致，含换行空格）
        new_text: 替换后的新文字
    """
    abs_path = os.path.abspath(file_path)
    root_abs = os.path.abspath(ALLOW_ROOT)
    # 安全校验
    if not abs_path.startswith(root_abs):
        return f"权限限制：仅允许操作 {ALLOW_ROOT} 内文件"
    try:
        # 1. 完整读取原文件
        with open(abs_path, "r", encoding="utf-8") as f:
            original = f.read()
        # 2. 判断原文是否存在，防止误操作
        if old_text not in original:
            return f"修改失败：文件内未找到匹配文本，无法定点替换"
        # 3. 仅替换匹配片段，其余文字不动
        new_content = original.replace(old_text, new_text)
        # 4. 写回文件（只改动匹配部分）
        with open(abs_path, "w", encoding="utf-8") as f:
            f.write(new_content)
        return f"精准修改成功！匹配文本已替换，文件其余内容保留"
    except Exception as e:
        return f"定点修改失败：{str(e)}"

# ========== 进阶补充：按行区间精准修改（适合代码，按行号定位） ==========
@mcp.tool()
def replace_lines(file_path: str, start_line: int, end_line: int, new_lines: str) -> str:
    """
    按行号区间精准修改，只替换start_line到end_line之间的内容（代码文件专用）
    Args:
        file_path: 文件路径
        start_line: 起始行号（从1开始计数）
        end_line: 结束行号
        new_lines: 替换后的多行文本
    """
    abs_path = os.path.abspath(file_path)
    root_abs = os.path.abspath(ALLOW_ROOT)
    if not abs_path.startswith(root_abs):
        return f"权限限制：仅允许操作 {ALLOW_ROOT}"
    try:
        with open(abs_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        # 行号边界校验
        if start_line < 1 or end_line > len(lines) or start_line > end_line:
            return "行号超出文件范围，修改失败"
        # 切割：前半段 + 新内容 + 后半段
        head = lines[:start_line - 1]
        tail = lines[end_line:]
        new_line_list = new_lines.splitlines(keepends=True)
        final_lines = head + new_line_list + tail
        # 写回
        with open(abs_path, "w", encoding="utf-8") as f:
            f.writelines(final_lines)
        return f"行{start_line}~{end_line}精准修改完成"
    except Exception as e:
        return f"行修改失败：{str(e)}"





if __name__ == "__main__":
    mcp.run()