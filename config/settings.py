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


# ========== 屏幕与输入控制配置 ==========
# 主开关：屏幕感知与输入控制为全局操作，默认开启，可置 False 整体禁用
ENABLE_SCREEN_INPUT = True

# 截图保存目录（保存到文件时受 safe_check_path 约束，落在 MCP_Test 内）
SCREENSHOT_DIR = os.path.join(ALLOW_ROOT, "screenshots")

# pyautogui 安全参数
INPUT_FAILSAFE = True      # 鼠标急速移至屏幕角落时中止脚本（紧急逃生）
INPUT_PAUSE = 0.1          # 每次 pyautogui 操作前暂停秒数，避免误触发连击

# 危险组合键黑名单（每项为小写键名集合），keyboard_press 命中即拒绝
BLOCKED_HOTKEYS = [
    {"ctrl", "alt", "delete"},   # 系统级，不可控
    {"ctrl", "shift", "esc"},    # 任务管理器
    {"win", "l"},                # 锁屏
    {"win", "r"},                # 运行对话框
    {"alt", "f4"},               # 关闭当前窗口（按需可删）
]

# 文本输入长度上限，防止误输入超长内容
KEYBOARD_TEXT_MAX = 5000

# OCR 默认语言包（需 Tesseract 安装 chi_sim 语言数据）
OCR_DEFAULT_LANG = "chi_sim+eng"


def init_screen_dir() -> None:
    """启动时创建截图保存目录"""
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)


def check_blocked_hotkey(keys_set: set) -> str | None:
    """
    检查组合键是否命中黑名单。
    返回：拒绝原因字符串；None 表示放行。
    纯函数，无外部依赖。
    """
    for blocked in BLOCKED_HOTKEYS:
        if blocked == keys_set:
            return f"安全限制：禁止使用组合键 {'+'.join(sorted(keys_set))}"
    return None


def safe_screenshot_path(filename: str) -> tuple[bool, str]:
    """
    校验截图保存路径落在 SCREENSHOT_DIR 内。
    返回：(是否合法, 绝对路径/错误提示)
    """
    if not filename:
        return False, "文件名不能为空"
    # 防止路径穿越
    if os.sep in filename or "/" in filename or "\\" in filename:
        return False, "仅允许纯文件名，不可含路径分隔符"
    target = os.path.join(SCREENSHOT_DIR, filename)
    return safe_check_path(target)
