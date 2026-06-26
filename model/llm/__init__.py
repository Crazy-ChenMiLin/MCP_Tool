"""
LLM 适配层
==========
提供大模型调用能力，供 plan_agent 使用。

- config.py  — 读取 config.txt 配置
- client.py  — 调用 LLM API，返回步骤列表
- prompts.py — 构建系统提示词（工具清单 + 输出格式）
"""
from model.llm.config import LLM_ENABLE, LLM_MODEL, LLM_BASE_URL
from model.llm.client import call_llm
from model.llm.prompts import build_tool_list, build_system_prompt

__all__ = [
    "LLM_ENABLE", "LLM_MODEL", "LLM_BASE_URL",
    "call_llm",
    "build_tool_list", "build_system_prompt",
]
