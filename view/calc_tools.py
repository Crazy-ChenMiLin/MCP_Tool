"""
计算器 MCP 工具模块
====================
注册 2 个计算工具到 mcp 实例：

  add       加法
  multiply  乘法
"""
from view.server import mcp
from model.calc_ops import add as _add, multiply as _multiply


@mcp.tool()
def add(a: float, b: float) -> float:
    """计算两个数字的和"""
    return _add(a, b)

@mcp.tool()
def multiply(a: float, b: float) -> float:
    """计算两个数字的乘积"""
    return _multiply(a, b)
