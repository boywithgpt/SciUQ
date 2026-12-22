# UQ-WORKFLOW-r2｜精简工作流、测试目录分层与跨厂商配置记录

2026-12-22 · 用户在审阅精简方案后明确答复“我全部同意，都按你说的干”，覆盖测试目录物理分层、精简文档与提示词、0-token 本地静态语法检查及跨厂商模型重新分配。

## 1. 已完成且落地的工作（权限范围内）

1. **精简规则与模板**：新增 [UQ-WORKFLOW-r2.md](../../research/briefs/UQ-WORKFLOW-r2.md)、[UQ-WORKFLOW-CARD-r2.md](../../research/briefs/UQ-WORKFLOW-CARD-r2.md)，同步更新 [UQ-REVIEW-ROUTING-r2.md](../../research/briefs/UQ-REVIEW-ROUTING-r2.md) 与 [研究入口](../../research/reports/README.md)。
2. **更新根目录 [opencode.json](../../opencode.json)**：
   - 压缩 `sciuq-director`、`sciuq-verification`、`sciuq-reviewer` 系统提示与 `uq-auto/research/develop/review/report` 模板；
   - 跨厂商模型重配（按用户最终确认）：`default` → `openai/gpt-6.3-astra`，`sciuq-director` → `openai/gpt-6.3-astra#medium`，`sciuq-mathematics` → `openai/gpt-6.2-sol#high`，`sciuq-statistics` → `openai/gpt-6.2-sol#high`，`sciuq-developer` → `openai/gpt-6.3-astra`，`sciuq-literature` → `deepseek/deepseek-flash`，`sciuq-verification` → `deepseek/deepseek-flash#high`，`sciuq-reviewer` → `deepseek/deepseek-flash#high`，`sciuq-crosscheck` → `google/gemini-4-neon#high`。
   - `sciuq-verification` 权限：新增精确无通配符命令 `pytest tests/verification/active` 与 `compileall -q tests/verification/active`，并在 `edit: tests/verification/* -> allow` 后追加 `tests/verification/archive/* -> deny` 与 `tests/verification/*.orig -> deny` 只读保护。
3. **测试目录物理分层与基线验证**（`sciuq-verification`，记录见 [UQ-WORKFLOW-r2-archive.md](../../docs/verification/UQ-WORKFLOW-r2-archive.md)）：
   - 新建 `tests/verification/active/README.md` 与 `tests/verification/archive/README.md`；
   - 无损移入 `tests/verification/archive/`（移动前后 SHA-256 逐件一致）：`test_uq_attr_01_r1.py`、`test_uq_sample_01_r4.py`、`evidence_uq_sample_01_r4_ver02.py.orig`、`test_uq_sample_01_r4_ver04.py`；
   - 保留 6 份已通过基线测试在 `tests/verification/` 根目录原路径不动（保护 `Path(__file__).resolve().parents[2]`）。
   - `.venv/Scripts/python.exe -m pytest tests/verification`（执行 1 次）：**272/272 全部通过，退出码 0（22.00s）**。
   - `.venv/Scripts/python.exe -m pytest ai_research`（执行 1 次）：**29 passed / 5 failed**（`test_permissions.py` 8/8、`test_plan_study.py` 7/7 均通过；5 项失败均在 `test_check_models.py`，对应旧脚本硬编码限制）。
4. **跨厂商独立 DELTA 审查与即时闭环**（`sciuq-reviewer`，`google/gemini-4-neon#high`，[审查意见](../../research/reviews/UQ-WORKFLOW-r2.md)）：
   - 审稿人检出关键阻断 **B1**（`py_compile .../*.py` 含 `*` 通配符存在壳命令注入风险且 Windows PowerShell 不展开）及 **M2/M3/M4/m1** 缺口；
   - 已当场修复全部可写范围内的审查项：用无通配符精确命令 `compileall -q tests/verification/active` 替代 `py_compile *.py`；在 `opencode.json` 追加 `archive/*` 与 `*.orig` 的 `edit: deny`；明确 `compileall` 仅查语法、补充主卡盲验隔离区与 `AGENTS.md` 唯一修复规则；消除 `README.md` 与 `UQ-REVIEW-ROUTING-r2.md` 的旧表述冲突。

## 2. 需由人工同步的受保护文件（不在 Agent 写权限内）

完整精确修改说明与可直接复制的代码块已整理至 [UQ-WORKFLOW-r2-MANUAL-SYNC.md](../../research/briefs/UQ-WORKFLOW-r2-MANUAL-SYNC.md)。因 Gemini 4 仍仅绑定给 `sciuq-crosscheck`，`ai_research/check_models.py` 与 `AGENTS.md` **无需修改**；仅需外部同步以下 4 份文件：

1. `ai_research/test_check_models.py`（必改，L79–90 更新默认模型表）
2. `ai_research/test_permissions.py`（建议同步，补充 `active` 命令与 `archive/*`、`*.orig` 只读断言）
3. `ai_research/OPENCode_SETUP.md`（建议同步，§2 模型表与 §5 权限/命令说明）
4. `ai_research/README.md`（建议同步，L5 补充 `reviewer` 使用 DeepSeek Flash）
