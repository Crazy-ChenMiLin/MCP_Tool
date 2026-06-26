"""
屏幕文字识别（OCR）模块
=========================
所有 OCR 相关函数集中此处，与截图采集分离。

- ocr_screen_region      屏幕区域 OCR 识别（只返回文字）
- ocr_with_location      屏幕区域 OCR 识别（返回文字 + 坐标 + 置信度）

设计说明：
  ocr_screen_region 适合"只想知道屏幕上写了啥"
  ocr_with_location 适合"要点击某个文字"——返回每个词的中心坐标，
  AI 拿到坐标后可直接 mouse_click(x, y) 实现精准点击。

工程化要点：
  1. 显式设置 pytesseract.pytesseract.tesseract_cmd 为绝对路径，
     解决 MCP 服务由 IDE 启动时 PATH 未继承的问题（核心修复点）。
  2. 当请求的 lang 中某些语言包未安装（如缺 chi_sim）时，
     根据 OCR_LANG_AUTO_FALLBACK 自动降级到可用语言包，避免直接报错。
"""
import base64
import io
import os
import subprocess

from config.settings import TESSERACT_CMD, OCR_LANG_AUTO_FALLBACK


def _setup_tesseract():
    """
    显式指定 Tesseract 可执行文件路径，并在缺失时报错。
    MCP 服务由 IDE 启动时可能没继承 PATH，所以必须显式指定。
    """
    import pytesseract
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def _get_available_langs() -> set:
    """返回当前 Tesseract 实际可用语言包集合，如 {'eng', 'osd', 'chi_sim'}"""
    try:
        result = subprocess.run(
            [TESSERACT_CMD, "--list-langs"],
            capture_output=True, text=True, timeout=5,
        )
        if result.returncode != 0:
            return set()
        # 第一行是 "List of available languages in ...", 跳过
        lines = result.stdout.strip().splitlines()[1:]
        return {line.strip() for line in lines if line.strip()}
    except Exception:
        return set()


def _resolve_lang(lang: str) -> tuple[str, str | None]:
    """
    根据当前 Tesseract 已装语言包解析实际可用的 lang 字符串。
    返回：(实际用的 lang, 降级提示信息)
    实际用的 lang 与请求一致时降级提示为 None。
    """
    if not OCR_LANG_AUTO_FALLBACK:
        return lang, None

    requested = [x.strip() for x in lang.split("+") if x.strip()]
    if not requested:
        return lang, None

    available = _get_available_langs()
    if not available:
        # 探测失败，按原样传给 Tesseract，让它自己处理
        return lang, None

    kept = [l for l in requested if l in available]
    dropped = [l for l in requested if l not in available]

    if not kept:
        # 请求的语言全部缺失，回退到 eng（最常见）
        if "eng" in available:
            return "eng", (
                f"OCR 语言包降级：请求的 '{lang}' 全部缺失（tessdata 目录里没有 "
                f"{'+'.join(dropped)}），已自动回退到 'eng'。"
                f"如需识别中文请下载 chi_sim.traineddata 放到 "
                f"{os.path.dirname(TESSERACT_CMD)}\\tessdata\\ 目录。"
            )
        # 连 eng 都没有，原样返回交给 Tesseract 报错
        return lang, None

    if not dropped:
        # 全部可用，无需降级
        return lang, None

    # 部分降级
    actual = "+".join(kept)
    return actual, (
        f"OCR 语言包部分降级：请求 '{lang}'，缺失 {dropped}，实际使用 '{actual}'。"
        f"如需识别中文请下载 chi_sim.traineddata 放到 "
        f"{os.path.dirname(TESSERACT_CMD)}\\tessdata\\ 目录。"
    )


# 模块加载时立即设置 tesseract_cmd
_setup_tesseract()


def ocr_screen_region(region=None, lang="chi_sim+eng") -> str:
    """
    屏幕区域 OCR 识别（纯文字版）。
    region: (left, top, width, height)，None 为全屏
    lang: Tesseract 语言包，默认 chi_sim+eng

    返回：识别到的纯文本，未识别到则返回 "未识别到文字"
         如果发生了语言包降级，会在结果开头附一行提示
    """
    import pyautogui
    import pytesseract

    # 再次确保 tesseract_cmd 已设置（防 _setup_tesseract 被绕过）
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

    actual_lang, warn = _resolve_lang(lang)

    img = pyautogui.screenshot(region=region)
    try:
        text = pytesseract.image_to_string(img, lang=actual_lang)
    except Exception as e:
        return f"OCR 失败：{e}"

    text = text.strip()
    if not text:
        msg = "未识别到文字"
        if warn:
            msg = warn + "\n" + msg
        return msg

    return (warn + "\n" + text) if warn else text


def ocr_with_location(region=None, lang="chi_sim+eng", min_confidence: int = 30) -> str:
    """
    屏幕区域 OCR 识别（带坐标版）。
    用 pytesseract.image_to_data() 获取词级别数据。

    region: (left, top, width, height)，None 为全屏
    lang: Tesseract 语言包，默认 chi_sim+eng
    min_confidence: 置信度过滤阈值（0-100），低于此值的词会被过滤，默认 30

    返回格式（每个识别到的词一行）：
        OCR 识别结果（带坐标，共 N 个词）：
        [1] 文字="搜索" 中心=(120,45) 矩形=(80,30,160,60) 置信度=92
        [2] 文字="张三" 中心=(200,80) 矩形=(180,70,220,90) 置信度=88

    坐标说明：
    - 中心：词的中心点，可直接传给 mouse_click(x, y) 点击
    - 矩形：词的边界框，格式 (left, top, right, bottom)
    - 坐标都是屏幕绝对坐标（区域截图会自动加偏移）
    """
    import pyautogui
    import pytesseract

    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

    actual_lang, warn = _resolve_lang(lang)

    img = pyautogui.screenshot(region=region)

    try:
        # image_to_data 返回 dict，含 text/conf/left/top/width/height 等字段
        data = pytesseract.image_to_data(
            img, lang=actual_lang, output_type=pytesseract.Output.DICT
        )
    except Exception as e:
        return f"OCR 失败：{e}"

    words = []
    n = len(data["text"])
    for i in range(n):
        text = str(data["text"][i]).strip()
        # conf 可能是 -1（无效）或 0-100
        try:
            conf = int(float(data["conf"][i]))
        except (ValueError, TypeError):
            conf = -1

        if not text or conf < min_confidence:
            continue

        # 词在截图内的相对坐标
        rel_left = int(data["left"][i])
        rel_top = int(data["top"][i])
        w = int(data["width"][i])
        h = int(data["height"][i])

        # 区域截图时，加上 region 偏移得到屏幕绝对坐标
        offset_x = region[0] if region else 0
        offset_y = region[1] if region else 0

        abs_left = rel_left + offset_x
        abs_top = rel_top + offset_y
        abs_right = abs_left + w
        abs_bottom = abs_top + h
        center_x = abs_left + w // 2
        center_y = abs_top + h // 2

        words.append({
            "text": text,
            "center": (center_x, center_y),
            "rect": (abs_left, abs_top, abs_right, abs_bottom),
            "conf": conf,
        })

    if not words:
        msg = (
            "未识别到文字"
            f"（置信度阈值={min_confidence}，可降低 min_confidence 重试）"
        )
        if warn:
            msg = warn + "\n" + msg
        return msg

    header = f"OCR 识别结果（带坐标，共 {len(words)} 个词）："
    if warn:
        header = warn + "\n" + header
    lines = [header]
    for i, w in enumerate(words, 1):
        cx, cy = w["center"]
        l, t, r, b = w["rect"]
        lines.append(
            f'[{i}] 文字="{w["text"]}" '
            f"中心=({cx},{cy}) "
            f"矩形=({l},{t},{r},{b}) "
            f"置信度={w['conf']}"
        )
    return "\n".join(lines)
