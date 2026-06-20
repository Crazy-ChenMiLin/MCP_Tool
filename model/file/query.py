"""
文件查询/统计模块
===================
只读查询，不改文件。从原 file_read.py 拆出。

- get_info    文件详情（大小、类型、时间、行数）
- get_tree    目录树结构
- get_stats   目录统计报告
"""
import os
from datetime import datetime


def get_info(abs_path: str) -> str:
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


def get_tree(abs_dir: str, max_depth: int = 3) -> str:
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


def get_stats(abs_root: str) -> str:
    """统计目录下文件信息（总大小、文件数、按类型分布）"""
    total_size = 0
    file_count = 0
    dir_count = 0
    ext_counts = {}

    for dirname, dirnames, filenames in os.walk(abs_root):
        dir_count += len(dirnames)
        file_count += len(filenames)
        for fname in filenames:
            fpath = os.path.join(dirname, fname)
            try:
                size = os.path.getsize(fpath)
                total_size += size
                ext = os.path.splitext(fname)[1].lower() or "(无后缀)"
                ext_counts[ext] = ext_counts.get(ext, 0) + 1
            except OSError:
                continue

    def fmt_size(b):
        if b >= 1024 ** 3:
            return f"{b / 1024 ** 3:.2f} GB"
        elif b >= 1024 ** 2:
            return f"{b / 1024 ** 2:.2f} MB"
        else:
            return f"{b / 1024:.2f} KB"

    summary = (
        f"📊 目录统计报告\n"
        f"{'='*40}\n"
        f"总文件数：{file_count}\n"
        f"总文件夹数：{dir_count}\n"
        f"总大小：{fmt_size(total_size)}\n\n"
        f"📁 文件类型分布：\n"
    )
    for ext, count in sorted(ext_counts.items(), key=lambda x: -x[1])[:20]:
        bar = "█" * min(count // 5, 30)
        summary += f"  {ext or '(无后缀)':<12s} {count:>5d}  {bar}\n"

    return summary
