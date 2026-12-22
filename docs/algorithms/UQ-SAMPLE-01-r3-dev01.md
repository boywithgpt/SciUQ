# UQ-SAMPLE-01-r3-dev01｜异常记录下的有限样本传播（开发草案）

## 实现前登记

2026-12-18，[人工批准记录](../../ai_research/runs/UQ-SAMPLE-01-r3-dev01.md)
对应 [r3 全文](../../research/specifications/UQ-SAMPLE-01-r3.md) 与
[r2 不变基线](../../research/specifications/UQ-SAMPLE-01-r2.md)。用途为合成软件核对，
不是科学验收。独立分支 `codex/research/uq-sample-01`，未提交。只新增版本入口、
开发测试和本记录。本角色不执行独立验证、正式实验或发布。

共用记录：仅 `simulation`，单位 1，一次确定性标量原值 Y，无历程、时空提取、
位置转换、插值或平均。P-v1：P0=X²、P1=X²+XZ，支持 [0,1]、[−1/4,2]；
T-v1：A、B 为 X²+2·1{|Z|>1−q}，q 分别 1/100、1/25，支持 [0,1]∪[2,3]。
组内 X、Z 独立均匀于 [−1,1] 或按 r2 §3.3 各自取等概率符号与中点幅值，
有放回；m=32、100，m=2 仅 P0 枚举。非网格夹具不充作实验。
I 固定组；M 每次先抽组，均以实现为 iid 单位。S 每组 k=N/2 个独立实现，
组间独立；C 每对共用 X、Z，以 k 对为单位，按批号、实现键、配对键记录。
T 总体互斥完备，题设 P(A)=1/2 或 9/10，非由行数推断。仅计入给定输入、
组别、有限抽样和离散律差异；未计求解器误差、算法噪声、模型偏差、测量、
代理误差。无实际数据、校准、训练或留出。依据是题设和有界变量的代数推导，
见 r2 §§1–5；本次无新增原始文献，DOI/页码缺失。

分项登记（不报告区间或联合覆盖）：

|对象|估计、参照与失效边界|
|---|---|
|Y、J1、J2 的均值|后两者仅 T，同实现键严格大于 3/2、9/4。I 条件、M 直接平均；S/C 条件及按 w 的总体。均值精度与输出方差分开，独立样本方差分母 n−1，配对协方差分母 k−1。|
|B−A|仅 S/C，两组均值之差；精度中减两倍协方差，S 按设计为零。点值不用 w，C 丢键不估配对精度。|
|输出方差 V|I/M、组内用样本方差；理论精度用同律四阶中心矩。S/C 总体按 r2 §3.2 两式核对，负修正保留，理论 W(V) 和相应理论 MSE 不适用。少于两个单位不造样本精度。|
|事件全漏|计数与概率解释分开；条件、M 用二项零项，S 乘两组，C 用 B 的 k 次零项。解释仅对有效全漏。单位/支持、依赖及配对矛盾按 r3 §§2–3 阻断，原始可用描述不作为推断。|
|误差与重复精度|分别对连续与网格目标，网格偏差=网格−连续，理论 MSE=网格 W+偏差²。每项按计划 R≥2 核有效数，完整才给 H 平均及离均差平方和/[R(R−1)]；缺失不补、不重采样。|

预定 r3 §4 八组及 r2 §6 全部子例，含原点矩、完整有序枚举、两网格全设计、
错配和对齐反例、R=2、固定 11 首批和历史 33 格只读检查。预算与种子按 r2 §5；
无新增正式求值预算。按项精确整数/分数及元数据、状态、标记、禁返核对，
无浮点容差、排名或收敛通过线。失败保留现场，不修复重试。独立证据另由验证者出具。

## 环境、工作区与复现入口

工作目录 `<repo>`。编辑前一条 PowerShell 调用
`git branch --show-current; git status --short --branch` 的输出如下，旧文件均保留：

```text
codex/research/uq-sample-01
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
?? ai_research/runs/UQ-SAMPLE-01-r2-dev01.md
?? ai_research/runs/UQ-SAMPLE-01-r2-progress01.md
?? ai_research/runs/UQ-SAMPLE-01-r3-dev01.md
?? ai_research/runs/UQ-SAMPLE-01-r3.md
?? docs/algorithms/UQ-SAMPLE-01-r2-dev01-fix01.md
?? docs/algorithms/UQ-SAMPLE-01-r2-dev01.md
?? docs/verification/UQ-SAMPLE-01-r2-dev01-fix01-reference.md
?? docs/verification/UQ-SAMPLE-01-r2-dev01-fix01.md
?? docs/verification/UQ-SAMPLE-01-r2-dev01-reference.md
?? docs/verification/UQ-SAMPLE-01-r2-dev01.md
?? examples/UQ-SAMPLE-01-r2-dev01-not-run.csv
?? examples/UQ-SAMPLE-01-r2-dev01/
?? examples/uq_sample_01_r2.py
?? research/briefs/UQ-SAMPLE-01-r2-verification-dev01.md
?? research/briefs/UQ-SAMPLE-01-r3-verification-dev01.md
?? research/briefs/UQ-SAMPLE-01-r3.md
?? research/briefs/UQ-SAMPLE-02-r1.md
?? research/literature/UQ-SAMPLE-02-r1.md
?? research/reports/UQ-SAMPLE-01-r2-dev01.md
?? research/reports/UQ-SAMPLE-01-r2-progress01.md
?? research/reports/UQ-SAMPLE-01-r3.md
?? research/reviews/UQ-SAMPLE-01-r2-dev01-fix01.md
?? research/specifications/UQ-SAMPLE-01-r3.md
?? research/specifications/UQ-SAMPLE-02-r1.md
?? src/sciuq/sample.py
?? tests/unit/test_uq_sample_01_r2.py
?? tests/verification/test_uq_sample_01_r2.py
```

可信性检查：本地 `.venv/pyvenv.cfg` 为 Python 3.13.0，系统 site-packages 禁用，
已装 pytest 9.2.0。检查目录、测试导入、文件操作及依赖，未见额外 conftest、
不可信执行或网络钩子。查找 `pyproject.toml` 返回 `File not found: pyproject.toml`，
根目录亦未列出，无需该文件。旧单测的本地合成资料读取和固定重放不调用正式实验入口。
新单测只读旧清单、两份源码摘要和既有 JSON/JSONL；不导入旧实验驱动。无需安装依赖。

[新入口](../../src/sciuq/sample_r3.py) 运行只用标准库与只读 r2 数据结构、常量、
域检查、精确算术和模型规则；不调用 r2 批处理管线。`Plan` 与 `Batch` 参数顺序兼容
r2，另有版本和抽取流；`Row`、`Failure` 不变。`cell(i,j)`、`seed_for(i,j,r)`、
`generate(plan,seed,r=0)` 返回计划、种子与含 `draws` 的批（拒绝生成时返回空值项）。
`reference(plan)` 按指定律，`targets(plan)` 分 `continuous/grid/decomposition`。
`summarize(batch)` 提供 `metadata/counts/failures/pairs/items`，`scope.metric` 索引；
`pop.desc.Y` 是等行描述，`pop.Y` 才是按设计的总体点估计。合法组内描述和仅描述的 K
标 `DESCRIPTIVE_ONLY`，`desc.Y` 使用原标签。C 纯丢键时 `pop.zero.J*` 在样本层记录事实，
对照层另查 `pair.n`。`compare(summary, laws=None)` 返回带批身份的 H；
`repeat(plan, {批号: H 或失败字符串}, planned=R)` 以缺号表示未执行，
`series[指标][批号]` 保留具体状态及原因，`available` 分项计数，`items` 给平均与 MCSE²。
只接受同版同计划的贡献；移除字段不替换数值。非网格夹具的网格项显式缺证。

[开发测试](../../tests/unit/test_uq_sample_01_r3.py) 只经 r3 公开接口测试新版。
保留同一工作区的未跟踪 r2 源码及历史资料是复现前提；仅检出远端分支不足。
复现命令为仓库根目录下 `.venv/Scripts/python.exe -m pytest tests/unit`，
仅在授权下运行一次。首批 `i=0…10,j=r=0`，其余种子只核计划编号：
`1700000+10000*i+1000*j+r`。每首批 100 行，C 50 对，其余各 100 单位；
局部 `random.Random` 不作为独立性证明。

## 完成后追加｜2026-12-18 开发单测

前段因执行步数限制中断时单测执行次数为 0。本次续接仅执行下列命令一次。
退出状态：成功（按 pytest 全通过及工具正常返回判定为 0；工具未另打印数字退出码）。
实际输出：

```text
.venv/Scripts/python.exe -m pytest tests/unit
============================= test session starts =============================
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <repo>
collected 174 items

tests\unit\test_uq_attr_01.py .............                              [  7%]
tests\unit\test_uq_multi_01_r2.py ...................................... [ 29%]
.............................................                            [ 55%]
tests\unit\test_uq_sample_01_r2.py ............................          [ 71%]
tests\unit\test_uq_sample_01_r3.py ..................................... [ 92%]
.............                                                            [100%]

============================= 174 passed in 2.52s =============================
```

收集 174 项、通过 174 项；其中 r3 开发单测 50 项，其他 124 项不算 r3 证据。
无失败、错误、跳过或断言中断；未发现预定开发测试未收集。下表按测试函数及
参数化项归组，跨组断言不重复计数；是实际执行的断言范围，不是代码覆盖率测量。

|组（项数）|本次执行的开发断言与限定|
|---|---|
|①（6）|I 四条件、M 双权重各查 n=2、100、400。原点矩构造 Y 均值、V、四阶中心矩、两种理论精度；n=2 另展开差平方及其平方。查输出方差不变、均值抽样方差缩至 1/4 和指定锚点。|
|②（7）|P0 三行、重排、常数、单条、禁返 T 事件；m=2 独立单批 16 行及 256 个有序双行批（16 个对角），逐批查均值、样本方差、均值估计方差及汇总分布与矩。M、N=100 的 9/10 与 18/20；浮点、布尔、字符串、十进制及非法索引等拒绝。|
|③（4）|A/B 阈值等号、嵌套事件、全漏全中、连续 I/M 漏尾概率。m=100/32 正负最小幅值及同值异键两行，J1/J2 核至对照和 R=2，分别为 `SAMPLING_ZERO`、`GRID_EXCLUSION`；零指示均值 1、MCSE² 0，连续误差仍非零。另查空集、未知和不可能记录诊断。|
|④（6）|连续 N=100，M/S/C 双权重，Y、两事件的总体、独立单位数、理论精度、漏尾；S/C 另查 B−A、协方差与差值精度，C 用共同输入尾带差矩。核对误用等配额的两项偏差。|
|⑤（4）|S/C 双权重 F4，按键倒序 B，核对组内、等行描述、加权总体、B−A、协方差、精度、两种总体方差表达式；C 逐对和差、S 设计零及负修正 −89/128 与标记。|
|⑥（1）|循环完整执行 20 个理论计划。连续原点矩及两网格有符号输入枚举、组别与共用输入差矩核对各律、漏尾和特殊锚点；计数断言为 160 项偏差、152 项理论 MSE、8 项 S/C 总体 V 理论 MSE 禁返。不是正式实验。|
|⑦（18）|7a S/C 缺 B 一行、整组及原各 50 缺 B；7b 撤权重、来源、设计及依据，分组已知冲突/未知，单组 M 与删行，k=1、选择性失败；7c/d 错配全漏、部分命中、全中，叠加缺权重、丢键及非法 Y；7e 四种设计的正常与 kg、支持冲突、单位或支持未知；7f 完整、丢键与无权重。另查 F4 错配、重复键、非法域、依赖、S 共享、范围外目标。检查计划/实际、原单位描述、事件及推断禁返、原因、标记和 H。|
|⑧（4，另含⑦跨组断言）|核 3300 个种子与预算、M 整数边界、全局状态，仅重放 11 个 j=r=0 首批的整数流、行、键、配对、统计与 H，i=7、9 分核行均值及总体均值。P0 两批、失败、未执行、缺字段及跨版本、计划、网格、权重、流与字段替换拒绝。⑦内 R=2 另核缺失与完整、冲突与合法、双冲突、双有效全漏、双已知对齐异常，逐项核有效数、明细、均值和 MCSE² 或禁返。历史只读检查通过，见下。|

历史核查：两份 r2 源文件 SHA-256 与旧清单一致；核对 33 格计划、3300 条启动及批摘要、
种子、完成/失败/未执行、单位数、诊断、两律与分解，从已存批统计核算 H，再从每格
100 条 H 重算平均及 MCSE²。历史总账为完成 2,310,000 次、2,100,000 个设计独立单位，
失败及未执行均 0，负修正 183 次，单组 M 0 次。旧资料无本次发现的缺件或摘要差异。
这是摘要和代数一致性核查，不是从全部历史原始行重建或独立重算所有样本协方差。

缺口与停止点：本次未发现因失败或跳过而未执行的开发子例；未作逐行覆盖率测量，
也未穷举预定夹具以外的异常组合。开发者已接触规格数值、r2 代码和历史材料，
不能替代独立推导、独立验证与技术审查；这些阶段和人工决定仍待另行记录。
本次新增正式求值 0，未运行实验入口、修复或复测。无物理适用性、外推或科学验收结论。
