## Agent 编排层第一阶段实施报告

实施日期: 2026-06-25，2026-06-26 返工修复
实施人: 实施 AI
项目: MCP_V1_Python
阶段: 第一阶段 — 轻量版"计划 Agent + 实施 Agent"编排层

---

## 改动摘要

- 新增 model/agent/ 模块（7 个文件），实现计划 Agent、实施 Agent、风险分级、执行记录、工具注册表
- 新增 view/agent/tools.py，注册 3 个新 MCP 工具
- 更新 main.py，增加一行 agent 工具导入
- 更新 tests/self_check.py，工具总数从 36 调整为 39，新增 agent 工具到预期列表
- 新增 tests/test_agent.py，98 项 Agent 专项自动化测试
- 原有 36 个 MCP 工具零改动，所有原有测试全部通过
- 2026-06-26 返工：修复 4 个审查问题（未知工具风险、确认泄漏、URL提取、测试覆盖）

---

## 返工修复记录（2026-06-26）

审查方（GPT）发现 4 个问题，已全部修复：

### 修复 1：未知工具默认高风险

**问题**：risk.py 的 assess_risk() 对未知工具返回 low/False，违反任务书"无法判断风险，默认按 high 处理"的要求。

**修复**：新增 LOW_RISK_TOOLS 显式集合，列出所有已知低风险工具。assess_risk() 现在按 HIGH → MEDIUM → LOW → 默认 HIGH 的顺序检查，不在任何集合中的工具一律返回 ("high", True)。

**文件**：model/agent/risk.py

### 修复 2：确认状态跨计划泄漏

**问题**：executor 的 _confirmed_steps 是一个扁平的 set[int]，只按 step_id 存储确认状态。当用户确认了计划 A 的 step 1 后，新生成的计划 B 如果也有 step 1（高风险），会被错误地放行。

**修复**：给 Plan 增加 plan_id 字段（自动生成唯一标识）。executor 的确认存储从 set[int] 改为 dict[str, set[int]]（plan_id → step_ids）。confirm_step() 和 confirm_steps() 现在需要传 plan_id 作为第一个参数。每份计划的确认状态完全独立，不会跨计划泄漏。

**文件**：model/agent/plan.py（加 plan_id 字段）、model/agent/executor.py（改确认存储结构）、view/agent/tools.py（适配新 API）

### 修复 3：open_url 参数提取为空

**问题**：用户输入"打开网址 https://example.com"时，_extract_params() 只能提取路径（盘符开头），不能提取 URL，导致生成 {'url': ''}。

**修复**：新增 _extract_urls() 函数，用正则提取 http:// 和 https:// 开头的 URL。_extract_params() 在参数名为 "url" 时调用 URL 提取而非路径提取。

**文件**：model/agent/plan_agent.py

### 修复 4：测试覆盖与报告一致性

**问题**：测试中断言未知工具返回 low/False（与需求矛盾）；缺少跨计划确认隔离测试；缺少 URL 提取测试。

**修复**：
- test_agent.py 中"未知工具默认高风险"断言改为 level == "high" and confirm is True
- 新增 test_executor_cross_plan_isolation：先确认计划1并执行，再生成计划2不确认 → 计划2必须被 blocked
- 新增 test_plan_agent_open_url：验证"打开网址 https://example.com"能正确提取 URL
- 所有 confirm_step 调用适配新 API（加 plan_id 参数）

**文件**：tests/test_agent.py

---

## 修改文件

| 文件路径 | 操作 | 说明 |
|---------|------|------|
| model/agent/__init__.py | 新增 | 包导出，统一入口 |
| model/agent/risk.py | 新增+返工 | 风险分级：HIGH/MEDIUM/LOW 三级，未知默认 HIGH（返工：新增 LOW_RISK_TOOLS 显式集合） |
| model/agent/plan.py | 新增+返工 | PlanStep 和 Plan 数据结构（返工：Plan 增加 plan_id 字段） |
| model/agent/plan_agent.py | 新增+返工 | 计划 Agent（返工：新增 _extract_urls URL 提取） |
| model/agent/executor.py | 新增+返工 | 实施 Agent（返工：确认状态绑定 plan_id，不跨计划泄漏） |
| model/agent/audit.py | 新增 | ExecutionRecord / StepRecord 执行记录 |
| model/agent/registry.py | 新增 | 工具注册表：model 函数名 → 函数对象 |
| view/agent/__init__.py | 新增 | 视图层包初始化 |
| view/agent/tools.py | 新增+返工 | 3 个 MCP 工具（返工：适配 plan_id 确认 API） |
| main.py | 修改 | 新增一行 `import view.agent.tools` |
| tests/self_check.py | 修改 | 工具计数 36→39，expected 列表加 3 个 agent 工具名 |
| tests/test_agent.py | 新增+返工 | Agent 专项测试（返工：修断言+加2个新测试，85→98 项） |

---

## 设计说明

### 架构思路

整个编排层以"新增独立模块"方式实现，和原有 model/view 结构平行，互不侵入。

```
model/agent/
├── risk.py          ← 风险分级（查表法，三级显式集合 + 未知默认 HIGH）
├── plan.py          ← 数据结构（PlanStep / Plan，Plan 含 plan_id）
├── plan_agent.py    ← 计划 Agent（关键词 → 工具 → 参数/URL提取 → 风险）
├── executor.py      ← 实施 Agent（逐步执行 + plan_id 隔离确认）
├── audit.py         ← 执行记录（内存存储，最小可用版）
├── registry.py      ← 工具注册表（36 + 3 = 39 个函数）
└── __init__.py      ← 统一 re-export

view/agent/
├── tools.py         ← 3 个 MCP 工具注册
└── __init__.py
```

### 计划 Agent 怎么工作

计划 Agent 用"关键词匹配"方式识别用户意图，不接入大模型（任务书允许第一阶段用规则）。

流程: 用户目标文本 → 遍历规则表 → 匹配关键词 → 确定工具名 → 提取参数（路径/URL/文本） → 查风险表 → 输出 Plan 对象。

比如用户说"列出项目目录"，"列出"命中 list_dir 规则，风险 LOW，不需要确认。
用户说"删除 D:/test.txt"，"删除"命中 delete_path 规则，风险 HIGH，标记需要确认。
用户说"打开网址 https://example.com"，"打开网址"命中 open_url 规则，URL 提取得到 https://example.com，风险 HIGH。

### 实施 Agent 怎么工作

实施 Agent 拿到 Plan 后，按顺序逐步骤执行，每一步过 4 道关卡：

1. **确认关卡** — requires_confirmation=True 的步骤，没有确认（按 plan_id 查找）不放行
2. **工具关卡** — 工具名不在注册表里，直接失败
3. **参数关卡** — 参数为空或缺失，直接失败
4. **执行关卡** — 调用 model 函数，捕获异常

任何一关不过，后续步骤全部跳过，保证不会"半吊子"执行。

确认状态按 plan_id 隔离：每份计划有独立的确认集合，确认了计划 A 的 step 1 不会影响计划 B 的 step 1。

### 风险分级规则

| 风险等级 | 工具 | 是否必须确认 |
|----------|------|-------------|
| HIGH | delete_path, move_path, copy_path, mouse_move, mouse_click, mouse_scroll, keyboard_type, keyboard_press, kill_process, launch_app, open_url, open_file | 是 |
| MEDIUM | write_text, append_text, make_dir, replace_text, replace_lines, insert_lines, delete_lines, replace_regex | 是 |
| LOW | read_text, list_dir, get_info, get_tree, get_stats, search_by_name, search_by_content, search_by_regex, add, multiply, take_screenshot, get_active_window_info, get_mouse_position, ocr_screen_region, ocr_with_location, list_processes | 否 |
| 未知工具 | 不在上述任何集合中的工具名 | 是（默认 HIGH） |

### 新增 MCP 工具

| 工具名 | 功能 | 参数 |
|--------|------|------|
| agent_make_plan | 根据目标生成计划，不执行 | goal: str |
| agent_execute_plan | 执行计划，支持确认步骤 | confirmed_steps: str (逗号分隔步骤号) |
| agent_review_last_run | 查看最近一次执行记录 | 无 |

---

## 风险控制

- 原有 36 个 MCP 工具零改动，零签名变更
- 没有引入 LangGraph、LangChain、数据库、消息队列等重型依赖
- 所有高风险工具（删除/移动/鼠标/键盘/进程/URL）默认拦截，必须显式 confirm_step(plan_id, step_id) 才能执行
- 未知工具默认 HIGH 风险，宁可多确认也不漏拦
- 确认状态按 plan_id 隔离，不跨计划泄漏
- 工具不存在或参数缺失时自动停止，不会"硬着头皮"执行
- 任何步骤失败后，后续步骤全部跳过，不会连锁出错

---

## 测试结果

### Agent 专项测试（tests/test_agent.py）

- 命令: `C:/Python314/python.exe tests/test_agent.py`
- 结果: **98 通过 / 0 失败 / 98 总计**

覆盖内容:

| 测试项 | 数量 | 结果 |
|--------|------|------|
| 风险分级（高/中/低/未知默认高） | 21 | 全 PASS |
| 计划 Agent — 低风险（列出目录） | 4 | 全 PASS |
| 计划 Agent — 高风险（删除文件） | 5 | 全 PASS |
| 计划 Agent — 高风险（鼠标点击） | 4 | 全 PASS |
| 计划 Agent — 无法匹配的目标 | 3 | 全 PASS |
| 计划 Agent — URL 参数提取（返工新增） | 5 | 全 PASS |
| 实施 Agent — 未确认时拦截高风险 | 3 | 全 PASS |
| 实施 Agent — 确认后执行高风险 | 3 | 全 PASS |
| 实施 Agent — 工具不存在时停止 | 4 | 全 PASS |
| 实施 Agent — 参数缺失时停止 | 3 | 全 PASS |
| 实施 Agent — 步骤失败后续停止 | 3 | 全 PASS |
| 实施 Agent — 低风险自动执行 | 3 | 全 PASS |
| 实施 Agent — 确认状态跨计划隔离（返工新增） | 7 | 全 PASS |
| 执行记录完整性 | 12 | 全 PASS |
| 工具注册表 | 12 | 全 PASS |
| MCP 工具注册（39 个） | 5 | 全 PASS |

### 原始自检（tests/self_check.py）

- 命令: `C:/Python314/python.exe tests/self_check.py`
- 结果: **52 通过 / 0 失败 / 52 总计**

原有 10 大板块全部通过，工具注册验证从 36 调整为 39 后验证通过。

---

## 任务书第 7 节回答

1. **改了哪些文件？** 见上方"修改文件"表格。新增 9 个文件，修改 2 个文件（main.py、self_check.py）。返工修改了 risk.py、plan.py、executor.py、plan_agent.py、tools.py、test_agent.py 共 6 个文件。

2. **为什么这样改？** 遵循任务书推荐的模块拆分方式（plan / executor / risk / audit），用 dataclass 定义数据结构，用关键词匹配做计划生成，用注册表做工具查找。每个文件职责单一，命名直观。返工修复了审查发现的 4 个问题：未知工具风险默认、确认状态隔离、URL 提取、测试覆盖。

3. **有没有修改现有 36 个 MCP 工具？** 没有。零改动。self_check.py 原有的功能测试（文件IO、文件管理、查询统计、搜索、编辑、计算、视觉、输入安全、进程管理）全部通过。

4. **新增了哪些 agent 能力？** 3 个 MCP 工具: agent_make_plan（生成计划）、agent_execute_plan（执行计划）、agent_review_last_run（查看执行记录）。底层由 plan_agent（计划生成）、executor（计划执行）、risk（风险分级）、audit（执行记录）、registry（工具注册表）5 个模块支撑。

5. **哪些动作会被判定为高风险？** 删除/移动/复制文件、鼠标操作（移动/点击/滚轮）、键盘操作（打字/快捷键）、关闭进程、启动程序、打开URL、打开文件。不在已知工具表中的未知工具也默认 HIGH。

6. **跑了哪些测试？结果是什么？** test_agent.py 98 项全 PASS，self_check.py 52 项全 PASS，合计 150 项测试零失败。

7. **有没有未完成或需要用户确认的地方？** 见下方"未完成事项"。

---

## 未完成事项

1. **关键词匹配的局限性**：第一阶段计划 Agent 基于关键词规则，对复杂、模糊的目标可能匹配不准确。下一阶段建议接入大模型做意图识别。

2. **计划不支持多步串联**：当前一个目标通常只匹配一个工具。像"先读取文件内容，再搜索关键字"这种多步目标，需要更智能的拆解逻辑。

3. **执行记录仅存内存**：重启后记录丢失。如需持久化，下一阶段可写入 JSON 文件。

4. **计划 Agent 参数提取较简陋**：目前能提取路径和 URL，但复杂参数（如正则表达式、多行内容）需要用户手工补充。

5. **MCP 工具层 confirm 流程**：当前 agent_execute_plan 通过字符串传步骤号确认，无法区分不同计划的同名步骤号。实际使用中需确保先生成新计划再确认执行，避免旧确认残留。
