# UQ-SAMPLE-01-r2-dev01｜独立验证记录

## 1. 范围、审批与分支核查

- 任务：对 `UQ-SAMPLE-01-r2-dev01` 按 `research/briefs/UQ-SAMPLE-01-r2-verification-dev01.md` 已批准输入与判定要求做独立验证。
- 分支核查：`git branch --show-current` 为 `codex/research/uq-sample-01`；`git status --short --branch` 显示与 `origin/codex/research/uq-sample-01` 同名分支，只有未跟踪的审批/开发/验证文件，无修改已有跟踪文件，未提交、未推送、未合并。
- 只做公开通用合成、单位 1、标量 `simulation` 验证；未执行正式实验，未改实现、输入或阈值，未改开发测试，未写 Git。
- 审批依据仅为批准的验证摘录；未读取规格答案、算法草稿、开发测试或正式输出。分支状态中仅看到未跟踪文件名，未预读其内容。

## 2. 独立参考与接触顺序

1. 在接触 `src/sciuq/sample.py`、`examples/uq_sample_01_r2.py` 及任何输出之前，先独立推导并保存 `docs/verification/UQ-SAMPLE-01-r2-dev01-reference.md`。
2. 独立推导使用 Python 3.13 标准库 `fractions.Fraction`、`random.Random` 与手算/枚举，未调用被测函数生成期望。参考稿包含连续原点矩/中心矩、事件概率、I/M/S/C 估计量与抽样方差、无偏总体方差两路径与负修正、C 协方差/配对差、网格枚举目标与偏差、PRNG 回放快照、逐项状态契约和八组夹具期望。
3. 保存参考稿后，才读取 `src/sciuq/sample.py`、`examples/uq_sample_01_r2.py`、`examples/` 文件清单及既有正式结果占位 CSV，随后保存 `tests/verification/test_uq_sample_01_r2.py`。测试内期望由测试文件中的独立 `Fraction`/枚举/标准库 `Random` 重实现及参考稿硬编码锚点给出，未复用实现算术函数或开发测试。
4. 既有 `tests/verification/` 中其他研究套件非本次被测实现，但按指南命令运行整个目录，故一并记录结果。

## 3. 运行命令与实际结果

- 命令（指南原命令，运行一次，未重试）：
  `.venv/Scripts/python.exe -m pytest tests/verification`
- 环境：Windows，Python 3.13.0，pytest 9.2.0。
- 退出码：1。
- 汇总：`135 collected, 129 passed, 5 failed, 1 skipped in 0.50s`。
- 按文件：
  - `test_uq_attr_01_r1.py`：1 个既有失败，其余通过（与本任务无关的既有验证用例）。
  - `test_uq_attr_01_r1_ver02.py`：21 passed。
  - `test_uq_multi_01_r2.py`：56 passed。
  - `test_uq_multi_01_r2_fix01.py`：5 passed。
  - `test_uq_sample_01_r2.py`（本任务新增）：32 tests，27 passed，4 failed，1 skipped。

## 4. 失败详情与归因

以下 5 个失败均已定位；本次只运行一次，遵守“不得重试”，未修改测试文件或判据以重跑。

### 4.1 与 UQ-SAMPLE-01-r2-dev01 无关的既有套件失败

`tests/verification/test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration`
- 失败位置：该文件第 387 行。
- 期望（既有测试自身代码）：`expected[("between","defer")] == Fraction(123,200)`；实际为 `Fraction(27,50)`。
- 原因与归因：既有 `UQ-ATTR-01-r1` 验证测试内部枚举断言不一致；本任务未修改该文件，不属于 `src/sciuq/sample.py` 缺陷。该失败使整个 `tests/verification` 目录运行呈红色，即使本任务相关断言全通过也无法得到全绿退出码。

### 4.2 本任务验证测试自身的 4 个缺陷（非被测实现缺陷）

1. `tests/verification/test_uq_sample_01_r2.py::test_group2_p0_hand_rows_and_reorder_and_equal_values`
   - 失败：`TypeError: Plan.__init__() got an unexpected keyword argument 'r'`。
   - 根因：验证测试误把 `r=3, seed=99` 传给 `plan_I` 辅助函数（进而传给 `Plan`），而不是仅传给 `Batch`。`Plan` 是冻结计划，不含批号/种子字段；实现接口正确。
   - 影响：该测试在基线手算断言通过后中止；重排保留键与不同键常值去重子项未执行，不能记为通过。其余第 2 组测试（单条、类型校验、m=2 枚举与显式 16 点分数对照）通过。

2. `tests/verification/test_uq_sample_01_r2.py::test_group3_A_grid_min_magnitude_rows`
   - 失败：`A.Y2` 期望 `Fraction(1,40000)`，实得 `Fraction(1,1600000000)`。
   - 根因：验证测试算错量纲。`Y2` 是原始二阶矩 `mean(Y^2)`；两行均为 `Y=y` 时应为 `y^2`。对 m=100，`y=1/40000`，平方为 `1/1600000000`，被测实现正确。
   - 影响：该测试在 m=100 的 `Y2` 处中止，m=32 及后续断言未执行；其余第 3 组测试（逐行响应/事件、前两行、重复坐标全中、连续 I/M 全漏、支撑与零计数诊断）通过。

3. `tests/verification/test_uq_sample_01_r2.py::test_group6_grid_mse_decomposition_and_m32_special`
   - 失败：`Item` 与 `Item` 比较失败（两者 value 均为 `Fraction(18516290793,1099511627776)`）。
   - 根因：验证测试把 `pg["P0.m4"]` 这个 `Item` 对象直接传给只比较标量值的 `expect_ok`，忘了取 `.value`；被测实现数值一致。
   - 影响：该测试后续 A/P0 四阶中心矩偏差、A 的 J2 MSE、m=100 偏差、m=32 B 偏差子项未执行，不能记为通过。第 6 组其他测试（m=32/100 I 四条件目标与精度、M/S/C 两权重目标与漏尾、全设计 MSE 分解一致性）通过。

4. `tests/verification/test_uq_sample_01_r2.py::test_group8_existing_not_run_ledger_plan_only`
   - 失败：CSV 行 `condition` 为 `"A+B"`，验证测试期望 `p.condition or ""` 即空串。
   - 根因：验证测试未按既有占位 CSV 的分组标签约定写期望；`u.cell` 对 M/S/C 的 `condition` 为 `None` 符合设计，CSV 用 `A+B` 描述两组总体，不是实现缺陷。
   - 影响：断言在首个 M 行中止；该 CSV 的 33 行总数及 I 组行检查已通过，但 M/S/C 行其余字段核对与后续行未完成，不能记为全量 CSV 通过。其余第 8 组测试（配置/种子/预算/阈值、11 个 i 的 j=r=0 完整 PRNG 回放与全局随机状态、两批 P0 重复汇总及失败批阻断）通过。

## 5. 跳过项与未验证项

- `test_group8_formal_results_if_present_else_unverified` 为 **SKIPPED**：`examples/UQ-SAMPLE-01-r2-dev01/` 正式结果目录不存在；仅存在 `examples/UQ-SAMPLE-01-r2-dev01-not-run.csv`，记录 33 格计划且 `batches_planned=100, batches_completed=0, batches_unexecuted=100, eval_completed=0, units_observed=0, status=MISSING_EVIDENCE, reason=UNIT_GATE`。因此正式 33 格×100 批结果、正式汇总与诊断整体**未验证**。未运行正式实验。
- 由上述 4 个测试自身失败中断的子项未全部执行：第 2 组重排/不同键常值；第 3 组 m=32 最小幅值行；第 6 组 m=32/100 特殊四阶中心矩与 J2/均值偏差锚点；第 8 组 not-run CSV 全部 M/S/C 行完整字段核对。这些项在本轮不能标为通过或失败，属于验证测试缺陷导致的覆盖缺口。
- 未做物理验证、观测推断、联合覆盖或正式实验；数值一致不等同物理验证。

## 6. 可复现缺陷与结论

- 被执行的断言中未发现 `src/sciuq/sample.py` 的可复现实现缺陷；第 1–8 组通过项覆盖连续解析矩/抽样方差、M/S/C 设计与漏尾、C 配对协方差/差与 S 负修正标记、网格精确枚举与 MSE 分解、缺失/冲突/非法状态保留原则、全部 11 个 i 的 j=r=0 PRNG 回放与批汇总/失败阻断。
- 4 个失败的复现来源已明确为验证测试自身错误（API 传参、`Y2` 量纲、Item/标量比较、CSV `A+B` 标签），不是实现问题；另有 1 个既有 `test_uq_attr_01_r1.py` 失败与本实现无关。按“不得重试/改判据”要求，未修改测试重跑；若获授权修正测试后再运行，应作为新的验证轮次并保留本轮失败记录。
- 失败保存：本记录保留首次运行的全部失败与跳过来源；未覆盖、未重试、未降低阈值。
