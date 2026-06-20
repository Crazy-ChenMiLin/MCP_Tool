"""
输入控制模块
=================
- mouse_move      鼠标移动到 (x,y)
- mouse_click     左/右/中键 单击/双击
- mouse_scroll    滚轮滚动（正数上、负数下）
- keyboard_type   输入文本（默认剪贴板粘贴，支持中文）
- keyboard_press  单键或组合快捷键
"""


def mouse_move(x: int, y: int, duration: float = 0.0) -> str:
    """移动鼠标到 (x, y)，duration>0 平滑移动"""
    import pyautogui
    pyautogui.moveTo(x, y, duration=duration)
    return f"鼠标已移动到 ({x}, {y})"


def mouse_click(button: str = "left", clicks: int = 1,
                x: int = None, y: int = None) -> str:
    """
    鼠标点击。
    button: left / right / middle
    clicks: 点击次数（2 = 双击）
    x, y: 指定坐标点击；None 则在当前位置点击
    """
    import pyautogui
    pyautogui.click(x=x, y=y, button=button, clicks=clicks)
    pos = f"({x},{y})" if x is not None else "当前位置"
    return f"已执行 [{button}] 点击 {clicks} 次 @ {pos}"


def mouse_scroll(clicks: int, x: int = None, y: int = None) -> str:
    """滚轮滚动，clicks>0 向上，<0 向下"""
    import pyautogui
    pyautogui.scroll(clicks, x=x, y=y)
    direction = "向上" if clicks >= 0 else "向下"
    return f"滚轮{direction}滚动 {abs(clicks)} 格"


def keyboard_type(text: str, use_clipboard: bool = True) -> str:
    """
    输入文本。
    use_clipboard=True：通过剪贴板 Ctrl+V 粘贴（支持中文/Unicode，推荐）
    use_clipboard=False：pyautogui.write()（仅 ASCII）
    """
    import pyautogui
    if use_clipboard:
        import pyperclip  # pyautogui 已自动依赖 pyperclip，无需单独装
        pyperclip.copy(text)
        pyautogui.hotkey("ctrl", "v")
        return f"已通过剪贴板输入 {len(text)} 个字符"
    else:
        pyautogui.write(text)
        return f"已直接输入 {len(text)} 个字符（仅 ASCII）"


def keyboard_press(keys: str) -> str:
    """
    按键或组合键。
    keys: '+' 连接的字符串，如 "enter" / "ctrl+c" / "alt+tab" / "shift+ctrl+esc"
    单键用 press，多键用 hotkey
    """
    import pyautogui
    parts = [k.strip().lower() for k in keys.split("+") if k.strip()]
    if not parts:
        return "按键失败：未提供有效键名"
    if len(parts) == 1:
        pyautogui.press(parts[0])
        return f"已按下：{parts[0]}"
    pyautogui.hotkey(*parts)
    return f"已按下组合键：{'+'.join(parts)}"
