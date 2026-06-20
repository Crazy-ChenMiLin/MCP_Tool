"""
程序入口
==========
1. 初始化工作目录
2. 导入 view 层所有工具模块（触发 @mcp.tool 注册）
3. 启动 MCP 服务
"""
from config.settings import init_workspace
from view.server import mcp

# 导入工具模块，触发 @mcp.tool() 注册
import view.file_tools    # noqa: F401 — 注册 19 个文件工具
import view.calc_tools    # noqa: F401 — 注册 2 个计算工具

if __name__ == "__main__":
    # 控制器：初始化全局资源
    init_workspace()
    # 启动MCP服务
    mcp.run()
