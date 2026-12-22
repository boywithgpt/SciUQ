# UQ-SAMPLE-01-r4-ver02｜独立验证专项运行记录

2026-12-21。用户在本对话中明确：“批准 r4-ver02 独立验证专项修订，先把独立验证搞完”。对应 [ver02 原提案全文](../../research/specifications/UQ-SAMPLE-01-r4-ver02.md)及所引 r4、r3、r2 不变验收基线。保留提案原文。仅授权新增独立参照、验证文件、验证记录和分别保存的任务、运行、审查、综合记录；一次指定目录验证，无自动重试。非实现修正，无正式实验或 SAMPLE-02 执行授权。

开工核查：`git branch --show-current` 为 `codex/research/uq-sample-01`，`git status --short --branch` 显示跟踪同名 origin；已有 `ai_research/OPENCode_SETUP.md`、`ai_research/README.md`、`ai_research/check_models.py`、`ai_research/test_check_models.py`、`opencode.json` 的修改，以及 r4-dev01 本地未跟踪的源码、两套测试与材料及 ver02 规格。保留原样，不能仅凭远端检出复现。原开发单测与首次验证仍以 [r4-dev01](UQ-SAMPLE-01-r4-dev01.md) 为证，不重做开发或修改首次失败文件。

交接：[本次无答案简报](../../research/briefs/UQ-SAMPLE-01-r4-ver02.md)及其无答案基线。独立验证者先留存推导再接触实现，确认信任边界后仅运行 `.venv/Scripts/python.exe -m pytest tests/verification`。不提供先前结果、第二意见或拟议答案。首次文件会被目录再次收集，按实际结果分列。

## 步骤中断与续作

验证者首次交接已保存[参照初稿及读取接口后的说明](../../docs/verification/UQ-SAMPLE-01-r4-ver02-reference.md)，已编写验证草稿，自报另做过 `py_compile` 静态编译检查；这不是批准的目录验证，也不是任何测试通过证据。交接时步骤用尽，pytest 执行次数为 0，结果记录尚未写。仅请原角色续完静态核对、定稿、一次目录运行和结果文件，重申双行批按每行 X、Z 完整有放回有序笛卡尔积构造；未传旧结果或数值答案。

负责人对已交接的初始参照做纸面对照，保留原件：第 119–120 行漏掉 m=2 的第二个幅值。按 `(2l+1)/(2m)`，l=0、1，故每坐标四值、每行 16 种输入，双行应有 256 个有序批，不是 16 批。第 25–32、175–186 行部分状态文字与逐项合同有出入（对齐矛盾、坐标冲突、非法权重、奇数预算、缺行与丢键须分开）；P 系列不派生 T 事件；第 83 行求和中 s=0 项不应乘尾带概率。第 106、196 行的批内与批间方差混淆已于接触实现后在第 211 行澄清。以上只涉及参照原文，不预判实际断言与运行结果。

## 唯一目录运行：收集中断

验证者续作定稿后报告运行一次 `.venv/Scripts/python.exe -m pytest tests/verification`。Windows、Python 3.13.0、pytest 9.2.0、pluggy 1.7.0。`collected 156 items / 1 error`，ver02 文件第 22 行 `ModuleNotFoundError: No module named 'sciuq'`，`Interrupted: 1 error during collection`，0.63 秒。工具报告状态 1，未直接取得 pytest 子进程退出码。再次因步骤上限中止时仅缺结果文件，由同一角色续交[验证执行记录](../../docs/verification/UQ-SAMPLE-01-r4-ver02.md)，没有重启目录验证。验证者另报告做过语法编译，不是套件运行，也不能检查包解析与断言。

ver02、首轮 r4、其余文件均未执行任何测试项；未实际重放首批或复算历史摘要。旧题只计数量。原测试及本次报错文件均保留，不修环境、不重试。负责人核实新文件与工作区的包路径差异、实际网格代码与验证记录不一致，见[综合报告](../../research/reports/UQ-SAMPLE-01-r4-ver02.md)。已交独立技术审查。

## 续办与停止点

独立审稿角色返回 `ChatGPT usage limit reached`，没有审稿正文或文件；这不是回复截断，不盲重试、不换模型。用户要求“继续”后重新检查 `git branch --show-current` 和 `git status --short --branch`，仍为原主题分支；既有五项修改与本地新增研究材料仍在。仅继续静态核对并补[综合报告 §§3–4](../../research/reports/UQ-SAMPLE-01-r4-ver02.md)，另存[待决验证方案](../../research/specifications/UQ-SAMPLE-01-r4-ver03.md)。没有追加 pytest 或其他数值运行，未修改或移动任何受审文件。ver02 收集失败、独立审查受阻，未验收。未暂存、提交、推送、合并或发布。
