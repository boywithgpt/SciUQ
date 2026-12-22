# UQ-SAMPLE-02-v1-plan01｜执行前 FULL 静态预审

2026-12-22 · 审查对象：`src/sciuq/sample02.py`、`tests/unit/test_uq_sample_02_v1.py`、`docs/algorithms/UQ-SAMPLE-02-v1-plan01.md`。依据冻结主卡 [UQ-SAMPLE-02-v1-plan01](../specifications/UQ-SAMPLE-02-v1-plan01.md) §§1–2、表 1–4，以及所引 [r2 §2](../specifications/UQ-SAMPLE-02-r2.md)、[r3 §2](../specifications/UQ-SAMPLE-02-r3.md)、[r4 §2](../specifications/UQ-SAMPLE-02-r4.md)、[r5 §2](../specifications/UQ-SAMPLE-02-r5.md) 与 r3/r4/r5 独立复核中的关键算法、计数、中断和范围结论。仅做静态纸面审查；未运行 Python、编译、pytest 或任何测试，未修改被审文件。

## 分支与状态

- `git branch --show-current`：`codex/research/uq-sample-01`。
- `git status --short --branch`：既有未提交、未跟踪改动较多；本次待审三件均为未跟踪新文件，保留原状；未修改任何被审文件。
- `git diff --stat` / `git diff --cached --stat` 已按审查权限查看；无暂存改动。

## 总体结论

**建议：可作为执行前静态预审放行，允许按批准计划进入单测与独立验证，并交后续终审与 HUMAN 审查；不是最终批准。** 本次范围内未发现阻止运行的 blocker 或 major 发现。三份待审文件的算法实现、精确性、可达性、预算与中断语义、导入绑定及单元测试期待值经纸面核对与冻结卡及 r2/r3/r4/r5 关键结论一致；`tests/unit` 相关执行依赖与既有工作树变动未见运行阻断。

## 逐项核查

### 1. 精确尾概率（`src/sciuq/sample02.py:22-73`）

- `_prefix` 按 `QR'=nQ'R` 的整数递推、`divmod(numerator, ell*q[0])` 整除与负系数检查、历史环形缓存长度 `degree` 与 `j<=ell` 截断均与 r3 §2.2 一致；`n>=1` 且 `span>0` 时 `degree>=1`，`span=0` 由 `u<0`/`u>=span` 分支提前返回，无隐含除零或空历史访问。
- `_counts` 去除首尾零后平移支持；`u<0` 返回 0、`u>=span` 返回 1；左尾短于或等于右尾时取 `_prefix(q,n,u)`，否则反转 `q` 后累计至 `span-u-1`，以严格补集 `P(T>s)` 相减，并列 `T=s` 保留在左尾，符合 r3 §2.2。
- `_Search.feasible` 使用 `20*numerator >= denominator` 整数交叉乘，等于 1/20 判为可行，与覆盖端点定义一致。

### 2. I/M 二分、S 与等权 C 扫描（`95-129`、`176-214`）

- I/M：块 `(scale-mid, mid)` 表示单个命中概率 `mid/scale`，`n=N`；`left=0` 可行、`right=scale+1` 为已知不可行哨兵；返回 `Fraction(left,scale)`，宽度界 `1/scale` 并截于 1，与 r3 §§2.1、2.3 一致。
- S：块按独立 A/B 行因子构造，系数置于 0、1、a、a+1，`a=1` 时合并单命中项；`n=k=N/2`；目标 `a*i+j`、分母 `(a+1)*scale`；单调边界扫描起点 `(0,scale)`，可行则 `i++`、不可行则 `j--`，命中数上界与 r3 一致；宽度界 `1/scale`。
- 等权 C（`paired=True`）：块 `(scale-i-j, i, j)` 对应 0、1、2 分质量，`i+j<=scale` 三角域；越界点仅做免费坐标 `j-=1` 后再继续，不调用尾判定；目标 `i+2*j`、分母 `2*scale`；宽度界 `3/(2*scale)`，与 r3 §2.1–2.3 一致。
- 最高分 `s==maximum` 在预算检查前直接返回 `(1,1,True,0)`；其余 `s` 下中断返回 `(0,1,False,calls)`，符合主卡“其余可退回 [0,1]”。

### 3. 非等权 C 与解析起始范围（`132-173`）

- 固定 `r=4`：`d=32*scale` 即 `D=8rM`，`units=10*d=8J`，满足 `X+8Y+Z=10D·θ=8H`；`_lines` 先产补面线 `x=y`（`j=0..scale`，`z=32j`），后产普通线（`i=0..scale`、`j=0..i`），与主卡“补面 j 递增、普通 i 再 j 递增”和 r4/r5 一致。
- 补面线：`offset=z, slope=9, end=d`；普通线：`offset=x+z, slope=8, end=x`；`start=max(z, floor((best-offset)/slope)+1)` 实现严格改善，`stop=min(end, floor((ceiling-offset)/slope))` 包含与解析上端相等的点，排除严格超过解析上端点；`Fraction` 的 `//` 提供精确 floor，无浮点。
- 解析范围：`k=50/200/800` 映射到 `factor=4/2/1`，`b=41*factor/10000` 依次为 `0.0164/0.0082/0.0041`，`a₀=44*factor/1000` 依次为 `0.176/0.088/0.044`，`t=s/(10k)`，`low=max(0,t-b)`（实现另对 0 取 max）、`cap=min(1,t+a₀)`；其余 `k` 用 `[0,1]`，精确常数及有理数运算与主卡表 4、r5 §2.1–2.2 一致。
- 完整结果 `lo=best/units=max(L0,G)`、`hi=min(cap, lo+9/(40*scale))` 与 r5 §2.2 `[max(L0,G), min(C0, max(L0,G)+e)]` 精确一致；`e=9/(40*scale)` 对应 `(2r+1)/(10rM)`。
- 中断返回 `Result(best/units, cap, False, search.calls)`：`best` 初值 `L0*units`，仅在可行判定后更新；由最后普通线 `X=Z=D` 最大目标为 1 取 `R=1`，得 `C_live=min(C0,max(h/J,1)+e)=C0=cap`，满足 r5 §2.4 与主卡中断包含要求；未完成的未判点不当作失败，不超预算，不标完成。

### 4. 输入契约与异常（`17-20`、`61-73`、`183-204`）

- `_integer` 以 `type(value) is not int` 拒绝 `bool` 及非整数，类型错误抛 `TypeError`；其余取值错误抛 `ValueError`。
- `tail`：非 tuple 抛 `TypeError`；`n`、`s`、各质量非整数抛 `TypeError`；空元组、全零、负质量、`n<1` 抛 `ValueError`；返回精确 `Fraction`。
- `upper`：`design` 仅接受 `"I"/"M"/"S"/"C"`；I 的 `a` 仅允许 `None`（非 `None` 的整数给 `ValueError`，非整数给 `TypeError`）；M/S/C 的 `a` 必须为整数 1 或 9；`N,s,scale,budget` 为整数；`N>=1`、`scale>=1`、`budget>=0`；S/C 的 N 必须为偶数；S/C 可达性条件 `0<=s<=max` 且 `s - a*min(n, s//a) <= n` 与可达得分集合等价；I/M 要求 `0<=s<=N`。
- 异常检查顺序与单元测试预期一致，未发现错误类型或遗漏可达性边界。

### 5. 算法记录（`docs/algorithms/UQ-SAMPLE-02-v1-plan01.md`）

- 目标、支持、目标量、权重、参数域、设计定义、排除主张与冻结卡一致；未从软件检查推出物理、外推、配对差、包络或同时覆盖结论。
- 算法描述（短尾递推、二分/扫描、非等权 C 的 `r=4`、`D=32·scale`、`8H=X+8Y+Z/10D` 单位、补面优先、严格改善、解析常数、完整下端/上端、中断 `R=1` 与预算口径）与实现一致。
- 明确记录了当前仅静态自核、未执行 Python/编译/单测/实验、无版本/数值/性能结论，未将待执行内容写成已完成。

### 6. 单元测试期待值纸面复核（`tests/unit/test_uq_sample_02_v1.py`）

- `TailTests`：`(0,2,0)` 的退化支持、`(1,19)` 阈值等号、`(3,0,1)` 右尾补集、`(0,1,0,3)` 与 `(1,1)` 左尾、`(1,0,0,1)` 等分，均与实现纸面结果一致；异常分类正确。
- `UpperTests.test_bad_arguments`：非整数/`bool` 的 `TypeError` 与各类非法设计、权重、偶数 N、不可达 s、scale/budget 的 `ValueError` 均符合契约。
- 最高分零预算、I/M 阈值等号与 5 次预算边界、S/C 小例端点、等权与非等权 C 的 `3/4`、`31/40`、`1185/1280`、`1257/1280` 等期待值经纸面推导与实现一致。
- 中断测试通过 patch `_counts` 核对实际尾判定次数等于 `result.calls`；预算 `0..full.calls-1` 均应为未完成、`calls==budget`，且夹逼包含完整结果；`budget==full.calls` 应重现完整结果，逻辑成立。
- 解析起始测试 `k=50/200/800` 零预算端点及 `k=50,s=250` 的 `(4836/10000, 676/1000)` 与实现精确一致；有理幂比较方向符合预期。

## 导入、绑定与执行依赖

- `src/sciuq/sample02.py` 仅使用标准库 `dataclasses`、`fractions`；无 I/O、随机、网络、AI、环境读取或全局可变状态，结果为确定性精确有理数。
- `tests/unit/test_uq_sample_02_v1.py` 仅使用标准库 `unittest`、`unittest.mock`、`fractions` 以及 `src.sciuq.sample02`；无文件、随机或网络副作用。
- `.venv/Scripts/python.exe`、`.venv/Scripts/pytest.exe` 存在，`pyvenv.cfg` 为 Python 3.13.0；既有 `tests/unit/__pycache__` 显示 pytest 9.2.0 编译痕迹。项目根目录运行 `.venv/Scripts/python.exe -m pytest tests/unit` 时 `from src.sciuq import ...` 与既有 `from tests.unit import ...` 的导入方式已有先例。
- 既有 `tests/unit` 文件（`test_uq_sample_01_r2.py`、`test_uq_sample_01_r3.py`、`test_uq_sample_01_r4.py`、`test_uq_multi_01_r2.py`、`test_uq_attr_01.py`）依赖的 `src/sciuq/sample.py`、`examples/uq_sample_01_r2.py`、`examples/UQ-SAMPLE-01-r2-dev01/*`、`examples/uq_attr_01.py`、`src/sciuq/decision.py`、`src/sciuq/discrete.py` 均存在且未在本次工作树变动中被删除或修改；被删除的 `tests/verification/test_uq_attr_01_r1.py` 不在 `tests/unit` 依赖路径；`tests/verification/active/` 仅含 `README.md`。未发现既有变动造成的运行阻断。
- 原 SAMPLE-01 独立验证历史不在 `tests/unit` 依赖范围内，本次未以其作为新核心验证依据。

## 发现（无 blocker / major）

| 编号 | 等级/类别 | 位置 | 问题与缺失证据 |
|---|---|---|---|
| PRE-m1 | minor / verification（测试收集核对） | `tests/unit/test_uq_sample_02_v1.py:10,33` | 新单测类名 `TailTests`/`UpperTests` 为 `unittest.TestCase` 子类；按 pytest 对 `unittest.TestCase` 的收集规则应可收集，但本次未运行确认。执行后须核对实际收集到 7 个测试方法（`TailTests` 2 个、`UpperTests` 5 个）；若零收集或漏收集按“未验证”处理，不得把未收集当作通过。 |
| PRE-m2 | minor / interface（返回字段契约表述） | 冻结主卡 §1；`src/sciuq/sample02.py:7-14`；`tests/unit/test_uq_sample_02_v1.py:57,83` | 主卡写“返回字段 lo,hi,complete,calls”，实现为 frozen dataclass `Result` 的属性访问，单测引用 `core.Result`；建议执行记录/盲验说明通过 `upper` 返回对象的属性读取，不依赖内部类名或映射式下标。缺失证据：无，仅接口文字澄清。 |
| PRE-m3 | minor / evidence（基线 HEAD 未核验） | `docs/algorithms/UQ-SAMPLE-02-v1-plan01.md:7` | 算法记录声称基线 `HEAD cfbb60d595644c8138142134d301bd78a68a7d60`；授权 shell 仅含 `git branch --show-current`、`git status --short --branch`、`git diff --stat`、`git diff --cached --stat`，未执行 `git rev-parse`，该哈希未独立核验。缺失证据：一次授权范围内的 HEAD 哈希确认。 |

## 未核项与边界

- 未执行 Python、`compileall`、单元测试或任何实验；上述“应通过/一致”均为静态纸面判断，不构成运行通过证据。
- 独立盲验参照、`tests/verification/active/` 测试、0-token 语法检查、唯一一次 active pytest 及终审均尚未进行。
- 本审查不批准最终验收、合并、发布、成本实验、性能结论或物理有效性；后续同一审查任务待实测后再做规定的一次终审。
