"""
计算板块包（model/calc/）
========================
统一 re-export 计算操作函数。

子模块：
- ops  计算：add, multiply
"""
from model.calc.ops import (
    add,
    multiply,
)

__all__ = [
    "add",
    "multiply",
]
