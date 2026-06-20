"""
文件文本编辑模块
=================
- replace_text_content      精准全文片段替换
- replace_line_range        按行区间替换
- insert_at_line            在指定行后插入
- delete_lines              删除指定行区间
- regex_replace_in_file     正则替换文件内容
"""
import re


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


def insert_at_line(abs_file: str, line_num: int, new_lines: str) -> str:
    """在指定行之后插入新内容"""
    try:
        with open(abs_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if line_num < 0 or line_num > len(lines):
            return f"插入失败：行号超出范围（1~{len(lines)}）"

        new_list = new_lines.splitlines(keepends=True)
        insert_pos = line_num
        final = lines[:insert_pos] + new_list + lines[insert_pos:]

        with open(abs_file, "w", encoding="utf-8") as f:
            f.writelines(final)

        inserted_count = len(new_list)
        return f"在第{line_num}行之后插入了{inserted_count}行新内容"
    except Exception as e:
        return f"插入失败：{str(e)}"


def delete_lines(abs_file: str, start: int, end: int) -> str:
    """删除指定行区间"""
    try:
        with open(abs_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        total = len(lines)
        if start < 1 or end > total or start > end:
            return f"删除失败：行号超出范围（1~{total}）"

        deleted_count = end - start + 1
        final = lines[:start - 1] + lines[end:]

        with open(abs_file, "w", encoding="utf-8") as f:
            f.writelines(final)

        return f"已删除第{start}~{end}行，共{deleted_count}行"
    except Exception as e:
        return f"删除失败：{str(e)}"


def regex_replace_in_file(abs_file: str, pattern: str, replacement: str, count: int = 0) -> str:
    """用正则替换文件中的文本，count=0 表示替换全部"""
    try:
        with open(abs_file, "r", encoding="utf-8") as f:
            content = f.read()
        compiled = re.compile(pattern)
        new_content, n = compiled.subn(replacement, content, count=count)
        if n == 0:
            return "正则替换完成：没有找到匹配项（文件未改变）"
        with open(abs_file, "w", encoding="utf-8") as f:
            f.write(new_content)
        return f"正则替换完成：共替换了 {n} 处匹配"
    except re.error as e:
        return f"正则表达式错误：{str(e)}"
    except Exception as e:
        return f"正则替换失败：{str(e)}"
