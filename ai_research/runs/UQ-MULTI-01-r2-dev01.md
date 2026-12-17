# UQ-MULTI-01-r2-dev01｜开发与独立验证记录

2026-12-17，当前会话中紧接 r2 完成通知的用户原话：“我批准 r2 完整规格、八组修订后的验收判据及独立开发分支，进行下一步研究”。所指为 [UQ-MULTI-01-r2 完整规格](../../research/specifications/UQ-MULTI-01-r2.md)和 §5 全部八组、子例及精确判据，进入开发、独立验证和技术审查。规格原件保留起草时状态，此处另记后续授权。不是科学验收、提交、发布授权。

起点 `codex/gemini-4-neon`。额外含版本与分支枚举的组合查询被拒绝，未再尝试；改用指南许可的 `git branch --show-current`、`git status --short --branch` 分别检查。`git switch -c agent/sciuq-updates` 因本地同名分支已存在退出 1；未强制创建或重置，使用 `git switch agent/sciuq-updates` 成功切至既有独立开发分支。复查确认跟踪同名 origin 分支，无已跟踪改动；切换前后都有相同九份未跟踪的 UQ-MULTI-01 r1/r2 研究文档，保留。未取得提交哈希，以任务修订、分支和实际文件标明范围。

计划：原规格不改。开发与单测 → 独立无答案推导、验证 → 必要时仅一轮针对实现缺陷的修正与独立复测 → 最终技术审查。既往测试和失败证据原样保留，不把合成数学基准解释为工程有效性验证。

## 开发交付

开发角色新增 [multi.py](../../src/sciuq/multi.py)、[开发测试](../../tests/unit/test_uq_multi_01_r2.py)和[算法记录](../../docs/algorithms/UQ-MULTI-01-r2-dev01.md)。记录显示 Windows、Python 3.13.0、pytest 9.2.0，`.venv/Scripts/python.exe -m pytest tests/unit` 一次，95 项通过（原 13，本题 82），失败、跳过均 0，耗时 0.23 s。负责人核对接口与记录，未另行运行。`evaluate` 显式指定 `law="r2"`，`conditional_quantiles` 计算给定输入点的两条条件规则。开发者已知预期，故单测不代替验证。

随后向独立验证角色发送[不含参照答案的题目](../../research/briefs/UQ-MULTI-01-r2-verification-dev01.md)和路径。按要求先独立推导，再查接口；任务下发时未转交开发实测结果。

## 验证交付

验证角色报告先保存[初始参照](../../docs/verification/UQ-MULTI-01-r2-dev01-reference.md)，后读接口、写[验证测试](../../tests/verification/test_uq_multi_01_r2.py)。[实测记录](../../docs/verification/UQ-MULTI-01-r2-dev01.md)：`.venv/Scripts/python.exe -m pytest tests/verification` 一次，98 项收集、97 通过、1 失败、0 跳过，退出码 1，0.24 s。本题 56/56；旧题 41/42。旧断言失败位于 `test_uq_attr_01_r1.py:387`，非 r2 实现失败。记录列出基线 HEAD `16ce4d2d528e169374f29d04a2f8d3cb5a800548`；不能据此还原未提交的本次文件。未重试。

第 7 组初始参照第 235–237 行把物理响应、未来观测、第三个归因输入记为 `INCOMPATIBLE`，实际断言使用 `OUT_OF_SCOPE`，与批准的 §2.2、§5 组 7 一致。验证记录第 118 行披露此差异；保留初稿，不将这三条算作与初始参照盲核一致。另注意参照第 229 行：严格事件 Y>3 为空集，不是非空的边界零测集，概率仍为零。未改变规格、测试或原始参照。

## 首次技术审查与修正范围

[独立技术审查](../../research/reviews/UQ-MULTI-01-r2-dev01.md)建议 `revise`。八组列名子例未见数值偏差，但存在 §2.2 状态优先级缺陷。初版 `src/sciuq/multi.py:141–144,352–366` 仅在 `law=="r2"` 时检查依赖；对 L+ 的独立分解请求显式传 r=1/2 且省略 law 时，本已有排除独立性的事实，却会走缺证分支。两条分支都禁止返回数值。此为静态定位，不是首次 pytest 失败。保留原审查，启动唯一一次限定修正；[独立复测题目](../../research/briefs/UQ-MULTI-01-r2-verification-fix01.md)沿用原状态契约和八组判据。未授权修改历史失败或研究标准。

## fix01 开发与最终代码复核

[修正记录](../../docs/algorithms/UQ-MULTI-01-r2-dev01-fix01.md)：同一分支，开发者修正一次，`.venv/Scripts/python.exe -m pytest tests/unit` 一次，96/96（本题 83、旧题 13），0 失败、0 跳过，0.20 s。负责人核对 `src/sciuq/multi.py:141–145,336–367` 和 `tests/unit/test_uq_multi_01_r2.py:357–373`：域和范围检查在前；通过后显式非零 r 不再依赖完整律标记即可判冲突，未经声明不从记录名补 r，零相关本身不足以证明独立。原拒绝路径仍不返回数值和排名。已将无答案复测题目交原验证角色，不转交修正实测值。此为负责人复核，不代表独立审查者撤回首次意见。

## fix01 独立复测与结束

核对[补充判断](../../docs/verification/UQ-MULTI-01-r2-dev01-fix01-reference.md)、[新增测试](../../tests/verification/test_uq_multi_01_r2_fix01.py)及[复测记录](../../docs/verification/UQ-MULTI-01-r2-dev01-fix01.md)。`.venv/Scripts/python.exe -m pytest tests/verification` 复测一次：本题 56+5 项全通过，旧题 41/42，全部 102/103，1 失败、0 跳过，0.18 s，退出码 1，仍是旧 ATTR 第 387 行。四个请求均按原状态契约拒绝且数值、排名显式为空；另核对已声明联合高斯的 L0 正例。未再修复或复测。

最终分别检查 `git branch --show-current`、`git status --short --branch`，仍为 `agent/sciuq-updates`，列出 24 份未跟踪文件（含既有 r1/r2 材料），无已跟踪文件变更。本轮无暂存、提交、推送、合并、发布或额外审计。见[最终报告 §5](../../research/reports/UQ-MULTI-01-r2-dev01.md)。交人工审阅，未作科学验收。
