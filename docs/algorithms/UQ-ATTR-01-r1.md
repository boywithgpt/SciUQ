# UQ-ATTR-01-r1 · dev01 离散合成分析（开发记录草案）

## 实现前登记

2026-12-16；依据 [r1 第 1–44 行](../../research/specifications/UQ-ATTR-01-r1.md)
及 [dev01 人工批准记录](../../ai_research/runs/UQ-ATTR-01-r1-dev01.md)。
批准覆盖原版及 §4 五组判据，不是科学验收。专用分支 `agent/sciuq-updates`，
基线 `43e20f6211b7d8d03334ea11015a17531e3ccb75`。仅限自构的
[基准 §1–3](../../benchmarks/README.md) 和 [清单](../../benchmarks/study.example.json)；
无外来数据、观测、校准、留出集或需引用的外部算法 DOI。清单只给定义，不提供概率。

### 分项记录（共用输入时沿用同一标识）

|问题 / 记录|对象、支持和估计目标|证据与停止条件|
|---|---|---|
|Q1 / A1|M1-v1、A、x=0 的名义标量|保留值，不识别标准差。|
|Q2 / A2、B2|M1-v1、固定 A 或 B；X 为 −1,0,1，概率 1/4,1/2,1/4；Y 为 10+2X+X²，B 加 4|分别枚举条件均值与方差；仅给定目标组成 w 后才算总体。|
|Q3 / 同上|已列模拟情景最小、最大值|不是概率区间，也不约束未列工况。|
|Q4 / A2、A3|A 下 M2-v1 减 M1-v1；前者在后者基础上加 1|同 X、单位、设置和配对键；不推断准确性。缺共同工况不拆分。|
|D / 引用 Q2|两个固定总体假设，下一个独立工况标签；比较报告动作与一次取证的价值|仅使用规格 §3 的独立假设和 §4 的敏感性分支。不把先验赋给 Q2。|
|P（独立模拟例）|两离散时点，分别计算路径峰值的期望、期望路径的峰值、闭带逐点和全路径命中概率|两条或十条等权完整路径；不插值、不外推。|
|Q5 / T1|M3-v1、固定历程 C、两时点的未来观测|缺观测算子和误差、偏差及独立评价，未识别。|
|Q6 / F1|M4-v1、固定历程 D、同一时刻拟议空间点集的物理场|无计算及偏差、适用域和独立参考，未识别。|

均为单位 1，方差为单位平方。固定设置、确定性枚举；只让 X 在组内变化，
整条路径为一个联合实现，输入标识跨模型共享。没有独立随机重复，不估计算法噪声；
无求解误差研究、相关参数细分、模型修正或代理。枚举点数不是独立抽样量。
不删除失败后再归一化；未识别不填零。模型差与方差、权重知识和决策风险分报。

### 预定核对

按原规格 §4：① 名义缺证、两组矩、包络、两个权重的排序、代数临界点及零分母；
② 定向配对、重排、撤键和嵌套；③ D 风险、后验、EVSI、成本与缺证；
④ 两种先验平均、无信息标签及替代先验；⑤ 提取顺序、逐点和同时覆盖及目标隔离。
只接受整数或分数精确相等、代数恒等式和规定状态，任何不符保留首败并报告。
参照方法为六点原点矩、四格联合概率下逐策略总损失和逐路径命中；
开发单测不是独立验证。有限支持全枚举，不涉及随机收敛、区间水平或浮点容差。

## 完成后追加 · dev01 首轮

### 实现及调用

本批新增 `src/sciuq/__init__.py`、`src/sciuq/discrete.py`、`src/sciuq/decision.py`、
`examples/uq_attr_01.py`、`tests/unit/test_uq_attr_01.py` 和本记录
`docs/algorithms/UQ-ATTR-01-r1.md`。工作树版本，未提交。数值实现只用 Python 标准库，
输入限 `int` 或 `fractions.Fraction`，不接受浮点近似；没有种子、网络、AI、求解器或安装步骤。

在仓库根目录使用示例模块 `examples.uq_attr_01` 的 `run()` 返回完整报告；
可用 `.venv/Scripts/python.exe -m examples.uq_attr_01` 打印（本轮由单测调用
`run()`，没有单独执行打印命令）。示例只读本地清单，另按规格给定概率、函数和 D 输入。
下例演示修改权重与移除证据，不需修改基准：

```python
from fractions import Fraction as F
from examples.uq_attr_01 import D, records
from src.sciuq.discrete import conditional, two_groups, paired, paths
from src.sciuq.decision import decision

r = records()
a, b = r["A2"], r["B2"]
nominal = conditional("Q1", r["A1"])
unweighted = two_groups("Q2/Q3", a, b, feasible=(F(1, 2), F(9, 10)))
fixed = two_groups("Q2", a, b, w=F(9, 10))
contrast = paired("Q4", a, r["A3"])
table = decision("D", a, b, **D)
no_prior = decision("D", a, b, **(D | {"prior": None}))
observation = paths("Q5", r["T1"], target="observation")
```

- `Sample(sample_id, x, mass, values, pair_key, replicate, upstream, failure)`：
  完整实现的值元组（标量为单元素），后四项可省；本例重复号 1，无上游耦合。
  缺证用 `None`，失败写明原因，可保留残缺值。`Record` 绑定模型版本、工况、
  响应原文、单位、支持、设计、形状、公共量名 `quantity`、数值设置、来源、
  样本元组、有序坐标和遗漏域 `omissions`。调用方须保证量名、坐标含义和概率来源一致；
  不从自由文本推断对齐、遗漏或独立性。结果保留原记录、失败、列出数、成功数、
  已给质量和问题号；`empty_cells` 只列本次输入的模型×工况×设置内的空格。
  非完整概率律、已声明遗漏或失败阻断受影响的矩和覆盖，不对成功子集归一化。
  结构非法则抛 `TypeError` 或 `ValueError`。
- `conditional` 用 Σpy 和 Σp(y−μ)²；`two_groups` 分开返回组内结果、
  已列成功值的 `envelope`、权重敏感性和 `population`。若 w 未给，后者为 `None`。
  先按工况再按输入分解：W=wVₐ+(1−w)Vᵦ，B=w(1−w)(μₐ−μᵦ)²，
  总方差 W+B；确定性给定 X 后无剩余变动，不做独立算法噪声推断。
  总方差为零时 `shares=None`。`sensitivity` 给出 B−W 的降幂系数、
  多项式实根 `center ± √radius_squared`（无根为 `None`，恒零为 `all`）。
  只在可行闭区间内解释根；以端点和区间内顶点确定差值范围。
  `Fraction` 精确比较，正、负、零对应 `between/within/tie`，跨状态为 `conditional`。
- `paired` 要求同工况、设置、公共量、坐标和单位，按 `(pair_key, replicate, upstream)`
  唯一匹配，复核 X 和概率；对逐键第二项减第一项的差求矩。缺键、错配、嵌套
  等只给停止状态和原记录，不做行对齐或独立化。
- `decision` 的 `weights` 为 H1、H2 各自的 w，`prior` 是 P(H1)，`likelihood`
  为两假设下抽到第一工况的概率，`losses` 为正确、错误、暂缓的损失，`cost` 同量纲。
  D 只处理两种相反严格排序。用联合质量除以标签边缘质量更新；零概率标签无后验。
  取期望损失最小动作，同为最优时优先暂缓；EVSI 为当前最小风险减去标签加权的
  后验最小风险，`consider` 仅净值严格为正时为真，不执行取证。缺先验不算后验或动作，
  缺似然仍可列先验风险，缺损失仍可更新但不决策，缺成本不列净值和建议。
- `paths(..., target="simulation", band=((L1,U1),(L2,U2)))` 按坐标顺序用闭带；
  `mean_peak` 为逐路径最大值的加权均值，`peak_mean` 为逐点均值的最大值。
  每个时点与所有时点均命中分别按实现质量加和，不乘边缘概率。未给带不算覆盖。
  `observation`、`physical` 只返回未识别状态及缺证，不接受模拟命中率替代。

### 实测与复现

2026-12-16，Windows，已有 `.venv`，仅运行下列开发测试一次。修改前：

```text
git branch --show-current
agent/sciuq-updates
git status --short --branch
## agent/sciuq-updates
 M opencode.json
?? ai_research/runs/
?? research/
```

首轮命令和输出：

```text
.venv/Scripts/python.exe -m pytest tests/unit
============================= test session starts =============================
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <repository-root>
collected 13 items

tests\unit\test_uq_attr_01.py .............                              [100%]

============================= 13 passed in 0.11s ==============================
```

测试后工作树：

```text
git status --short --branch
## agent/sciuq-updates
 M opencode.json
?? ai_research/runs/
?? docs/algorithms/
?? examples/
?? research/
?? src/
?? tests/
```

以下为通过的开发断言摘要，不是独立核查报告：

1. A1 名义值 10 无标准差。A2/B2 各 3 点，均值 21/2、29/2，方差均为 9/4。
   无权重总体缺失，包络 [9,17]；w=1/2 与 9/10 时 B 为 4 与 36/25，
   分别组间、组内较大。临界点 1/2±√7/8 并列；零总方差份额未定义。
2. A2/A3 共 3 对，差均为 1，方差 0，重排不变。撤键不报矩；嵌套不分离。
3. D 先验暂缓，风险 3/10；A、B 概率 7/10、3/10，后验 H1 为 5/14、5/6，
   分别暂缓、报组间较大。期望风险 13/50，EVSI 1/25，成本 1/50 时净值
   1/50，成本 1/25 时净值 0 不推荐。缺证分支保留条件结果。
4. E[B(w)]=68/25，B(E[w])=84/25；独立等概率标签 EVSI 为零；
   先验 P(H1)=4/5 时直接报组间较大。
5. P1 两条路径所得两种峰值统计为 2 和 1。P2 十条路径在两个点的闭带
   [0,1] 各漏一条且不同，逐点 9/10，同时 8/10。T1、F1 仍未识别。

首轮无报错、失败、跳过或复测；故意注入的缺失运行保留在单测输入及返回记录中。
无抽样误差估算或有效独立样本量，D 的一个候选标签未实际抽取。未检验连续支持、
浮点稳定性、真实适用性、物理准确度或观测覆盖。未接触独立验证，独立核查、
审查人意见与人工验收均待后续阶段。
