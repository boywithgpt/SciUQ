# UQ-MULTI-01-r2-dev01｜解析多目标归因（开发记录）

## 实现前登记

2026-12-17，独立分支 `agent/sciuq-updates`。依据[用户批准记录](../../ai_research/runs/UQ-MULTI-01-r2-dev01.md)实施[完整 r2](../../research/specifications/UQ-MULTI-01-r2.md)及 §5 八组全部子例。保留原提案及旧结果。版本以任务修订和路径标识，提交哈希缺失；不提交。授权不含科学验收、发布。

目标仅 `simulation`。单次原值 Y、单位 `1`、无量纲标量，无时空、历程、插值或提取。一次实现为同一对 (X,Z)，事件与分位共用响应，按工况条件化，不跨模型配对；没有运行样本、样本 ID、拟合、校准或留出。分布均为 §1、§4 明定的合成假设，无外部数据。只计给定联合律和显式总体权重下的变动；不推断模型偏差、测量、代理、数值离散或物理适用性。无求解器、算法噪声、置信区间或覆盖声明。

### 分项记录（定义及推导以 r2 §2–4 为准）

|待估量及工况|响应、来源、方法与失效边界|预定开发对照（§5）|
|---|---|---|
|条件矩、Sobol 与 Shapley：L-v1 的五个 r|标准联合高斯，X+2Z；条件均值方差给出两次序增量，奇异端点不求逆；独立分解限 r=0|1：独立正态线性表示及端点确定关系|
|条件矩、Sobol：P-v1 的 b=0,1|独立均匀方形，X²+bXZ；主项与交互项分开，ST 不再归一|2：矩形积分|
|条件矩、Sobol、事件：T-v1 A/B|独立均匀方形，q=1/100、1/25；X²+2I，I 指示绝对 Z 严格超过 1−q；分解指示量变异而非事件概率|3、7：分区与严格边界点，常事件只保留概率和原始量|
|条件左分位、损失改善：T-v1 A/B|由两段 CDF 反演，平台取左端；分段截断矩算基准损失，另算两点条件律及平移平方律的损失|4：每组五点、条件规则与分段残差直接积分|
|总体矩、事件、左分位：T-v1 A+B|仅互斥完备且响应对齐，w=P(A) 及依据显式给定；混合 CDF 和全方差公式，不排名|5、7：五个权重、缺证及不相容，保留分组|
|条件矩、Shapley、独立对照：D-v1|均匀边缘零相关，X²；密度 d=0,1 用二阶多项式，奇异律用独立等概率符号；仅边缘和零相关不识别反向增量|6、7：二维积分、符号求和、部分返回与非法密度|
|整批零超越：T-v1 A|假设 n=100 个完整 iid 对，无选择性缺失；两个阈值分别计算，不合并|8：二项零计数项，未知或相关设计拒算|

仅在指定有理测试点计算。精确整数/分数判等，所有字段、原因、禁返字段及排序按 §2 和 §5，不设容差；缺测、跳过、未收集或不符不得报全部通过。无实际抽样、近似或收敛测试。定义来自本题构造与积分，无新增原始文献 DOI/页码；背景线索及局限见 r2 §6。开发者已阅读含答案规格，开发对照不能替代独立推导。

## 接口和复现

从仓库根目录导入 [src/sciuq/multi.py](../../src/sciuq/multi.py)。

```python
from fractions import Fraction as F
from src.sciuq.multi import evaluate, conditional_quantiles

a = dict(model="T-v1", law="r2")
point = evaluate("A", "point", **a, t=F(9, 4), x=F(1, 2), z=1)
loss = evaluate("A", "quantile_loss", **a, p=F(99, 100))
predictions = conditional_quantiles(loss["values"]["rules"], F(1, 2), 1)
population = evaluate("A+B", "mixture", **a, scope="population", disjoint=True,
                      exhaustive=True, aligned=True, w=F(1, 2), weight_basis="r2 §5.5")
miss = evaluate("A", "zero_hits", **a, t=F(3, 2), n=100, design="iid_complete")
partial = evaluate("D未知", "shapley", model="D-v1", law="r2")
```

`evaluate(record, metric, *, model, law=None, target="simulation", scope="conditional", inputs=("X","Z"), **params)` 每次仅判定一项。数值只收 `int` 或 `Fraction`（不含布尔），n 只收正 `int`。`law="r2"` 显式选择对应记录的原始合成假设与参数，不是自动识别；`D未知` 只选择边缘和零相关。缺省、`None` 或 `"nominal"` 不提供输入律。显式给出的模型参数与记录核对；传 `None` 不补。目标另识别 `physical`、`observation`，但不回答。

|记录 ID / model|r2 参数|可请求项|
|---|---|---|
|`L0,L+,L-,L+全,L-全` / `L-v1`|r 依次为 0、1/2、−1/2、1、−1|`moments,shapley,sobol`（非零相关拒绝独立分解）|
|`P0,P1` / `P-v1`|b=0,1|`moments,sobol`|
|`D0,D1,D强,D未知` / `D-v1`|前两者 d=0,1，后两者无密度参数|`moments,shapley`；`sobol` 仅 D0 成立|
|`A,B` / `T-v1`|q=1/100,1/25|`moments,sobol,event(t),point(x,z,t),quantile(p),quantile_loss(p)`；A 另有 `zero_hits(t,n,design)`|
|`A+B` / `T-v1`|`scope="population"`，两组按上述 q|`mixture` 用示例中的五项总体证据；固定 p 与阈值记在 `assumptions`|

- t 取 3/2、9/4；`event,point` 另有 0、3；x,z 在 [−1,1]。p 取 1/2、39/40、1−q 及其左右各 1/1000。w 取 0、49/100、1/2、51/100、1；`weight_basis` 是非空依据说明，三项布尔分别指互斥、完备、响应及单位对齐，未提供即未知。设计 `iid_complete` 表示 100 对完整 iid 且无选择性缺失；`quota,correlated` 不相容，`unknown` 或未提供为缺证。
- `record,condition,model,target,scope,inputs,metric,params,unit,support,response,assumptions` 记录请求和 Y 支持，`status,reason,values,ranking` 逐项返回；未定义为 `None`。总体另有 `groups["A"|"B"]`，含独立的 `moments,sobol,events,quantile` 结果，两个事件与总体 `pi` 都按 t 递增顺序。缺 w 不返回总体区间。
- `values` 按项含 `mean,V,covariance`；`V,raw,S,S_XZ,ST`（事件再加 `pi`）；`V,v_X,v_Z,delta_XZ,delta_ZX,phi`；`Q,branch`（损失另有 `rules,R0,R_X,R_Z,G`）；总体 `q,mean,within,between,V,pi,Q,branch`；漏尾 `pi,zero`；点值 `I,Y,J`。所有归因向量按 (X,Z)，`raw` 再附 XZ。`ranking` 按 `S,ST,phi,G` 分键降序列出并列组，非排名或不可排名为 `None`。`conditional_quantiles(rules,x,z)` 仅求已返回规则的两项点值，坐标非法抛 `ValueError`。
- 计算仅用 Python 标准库 `dataclasses,fractions,math`，内部平方根用整数开方后逐项回平方核对。无 AI、网络、求解器、随机种子或安装步骤。开发单测 [tests/unit/test_uq_multi_01_r2.py](../../tests/unit/test_uq_multi_01_r2.py) 另需 pytest。Windows 在上述分支及同一修订、确认套件可信后，从仓库根目录运行 `.venv/Scripts/python.exe -m pytest tests/unit`。不运行独立验证目录。

## 完成后追加｜2026-12-17

- 实施前 `git branch --show-current` 输出 `agent/sciuq-updates`；`git status --short --branch` 首行为 `## agent/sciuq-updates...origin/agent/sciuq-updates`，其余为已有 10 项 `??` 研究和运行文档，无已跟踪改动。此次只新增本记录及上列源码、单测。未改原始材料或独立验证。
- 已检查单元套件、旧测试的本地导入与虚拟环境。仓库根无 `pyproject.toml`（文件读取提示 `File not found`），不影响指定运行方式。Windows `win32`，Python 3.13.0、pytest 9.2.0、pluggy 1.7.0。运行 `.venv/Scripts/python.exe -m pytest tests/unit` **一次**：`collected 95 items`，`95 passed in 0.23s`（原 13、新 82）；无失败、跳过、修复或复测。
- 八组开发断言按上述判据逐项比较；未见精确值差异。例如 A/B 的整体主效应排名相反，两个严格事件均为 Z 在前；等权总体 39/40 左分位为 1（平台），不是条件分位的平均。单位均为 `1`。没有生成实际样本或可报告的有效样本量；n=100 仅为概率问题的假设输入。未评估外推、经验覆盖或抽样收敛。
- 独立软件验证、技术审查、人工验收待另行记录。物理适用性证据缺失；开发单测不支持工程预测有效性结论。
