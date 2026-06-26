"""
执行记录模块
============
记录每次计划执行的完整审计日志。
可以回答三个问题：它准备做什么？它实际做了什么？如果失败，失败在哪一步？
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

# 全局执行历史记录（内存存储，第一阶段最小可用版）
_execution_history: list[ExecutionRecord] = []


@dataclass
class StepRecord:
    """单步执行记录"""
    step_id: int
    description: str
    tool_name: str
    tool_args: dict[str, Any]
    result: Any = None
    error: str = ""
    status: str = "pending"


@dataclass
class ExecutionRecord:
    """完整执行记录"""
    plan_id: str
    goal: str
    started_at: str
    finished_at: str = ""
    steps: list[StepRecord] = field(default_factory=list)
    final_status: str = "running"


def add_record(record: ExecutionRecord) -> None:
    """保存一条执行记录"""
    _execution_history.append(record)


def get_last_record() -> ExecutionRecord | None:
    """获取最近一条执行记录"""
    if _execution_history:
        return _execution_history[-1]
    return None


def clear_history() -> None:
    """清空所有历史记录（测试用）"""
    _execution_history.clear()


def format_record(record: ExecutionRecord) -> str:
    """把执行记录格式化成可读文本"""
    lines = [
        f"目标: {record.goal}",
        f"状态: {record.final_status}",
        f"开始: {record.started_at}",
        f"结束: {record.finished_at}",
        "",
    ]
    for step in record.steps:
        lines.append(f"  步骤 {step.step_id}: {step.description}")
        lines.append(f"    工具: {step.tool_name}")
        lines.append(f"    参数: {step.tool_args}")
        lines.append(f"    状态: {step.status}")
        if step.result is not None:
            result_str = str(step.result)
            if len(result_str) > 100:
                result_str = result_str[:100] + "..."
            lines.append(f"    结果: {result_str}")
        if step.error:
            lines.append(f"    错误: {step.error}")
    return "\n".join(lines)
