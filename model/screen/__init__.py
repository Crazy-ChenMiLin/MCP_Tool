"""
视觉板块包（model/screen/）
========================
统一 re-export 视觉感知函数。

子模块：
- vision  视觉感知：take_screenshot, get_active_window_info, get_mouse_position, ocr_screen_region
"""
from model.screen.vision import (
    take_screenshot,
    get_active_window_info,
    get_mouse_position,
    ocr_screen_region,
)

__all__ = [
    "take_screenshot",
    "get_active_window_info",
    "get_mouse_position",
    "ocr_screen_region",
]
