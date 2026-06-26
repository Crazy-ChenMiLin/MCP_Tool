"""
提示词构建
===========
把工具规则表转成大模型能看懂的工具清单，拼成系统提示词。
不直接导入 plan_agent（避免循环依赖），由调用方传入规则表。
"""


def build_tool_list(rules: list[dict]) -> str:
    """
    从规则表生成工具清单文本。
    每行格式：工具名(参数1, 参数2) - 用途说明
    """
    lines = []
    seen = set()
    for rule in rules:
        tool = rule["tool"]
        if tool in seen:
            continue
        seen.add(tool)
        desc = rule["desc"]
        if "params" in rule and rule["params"]:
            params = ", ".join(rule["params"].keys())
        elif "param" in rule and rule["param"]:
            params = rule["param"]
        else:
            params = ""
        lines.append(f"- {tool}({params}) - {desc}")
    return "\n".join(lines)


def build_system_prompt(tool_list: str) -> str:
    """
    构建系统提示词：角色说明 + 工具清单 + 路径约束 + 输出格式要求。
    """
    return (
        "你是一个任务规划助手。根据用户的目标，生成执行计划。\n\n"
        "可用工具列表：\n"
        f"{tool_list}\n\n"
        "重要约束：\n"
        "1. 只能使用上面列出的工具，不能编造不存在的工具名\n"
        "2. 每个步骤必须包含 tool（工具名）和 args（参数字典）\n"
        "3. 参数名必须和工具列表中的参数名完全一致\n"
        "4. 所有文件路径必须是 Windows 绝对路径，工作目录为 C:\\Users\\26487\\Desktop\\MCP_Test\n"
        "5. 如果目标需要多步完成，按执行顺序列出所有步骤\n"
        "6. 如果目标不明确或无法用现有工具完成，返回空数组 []\n"
        "7. write_text 可以写任何文件内容（包括代码），content 参数就是要写的文本\n"
        "8. run_command 可以执行系统命令（如运行 python 脚本），command 参数是命令字符串\n\n"
        '示例（用户说：写一个python代码输出hello，然后运行它）：\n'
        '[\n'
        '  {"tool": "write_text", "args": {"abs_file": "C:\\\\Users\\\\26487\\\\Desktop\\\\MCP_Test\\\\hello.py", "content": "print(\'hello\')"}},\n'
        '  {"tool": "run_command", "args": {"command": "python C:\\\\Users\\\\26487\\\\Desktop\\\\MCP_Test\\\\hello.py"}}\n'
        ']\n\n'
        "输出格式（只返回 JSON 数组，不要其他文字）：\n"
        "[\n"
        '  {"tool": "工具名", "args": {"参数名": "值"}},\n'
        '  {"tool": "工具名", "args": {"参数名": "值"}}\n'
        "]"
    )
