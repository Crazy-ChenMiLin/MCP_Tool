"""
文件内容搜索模块
=================
- grep_in_files        关键词搜索文件内容
- regex_search_files   正则搜索文件名/内容
- get_file_stats       目录统计报告
"""
import os
import re


def grep_in_files(abs_root: str, pattern: str, file_exts: str = "") -> str:
    """在所有文件内容中搜索关键词，支持按扩展名过滤"""
    match_results = []
    ext_list = [e.strip().lstrip('.') for e in file_exts.split(",") if e.strip()] if file_exts else []

    for dirname, _, filenames in os.walk(abs_root):
        for fname in filenames:
            if ext_list and not any(fname.endswith(f".{e}") for e in ext_list):
                continue

            fpath = os.path.join(dirname, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    for line_no, line in enumerate(f, 1):
                        if pattern in line:
                            match_results.append(f"[{fname}:{line_no}] {line.rstrip()}")
            except (UnicodeDecodeError, PermissionError):
                continue

    if match_results:
        return f"共匹配 {len(match_results)} 处：\n" + "\n".join(match_results[:50])
    return "未在文件内容中找到匹配文本"


def regex_search_files(abs_root: str, pattern: str, search_content: bool = True) -> str:
    """用正则表达式搜索文件名（或文件内容）"""
    try:
        compiled = re.compile(pattern)
    except re.error as e:
        return f"正则表达式错误：{str(e)}"

    results = []

    for dirname, dirs, filenames in os.walk(abs_root):
        for fname in filenames:
            if compiled.search(fname):
                results.append(os.path.join(dirname, fname))

        if search_content:
            for fname in filenames:
                fpath = os.path.join(dirname, fname)
                try:
                    with open(fpath, "r", encoding="utf-8") as f:
                        for line_no, line in enumerate(f, 1):
                            if compiled.search(line):
                                results.append(f"[{os.path.relpath(fpath, abs_root)}:{line_no}] {line.rstrip()}")
                except (UnicodeDecodeError, PermissionError):
                    continue

    return f"正则匹配结果（共 {len(results)} 条）：\n" + "\n".join(results[:50]) if results else "无正则匹配结果"


def get_file_stats(abs_root: str) -> str:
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
