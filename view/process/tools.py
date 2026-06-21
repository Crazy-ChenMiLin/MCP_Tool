"""
进程管理 MCP 工具模块
====================
注册 5 个进程/程序相关工具：app_launch, process_list, app_close, url_open, file_open

功能：
- app_launch     启动 QQ、微信等桌面应用程序
- process_list   查看当前运行中的进程
- app_close      关闭指定应用程序
- url_open       用默认浏览器打开链接
- file_open      用系统默认程序打开文件

安全机制：
- 启动程序：白名单机制（QQ/微信/VSCode 等）+ 路径合法性校验
- 关闭进程：系统关键进程黑名单保护
- 所有操作都有参数校验

依赖：
- psutil（推荐，提供更好的进程查询能力；未安装时自动降级到 tasklist）
"""
from view.server import mcp
from model.process import (
    launch_app as _launch_app,
    list_processes as _list_processes,
    kill_process as _kill_process,
    open_url as _open_url,
    open_file as _open_file,
)


@mcp.tool()
def app_launch(app: str) -> str:
    """
    启动桌面应用程序。

    支持三种方式：
    1. 白名单名称（推荐）：qq / 微信 / wechat / 钉钉 / dingtalk / 飞书 / feishu /
       chrome / edge / vscode / cursor / notepad / 记事本 / explorer / calc / 计算器
    2. 完整路径：C:\\Program Files\\...\\QQ.exe
    3. .exe 文件名：QQ.exe（在系统 PATH 中搜索）

    示例：
    - app_launch("qq")          → 启动 QQ
    - app_launch("微信")         → 启动微信
    - app_launch("vscode")      → 启动 VS Code
    """
    return _launch_app(app)


@mcp.tool()
def process_list(keyword: str = "") -> str:
    """
    查看当前运行中的进程列表。
    keyword 可选，填入关键词只显示匹配的进程名。

    返回 PID、进程名、内存占用。最多显示 50 个进程，按内存排序。

    示例：
    - process_list()           → 显示所有进程 Top 50
    - process_list("qq")       → 只显示含 "qq" 的进程
    """
    return _list_processes(keyword)


@mcp.tool()
def app_close(target: str) -> str:
    """
    关闭指定应用程序。
    target 可以是进程名称或 PID 数字。

    安全限制：
    - 禁止关闭系统关键进程（system/svchost/winlogon 等）
    - 按名称匹配会关闭所有同名进程实例

    示例：
    - app_close("QQ.exe")      → 关闭所有 QQ 进程
    - app_close(12345)         → 关闭 PID 12345 的进程
    """
    return _kill_process(target)


@mcp.tool()
def url_open(url: str) -> str:
    """
    用默认浏览器打开网址。
    支持 http/https/mailto 协议。如果不带前缀会自动补 https://

    示例：
    - url_open("www.baidu.com")        → 打开百度
    - url_open("https://github.com")  → 打开 GitHub
    - url_open("mailto:test@qq.com")   → 打开邮件客户端
    """
    return _open_url(url)


@mcp.tool()
def file_open(file_path: str) -> str:
    """
    用系统默认关联的程序打开文件。
    .txt → 记事本，.png → 图片查看器，.html → 浏览器，等等。

    文件路径必须是 MCP_Test 工作目录内的文件。

    示例：
    - file_open("screenshots/screenshot.png")  → 用图片查看器打开截图
    - file_open("test.txt")                   → 用记事本打开文本文件
    """
    from config.settings import safe_check_path
    ok, data = safe_check_path(file_path)
    if not ok:
        return data
    return _open_file(data)
