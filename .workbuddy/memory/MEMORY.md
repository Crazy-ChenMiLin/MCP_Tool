# MCP_V1_Python 项目记忆

## 项目概述
Python MCP (Model Context Protocol) 文件服务项目，MVC 分层架构，按功能拆分模块。

## 架构设计（MVC 分层 + 按功能拆模块）

```
MCP_V1_Python/
├── config/
│   ├── __init__.py          # 包索引
│   └── settings.py          # 全局配置、路径安全校验
├── model/                    # Model 层：纯业务逻辑，无 MCP 依赖
│   ├── __init__.py          # 统一 re-export 所有函数
│   ├── file_read.py         # 读取：list_dir, search_file, read_text, get_file_info, get_file_tree
│   ├── file_write.py        # 写入：write_full, append_text, make_dir
│   ├── file_manage.py       # 管理：delete_file, move_file, copy_file
│   ├── file_search.py       # 搜索：grep_in_files, regex_search_files, get_file_stats
│   ├── file_edit.py         # 编辑：replace_text_content, replace_line_range, insert_at_line, delete_lines, regex_replace_in_file
│   └── calc_ops.py          # 计算：add, multiply
├── view/                     # View 层：MCP 协议接口
│   ├── __init__.py          # re-export mcp 实例
│   ├── server.py            # FastMCP 全局实例
│   ├── file_tools.py        # 19 个文件工具注册
│   └── calc_tools.py        # 2 个计算器工具注册
└── main.py                   # 入口：init_workspace + import tools + mcp.run()
```

## 运行环境（重要）
- mcp 库 v1.28.0 安装在系统 Python 3.14.5（`C:/Python314/python.exe`）
- managed Python 3.13.12 **未安装** mcp 库
- 运行命令：`C:/Python314/python.exe main.py`

## 工作目录约束
- ALLOW_ROOT = `C:\Users\26487\Desktop\MCP_Test`
- 所有文件操作限制在该目录内，safe_check_path() 做路径越权校验

## 已注册 MCP 工具（共 21 个）

**文件管理（7）：** list_directory, mkdir_dir, delete_file, move_file, copy_file, file_info, file_tree
**文件读写（3）：** read_file, write_file, append_file
**内容搜索（4）：** search_files, grep_in_files, regex_search, file_stats
**文本修改（5）：** replace_text, replace_lines, insert_at_line, delete_lines, regex_replace
**计算器（2）：** add, multiply

## 扩展指南
- 新增文件操作：在 model 对应功能模块加函数 → view/file_tools.py 加 @mcp.tool
- 注意：工具函数名和 Model 函数同名时需用 `as` 别名导入避免递归冲突
- 新增功能类别：model 新建模块 → model/__init__.py 加 re-export → view 新建 tools 模块 → main.py 加 import
- Model 层依赖：os, shutil, re, datetime
