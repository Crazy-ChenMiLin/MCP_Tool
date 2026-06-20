"""
文件读取操作模块
=================
- list_dir          列出目录内容
- search_file       递归搜索文件名
- read_text         读取文本文件
- get_file_info     获取文件详细信息
- get_file_tree     生成目录树
"""
import os
from datetime import datetime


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


def get_file_info(abs_path: str) -> str:
    """获取文件详细信息（大小、类型、时间等）"""
    try:
        stat = os.stat(abs_path)
        is_dir = os.path.isdir(abs_path)
        ftype = "文件夹" if is_dir else "文件"
        size_str = f"{stat.st_size / 1024:.1f} KB" if not is_dir else f"{len(os.listdir(abs_path))} 项"
        mtime = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        ctime = datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")

        lines_info = ""
        if not is_dir and (abs_path.endswith('.py') or abs_path.endswith('.txt') or abs_path.endswith('.md') or abs_path.endswith('.json')):
            try:
                with open(abs_path, 'r', encoding='utf-8') as f:
                    line_count = sum(1 for _ in f)
                lines_info = f"\n行数：{line_count}"
            except:
                pass

        return (
            f"路径：{abs_path}\n"
            f"类型：{ftype}\n"
            f"大小：{size_str}{lines_info}\n"
            f"最后修改：{mtime}\n"
            f"创建时间：{ctime}"
        )
    except Exception as e:
        return f"获取信息失败：{str(e)}"


def get_file_tree(abs_dir: str, max_depth: int = 3) -> str:
    """生成目录树结构文本"""
    def walk(current, prefix="", depth=0):
        if depth > max_depth:
            return [f"{prefix}[... 深度限制]"]
        entries = sorted(os.listdir(current))
        result = []
        for i, name in enumerate(entries):
            full = os.path.join(current, name)
            connector = "└── " if i == len(entries) - 1 else "├── "
            extension = "│   " if i < len(entries) - 1 else "    "
            if os.path.isdir(full):
                result.append(f"{prefix}{connector}📁 {name}/")
                result.extend(walk(full, prefix + extension, depth + 1))
            else:
                size = os.path.getsize(full)
                size_label = ""
                if size >= 1024 * 1024:
                    size_label = f" ({size / 1024 / 1024:.1f}MB)"
                elif size >= 1024:
                    size_label = f" ({size / 1024:.1f}KB)"
                result.append(f"{prefix}{connector}📄 {name}{size_label}")
        return result

    try:
        tree = walk(abs_dir)
        root_name = os.path.basename(abs_dir) or abs_dir
        return f"📂 {root_name}/\n" + "\n".join(tree)
    except Exception as e:
        return f"生成目录树失败：{str(e)}"
