import os

# 全局约束：仅允许操作该目录
ALLOW_ROOT = r"C:\Users\26487\Desktop\MCP_Test"

# 启动自动创建工作目录
def init_workspace() -> None:
    if not os.path.exists(ALLOW_ROOT):
        os.makedirs(ALLOW_ROOT)

# 路径安全校验工具
def safe_check_path(target_path: str) -> tuple[bool, str]:
    """
    校验路径是否在允许目录内
    返回：(是否合法, 绝对路径/错误提示)
    """
    abs_target = os.path.abspath(target_path)
    abs_root = os.path.abspath(ALLOW_ROOT)
    if abs_target.startswith(abs_root):
        return True, abs_target
    else:
        msg = f"权限限制：仅允许操作工作目录 {ALLOW_ROOT}"
        return False, msg
