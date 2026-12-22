# SciUQ 归档索引｜仅在追溯时打开

[返回当前研究入口](../README.md) · 2026-12-21 · 历史记录不是当前指令，归档不代表验收。同任务、输入、范围、版次一致才复用证据。

## 按问题找原件

| 要核对什么 | 首选材料 | 何时再向下查 |
|---|---|---|
| 不同目标为什么会给出不同排序？ | [MULTI r2 §3–4](../../specifications/UQ-MULTI-01-r2.md) | 复现解析软件才看[运行归档](../UQ-MULTI-01-r2-archive.md)。零相关不能推出独立。 |
| 同预算下估计精度、发现能力有何差别？ | [SAMPLE-01 r1 §§1–4](../UQ-SAMPLE-01-r1.md) | 要推导才查[数学稿](../../mathematics/UQ-SAMPLE-01-r1.md)或[统计稿](../../statistics/UQ-SAMPLE-01-r1.md)。 |
| 正式实验到底做了什么？ | [r2 阶段摘要 §§1–2](../UQ-SAMPLE-01-r2-progress01.md) | 只核预算查[总账](../../../examples/UQ-SAMPLE-01-r2-dev01/ledger.json)；逐批复算才查摘要数据。摘要不能恢复全部原始行。 |
| 零次命中怎么解读？ | [SAMPLE-02 r1 §§1–3](../UQ-SAMPLE-02-r1.md) | 不等权分层查[统计专项](../../statistics/UQ-SAMPLE-02-r1.md)，文献原文核对程度查[来源边界](../../literature/UQ-SAMPLE-02-r1.md)。 |
| 命中之后或多个事件呢？ | [SAMPLE-02 r2 报告](../UQ-SAMPLE-02-r2.md) | [联合覆盖反例](../../statistics/UQ-SAMPLE-02-r2.md)针对预选事件，单项 95% 不自动同时覆盖。纸面推导不是软件实测。 |
| 旧路线中哪些已停止？ | ATTR 已结题，不列待办；[PI 旧提案](../UQ-PI-01-r1.md)未实施 | 不把旧稿的模型修正、校准或决策引擎设想带入现行范围。 |

## 软件记录只按版本查，不按年份通读

| SAMPLE-01 版本 | 对应问题 | 选择一个入口 |
|---|---|---|
| r2 | 唯一正式实验、原始定义 | [原规格](../../specifications/UQ-SAMPLE-01-r2.md) · [实测与限制](../UQ-SAMPLE-01-r2-dev01.md) |
| r3 | 字段证据层级、缺行、配对冲突 | [规格 §§3–5](../../specifications/UQ-SAMPLE-01-r3.md) · [终审](../../reviews/UQ-SAMPLE-01-r3-dev01-fix01.md) |
| r4 dev01 | 同组重复配对成员与另一组描述 | [行为增量 §2](../../specifications/UQ-SAMPLE-01-r4.md) · [授权](../../../ai_research/runs/UQ-SAMPLE-01-r4-dev01.md) · [首轮结论](../UQ-SAMPLE-01-r4-dev01.md) |
| r4 ver02 | 收集中断及未执行的静态问题 | [执行记录 §3](../../../docs/verification/UQ-SAMPLE-01-r4-ver02.md) · [负责人勘误 §§2–3](../UQ-SAMPLE-01-r4-ver02.md) · [授权及停止点](../../../ai_research/runs/UQ-SAMPLE-01-r4-ver02.md) |

**原位保存**：仍被引用的基线、签批依据、首败、修正、复测及审查分别留在原目录。旧阶段摘要中的接续建议不再排入当前队列。`docs/algorithms/` 看实现说明，`docs/verification/` 看参照或实测，`research/reviews/` 看独立意见，`ai_research/runs/` 看授权与命令。只查指定任务号和版本；原始输出与摘要不一致时保留差异。

## 已移入 archive 的五份旧稿

下列文件均在原目录下增加 `archive/` 一级，文件名不变。旧记录中的纯文本路径仍指当时位置。两篇初稿只调整相对链接层级。

- 旧方向：`UQ-ATTR-ROADMAP-r1.md` 的[任务单](../../briefs/archive/UQ-ATTR-ROADMAP-r1.md)、[路线稿](UQ-ATTR-ROADMAP-r1.md)、[当时记录](../../../ai_research/runs/archive/UQ-ATTR-ROADMAP-r1.md)。
- 历史提案：[ATTR r1 初稿](UQ-ATTR-01-r1.md)、[MULTI r1 初稿](UQ-MULTI-01-r1.md)。原版数学规格仍在 `research/specifications/`，不以初稿代替。
