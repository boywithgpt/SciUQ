# SciUQ 工作流 r2｜精简文档、隔离历史、跨厂商分工

2026-12-22（修订：补齐盲验“隔答案不隔定义”交接、未明停机与缺测预检）· 替代 `UQ-WORKFLOW-r1.md`。遵循 [AGENTS.md](../../AGENTS.md) 与[研究协议](../../docs/RESEARCH_PROTOCOL.md)。仅优化协作、测试组织与 token 效率，不放宽科学判据、不删除历史证据。

## 1. 按主张分层推进（L1–L4）

每个任务只围绕一组明确主张推进，不强行串联无关阶段：

| 层次 | 关注点 | 推进规则 |
|---|---|---|
| L1 数学 | 定义、推导、反例、误差界、适用条件 | 独立理论可直接完成推导与跨厂商复核，不等待无关软件测试 |
| L2 数值 | 独立解析参照、表驱动数值校验、精度与收敛 | 核心验证保持轻量（约 100–300 行表驱动），只放 `tests/verification/active/` |
| L3 软件 | 类型、接口、异常处理、日志与数据完整性 | 常规防错归开发者 `tests/unit/`；影响采样、权重、配对、单位或统计口径时阻断受影响 L2 |
| L4 物理适用性 | 模型偏差、测量算子、独立观测与适用域 | 本阶段仅登记缺口，不从合成基准推出物理有效性 |

## 2. 文档 8 合 3（禁止重复抄历史）

1. **任务主卡**（`research/specifications/<ID>.md`）：合一记录目标、模型/工况/支持、假设、验收判据、人工审批引用与当前状态（`DRAFT / APPROVED / DONE`）；批准后冻结判据。**盲验隔离（隔答案，不隔定义）**：
   - **§1 无答案验证输入与契约区（完整交给盲验者）**：必须自包含问题定义、**完整接口契约**（模块路径、函数签名、参数精确类型含 `tuple/int/bool`、返回值属性/字段语义如单点或 `[lo, hi]` 夹逼、异常类型）及**完整无答案验收判据与测试表**（每表输入、数学规则、精确分数或容差判据、覆盖/夹逼/中断/退化不变量）；绝不含提案数值答案、手算期望值、实现代码/算法内部细节、单测输出或审稿意见。
   - **§2 内部控制区（不交给盲验者）**：仅放可复用历史证据/提案答案、算法内部选型、人工批准引用、执行预算、唯一修复边界与执行台账；**禁止把盲验必需的接口类型或验收判据藏在 §2**。
2. **验证记录**（`docs/verification/<ID>.md`）：上半区为运行前独立参照（标明日期、接触边界，运行后不得改写）；下半区追加实际运行命令、版本、退出状态来源与未到达项；后续勘误只追加、不覆写。
3. **阶段报告**（`research/reports/<ID>.md`）：仅在里程碑或验收节点编写；日常进展直接更新主卡和[研究入口](../reports/README.md)。只读当前任务主卡和入口表，禁止整目录重读历史归档。

## 3. 测试目录物理分层（历史不污染当前）

| 目录 | 内容 | 允许命令与只读保护 |
|---|---|---|
| `tests/verification/active/` | 仅当前正在推进的任务测试；验收通过后可按决定升格至根目录基线，失败或废弃件只读归档至 `archive/` | `.venv/Scripts/python.exe -m pytest tests/verification/active` |
| `tests/verification/`（根目录） | 已通过的稳定回归基线（保持原路径不破坏 `parents[2]`） | 仅修改公共代码时运行 `.venv/Scripts/python.exe -m pytest tests/verification` |
| `tests/verification/archive/` | 历史失败/废弃验证原件（`evidence_*.py.orig`），永久只读留档，不参与默认收集 | 禁止运行和直接编辑。另立验证修订时，负责人可按已批准的归档决定使用[专用移动工具](../../ai_research/OPENCode_SETUP.md#负责人移动文件和重命名)将首败原件移入新路径。记录 SHA-256 并确认原路径已清空后，方可向 `active/` 写入新修订测试。禁止覆盖、移出或改写旧档。 |

## 4. 轻量门控：0-token 语法检查 + 单次跨厂商终审

- **纯 L1 理论**：数学/统计推导 → 1 次跨厂商独立复核 → 结论入账，不跑 pytest。
- **批准的数值/软件任务**：
  1. 开发者按批准主卡在 `src/sciuq/` 与 `tests/unit/` 实现并覆盖 L3 接口防错。
  2. **派发前交接自查与盲验未明停机**：负责人在派发盲验前须逐项确认主卡 §1 已自包含全部接口类型、返回语义、异常类型、测试表与验收判据，且不含答案或实现内部细节。验证者仅凭 §1 先在 `docs/verification/<ID>.md` 上半区冻结独立参照，再在 `tests/verification/active/` 写轻量表驱动测试。**若 §1 缺失任何接口类型、返回语义或验收判据，验证者必须立即停下回报交接缺口，严禁自行猜测并消耗唯一一次 pytest 运行。**
  3. **0-token 语法检查与逐项对照自核**：运行无通配符精确命令 `.venv/Scripts/python.exe -m compileall -q tests/verification/active`（`compileall` 仅查语法），并在运行 pytest 前逐项自核：① 变量绑定、导入与参数/返回契约类型；② §1 全部测试表及子项均已写入参照与测试（零缺测）；③ 不依赖实现内部类、内部函数或实测输出作期望；④ 独立子表/子项宜分函数或用 `parametrize`/`subTest`，避免首个断言短路掩盖其余独立检查。草稿问题在运行 pytest 前修正，**不消耗审稿 token、不计正式测试**。
  4. **执行**：对 `tests/verification/active` 执行 1 次 pytest（改公共代码时再跑 1 次基线）；保留真实失败与未到达项，不重试、不改阈值。
  5. **1 次独立终审与唯一修复规则**：由 `sciuq-reviewer` 做单次 DELTA/FULL 审查，按失败主因分类（数学分歧 / 验证断言错 / 实现缺陷 / 环境中断 / 证据不足）；仅对可复现实现缺陷按 `AGENTS.md` 允许唯一一次限定开发修复与独立复测（保留首败）。仅全新核心算法或高成本实验在执行前额外加一次静态预审。

## 5. 跨厂商分工与模型路由

按推理密度错开服务商，避免 OpenAI 单点限流，同时保持 Gemini 4 专用于审稿后的第三厂商独立复核：

| 角色 | 配置模型 | 职责边界 |
|---|---|---|
| `sciuq-director` | `openai/gpt-6.3-astra#medium` | 调度、索引、门控、汇总（中档控成本） |
| `sciuq-literature` | `deepseek/deepseek-flash` | 公开文献检索、DOI/页码核查、DOC-CHECK |
| `sciuq-mathematics` | `openai/gpt-6.2-sol#high` | 核心推导与误差界（仅硬证明按需升 `#xhigh`） |
| `sciuq-statistics` | `openai/gpt-6.2-sol#high` | 依赖、权重、偏差与覆盖审计（按需单派，不与数学默认双派） |
| `sciuq-developer` | `openai/gpt-6.3-astra` | 数值实现与 L3 单元测试 |
| `sciuq-verification` | `deepseek/deepseek-flash#high` | 独立参照、轻量 `active` 验证与命令执行 |
| `sciuq-reviewer` | `deepseek/deepseek-flash#high` | 独立技术审稿（与 OpenAI 开发/数学跨厂商，免受 ChatGPT 限流阻断；因与验证共用 DeepSeek，严禁以模型一致代替逐行核证） |
| `sciuq-crosscheck` | `google/gemini-4-neon#high` | 第三厂商仅聊天第二意见（专留给显式 `/uq-gemini` 或审稿后重大争议，无工具） |
