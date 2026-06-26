"""
计划 Agent
==========
根据用户目标生成执行计划。

优先调用大模型（LLM）理解意图并生成计划；
如果 LLM 未启用或调用失败，自动回退到关键词规则匹配。

计划 Agent 只做计划，不直接执行任何工具。
"""
from __future__ import annotations

from model.agent.debug import log, separator
from model.agent.plan import Plan, PlanStep
from model.agent.risk import assess_risk
from model.llm.config import LLM_ENABLE
from model.llm.client import call_llm
from model.llm.prompts import build_tool_list, build_system_prompt


# ============================================================
# 工具匹配规则
# ============================================================
# 每条规则定义：匹配关键词、对应的 model 层函数名、人话描述、参数提取模式
# 优先级：列表前面的规则优先匹配

_TOOL_RULES: list[dict] = [
    # ---------- 文件板块 ----------
    {
        "keywords": ["列出目录", "列目录", "查看目录", "目录列表", "列出", "list dir", "ls "],
        "tool": "list_dir",
        "desc": "列出目录内容",
        "param": "abs_dir",
    },
    {
        "keywords": ["读取文件", "查看文件", "读文件", "打开文件内容", "read file"],
        "tool": "read_text",
        "desc": "读取文件内容",
        "param": "abs_file",
    },
    {
        "keywords": ["写入文件", "写文件", "创建文件", "写代码", "写一个", "写py", "写python", "创建代码", "新建代码", "保存代码", "生成代码", "write file"],
        "tool": "write_text",
        "desc": "写入文件内容",
        "params": {"abs_file": "文件路径", "content": "文件内容"},
    },
    {
        "keywords": ["追加内容", "追加写入", "append"],
        "tool": "append_text",
        "desc": "向文件追加内容",
        "params": {"abs_file": "文件路径", "content": "追加内容"},
    },
    {
        "keywords": ["创建目录", "新建目录", "建文件夹", "make dir"],
        "tool": "make_dir",
        "desc": "创建新目录",
        "param": "abs_dir",
    },
    {
        "keywords": ["删除文件", "删除目录", "删掉", "移除文件", "删除", "delete file"],
        "tool": "delete_path",
        "desc": "删除文件或目录",
        "param": "abs_path",
    },
    {
        "keywords": ["移动文件", "移动目录", "剪切文件", "move file"],
        "tool": "move_path",
        "desc": "移动文件或目录",
        "params": {"abs_src": "源路径", "abs_dst": "目标路径"},
    },
    {
        "keywords": ["复制文件", "复制目录", "拷贝文件", "copy file"],
        "tool": "copy_path",
        "desc": "复制文件或目录",
        "params": {"abs_src": "源路径", "abs_dst": "目标路径"},
    },
    {
        "keywords": ["文件信息", "查看详情", "file info"],
        "tool": "get_info",
        "desc": "获取文件详细信息",
        "param": "abs_path",
    },
    {
        "keywords": ["目录树", "文件树", "dir tree"],
        "tool": "get_tree",
        "desc": "生成目录树结构",
        "param": "abs_dir",
    },
    {
        "keywords": ["目录统计", "文件夹统计", "dir stats"],
        "tool": "get_stats",
        "desc": "统计目录信息",
        "param": "abs_root",
    },
    {
        "keywords": ["搜索文件名", "按名搜索", "search name"],
        "tool": "search_by_name",
        "desc": "按文件名搜索",
        "params": {"abs_root": "搜索根目录", "keyword": "关键词"},
    },
    {
        "keywords": ["搜索内容", "内容搜索", "search content"],
        "tool": "search_by_content",
        "desc": "按文件内容搜索",
        "params": {"abs_root": "搜索根目录", "pattern": "搜索模式"},
    },
    {
        "keywords": ["正则搜索", "regex search"],
        "tool": "search_by_regex",
        "desc": "正则表达式搜索",
        "params": {"abs_root": "搜索根目录", "pattern": "正则表达式"},
    },
    # ---------- 文本编辑 ----------
    {
        "keywords": ["替换文本", "精准替换", "replace text"],
        "tool": "replace_text",
        "desc": "精准替换文本",
        "params": {"abs_file": "文件路径", "old": "原文本", "new": "新文本"},
    },
    {
        "keywords": ["替换行", "行替换", "replace lines"],
        "tool": "replace_lines",
        "desc": "替换指定行",
        "param": "abs_file",
    },
    {
        "keywords": ["插入行", "insert line"],
        "tool": "insert_lines",
        "desc": "插入新行",
        "param": "abs_file",
    },
    {
        "keywords": ["删除行", "删除第", "delete line"],
        "tool": "delete_lines",
        "desc": "删除指定行",
        "param": "abs_file",
    },
    {
        "keywords": ["正则替换", "regex replace"],
        "tool": "replace_regex",
        "desc": "正则表达式替换",
        "param": "abs_file",
    },
    # ---------- 计算板块 ----------
    {
        "keywords": ["加法", "相加", "求和", "add "],
        "tool": "add",
        "desc": "计算两数之和",
        "params": {"a": "第一个数", "b": "第二个数"},
    },
    {
        "keywords": ["乘法", "相乘", "multiply"],
        "tool": "multiply",
        "desc": "计算两数之积",
        "params": {"a": "第一个数", "b": "第二个数"},
    },
    # ---------- 视觉板块 ----------
    {
        "keywords": ["截图", "截屏", "screenshot"],
        "tool": "take_screenshot",
        "desc": "截取屏幕截图",
        "param": None,
    },
    {
        "keywords": ["窗口信息", "活动窗口", "active window"],
        "tool": "get_active_window_info",
        "desc": "获取活动窗口信息",
        "param": None,
    },
    {
        "keywords": ["鼠标位置", "鼠标坐标", "mouse position"],
        "tool": "get_mouse_position",
        "desc": "获取鼠标当前位置",
        "param": None,
    },
    {
        "keywords": ["文字识别", "ocr"],
        "tool": "ocr_screen_region",
        "desc": "OCR 文字识别",
        "param": None,
    },
    {
        "keywords": ["带坐标识别", "坐标ocr"],
        "tool": "ocr_with_location",
        "desc": "带坐标的 OCR 识别",
        "param": None,
    },
    # ---------- 输入板块 ----------
    {
        "keywords": ["右键", "双击", "右击", "点击", "单击", "mouse click", "click"],
        "tool": "mouse_click",
        "desc": "鼠标点击",
        "param": None,
    },
    {
        "keywords": ["移动鼠标", "鼠标移动", "mouse move"],
        "tool": "mouse_move",
        "desc": "移动鼠标到指定位置",
        "params": {"x": "X坐标", "y": "Y坐标"},
    },
    {
        "keywords": ["滚轮", "滚动", "scroll"],
        "tool": "mouse_scroll",
        "desc": "鼠标滚轮操作",
        "param": "clicks",
    },
    {
        "keywords": ["键盘输入", "打字", "输入文字", "type text", "keyboard type"],
        "tool": "keyboard_type",
        "desc": "键盘输入文字",
        "param": "text",
    },
    {
        "keywords": ["快捷键", "按键", "keypress", "keyboard press"],
        "tool": "keyboard_press",
        "desc": "按下键盘快捷键",
        "param": "keys",
    },
    # ---------- 进程板块 ----------
    {
        "keywords": ["启动程序", "打开程序", "运行程序", "启动应用", "launch app"],
        "tool": "launch_app",
        "desc": "启动应用程序",
        "param": "app",
    },
    {
        "keywords": ["进程列表", "查看进程", "列出进程", "process list"],
        "tool": "list_processes",
        "desc": "查看运行中的进程",
        "param": None,
    },
    {
        "keywords": ["关闭程序", "结束进程", "杀进程", "kill process", "close app"],
        "tool": "kill_process",
        "desc": "关闭指定进程",
        "param": "target",
    },
    {
        "keywords": ["打开网址", "打开链接", "open url"],
        "tool": "open_url",
        "desc": "打开网页链接",
        "param": "url",
    },
    {
        "keywords": ["用默认程序打开", "系统打开", "open file with"],
        "tool": "open_file",
        "desc": "用系统默认程序打开文件",
        "param": "file_path",
    },
    # ---------- 命令执行 ----------
    {
        "keywords": ["执行命令", "运行命令", "run command", "执行脚本", "运行脚本", "运行代码", "运行py", "运行python", "执行代码", "执行py", "运行结果", "跑代码", "跑一下"],
        "tool": "run_command",
        "desc": "执行系统命令",
        "params": {"command": "命令字符串", "timeout": 30},
    },
]


# ============================================================
# 路径提取工具
# ============================================================

def _extract_paths(text: str) -> list[str]:
    """从文本中提取路径（引号内路径 或 盘符路径）"""
    import re
    paths: list[str] = []
    # 引号包裹的路径
    for m in re.finditer(r'"([^"]+)"', text):
        paths.append(m.group(1))
    # Windows 绝对路径（不在引号内的）
    for m in re.finditer(r'(?<!["\w])([A-Za-z]:[/\\][^\s"]+)', text):
        paths.append(m.group(1))
    return paths


def _extract_urls(text: str) -> list[str]:
    """从文本中提取 http/https URL"""
    import re
    urls: list[str] = []
    # 引号内的 URL
    for m in re.finditer(r'"(https?://[^"]+)"', text):
        urls.append(m.group(1))
    # 裸 URL（不在引号内的）
    for m in re.finditer(r'(https?://[^\s"]+)', text):
        urls.append(m.group(1))
    return urls


def _extract_params(goal: str, rule: dict) -> dict:
    """从目标文本中提取工具参数"""
    paths = _extract_paths(goal)

    # 双路径参数（move / copy）
    if "params" in rule and len(rule["params"]) == 2:
        keys = list(rule["params"].keys())
        if "abs_src" in keys and "abs_dst" in keys:
            if len(paths) >= 2:
                return {"abs_src": paths[0], "abs_dst": paths[1]}
            elif len(paths) == 1:
                return {"abs_src": paths[0], "abs_dst": ""}
            return {"abs_src": "", "abs_dst": ""}
        # 其他双参数（如 write_text 的 abs_file + content）
        if len(paths) >= 1:
            return {keys[0]: paths[0], keys[1]: ""}
        return {k: "" for k in keys}

    # 单参数
    if "param" in rule and rule["param"] is not None:
        param_name = rule["param"]

        # URL 类型参数：用 URL 提取而非路径提取
        if param_name == "url":
            urls = _extract_urls(goal)
            if urls:
                return {"url": urls[0]}
            return {"url": ""}

        # 路径类型参数
        if paths:
            return {param_name: paths[0]}
        return {param_name: ""}

    # 无参数
    return {}


# ============================================================
# LLM 计划构建（从大模型返回的步骤列表构建 Plan 对象）
# ============================================================

def _build_plan_from_llm(goal: str, llm_steps: list[dict]) -> Plan:
    """
    将 LLM 返回的步骤列表转换为 Plan 对象。

    每个步骤字典格式: {"tool": "工具名", "args": {参数字典}, "description": "描述"}
    对每个工具调用 assess_risk 获取风险等级，确保安全机制不跳过。
    """
    plan = Plan(goal=goal)

    # 收集所有合法工具名（用于校验 LLM 输出）
    valid_tools = {rule["tool"] for rule in _TOOL_RULES}
    log("计划", f"合法工具列表: {sorted(valid_tools)}")

    for i, step_dict in enumerate(llm_steps):
        tool_name = step_dict.get("tool", "")
        tool_args = step_dict.get("args", {})
        description = step_dict.get("description", f"LLM 步骤 {i + 1}")

        # 校验工具名是否在允许列表内
        if tool_name not in valid_tools:
            log("计划", f"步骤 {i+1}: 工具 '{tool_name}' 不在合法列表中，已拦截")
            step = PlanStep(
                step_id=i + 1,
                description=f"[拦截] LLM 返回了未知工具 '{tool_name}'，已跳过",
                tool_name="unknown",
                tool_args={},
                risk_level="high",
                requires_confirmation=True,
                status="blocked",
            )
            plan.steps.append(step)
            continue

        risk_level, requires_confirmation = assess_risk(tool_name)
        log("计划", f"步骤 {i+1}: 工具={tool_name}, 风险={risk_level}, 需确认={requires_confirmation}")

        step = PlanStep(
            step_id=i + 1,
            description=description,
            tool_name=tool_name,
            tool_args=tool_args,
            risk_level=risk_level,
            requires_confirmation=requires_confirmation,
            status="pending",
        )
        plan.steps.append(step)

    return plan


# ============================================================
# 关键词规则计划生成（兜底，不依赖大模型）
# ============================================================

def _make_plan_with_rules(goal: str) -> Plan:
    """
    通过关键词匹配识别意图，生成执行计划（兜底方案）。

    当 LLM 未启用或调用失败时使用。
    只生成计划，不执行任何工具。
    """
    goal_lower = goal.lower()
    plan = Plan(goal=goal)
    step_id = 1

    for rule in _TOOL_RULES:
        matched = False
        matched_keyword = ""
        for keyword in rule["keywords"]:
            if keyword in goal or keyword.lower() in goal_lower:
                matched = True
                matched_keyword = keyword
                break

        if matched:
            tool_name = rule["tool"]
            risk_level, requires_confirmation = assess_risk(tool_name)
            tool_args = _extract_params(goal, rule)
            log("规则", f"匹配到关键词 '{matched_keyword}' → 工具: {tool_name}, 风险: {risk_level}")

            step = PlanStep(
                step_id=step_id,
                description=rule["desc"],
                tool_name=tool_name,
                tool_args=tool_args,
                risk_level=risk_level,
                requires_confirmation=requires_confirmation,
                status="pending",
            )
            plan.steps.append(step)
            step_id += 1

    # 如果没有任何规则匹配，生成一个通用的待确认步骤
    if not plan.steps:
        log("规则", "没有任何关键词匹配到，生成 unknown 步骤")
        plan.steps.append(PlanStep(
            step_id=1,
            description=f"未识别到匹配工具，需人工处理: {goal}",
            tool_name="unknown",
            tool_args={},
            risk_level="high",
            requires_confirmation=True,
            status="pending",
        ))
    else:
        log("规则", f"规则匹配完成，共 {len(plan.steps)} 个步骤")

    return plan


# ============================================================
# 计划生成主函数（优先 LLM，失败回退规则）
# ============================================================

def make_plan(goal: str) -> Plan:
    """
    根据用户目标生成执行计划。

    流程：
    1. 如果 LLM_ENABLE=true，先调大模型生成计划
    2. 如果模型返回了合法步骤，用 _build_plan_from_llm 构建 Plan
    3. 如果模型未启用、调用失败、或返回空结果，回退到关键词规则

    无论走哪条路，风险分级（assess_risk）都会对每个步骤生效，
    模型不能跳过安全机制。

    参数:
        goal: 用户的目标描述（自然语言）

    返回:
        Plan 对象
    """
    separator("计划生成")
    log("计划", f"用户目标: {goal}")

    # 优先尝试 LLM
    if LLM_ENABLE:
        log("计划", "LLM 已启用，优先调用大模型")
        try:
            tool_list = build_tool_list(_TOOL_RULES)
            system_prompt = build_system_prompt(tool_list)
            llm_steps = call_llm(goal, system_prompt)

            if llm_steps:
                log("计划", f"大模型返回 {len(llm_steps)} 个步骤，开始构建计划")
                plan = _build_plan_from_llm(goal, llm_steps)
                if plan and plan.steps:
                    log("计划", f"LLM 计划构建完成，共 {len(plan.steps)} 步")
                    return plan
            else:
                log("计划", "大模型返回空结果，回退到规则匹配")
        except Exception as e:
            log("计划", f"LLM 调用异常: {e}，回退到规则匹配")

    # 回退到关键词规则
    log("计划", "使用关键词规则匹配")
    return _make_plan_with_rules(goal)
