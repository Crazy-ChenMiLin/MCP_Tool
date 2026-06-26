"""
实施 Agent（执行器）
====================
按照计划逐步执行工具调用。

核心规则：
- 只按计划执行，不擅自新增步骤
- 不擅自替换工具
- 高风险步骤没有确认时不会执行
- 工具不存在时会停止
- 参数缺失时会停止
- 某一步失败时后续步骤不会继续执行
- 执行结果会被完整记录
"""
from __future__ import annotations

from datetime import datetime

from model.agent.debug import log, separator
from model.agent.plan import Plan, PlanStep
from model.agent.audit import (
    ExecutionRecord, StepRecord,
    add_record, get_last_record, format_record,
)
from model.agent.risk import assess_risk
from model.agent.registry import get_tool


class AgentExecutor:
    """
    计划执行器

    用法:
        executor = AgentExecutor()
        record = executor.execute(plan)
        executor.confirm_step(1)         # 确认第 1 步
        record = executor.execute(plan)  # 重新执行
    """

    def __init__(self) -> None:
        # 已确认的步骤：plan_id → {step_id, ...}
        # 每份计划独立维护确认状态，不跨计划泄漏
        self._confirmed: dict[str, set[int]] = {}
        # 当前正在执行的计划 ID（由 execute 设置，供 _execute_step 查询）
        self._current_plan_id: str = ""

    def confirm_step(self, plan_id: str, step_id: int) -> None:
        """确认某个计划的某个步骤，允许执行器执行该高风险步骤"""
        if plan_id not in self._confirmed:
            self._confirmed[plan_id] = set()
        self._confirmed[plan_id].add(step_id)

    def confirm_steps(self, plan_id: str, step_ids: list[int]) -> None:
        """批量确认某个计划的多个步骤"""
        if plan_id not in self._confirmed:
            self._confirmed[plan_id] = set()
        for sid in step_ids:
            self._confirmed[plan_id].add(sid)

    def reset_confirmations(self) -> None:
        """清空所有确认状态"""
        self._confirmed.clear()

    def execute(self, plan: Plan) -> ExecutionRecord:
        """
        执行计划。

        逐步执行 plan 中的每个步骤，遵循以下规则：
        1. 需要确认但未确认的步骤 → 标记为 blocked，停止执行
        2. 工具不存在 → 标记为 failed，停止执行
        3. 参数缺失（空字符串） → 标记为 failed，停止执行
        4. 工具调用异常 → 标记为 failed，停止执行
        5. 任一步骤 failed/blocked → 后续步骤全部跳过

        返回:
            ExecutionRecord 对象，包含完整的执行日志
        """
        separator("执行器")
        log("执行", f"开始执行计划 {plan.plan_id}，共 {len(plan.steps)} 步")

        started_at = datetime.now().isoformat()
        self._current_plan_id = plan.plan_id
        record = ExecutionRecord(
            plan_id=plan.plan_id,
            goal=plan.goal,
            started_at=started_at,
        )

        for step in plan.steps:
            step_record = self._execute_step(step)
            record.steps.append(step_record)

            # 如果步骤未成功，停止后续执行
            if step_record.status != "success":
                log("执行", f"步骤 {step.step_id} 状态为 {step_record.status}，停止后续步骤")
                break
            else:
                log("执行", f"步骤 {step.step_id} 执行成功")

        # 设置总体状态
        finished_at = datetime.now().isoformat()
        record.finished_at = finished_at

        if all(s.status == "success" for s in record.steps):
            record.final_status = "success"
        elif any(s.status == "failed" for s in record.steps):
            record.final_status = "failed"
        elif any(s.status == "blocked" for s in record.steps):
            record.final_status = "blocked"
        else:
            record.final_status = "partial"

        log("执行", f"执行结束，总体状态: {record.final_status}")

        # 保存到历史记录
        add_record(record)
        return record

    def _execute_step(self, step: PlanStep) -> StepRecord:
        """
        执行单个步骤。

        按顺序检查：确认状态 → 工具存在性 → 参数完整性 → 实际调用
        """
        step_record = StepRecord(
            step_id=step.step_id,
            description=step.description,
            tool_name=step.tool_name,
            tool_args=dict(step.tool_args),  # 复制一份，避免修改原计划
        )

        log("执行", f"步骤 {step.step_id}: {step.description} (工具: {step.tool_name})")

        # 1. 检查是否需要确认（按 plan_id 隔离，不跨计划泄漏）
        confirmed_set = self._confirmed.get(self._current_plan_id, set())
        if step.requires_confirmation and step.step_id not in confirmed_set:
            step.status = "blocked"
            step_record.status = "blocked"
            step_record.error = (
                f"步骤 {step.step_id} 风险等级为 {step.risk_level}，"
                f"需要用户确认后才能执行。"
                f"请使用 confirm_step({step.step_id}) 确认后重试。"
            )
            log("执行", f"步骤 {step.step_id} 被拦截（风险={step.risk_level}，未确认）")
            return step_record

        # 2. 检查工具是否存在
        tool_func = get_tool(step.tool_name)
        if tool_func is None:
            step.status = "failed"
            step_record.status = "failed"
            step_record.error = f"工具 '{step.tool_name}' 不存在于注册表中，无法执行。"
            log("执行", f"步骤 {step.step_id} 失败：工具 '{step.tool_name}' 不存在")
            return step_record

        # 3. 检查参数完整性（不允许空字符串或缺失）
        for key, value in step.tool_args.items():
            if value is None or (isinstance(value, str) and value.strip() == ""):
                step.status = "failed"
                step_record.status = "failed"
                step_record.error = (
                    f"工具 '{step.tool_name}' 的参数 '{key}' 缺失或为空，无法执行。"
                )
                log("执行", f"步骤 {step.step_id} 失败：参数 '{key}' 缺失或为空")
                return step_record

        # 4. 调用工具
        step.status = "running"
        log("执行", f"步骤 {step.step_id} 开始调用工具 {step.tool_name}({step.tool_args})")
        try:
            result = tool_func(**step.tool_args)
            step.status = "success"
            step.result = result
            step_record.status = "success"
            step_record.result = result
            result_str = str(result) if result else "(无返回值)"
            if len(result_str) > 100:
                result_str = result_str[:100] + "..."
            log("执行", f"步骤 {step.step_id} 成功，结果: {result_str}")
        except Exception as e:
            step.status = "failed"
            step_record.status = "failed"
            step_record.error = f"工具 '{step.tool_name}' 执行异常: {e}"
            log("执行", f"步骤 {step.step_id} 异常: {e}")

        return step_record
