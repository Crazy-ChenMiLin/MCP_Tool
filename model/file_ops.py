import os

def list_dir(abs_dir: str) -> str:
    """列出目录内容，返回格式化文本"""
    entries = os.listdir(abs_dir)
    res = []
    for name in entries:
        full = os.path.join(abs_dir, name)
        if os.path.isdir(full):
            res.append(f"[文件夹] {name}")
        else:
            res.append(f"[文件] {name}")
    return "\n".join(res) if res else "文件夹为空"

def search_file(abs_root: str, keyword: str) -> str:
    """递归搜索文件"""
    match_files = []
    for dirname, _, filenames in os.walk(abs_root):
        for fname in filenames:
            if keyword in fname:
                match_files.append(os.path.join(dirname, fname))
    return "匹配文件：\n" + "\n".join(match_files) if match_files else "无匹配文件"

def read_text(abs_file: str) -> str:
    """读取文本文件"""
    try:
        with open(abs_file, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "文件不存在"
    except Exception as e:
        return f"读取失败：{str(e)}"

def write_full(abs_file: str, content: str) -> str:
    """完整覆盖写入"""
    try:
        with open(abs_file, "w", encoding="utf-8") as f:
            f.write(content)
        return "完整覆盖写入完成"
    except Exception as e:
        return f"写入失败：{str(e)}"

def append_text(abs_file: str, content: str) -> str:
    """末尾追加文本"""
    try:
        with open(abs_file, "a", encoding="utf-8") as f:
            f.write(content)
        return "追加内容完成"
    except Exception as e:
        return f"追加失败：{str(e)}"

def make_dir(abs_dir: str) -> str:
    """新建文件夹"""
    try:
        os.makedirs(abs_dir, exist_ok=True)
        return "文件夹创建成功"
    except Exception as e:
        return f"创建失败：{str(e)}"

def replace_text_content(abs_file: str, old: str, new: str) -> str:
    """精准全文片段替换"""
    try:
        with open(abs_file, "r", encoding="utf-8") as f:
            origin = f.read()
        if old not in origin:
            return "修改失败：文件内未找到匹配文本"
        new_data = origin.replace(old, new)
        with open(abs_file, "w", encoding="utf-8") as f:
            f.write(new_data)
        return "精准修改成功！匹配文本已替换"
    except Exception as e:
        return f"定点修改失败：{str(e)}"

def replace_line_range(abs_file: str, start: int, end: int, new_lines: str) -> str:
    """按行区间替换"""
    try:
        with open(abs_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
        if start < 1 or end > len(lines) or start > end:
            return "行号超出文件范围，修改失败"
        head = lines[:start - 1]
        tail = lines[end:]
        new_line_list = new_lines.splitlines(keepends=True)
        final = head + new_line_list + tail
        with open(abs_file, "w", encoding="utf-8") as f:
            f.writelines(final)
        return f"行{start}~{end}精准修改完成"
    except Exception as e:
        return f"行修改失败：{str(e)}"
