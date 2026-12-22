# UQ-SAMPLE-01-r4-dev01｜授权与执行记录

2026-12-21。用户在本对话中回复上次呈交的 [r4 限定修订规格](../../research/specifications/UQ-SAMPLE-01-r4.md)：“批准 r4 限定软件修订规格及其全部预定测试，继续进行下一步实验”。适用版本为 2026-12-18 提案全文、所引 [r3](../../research/specifications/UQ-SAMPLE-01-r3.md) 与 [r2](../../research/specifications/UQ-SAMPLE-01-r2.md) 不变基线、独立主题分支、新入口、八组所有子例及 r4 增量、开发单测、独立验证与技术审查。保留审批前的提案原件，授权以本次用户决定为准。

本轮“实验”限确定性合成夹具、数学枚举、既定 11 个首批重放与历史 33 格只读核查。新增正式求值预算为零。不运行实验入口，不覆盖旧证据，不包括 SAMPLE-02 数值开发、实际求解器、配置修改或科学验收。

开始时 `git branch --show-current` 为 `codex/research/uq-sample-01`，`git status --short --branch` 显示此独立主题分支跟踪同名 origin。已有 `ai_research/OPENCode_SETUP.md`、`ai_research/README.md`、`ai_research/check_models.py`、`ai_research/test_check_models.py`、`opencode.json` 修改，保留不动，未见原数值源码、测试、实验或规格的工作区修改。只使用项目指定的数值测试目录，不运行配置测试，遇到不可信更改停止。依次开发、独立验证、终审。仅对可复现的实现缺陷允许一次限定开发修正和一次独立复测，保留首次结果，不改判据。

## 开发与交接

开发者记录的起点为 `cfbb60d595644c8138142134d301bd78a68a7d60`，另有新增工作区文件，见[开发记录第 36–77 行](../../docs/algorithms/UQ-SAMPLE-01-r4-dev01.md)。首次 `.venv/Scripts/python.exe -m pytest tests/unit` 收集 228、通过 228，r4 54/54，6.88 秒，无跳过、失败或中断，未另显示数字退出码。未使用修正额度。负责人静态对照新增入口与单测，见[综合报告](../../research/reports/UQ-SAMPLE-01-r4-dev01.md)。

开发返回后按[无答案输入简报](../../research/briefs/UQ-SAMPLE-01-r4-verification-dev01.md)及其两份基线交给独立验证者，要求先保存参照，未传开发答案或测试结果。仅由验证者运行批准的验证命令。

## 独立验证第一次交接（测试尚未执行）

原验证者报告达到步骤上限；已先保存[独立初始参照](../../docs/verification/UQ-SAMPLE-01-r4-dev01-reference.md)，后查看接口，报告只读复核历史 33 格的 1557 对 H 汇总数值。此为角色报告，非 pytest 输出。此时尚未创建 r4 验证文件、未运行验证命令、无实测通过或失败结论。只请同角色续完缺失部分，保留原文与勘误时序，不属于复测。

负责人核对初稿第 24、198、229 行对单个有效贡献的解释，与 r2 输入简报第 33 行、r3 规格 §3.3 及 r4 §2 不一致。另见初稿第 152–153、162、236、259–260 行 P 系列事件越出题设；第 187–194、206、210、214 行须区分丢键后的边际点估计、分组完备性、奇数配额、未知与不支持的权重、配对冲突优先级等。应以原批准定义逐项核对正式验证断言；不能把上述初稿问题当作已观测的软件失败。未向验证者传递拟议答案。

## 首次独立验证

同角色续完[参照末尾勘误](../../docs/verification/UQ-SAMPLE-01-r4-dev01-reference.md)、[验证测试](../../tests/verification/test_uq_sample_01_r4.py)与[实测记录](../../docs/verification/UQ-SAMPLE-01-r4-dev01.md)。`.venv/Scripts/python.exe -m pytest tests/verification` 唯一一次运行：156 收集，151 通过、5 失败、0 跳过，退出 1，6.02 秒；本题 9/13 通过，4 个函数中断。负责人复核见[综合报告 §§3–4](../../research/reports/UQ-SAMPLE-01-r4-dev01.md)。未见四处中断构成可复现的实现缺陷，未调度开发修正或复测，已交独立审稿。核查 `git branch --show-current`、`git status --short --branch` 仍为原主题分支、原五项配置改动及本题新增工作区文件。

## 最终审查与停止

[独立审查](../../research/reviews/UQ-SAMPLE-01-r4-dev01.md)建议 `revise`，与负责人核查一致。已补[综合报告 §5](../../research/reports/UQ-SAMPLE-01-r4-dev01.md)。终审未执行新测试。原实现修正及复测条件未触发，无自动重跑授权。末次分支、状态核对见原主题分支，五项既有修改仍在，r4 新增文件含审查均为本地未跟踪文件；未暂存、提交、推送、合并或发布。后续仅提出独立验证修订，尚未执行。
