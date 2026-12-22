# UQ-WORKFLOW-r1｜研究与验证工作流修订记录

2026-12-22 · 用户在复盘 SAMPLE-01 r4 多次验证受阻后明确要求“先按你说的修正整个工作流”，并随后指示“继续往下干”。本次仅修订项目协作规则、交接模板、OpenCode 角色/命令提示词与研究入口；不修改数值代码、冻结测试、历史实验或任何既定科学验收判据，不启动 ver05。

## 1. 分支与工作区状态

- `git branch --show-current`：`codex/research/uq-sample-01`
- `git status --short --branch`：关联 `origin/codex/research/uq-sample-01`，保留工作区既有配置修改、归档记录及未跟踪的 r4 源码、测试与文档；未暂存、提交、推送或合并。

## 2. 本次实际修改

1. 新增 [工作流规则 r1](../../research/briefs/UQ-WORKFLOW-r1.md)：
   - 按主张与证据层级（L1 数学 / L2 数值 / L3 软件 / L4 物理适用性）分别跟踪状态；独立 L1 理论不再被无关 L3 软件问题阻塞，存在实质或不明 L3 依赖的主张仍阻断。
   - 研究验证拆分为 `PREPARE`（只准备、盲推与映射，不运行）、`PRECHECK`（独立静审 + 负责人逐项核销阻断，默认 `HOLD`，本轮即停）、`RUN`（仅在后续另一次请求中凭既有匹配 `READY`、精确人批、身份/可信性与剩余预算另发无答案只执行单，执行中不改测试）、`FINAL`（执行后独立终审与失败分类报告）。
   - 失败按数学分歧、验证断言错误、可复现实现缺陷、环境/收集/工具中断、证据缺失/流程偏差分类；保留全部历史失败与目录退出状态，不删旧测试、不筛掉失败、不自动开新版本重试。
2. 新增 [分阶段工作单](../../research/briefs/UQ-WORKFLOW-CARD-r1.md)：按阶段隔离负责人记录、无答案 PREPARE、审稿人/负责人 PRECHECK 核销、RUN 只执行单和 FINAL 报告，空白默认 `HOLD`。
3. 更新根目录 [opencode.json](../../opencode.json)：同步 `sciuq-director`、`sciuq-verification`、`sciuq-reviewer` 的 `system` 提示词，以及 `uq-auto`、`uq-research`、`uq-develop`、`uq-review`、`uq-report` 的命令模板。保留全部模型绑定、权限规则、步数上限、`/uq-smoke`、`/uq-gemini` 与 `/uq-study`。
4. 更新 [研究入口](../../research/reports/README.md)：接入新工作流与工作单链接，明确独立理论可先推进、受影响软件结论仍受阻、不自动启动 ver05。

## 3. 核查结果与受阻项

- **离线配置测试（已通过）**：由 `sciuq-verification` 独立执行一次 `.venv/Scripts/python.exe -m pytest ai_research`（非研究验证套件）。Windows，Python 3.13.0，pytest 9.2.0，pluggy 1.7.0；收集 `34`，通过 `34`，失败 `0`，跳过 `0`，耗时 `2.47s`，退出状态 `0`。未重试，未运行 `tests/verification` 或 `tests/unit`。此检查仅覆盖模型配置、权限规则与研究清单脚本测试，不证明提示词路由语义或研究软件正确性。
- **独立 DELTA 审查（受阻，未完成）**：已按默认配置（`sciuq-reviewer`，`openai/gpt-6.2-astra#high`）发起 DELTA 审查，返回 `ChatGPT usage limit reached`。未静默换模型、未盲目重试，也未用 DOC-CHECK 或 Gemini 替代。`research/reviews/UQ-WORKFLOW-r1.md` 尚未生成。
- **权限边界与未同步文档**：`AGENTS.md`、`ai_research/OPENCode_SETUP.md`、`ai_research/README.md` 与 `ai_research/test_permissions.py` 不在负责人可写范围内，保持原样；`AGENTS.md` 仍是最高项目规则，`UQ-WORKFLOW-r1` 在其框架内细化验证与交接门控。如需同步说明文档或补充提示词测试，需人工另行确认或修改。
