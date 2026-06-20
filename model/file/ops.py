"""
文件/目录管理模块
===================
管"文件系统结构"——创建、删除、移动、复制、列目录。

- list_dir      列出目录内容
- make_dir      创建目录
- delete_path   删除文件或空目录
- move_path     移动/重命名
- copy_path     复制文件或目录
"""
import os
import shutil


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


def make_dir(abs_dir: str) -> str:
    """创建目录"""
    try:
        os.makedirs(abs_dir, exist_ok=True)
        return "目录创建成功"
    except Exception as e:
        return f"创建失败：{str(e)}"


def delete_path(abs_path: str) -> str:
    """删除文件或空目录"""
    try:
        if os.path.isfile(abs_path):
            os.remove(abs_path)
            return "文件删除成功"
        elif os.path.isdir(abs_path):
            if len(os.listdir(abs_path)) > 0:
                return "删除失败：目录不为空，请先清空或使用其他方式"
            os.rmdir(abs_path)
            return "空目录删除成功"
        else:
            return "路径不存在"
    except Exception as e:
        return f"删除失败：{str(e)}"


def move_path(abs_src: str, abs_dst: str) -> str:
    """移动/重命名文件或目录"""
    try:
        shutil.move(abs_src, abs_dst)
        return f"移动成功：{abs_src} → {abs_dst}"
    except Exception as e:
        return f"移动失败：{str(e)}"


def copy_path(abs_src: str, abs_dst: str) -> str:
    """复制文件或目录"""
    try:
        if os.path.isfile(abs_src):
            shutil.copy2(abs_src, abs_dst)
            return f"文件复制成功：{abs_src} → {abs_dst}"
        elif os.path.isdir(abs_src):
            shutil.copytree(abs_src, abs_dst)
            return f"目录复制成功：{abs_src} → {abs_dst}"
        else:
            return "源路径不存在"
    except Exception as e:
        return f"复制失败：{str(e)}"
