"""
Agent 编排层模块
================
提供轻量版「计划 Agent + 实施 Agent」双角色编排能力。

- Plan / PlanStep     ：计划数据结构
- make_plan           ：计划 Agent，根据目标生成计划（不执行）
- AgentExecutor       ：实施 Agent，按计划逐步执行
- risk / audit        ：风险分级、执行记录
- registry            ：工具注册表（model 层函数名 → 函数对象）
"""
from model.agent.plan import Plan, PlanStep
from model.agent.plan_agent import make_plan
from model.agent.executor import AgentExecutor
from model.agent.risk import assess_risk, HIGH_RISK_TOOLS, MEDIUM_RISK_TOOLS
from model.agent.audit import (
    ExecutionRecord, StepRecord,
    get_last_record, format_record, clear_history,
)
from model.agent.registry import (
    get_tool, get_all_tool_names, get_tool_count, register_tool,
)

__all__ = [
    "Plan", "PlanStep",
    "make_plan",
    "AgentExecutor",
    "assess_risk", "HIGH_RISK_TOOLS", "MEDIUM_RISK_TOOLS",
    "ExecutionRecord", "StepRecord",
    "get_last_record", "format_record", "clear_history",
    "get_tool", "get_all_tool_names", "get_tool_count", "register_tool",
]
