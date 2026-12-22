# UQ-SAMPLE-01-r3-dev01-fix01｜限定独立复测参照与夹具修订记录

2026-12-18。授权与范围沿用 `ai_research/runs/UQ-SAMPLE-01-r3-dev01.md` 第 1–5 行及 `research/briefs/UQ-SAMPLE-01-r3-verification-dev01.md`、`research/briefs/UQ-SAMPLE-01-r2-verification-dev01.md`；输入、判据与八组全部子例不变。首次记录与原始证据保留：

- 首次参照：`docs/verification/UQ-SAMPLE-01-r3-dev01-reference.md`（保留原样，含第9节勘误）
- 首次执行记录：`docs/verification/UQ-SAMPLE-01-r3-dev01.md`
- 首次测试运行结果：收集143，139通过，4失败，退出码1（`tests/verification/test_uq_sample_01_r3.py` 中5组通过、3组失败）
- 源码、旧测试、历史结果与清单均未改动。

## 1. 接触与独立性披露

本阶段只允许修正首次记录已定位的 r3 验证夹具自身问题。此前已接触：批准记录、git 文件名、公共实现 `src/sciuq/sample_r3.py`/`sample.py`、算法记录及开发单测（用于公共字段/键映射）；首次执行报告已披露这些限制。本参照期望仍由任务书定义独立推导；不按实现或首次输出反选答案。所有修订只发生在 `tests/verification/test_uq_sample_01_r3.py`，不修改实现、参照原文、旧测试或历史文件。

## 2. 首次失败语句、依据与修订

### 2.1 第4组 J1 配额误用偏差（原测试 line 662）

原失败语句：

```python
assert (sa["J1"] + sb["J1"]) / 2 - ref["pop.J1"].value == F(3, 100)
```

依据与独立推导：T 组 J1=I，题设 `p_A=1/100`，`p_B=1/25`；S/C 固定配额每行等数时，误用等行权重 `1/2` 的混合物为

`(p_A+p_B)/2 = (1/100+1/25)/2 = 1/40 = 25/1000`。

目标权重点估计（w=9/10 为 A、1/10 为 B）为

`w p_A +(1-w) p_B = 9/10·1/100 + 1/10·1/25 = 13/1000`。

偏差 `1/40 - 13/1000 = 25/1000 - 13/1000 = 12/1000 = 3/250`（此前误写 `3/100`，系把组间差 `p_B-p_A=3/100` 误当作乘以 `|1/2-w|=2/5` 后的偏差；J2 的 `3/500` 与 Y 的 `3/125` 经复核无误）。首次记录已确认实现 `ref["pop.J1"]=13/1000` 符合题设，失败为验证参照/测试算术误写，不是实现缺陷。

必要修订：仅把测试期望由 `F(3, 100)` 改为 `F(3, 250)`。原参照 `docs/verification/UQ-SAMPLE-01-r3-dev01-reference.md` 保留不改，其同处 `3/100` 错误以本记录更正为准。

### 2.2 第7组缺权重/来源与 partition 分支（原测试 line 1035–1037）

原失败语句：

```python
if changes.get("partition_ok") in (False, None):
    assert_absent(s["pop.desc.Y"], state)
```

依据与独立分析：本循环含 `dict(w=None)`、`dict(source=None)`、`dict(partition_ok=False)`、`dict(partition_ok=None)`。对前两项，`changes.get("partition_ok")` 返回 `None`，而 `None in (False, None)` 为真，错误进入 partition 分支。任务书 r2 第16–18行/r3 第7行要求：缺权重或权重来源时“不据行数推总体”，但等行描述是独立的描述量，需保留并标 `DESCRIPTIVE_ONLY`；已知分组重叠/不完备（partition_ok=False）按已知矛盾 `INCOMPATIBLE`，完备性未知（None）按缺证 `MISSING_EVIDENCE`，二者阻断组合描述与总体加权推断。首次输出中缺权重/来源时 `pop.desc.Y=29/16, OK, DESCRIPTIVE_ONLY` 符合该定义。

必要修订：

- 条件改为 `if "partition_ok" in changes:`；保留 partition false/None 时 `pop.desc.Y` 按 `CONFLICT`/`MISSING` 为空的断言（依据上述规则）。
- `elif "w" in changes or "source" in changes:` 时核对 `pop.desc.Y=29/16`、`DESCRIPTIVE_ONLY`；原总体字段/加权字段为空与 D/pair 不变断言全部保留。

### 2.3 第7组受阻下游静态核对及必要夹具修订

按授权对首次中断后的下游断言逐项静态复核（字段、适用域、分支、重复批、隔离、历史只读解析）：

- 7b 设计/依据缺失/未知/名义值：A/B 行描述保留 `DESCRIPTIVE_ONLY`，推断、总体与 D 字段 `MISSING`，`s.pairs is None`；`batch.units`、`pair.n`、`pop.Y` 缺证与 compare H 阻断均与任务书一致，无需改值。
- 7b C 丢配对键：A/B 边际点估计、pop/D 点估计保留，`pair.cov/D.W/pop.W/pop.V/pop.V_alt/D.correction/batch.units/pair.n` 缺证；`pop.zero` 样本事实保留、compare H 因 `pair.n` 缺证阻断；符合“禁猜配、禁改独立、C 概率解释需配对证据”。
- M N=100 w=9/10 全 A：`SINGLE_GROUP_DRAW` 标记、事件 `K`/`zero` 与 compare 零指示 `SAMPLING_ZERO`；删末行缺证且不重定 N；已核对字段适用域为 `pop.*`。
- S/C 每组一条：点估计保留、依赖样本方差/协方差量 `MISSING`、事件计数事实与 `SAMPLING_ZERO` 保留；通过。
- 选择性失败、依赖强套 iid、M 已知依赖、I-P0 依赖、S 已知共享、S 跨组共享键（A/B 同配对键触发 `CONFLICT`；C 按设计共享输入不构成冲突）：字段/状态/保留量静态核对一致。
- 7e 对齐（M、S/C、P0 三行；unit="kg", support_ok=False, unit=None, support_ok=None）：已知冲突 `CONFLICT`、未知 `MISSING`；单组原始 Y 描述在单位明确一致且支持对齐时可保留原标签（kg）并标 `DESCRIPTIVE_ONLY`，跨组合并/事件派生/参照阻断；M 只查 `pop` 推断域；与任务书 r2 第9行、r3 第7节一致。
- 7c/d/f 与 R=2：三基本错配变体（none/mixed/all）逐行响应、命中计数、`K` 保留 `DESCRIPTIVE_ONLY`、设计型字段禁返；合法批 B 改为 A 坐标重算；冲突+合法 R=2 仅合法批贡献；两冲突批 available=0、两有效全漏批 available=2 且零指示均值1/MCSE²0；增补变体（撤 w、去一键、非法 Y）与 7f 完整/丢键/无权重的字段及 reason 静态核对一致。重复索引/批号：合法批 r=1，冲突/缺失 r=0；种子为 None 时允许，若为整数则须唯一。
- 7d 域/预算：重复键 `INVALID_DOMAIN`，非法 w 范围 `INVALID_DOMAIN`、合法未支持 w `OUT_OF_SCOPE`，负/零 N 与 S/C 奇数 N `INVALID_DOMAIN`，非 simulation 目标 `OUT_OF_SCOPE`，未知设计/条件/网格、I 带权重、单位/支持/依据缺失状态均按优先级核对；无需改值。
- **受阻下游发现的夹具问题（必要修订）**：`repeat` 的“字段缺失”成功复用夹具原写为

```python
hmiss = u.compare(u.summarize(good))   # good r=0
del hmiss["pop.Y"]
repm = u.repeat(good.plan, {0: hmiss, 1: hg0}, 2)  # hg0 仍为 r=0
```

`repeat` 要求贡献批号 `h.r == details` 的键；把 r=0 的 `hg0` 放在键1会触发批号不匹配 `ValueError`，使该成功用例变成异常。依任务书“批号不同/计划完整 R=2”构造 `good1 = replace(good, r=1)`、`hg1 = u.compare(u.summarize(good1))`，改为 `u.repeat(good.plan, {0: hmiss, 1: hg1}, 2)`；其余缺字段断言（completed=2、available["pop.Y"]=1、series field absent、mean 缺证）不变。首次记录中其他 repeat 调用已逐一核对索引 r 与 details 键一致（7a/7c/d/R=2/对齐/两冲突/两全漏/版本/重复种子/缺失字段），无需改动。
- 隔离拒绝：计划 n/m/w/basis/source/版本差异、重复种子、字段替换、非 Contributions、非法 planned 均按既有权重阻断；静态核对无改值。
- 历史只读解析：`manifest/ledger/cells/starts/batches` 字段与格式（四元 list 记录、OUT 记录、有理数/整数、H 标志标签、可用计数）静态核对；保持原始只读、不运行示例入口。对 `reference()` 的 S 设计 `pair.cov` 不附加 `DESIGN_ZERO`（仅 `summarize` 样本项带该标志），历史存储值与独立 `expected_reference`/`expected_decomposition` 的依据一致。

### 2.4 第8组 S/C 总体与等行描述口径（原测试 line 1610）

原失败语句（位于 `test_group_8_replay_repeat_isolation_and_history`）：

```python
scope = cond if design == "I" else "pop"
assert_ok(s[scope + ".Y"], avg(ys))
assert_ok(s[scope + ".desc.Y"], avg(ys), DESC)
```

依据与独立推导：对 I/M 设计 `scope` 为条件或 pop，`Y` 点估计是 iid/总体直接平均，等于全批行均值 `avg(ys)`；对 S/C 固定配额设计，行数固定为 A/B 各 50，`pop.Y` 是目标权重估计

`w·mean_A +(1-w)·mean_B`，而 `pop.desc.Y` 是等行描述 `(mean_A+mean_B)/2 = avg(ys)`（两组合计100行等数时）。w=1/2 时两者数值相同，w=9/10（i=7 S、i=9 C）不同。首次输出 i=7 实际 `pop.Y=1474543/5000000`、等行 `309659/1000000`，实现符合题设；原测试把 S/C 的 `pop.Y` 错误要求为 `avg(ys)`。

必要修订：

- 保留所有设计的 `assert_ok(s[scope+".desc.Y"], avg(ys), DESC)`；
- `if design in ("I", "M"):` 才断言 `s[scope+".Y"]==avg(ys)` 与 `s[scope+".V"]==svar(ys)`；
- S/C 分支按独立重放行计算 `ays/bys`、`ma/mb`，逐项断言 `A.Y=ma`、`B.Y=mb`、`pop.desc.Y=(ma+mb)/2 (DESCRIPTIVE_ONLY)`、`pop.Y=w*ma+(1-w)*mb`、`D.Y=mb-ma`、`A/B.V`、`pop.V/V_alt`（由样本原始二阶矩/组内组间公式独立计算并处理 `NEGATIVE_CORRECTION` 标志）、`D.correction`、`D.W.Y`、`pair.cov.Y`（S 为0且带 `DESIGN_ZERO`，C 为配对协方差）。其余 replay/H 误差平方、随机状态、P0 重复/失败/未执行/字段缺失及历史只读断言全部保留。
- 静态复核 i=8、9、10 重放：行键唯一、C 配对为同坐标同 pair、均值/方差/组间差值公式、H 连续/网格误差平方、历史解析与 `repeat` 批号均已核对；P0 缺失字段复测复用上节修正的 `hg1` 问题不影响本组独立 P0 调用（本组 P0 已用 r=0/1 正确批对象）。历史只读解析保留四元 list/null/分数兼容并只读文件。

## 3. 本次修订清单与保留声明

仅修改 `tests/verification/test_uq_sample_01_r3.py`：

1. 第4组 J1 偏差期望 `3/100` → `3/250`。
2. 第7组分支 `changes.get("partition_ok") in (False, None)` → `"partition_ok" in changes`（保留全部情形与断言）。
3. 第7组字段缺失成功复用夹具使用 `r=1` 的 `hg1`（`good1=replace(good,r=1)`）。
4. 第8组 S/C 的 `pop.Y` 目标加权与等行描述分开，补回首次中断后的全部目标/方差/协方差/K/隔离/历史断言（原断言全部保留，仅纠正适用域与口径）。

不修改：原参照、首次报告、首次失败证据、实现、旧测试、历史结果、清单；不删减八组子例；不放宽阈值或跳过；不运行示例/正式实验。确认分支与可信工作区后仅执行一次 `.venv/Scripts/python.exe -m pytest tests/verification`；若再失败即停止并记录，不再修正重试。
