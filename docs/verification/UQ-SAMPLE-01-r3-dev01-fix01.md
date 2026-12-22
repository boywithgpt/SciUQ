# UQ-SAMPLE-01-r3-dev01-fix01｜限定独立复测执行记录

2026-12-18。授权：`ai_research/runs/UQ-SAMPLE-01-r3-dev01.md` 第 1–5 行及原无答案任务书两份。本次只做唯一限定独立复测；批准内容、输入、范围与判据不变。首次证据、初始参照、旧测试与源码均保留未改。

## 工作区与文件

```text
git branch --show-current
codex/research/uq-sample-01
git status --short --branch
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
```

- 保留原样：`docs/verification/UQ-SAMPLE-01-r3-dev01-reference.md`、`docs/verification/UQ-SAMPLE-01-r3-dev01.md`、源码、旧测试、历史结果与清单。
- 本次新增参照：`docs/verification/UQ-SAMPLE-01-r3-dev01-fix01-reference.md`（先于夹具编辑保存）。
- 本次唯一编辑的文件：`tests/verification/test_uq_sample_01_r3.py`。
- 本次记录：`docs/verification/UQ-SAMPLE-01-r3-dev01-fix01.md`。

## 静检与修订（执行前）

依 `UQ-SAMPLE-01-r3-dev01-fix01-reference.md` 记录的原失败语句、依据和独立推导，仅修正验证夹具自身问题，未按实现/输出反选期望，未删减子例、未放宽或跳过断言：

1. 第4组 J1 配额误用偏差由误写 `3/100` 更正为 `3/250`（`1/40 - 13/1000 = 12/1000 = 3/250`）；Y 的 `3/125`、J2 的 `3/500` 不变。
2. 第7组 7b 分支由 `changes.get("partition_ok") in (False, None)` 更正为 `"partition_ok" in changes`，避免缺失键 `.get()` 返回 `None` 误入 partition 分支；缺权重/来源保留等行描述 `pop.desc.Y=29/16, DESCRIPTIVE_ONLY`，partition 已知/未知仍要求组合描述与总体推断缺证/冲突。
3. 第7组字段缺失成功复用夹具改用 `good1=replace(good,r=1)` 的 `hg1`，使 `repeat` 的批号与键1一致；其余缺字段断言不变。
4. 第8组 S/C 的 `pop.Y` 按目标权重 `w*meanA+(1-w)*meanB` 核对，等行描述另查 `pop.desc.Y`；I/M 才要求总体均值等于全批行均值；补齐 S/C 组内方差、总体方差、差矩、协方差与 `NEGATIVE_CORRECTION` 标志等既有断言。
5. 执行前已按任务书静态复核首次中断后的受阻断言：第7组其余 7b、C 丢键、M 全 A、S/C 单条、选择性失败、依赖/共享、7e 对齐、7c/d/f、三组重复批 R=2、两冲突、两有效全漏、隔离拒绝；第8组 i=8…10 重放、P0 重复/失败/未执行/缺字段、计划/版本/种子隔离及历史只读解析（四元 list/OUT/分数/标签）。未再发现需改的期望值，除上述夹具分支与复用批号问题。

## 实际执行（唯一一次）

在可信工作区 `<repo>` 执行一次：

```text
.venv/Scripts/python.exe -m pytest tests/verification
```

实际输出摘要：

```text
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <repo>
collected 143 items
tests\verification\test_uq_attr_01_r1.py ...........F.........           [ 14%]
tests\verification\test_uq_attr_01_r1_ver02.py .....................     [ 29%]
tests\verification\test_uq_multi_01_r2.py .............................. [ 50%]
..........................                                               [ 68%]
tests\verification\test_uq_multi_01_r2_fix01.py .....                    [ 72%]
tests\verification\test_uq_sample_01_r2.py ............................. [ 92%]
...                                                                      [ 94%]
tests\verification\test_uq_sample_01_r3.py ........                      [100%]
1 failed, 142 passed in 3.99s
EXITCODE=1
```

- 退出状态：1（因唯一无关既有失败；r3 验证文件全部通过）。
- 收集 143、通过 142、失败 1、跳过 0、错误 0；未重试、未修复失败、未安装依赖、未运行示例或正式实验。

## 按组实际执行与未查项

本次 `tests/verification/test_uq_sample_01_r3.py` 的 8 个测试函数全部执行到结束并全部通过（`........`），首次因步数/失败中断的下游部分本次均已执行：

|组|本次执行结果与范围|未查/限制|
|---|---|---|
|①|通过：连续 I 四条件、M 双权重 n=2/100/400 原点矩→均值/方差/四阶中心矩、均值抽样方差、理论 W.V、n=2 差平方直接推导、事件概率/方差/漏尾、P0/P1/T/M 锚点|未作夹具外组合穷举；非正式抽样|
|②|通过：P0 三行重排/常值/单条；m=2 全16网格批 n=16 有限样本 V=1/15；256 个有序双行批逐批均值/S²/W.Y、等概率分布/矩；M N=100 9/10 与 18/20 分别构造、目标的精确一致；float/bool/str/Decimal 与计划非法值拒绝|未作夹具外异常类型组合穷举|
|③|通过：A/B 严格阈值等号、J1/J2 9/4 等号；前两行 N=2 批、全命中批；I-A m=100/32 异键两批号夹具、全漏控制 `SAMPLING_ZERO`/`GRID_EXCLUSION`、重复汇总；支持诊断、`zero_reason` 证据边界、缺支持阻断|无本组中断项；不声称物理事件验证|
|④|通过：连续 T M/S/C 两权重、N=100；独立单位数、总体 Y/J1/J2/V、理论精度/漏尾、A/B 组内、B−A 方向与差矩、C 配对协方差（含 `Var(X²)` 修正）、S/C 两式总体方差、w=9/10 配额误用 Y/J1/J2 偏差、两事件漏尾|无本组中断项；通过为精确合成算术断言|
|⑤|通过：F4 S/C 双权重 N=8 非网格；按键倒序配对保留、组内/等行描述/总体加权、协方差/差/加权和、C 与 S 两种总体方差表达、S 负修正 `-89/128` 与 `NEGATIVE_CORRECTION`、C 零修正、两事件按对和/差、w=9/10 目标与等行描述|无本组中断项|
|⑥|通过：两网格 m=32/100 × 10 配置共20计划；连续积分与独立网格枚举构造目标/理论精度，逐项核对 reference/grid/decomposition；bias=160、mse=152、blocked=8；网格偏差、理论 MSE、四阶矩、尾带质量、漏尾；S/C `pop.W.V`、`pop.mse_cont.V` 显式不支持；非网格无网格证据；P1 锚点|S/C 总体 V 理论 MSE 按契约不支持并核对为空，不能给数值|
|⑦|通过：7a S/C F4 缺 B 末行/整 B/计划50缺B 与 R=2；7b 缺 w/来源/设计/依据/配对键、partition False/None、设计未知/名义；M 全 A `SINGLE_GROUP_DRAW` 与删行；S/C 每组一条；选择性失败；依赖强套 iid、I 依赖、S 共享及跨组共享键；7e M/S/C/P0 四种对齐状态与正常对照；7c/d 三基本错配变体+合法批 R=2、撤 w、去第二对一键、非法 Y；7f 完整/丢键/无权重；重复键、非法/未支持 w、负/零/奇数 N、目标、未知设计/条件/网格、I 带权重、单位/支持/依据缺证；生成拒绝；两冲突批、两有效全漏批、计划/网格/权重/版本/种子/依据/字段隔离拒拼；缺字段系列|无本组中断项；未穷举夹具外状态组合；部分 reason 仅核对非空与状态，未把所有自由文本措辞作为判据|
|⑧|通过：3300 种子/预算、11×3 计划元数据、阈值边界；i=0…10 全部首轮流 `j=r=0` 的整数抽取、标签、坐标、配对、逐行响应、批均值/方差/组内量/差矩/协方差/总体 V 与误差平方；全局 random 状态不变；i=7/9 等行描述与目标加权均值；P0 两批重复汇总、失败/未执行/字段缺失；历史33格只读检查（manifest/ledger、3300 starts/batches、33 cells、种子/状态/完成/失败/未执行/计数/单位/诊断标签、独立目标连续/网格/分解值核对）|历史只读未从历史原始行重算全部 3300 批样本统计，也未独立重算历史 cells 聚合 H 均值/MCSE 数值；依赖既有归档中已存字段/摘要并按只读核对；正式实验未运行、未补跑|

## 失败详情（唯一失败，与 r3 无关）

`tests/verification/test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration` 失败：

```text
assert expected[("between", "defer")] == F(123, 200)
E assert Fraction(27, 50) == Fraction(123, 200)
```

该失败为既有其他任务测试 `UQ-ATTR-01-r1` 的断言，不属于本次 r3 新入口或 r3 验证文件，首次执行已出现且本次原样重现；未修改、未重试、未跳过。它使整体命令退出码为 1，但不影响本表所述 r3 文件 8/8 测试通过事实；整体测试套件判定仍须按失败及所有者处理，不由本阶段修复。

## 独立性限制与结论

- 独立性限制沿用并保持披露：预先接触批准记录、git 文件名、实现/算法/开发单测用于公共字段映射；原参照已知勘误保留未改，本次 fix01 参照补充 J1 偏差和夹具自身错误；测试期望由独立定义推导，不按实现输出反选。
- 本次只执行一次验证命令，未再修正/重试；未改实现、旧测试、历史材料或原参照；未运行示例入口或正式实验；新增正式求值 0。
- 结论：r3 验证文件 8 个测试函数全部通过，首次中断的下游核验已按原定义执行；但整体 `pytest tests/verification` 以退出码 1 结束（1 项无关既有 `UQ-ATTR-01-r1` 失败），因此不能表述为整个验证套件全通过。数值通过只代表合成夹具上的精确软件核对，不构成物理验证、统计覆盖或科学验收。历史只读与未穷举范围见上表限制。
