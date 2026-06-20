"""
文件写入操作模块
=================
- write_full     完整覆盖写入
- append_text    末尾追加文本
- make_dir       新建文件夹
"""
import os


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
