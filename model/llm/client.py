"""
LLM 客户端
===========
调用大模型 API，传入用户目标 + 系统提示词，返回 JSON 步骤列表。
不导入 plan_agent（避免循环依赖），系统提示词由调用方传入。

API 兼容 OpenAI 格式：
    POST {base_url}/chat/completions
    Header: Authorization: Bearer {api_key}
    Body: {"model": ..., "messages": [...], "temperature": ...}
"""
import json
import urllib.request

from model.llm.config import (
    LLM_ENABLE, LLM_MODEL, LLM_BASE_URL, LLM_API_KEY,
    LLM_TIMEOUT, LLM_TEMPERATURE, LLM_MAX_TOKENS,
)


def call_llm(goal: str, system_prompt: str) -> list[dict]:
    """
    调用大模型生成执行计划。

    参数:
        goal: 用户目标
        system_prompt: 系统提示词（含工具清单和输出格式要求）

    返回:
        步骤列表，每个元素是 {"tool": str, "args": dict}
        LLM 未启用或调用失败时返回空列表 []
    """
    from model.agent.debug import log

    if not LLM_ENABLE or not LLM_API_KEY:
        log("AI", "LLM 未启用或 API Key 为空，跳过 AI 调用")
        return []

    try:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": goal},
        ]

        payload = {
            "model": LLM_MODEL,
            "messages": messages,
            "temperature": LLM_TEMPERATURE,
            "max_tokens": LLM_MAX_TOKENS,
        }

        url = f"{LLM_BASE_URL.rstrip('/')}/chat/completions"
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")

        log("AI", f"正在调用大模型: {LLM_MODEL}")
        log("AI", f"API 地址: {url}")
        log("AI", f"用户目标: {goal}")
        log("AI", f"系统提示词长度: {len(system_prompt)} 字符")
        log("AI", "等待大模型回复...")

        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {LLM_API_KEY}",
            },
        )

        with urllib.request.urlopen(req, timeout=LLM_TIMEOUT) as resp:
            result = json.loads(resp.read().decode("utf-8"))

        # 安全获取 content（有些 API 返回 null）
        content = result["choices"][0]["message"]["content"]
        if content is None:
            log("AI", "API 返回 content=null（模型可能无法处理该请求）")
            return []
        content = content.strip()

        log("AI", f"收到回复，内容长度: {len(content)} 字符")
        log("AI", f"原始回复: {content[:200]}{'...' if len(content) > 200 else ''}")

        steps = _parse_llm_response(content)
        log("AI", f"解析完成，提取到 {len(steps)} 个步骤")
        for i, s in enumerate(steps):
            log("AI", f"  步骤 {i+1}: 工具={s['tool']}, 参数={s['args']}")

        return steps

    except Exception as e:
        log("AI", f"调用失败: {e}，将回退到规则匹配")
        return []


def _parse_llm_response(content: str) -> list[dict]:
    """
    解析大模型返回内容，提取 JSON 步骤列表。
    处理纯 JSON、代码块包裹、前后多余文字等情况。
    """
    if not content:
        return []

    # 去掉 markdown 代码块标记
    if "```" in content:
        lines = content.split("\n")
        json_lines = []
        in_block = False
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("```"):
                in_block = not in_block
                continue
            if in_block:
                json_lines.append(line)
        content = "\n".join(json_lines).strip()

    # 找 JSON 数组的开头和结尾
    start = content.find("[")
    end = content.rfind("]")
    if start == -1 or end == -1:
        return []

    json_str = content[start:end + 1]
    try:
        steps = json.loads(json_str)
        if not isinstance(steps, list):
            return []
        # 验证并标准化每个步骤
        valid_steps = []
        for step in steps:
            if not isinstance(step, dict):
                continue
            tool = step.get("tool") or step.get("tool_name") or ""
            args = step.get("args") or step.get("tool_args") or {}
            if not tool or not isinstance(tool, str):
                continue
            if not isinstance(args, dict):
                args = {}
            # 从步骤中提取 description（可选）
            desc = step.get("description", "")
            valid_steps.append({"tool": tool, "args": args, "description": desc})
        return valid_steps
    except (json.JSONDecodeError, KeyError, TypeError):
        return []
