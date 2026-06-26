"""
程序入口
==========
1. 初始化工作目录 + 截图目录
2. 导入 view 层所有工具模块（触发 @mcp.tool 注册）
3. 启动 MCP 服务
"""
from config.settings import init_workspace, init_screen_dir
from view.server import mcp

# 导入工具模块，触发 @mcp.tool() 注册（路径与 model/ 层 1:1 映射）
import view.file.tools      # noqa: F401 — 注册 19 个文件工具
import view.calc.tools      # noqa: F401 — 注册 2 个计算工具
import view.screen.tools    # noqa: F401 — 注册 5 个视觉感知工具
import view.input.tools     # noqa: F401 — 注册 5 个输入控制工具
import view.process.tools   # noqa: F401 — 注册 5 个进程管理工具
import view.agent.tools     # noqa: F401 — 注册 3 个 Agent 编排工具

if __name__ == "__main__":
    # 控制器：初始化全局资源
    init_workspace()
    init_screen_dir()
    # 启动MCP服务
    mcp.run()
