# UQ-ATTR-01-r1｜开发批次 dev01

2026-12-16。批准依据：本次会话用户在询问 r1 含义后明确表示「我明确批准UQ-ATTR-01-r1 的完整规格和五组测试判据，并使用独立开发分支，继续下一步研究」。对应 `research/specifications/UQ-ATTR-01-r1.md` 原版完整内容（第 1–44 行）与第 4 节五组判据，未改原提案。批准仅覆盖该版合成开发与核查，不含科学验收或发布。

开发前 `git branch --show-current`、`git status --short --branch`：`codex/agent-reasoning-levels`，已存在 ` M opencode.json`、`?? ai_research/runs/`、`?? research/`。`git switch -c agent/sciuq-updates` 成功，复核分支和状态：新分支 `agent/sciuq-updates` 专用于本次任务，保留上述改动。未触碰配置，未暂存、提交或推送。

按序开展开发单测、隔离答案的独立推导与验证、独立审查。仅用通用离散合成例，不使用求解器或外部数据。初始记录不代表任何测试结果。

## 开发首轮

开发角色交付 `src/sciuq/{__init__,discrete,decision}.py`、`examples/uq_attr_01.py`、`tests/unit/test_uq_attr_01.py` 及 [算法记录](../../docs/algorithms/UQ-ATTR-01-r1.md)。据该记录，基线为 `43e20f6211b7d8d03334ea11015a17531e3ccb75`，本批为未提交的工作树变更。Windows、Python 3.13.0、pytest 9.2.0，命令 `.venv/Scripts/python.exe -m pytest tests/unit` 收集 13 项，13 通过，0 失败、0 跳过，0.11 s。示例 `run()` 经单测调用，未单独运行打印入口。

负责人对照原规格阅读离散分析、决策、示例、单测及算法说明。独立验证只下发[去答案任务书](../../research/briefs/UQ-ATTR-01-r1-verification-dev01.md)及必要路径，未提供开发输出或原规格答案。单测不能替代独立核验。

## 独立验证首轮

按[验证记录](../../docs/verification/UQ-ATTR-01-r1.md)，验证角色先保存[独立参照](../../docs/verification/UQ-ATTR-01-r1-reference.md)，再查看接口、编写 [21 项验证](../../tests/verification/test_uq_attr_01_r1.py)。同环境执行一次 `.venv/Scripts/python.exe -m pytest tests/verification`，21 项中 20 通过、1 失败、0 跳过，退出码 1。组 1–5 各通过 7/7、4/4、3/4、3/3、3/3；数量不等于完整覆盖。分支复核仍为 `agent/sciuq-updates`，保留 `opencode.json` 既有改动及新增工作树材料。

失败位置 `test_3_pre_evidence_and_four_cell_strategy_enumeration` 第 387 行：测试内四格枚举得到 27/50，固定参照 123/200。此断言及其后同表断言不调用数值实现。第 390 行另有相同来源的算术问题；该行及其后断言未到达，并非第二项运行失败。验证报告第 81–92 行已保留原始差异与诊断。原批准规格中的损失、证据输入、最优风险和验收判据均未变。

未发现可据此修正数值实现的理由，不触发实现缺陷修复流程。无开发改动、参照改动或复测。已将首轮完整材料送交独立审查。

## 审查后结案状态

[独立审查](../../research/reviews/UQ-ATTR-01-r1-dev01.md)建议 revise。负责人核对首轮参照、执行记录、验证文件和审查意见：验证侧两格算术错误，首个失败后八条断言未到达；另有组 1、2、4 独立覆盖缺口，组 5 只支持离散合成例。保留原始参照、测试及失败；未更改判据、未复跑，未进入科学验收。是否授权独立补证批次交给用户决定，见[批次报告](../../research/reports/UQ-ATTR-01-r1-dev01.md)。
