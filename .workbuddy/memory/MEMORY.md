# MCP_V1_Python 项目记忆

## 项目概述
Python MCP (Model Context Protocol) 文件服务项目，MVC 分层架构，按板块分组子包。

## 架构设计（板块子包结构 — model/ 与 view/ 1:1 映射）

```
MCP_V1_Python/
├── config/                    # 配置层
│   ├── __init__.py
│   └── settings.py           # 全局配置、路径安全校验、屏幕/输入控制安全机制
├── model/                     # 业务层：纯业务逻辑，无 MCP 依赖
│   ├── __init__.py           # 统一 re-export 所有子包函数
│   ├── file/                 # 文件板块包
│   │   ├── __init__.py       # re-export file 板块 16 个函数
│   │   ├── io.py             # 读写：read_text, write_text, append_text
│   │   ├── ops.py            # 管理：list_dir, make_dir, delete_path, move_path, copy_path
│   │   ├── query.py          # 查询：get_info, get_tree, get_stats
│   │   ├── search.py         # 搜索：search_by_name, search_by_content, search_by_regex
│   │   └── edit.py           # 编辑：replace_text, replace_lines, insert_lines, delete_lines, replace_regex
│   ├── calc/                 # 计算板块包
│   │   ├── __init__.py       # re-export calc 板块
│   │   └── ops.py            # add, multiply
│   ├── screen/               # 视觉板块包
│   │   ├── __init__.py       # re-export screen 板块（5 个函数）
│   │   ├── vision.py         # 图像采集：take_screenshot, get_active_window_info, get_mouse_position
│   │   └── ocr.py            # 文字识别：ocr_screen_region, ocr_with_location（带坐标）
│   └── input/                # 输入板块包
│       ├── __init__.py       # re-export input 板块
│       └── control.py        # mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_press
│   └── process/              # 进程管理板块包（新增）
│       ├── __init__.py       # re-export process 板块
│       └── manager.py        # launch_app, list_processes, kill_process, open_url, open_file
├── view/                      # 接口层：MCP 协议接口
│   ├── __init__.py
│   ├── server.py             # FastMCP 全局实例
│   ├── file/                 # 文件板块工具
│   │   ├── __init__.py
│   │   └── tools.py          # 19 个文件工具注册
│   ├── calc/                 # 计算板块工具
│   │   ├── __init__.py
│   │   └── tools.py          # 2 个计算器工具注册
│   ├── screen/               # 视觉板块工具
│   │   ├── __init__.py
│   │   └── tools.py          # 4 个视觉感知工具注册（含 pyautogui 依赖探测）
│   └── input/                # 输入板块工具
│       ├── __init__.py
│       └── tools.py          # 5 个输入控制工具注册（含 FAILSAFE/PAUSE 配置）
│   └── process/              # 进程管理板块工具（新增）
│       ├── __init__.py
│       └── tools.py          # 5 个进程管理工具注册（含白名单+黑名单安全机制）
└── main.py                    # 入口层：init_workspace + init_screen_dir + import tools + mcp.run()
```

## 运行环境（重要）
- mcp 库 v1.28.0 安装在系统 Python 3.14.5（`C:/Python314/python.exe`）
- managed Python 3.13.12 **未安装** mcp 库
- 运行命令：`C:/Python314/python.exe main.py`
- `mcp.list_tools()` 是异步方法，需 `asyncio.run()` 调用
- **Tesseract-OCR 5.4.0** 装在 `D:\Tesseract\tesseract.exe`，语言包在 `D:\Tesseract\tessdata\`
- **chi_sim 中文语言包**已通过 jsdelivr CDN 补装（GitHub 直连国内不通）
- 代码内 `config/settings.py` 的 `TESSERACT_CMD` 自动探测绝对路径，绕过 PATH 继承问题

## 已安装第三方库
- pyautogui 0.9.54（截图+鼠标+键盘）
- Pillow 12.2.0（图像处理，pyautogui 自动拉取）
- pytesseract 0.3.13（OCR 封装）
- pywin32 312（win32gui/win32process 窗口信息）

## 工作目录约束
- ALLOW_ROOT = `C:\Users\26487\Desktop\MCP_Test`
- SCREENSHOT_DIR = `{ALLOW_ROOT}/screenshots`（截图保存沙箱）

## 已注册 MCP 工具（共 36 个，命名规范：板块前缀 + 动作）

**文件IO（3）：** file_read, file_write, file_append
**文件管理（5）：** dir_list, dir_make, file_delete, file_move, file_copy
**查询统计（3）：** file_info, dir_tree, dir_stats
**内容搜索（3）：** search_name, search_content, search_regex
**文本编辑（5）：** edit_replace, edit_lines, edit_insert, edit_delete, edit_regex
**计算器（2）：** calc_add, calc_multiply
**视觉感知（5）：** screen_capture, screen_window, screen_mouse, screen_ocr, screen_ocr_detail
**输入控制（5）：** mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_press
**进程管理（5）：** app_launch, process_list, app_close, url_open, file_open

## 安全机制（屏幕/输入类）
1. 主开关 ENABLE_SCREEN_INPUT=True（可整体禁用）
2. pyautogui FAILSAFE=True（鼠标移角落紧急中止）+ PAUSE=0.1 限速
3. BLOCKED_HOTKEYS 黑名单：Ctrl+Alt+Del / Ctrl+Shift+Esc / Win+L / Win+R / Alt+F4
4. 参数校验：坐标范围、文本长度上限(5000)、截图路径沙箱
5. **OCR 三层防御**：TESSERACT_CMD 自动探测绝对路径 + 显式设置 tesseract_cmd + 语言包缺失自动降级（OCR_LANG_AUTO_FALLBACK 开关）

## 安全机制（进程管理类）
1. 启动白名单：20+ 常用程序可直接按名称启动（qq/wechat/vscode/notepad 等）
2. 路径校验：路径启动必须检查文件存在且为 .exe/.bat/.cmd/.lnk
3. 关键进程黑名单 PROTECTED_PROCESSES：system/svchost/winlogon/lsass 等禁止 kill
4. file_open 受 safe_check_path 约束，只能打开工作目录内文件
5. 依赖 psutil 推荐安装，未安装自动降级到 tasklist

## 扩展指南（子包结构）
- 新增文件操作：在 model/file/ 对应子模块加函数 → model/file/__init__.py 加 re-export → view/file/tools.py 加 @mcp.tool
- 新增功能板块（如网络板块）：
  1. model/ 下新建子包（如 model/network/），内含 __init__.py + 功能模块
  2. model/file/__init__.py 不用改，只在 model/__init__.py 加一行 `from model.network import ...`
  3. view/ 下新建对应子包 view/network/，内含 __init__.py + tools.py
  4. main.py 加一行 `import view.network.tools`
- 注意：工具函数名和 Model 函数同名时需用 `as` 别名导入避免递归冲突
- View 层新增板块需在 tools.py 顶部加依赖统一探测（try/except ImportError）
