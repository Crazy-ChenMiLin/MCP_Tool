"""
Agent MCP 工具注册
==================
注册 3 个新 MCP 工具，实现双 Agent 编排层的对外接口：

1. agent_make_plan    — 根据用户目标生成计划（不执行）
2. agent_execute_plan — 执行已确认的计划
3. agent_review_last_run — 查看最近一次执行记录

原有 36 个 MCP 工具完全不受影响。
"""
from __future__ import annotations

import json
from dataclasses import asdict

from view.server import mcp

from model.agent.plan_agent import make_plan as _make_plan
from model.agent.executor import AgentExecutor
from model.agent.audit import get_last_record, format_record
from model.agent.registry import register_tool

# 全局执行器实例（在进程生命周期内保持状态）
_executor = AgentExecutor()
# 最近生成的计划（内存缓存，供 execute_plan 引用）
_last_plan = None


@mcp.tool()
def agent_make_plan(goal: str) -> str:
    """根据用户目标生成执行计划。只生成计划，不执行任何操作。"""
    global _last_plan
    plan = _make_plan(goal)
    _last_plan = plan

    lines = [
        f"目标: {plan.goal}",
        f"步骤数: {len(plan.steps)}",
        "",
    ]

    for step in plan.steps:
        confirm_text = "需要确认" if step.requires_confirmation else "无需确认"
        lines.append(f"  步骤 {step.step_id}: {step.description}")
        lines.append(f"    工具: {step.tool_name}")
        lines.append(f"    参数: {step.tool_args}")
        lines.append(f"    风险: {step.risk_level}（{confirm_text}）")
        lines.append("")

    return "\n".join(lines)


@mcp.tool()
def agent_execute_plan(confirmed_steps: str = "") -> str:
    """
    执行最近生成的计划。
    高风险步骤需要先确认。传入 confirmed_steps 参数（逗号分隔的步骤编号）来确认。
    例如: "1,3" 表示确认第 1 步和第 3 步。
    """
    global _last_plan, _executor

    if _last_plan is None:
        return "错误: 请先调用 agent_make_plan 生成计划。"

    # 解析确认的步骤编号
    if confirmed_steps.strip():
        try:
            step_ids = [int(s.strip()) for s in confirmed_steps.split(",") if s.strip()]
            _executor.confirm_steps(_last_plan.plan_id, step_ids)
        except ValueError:
            return "错误: confirmed_steps 格式不正确，请用逗号分隔的步骤编号，如 '1,3'"

    # 执行计划
    record = _executor.execute(_last_plan)
    return format_record(record)


@mcp.tool()
def agent_review_last_run() -> str:
    """查看最近一次执行记录的详细信息。"""
    record = get_last_record()
    if record is None:
        return "暂无执行记录。"
    return format_record(record)


# 把 agent 工具也注册到内部注册表中（让实施 Agent 也能引用它们）
register_tool("agent_make_plan", agent_make_plan)
register_tool("agent_execute_plan", agent_execute_plan)
register_tool("agent_review_last_run", agent_review_last_run)
