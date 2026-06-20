"""
View 层 — MCP 协议接口层

子模块索引
==========
server.py       — FastMCP 实例（全局唯一 mcp 对象）
file_tools.py   — 文件相关 MCP 工具（19 个）
calc_tools.py   — 计算器 MCP 工具（2 个）

外部只需 from view.server import mcp 即可获取 MCP 实例
"""

from view.server import mcp

__all__ = ["mcp"]
