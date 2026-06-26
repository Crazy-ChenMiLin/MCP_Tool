"""
命令执行模块
=============
在 MCP_Test 工作目录下安全地执行系统命令。

安全机制（三道关卡）：
1. 黑名单检查 — 危险命令（rm/del/format等）直接拒绝
2. 白名单检查 — 常用命令（python/pip/git等）直接放行
3. 灰区命令 — 不在黑白名单中的命令，返回 "confirm" 状态，由 Agent 执行器拦截等用户确认

支持 Shell 特性（管道、重定向、组合命令），通过拆分子命令逐个检查实现。
"""
from __future__ import annotations

import subprocess

from config.settings import (
    ALLOW_ROOT,
    COMMAND_WHITELIST,
    COMMAND_BLACKLIST,
    COMMAND_TIMEOUT,
    COMMAND_MAX_OUTPUT,
)

# Shell 操作符，用于拆分组合命令（按优先级排列）
_SHELL_OPERATORS = ["&&", "||", "|", ";", "&"]


def _split_subcommands(command: str) -> list[str]:
    """
    将组合命令按 shell 操作符拆分为子命令列表。
    简化实现：按操作符字符串分割，不处理引号内的操作符。
    """
    result = [command]
    for op in _SHELL_OPERATORS:
        new_result = []
        for cmd in result:
            parts = cmd.split(op)
            new_result.extend(parts)
        result = new_result
    return [c.strip() for c in result if c.strip()]


def _extract_command_name(subcommand: str) -> str:
    """
    从子命令中提取命令名（第一个 token）。
    处理重定向符号开头的命令，去掉 .exe 后缀。
    """
    # 去掉开头的重定向符号
    cmd = subcommand.lstrip("><")
    tokens = cmd.split()
    if not tokens:
        return ""
    # 取第一个 token 的基础名（去掉 .exe 后缀，转小写）
    name = tokens[0].lower()
    if name.endswith(".exe"):
        name = name[:-4]
    return name


def _check_command(command: str) -> tuple[str, str]:
    """
    检查命令安全性。
    
    返回: (status, message)
      status = "allowed"  → 白名单，可直接执行
      status = "blocked"  → 黑名单，拒绝执行
      status = "confirm"  → 灰区，需要用户确认
    """
    subcommands = _split_subcommands(command)
    has_grey = False

    for sub in subcommands:
        name = _extract_command_name(sub)
        if not name:
            continue
        # 关卡1：黑名单
        if name in COMMAND_BLACKLIST:
            return "blocked", f"命令 '{name}' 在黑名单中，禁止执行"
        # 关卡2：白名单
        if name not in COMMAND_WHITELIST:
            has_grey = True

    # 关卡3：灰区
    if has_grey:
        return "confirm", "命令不在白名单中，需要确认后执行"
    return "allowed", "命令在白名单中，允许执行"


def run_command(command: str, timeout: int | None = None) -> str:
    """
    在 MCP_Test 工作目录下执行系统命令。
    
    安全流程：
    1. 黑名单命令 → 直接拒绝
    2. 白名单命令 → 直接执行
    3. 灰区命令 → 也执行（MCP 工具层不拦截，由 Agent 执行器的风险分级拦截）
       如果直接通过 MCP 调用（非 Agent），灰区命令也会执行
    
    参数：
        command: 要执行的命令字符串（支持管道、重定向等 Shell 特性）
        timeout: 超时秒数，None 时使用默认值 COMMAND_TIMEOUT
    
    返回：
        格式化结果字符串，包含退出码、stdout、stderr
    """
    # 安全检查
    status, msg = _check_command(command)
    if status == "blocked":
        return f"[拒绝] {msg}"

    # 超时处理
    actual_timeout = timeout if timeout else COMMAND_TIMEOUT

    # 执行命令（shell=True，工作目录限制在 ALLOW_ROOT）
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=ALLOW_ROOT,
            stdin=subprocess.DEVNULL,   # 阻断子进程读取 MCP 服务的 stdin，避免 STDIO 协议冲突
            capture_output=True,
            text=True,
            timeout=actual_timeout,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return f"[超时] 命令在 {actual_timeout} 秒内未完成"
    except Exception as e:
        return f"[错误] 执行失败: {e}"

    # 构建输出
    stdout = result.stdout or ""
    stderr = result.stderr or ""

    # 输出截断
    if len(stdout) > COMMAND_MAX_OUTPUT:
        stdout = stdout[:COMMAND_MAX_OUTPUT] + f"\n... [输出已截断，共 {len(stdout)} 字符]"
    if len(stderr) > COMMAND_MAX_OUTPUT:
        stderr = stderr[:COMMAND_MAX_OUTPUT] + f"\n... [错误输出已截断，共 {len(stderr)} 字符]"

    return (
        f"退出码: {result.returncode}\n"
        f"--- stdout ---\n{stdout}\n"
        f"--- stderr ---\n{stderr}"
    )


def run_command_check(command: str) -> tuple[str, str]:
    """
    仅检查命令安全性，不执行（供 Agent 执行器调用）。
    
    返回: (status, message)
      status = "allowed"  → 白名单，可直接执行
      status = "blocked"  → 黑名单，拒绝执行
      status = "confirm"  → 灰区，需要用户确认
    """
    return _check_command(command)
