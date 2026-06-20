"""
计算板块 MCP 工具模块
====================
注册 2 个计算工具：calc_add, calc_multiply
"""
from view.server import mcp
from model.calc import add as _add, multiply as _multiply


@mcp.tool()
def calc_add(a: float, b: float) -> float:
    """计算两个数字的和"""
    return _add(a, b)

@mcp.tool()
def calc_multiply(a: float, b: float) -> float:
    """计算两个数字的乘积"""
    return _multiply(a, b)
