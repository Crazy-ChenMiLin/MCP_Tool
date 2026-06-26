"""
风险分级模块
============
根据工具名称判断风险等级，决定是否需要用户确认。

规则：
- HIGH  ：删除/移动/覆盖文件、鼠标点击、键盘输入、关闭程序、发消息、启动外部程序、打开URL、执行系统命令
- MEDIUM：写文件、编辑文件、创建目录
- LOW   ：读取文件、列目录、查询信息、计算、截图、OCR
- 无法判断的工具，默认按 HIGH 处理
"""

# 高风险工具集合 — 这些工具可能改变外部状态或造成不可逆操作
HIGH_RISK_TOOLS = frozenset({
    "delete_path", "move_path", "copy_path",
    "mouse_move", "mouse_click", "mouse_scroll",
    "keyboard_type", "keyboard_press",
    "kill_process", "launch_app", "open_url", "open_file",
    "run_command", "run_command_check",
})

# 中风险工具集合 — 这些工具会修改文件内容或结构
MEDIUM_RISK_TOOLS = frozenset({
    "write_text", "append_text", "make_dir",
    "replace_text", "replace_lines", "insert_lines", "delete_lines", "replace_regex",
})

# 低风险工具集合 — 只读/查询类工具，显式列出，不在此表的工具一律按 high 处理
LOW_RISK_TOOLS = frozenset({
    "read_text", "list_dir", "get_info", "get_tree", "get_stats",
    "search_by_name", "search_by_content", "search_by_regex",
    "add", "multiply",
    "take_screenshot", "get_active_window_info", "get_mouse_position",
    "ocr_screen_region", "ocr_with_location",
    "list_processes",
})


def assess_risk(tool_name: str) -> tuple[str, bool]:
    """
    评估工具的风险等级。

    返回:
        (risk_level, requires_confirmation)
        risk_level: 'low' / 'medium' / 'high'
        requires_confirmation: 是否需要用户确认

    如果工具名不在已知列表中（LOW/MEDIUM/HIGH），默认按 high 处理。
    """
    if tool_name in HIGH_RISK_TOOLS:
        return "high", True
    elif tool_name in MEDIUM_RISK_TOOLS:
        return "medium", True
    elif tool_name in LOW_RISK_TOOLS:
        return "low", False
    else:
        # 未知工具默认按 high 处理，宁可多确认也不能漏拦
        return "high", True
