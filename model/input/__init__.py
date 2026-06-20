"""
输入板块包（model/input/）
========================
统一 re-export 输入控制函数。

子模块：
- control  输入控制：mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_press
"""
from model.input.control import (
    mouse_move,
    mouse_click,
    mouse_scroll,
    keyboard_type,
    keyboard_press,
)

__all__ = [
    "mouse_move",
    "mouse_click",
    "mouse_scroll",
    "keyboard_type",
    "keyboard_press",
]
