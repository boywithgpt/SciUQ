# UQ-SAMPLE-01-r2-dev01-fix01｜独立复测参考（先于正式输出与测试修正保存）

## 1. 依据、分支与接触顺序

- 本件仅依据原批准的 `research/briefs/UQ-SAMPLE-01-r2-verification-dev01.md` 与我原独立参照 `docs/verification/UQ-SAMPLE-01-r2-dev01-reference.md`、初测测试 `tests/verification/test_uq_sample_01_r2.py` 及初测记录 `docs/verification/UQ-SAMPLE-01-r2-dev01.md` 独立撰写；保存本件前未查看 `examples/UQ-SAMPLE-01-r2-dev01/` 正式输出，也未读取其内容或开发测试作期望。
- 分支：`codex/research/uq-sample-01`；不写 Git、不改实现/输入/阈值/判据、不审批、不重复正式求值或调用开发结果作期望。
- 数学参照、输入、判据与容差保持原样：验收仍为精确整数/有理数（含标准误平方），无容差；仅修正初测报告指出的四处验证夹具实现错误，补齐因夹具错误中止的缺项、两批中一批失败子例及原⑧组正式结果只读核验。

## 2. 初始参照披露（含分组定义文字）

原独立参照保存于 `docs/verification/UQ-SAMPLE-01-r2-dev01-reference.md`，本轮不改其数学内容。初始参照中的模型与分组定义原文要点如下，作为原判据依据：

- `X,Z` 独立均匀 `[-1,1]`；`P0`：`Y=X^2`；`P1`：`Y=X^2+XZ`。
- “`T-A`：`q_A=1/100`，`I=1{|Z|>1-q_A}=1{|Z|>99/100}`，`Y=X^2+2I`。”
- “`T-B`：`q_B=1/25`，`I=1{|Z|>1-q_B}=1{|Z|>24/25}`，`Y=X^2+2I`。”
- “事件：`J1=1{Y>3/2}`，`J2=1{Y>9/4}`；阈值严格大于。”
- “T 总体有据、分组互斥完备时，由题设给 `w=P(A)=1/2` 或 `9/10`；不同模型不混合。”原参照对 `T` 分组定义不完备的夹具按目标分组定义矛盾处理为 `INCOMPATIBLE`，而计划行缺失归 `MISSING_EVIDENCE`，随机组构成（`M` 只抽到一组）仍按原设计并给 `SINGLE_GROUP_DRAW`。
- 原参照对网格定义、事件概率、各设计估计量/方差、总体方差两种无偏路径与 `NEGATIVE_CORRECTION` 标记、PRNG 回放快照及逐项状态契约均保持不变。

## 3. 初测四处验证夹具实现缺陷的修正依据与原参照差异

初测四项失败均为验证测试自身实现/期望写法错误，不是 `src/sciuq/sample.py` 缺陷；修正不改变原数学参照、输入、阈值或判据：

1. **第②组重排夹具调用错误**
   - 初测错误：`plan_I("P0", 3, r=3, seed=99)` 将批号/种子传给 `Plan`，触发 `TypeError: Plan.__init__() got an unexpected keyword argument 'r'`。
   - 修正依据：`Plan` 仅描述单元计划；`Batch(plan, rows, r, seed)` 才持有批号/种子。修正为保持 `plan_I("P0", 3)` 不变，在 `Batch` 构造中设置 `r=3, seed=99`，再重排保留键的行并核对全部统计量不变。原参照的均值 `5/12`、样本方差 `13/48`、原始二阶矩 `17/48`、`W.Y=13/144` 与键/值去重判据均不变。

2. **第③组 A 网格最小幅值行的 `Y2` 期望量纲错误**
   - 初测错误：两行均为 `Y=y` 时把 `A.Y2` 期望写成 `y`。
   - 修正依据：原参照定义 `Y2` 是 `mean(Y^2)`（`summarize`/原参照原始二阶矩），两行相等时 `Y2=y^2`。对 m=100，`a0=1/200`、`y=1/40000`、`Y2=1/1600000000`；对 m=32，`a0=1/64`、`y=1/4096`、`Y2=1/16777216`。原参照中两行 Y 值、`I=0`、无事件命中与最小幅值合法性判据不变，仅纠正夹具对 `Y2` 的错误断言并补完 m=32 及后续断言。

3. **第⑥组 m=32 特殊对照的 Item/标量比较错误**
   - 初测错误：`expect_ok(ag["A.m4"], pg["P0.m4"])` 将 `Item` 对象作为标量期望值传入，比较失败但两侧 `.value` 均为 `18516290793/1099511627776`。
   - 修正依据：修正为比较标量值 `ag["A.m4"].value == pg["P0.m4"].value`，并完成原测试因中止未执行的全部原参照锚点：A 与 P0 网格 m=32 四阶中心矩相等且为 `18516290793/1099511627776`；A 相对连续目标偏差 `-14197995692826167963/81174881894400000000`；P0 相对连续目标偏差 `-94291245031/1039038488248320`；m=32 A 的 J2 网格偏差 `-1/200`、理论抽样方差 0、相对连续目标 MSE `1/40000`；m=100 A/B 的 Y 均值网格偏差 `-1/120000`、两事件偏差 0；m=32 B 的 J1/J2 偏差 `-7/800`、`-7/1600`。原参照数据完全不变。

4. **第⑧组既有 not-run 占位 CSV 的 `condition` 标签错误**
   - 初测错误：对 M/S/C 占位行期望 `condition==""`，但占位 CSV 使用 `"A+B"` 表示两组总体。
   - 修正依据：`u.cell` 对 M/S/C 的 `Plan.condition` 为 `None` 是正确的计划事实；占位 CSV 的 `condition` 列使用 `"A+B"` 作为分组标签是既有文件约定，不改变计划值。修正验证测试的期望标签为 `p.condition or "A+B"`（I 组仍为条件名），并完成全部 33 行其余字段核验，不删除或弱化任何 CSV 断言。

## 4. 两批中一批失败及重复汇总子例

原第⑧组要求两批完整 P0（每批两个同值输出、批均值 0 与 1）对连续目标重复汇总，另设失败批。本复测明确核验两种失败表述，均属同一重复汇总判据：

- 两批均成功（`planned=2, completed=2, failed=0, unexecuted=0`）：估计值均值 `1/2`，其估计抽样方差 `mcse2=1/4`；连续目标有符号误差均值 `1/6`（`mcse2=1/4`）、平方误差均值 `5/18`（`mcse2=1/36`）；批内估计方差与样本方差均值均为 0；无网格时网格误差项为 `MISSING_EVIDENCE`。
- **两批中一批失败**（`details={0:成功贡献, 1:"RuntimeError: failed"}`, `planned=2`）：`repeat` 必须记 `planned=2, completed=1, failed=1, unexecuted=0`；成功批在 `details`/`available` 中计数为 1，但所有受影响整批汇总（`mean.*`/`mcse2.*`）因 `available=1 != planned=2` 必须为空并给 `MISSING_EVIDENCE`，不得只据单一成功批返回均值或抽样方差；失败批不计入 `unexecuted`。
- 原“两批成功 + 另设一批失败”的计划三批子例保留：`planned=3, completed=2, failed=1, unexecuted=0`；所有受影响汇总为空 `MISSING_EVIDENCE`，`available=2`；缺失未执行的计划第三批则 `failed=0, unexecuted=1`，同样阻断汇总。不得改判据或把失败/未执行批补成成功批。

## 5. 原⑧组正式结果只读核验方法（先于接触正式数据确定）

正式结果目录 `examples/UQ-SAMPLE-01-r2-dev01/` 若存在，只读核验，不调用 `generate` 重复 3300 批正式求值，不补跑，不把开发输出当作期望。核验方法：

1. **安全精确解析超长分数**：正式分数写成十进制整数或 `n/d` 字符串，可能超过 Python 默认整数十进制转换上限。测试中自写分段十进制解析器（每段不超过 1000 位）把字符串转为原生 `int`/`Fraction`，不修改全局整数位数限制，不使用浮点或容差。兼容 `pack` 格式：标量字符串表示 `OK`、空 reason、空 flags；四元列表 `[value,status,reason,flags]` 按原状态解析，非成功值必须为空，绝不把 `null` 当 0。
2. **manifest.json**：核对任务名、Python 3.13、计划 33 格 `i=0..10, j=0..2` 与 `cell(i,j)` 的设计/条件/权重/网格/预算/依据/来源一致，模型和分组支持正确，`independent_units` 对 C 为 `N/2` 其余为 `N`；每格 `seeds` 恰为 `seed_for(i,j,0..99)`，共 3300 个唯一原生 int 种子；核对可用时的示例/实现文件 SHA-256 与清单一致（只读）。
3. **starts.jsonl / batches.jsonl**：均恰 3300 行，`(i,j,r,seed)` 与计划种子一一对应无重复/缺失；`started` 序列与批次结果序列按格对应。每批 `planned=N`、`completed=N`、`failed=0`、`unexecuted=0`、`state="COMPLETE"`；分组计数与计划设计一致（I 为单一条件 N 行，M/S/C 为 A+B=N 行）；`units` 等于该设计独立单位数；`failures` 为空；无失败或未执行求值。
4. **cells.jsonl 与 ledger.json**：33 格全部完成，`planned=100*N`、`completed=100*N`、`failed=0`、`unexecuted=0`、`batches_planned=100`、`batches_completed=100`、`batches_failed=0`、`batches_unexecuted=0`、`min_available=100`、`units` 为 `100*独立单位数`；`available` 中每个重复统计键均 100；`flags` 计数与逐批贡献中的 flags 独立重算一致；`negative_corrections`、`single_group_draws` 与对应 flag 计数一致；ledger 总计 `2310000` 次求值、`3300` 完整批、`min_available=100`、`global_random_unchanged=true`，且各格求和一致。
5. **正式参照与逐批贡献**：
   - 独立用原参照的解析矩/网格枚举/设计公式构造各格的连续与网格目标、理论抽样方差、漏尾概率、偏差与可用 MSE 分解，核对 `cells.continuous/grid/decomposition` 的 `pack` 值、状态、flags（含固定的 `pop.W.V` 超范围项与 `NEGATIVE_CORRECTION` 等）；不拿正式文件自身作为期望。
   - 每批 `items`（`summarize` 层）与 `H`（`compare` 层）的全部条目安全精确解析；核对 `H` 中估计值、估计抽样方差、比例/计数/零指标等与 `items` 对应项完全一致；核对 `H` 中连续/网格有符号误差与平方误差分别等于批估计值减独立目标，平方等于误差平方；核对事件全漏指示与 `NO_HITS/ALL_HITS`、`SAMPLING_ZERO/GRID_EXCLUSION/IMPOSSIBLE_EVENT/UNRESOLVED` 对照诊断（不改变样本结果）；核对 `H` 中 flags 与 `items` 一致。
   - 对每格 100 个批贡献按原重复汇总定义独立计算：对每个键收集 100 个 `H` 值，均值 `sum/100`，均值估计抽样方差 `sum((x-mean)^2)/(100*99)`；与 `cells.H` 中 `mean.*`/`mcse2.*` 精确比较，覆盖所有产生项（估计值、误差、平方误差、批内估计方差、零事件指标等），并核对 `cells.H` 无额外/缺失键。缺任一计划批或非成功值时该受影响汇总必须为空并标 `MISSING_EVIDENCE`，不能只汇总成功批。
6. **只读与不执行正式实验**：测试只打开既有文件读取；不导入/调用 `examples.uq_sample_01_r2.py` 的 `main`/`run_cell`，不调用 `generate` 重放 3300 批，不创建/覆盖任何正式输出。若正式目录或必要文件缺失，标 `UNVERIFIED`/skip，不补跑。
