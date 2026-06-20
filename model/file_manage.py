"""
文件管理操作模块
=================
- delete_file    删除文件/空文件夹
- move_file      移动/重命名
- copy_file      复制文件或目录
"""
import os
import shutil


def delete_file(abs_path: str) -> str:
    """删除文件或空文件夹"""
    try:
        if os.path.isfile(abs_path):
            os.remove(abs_path)
            return "文件删除成功"
        elif os.path.isdir(abs_path):
            if len(os.listdir(abs_path)) > 0:
                return "删除失败：目录不为空，请先清空或使用其他方式"
            os.rmdir(abs_path)
            return "空文件夹删除成功"
        else:
            return "路径不存在"
    except Exception as e:
        return f"删除失败：{str(e)}"


def move_file(abs_src: str, abs_dst: str) -> str:
    """移动/重命名文件或文件夹"""
    try:
        shutil.move(abs_src, abs_dst)
        return f"移动成功：{abs_src} → {abs_dst}"
    except Exception as e:
        return f"移动失败：{str(e)}"


def copy_file(abs_src: str, abs_dst: str) -> str:
    """复制文件或整个目录"""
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
