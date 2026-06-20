"""
屏幕视觉感知模块
=================
- take_screenshot         截屏（全屏/区域，返回 Base64 或保存文件）
- get_active_window_info  当前焦点窗口信息（标题/句柄/PID/坐标）
- get_mouse_position      当前鼠标坐标
- ocr_screen_region       屏幕区域 OCR 文字识别
"""
import base64
import io


def take_screenshot(region=None, save_path=None) -> str:
    """
    截屏。
    region: (left, top, width, height) 元组，None 为全屏
    save_path: 不为 None 则保存 PNG 到该路径；为 None 则返回 Base64 字符串
    """
    import pyautogui
    img = pyautogui.screenshot(region=region)  # PIL.Image
    if save_path:
        img.save(save_path)
        return f"截图已保存：{save_path}"
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def get_active_window_info() -> str:
    """当前焦点窗口标题、句柄、PID、坐标、尺寸"""
    import win32gui
    import win32process
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return "未检测到活动窗口"
    title = win32gui.GetWindowText(hwnd)
    left, top, right, bottom = win32gui.GetWindowRect(hwnd)
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    return (
        f"窗口标题：{title or '(无标题)'}\n"
        f"句柄：{hwnd}\n"
        f"进程PID：{pid}\n"
        f"坐标：左上({left},{top}) 右下({right},{bottom})\n"
        f"尺寸：{right - left} x {bottom - top}"
    )


def get_mouse_position() -> str:
    """当前鼠标 X,Y 坐标"""
    import pyautogui
    x, y = pyautogui.position()
    return f"当前鼠标坐标：({x}, {y})"


def ocr_screen_region(region=None, lang="chi_sim+eng") -> str:
    """
    屏幕区域 OCR 识别。
    region: (left, top, width, height)，None 为全屏
    lang: Tesseract 语言包，默认 chi_sim+eng
    """
    import pyautogui
    import pytesseract
    img = pyautogui.screenshot(region=region)
    text = pytesseract.image_to_string(img, lang=lang)
    text = text.strip()
    return text if text else "未识别到文字"
