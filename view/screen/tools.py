"""
视觉板块 MCP 工具模块
====================
注册 5 个工具：screen_capture, screen_window, screen_mouse, screen_ocr, screen_ocr_detail

工具分组：
- 图像采集：screen_capture, screen_window, screen_mouse
- 文字识别：screen_ocr（纯文字）, screen_ocr_detail（带坐标，用于精准点击）

安全机制：
- 主开关 ENABLE_SCREEN_INPUT 统一拦截
- 区域参数校验（防越界）
- 截图保存路径沙箱（仅允许纯文件名，落在 SCREENSHOT_DIR 内）
- OCR 依赖缺失优雅降级
"""

# ========== pyautogui 依赖统一探测 ==========
try:
    import pyautogui
    _PYAUTOGUI_AVAILABLE = True
except ImportError:
    _PYAUTOGUI_AVAILABLE = False


def _disabled() -> str:
    return "屏幕感知工具已被管理员禁用（ENABLE_SCREEN_INPUT=False）"


def _missing_dep() -> str:
    return "错误：pyautogui 未安装。请运行：C:/Python314/python.exe -m pip install pyautogui"


def _validate_region(x, y, width, height):
    """校验截图区域在屏幕范围内。返回 (ok, region_tuple_or_errmsg)。"""
    if not _PYAUTOGUI_AVAILABLE:
        return False, _missing_dep()
    sw, sh = pyautogui.size()
    if x is None and y is None and width is None and height is None:
        return True, None
    if x is None or y is None or width is None or height is None:
        return False, "区域参数需同时提供 x,y,width,height，或全部留空表全屏"
    if x < 0 or y < 0 or width <= 0 or height <= 0:
        return False, "区域参数非法：x,y>=0 且 width,height>0"
    if x + width > sw or y + height > sh:
        return False, f"区域超出屏幕范围（当前屏幕 {sw}x{sh}）"
    return True, (x, y, width, height)


from view.server import mcp
from config.settings import (
    ENABLE_SCREEN_INPUT, OCR_DEFAULT_LANG,
    safe_screenshot_path,
)
from model.screen import (
    take_screenshot as _take_screenshot,
    get_active_window_info as _get_active_window_info,
    get_mouse_position as _get_mouse_position,
    ocr_screen_region as _ocr_screen_region,
    ocr_with_location as _ocr_with_location,
)


@mcp.tool()
def screen_capture(x: int = None, y: int = None,
                   width: int = None, height: int = None,
                   save_filename: str = None) -> str:
    """截屏：默认全屏返回 Base64；提供 save_filename 则保存 PNG 到截图目录"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    ok, region = _validate_region(x, y, width, height)
    if not ok:
        return region
    save_path = None
    if save_filename:
        ok, sp = safe_screenshot_path(save_filename)
        if not ok:
            return sp
        save_path = sp
    return _take_screenshot(region=region, save_path=save_path)


@mcp.tool()
def screen_window() -> str:
    """获取当前焦点窗口的标题、句柄、PID、坐标、尺寸"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    return _get_active_window_info()


@mcp.tool()
def screen_mouse() -> str:
    """获取当前鼠标 X,Y 坐标"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    return _get_mouse_position()


@mcp.tool()
def screen_ocr(x: int = None, y: int = None,
               width: int = None, height: int = None,
               lang: str = None) -> str:
    """OCR 识别屏幕区域文字，默认全屏，lang 默认 chi_sim+eng。只返回识别到的纯文字内容。"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    ok, region = _validate_region(x, y, width, height)
    if not ok:
        return region
    try:
        return _ocr_screen_region(region=region, lang=lang or OCR_DEFAULT_LANG)
    except FileNotFoundError:
        return "OCR 失败：未找到 Tesseract 可执行文件，请安装 Tesseract-OCR 并加入 PATH"
    except Exception as e:
        return f"OCR 失败：{str(e)}"


@mcp.tool()
def screen_ocr_detail(x: int = None, y: int = None,
                      width: int = None, height: int = None,
                      lang: str = None,
                      min_confidence: int = 30) -> str:
    """
    OCR 识别屏幕文字并返回每个词的坐标位置（用于精准点击）。

    与 screen_ocr 的区别：本工具返回每个词的中心坐标、边界矩形、置信度。
    拿到坐标后可直接传给 mouse_click(x, y) 点击对应文字。

    输出格式示例：
      [1] 文字="搜索" 中心=(120,45) 矩形=(80,30,160,60) 置信度=92
      [2] 文字="发送" 中心=(300,400) 矩形=(280,390,320,410) 置信度=88

    参数：
    - x, y, width, height: 截图区域，全留空 = 全屏
    - lang: Tesseract 语言包，默认 chi_sim+eng
    - min_confidence: 置信度过滤（0-100），低于此值的词被丢弃，默认 30
    """
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    ok, region = _validate_region(x, y, width, height)
    if not ok:
        return region
    if not (0 <= min_confidence <= 100):
        return "min_confidence 应在 0~100 之间"
    try:
        return _ocr_with_location(
            region=region,
            lang=lang or OCR_DEFAULT_LANG,
            min_confidence=min_confidence,
        )
    except Exception as e:
        msg = str(e).lower()
        if "tesseract" in msg or "not installed" in msg or "path" in msg:
            return "OCR 失败：未找到 Tesseract 可执行文件，请安装 Tesseract-OCR 并加入 PATH"
        return f"OCR 失败：{str(e)}"
