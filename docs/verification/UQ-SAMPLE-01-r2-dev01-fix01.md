# UQ-SAMPLE-01-r2-dev01-fix01｜唯一一次独立复测记录

## 1. 依据、分支与接触顺序

- 分支：`codex/research/uq-sample-01`。未写 Git、未改实现、未改输入/阈值/判据、未审批、未执行或重跑正式实验；正式结果仅只读核验。
- 接触顺序：
  1. 仅依据原批准 `research/briefs/UQ-SAMPLE-01-r2-verification-dev01.md`、原独立参照 `docs/verification/UQ-SAMPLE-01-r2-dev01-reference.md`、初测失败记录 `docs/verification/UQ-SAMPLE-01-r2-dev01.md` 与初测测试文件，先保存 `docs/verification/UQ-SAMPLE-01-r2-dev01-fix01-reference.md`；保存该文件前未读取 `examples/UQ-SAMPLE-01-r2-dev01/` 正式输出。
  2. 之后才只读查看 `examples/UQ-SAMPLE-01-r2-dev01/` 的正式文件结构；核验 manifest 中记录的两个 SHA-256 与当前 `examples/uq_sample_01_r2.py`、`src/sciuq/sample.py` 实际哈希一致（`4daa03e3...`、`11cb3104...`）。
  3. 仅修正 `tests/verification/test_uq_sample_01_r2.py` 中初测报告指出的四处验证夹具错误，补齐被中止缺项、两批中一批失败子例及原⑧组正式结果只读核验。修正前后测试文件 SHA-256：初测 `EA5578C9E11B715170825AF7263255A17A9647E8B533D0E023126C7A36D749FA`，修正后 `6E9DB0434DAFE4813BB8D8A46D2D67AD7FFCF22E893BE1BC389BC40CF41D6951`。
  4. 修正后先做只读结构与独立期望映射的辅助检查（不调用正式求值、不运行 pytest）：确认 33 格连续/网格/分解期望键值、逐批 items/H 键集与 3300 批贡献逐批核对通过；随后按规定可信性检查后，只运行一次原验证命令。
  5. 未重试或二次运行验证命令；原参照与初测记录文件保持未改（原参照 SHA-256 仍为 `4F8B4208945AC82971A9B18BA4961F7BC08CB87C148D21155A3E366E94DC7E1E`）。

## 2. 初始参照披露（含分组定义文字）与实际断言差异

原独立参照保持未改；其分组定义文字复述如下（与原参照一致）：

- `P0`：`Y=X^2`；`P1`：`Y=X^2+XZ`；`X,Z` 独立均匀 `[-1,1]`。
- “`T-A`：`q_A=1/100`，`I=1{|Z|>1-q_A}=1{|Z|>99/100}`，`Y=X^2+2I`。”
- “`T-B`：`q_B=1/25`，`I=1{|Z|>1-q_B}=1{|Z|>24/25}`，`Y=X^2+2I`。”
- “事件：`J1=1{Y>3/2}`，`J2=1{Y>9/4}`；阈值严格大于。”
- T 总体权重 `w=P(A)∈{1/2,9/10}`；分组定义不完备按已知分组矛盾记 `INCOMPATIBLE`，计划行缺失记 `MISSING_EVIDENCE`，M 只抽到一组仍按原设计并记 `SINGLE_GROUP_DRAW`；网格/事件/抽样方差/负修正/PRNG 判据均按原参照不变。

实际测试断言差异（仅验证夹具实现修正，不改数学参照、输入、阈值或判据，不删弱断言）：

1. **第②组重排调用**
   - 前：`sm2 = u.summarize(u.Batch(plan_I("P0", 3, r=3, seed=99), reordered, 3, 99))`（错误把 r/seed 传给 Plan）。
   - 后：`sm2 = u.summarize(u.Batch(plan_I("P0", 3), reordered, 3, 99))`。
   - 原参照均值/方差/原始二阶矩/去重判据未变。

2. **第③组 A 网格最小幅值 `Y2`**
   - 前：`expect_ok(sm["A.Y2"], y)`。
   - 后：`expect_ok(sm["A.Y2"], y * y)`（`Y2` 为 `mean(Y^2)`；m=100 得 `1/1600000000`，m=32 完成后续断言得 `1/16777216`）。
   - 原参照 `Y=y`、`I=0` 与无事件命中判据未变。

3. **第⑥组 m=32 特殊对照**
   - 前：`expect_ok(ag["A.m4"], pg["P0.m4"])`（把 Item 当标量期望）。
   - 后：分别 `expect_ok(ag["A.m4"])`、`expect_ok(pg["P0.m4"])` 并断言两者 `.value` 均等于 `18516290793/1099511627776`；继续执行原被中止的四阶中心矩偏差、A 的 J2 网格偏差/MSE、m=100 两事件与 Y 均值偏差、m=32 B 偏差锚点。数值判据与原参照完全一致。

4. **第⑧组 not-run 占位 CSV 条件标签**
   - 前：`assert row["condition"] == (p.condition or "")`。
   - 后：`assert row["condition"] == (p.condition or "A+B")`；继续执行全部 33 行计划/种子/预算/状态核对。
   - 占位 CSV 的 `A+B` 是文件分组标签；`u.cell` 对 M/S/C 的 `Plan.condition` 仍为 `None`，未改判据。

5. **新增/补齐**
   - 新增两批中一批失败子例：`planned=2, completed=1, failed=1, unexecuted=0, available=1`，所有受影响整批均值/均方误、连续误差与平方误差汇总为空 `MISSING_EVIDENCE`，不据单一成功批汇总。保留原两批成功与三批计划一失败、三批计划缺一未执行子例。
   - 原第⑧组正式结果跳过占位替换为完整只读核验测试：安全分段解析超长精确分数（实测最长 10561 位，不修改全局整数位数限制）、核对 manifest 计划/哈希/种子、starts 与 batches 每行、全部 items/H 一致性与独立目标误差/平方/零诊断、33 格 continuous/grid/decomposition 独立期望、按 100 个批贡献独立重算每格 `mean.*` 与 `mcse2.*`、flags/negative_corrections/single_group_draws/available 与 ledger 总计。未改动或删除已有八组断言。

## 3. 验证命令与实际结果

- 命令（指南原命令，仅运行一次，未重试）：
  `.venv/Scripts/python.exe -m pytest tests/verification`
- 环境：Windows，Python 3.13.0，pytest 9.2.0。
- 退出码：1。
- 汇总：`135 collected, 134 passed, 1 failed in 2.01s`；本任务新增测试文件 32 个测试全部通过（含正式结果只读核验，无跳过）。
- 按文件：
  - `test_uq_sample_01_r2.py`：32 passed（初测为 27 passed/4 failed/1 skipped）。
  - `test_uq_attr_01_r1_ver02.py`：21 passed。
  - `test_uq_multi_01_r2.py`：56 passed。
  - `test_uq_multi_01_r2_fix01.py`：5 passed。
  - `test_uq_attr_01_r1.py`：1 个既有无关失败，其余通过。

## 4. 失败、阻塞与跳过

- 唯一失败为既有无关套件：`tests/verification/test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration` 第 387 行，期望 `Fraction(123,200)` 实际 `Fraction(27,50)`。该项属 `UQ-ATTR-01-r1` 既有验证测试自身枚举断言，不在本任务范围；本任务未修改该文件。它使整个 `tests/verification` 目录命令退出码为 1，但 `UQ-SAMPLE-01-r2-dev01` 全部 32 个验证测试通过。
- 本任务阻塞：无。初测四处验证夹具缺陷均已按原参照修正并通过；两批中一批失败子例通过；正式结果完整只读核验通过。
- 跳过项：无（本轮正式结果存在，原 skip 分支未触发，正式结果只读测试实际执行并通过）。未执行正式实验/重复正式求值，未做物理或观测验证。

## 5. 实际覆盖与正式结果核验摘要

- 原八组全部覆盖：连续 I 四条件/M 双权重精确矩与抽样方差及 n=2 直接差平方；P0 手算/重排/同值不同键/单条/等值分数与严格类型/m=2 全有序枚举；T 逐行事件/前两行/重复坐标全中/连续 I 与 M 全漏/A 网格最小幅值/支撑与零计数诊断；T 连续 N=100 M/S/C 两权重、C 配对差矩、w=9/10 等权误混偏差；C 四对协方差/加权和差/精度/反向键及 S 算术夹具负修正标记；m=32,100 网格 I/M/S/C 目标、抽样方差、漏尾、MSE 分解与 m=32 特殊矩/J2 锚点；缺失证据/冲突/非法输入/保留与禁返逐项契约；PRNG 配置/种子/阈值/11 个 i 的 j=r=0 回放/全局状态/两批重复汇总与失败批阻断。
- 正式结果只读核验：`manifest.json` 33 格计划与 3300 唯一原生 int 种子、清单 SHA-256 与当前例程/实现一致；`starts.jsonl`/`batches.jsonl` 各 3300 条且逐批完整无失败无未执行；`cell.jsonl` 33 格全部 `batches_completed=100, min_available=100`，`continuous/grid/decomposition` 与独立解析矩/枚举/设计公式精确一致；逐批 items/H 内部恒等式、独立目标误差/平方、零事件诊断 flags、S/C 负修正与 flags 计数核对通过；每格 100 个批贡献独立重算的 `mean.*`/`mcse2.*` 与 `cells.H` 精确一致；`ledger.json` 总计 2,310,000 次求值、3300 完整批、`global_random_unchanged=true`，失败/未执行为 0，`negative_corrections=183`、`single_group_draws=0` 与逐格/逐批 flags 一致。所有分数用分段十进制解析安全读取，无浮点、无容差。
