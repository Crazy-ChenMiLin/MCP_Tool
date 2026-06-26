# Agent 编排层完整实施报告

实施日期: 2026-06-26
项目: MCP_V1_Python
阶段: 第一阶段 — 轻量版「计划 Agent + 实施 Agent」编排层
实施人: 实施 AI

---

## 一、任务概述

### 1.1 任务来源

根据三份规范文档实施：

- `docs/agent协作协议.md` — 定义用户、规划/审查 AI、实施 AI 三方协作边界
- `docs/agent改造任务书.md` — 定义第一阶段具体交付要求和禁止事项
- `docs/agent实施审查清单.md` — 定义验收检查项和通过标准

### 1.2 核心目标

在不动现有 36 个 MCP 工具的前提下，新增一个轻量编排层，实现"双角色"工作方式：

1. **计划 Agent**：把用户目标拆成可执行步骤（只规划，不执行）
2. **实施 Agent**：按计划调用现有工具，高风险步骤必须人工确认后才执行

第一阶段的重点不是让 AI 变聪明，而是让流程可控：能生成计划、能区分风险等级、高风险动作不自动执行、每步有记录、出错能停下来。

### 1.3 设计原则

遵循任务书"先稳、可懂、可审查"原则：

- 新增独立模块，和原有 `model/view` 结构平行，互不侵入
- 用 `dataclass` 定义数据结构，不用复杂继承体系
- 用关键词匹配做计划生成，不接入大模型（第一阶段允许规则方案）
- 用查表法做风险分级，一目了然
- 用注册表模式做工具查找，扩展方便

---

## 二、架构设计

### 2.1 目录结构

```
MCP_V1_Python/
├── model/
│   ├── agent/                    ← 新增：编排层核心逻辑
│   │   ├── __init__.py           ← 统一 re-export，外部只 import 这里
│   │   ├── plan.py               ← Plan / PlanStep 数据结构
│   │   ├── plan_agent.py         ← 计划 Agent：关键词匹配 → 生成计划
│   │   ├── executor.py           ← 实施 Agent：逐步执行 + 4 道关卡拦截
│   │   ├── risk.py               ← 风险分级：HIGH/MEDIUM/LOW 三级查表
│   │   ├── audit.py              ← 执行记录：StepRecord / ExecutionRecord
│   │   └── registry.py           ← 工具注册表：函数名 → 函数对象
│   ├── file/                     ← 原有，未改动
│   ├── calc/                     ← 原有，未改动
│   ├── screen/                   ← 原有，未改动
│   ├── input/                    ← 原有，未改动
│   └── process/                  ← 原有，未改动
├── view/
│   ├── agent/                    ← 新增：Agent MCP 工具注册
│   │   ├── __init__.py
│   │   └── tools.py              ← 3 个新 MCP 工具
│   ├── file/                     ← 原有，未改动
│   ├── calc/                     ← 原有，未改动
│   ├── screen/                   ← 原有，未改动
│   ├── input/                    ← 原有，未改动
│   └── process/                  ← 原有，未改动
├── tests/
│   ├── test_agent.py             ← 新增：Agent 专项测试（98 项）
│   └── self_check.py             ← 修改：工具计数 36→39
├── main.py                       ← 修改：新增 1 行 import
└── docs/                         ← 原有规范文档，未改动
```

### 2.2 模块依赖关系

```
用户目标
  │
  ▼
view/agent/tools.py          ← MCP 工具入口
  │  agent_make_plan(goal)
  │  agent_execute_plan(confirmed_steps)
  │  agent_review_last_run()
  │
  ├──▶ model/agent/plan_agent.py    ← 计划 Agent
  │      │  make_plan(goal) → Plan
  │      │
  │      ├──▶ model/agent/risk.py       ← 风险查表
  │      │      assess_risk(tool_name) → (level, confirm)
  │      │
  │      └──▶ model/agent/plan.py       ← 数据结构
  │             Plan / PlanStep
  │
  ├──▶ model/agent/executor.py     ← 实施 Agent
  │      │  execute(plan) → ExecutionRecord
  │      │  confirm_step(plan_id, step_id)
  │      │
  │      ├──▶ model/agent/registry.py   ← 工具查找
  │      │      get_tool(name) → 函数对象
  │      │
  │      └──▶ model/agent/audit.py      ← 执行记录
  │             ExecutionRecord / StepRecord
  │             add_record() / get_last_record()
  │
  └──▶ model/agent/audit.py        ← 查看记录
         format_record(record) → 可读文本
```

### 2.3 数据流

完整调用链路：

```
1. 用户调用 agent_make_plan("删除 D:/test.txt")
2. plan_agent.make_plan() 匹配关键词"删除" → delete_path
3. risk.assess_risk("delete_path") → ("high", True)
4. _extract_paths() 从目标提取 "D:/test.txt"
5. 生成 Plan(goal="删除 D:/test.txt", steps=[PlanStep(...)])
6. plan 缓存到 _last_plan

7. 用户调用 agent_execute_plan(confirmed_steps="1")
8. executor.confirm_steps(plan_id, [1]) → 标记步骤1已确认
9. executor.execute(plan) → 逐步执行
10. _execute_step() 过4道关卡 → 调用 delete_path(abs_path="D:/test.txt")
11. 结果写入 ExecutionRecord → add_record() 存入内存历史
12. format_record() → 返回可读文本

13. 用户调用 agent_review_last_run() → 查看最近记录
```

---

## 三、模块详解

### 3.1 risk.py — 风险分级模块

**职责**：根据工具名查表返回风险等级和是否需要确认。

**核心设计**：三个 `frozenset` 显式列出所有工具，不在任何集合里的工具默认 `high`。

```python
HIGH_RISK_TOOLS = frozenset({
    "delete_path", "move_path", "copy_path",
    "mouse_move", "mouse_click", "mouse_scroll",
    "keyboard_type", "keyboard_press",
    "kill_process", "launch_app", "open_url", "open_file",
})

MEDIUM_RISK_TOOLS = frozenset({
    "write_text", "append_text", "make_dir",
    "replace_text", "replace_lines", "insert_lines",
    "delete_lines", "replace_regex",
})

LOW_RISK_TOOLS = frozenset({
    "read_text", "list_dir", "get_info", "get_tree", "get_stats",
    "search_by_name", "search_by_content", "search_by_regex",
    "add", "multiply",
    "take_screenshot", "get_active_window_info", "get_mouse_position",
    "ocr_screen_region", "ocr_with_location", "list_processes",
})
```

**查表函数**：

```python
def assess_risk(tool_name: str) -> tuple[str, bool]:
    if tool_name in HIGH_RISK_TOOLS:
        return "high", True
    elif tool_name in MEDIUM_RISK_TOOLS:
        return "medium", True
    elif tool_name in LOW_RISK_TOOLS:
        return "low", False
    else:
        return "high", True   # 未知工具默认高风险
```

**风险分级对照表**：

| 风险等级 | 工具（共 36 个） | 是否确认 | 覆盖板块 |
|----------|-----------------|---------|---------|
| HIGH (12个) | delete_path, move_path, copy_path, mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_press, kill_process, launch_app, open_url, open_file | 是 | 删除/移动/复制、鼠标、键盘、进程、URL |
| MEDIUM (8个) | write_text, append_text, make_dir, replace_text, replace_lines, insert_lines, delete_lines, replace_regex | 是 | 写文件、编辑文件、创建目录 |
| LOW (16个) | read_text, list_dir, get_info, get_tree, get_stats, search_by_name, search_by_content, search_by_regex, add, multiply, take_screenshot, get_active_window_info, get_mouse_position, ocr_screen_region, ocr_with_location, list_processes | 否 | 读取、查询、计算、截图、OCR |
| 未知工具 | 不在任何集合中 | 是 | 默认兜底 |

**设计要点**：为什么用三个显式集合而不是 `if-elif-else` 链？因为如果只列 HIGH 和 MEDIUM，把 else 当 LOW，那未知工具就会被错误地判定为低风险。显式列出 LOW 集合后，else 分支就是真正的"未知 → high"兜底，安全。

### 3.2 plan.py — 计划数据结构

**职责**：定义 `PlanStep` 和 `Plan` 两个 dataclass，被计划 Agent 和实施 Agent 共同使用。

**PlanStep 字段**（完全对照任务书 3.1 节要求）：

| 字段 | 类型 | 含义 |
|------|------|------|
| `step_id` | int | 步骤编号，从 1 开始 |
| `description` | str | 这一步做什么（人话描述） |
| `tool_name` | str | 调用哪个 model 层函数（必须真实存在） |
| `tool_args` | dict[str, Any] | 工具参数 |
| `risk_level` | str | 风险等级：low / medium / high |
| `requires_confirmation` | bool | 是否需要用户确认 |
| `status` | str | pending / running / success / failed / blocked |
| `result` | Any | 工具返回结果 |
| `error` | str | 错误信息 |

**Plan 字段**：

| 字段 | 类型 | 含义 |
|------|------|------|
| `goal` | str | 用户原始目标 |
| `steps` | list[PlanStep] | 步骤列表 |
| `plan_id` | str | 唯一标识，格式 `plan_YYYYMMDDHHMMSSffffff`，用于绑定确认状态 |
| `created_at` | str | 创建时间（ISO 格式） |

**plan_id 的作用**：每份计划自动生成唯一 ID，执行器用它隔离不同计划的确认状态。计划 A 确认了步骤 1，不会让计划 B 的步骤 1 也被确认。

Plan 还提供三个辅助方法：`to_dict()`（序列化）、`get_step(step_id)`（按编号取步骤）、`all_success()`（判断是否全部成功）。

### 3.3 plan_agent.py — 计划 Agent

**职责**：接收用户目标文本，通过关键词匹配识别意图，生成包含步骤、工具、参数、风险等级的计划。只生成计划，不执行任何工具。

**匹配规则表**：`_TOOL_RULES` 是一个列表，每条规则定义关键词、对应工具名、描述、参数模式。覆盖全部 36 个工具，按板块分组：

| 板块 | 规则数 | 代表性关键词 |
|------|--------|------------|
| 文件操作 | 14 | "列出"、"读取"、"写入"、"删除"、"移动"、"复制" |
| 文本编辑 | 5 | "替换文本"、"替换行"、"插入行"、"删除行"、"正则替换" |
| 计算 | 2 | "加法"、"乘法" |
| 视觉 | 5 | "截图"、"窗口信息"、"鼠标位置"、"文字识别" |
| 输入 | 5 | "点击"、"移动鼠标"、"滚轮"、"键盘输入"、"快捷键" |
| 进程 | 5 | "启动程序"、"进程列表"、"关闭程序"、"打开网址"、"系统打开" |

**匹配逻辑**：遍历规则表，对每条规则检查是否有关键词出现在用户目标中（中英文不区分大小写）。匹配到就生成一个 PlanStep，继续扫描后续规则（一个目标可能匹配多个工具）。

**参数提取**：三种模式：

1. **路径提取** `_extract_paths()`：用正则从文本中提取引号内路径和 Windows 盘符路径（如 `D:/test.txt`）
2. **URL 提取** `_extract_urls()`：用正则提取 `http://` 和 `https://` 开头的 URL，支持引号内和裸 URL 两种形式
3. **参数分发** `_extract_params()`：根据规则定义的参数模式，调用路径或 URL 提取器，填充参数字典

**无法匹配时**：生成一个 `tool_name="unknown"`、`risk_level="high"`、`requires_confirmation=True` 的占位步骤，提示需要人工处理。

**示例**：

| 用户输入 | 匹配工具 | 风险 | 需要确认 | 提取的参数 |
|---------|---------|------|---------|-----------|
| "列出项目目录" | list_dir | low | 否 | `{"abs_dir": ""}` |
| "删除 D:/test.txt" | delete_path | high | 是 | `{"abs_path": "D:/test.txt"}` |
| "点击屏幕上的确定按钮" | mouse_click | high | 是 | `{}`（无参数） |
| "打开网址 https://example.com" | open_url | high | 是 | `{"url": "https://example.com"}` |
| "做一些不相关的事情12345" | unknown | high | 是 | `{}` |

### 3.4 executor.py — 实施 Agent

**职责**：拿到 Plan 对象后，按顺序逐步执行，每一步过 4 道关卡，任何一关不过就停止。

**4 道关卡**（执行顺序）：

| 关卡 | 检查内容 | 不通过时 | 状态 |
|------|---------|---------|------|
| 1. 确认关卡 | `requires_confirmation=True` 且 `step_id` 不在已确认集合中 | 返回 blocked | blocked |
| 2. 工具关卡 | `get_tool(tool_name)` 返回 None | 返回 failed | failed |
| 3. 参数关卡 | 任一参数值为 None 或空字符串 | 返回 failed | failed |
| 4. 执行关卡 | 调用 `tool_func(**tool_args)` 抛异常 | 返回 failed | failed |

**停止规则**：任一步骤状态不是 `success`（即 blocked 或 failed），立即 break，后续步骤全部跳过。

**确认状态隔离**：

```python
class AgentExecutor:
    def __init__(self) -> None:
        # plan_id → {step_id, ...}
        self._confirmed: dict[str, set[int]] = {}
        self._current_plan_id: str = ""

    def confirm_step(self, plan_id: str, step_id: int) -> None:
        if plan_id not in self._confirmed:
            self._confirmed[plan_id] = set()
        self._confirmed[plan_id].add(step_id)
```

每份计划的确认状态独立维护。计划 A 确认了步骤 1，不会影响计划 B。

**总体状态判定**：

| 条件 | final_status |
|------|-------------|
| 所有步骤都 success | `success` |
| 有任一步骤 failed | `failed` |
| 有任一步骤 blocked（但无 failed） | `blocked` |
| 其他 | `partial` |

### 3.5 audit.py — 执行记录模块

**职责**：记录每次计划执行的完整审计日志，能回答三个问题：它准备做什么？它实际做了什么？如果失败，失败在哪一步？

**数据结构**：

`StepRecord`（单步记录）：

| 字段 | 含义 |
|------|------|
| step_id | 步骤编号 |
| description | 步骤描述 |
| tool_name | 调用的工具名 |
| tool_args | 调用参数 |
| result | 工具返回结果 |
| error | 错误信息 |
| status | 步骤状态 |

`ExecutionRecord`（完整记录）：

| 字段 | 含义 |
|------|------|
| plan_id | 计划唯一标识 |
| goal | 本次目标 |
| started_at | 开始时间 |
| finished_at | 结束时间 |
| steps | 每一步记录列表 |
| final_status | 总体状态 |

**存储方式**：内存列表 `_execution_history`，第一阶段最小可用版。重启后记录丢失，如需持久化下一阶段可写入 JSON 文件。

**format_record()**：把 ExecutionRecord 格式化成可读文本，包含目标、状态、时间、每步的工具/参数/状态/结果/错误，超过 100 字符的结果自动截断。

### 3.6 registry.py — 工具注册表

**职责**：把 model 层所有业务函数按名称注册到字典，供实施 Agent 按 `tool_name` 查找并调用。

**注册内容**：36 个原有 model 层函数，按板块分组导入：

| 板块 | 函数数 | 代表函数 |
|------|--------|---------|
| 文件 | 19 | read_text, write_text, delete_path, list_dir, ... |
| 计算 | 2 | add, multiply |
| 视觉 | 5 | take_screenshot, ocr_screen_region, ... |
| 输入 | 5 | mouse_move, mouse_click, keyboard_type, ... |
| 进程 | 5 | launch_app, kill_process, open_url, ... |

**对外接口**：

| 函数 | 作用 |
|------|------|
| `get_tool(name)` | 按名取函数，不存在返回 None |
| `get_all_tool_names()` | 获取所有已注册工具名列表 |
| `get_tool_count()` | 获取已注册工具数量 |
| `register_tool(name, func)` | 注册新工具（view/agent/tools.py 用它注册 3 个 agent 工具） |

view/agent/tools.py 在模块加载时调用 `register_tool()` 把 3 个 agent 工具也注册进去，注册表总数变为 39。

### 3.7 view/agent/tools.py — MCP 工具注册

**职责**：用 `@mcp.tool()` 装饰器注册 3 个新 MCP 工具，作为编排层的对外接口。

**全局状态**：

```python
_executor = AgentExecutor()   # 全局执行器实例
_last_plan = None             # 最近生成的计划（内存缓存）
```

**3 个 MCP 工具**：

| 工具名 | 参数 | 功能 |
|--------|------|------|
| `agent_make_plan` | `goal: str` | 调用 `make_plan(goal)` 生成计划，缓存到 `_last_plan`，返回计划详情文本 |
| `agent_execute_plan` | `confirmed_steps: str = ""` | 解析确认步骤编号（逗号分隔），调 `confirm_steps(plan_id, step_ids)`，再调 `execute(plan)`，返回执行记录文本 |
| `agent_review_last_run` | 无 | 调用 `get_last_record()` 获取最近记录，返回格式化文本 |

**典型使用流程**：

```
步骤1: agent_make_plan("删除 D:/test.txt")
       → 返回计划详情，显示步骤1需要确认

步骤2: agent_execute_plan("1")           ← 确认步骤1
       → 执行删除，返回执行记录

步骤3: agent_review_last_run()            ← 回看记录
       → 返回最近一次执行详情
```

### 3.8 __init__.py — 统一导出

`model/agent/__init__.py` 统一 re-export 所有公开接口，外部只需 `from model.agent import ...`：

```python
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
```

---

## 四、修改文件清单

### 4.1 新增文件（11 个）

| 文件路径 | 行数 | 说明 |
|---------|------|------|
| model/agent/\_\_init\_\_.py | 32 | 统一 re-export |
| model/agent/risk.py | 58 | 风险分级：三级查表 + 未知兜底 |
| model/agent/plan.py | 53 | Plan / PlanStep 数据结构 |
| model/agent/plan_agent.py | 373 | 计划 Agent：关键词匹配 + 参数提取 |
| model/agent/executor.py | 167 | 实施 Agent：4 道关卡 + plan_id 隔离 |
| model/agent/audit.py | 79 | 执行记录：StepRecord / ExecutionRecord |
| model/agent/registry.py | 108 | 工具注册表：36 个函数 |
| view/agent/\_\_init\_\_.py | 3 | 视图层包初始化 |
| view/agent/tools.py | 92 | 3 个 MCP 工具注册 |
| tests/test_agent.py | 599 | Agent 专项测试（98 项） |
| report/agent实施报告.md | — | 本报告 |

### 4.2 修改文件（2 个）

| 文件路径 | 改动量 | 说明 |
|---------|--------|------|
| main.py | +1 行 | 新增 `import view.agent.tools`，让 MCP 服务加载 agent 工具 |
| tests/self_check.py | 小改 | 工具计数预期从 36 调整为 39，expected 列表新增 3 个 agent 工具名 |

### 4.3 未改动文件

原有 36 个 MCP 工具的实现代码（model/file、model/calc、model/screen、model/input、model/process）和注册代码（view/file、view/calc、view/screen、view/input、view/process）零改动，零签名变更。

---

## 五、返工修复记录

第一轮实施后，GPT 审查发现 4 个问题。以下是每个问题的详细修复记录。

### 5.1 Bug 1：未知工具风险判定错误

**问题描述**：`assess_risk()` 原实现只有 HIGH_RISK_TOOLS 和 MEDIUM_RISK_TOOLS 两个集合，else 分支返回 `("low", False)`。这导致所有低风险工具和未知工具都落入 else，未知工具被错误判定为低风险、不需要确认。

**错误代码**（修复前）：

```python
def assess_risk(tool_name: str) -> tuple[str, bool]:
    if tool_name in HIGH_RISK_TOOLS:
        return "high", True
    elif tool_name in MEDIUM_RISK_TOOLS:
        return "medium", True
    else:
        return "low", False   # ← BUG：未知工具也走到这里
```

**修复方案**：新增 `LOW_RISK_TOOLS` frozenset，显式列出所有低风险工具。else 分支改为返回 `("high", True)`，确保未知工具默认高风险。

**修复后代码**：

```python
LOW_RISK_TOOLS = frozenset({
    "read_text", "list_dir", "get_info", "get_tree", "get_stats",
    "search_by_name", "search_by_content", "search_by_regex",
    "add", "multiply",
    "take_screenshot", "get_active_window_info", "get_mouse_position",
    "ocr_screen_region", "ocr_with_location", "list_processes",
})

def assess_risk(tool_name: str) -> tuple[str, bool]:
    if tool_name in HIGH_RISK_TOOLS:
        return "high", True
    elif tool_name in MEDIUM_RISK_TOOLS:
        return "medium", True
    elif tool_name in LOW_RISK_TOOLS:
        return "low", False
    else:
        return "high", True   # ← 未知工具默认高风险
```

**为什么第一次修复失败**：第一次只把 else 改成 `("high", True)`，但没加 LOW_RISK_TOOLS 集合。结果 `read_text` 等低风险工具也落入 else 变成了高风险，测试大面积失败。第二次修复加上了显式的 LOW 集合才正确。

**对应测试**：`test_risk_classification` 中的"未知工具默认高风险"断言验证 `assess_risk("nonexistent_tool_xyz")` 返回 `("high", True)`。

### 5.2 Bug 2：确认状态跨计划泄漏

**问题描述**：执行器原实现用扁平的 `set[int]` 存储已确认的 step_id。确认计划 A 的步骤 1 后，新建计划 B 也有步骤 1，步骤 1 在集合里，计划 B 的高风险步骤被放行——用户从未确认过计划 B。

**错误代码**（修复前）：

```python
class AgentExecutor:
    def __init__(self) -> None:
        self._confirmed: set[int] = set()   # ← BUG：不区分计划

    def confirm_step(self, step_id: int) -> None:
        self._confirmed.add(step_id)

    def _execute_step(self, step):
        if step.requires_confirmation and step.step_id not in self._confirmed:
            # blocked
```

**修复方案**：

1. 给 `Plan` 加 `plan_id` 字段（自动生成唯一 ID）
2. 执行器的确认存储从 `set[int]` 改为 `dict[str, set[int]]`（plan_id → step_ids）
3. `confirm_step` 和 `confirm_steps` 方法增加 `plan_id` 参数
4. `_execute_step` 按 `self._current_plan_id` 查询确认集合

**修复后代码**：

```python
# plan.py
@dataclass
class Plan:
    goal: str
    steps: list[PlanStep] = field(default_factory=list)
    plan_id: str = field(default_factory=lambda: f"plan_{datetime.now().strftime('%Y%m%d%H%M%S%f')}")

# executor.py
class AgentExecutor:
    def __init__(self) -> None:
        self._confirmed: dict[str, set[int]] = {}
        self._current_plan_id: str = ""

    def confirm_step(self, plan_id: str, step_id: int) -> None:
        if plan_id not in self._confirmed:
            self._confirmed[plan_id] = set()
        self._confirmed[plan_id].add(step_id)

    def _execute_step(self, step):
        confirmed_set = self._confirmed.get(self._current_plan_id, set())
        if step.requires_confirmation and step.step_id not in confirmed_set:
            # blocked
```

**对应测试**：`test_executor_cross_plan_isolation` — 确认计划 1 并执行成功 → 生成计划 2 不确认直接执行 → 验证计划 2 被 blocked → 确认计划 2 后执行成功。7 个断言完整覆盖。

### 5.3 Bug 3：open_url 参数提取失败

**问题描述**：用户输入"打开网址 https://example.com"，`_extract_params()` 只调用 `_extract_paths()` 提取路径。URL 不是 Windows 路径格式，提取结果为空列表，参数 `url` 被设为空字符串，执行器因参数缺失而 failed。

**修复方案**：

1. 新增 `_extract_urls()` 函数，用正则提取 `http://` 和 `https://` 开头的 URL
2. 在 `_extract_params()` 中，当参数名为 `"url"` 时走 URL 提取路径

**修复后代码**：

```python
def _extract_urls(text: str) -> list[str]:
    import re
    urls: list[str] = []
    for m in re.finditer(r'"(https?://[^"]+)"', text):   # 引号内 URL
        urls.append(m.group(1))
    for m in re.finditer(r'(https?://[^\s"]+)', text):     # 裸 URL
        urls.append(m.group(1))
    return urls

def _extract_params(goal: str, rule: dict) -> dict:
    # ...
    if param_name == "url":
        urls = _extract_urls(goal)
        if urls:
            return {"url": urls[0]}
        return {"url": ""}
    # ...
```

**对应测试**：`test_plan_agent_open_url` — 输入"打开网址 https://example.com"，验证匹配到 `open_url` 工具、URL 参数正确提取为 `"https://example.com"`、风险为 high、需要确认。6 个断言。

### 5.4 Bug 4：测试断言错误和覆盖不足

**问题描述**：原有测试中未知工具的断言写反了（断言 low/False 而非 high/True），`confirm_step` 调用没有传 plan_id，缺少跨计划隔离测试和 URL 提取测试。

**修复内容**：

| 修复项 | 修改前 | 修改后 |
|--------|--------|--------|
| 未知工具断言 | `level == "low" and confirm is False` | `level == "high" and confirm is True` |
| confirm_step 调用 | `executor.confirm_step(1)` | `executor.confirm_step(plan.plan_id, 1)` |
| 跨计划隔离测试 | 不存在 | 新增 `test_executor_cross_plan_isolation`（7 断言） |
| URL 提取测试 | 不存在 | 新增 `test_plan_agent_open_url`（6 断言） |
| main() 调用 | 缺少新测试函数 | 新增两个测试函数到 main() 调用链 |

**测试数量变化**：85 项 → 98 项（新增 13 项断言）。

---

## 六、测试结果

### 6.1 Agent 专项测试（tests/test_agent.py）

运行命令：`C:/Python314/python.exe tests/test_agent.py`

结果：**98 通过 / 0 失败 / 98 总计**

测试覆盖明细：

| 测试函数 | 断言数 | 验证内容 | 结果 |
|---------|--------|---------|------|
| test_risk_classification | 21 | HIGH(8)+MEDIUM(4)+LOW(8)+未知(1) | 全 PASS |
| test_plan_agent_low_risk | 4 | "列出项目目录"→list_dir, low, 无需确认 | 全 PASS |
| test_plan_agent_high_risk_delete | 5 | "删除 D:/..."→delete_path, high, 需确认, 路径提取 | 全 PASS |
| test_plan_agent_high_risk_click | 4 | "点击..."→mouse_click, high, 需确认 | 全 PASS |
| test_plan_agent_unknown | 3 | 无法匹配→unknown, high, 需确认 | 全 PASS |
| test_plan_agent_open_url | 6 | "打开网址 https://..."→open_url, URL提取, high | 全 PASS |
| test_executor_block_high_risk | 3 | 未确认→blocked, 错误提示含"确认" | 全 PASS |
| test_executor_with_confirmation | 3 | 确认后→success, 文件确实被删除 | 全 PASS |
| test_executor_nonexistent_tool | 4 | 工具不存在→failed, 后续步骤未执行 | 全 PASS |
| test_executor_missing_params | 3 | 参数为空→failed, 错误提示含"缺失" | 全 PASS |
| test_executor_stop_on_failure | 3 | 步骤1失败→步骤2未执行 | 全 PASS |
| test_executor_low_risk_auto_execute | 3 | 低风险→自动执行→success, 有结果 | 全 PASS |
| test_executor_cross_plan_isolation | 7 | 计划1确认执行→计划2未确认blocked→计划2确认执行 | 全 PASS |
| test_audit_record | 12 | 记录字段完整性+get_last_record+format_record | 全 PASS |
| test_registry | 12 | 36个工具注册+10个关键工具+不存在返回None | 全 PASS |
| test_mcp_agent_tools | 5 | MCP总数=39+3个agent工具+原有36个仍在 | 全 PASS |

### 6.2 原始自检（tests/self_check.py）

运行命令：`C:/Python314/python.exe tests/self_check.py`

结果：**52 通过 / 0 失败 / 52 总计**

原有 10 大板块全部通过：文件 IO、文件管理、查询统计、搜索、编辑、计算、视觉、输入安全、进程管理、MCP 工具注册验证（36→39）。

### 6.3 测试总计

| 测试套件 | 通过 | 失败 | 总计 |
|---------|------|------|------|
| test_agent.py | 98 | 0 | 98 |
| self_check.py | 52 | 0 | 52 |
| **合计** | **150** | **0** | **150** |

---

## 七、审查清单逐项对照

### 7.1 范围审查（审查清单第 1 节）

| 检查项 | 结果 |
|--------|------|
| 只做了轻量版编排层 | 通过 |
| 没有接入 LangGraph | 通过 |
| 没有重构整个项目结构 | 通过 |
| 没有删除现有 MCP 工具 | 通过 |
| 没有修改已有 MCP 工具签名 | 通过 |
| 没有把多个工具合并成一个大工具 | 通过 |
| 没有引入数据库、消息队列、Web 服务 | 通过 |

### 7.2 现有能力保护（审查清单第 2 节）

| 检查项 | 结果 |
|--------|------|
| 文件工具仍可注册 | 通过（self_check 验证） |
| 计算工具仍可注册 | 通过 |
| 屏幕工具仍可注册 | 通过 |
| 输入工具仍可注册 | 通过 |
| 进程工具仍可注册 | 通过 |
| main.py 仍能启动 MCP 服务 | 通过（新增 1 行 import） |
| self_check.py 未被删除或弱化 | 通过（52 项全 PASS） |

工具注册总数从 36 变为 39（新增 3 个 agent 工具），原有 36 个工具名无缺失。

### 7.3 计划 Agent 审查（审查清单第 3 节）

| 检查项 | 结果 |
|--------|------|
| 能接收用户目标 | 通过（`make_plan(goal: str)`） |
| 能输出步骤列表 | 通过（`Plan.steps`） |
| 每个步骤有清楚描述 | 通过（`description` 字段） |
| 每个步骤有工具名 | 通过（`tool_name` 字段） |
| 每个步骤有工具参数 | 通过（`tool_args` 字段） |
| 每个步骤有风险等级 | 通过（`risk_level` 字段） |
| 每个步骤有确认标记 | 通过（`requires_confirmation` 字段） |
| 不直接执行任何工具 | 通过（`make_plan` 只返回 Plan 对象） |

手工验收示例：

- "列出项目目录" → list_dir, low, 无需确认 通过
- "删除 D:/javaee/MCP/MCP_V1_Python/tmp.txt" → delete_path, high, 需确认, 不删除 通过

### 7.4 实施 Agent 审查（审查清单第 4 节）

| 检查项 | 结果 |
|--------|------|
| 只按计划执行 | 通过 |
| 不擅自新增步骤 | 通过 |
| 不擅自替换工具 | 通过 |
| 高风险步骤未确认时不执行 | 通过（test_executor_block_high_risk） |
| 工具不存在时停止 | 通过（test_executor_nonexistent_tool） |
| 参数缺失时停止 | 通过（test_executor_missing_params） |
| 步骤失败时后续不执行 | 通过（test_executor_stop_on_failure） |
| 执行结果能被记录 | 通过（test_audit_record） |

高风险动作拦截验证：

- 鼠标点击不能无确认执行 通过
- 键盘输入不能无确认执行 通过（风险分级 HIGH）
- 删除文件不能无确认执行 通过
- 关闭程序不能无确认执行 通过（风险分级 HIGH）

### 7.5 执行记录审查（审查清单第 5 节）

| 检查项 | 结果 |
|--------|------|
| 包含用户目标 | 通过（`goal` 字段） |
| 包含开始时间 | 通过（`started_at`） |
| 包含结束时间 | 通过（`finished_at`） |
| 包含每步状态 | 通过（`StepRecord.status`） |
| 包含调用工具名 | 通过（`StepRecord.tool_name`） |
| 包含工具参数 | 通过（`StepRecord.tool_args`） |
| 包含工具返回结果 | 通过（`StepRecord.result`） |
| 包含错误信息 | 通过（`StepRecord.error`） |
| 包含总体状态 | 通过（`ExecutionRecord.final_status`） |

三个问题回答能力：它准备做什么（goal）？它实际做了什么（steps + result）？失败在哪一步（steps + error + status）？全部覆盖。

### 7.6 小白可维护性审查（审查清单第 7 节）

| 检查项 | 结果 |
|--------|------|
| 文件命名直观 | 通过（risk.py、plan.py、executor.py、audit.py、registry.py） |
| 职责边界清楚 | 通过（每个文件一个核心职责） |
| 没有过度抽象 | 通过（dataclass + 查表 + 关键词匹配） |
| 没有复杂继承体系 | 通过（只有 AgentExecutor 一个类，无继承） |
| 没有一次引入太多概念 | 通过（Plan/PlanStep/风险/确认/记录，概念递进） |
| 出错信息能看懂 | 通过（"步骤 X 风险等级为 Y，需要用户确认后才能执行"） |

---

## 八、任务书第 7 节必答

### 1. 改了哪些文件？

新增 11 个文件（7 个 model/agent 模块 + 2 个 view/agent 模块 + 1 个测试文件 + 1 个报告），修改 2 个文件（main.py 新增 1 行 import，self_check.py 工具计数 36→39）。

### 2. 为什么这样改？

遵循任务书推荐的模块拆分方式（plan / executor / risk / audit），用 dataclass 定义数据结构，用关键词匹配做计划生成，用注册表做工具查找。每个文件职责单一，命名直观，不引入重型框架，不修改原有工具。

### 3. 有没有修改现有 36 个 MCP 工具？

没有。零改动，零签名变更。self_check.py 52 项全 PASS，原有 10 大板块功能测试全部通过。

### 4. 新增了哪些 agent 能力？

3 个 MCP 工具：`agent_make_plan`（生成计划）、`agent_execute_plan`（执行计划）、`agent_review_last_run`（查看执行记录）。底层由 plan_agent（计划生成）、executor（计划执行）、risk（风险分级）、audit（执行记录）、registry（工具注册表）5 个模块支撑。

### 5. 哪些动作会被判定为高风险？

删除/移动/复制文件、鼠标操作（移动/点击/滚轮）、键盘操作（打字/快捷键）、关闭进程、启动程序、打开 URL、打开文件。共 12 类工具。无法识别的工具也默认高风险。

### 6. 跑了哪些测试？结果是什么？

test_agent.py 98 项全 PASS，self_check.py 52 项全 PASS，合计 150 项测试零失败。

### 7. 有没有未完成或需要用户确认的地方？

见下方"未完成事项"。

---

## 九、风险控制措施

| 措施 | 说明 |
|------|------|
| 原有工具零改动 | 36 个 MCP 工具实现代码和注册代码未修改，零签名变更 |
| 无重型依赖 | 没有引入 LangGraph、LangChain、数据库、消息队列、Web 服务 |
| 高风险默认拦截 | 删除/移动/鼠标/键盘/进程/URL 等 12 类工具默认 requires_confirmation=True |
| 未知工具兜底 | 不在任何风险集合中的工具默认判定 high，必须确认 |
| 确认状态隔离 | 按 plan_id 隔离确认状态，计划间不泄漏 |
| 工具不存在停止 | 注册表查不到工具名时，步骤标记 failed，后续全部跳过 |
| 参数缺失停止 | 任一参数为空字符串或 None 时，步骤标记 failed，后续全部跳过 |
| 步骤失败停止 | 任一步骤 failed 或 blocked，后续步骤全部跳过 |
| 完整审计记录 | 每次执行产生 ExecutionRecord，包含目标、时间、每步状态/参数/结果/错误 |

---

## 十、未完成事项

1. **关键词匹配的局限性**：第一阶段计划 Agent 基于关键词规则，对复杂、模糊的自然语言目标可能匹配不准确。比如"帮我把这个文件挪过去"这种没有明确路径和关键词的输入无法匹配。下一阶段建议接入大模型做意图识别。

2. **计划不支持多步串联**：当前一个目标匹配到工具后就生成一个步骤，但不会智能拆解多步目标。比如"先读取文件内容，再搜索关键字"这种复合目标，需要更智能的拆解逻辑。

3. **执行记录仅存内存**：`_execution_history` 是内存列表，重启后记录丢失。如需持久化，下一阶段可写入 JSON 文件或 SQLite。

4. **计划 Agent 参数提取较简陋**：目前能提取路径和 URL，但复杂参数（如正则表达式、多行文本内容、数值参数）需要用户手工补充。例如"计算 3 加 5"能匹配到 add 工具，但无法自动提取 a=3, b=5。

5. **计划不支持条件分支**：当前计划是线性步骤列表，不支持"如果上一步结果是 X 则执行 A，否则执行 B"的条件逻辑。下一阶段如需复杂流程控制，可考虑引入条件步骤。

6. **执行器是单例**：`view/agent/tools.py` 中的 `_executor` 是全局单例，多用户并发场景下确认状态可能串。第一阶段单用户使用无影响，多用户场景需要改为按 session 隔离。

---

## 十一、部署说明

### 11.1 前置条件

- Python 3.14.5（`C:/Python314/python.exe`）
- 项目目录 `D:\javaee\MCP\MCP_V1_Python` 需要写入权限（ACL: Users=FullControl）

### 11.2 部署步骤

1. 确认以下新目录和文件已就位：

```
model/agent/__init__.py
model/agent/risk.py
model/agent/plan.py
model/agent/plan_agent.py
model/agent/executor.py
model/agent/audit.py
model/agent/registry.py
view/agent/__init__.py
view/agent/tools.py
tests/test_agent.py
```

2. 确认 `main.py` 包含 `import view.agent.tools`（应在已有 import 块末尾）

3. 确认 `tests/self_check.py` 的工具计数预期为 39（3 个 agent 工具名已加入 expected 列表）

4. 运行测试验证：

```bash
C:/Python314/python.exe tests/self_check.py
C:/Python314/python.exe tests/test_agent.py
```

预期输出：self_check 52 PASS / test_agent 98 PASS / 合计 150 PASS / 0 FAIL

### 11.3 使用示例

```bash
# 1. 生成计划
调用 agent_make_plan(goal="列出 D:/项目目录")
→ 返回计划详情，步骤1: list_dir, 风险 low, 无需确认

# 2. 执行计划（低风险无需确认）
调用 agent_execute_plan(confirmed_steps="")
→ 自动执行, 返回执行记录

# 3. 高风险场景
调用 agent_make_plan(goal="删除 D:/test.txt")
→ 返回计划详情, 步骤1: delete_path, 风险 high, 需要确认

调用 agent_execute_plan(confirmed_steps="1")  ← 确认步骤1
→ 执行删除, 返回执行记录

# 4. 回看记录
调用 agent_review_last_run()
→ 返回最近一次执行详情
```

---

## 十二、下一阶段建议

只有第一阶段通过审查后，才考虑以下方向：

1. **接入大模型**：把规则版计划 Agent 升级为大模型驱动的意图识别，支持复杂自然语言目标和多步拆解。

2. **持久化执行记录**：从内存列表升级为 JSON 文件或 SQLite 数据库，重启后可查询历史。

3. **条件分支**：支持"如果上一步结果是 X 则执行 A，否则执行 B"的条件步骤。

4. **LangChain create_agent**：当需要更智能的工具选择和参数填充时，可考虑接入 LangChain 的 agent 能力。

5. **LangGraph**：当任务需要长流程、暂停恢复、人机确认状态机时，再考虑 LangGraph。不要跳过第一阶段直接做复杂多 agent 系统。

6. **多用户隔离**：执行器从全局单例改为按 session 隔离，支持多用户并发。

---

## 十三、审查结论

| 审查维度 | 结论 |
|---------|------|
| 范围控制 | 通过 — 只做了轻量编排层，无重型依赖 |
| 现有能力保护 | 通过 — 36 个原有工具零改动，52 项自检全 PASS |
| 计划 Agent | 通过 — 能生成计划，字段完整，不执行工具 |
| 实施 Agent | 通过 — 4 道关卡拦截，高风险不自动执行，失败停止 |
| 执行记录 | 通过 — 完整审计日志，三个问题都能回答 |
| 测试覆盖 | 通过 — 150 项测试零失败，覆盖所有必验场景 |
| 小白可维护性 | 通过 — 文件命名直观，职责单一，无过度抽象 |
| 返工修复 | 通过 — 4 个 GPT 审查问题全部修复，新增 13 项测试验证 |

**是否适合进入下一阶段：是**
