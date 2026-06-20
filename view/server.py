"""
MCP Server 实例模块
====================
创建全局唯一的 FastMCP 实例
由 file_tools.py / calc_tools.py 导入并注册工具
由 main.py 导入并启动服务
"""
from mcp.server.fastmcp import FastMCP

# 全局唯一 MCP 实例
mcp = FastMCP("分层架构文件MCP")
