import os
import shutil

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


def _detect_tesseract_cmd() -> str:
    """
    自动探测 Tesseract 可执行文件绝对路径。
    探测顺序：
      1. 环境变量 TESSERACT_CMD（用户可强制覆盖）
      2. 常见安装路径（D:\\Tesseract、C:\\Program Files\\Tesseract-OCR）
      3. PATH 中的 tesseract（shutil.which 兜底）
    返回：可执行文件路径字符串；找不到则返回 'tesseract'，让 pytesseract 自身报错
    """
    # 1. 环境变量强制覆盖
    env_path = os.environ.get("TESSERACT_CMD")
    if env_path and os.path.isfile(env_path):
        return env_path

    # 2. 常见 Windows 安装路径（按经验排序）
    candidate_paths = [
        r"D:\Tesseract\tesseract.exe",
        r"D:\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    for p in candidate_paths:
        if os.path.isfile(p):
            return p

    # 3. PATH 兜底
    found = shutil.which("tesseract")
    if found:
        return found

    # 实在找不到，返回默认让 pytesseract 报原始错误
    return "tesseract"


# Tesseract 可执行文件绝对路径（在 ocr.py 中显式赋给 pytesseract.pytesseract.tesseract_cmd）
# 这样 MCP 服务由 IDE 启动时即使 PATH 没继承也能找到 Tesseract。
TESSERACT_CMD = _detect_tesseract_cmd()

# 当请求的 lang（如 chi_sim+eng）中某些语言包未安装时，是否自动降级到可用语言包。
# True：自动剔除缺失语言包并继续识别（默认，体验好）
# False：严格按 lang 报错（开发者排错用）
OCR_LANG_AUTO_FALLBACK = True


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


# ========== 命令执行配置 ==========
# 白名单：这些命令直接放行，无需确认
COMMAND_WHITELIST = frozenset({
    "python", "pip", "git", "dir", "echo", "type", "cd",
    "ls", "cat", "findstr", "where", "tree", "mkdir", "copy",
    "node", "npm", "java", "javac", "mvn", "gradle",
    "go", "cargo", "rustc", "gcc", "g++", "make", "cmake", "dotnet",
})

# 黑名单：这些命令绝对禁止执行
COMMAND_BLACKLIST = frozenset({
    "rm", "del", "rmdir", "rd", "format", "shutdown", "restart",
    "taskkill", "kill", "mkfs", "dd", "diskpart", "reg",
    "takeown", "icacls", "cipher",
})

# 默认超时秒数
COMMAND_TIMEOUT = 30

# 输出最大字符数（超过截断）
COMMAND_MAX_OUTPUT = 10000
