"""
输入板块 MCP 工具模块
====================
注册 5 个工具：mouse_move, mouse_click, mouse_scroll,
keyboard_type, keyboard_press

安全机制：
- 主开关 ENABLE_SCREEN_INPUT 统一拦截
- pyautogui.FAILSAFE=True（鼠标移角落紧急中止）
- pyautogui.PAUSE=0.1（限速防连击）
- 坐标范围校验（防越界）
- 危险组合键黑名单（Ctrl+Alt+Del / Win+L / Win+R / Alt+F4 等）
- 文本输入长度上限（5000 字符）
"""

# ========== pyautogui 依赖统一探测 + 安全参数配置 ==========
try:
    import pyautogui as _pa
    _PYAUTOGUI_AVAILABLE = True
    from config.settings import INPUT_FAILSAFE, INPUT_PAUSE
    _pa.FAILSAFE = INPUT_FAILSAFE
    _pa.PAUSE = INPUT_PAUSE
except ImportError:
    _PYAUTOGUI_AVAILABLE = False


def _disabled() -> str:
    return "输入控制工具已被管理员禁用（ENABLE_SCREEN_INPUT=False）"


def _missing_dep() -> str:
    return "错误：pyautogui 未安装。请运行：C:/Python314/python.exe -m pip install pyautogui"


def _validate_point(x: int, y: int) -> str | None:
    """校验坐标在屏幕内，返回 None 放行 / 错误字符串拒绝"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    sw, sh = _pa.size()
    if not (0 <= x < sw) or not (0 <= y < sh):
        return f"坐标 ({x},{y}) 超出屏幕范围（{sw}x{sh}）"
    return None


from view.server import mcp
from config.settings import (
    ENABLE_SCREEN_INPUT,
    KEYBOARD_TEXT_MAX, check_blocked_hotkey,
)
from model.input import (
    mouse_move as _mouse_move,
    mouse_click as _mouse_click,
    mouse_scroll as _mouse_scroll,
    keyboard_type as _keyboard_type,
    keyboard_press as _keyboard_press,
)


@mcp.tool()
def mouse_move(x: int, y: int, duration: float = 0.0) -> str:
    """移动鼠标到 (x, y)，duration>0 平滑移动"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    err = _validate_point(x, y)
    if err:
        return err
    return _mouse_move(x, y, duration)


@mcp.tool()
def mouse_click(button: str = "left", clicks: int = 1,
                x: int = None, y: int = None) -> str:
    """鼠标点击。button: left/right/middle；clicks: 次数(2=双击)；x,y 留空则当前位置点击"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    if button not in ("left", "right", "middle"):
        return f"button 参数非法：{button}，仅支持 left/right/middle"
    if clicks < 1 or clicks > 10:
        return "clicks 应在 1~10 之间"
    if x is not None and y is not None:
        err = _validate_point(x, y)
        if err:
            return err
    return _mouse_click(button, clicks, x, y)


@mcp.tool()
def mouse_scroll(clicks: int, x: int = None, y: int = None) -> str:
    """滚轮滚动，clicks>0 向上，<0 向下；x,y 可选定位"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    if abs(clicks) > 100:
        return "clicks 绝对值过大（上限 100）"
    if x is not None and y is not None:
        err = _validate_point(x, y)
        if err:
            return err
    return _mouse_scroll(clicks, x, y)


@mcp.tool()
def keyboard_type(text: str, use_clipboard: bool = True) -> str:
    """输入文本，默认剪贴板粘贴(支持中文)；use_clipboard=False 仅 ASCII"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    if not text:
        return "text 不能为空"
    if len(text) > KEYBOARD_TEXT_MAX:
        return f"文本过长（>{KEYBOARD_TEXT_MAX} 字符），已拒绝"
    return _keyboard_type(text, use_clipboard)


@mcp.tool()
def keyboard_press(keys: str) -> str:
    """按键或组合键，加号连接。例如 enter、ctrl+c、alt+tab"""
    if not _PYAUTOGUI_AVAILABLE:
        return _missing_dep()
    if not ENABLE_SCREEN_INPUT:
        return _disabled()
    parts = {k.strip().lower() for k in keys.split("+") if k.strip()}
    if not parts:
        return "keys 不能为空"
    blocked = check_blocked_hotkey(parts)
    if blocked:
        return blocked
    return _keyboard_press(keys)
