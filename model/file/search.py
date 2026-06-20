"""
文件搜索模块
=============
所有搜索集中一处，消除 grep vs search 歧义。

- search_by_name     按文件名搜索
- search_by_content  按文件内容搜索（关键词）
- search_by_regex    正则搜索文件名/内容
"""
import os
import re


def search_by_name(abs_root: str, keyword: str) -> str:
    """按文件名递归搜索"""
    match_files = []
    for dirname, _, filenames in os.walk(abs_root):
        for fname in filenames:
            if keyword in fname:
                match_files.append(os.path.join(dirname, fname))
    return "匹配文件：\n" + "\n".join(match_files) if match_files else "无匹配文件"


def search_by_content(abs_root: str, pattern: str, file_exts: str = "") -> str:
    """按文件内容搜索关键词，支持按扩展名过滤"""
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


def search_by_regex(abs_root: str, pattern: str, search_content: bool = True) -> str:
    """用正则表达式搜索文件名或文件内容"""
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
