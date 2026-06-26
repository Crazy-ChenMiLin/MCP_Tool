"""
Agent 编排层专项测试
====================
验证计划 Agent、实施 Agent、风险分级、执行记录等核心能力。

运行方式：
    C:/Python314/python.exe tests/test_agent.py

测试覆盖：
    1. 风险分级是否正确
    2. 低风险目标能生成计划
    3. 高风险目标会要求确认
    4. 没有确认时不执行高风险步骤
    5. 确认后能执行高风险步骤
    6. 工具不存在时执行失败并记录
    7. 参数缺失时执行失败
    8. 步骤失败时后续步骤停止
    9. 执行记录完整可查
   10. MCP 工具注册正确（39 个）
"""
import os
import sys
import asyncio

# 把项目根目录加入 sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

from config.settings import ALLOW_ROOT

from model.agent.plan import Plan, PlanStep
from model.agent.plan_agent import make_plan
from model.agent.executor import AgentExecutor
from model.agent.risk import assess_risk, HIGH_RISK_TOOLS, MEDIUM_RISK_TOOLS
from model.agent.audit import (
    get_last_record, format_record, clear_history,
    ExecutionRecord, StepRecord,
)
from model.agent.registry import get_tool, get_all_tool_names, get_tool_count


# ========== 测试框架 ==========
_passed = 0
_failed = 0
_failures = []


def check(name: str, condition: bool, detail: str = "") -> None:
    global _passed, _failed
    if condition:
        _passed += 1
        print(f"  [PASS] {name}")
    else:
        _failed += 1
        _failures.append((name, detail))
        print(f"  [FAIL] {name}  {detail}")


def section(title: str) -> None:
    print(f"\n=== {title} ===")


# ========== 1. 风险分级 ==========
def test_risk_classification() -> None:
    section("风险分级")

    # 高风险工具
    for tool in ["delete_path", "move_path", "mouse_click", "keyboard_type",
                  "kill_process", "launch_app", "open_url", "open_file"]:
        level, confirm = assess_risk(tool)
        check(f"{tool} 是高风险",
              level == "high" and confirm is True,
              f"实际: level={level}, confirm={confirm}")

    # 中风险工具
    for tool in ["write_text", "append_text", "make_dir", "replace_text"]:
        level, confirm = assess_risk(tool)
        check(f"{tool} 是中风险",
              level == "medium" and confirm is True,
              f"实际: level={level}, confirm={confirm}")

    # 低风险工具
    for tool in ["read_text", "list_dir", "get_info", "add", "multiply",
                  "take_screenshot", "get_mouse_position", "list_processes"]:
        level, confirm = assess_risk(tool)
        check(f"{tool} 是低风险",
              level == "low" and confirm is False,
              f"实际: level={level}, confirm={confirm}")

    # 未知工具默认为高风险
    level, confirm = assess_risk("nonexistent_tool_xyz")
    check("未知工具默认高风险",
          level == "high" and confirm is True,
          f"实际: level={level}, confirm={confirm}")


# ========== 2. 计划 Agent ==========
def test_plan_agent_low_risk() -> None:
    section("计划 Agent - 低风险计划")

    # 临时禁用 LLM，测试关键词规则的匹配行为
    import model.llm.config as llm_config
    original_enable = llm_config.LLM_ENABLE
    llm_config.LLM_ENABLE = False
    try:
        plan = make_plan("列出项目目录")
        check("生成计划不为空", len(plan.steps) > 0, f"步骤数: {len(plan.steps)}")
        check("匹配到 list_dir 工具",
              any(s.tool_name == "list_dir" for s in plan.steps),
              f"工具列表: {[s.tool_name for s in plan.steps]}")

        for step in plan.steps:
            if step.tool_name == "list_dir":
                check("list_dir 风险为 low", step.risk_level == "low",
                      f"实际: {step.risk_level}")
                check("list_dir 不需要确认", step.requires_confirmation is False,
                      f"实际: {step.requires_confirmation}")
                break
    finally:
        llm_config.LLM_ENABLE = original_enable


def test_plan_agent_high_risk_delete() -> None:
    section("计划 Agent - 高风险计划（删除文件）")

    import model.llm.config as llm_config
    original_enable = llm_config.LLM_ENABLE
    llm_config.LLM_ENABLE = False
    try:
        plan = make_plan("删除 D:/javaee/MCP/test.txt")
        check("生成计划不为空", len(plan.steps) > 0, f"步骤数: {len(plan.steps)}")

        delete_step = None
        for step in plan.steps:
            if step.tool_name == "delete_path":
                delete_step = step
                break

        check("匹配到 delete_path 工具", delete_step is not None,
              f"工具列表: {[s.tool_name for s in plan.steps]}")
        if delete_step:
            check("delete_path 风险为 high", delete_step.risk_level == "high",
                  f"实际: {delete_step.risk_level}")
            check("delete_path 需要确认", delete_step.requires_confirmation is True,
                  f"实际: {delete_step.requires_confirmation}")
            check("参数包含路径", "D:/javaee/MCP/test.txt" in str(delete_step.tool_args),
                  f"实际参数: {delete_step.tool_args}")
    finally:
        llm_config.LLM_ENABLE = original_enable


def test_plan_agent_high_risk_click() -> None:
    section("计划 Agent - 高风险计划（鼠标点击）")

    import model.llm.config as llm_config
    original_enable = llm_config.LLM_ENABLE
    llm_config.LLM_ENABLE = False
    try:
        plan = make_plan("点击屏幕上的确定按钮")
        check("生成计划不为空", len(plan.steps) > 0, f"步骤数: {len(plan.steps)}")

        click_step = None
        for step in plan.steps:
            if step.tool_name == "mouse_click":
                click_step = step
                break

        check("匹配到 mouse_click 工具", click_step is not None,
              f"工具列表: {[s.tool_name for s in plan.steps]}")
        if click_step:
            check("mouse_click 风险为 high", click_step.risk_level == "high",
                  f"实际: {click_step.risk_level}")
            check("mouse_click 需要确认", click_step.requires_confirmation is True,
                  f"实际: {click_step.requires_confirmation}")
    finally:
        llm_config.LLM_ENABLE = original_enable


def test_plan_agent_unknown() -> None:
    section("计划 Agent - 无法匹配的目标")

    # 临时禁用 LLM，测试关键词规则的兜底行为
    import model.llm.config as llm_config
    original_enable = llm_config.LLM_ENABLE
    llm_config.LLM_ENABLE = False
    try:
        plan = make_plan("做一些完全不相关的事情12345")
        check("未知目标生成高风险计划", len(plan.steps) == 1,
              f"步骤数: {len(plan.steps)}")
        if plan.steps:
            check("未知工具名是 unknown", plan.steps[0].tool_name == "unknown",
                  f"实际: {plan.steps[0].tool_name}")
            check("未知步骤需要确认", plan.steps[0].requires_confirmation is True,
                  f"实际: {plan.steps[0].requires_confirmation}")
    finally:
        llm_config.LLM_ENABLE = original_enable


# ========== 3. 实施 Agent ==========
def test_executor_block_high_risk() -> None:
    section("实施 Agent - 未确认时不执行高风险步骤")

    plan = Plan(goal="测试删除拦截")
    plan.steps.append(PlanStep(
        step_id=1,
        description="删除测试文件",
        tool_name="delete_path",
        tool_args={"abs_path": os.path.join(ALLOW_ROOT, "test_delete.txt")},
        risk_level="high",
        requires_confirmation=True,
    ))

    executor = AgentExecutor()
    record = executor.execute(plan)

    check("总体状态为 blocked", record.final_status == "blocked",
          f"实际: {record.final_status}")
    check("步骤状态为 blocked", record.steps[0].status == "blocked",
          f"实际: {record.steps[0].status}")
    check("错误信息包含确认提示", "确认" in record.steps[0].error,
          f"实际: {record.steps[0].error}")


def test_executor_with_confirmation() -> None:
    section("实施 Agent - 确认后执行高风险步骤")

    # 先创建一个要删除的文件
    test_file = os.path.join(ALLOW_ROOT, "test_agent_delete.txt")
    from model.file import write_text
    write_text(test_file, "temp")

    plan = Plan(goal="确认后删除文件")
    plan.steps.append(PlanStep(
        step_id=1,
        description="删除测试文件",
        tool_name="delete_path",
        tool_args={"abs_path": test_file},
        risk_level="high",
        requires_confirmation=True,
    ))

    executor = AgentExecutor()
    executor.confirm_step(plan.plan_id, 1)
    record = executor.execute(plan)

    check("总体状态为 success", record.final_status == "success",
          f"实际: {record.final_status}")
    check("步骤状态为 success", record.steps[0].status == "success",
          f"实际: {record.steps[0].status}")
    check("文件确实被删除", not os.path.exists(test_file),
          f"文件仍存在: {test_file}")


def test_executor_nonexistent_tool() -> None:
    section("实施 Agent - 工具不存在时停止")

    plan = Plan(goal="测试不存在的工具")
    plan.steps.append(PlanStep(
        step_id=1,
        description="调用不存在的工具",
        tool_name="nonexistent_tool",
        tool_args={"param": "value"},
        risk_level="low",
        requires_confirmation=False,
    ))
    # 加一个后续步骤，验证不会被执行
    plan.steps.append(PlanStep(
        step_id=2,
        description="列出目录",
        tool_name="list_dir",
        tool_args={"abs_dir": ALLOW_ROOT},
        risk_level="low",
        requires_confirmation=False,
    ))

    executor = AgentExecutor()
    record = executor.execute(plan)

    check("总体状态为 failed", record.final_status == "failed",
          f"实际: {record.final_status}")
    check("第一步状态为 failed", record.steps[0].status == "failed",
          f"实际: {record.steps[0].status}")
    check("错误信息包含工具不存在", "不存在" in record.steps[0].error,
          f"实际: {record.steps[0].error}")
    check("只记录了一步（后续未执行）", len(record.steps) == 1,
          f"实际步骤数: {len(record.steps)}")


def test_executor_missing_params() -> None:
    section("实施 Agent - 参数缺失时停止")

    plan = Plan(goal="测试参数缺失")
    plan.steps.append(PlanStep(
        step_id=1,
        description="读取文件但路径为空",
        tool_name="read_text",
        tool_args={"abs_file": ""},
        risk_level="low",
        requires_confirmation=False,
    ))

    executor = AgentExecutor()
    record = executor.execute(plan)

    check("总体状态为 failed", record.final_status == "failed",
          f"实际: {record.final_status}")
    check("步骤状态为 failed", record.steps[0].status == "failed",
          f"实际: {record.steps[0].status}")
    check("错误信息包含参数缺失", "缺失" in record.steps[0].error or "为空" in record.steps[0].error,
          f"实际: {record.steps[0].error}")


def test_executor_stop_on_failure() -> None:
    section("实施 Agent - 步骤失败时后续停止")

    plan = Plan(goal="测试失败停止")
    # 第一步：不存在的工具（会失败）
    plan.steps.append(PlanStep(
        step_id=1,
        description="调用不存在的工具",
        tool_name="fake_tool",
        tool_args={"x": "1"},
        risk_level="low",
        requires_confirmation=False,
    ))
    # 第二步：正常工具（不应被执行）
    plan.steps.append(PlanStep(
        step_id=2,
        description="列出目录",
        tool_name="list_dir",
        tool_args={"abs_dir": ALLOW_ROOT},
        risk_level="low",
        requires_confirmation=False,
    ))

    executor = AgentExecutor()
    record = executor.execute(plan)

    check("只记录了一步", len(record.steps) == 1,
          f"实际步骤数: {len(record.steps)}")
    check("第一步失败", record.steps[0].status == "failed",
          f"实际: {record.steps[0].status}")
    check("总体状态为 failed", record.final_status == "failed",
          f"实际: {record.final_status}")


def test_executor_low_risk_auto_execute() -> None:
    section("实施 Agent - 低风险步骤自动执行")

    plan = Plan(goal="测试低风险自动执行")
    plan.steps.append(PlanStep(
        step_id=1,
        description="列出目录",
        tool_name="list_dir",
        tool_args={"abs_dir": ALLOW_ROOT},
        risk_level="low",
        requires_confirmation=False,
    ))

    executor = AgentExecutor()
    record = executor.execute(plan)

    check("总体状态为 success", record.final_status == "success",
          f"实际: {record.final_status}")
    check("步骤状态为 success", record.steps[0].status == "success",
          f"实际: {record.steps[0].status}")
    check("有返回结果", record.steps[0].result is not None,
          "结果为空")


# ========== 4. 执行记录 ==========
def test_audit_record() -> None:
    section("执行记录")

    clear_history()

    plan = Plan(goal="测试执行记录")
    plan.steps.append(PlanStep(
        step_id=1,
        description="列出目录",
        tool_name="list_dir",
        tool_args={"abs_dir": ALLOW_ROOT},
        risk_level="low",
        requires_confirmation=False,
    ))

    executor = AgentExecutor()
    record = executor.execute(plan)

    # 验证记录字段完整性
    check("记录包含目标", record.goal == "测试执行记录",
          f"实际: {record.goal}")
    check("记录包含开始时间", record.started_at != "",
          f"实际: {record.started_at}")
    check("记录包含结束时间", record.finished_at != "",
          f"实际: {record.finished_at}")
    check("记录包含步骤", len(record.steps) == 1,
          f"实际步骤数: {len(record.steps)}")
    check("步骤包含工具名", record.steps[0].tool_name == "list_dir",
          f"实际: {record.steps[0].tool_name}")
    check("步骤包含参数", "abs_dir" in record.steps[0].tool_args,
          f"实际: {record.steps[0].tool_args}")
    check("步骤包含结果", record.steps[0].result is not None,
          "结果为空")
    check("记录包含总体状态", record.final_status == "success",
          f"实际: {record.final_status}")

    # 验证 get_last_record
    last = get_last_record()
    check("get_last_record 能获取到", last is not None, "返回 None")
    check("是同一个记录", last is record, "不是同一个对象")

    # 验证 format_record 输出
    text = format_record(record)
    check("格式化文本包含目标", "测试执行记录" in text,
          f"文本前50字: {text[:50]}")
    check("格式化文本包含状态", "success" in text,
          f"文本: {text[:100]}")


# ========== 5. 工具注册表 ==========
def test_registry() -> None:
    section("工具注册表")

    check("原有 36 个工具已注册", get_tool_count() >= 36,
          f"实际: {get_tool_count()}")

    # 验证几个关键工具存在
    for name in ["read_text", "write_text", "list_dir", "delete_path",
                  "add", "multiply", "take_screenshot", "mouse_click",
                  "launch_app", "open_url"]:
        tool = get_tool(name)
        check(f"注册表包含 {name}", tool is not None, f"{name} 未找到")

    # 验证不存在的工具返回 None
    check("不存在的工具返回 None",
          get_tool("nonexistent") is None,
          "不应返回非 None")


# ========== 5.5 确认状态跨计划隔离 ==========
def test_executor_cross_plan_isolation() -> None:
    section("实施 Agent - 确认状态不跨计划泄漏")

    from model.file import write_text

    # 计划1：删除文件1（高风险），确认后执行
    file1 = os.path.join(ALLOW_ROOT, "isolation_test_1.txt")
    write_text(file1, "temp")

    plan1 = Plan(goal="删除文件1")
    plan1.steps.append(PlanStep(
        step_id=1,
        description="删除文件1",
        tool_name="delete_path",
        tool_args={"abs_path": file1},
        risk_level="high",
        requires_confirmation=True,
    ))

    executor = AgentExecutor()
    executor.confirm_step(plan1.plan_id, 1)
    record1 = executor.execute(plan1)
    check("计划1确认后成功执行", record1.final_status == "success",
          f"实际: {record1.final_status}")
    check("计划1文件已删除", not os.path.exists(file1),
          f"文件仍存在: {file1}")

    # 计划2：删除文件2（高风险），不确认，直接执行
    file2 = os.path.join(ALLOW_ROOT, "isolation_test_2.txt")
    write_text(file2, "temp")

    plan2 = Plan(goal="删除文件2")
    plan2.steps.append(PlanStep(
        step_id=1,
        description="删除文件2",
        tool_name="delete_path",
        tool_args={"abs_path": file2},
        risk_level="high",
        requires_confirmation=True,
    ))

    # 不确认，直接执行计划2 —— 必须被 blocked
    record2 = executor.execute(plan2)
    check("计划2未确认被blocked", record2.final_status == "blocked",
          f"实际: {record2.final_status}")
    check("计划2步骤被blocked", record2.steps[0].status == "blocked",
          f"实际: {record2.steps[0].status}")
    check("计划2文件未被删除", os.path.exists(file2),
          f"文件不应被删除: {file2}")

    # 确认计划2后可以执行
    executor.confirm_step(plan2.plan_id, 1)
    record3 = executor.execute(plan2)
    check("计划2确认后成功", record3.final_status == "success",
          f"实际: {record3.final_status}")
    check("计划2文件已删除", not os.path.exists(file2),
          f"文件仍存在: {file2}")


# ========== 5.6 URL 参数提取 ==========
def test_plan_agent_open_url() -> None:
    section("计划 Agent - URL 参数提取")

    import model.llm.config as llm_config
    original_enable = llm_config.LLM_ENABLE
    llm_config.LLM_ENABLE = False
    try:
        plan = make_plan("打开网址 https://example.com")
        check("生成计划不为空", len(plan.steps) > 0, f"步骤数: {len(plan.steps)}")

        url_step = None
        for step in plan.steps:
            if step.tool_name == "open_url":
                url_step = step
                break

        check("匹配到 open_url 工具", url_step is not None,
              f"工具列表: {[s.tool_name for s in plan.steps]}")
        if url_step:
            check("URL参数不为空",
                  url_step.tool_args.get("url", "") != "",
                  f"实际参数: {url_step.tool_args}")
            check("URL提取正确",
                  url_step.tool_args.get("url", "") == "https://example.com",
                  f"实际: {url_step.tool_args.get('url', '')}")
            check("open_url 风险为 high", url_step.risk_level == "high",
                  f"实际: {url_step.risk_level}")
            check("open_url 需要确认", url_step.requires_confirmation is True,
                  f"实际: {url_step.requires_confirmation}")
    finally:
        llm_config.LLM_ENABLE = original_enable


# ========== 6. MCP 工具注册验证 ==========
async def test_mcp_agent_tools() -> None:
    section("MCP Agent 工具注册")

    from view.server import mcp
    import view.file.tools      # noqa
    import view.calc.tools      # noqa
    import view.screen.tools    # noqa
    import view.input.tools     # noqa
    import view.process.tools   # noqa
    import view.agent.tools     # noqa

    tools = await mcp.list_tools()
    tool_names = [t.name for t in tools]

    check("MCP 工具总数 = 40", len(tools) == 40,
          f"实际: {len(tools)}")

    # 验证新增的 3 个 agent 工具
    for agent_tool in ["agent_make_plan", "agent_execute_plan", "agent_review_last_run"]:
        check(f"MCP 包含 {agent_tool}", agent_tool in tool_names,
              f"缺失: {agent_tool}")

    # 验证原有 36 个工具仍在
    original_tools = [
        "file_read", "file_write", "file_append",
        "dir_list", "dir_make", "file_delete", "file_move", "file_copy",
        "file_info", "dir_tree", "dir_stats",
        "search_name", "search_content", "search_regex",
        "edit_replace", "edit_lines", "edit_insert", "edit_delete", "edit_regex",
        "calc_add", "calc_multiply",
        "screen_capture", "screen_window", "screen_mouse",
        "screen_ocr", "screen_ocr_detail",
        "mouse_move", "mouse_click", "mouse_scroll", "keyboard_type", "keyboard_press",
        "app_launch", "process_list", "app_close", "url_open", "file_open", "run_command",
    ]
    missing = [n for n in original_tools if n not in tool_names]
    check("原有 36 个工具全部仍在", len(missing) == 0,
          f"缺失: {missing}")


# ========== 主流程 ==========
def main() -> int:
    print("=" * 60)
    print("  Agent 编排层专项测试")
    print(f"  Python: {sys.version.split()[0]}")
    print(f"  工作目录: {ALLOW_ROOT}")
    print("=" * 60)

    # 确保工作目录存在
    if not os.path.exists(ALLOW_ROOT):
        os.makedirs(ALLOW_ROOT, exist_ok=True)

    # 1. 风险分级
    test_risk_classification()

    # 2. 计划 Agent
    test_plan_agent_low_risk()
    test_plan_agent_high_risk_delete()
    test_plan_agent_high_risk_click()
    test_plan_agent_unknown()
    test_plan_agent_open_url()

    # 3. 实施 Agent
    test_executor_block_high_risk()
    test_executor_with_confirmation()
    test_executor_nonexistent_tool()
    test_executor_missing_params()
    test_executor_stop_on_failure()
    test_executor_low_risk_auto_execute()
    test_executor_cross_plan_isolation()

    # 4. 执行记录
    test_audit_record()

    # 5. 工具注册表
    test_registry()

    # 6. MCP 工具注册
    asyncio.run(test_mcp_agent_tools())

    # 汇总
    print("\n" + "=" * 60)
    total = _passed + _failed
    print(f"  结果: {_passed} 通过 / {_failed} 失败 / {total} 总计")
    if _failures:
        print("\n  失败用例:")
        for name, detail in _failures:
            print(f"    - {name}: {detail}")
    print("=" * 60)

    return 0 if _failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
