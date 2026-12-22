# UQ-WORKFLOW-r2 增量独立审查（DELTA）

- **审查日期**：2026-12-22
- **审查范围（DELTA）**：`research/briefs/UQ-WORKFLOW-r2.md`、`research/briefs/UQ-WORKFLOW-CARD-r2.md`、`opencode.json`（模型绑定、精简后的 `director`/`verification`/`reviewer` 系统提示、`commands` 模板、`verification` 新增 `active`/`py_compile` 权限）、`research/reports/README.md`
- **对照基线**：`AGENTS.md`、`ai_research/check_models.py`、`ai_research/test_check_models.py`、`ai_research/test_permissions.py`、`ai_research/OPENCode_SETUP.md`、`ai_research/README.md`、`research/briefs/UQ-REVIEW-ROUTING-r2.md`
- **仓库状态（只读核查，未运行测试）**：分支 `codex/research/uq-sample-01`；`opencode.json` 与 `ai_research/*` 均有未提交改动；`tests/verification/` 下**尚未创建** `active/` 或 `archive/` 目录（现有历史原件仍在根目录）
- **审查结论**：**建议修订（revise）**；且涉及受保护治理/校验文件的同步变更与跨厂商路由策略调整，须**人工审定后同步更新**，不构成验收或批准。

---

## 一、核心结论摘要

1. **科学红线核查（重点 1）**：`src/sciuq/` 与 `tests/verification/` 之间的写隔离、审稿人只读不跑测、不改阈值、不从软件通过推出物理有效等硬边界仍保留；但 **8 合 3 单文件混装**、**取消事前静审后的单回合写+跑**、**高估 `py_compile` 静态检查能力**以及 **`tests/verification/archive/` 缺少权限级只读拦截**，实质削弱了盲推隔离、事前参照防篡改与历史证据不可变性。
2. **跨厂商模型分工（重点 2）**：将开发（OpenAI）、验证（DeepSeek）与审稿（Google）分置三家厂商有助于降低开发/验证/审稿同源盲区并分流 OpenAI 限流；但当前配置造成 **`sciuq-reviewer` 与 `sciuq-crosscheck` 同绑 `google/gemini-4-neon#high`**（消解审稿后复核异构性）、**`/uq-smoke` 默认调用同厂商且 `/uq-smoke all` 触发 Gemini**，并且与 `AGENTS.md`、`check_models.py`、`test_check_models.py` 等受保护文件直接冲突（当前配置校验与离线单测必然失败）。
3. **新增权限安全性（重点 3）**：`tests/verification/active` 的两条 `pytest` 规则为精确字面匹配，无命令注入风险；但两条 `py_compile` 规则在 `allow` 壳命令中使用通配符 `*.py`，构成**严重的命令注入与权限绕过漏洞**（且在 Windows PowerShell 下按字面执行必然失败）。

---

## 二、问题清单（按严重度分级）

### Blocker（阻断）

#### B1. `[implementation]` `py_compile` 允许规则含通配符 `*`，存在命令注入与越权绕过风险，且在 Windows PowerShell 下无法按字面运行
- **位置**：`opencode.json:476-484`（`sciuq-verification.permissions`）、`opencode.json:526`、`research/briefs/UQ-WORKFLOW-r2.md:36`
- **事实与风险**：
  1. **命令注入 / 沙箱绕过**：`allow` 规则写成 `.venv/Scripts/python.exe -m py_compile tests/verification/active/*.py` 与 `python -m py_compile tests/verification/active/*.py`。按 OpenCode / `fnmatchcase`（见 `ai_research/test_permissions.py:27-29`）匹配规则，`*` 可匹配包含空格、`;`、`&&`、`|`、`..` 的任意子串。例如：
     - `python -m py_compile tests/verification/active/a.py; <任意 PowerShell 命令>; # .py`
     - `python -m py_compile tests/verification/active/../../src/sciuq/sample_r4.py`
     均可命中该 `allow` 规则，从而绕过 `shell: * -> ask` 及前缀型 `deny`（如 `git push *`），直接破坏 `test_permissions.py:84-95` 所保障的“精确命令白名单”安全边界。全配置中其余 `allow` 壳命令均不含通配符。
  2. **平台功能失效**：本仓库运行于 Windows PowerShell，原生 `python.exe` 不会展开参数中的 `*.py`，标准库 `py_compile` 亦不作 glob 展开；字面执行必报 `FileNotFoundError`/`OSError`。
- **修订建议**：删除含 `*.py` 的 `py_compile` 规则，改用无通配符的精确目录命令：
  - `.venv/Scripts/python.exe -m compileall -q tests/verification/active`
  - `python -m compileall -q tests/verification/active`
  并在 `ai_research/test_permissions.py` 中补充 `active` 与 `compileall` 的正向及命令注入负向测试。

#### B2. `[implementation / evidence]` `opencode.json` 新模型绑定与受保护校验脚本、测试及治理规则直接冲突
- **位置**：`opencode.json:4,102,255,333,531` 对照 `ai_research/check_models.py:46-50`、`ai_research/test_check_models.py:79-97`、`AGENTS.md:28`
- **事实与风险**：
  - `ai_research/check_models.py:49-50` 硬性禁止除 `sciuq-crosscheck` 外的任何角色绑定 Gemini，现 `sciuq-reviewer` 为 `google/gemini-4-neon#high`，静态检查即可判定 `check_models.py` 必报 `ValueError: Gemini is reserved for sciuq-crosscheck` 退出；`ai_research/test_check_models.py` 因在 `setUp()` 读取实时 `opencode.json` 且 `test_project_defaults` 硬编码旧模型表，几乎全套用例均会失败。
  - `AGENTS.md:28` 明确将 Gemini 4 限定为显式第二意见或审稿后遗留重大争议，并要求常规工作与 `/uq-smoke all` 跳过 Gemini。在未获人工批准更新 `AGENTS.md` 前，当前 `opencode.json` 与项目最高治理规则冲突。
- **缺失证据**：人工对新跨厂商路由与 `AGENTS.md` 策略变更的书面批准，以及同步更新后 `check_models.py` 与 `unittest discover -s ai_research` 的实际通过记录。

---

### Major（重大）

#### M1. `[verification / math]` `sciuq-reviewer` 与 `sciuq-crosscheck` 共享同一模型与档位，削弱审稿后独立复核；`/uq-smoke` 语义失真
- **位置**：`opencode.json:102,216,422,531,590,635-636`、`research/briefs/UQ-WORKFLOW-r2.md:46-53`
- **分析**：
  1. **审稿与复核同源**：`sciuq-reviewer` 与 `sciuq-crosscheck` 同为 `google/gemini-4-neon#high`。若在审稿后出现重大争议再调用 `sciuq-crosscheck`，实质是同模型同档位自复核，失去跨厂商第二意见的独立性（`check_models.py:168` 亦会输出 `SHARED` 警告）。
  2. **调度与验证同源**：`sciuq-director`、`sciuq-literature`、`sciuq-verification` 三者共享 `deepseek/deepseek-flash`。虽然分流了 OpenAI 限流，但负责人承担审批/盲推/门控把关（此前 `ver04` 已出现门控偏差），与验证同属轻量同源模型会增加漏检风险；同时 `sciuq-mathematics` 从 `#xhigh` 降至 `#high`、`sciuq-developer` 取消 `#high`，对硬推导与复杂数值实现的稳健性影响尚无实测证据。
  3. **`/uq-smoke` 内部矛盾**：`opencode.json:635` 仍声明 `all six routine specialists without Gemini`，但 `all` 含 `sciuq-reviewer`（现为 Gemini 4）；默认检查 `director -> literature` 现已同为 DeepSeek，不再验证跨厂商调用（对比 `OPENCode_SETUP.md:85,89`）。
- **修订建议**：由人工明确裁决：(a) 若保留 `sciuq-reviewer = google/gemini-4-neon#high`，需重定义 `sciuq-crosscheck`（例如仅对非 Gemini 产物作第二意见，或改绑异构高档模型如 `openai/gpt-6.2-sol#xhigh`）；(b) 同步修正 `/uq-smoke` 的描述、目标集合与是否跳过 `sciuq-reviewer`。

#### M2. `[verification / implementation]` `tests/verification/archive/` 只读留档无权限硬约束，且文档把未落地的目录分层写成现状
- **位置**：`opencode.json:425-429`、`research/briefs/UQ-WORKFLOW-r2.md:24-28`、`research/reports/README.md:30`
- **事实与风险**：
  1. `opencode.json:426-429` 对 `sciuq-verification` 开放了 `edit: tests/verification/* -> allow`，未在后方追加 `edit: tests/verification/archive/* -> deny` 与 `edit: tests/verification/*.orig -> deny`。所谓“永久只读留档”目前仅靠提示词软约束，无法防止误删或篡改历史失败原件。
  2. 实查 `tests/verification/` 目录：`active/` 与 `archive/` **均不存在**，`evidence_uq_sample_01_r4_ver02.py.orig`、`test_uq_sample_01_r4_ver03.py`、`test_uq_sample_01_r4_ver04.py` 仍在根目录。`research/reports/README.md:30` 写成“历史失败测试只读归档于 `tests/verification/archive/`，不再污染当前验收”与事实不符。
  3. 将历史失败 `.py` 移出默认收集会改变根目录 `pytest tests/verification` 退出码，按既有红线必须另立方案经人工批准并保留失败溯源；若归档文件保留 `.py` 后缀且未配置 `norecursedirs`，运行 `pytest tests/verification` 仍会递归收集 `archive/`。
- **修订建议**：在 `opencode.json` 中为 `sciuq-verification` 追加 `tests/verification/archive/*` 与 `tests/verification/*.orig` 的 `edit: deny`；在目录实际经人工批准建立与迁移前，将 `research/reports/README.md:30` 改述为“r2 规则约定（待建目录/待批迁移）”。

#### M3. `[verification / evidence]` 8 合 3 与单回合写+跑削弱盲推隔离、事前参照不可变性，且高估 `py_compile` 拦截能力
- **位置**：`research/briefs/UQ-WORKFLOW-r2.md:18-19,34-38`、`research/briefs/UQ-WORKFLOW-CARD-r2.md:5-14`、`opencode.json:211,526`
- **事实与风险**：
  1. **静态检查能力越界表述**：`py_compile`/`compileall` 只能发现语法错误，**不能**发现未定义变量（`NameError`）、缺失导入（`ImportError`）、契约类型错配或不可达断言（而 `ver04` B/E 失败正源于此类语义/契约错）。r2 以此替代常规任务的独立静审，仅模糊留口“核心新算法或高成本实验”，缺乏客观触发标准。
  2. **同回合写+跑削弱硬门控**：验证者在单次分派中既写测试又跑 `pytest`，取消了 r1 的 `PREPARE -> RUN` 交接与文件身份核对；不重试、不改断言全靠提示词自觉。
  3. **单文件混装的泄密与防篡改缺口**：
     - `UQ-WORKFLOW-CARD-r2.md` 把无答案规格/判据与实测/审稿/结论合并在同一主卡 `research/specifications/<ID>.md`，缺少“盲验隔离边界”标注（防止把含历史失败/审稿结论的主卡误传给盲验者），也未明确 `APPROVED` 后规格与判据区冻结、任何修改须另起修订号并重新人工批准。
     - `docs/verification/<ID>.md` 将“运行前独立参照（上半区）”与“实测输出（下半区）”合并为同一可写文件。`pytest` 运行后再次编辑该文件时，审稿人仅看终稿难以核验上半区参照是否在运行前已锁定且未被实测结果反改。
- **修订建议**：
  - 准确界定 `compileall` 为“仅语法检查”，明确“核心新算法/高成本实验/涉及共享基线或历史失败重验”强制执行前静审的客观条件；
  - 在 `UQ-WORKFLOW-CARD-r2.md` 明确划分“盲验可见区（审批后冻结）”与“运行/审稿记录区（禁止传给盲验者）”；
  - 要求验证者在跑 `pytest` 前先由负责人留痕（或保持独立 `-reference.md` 只读原件 / 记录事前参照摘要或提交点），并明确禁止 `pytest` 启动后编辑上半区独立参照与 `active/` 测试脚本。

#### M4. `[evidence]` 受审文档及所引规范间存在直接内部矛盾
- **位置**：`research/reports/README.md:29-30`、`opencode.json:211,626`、`research/briefs/UQ-REVIEW-ROUTING-r2.md:12-13,21`
- **事实**：
  - `research/reports/README.md:29` 仍写“后两档默认使用 GPT 高档”，紧接着第 30 行又写 r2“单次跨厂商独立终审”，互相打架。
  - `opencode.json:211`（`sciuq-director`）与 `626`（`/uq-review`）仍把 `research/briefs/UQ-REVIEW-ROUTING-r2.md` 作为生效依据，但该文第 12–13 行明确指定 `DELTA`/`FULL` 审稿默认 `openai/gpt-6.2-astra#high`、第 21 行写“Gemini 仅按既定第二意见规则调用”且“没有新增权限”。
- **修订建议**：同步更新 `research/reports/README.md:29` 与 `research/briefs/UQ-REVIEW-ROUTING-r2.md`（或升版至 `r3` 并更新 `opencode.json` 引用）。

---

### Minor（次要）

#### m1. `[verification / evidence]` r2 正文与主卡漏写“唯一一次实现缺陷修复与首败留档”及 `active/` 升格/归档闭环
- **位置**：`research/briefs/UQ-WORKFLOW-r2.md:24-28,33-38`、`research/briefs/UQ-WORKFLOW-CARD-r2.md:9-14`
- **说明**：`opencode.json:211` 保留了 `AGENTS.md` 的单次可复现实现缺陷修复规则，但 `UQ-WORKFLOW-r2.md` §4 和主卡模板未同步载明“保留首败、仅允许一次修复与独立复测”；§3 未写明 `active/` 通过人工验收后升格至根目录基线或迁入 `archive/` 的授权步骤，以及“修改公共代码”的精确判定边界（应为触及任何既有 `src/sciuq/` 模块或共享工具时运行根目录基线）。

#### m2. `[implementation]` `opencode.json` 个别措辞与行尾格式不一致
- **位置**：`opencode.json:526`、`opencode.json:610,620,625`
- **说明**：第 526 行 `exit source` 建议明确为 `exit status and source`；第 610/620/625 行命令描述改为中文且混入 LF 行尾（`git diff --stat` 出现 `LF will be replaced by CRLF` 提示），建议统一文件行尾格式。

---

## 三、需人工同步更新的受保护文件及精确冲突点

以下文件属于受保护治理/校验/说明资产（或被 `opencode.json` 直接引用），**需人工审定新路由与权限策略后同步更新**：

| 文件路径 | 精确行号 / 位置 | 现有内容与新配置的冲突点 | 所需人工动作 |
|---|---|---|---|
| `AGENTS.md` | 第 28 行 | 规定 `Reserve Gemini 4 for an explicitly requested second opinion or a material dispute remaining after review in /uq-auto or /uq-review. Skip it for routine work and /uq-smoke all.`；与 `sciuq-reviewer` 绑 Gemini 4 及 `/uq-smoke all` 触发 Gemini 直接冲突。 | 人工裁决是否放宽 Gemini 4 适用范围至常规审稿，更新第 28 行并明确 `/uq-smoke all` 与审稿后复核规则。 |
| `ai_research/check_models.py` | 第 46–50、157、172–174 行 | `checked_model()` 仅允许 `sciuq-crosscheck` 使用 Gemini，对 `sciuq-reviewer` 必抛 `ValueError`；`main()` 仅对 `CROSSCHECK` 做缺失豁免与禁回退保护，未覆盖 `sciuq-reviewer` 的 Gemini 绑定与档位校验。 | 同步放行已批准的 `sciuq-reviewer` Gemini 绑定（仍拒绝其他角色及 `--fallback` 使用 Gemini），并保护 `sciuq-reviewer` 不被 `--apply` 静默替换。 |
| `ai_research/test_check_models.py` | 第 79–97 行（`test_project_defaults`）；第 171 行；及所有调用 `self.check()` 的用例 | `test_project_defaults` 硬编码旧模型：`model=openai/gpt-6.3-astra`、`director=gpt-6.3-astra#high`、`mathematics=gpt-6.2-sol#xhigh`、`developer=gpt-6.3-astra#high`、`reviewer=gpt-6.2-astra#high`；且因实时读 `opencode.json`，全套测试受 `check_models.py:50` 阻断。 | 按人工批准的新绑定更新 `expected` 字典与顶层 `model` 断言，补充 `sciuq-reviewer` Gemini 绑定/回退隔离测试（并核对第 171 行自定义覆盖逻辑）。 |
| `ai_research/test_permissions.py` | 第 16 行（`OUTPUTS`）；第 59–66、84–95 行 | 未覆盖 `tests/verification/active/` 写入与精确 `pytest` 命令、未覆盖 `compileall` 静态检查命令、未验证 `tests/verification/archive/*`（及 `*.orig`）对 `verification` 为 `deny`、未包含壳命令通配符/注入负向断言。 | 补充上述正向与负向权限合约断言，杜绝通配符注入和归档越权写入回归。 |
| `ai_research/OPENCode_SETUP.md` | 第 21–30、34、36–39、56、58、82、85、89、104、112–120 行 | 模型表、共享模型说明（原写负责人与开发共用 Astra）、Gemini 调用原则、检查器说明、`/uq-smoke` 跨厂商与跳过 Gemini 描述、第 5 节免确认测试命令列表（缺 `active` 与静态检查及 `archive/` 只读边界）全部滞后。 | 随 `opencode.json` 同步全文修订，明确三厂商共享关系、`/uq-smoke` 行为与新权限命令。 |
| `ai_research/README.md` | 第 5、9 行 | 第 5 行写 Gemini 4 仅用于 `/uq-gemini` 及审稿后争议、仅文献与验证用 DeepSeek Flash；第 9 行写 `/uq-smoke all` 跳过 Gemini。 | 同步更新模型角色归属及 `/uq-smoke` 说明。 |
| `research/briefs/UQ-REVIEW-ROUTING-r2.md` | 第 12–13、21 行 | 被 `opencode.json:211,626` 直接引用，但仍规定 `DELTA`/`FULL` 默认 `openai/gpt-6.2-astra#high`、Gemini 仅用于第二意见且无新增权限。 | 修订或升版（如 `r3`）并与 `opencode.json`、`research/reports/README.md:29` 统一口径。 |

---

## 四、下一步建议（修订顺序）

1. **先除安全阻断（B1）**：将 `opencode.json` 与 `UQ-WORKFLOW-r2.md` 中的 `py_compile .../*.py` 替换为无通配符的 `compileall -q tests/verification/active`，并在 `opencode.json` 为 `sciuq-verification` 增加 `tests/verification/archive/*` 与 `tests/verification/*.orig` 的 `edit: deny`（M2）。
2. **人工定夺跨厂商策略并同步受保护文件（B2、M1）**：确认 `sciuq-reviewer` 与 `sciuq-crosscheck` 是否解耦为不同厂商/模型、是否保留 `mathematics`/`developer` 降档及 `/uq-smoke` 边界；获批后由人工或授权同步更新上表全部受保护文件，再由验证角色执行 `.venv/Scripts/python.exe -m pytest ai_research` 与 `python ai_research/check_models.py` 取证。
3. **补齐盲推防篡改与文档一致性（M3、M4、m1–m2）**：在 `UQ-WORKFLOW-r2.md` 与 `UQ-WORKFLOW-CARD-r2.md` 补全盲验隔离线、审批后冻结、事前参照留痕与单次修复首败留档规则，消除 `research/reports/README.md` 与 `UQ-REVIEW-ROUTING-r2.md` 中的新旧口径冲突。
