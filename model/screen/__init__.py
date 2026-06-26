"""
视觉板块包（model/screen/）
========================
统一 re-export 视觉感知函数。

子模块（按职责拆分）：
- vision  图像采集：take_screenshot, get_active_window_info, get_mouse_position
- ocr     文字识别：ocr_screen_region, ocr_with_location
"""
from model.screen.vision import (
    take_screenshot,
    get_active_window_info,
    get_mouse_position,
)
from model.screen.ocr import (
    ocr_screen_region,
    ocr_with_location,
)

__all__ = [
    # vision — 图像采集
    "take_screenshot",
    "get_active_window_info",
    "get_mouse_position",
    # ocr — 文字识别
    "ocr_screen_region",
    "ocr_with_location",
]
