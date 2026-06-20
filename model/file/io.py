"""
文件内容读写模块
=================
只管"文件内容"的读/写，不含目录操作、不含搜索。

- read_text    读取文本文件
- write_text   覆盖写入文本
- append_text  追加写入文本
"""


def read_text(abs_file: str) -> str:
    """读取文本文件"""
    try:
        with open(abs_file, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return "文件不存在"
    except Exception as e:
        return f"读取失败：{str(e)}"


def write_text(abs_file: str, content: str) -> str:
    """覆盖写入文本"""
    try:
        with open(abs_file, "w", encoding="utf-8") as f:
            f.write(content)
        return "覆盖写入完成"
    except Exception as e:
        return f"写入失败：{str(e)}"


def append_text(abs_file: str, content: str) -> str:
    """追加写入文本"""
    try:
        with open(abs_file, "a", encoding="utf-8") as f:
            f.write(content)
        return "追加内容完成"
    except Exception as e:
        return f"追加失败：{str(e)}"
