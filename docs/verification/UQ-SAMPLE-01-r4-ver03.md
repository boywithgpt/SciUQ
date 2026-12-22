# UQ-SAMPLE-01-r4-ver03｜独立验证执行记录

2026-12-21。主题分支：`codex/research/uq-sample-01`（执行前已核 `git branch --show-current` 与 `git status --short --branch`）。本记录对应已批准的无答案执行单 `research/briefs/UQ-SAMPLE-01-r4-ver03.md` 及其合订输入 `research/briefs/UQ-SAMPLE-01-r4-inputs.md`。仅做独立验证，不改数值实现、不改配置、不安装、不运行示例或正式实验、不提交或发布。

## 1. 交付文件、承接位置与接触时序

### 1.1 文件

- `docs/verification/UQ-SAMPLE-01-r4-ver03-reference.md`：在查阅实现、已有测试、历史结果、其他参照或审查前保存的独立期望推导；之后仅在文末按时间追加接口勘误与补记。
- `tests/verification/test_uq_sample_01_r4_ver03.py`：独立验证测试，统一使用 `from src.sciuq import ...` 命名空间并显式加入仓库根路径。
- `docs/verification/UQ-SAMPLE-01-r4-ver03.md`：本执行记录；执行前先写承接清单与静态核查，运行后仅追加实测事实。
- 旧 `tests/verification/test_uq_sample_01_r4_ver02.py`：只读核对承接位置与更正理由；满足条件后原样移动至同目录 `evidence_uq_sample_01_r4_ver02.py.orig`。

### 1.2 接触时序与独立性

1. 先仅依据两份无答案简报推导并写入 `UQ-SAMPLE-01-r4-ver03-reference.md`；此时未读实现、已有测试、历史结果、解答、其他参照或审查。
2. 保存参照后才核对 `src/sciuq/sample_r4.py`、`sample_r3.py`、`sample.py`、`__init__.py`、历史摘要目录 `examples/UQ-SAMPLE-01-r2-dev01/` 的格式、旧 ver02 测试的承接位置与更正理由；另查阅了已批准的 ver03 规格与旧执行记录以核对承接/更正要求。上述均在参照保存之后。
3. 期望来自输入公式、精确有理数推导、独立枚举与独立重放；未用旧测试期望、被测返回值或历史结果构造期望。随机重放共享题设指定的 Python 3.13 `random.Random(seed)`/`randrange` 机制，由独立整数流重建标签、键、坐标、Y、事件及统计量；不修改全局随机状态，仅重放指定的 11 个 `j=r=0` 首批。
4. 历史 33 格只读核对已存清单、启动、状态、预算、诊断、账本及批 H 的均值和 MCSE²；不重建全部历史原始行，不运行历史实验。

## 2. 承接位置、更正理由与待核点（执行前）

### 2.1 旧 ver02 承接位置（函数级）

旧 ver02 测试按八组组织；本版新件逐组承接并独立实现，主要对应：

- ① 连续矩/精度、等价权重与类型检查：`test_g1_continuous_reference_and_difference_route`、`test_g1_later_budget_scaling`、`test_g1_equal_fraction_weights_and_numeric_types`。
- ② P0 夹具、m=2 全网格与全部有放回有序双行批、整数/有理数累加：`test_g2_p0_fixture_reorder_constant_and_single`、`test_g2_m2_single_full_grid`、`test_g2_m2_all_ordered_double_row_batches`、`test_g2_exact_types_int_vs_fraction_accumulation`。
- ③ 严格事件行、连续全漏、支持诊断、m=100/32 两事件 R=2：`test_g3_t_row_boundaries_and_batches`、`test_g3_continuous_full_miss_zero_reasons`、`test_g3_support_diagnostics_and_unresolved`、`test_g3_strict_event_grids_two_events_r2`。
- ④ 连续 T 的 M/S/C 双权重参考、S/C 差值方向与精度、直接序列、M 单组抽样与总体仅推断：`test_g4_t_designs_continuous_reference`、`test_g4_s_c_difference_direction_and_precision`、`test_g4_s_c_direct_weighted_and_difference_sequences`、`test_g4_m_single_group_draw_and_events`。
- ⑤ F4 直接值/序列、双权重、两路总体 V、负修正、倒序与事件：`test_g5_f4_c_direct_sequences_and_values`、`test_g5_f4_s_c_weights_population_variance_and_negative_correction`。
- ⑥ 逐计划网格枚举、完整目标/偏差/精度/MSE/禁返与专项：`test_g6_grid_reference_targets_bias_precision_and_mse`、`test_g6_named_grid_bias_mse_and_fourth_moments`。
- ⑦a–f 与 r4 补项、单行自由度、失败、未知设计、依赖/共享、非法权重与域、非模拟目标：`test_g7a_*`、`test_g7b_*`、`test_g7cd_*`、`test_g7f_*`、`test_g7e_*`、`test_g7_r4_*`、`test_g7_single_row_s_c_degrees_of_freedom`、`test_g7_selective_and_global_failure`、`test_g7_unknown_and_nominal_design_descriptive_only`、`test_g7_dependence_shared_and_domain_checks`、`test_g7_illegal_and_unsupported_weights`、`test_row_level_event_assertions_all_fixtures`、`test_g7_non_simulation_target_negative_budget_and_odd_quota`。
- ⑧ 首批重放、种子/预算/标签/随机状态、P0 重复/失败/未执行/缺项、r3 对读与混汇拒绝、历史只读：`test_g8_first_batch_replay_and_contributions`、`test_g8_seed_budget_label_random_state_and_limits`、`test_g8_repeat_p0_two_equal_batches_failure_unexecuted_and_missing`、`test_g8_version_regression_and_mixed_rejection`、`test_g8_cross_plan_weight_budget_grid_and_duplicate_stream_rejection`、`test_g8_history_readonly_33_cells_H_recompute_ledger`。

### 2.2 相对旧 ver02 测试的更正理由

1. **命名空间收集失败**：旧件使用 `from sciuq import ...`，在仓库根部运行时报 `ModuleNotFoundError`；新件按执行单与规格使用 `from src.sciuq import ...` 并加入仓库根路径。
2. **m=2 网格定义误述**：旧测试曾把 m=2 误写为每坐标仅 ±1/4；按共同定义 `l=0,...,m-1`，m=2 每坐标有 ±1/4、±3/4 共 4 个带符号值，完整 (X,Z) 为 16 点；单全网格批 16 行；有放回有序双行批为 16×16=256 批。新件按输入公式独立枚举并核对分布与矩（`P0.Y=5/16`, `V=1/15`, `W.Y=1/240`, `Y2=41/256` 等）。
3. **重复明细期望独立性**：旧/草稿中 `check_repeat_series` 曾只依赖实得 Contributions 计算期望；新件改为由独立摘要期望与参考生成 `expected_maps`，拒绝用被测贡献替代独立推导，并逐键核对 `H`、明细、有效数、均值、MCSE²、原因、标记和单位。
4. **M 汇总标签与输入组别**：汇总标签 `"pop"` 不是输入组别；新件在计算 M 总体行值时逐行按其自身 `r.group` 计算响应和事件，避免把汇总标签误当模型组别。
5. **7e 键集/估计器适用性/优先级**：M 设计 A/B 仅在摘要中保留本地 `desc.*`、`K.*`、`zero.*`，不存在 `A/B.Y、V、W、Y2、J1、J2、s2、W`；这些键不应按存在处理。M 组级 `zero.*` 因不是条件设计而为 `OUT_OF_SCOPE`，按字段优先级高于单位/支持/分区冲突或缺失；新件按此逐字段核对并覆盖 `unit="kg"`、`unit=None`、`support_ok=False/None` 及组合异常。
6. **随机计划与全局状态限制**：删除 `random.seed(...)` 全局种子修改；删除对额外非批准计划的 `generate` 调用（包括非网格/m=2 及非模拟目标计划）；混汇拒绝测试改用纯手工夹具，不生成额外随机批；仅重放指定 11 个 `i=0..10, j=0, r=0` 首批及同指定首批的 r3 正常回归对读。随机状态检查只读取 `random.getstate()` 并调用指定 `i=4,j=0,r=0` 首批。
7. **逐行事件对照公开接口**：除独立表值/公式外，逐行检查直接对照公开接口 `r4.response`/`r4.events`（或 `sample.response`/`sample.events`）的实际返回，而不只对两边调用同一本地辅助函数。重放逐行也核对公开事件接口与本地独立推导一致。
8. **总体 V 两路与固定设计目标**：按接口与输入补记，固定设计 `pop.V` 使用加权原始二阶矩加加权均值抽样方差修正，以及组内样本方差加组间修正两路；负修正保留并标 `NEGATIVE_CORRECTION`；固定设计 `pop.W.V` 与 `mse_cont.V` 为 `OUT_OF_SCOPE`，`D.*` 不含 V，S 的 `pair.cov.*` 为原生 int 0 加 `DESIGN_ZERO`。
9. **未知/冲突/缺行状态与键集**：统一按优先级 `INVALID_DOMAIN > OUT_OF_SCOPE > INCOMPATIBLE > MISSING_EVIDENCE > OK`；非成功值空、flags 空、原因非空；逐项核对完整摘要键集与比较键集，不按键是否存在跳过。
10. **删除对不存在比较键的误用**：`compare()` 不含 `pair.cov.*`、`K.*`、`D.correction` 等仅摘要字段；相关断言只作用于摘要或按比较键集核对。
11. **修复草稿中遗漏/错误的具体预期**：包括 S/C 差值精度系数、m=2 方差分布二阶矩、重复重复成员 K 的 `DESCRIPTIVE_ONLY` 标志、固定设计非法权重的 A/B/D 保留与 pop 目标失败、7e 组合异常下 M 组 zero 为 OUT 等；均保留原因说明，不以实得值改判据。

### 2.3 执行前待核点（本轮将补记）

- 第 3009 行附近首批重放逐行事件检查：核对是否实际对照公开 `r4.response`/`r4.events` 接口并与本地独立推导一致。
- 第 3717 行附近逐行事件夹具检查：核对是否实际调用公开接口并对照输入显式表值，而非仅本地辅助函数自洽。
- 复核所有 `generate` 调用仅为指定首批/允许的 r3 回归对读，且无全局随机种子修改。
- 复核 7e 状态矩阵、重复映射与非法权重预期，完成静态定稿。
- 执行前记录齐备且确认无阻断后，才移动 ver02 原样归档并执行唯一目录命令。

## 3. 最终静态核查补记（执行前）

2026-12-21，运行前仅据文件静态核对完成：

1. **输入组别与汇总标签**：`expected_valid_items` 的 `group_full` 已按每行自身 `r.group` 计算响应和事件；M 的 `pop` 汇总标签仅用于汇总键，不再作为输入模型组别。已复核 `test_g4_m_single_group_draw_and_events`、M 正常/全 A/删除行、非法权重等路径。
2. **公开接口与逐行事件**：
   - 首批重放逐行检查除与本地独立 `resp/ev` 比较外，实际调用 `sample.response(got.group, got.x, got.z)` 对照 `got.y`，T 条件下调用 `sample.events(got.y)` 对照本地独立事件与期望行事件；P0/P1 不调用 T 事件接口，仅核对响应。
   - `test_row_level_event_assertions_all_fixtures` 对 F4、c/d1/d2、`d2_bad` 及重复配对成员夹具逐行调用 `sample.response`/`sample.events` 对照输入显式表值，而不是本地辅助函数两侧自洽。
3. **重复明细独立性**：`check_repeat_series` 现在只从独立 `expected_maps` 推导均值、MCSE²、有效数、逐批明细、状态/原因/标记/单位，不再用被测 Contributions 值决定期望；全部 11 处 repeat 调用均已提供独立映射（缺失/冲突/非法权重/重复成员/P0 失败与缺项等按独立字段规则构造）。另以 `assert_compare_expected` 独立核对实际 Contributions。
4. **7e 字段适用性、键集与优先级**：M 组级摘要键集仅含本地描述/K/zero，不存在的估计字段已明确验证缺席及默认 `OUT_OF_SCOPE`；M 组级 `zero.*` 在单位/支持/分区异常下为 `OUT_OF_SCOPE`（优先于冲突/缺失）；P0 `unit="kg"` 保留本地 Y 描述（`DESCRIPTIVE_ONLY`，kg），支持/组合异常按优先级判；S/C 相应字段逐项核对。
5. **随机状态与 generate 范围**：全文无 `random.seed` 或其他全局随机状态写入；`r4.generate` 仅出现于 11 个指定首批 `i=0..10, j=0, r=0`、随机状态核对用的指定 `i=4,j=0,r=0` 首批、版本回归对应指定首批；`r3.generate` 仅用于同指定首批的 r3 正常对读。跨计划/权重/预算/网格混汇拒绝全部使用手工夹具，不调用 generate；非模拟目标、非网格/m=2 不调用 generate 额外计划。
6. **键集/比较接口**：删除对 `compare()` 中不存在的 `pair.cov.*` 的访问；`K/desc/pair.cov/D.correction` 仅在摘要/独立映射中存在。有效摘要逐键核对完整键集；比较键集由 `compare_keys` 独立构造核对。
7. **其他高风险点**：m=2 按 4 个带符号坐标、16 点全网格和 256 个有序双行批核对；F4 两路总体 V 与负修正、固定设计禁返、m=100/32 尾带与漏尾、c/d/f 错配与 R=2、r4 正逆序与叠加异常、单行自由度、已知冲突、未知设计、依赖/共享、非法权重与域均已静态检查并修正为独立预期。
8. **静态结论**：未发现尚未消除的阻断；替代检查齐全，可将旧 ver02 文件原样保留为同目录 `evidence_uq_sample_01_r4_ver02.py.orig`。该移动仅改变文件名、不重抄、不删除、不过滤、不跳过任何其他套件；首轮 r4 及所有其他套件保持原样。

## 4. 归档映射与目录运行实际记录

### 4.1 归档映射

执行前静态核查确认无已消除阻断、替代检查齐全后，用文件操作将旧文件原样移动（仅改名，未重抄、删除、过滤、跳过或覆盖其他文件）：

- 原路径：`tests/verification/test_uq_sample_01_r4_ver02.py`
- 归档路径：`tests/verification/evidence_uq_sample_01_r4_ver02.py.orig`
- 移动操作工具返回：无输出、`Exit code: 0`。
- 首轮 `tests/verification/test_uq_sample_01_r4.py` 及所有其他套件保持原样；未改配置、环境、实现或历史数据。

### 4.2 唯一目录命令与原始结果摘要

执行目录：`<REPO_ROOT>`。

执行命令（仅执行一次，无附加参数、无试跑、无重试）：

```text
.venv/Scripts/python.exe -m pytest tests/verification
```

原始输出摘要：

```text
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <REPO_ROOT>
collected 306 items

tests\verification\test_uq_attr_01_r1.py ...........F.........           [  6%]
tests\verification\test_uq_attr_01_r1_ver02.py .....................     [ 13%]
tests\verification\test_uq_multi_01_r2.py .............................. [ 23%]
..........................                                               [ 32%]
tests\verification\test_uq_multi_01_r2_fix01.py .....                    [ 33%]
tests\verification\test_uq_sample_01_r2.py ............................. [ 43%]
...                                                                      [ 44%]
tests\verification\test_uq_sample_01_r3.py ........                      [ 46%]
tests\verification\test_uq_sample_01_r4.py ....F.F..F.F.                 [ 50%]
tests\verification\test_uq_sample_01_r4_ver03.py ....................... [ 58%]
........................................................................ [ 82%]
.......................................................                  [100%]

FAILED tests/verification/test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration
FAILED tests/verification/test_uq_sample_01_r4.py::test_group5_f4_and_independent_s_correction
FAILED tests/verification/test_uq_sample_01_r4.py::test_group7a_b_removals_and_repetitions
FAILED tests/verification/test_uq_sample_01_r4.py::test_group7e_unit_support_and_events
FAILED tests/verification/test_uq_sample_01_r4.py::test_group8_replay_j0r0_and_regression
======================= 5 failed, 301 passed in 28.56s ========================
```

退出状态：shell 工具返回字段为 `Exit code: 1`。该退出状态证据来源仅是 shell 工具状态字段；本轮未另行读取 PowerShell `$LASTEXITCODE`/`$?` 或单独会话的进程状态，也不将目录进程退出状态冒充为单个测试文件的独立进程退出码。未重试、未筛选、未修改测试、未自行修复。

### 4.3 分列实测结果

| 范围 | 收集/执行 | 实际结果 | 说明 |
|---|---|---|---|
| 本版 `tests/verification/test_uq_sample_01_r4_ver03.py` | 150 项全部执行 | 150 passed，0 failed，0 skipped | 输出中该模块全部为通过点，无该模块失败项；八组及全部补项断言均实际执行并通过。 |
| 首轮 r4 `tests/verification/test_uq_sample_01_r4.py` | 13 项全部执行 | 9 passed，4 failed | 失败位置均在旧冻结文件自身：`test_group5_f4_and_independent_s_correction`（与浮点期望比较不一致，如 `Fraction(1,3)` vs `0.3333333333333333`）、`test_group7a_b_removals_and_repetitions`（repeat 批号/索引越界）、`test_group7e_unit_support_and_events`（期望 `INCOMPATIBLE` 实得 `OUT_OF_SCOPE`）、`test_group8_replay_j0r0_and_regression`（浮点期望 `0.01` vs `Fraction(1,100)`）；未修改该文件。 |
| 全目录 `tests/verification/` | 306 项收集并全部执行（无 collection error、无跳过/中断） | 301 passed，5 failed | 5 个失败中 4 个在首轮 r4 旧文件，1 个在范围外旧文件；本版模块无失败。 |
| 范围外旧文件（仅数量） | 共 143 项 | 142 passed，1 failed | 范围外仅登记数量与失败总数；唯一失败位于 `test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration`（`Fraction(27,50)` vs `Fraction(123,200)`）。未单独重跑、未修复、未纳入本版结论。 |

### 4.4 覆盖、未执行与限制

- 实际执行了 306 个收集项；无 pytest 跳过项、无 collection error、无测试执行中断。目录命令因旧文件/范围外失败返回非零，但本版 150 项均在目录运行中实际执行并通过。
- 未执行项：未运行任何额外命令、未单独运行范围外文件、未重试、未运行示例/正式实验/其他研究；未提交或发布。
- 未核实/限制：本轮不声称范围外旧文件或首轮 r4 旧文件已通过；不对其失败实施修复。数值通过不代表物理验证；随机重放共享题设指定的 Python `random.Random` 机制；历史核对仅读既有摘要，不重建所有历史原始行。独立性限制与接触时序见第 1 节。
