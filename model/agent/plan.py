"""
任务计划数据结构
================
定义 Plan（计划）和 PlanStep（计划步骤）的数据类。
被计划 Agent（plan_agent）和实施 Agent（executor）共同使用。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class PlanStep:
    """计划中的单个步骤"""
    step_id: int                           # 步骤编号，从 1 开始
    description: str                       # 这一步要做什么（人话描述）
    tool_name: str                         # 调用哪个 model 层函数（必须是真实存在的函数名）
    tool_args: dict[str, Any]              # 工具参数
    risk_level: str = "low"                # 风险等级：low / medium / high
    requires_confirmation: bool = False    # 是否需要用户确认才能执行
    status: str = "pending"                # pending / running / success / failed / blocked
    result: Any = None                     # 工具返回的结果
    error: str = ""                        # 错误信息


@dataclass
class Plan:
    """完整的任务计划"""
    goal: str                                           # 用户原始目标
    steps: list[PlanStep] = field(default_factory=list) # 步骤列表
    plan_id: str = field(default_factory=lambda: f"plan_{datetime.now().strftime('%Y%m%d%H%M%S%f')}")  # 唯一标识，用于绑定确认状态
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict:
        """转为可序列化的字典"""
        from dataclasses import asdict
        return asdict(self)

    def get_step(self, step_id: int) -> PlanStep | None:
        """按编号获取步骤"""
        for s in self.steps:
            if s.step_id == step_id:
                return s
        return None

    def all_success(self) -> bool:
        """所有步骤是否都成功完成"""
        if not self.steps:
            return False
        return all(s.status == "success" for s in self.steps)
