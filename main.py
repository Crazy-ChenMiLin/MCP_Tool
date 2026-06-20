from config.settings import init_workspace
from view.mcp_tools import mcp

if __name__ == "__main__":
    # 控制器：初始化全局资源
    init_workspace()
    # 启动MCP服务
    mcp.run()
