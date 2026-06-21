"""
接口层（view/）— MCP 协议接口

板块子包索引（与 model/ 层 1:1 映射）
==========
server.py          — FastMCP 实例（全局唯一 mcp 对象）
file/tools.py      — 文件类 MCP 工具（19 个）
calc/tools.py      — 计算器 MCP 工具（2 个）
screen/tools.py    — 视觉感知 MCP 工具（4 个）
input/tools.py     — 输入控制 MCP 工具（5 个）
process/tools.py   — 进程管理 MCP 工具（5 个）

外部只需 from view.server import mcp 即可获取 MCP 实例
新增板块只需建一个子包，在 main.py 加一行 import
"""

from view.server import mcp

__all__ = ["mcp"]
