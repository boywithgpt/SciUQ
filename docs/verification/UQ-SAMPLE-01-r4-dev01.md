# UQ-SAMPLE-01-r4-dev01｜独立验证实际记录

日期：2026-12-21。主题分支：`codex/research/uq-sample-01`（沿用前次核对；工作树已有配置改动未触碰）。本件记录唯一一次按要求执行的验证运行及实际状态；不修改实现、旧证据、旧测试或判据，不重试。

## 实际执行

精确命令（只执行一次，未加参数、未单独试跑、未重试）：

```
.venv/Scripts/python.exe -m pytest tests/verification
```

环境与结果：

- Python 3.13.0，pytest 9.2.0，rootdir `<REPO_ROOT>`
- collected 156 items
- **5 failed, 151 passed, 0 skipped, 0 deselected**（退出码 1，耗时 6.02 s）
- 其中新增 `tests/verification/test_uq_sample_01_r4.py` 含 13 个测试函数：9 个通过、4 个失败。其余套件原有测试中 1 个既有失败（见下）。

## 逐组实际执行到的断言、失败与缺口

### 新增 r4 测试函数清单

| 顺序 | 测试函数 | 实际结果 |
|---|---|---|
| 1 | `test_group1_continuous_moments_and_precision` | 通过 |
| 2 | `test_group2_exact_arithmetic_and_enumeration` | 通过 |
| 3 | `test_group3_strict_events_and_zero_diagnostics` | 通过 |
| 4 | `test_group4_continuous_designs_and_paired_differences` | 通过 |
| 5 | `test_group5_f4_and_independent_s_correction` | **失败**（测试辅助函数用 Python 浮点计算整数事件指标均值/方差；中途终止） |
| 6 | `test_group6_grid_enumeration_and_targets` | 通过 |
| 7 | `test_group7a_b_removals_and_repetitions` | **失败**（测试把批次号 r=2 放进 `planned=2` 的重复计划；中途终止） |
| 8 | `test_group7c_d_f_statuses` | 通过 |
| 9 | `test_group7_duplicate_pair_members` | 通过 |
| 10 | `test_group7e_unit_support_and_events` | **失败**（测试期望 M 组 `zero` 字段为非局部冲突/缺失，实际按状态优先级返回 `OUT_OF_SCOPE` “not a conditional design”；中途终止） |
| 11 | `test_group7_misc_boundaries_and_illegal_inputs` | 通过 |
| 12 | `test_group8_replay_j0r0_and_regression` | **失败**（与第 5 项相同：事件指标样本方差期望被辅助函数转成浮点；中止于 i=2） |
| 13 | `test_group8_repeat_and_historical_33_cells` | 通过 |

### 第 1 组（通过）
- 对 P0、P1、A、B 在 n=2、100、400 的连续参照逐项核对均值、方差、四阶中心矩、均值理论抽样方差、无偏样本方差理论抽样方差；核对 n=2 差平方直接式 `(μ₄+σ⁴)/2` 与 4 倍预算关系。
- 对 M 两权重 1/2、9/10 在 n=2、100、400 核对混合目标、事件概率、精密度与漏尾；核对参考锚点 P0 n=2 `W.V=176/14175`、P0 n=100 `W.Y=1/1125`、A n=100 `W.Y=2891/2250000` 与 `m4=226500833/1181250000`、B `m4=47432528/73828125`、M-9/10 n=100 `W.Y=315479/225000000`、M-1/2 `m4=13015673/30240000`。

### 第 2 组（通过）
- P0 三行精确均值 5/12、样本方差 13/48、均值估计方差 13/144、二阶矩 17/48；重排按键不变；不同键同值常值允许；单条批点估计可用而样本方差/其精度 `MISSING_EVIDENCE`。
- m=2 P0 全部 256 个有放回有序双行批等权枚举：批均值分布 `{1/16:64, 5/16:128, 9/16:64}`，样本方差分布 `{0:128, 1/8:128}`，均值 5/16、方差均值 1/16、W.Y 均值 1/32；与网格参照一致。
- 浮点 0.9/0.0、Decimal、bool 计数、数值字符串、越界坐标与错误 Y 均拒绝为 `INVALID_DOMAIN`（值空）。

### 第 3 组（通过）
- A、B 两组四行逐行 Y/J₁/J₂ 精确表；阈值相等不命中（`1−q` 行 I=0，Y=9/4 行 J₂ 严格不命中）；前两行全漏、两个异键 (1,1) 全中；逐行单条事件字段正常。
- 连续 I-A、I-B、M 两权重 n=100 全漏：`zero=1`、`NO_HITS` 与 compare 投影 `SAMPLING_ZERO`；M 单组全 A 夹具标记 `SINGLE_GROUP_DRAW`。
- 严格事件 m=100/m=32 小坐标异键夹具：均值 a²、方差 0；m=100 两事件零计数标记 `SAMPLING_ZERO`，m=32 标记 `GRID_EXCLUSION`；R=2 同格算术夹具平均 a²、MCSE²=0、有效数 2。
- `t_support_diagnostic`=`IMPOSSIBLE_EVENT`；`zero_reason` 对无证据、网格排除、抽样零、空支持各项符合预期。

### 第 4 组（通过）
- S/C 固定设计 N=100 两权重连续理论参照逐键核对（组内、总体、差、协方差、事件协方差、精度、漏尾、`pop.W.V` 不支持）；M 连续理论参照逐键核对。
- S 独立夹具（N=100，25 个高值+25 个低值）：组均值/样本方差/差/差精度/事件比例/设计零协方差标记/总体目标与 w=9/10 差异全部断言。
- C 配对夹具：逐对同坐标构造，核对样本协方差 75/98、差矩、D.W.Y=1/49、事件协方差 0、D.W.J 1/196、pop.W.J1 1/784、修正 48/49 无负标记、pop.V 与 V_alt 相等。
- M w=9/10 夹具：核对批量总体均值/方差（100/99）为行平均；等行数描述均值 2 与按 w=9/10 重加权 6/5 的差 4/5；J₂ 描述 1/2 与重加权 1/10 的差 2/5；理论连续目标 539/1500、13/2000 及固定 1/2 配额偏差 3/125、3/500；w=1/2 时 coincide。

### 第 5 组（失败，部分覆盖）
- 实际失败：`tests/verification/test_uq_sample_01_r4.py:838` 在 design=C、w=1/2 的期望字典循环中比较 `A.s2.J1`：被测值为精确 `Fraction(1,3)`，测试期望为浮点 `0.3333333333333333`。原因是独立辅助函数 `mean/svar/scov` 对事件指示整数列表执行 `int / int` 得到 Python float；这是**验证测试自身缺陷**，不是被测实现数值错误。无容差判据未改，未在运行后修改测试或重跑。
- 失败前已实际检查到：F4 C 的批单位、A/B 的 Y 均值/样本方差/加权精度/协方差/差、Y 的总体方差与修正、J₁ 的 A.Y 等（期望字典按字段顺序直到 `A.s2.J1`）。
- 未执行（因断言中止，不记为通过或失败）：F4 S 独立修正项 `NEGATIVE_CORRECTION` 与 879/512 的后续期望字典循环大部分；w=9/10 目标 129/80、描述 29/16、pop.W.Y 2721/6400；倒序与只倒序 B 的按键检查；两事件加权和/差后续部分。相关独立数值已在参照中记录，但本次运行未覆盖到。

### 第 6 组（通过）
- 对 m=32、100：独立枚举 4m² 有符号网格对，显式遍历 A/B 同输入乘积；核对 I 四条件、M 两权重、S/C 两权重的网格参照全部字段（Y、V、m4、J1、J2、W.Y、W.V、W.J1、W.J2、miss.J1/J2、D、pair.cov、pop.W.*、batch.units）。
- 核对 `targets` 的 continuous/grid/decomposition：全部 grid_bias、mse_cont（W.f+bias²）；固定设计 `pop.W.V` 与 `pop.mse_cont.V` 为 `OUT_OF_SCOPE` 且值空，而 `pop.grid_bias.V` 可用。
- 核对 m=32 A μ₄=18516290793/1099511627776、相对连续 P0 偏差、m=32 A J₂=0（偏差 −1/200、MSE 1/40000）、m=100 B Y 偏差 −1/120000、J₁/J₂ 偏差 0；m=32 A Y/V 偏差锚点；cov 与事件协方差网格值。

### 第 7 组（部分通过 / 2 项失败中止）
- **通过部分**：
  - `test_group7c_d_f_statuses`：c 全漏错配（边际描述与 K 保留，设计/配对/总体/整批零拒绝，`CONFLICT`）；c 撤 w 仍冲突优先；c 只去第二对一个键；d1 部分命中、d2 全中、d3 行 Y 矛盾升级 `INVALID_DOMAIN` 且合法组边际保留；f 完整合法全漏（组/差/总体 0、`pair.n=2`、两事件 `SAMPLING_ZERO`）、仅丢键（边际与组全漏保留，配对/整批概率解释 `MISSING_EVIDENCE`，pop compare zero 依赖 pair.n 被拒）、仅无权重（组/差保留，pop 加权/总体缺证，整体漏尾事实仍 SAMPLING_ZERO）。
  - `test_group7_duplicate_pair_members`：F4 完整控制；B 末行配对键 3→2 与 A 末行 3→2 两变体，原序与逆行序；未重复合法组保留原值/标签/描述比例与 K（`DESCRIPTIVE_ONLY`），非法组失去本地描述，设计/配对/差/总体/整批 K/零/单位数均按 `INVALID_DOMAIN` 拒绝；叠加 `unit="kg"`（合法组 desc.Y 保留原单位标签，事件描述/K 冲突）、`support_ok=None`（desc.Y 缺失，推断 INVALID）、未重复组末行 Y 矛盾；完整/仅丢最后键（含只丢一个）/同键坐标冲突/重复实现行键对照；两变体各与完整 F4 的 R=2 重复汇总（计划 2、完成 2、有效数 1、均值与 MCSE² 因不完整序列置空、系列保留 INVALID 原因）。**注意：此项通过，覆盖 r4 “重复配对成员”全部规定子例。**
  - `test_group7_misc_boundaries_and_illegal_inputs`：F4 C 与 M 的 `partition_ok=False/None`；`dependent=True`（C 与 I）、S `shared=True` 冲突、C `shared=True` 允许；S/C 每组一条（n=2）点估计可用而样本方差/精度/协方差缺失；B 组选择性失败与全局失败；未知/名义设计仅描述；非法权重（超范围/负/字符串/bool）INVALID，合法但未支持权重 1/3 为 OUT 且差/D 可保留；负 N、奇数 C 配额、非模拟目标状态与空值。
- **失败并中止** `test_group7a_b_removals_and_repetitions`：
  - 实际失败：`tests/verification/test_uq_sample_01_r4.py:1023` `u.repeat(p, {0: c_complete, rnum: c_bad}, planned=2)` 在 `rnum=2`（wholeB 删除夹具使用批次号 2）时抛出 `ValueError: repeat plan or index`（`sample_r4.py:316`，因为索引 2 ≥ planned=2）。这是测试构造错误（两批对照应使用 r=0,1 或 planned=3），不是实现缺陷。
  - 失败前实际通过：design=S 的删 B 末行断言（A 组保留、B 缺计划行、B.desc.Y=7/4、D/pop/配对/单位缺失、metadata 计划 8 完成 7 计数 4/3）与删整 B 断言（A 保留、B 空组、desc/Y 缺失、metadata 计数 4/0）；design=C 的对应删除断言尚未运行。
  - 未执行：C 的两种删除；S/C 各两种删除的 R=2；N=100 S/C 计划 50 缺 B 与同计划完整 50/组对照及 R=2；M N=100 w=9/10 全 A 异键 (0,0) `SINGLE_GROUP_DRAW` 与删末行不完整；7b 的 F4 撤 w/来源/设计/配对键/partition_ok 专项（部分在 misc/f 中有覆盖，但本函数的完整清单未执行）。
- **失败并中止** `test_group7e_unit_support_and_events`：
  - 实际失败：`tests/verification/test_uq_sample_01_r4.py:1472` 在 M 夹具 `unit="kg"` 变体上，测试期望 `A.zero.J1` 为 `INCOMPATIBLE`，实际为 `OUT_OF_SCOPE`（reason “not a conditional design”）。按状态优先级 `OUT_OF_SCOPE` 高于 `INCOMPATIBLE`/`MISSING_EVIDENCE`，M 的组级条件设计量不属于可估范围，因此这是**测试期望错误**（未把“not a conditional design”的 OUT 优先项计入），不是实现错误。
  - 失败前实际通过：M 两行正常夹具（A.desc.Y=0、B.desc.Y=3、组标签/DESC、pop.Y=3/2、pop.V=9/2、pop.W.Y=9/4、两事件 1/2、K/零、pop.desc.Y=3/2、metadata counts、target/unit）；M unit="kg" 的局部 desc.Y 保留原标签值（0/3，unit kg）、desc.J1/K.J1 冲突检查。
  - 未执行：M 其余变体（unit=None、support_ok=False/None）及 S/C F4 四变体、P0 三行四变体；两事件字段在 S/C/P0 的逐项检查；已知对齐冲突（unit="kg" 与 support_ok=False）各两异常批 R=2 重复汇总。相关期望与缺口保留于测试文件，但本次结果未覆盖。

### 第 8 组
- **失败并中止** `test_group8_replay_j0r0_and_regression`：
  - 实际失败：`tests/verification/test_uq_sample_01_r4.py:1787`（由 `:1944` 调用）在 i=2（I-A m=100）的 `check_replay_summary` 中比较 `A.s2.J1`：被测精确 `Fraction(1,100)`，测试期望浮点 `0.01`。与第 5 组同源的独立辅助函数浮点除法缺陷。
  - 失败前实际通过：i=0（I-P0）与 i=1（I-P1）的种子、计划、独立整数流 draws、逐行键/组/坐标/Y/配对、批计数/均值/样本方差/二阶矩/描述/单位元数据，及 i=2 的生成行/整数流与基本统计直到事件 s2.J1 断言。
  - 未执行：i=2 剩余事件断言及 i=3…i=10 全部；normal 输入与 `sample_r3` 的全项回归对读、版本拒绝混汇、阈值标签相邻整数、3300 种子唯一与预算这些位于本函数后部的断言；均不记为通过或失败。
- **通过** `test_group8_repeat_and_historical_33_cells`：
  - 两批 P0（每批两个同值，批均值 0 与 1）连续目标 R=2 重复汇总：均值 P0.Y=1/2、MCSE²=1/4；P0.V 均值/MCSE²=0；continuous.error.Y 均值 1/6、MCSE² 1/4；continuous.square.Y 均值 5/18、MCSE² 1/36；grid 字段因 m=None 不支持（MISSING、available=0）。
  - 失败批不得以成功子集替代：planned=2 一批成功一批字符串失败 → completed=1/failed=1/unexecuted=0、available=1、mean/mcse2 缺失、series 保留失败原因；planned=3 含未执行（实际 details 0,1）→ completed=2/failed=0/unexecuted=1、mean/mcse2 缺失。
  - 历史 33 格只读核对（未重建历史原始行）：读取 `examples/UQ-SAMPLE-01-r2-dev01/` 的 `batches.jsonl`(3300)、`cells.jsonl`(33)、`ledger.json`、`manifest.json`(33 plans)。核对每格 100 批、r=0…99、种子公式、state 全 COMPLETE、planned=completed=budget、failed/unexecuted=0、failures 空、units（C 为 budget/2，其余 budget=100/400/1600）；核对 cells 的 planned/completed=100×budget、min_available=100、flags 为 dict、ledger 逐格字段一致及总量（planned/completed=2310000、units=2100000、batches 3300 全完成、cells=33、negative_corrections=183、single_group_draws=0、global_random_unchanged=true）；按 batches.jsonl 既有批摘要独立重算全部 **1557 对** H 的 mean 与 MCSE²（以 Fraction 精确比较，含零/负修正 list 值解析），全部与 `cells.jsonl` 相等。

## 既有套件中的其他失败（非本次改动）

- `tests/verification/test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration` 失败：`expected[("between","defer")]` 断言 `Fraction(123,200)`，实际 `Fraction(27,50)`。该测试为既有文件，本次未修改、未触碰其实现或判据；按实际输出记录，不归因于 r4。

## 明确未查项与限制

- 本次只执行上述一次 pytest，未重试、未修复后重跑、未降低容差、未改实现/旧测试/旧证据/判据；失败后测试文件保持原样，未再修改。
- 因 4 个新增测试中途失败，下列规定子例**未执行或未验证**（既非通过也非失败）：
  - 第 5 组：F4 S 修正符号与 879/512 的完整期望循环、w=9/10、倒序/只倒序 B、两事件后续项。
  - 第 7a/b：C 删除两种、S/C 与 N=100 全部 R=2、计划 50 缺 B 与同计划完整对照、M 全 A 单组抽取、删末行、7b 的撤来源/设计等完整专项清单。
  - 第 7e：M 其余变体、S/C 与 P0 四变体及 T 两事件逐项字段、对齐冲突两异常批 R=2。
  - 第 8 组：i=3…10 重放、与 r3 的正常输入全字段回归、版本混汇拒绝、阈值/种子/预算后部断言。
- 测试文件本身尚未包含后文要求的全部 r4 补充子例（例如 7c/7d 变体与同计划合法批的 R=2、两个冲突批与两个有效全漏批重复汇总等）；即使运行通过也不能宣称“全套覆盖”。这些属于未实现/未测试缺口，已在此如实标注。
- 已执行的 9 个通过测试、历史 33 格核对及数值比较仅证明所查公开合成夹具在精确算术下符合独立参照；**不构成物理验证、正式抽样推断或实现整体正确性的结论**。其余声明以本记录列出的覆盖为限。
- 未运行示例入口、正式实验、补抽或历史重跑；未安装、提交、推送或发布。
