# UQ-SAMPLE-01-r2-dev01｜有限样本传播（开发记录草案）

## 实现前登记 · 2026-12-17

仅用于通用合成 `simulation`。依据 [人工决定](../../ai_research/runs/UQ-SAMPLE-01-r2-dev01.md)
锁定 [r2 全文](../../research/specifications/UQ-SAMPLE-01-r2.md)（下称 §）、八组及全部子例、
一次 2,310,000 标量求值和 `codex/research/uq-sample-01`。开发证据不是科学验收。
无提交。原材料限 §1–6；无真实数据、训练、校准、留出、测量、代理、模型偏差、求解噪声或历史外推。
推导与存在条件见 §3（有界，四阶矩有限），外部原文 DOI/页码本任务未另核查。

### 共用记录及逐项定义

确定性标量原值 Y，单位 1，无时空聚合。组内 X、Z 独立，连续均匀于 [−1,1]；
网格参照改为独立等概率符号和 m 个中点幅值，有放回。二者分别计算，不混用。
P-v1 P0/P1 为 X²+bXZ，b=0/1，支持 [0,1]/[−1/4,2]；
T-v1 A/B 为 X²+2·1{|Z|>1−q}，q=1/100、1/25，支持 [0,1]∪[2,3]。
每行唯一键，事件沿用该键；每批和每一格单独留标识。

|记录（各条件/设计/权重/m/N 分列）|待估量和精度|约束|
|---|---|---|
|I 各条件、S/C 各组、M 总体|Y 均值；样本方差估 V；§3.1 的两种理论抽样方差与均值估计抽样方差|I/M 独立单位为整行；M 按指定 w 逐次抽组，不二次加权|
|T-J1|严格 Y>3/2 比例及精度、计数、整批全漏|与 J2 同键，§4 区分观测与解释|
|T-J2|严格 Y>9/4 同上|嵌套，不保证联合覆盖|
|S/C 总体|逐 F=Y,J1,J2 加权均值与抽样方差；修正总体输出方差|互斥完备 A/B，w=P(A)=1/2 或 9/10 来自 §1 而非等配额。§3.2 两式对照，负修正保留，不给总体方差估计量的理论精度|
|S/C 对比|逐 F 的 B−A 边际均值差与抽样方差|S 等分独立、协方差置零，无个体差；C 按配对键共用坐标，独立单位为整对|
|重复批|§5 每项 H 的均值与 MCSE²|连续/网格误差和平方误差分别记录，不能替代单批精度|

### 预定判定

§6 ①原点矩与双样本；②精确域、枚举；③严格边界和四类零；
④同预算不同设计；⑤配对键与两式；⑥网格枚举及误差分解；
⑦逐项状态优先级和禁返；⑧整数重放、重复批算术和完整性。按原定精确相等，
无浮点容差。独立参考另由验证角色建立，不以本实现替代。按 §5 固定 11×3 格、每格
100 批；零频率理论标准误至多 1/20，指定稀事件例相对标准误平方 199/10000。
预算解释非阈值，不要求单调收敛或排名。缺失、失败、未执行分列，不补抽、不按成功子集推断。
无置信区间、分位数、覆盖或物理适用性结论。

## 完成后追加 · dev01 首次运行，未通过

### 路径、接口与数值约定

- [核心](../../src/sciuq/sample.py)：仅 Python 3.13 标准库，无联网、AI 或求解器。
  `Plan(design,n,condition=None,w=None,m=None,basis=None,source=None,...)`；
  `basis` 是设计依据，`source` 是权重出处，`None` 不代表已授权推断。
  `m=None` 在理论层表示连续律，在样本层表示非网格夹具。`cell(i,j)` 给正式设定，
  `seed_for(i,j,r)` 给本格第 r 批种子。`generate(plan,seed,r)` 返回 `Batch`
  或拒绝生成的 `Item`。每行 `Row(key,group,x,z,y,pair)`，实现索引从 0 起，
  C 的配对索引从 0 起；`Batch.failures` 留 `Failure(key,group,reason)`。
  `response`、`events`、`label` 等底层夹具非法参数抛 `ValueError`。
- `summarize(batch)` 仅核行和设计，返回 `Summary`，保留计划、组计数、失败、
  种子、配对映射和 `items`。`reference(plan)` 不读样本；`targets(plan)`
  给 continuous、grid、decomposition（`grid_bias` 和 `mse_cont`）；`compare(summary,laws)`
  才合并到批贡献 H。`repeat(plan,{r: H 或失败字符串},planned=100)` 统计可用批数、
  明细、缺批和逐项 `mean`、`mcse2`；不得将不同设计或不同预算直接拼表。
- 项以 `scope.metric` 索引。scope 为工况名、`pop`、`D`、`pair` 或 `batch`。
  Y/J1/J2 为均值或比例，`V` 为输出方差，`s2.J*` 为组内或 iid 事件样本方差；
  `W.*` 是对应估计量抽样方差，`m4` 为四阶中心矩。`K.*` 是实际计数，
  `zero.*` 是全漏指示，`miss.*` 为理论全漏概率。`desc.*` 仅描述；
  `pair.cov.*` 对 S 为设计零，C 用同键交叉积。`D.correction` 保留带符号的修正，
  `pop.V_alt` 为第二表达式。`continuous.error` / `grid.error` 是估计减目标，
  `square` 是其平方。`Item` 给目标、条件、指标、单位、值、状态、原因、标志；
  非 OK 无数值。网格 d=2m，用奇数坐标分子和 Y 分母 d² 累加，
  计算样本方差用 (n∑t²−(∑t)²)/(n(n−1)d⁴)，事件分母 1，非网格直接用 Fraction。
- [单测](../../tests/unit/test_uq_sample_01_r2.py) 是开发测试，不是独立验证。
  [正式入口](../../examples/uq_sample_01_r2.py) 分离，不被单测调用。
  [本次 33 格未执行账本](../../examples/UQ-SAMPLE-01-r2-dev01-not-run.csv)
  按闭区间给出全部预定种子，`UNIT_GATE` 指下述失败。没有生成正式批数据。

### 环境与实际命令输出

Windows，根目录 `<repo>`，`.venv/pyvenv.cfg` 为 Python 3.13.0、
不含系统 site-packages。检查本地测试目录和现有导入、I/O、包目录，原单测使用
pytest、标准库和本地模块，原示例读取仓内公开合成清单；未见测试目录的外来变更或
额外执行钩子。未安装依赖。分支检查只用指南允许的两条命令，不另查提交哈希。

```text
git branch --show-current
codex/research/uq-sample-01
git status --short --branch
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
?? ai_research/runs/UQ-SAMPLE-01-r2-dev01.md
```

写入后、测试前的工作区检查（授权记录及另一份 brief 非本开发所写，未读取验证材料）：

```text
git status --short --branch
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
?? ai_research/runs/UQ-SAMPLE-01-r2-dev01.md
?? docs/algorithms/UQ-SAMPLE-01-r2-dev01.md
?? examples/uq_sample_01_r2.py
?? research/briefs/UQ-SAMPLE-01-r2-verification-dev01.md
?? src/sciuq/sample.py
?? tests/unit/test_uq_sample_01_r2.py
```

唯一单测命令及首次输出摘录（复现需保留 dev01 源码及上述依赖；本次不重跑）：

```text
.venv/Scripts/python.exe -m pytest tests/unit
============================= test session starts =============================
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <repo>
collected 124 items

tests\unit\test_uq_attr_01.py .............                              [ 10%]
tests\unit\test_uq_multi_01_r2.py ...................................... [ 41%]
.............................................                            [ 77%]
tests\unit\test_uq_sample_01_r2.py ....................F.......          [100%]

_______________________________ test_6_grid[32] _______________________________
>               check(laws.decomposition, A_mse_cont_J2=F(1, 40000))
tests\unit\test_uq_sample_01_r2.py:249:
>           item = result[key.replace("_", ".")]
E           KeyError: 'A.mse.cont.J2'
tests\unit\test_uq_sample_01_r2.py:38: KeyError
FAILED tests/unit/test_uq_sample_01_r2.py::test_6_grid[32] - KeyError: 'A.mse...
======================== 1 failed, 123 passed in 0.58s ========================
Exit code: 1
```

新文件 28 项，27 通过、1 失败。⑥ m=32 的测试辅助函数将指标内部下划线也换成点，
未读到实现的 `A.mse_cont.J2`；尚未比较 1/40000，不能据此判断该数值通过或不符。
其后专门的 A.W.J2、A.m4 对照及该参数下后续 B、M/S/C 检查未走完；m=100 为独立通过项。
另静查发现该测试 m=32、A 的尾带预期表达式含原生整数 0 除以整数，会产生 0.0；
即使数值等于零，也不符合全程精确的测试要求。两处均保留原状，交由负责人决定后续处理；
未改实现、测试、输入或阈值来消除失败。无复测。

其余通过项中的开发夹具包括 P0 样本均值 5/12、方差 13/48、均值估计方差 13/144；
四对 C 的总体均值 29/16、B−A=1/2、总体方差估计 121/64、差的估计抽样方差 1/4；
同值独立 S 的修正 −89/128、总体方差估计 879/512；两批夹具均方误差 5/18、
平均估计和平均平方误差的 MCSE² 分别为 1/4 和 1/36。⑧ 的 11 个首批重放、
3300 个预定种子唯一性和预算检查在单测中执行，不计正式实验。

### 正式实验与未测项

单测门槛未满足，未申请执行正式命令；不是工具拒绝，也不是实验数值失败。
33 格全部 `MISSING_EVIDENCE`，计划 3300 批，完成 0、失败 0、未执行 3300；
计划 2,310,000 次，完成 0、失败 0、未执行 2,310,000；计划 2,100,000 个独立单位，
实得 0。正式批摘要、频率、偏差、MSE、MCSE²、漏尾解释及负修正次数均缺失而非零。
正式入口运行、落盘与分格汇总未经执行核查。

仅说明后续复现方式，不是本次执行或授权：须由负责人确认阻塞解除、版本和预算仍有效，
并获命令许可后，才可在仓库根目录单独使用
`.venv/Scripts/python.exe -m examples.uq_sample_01_r2`。入口排他创建
`examples/UQ-SAMPLE-01-r2-dev01/`，拟写 `manifest.json`（环境、源文件摘要、计划）、
`starts.jsonl`、`batches.jsonl`、`cells.jsonl`、`ledger.json`。大分数存既约十进制
分子/正分母字符串，仅作序列化；各批以 i,j,r 和 seed 关联，C 第 l 对为键 2l、2l+1。
不覆盖已有目录，不将未执行当作失败，不重复预算。种子用于重放，不证明独立。

独立验证、审查、科学接受和物理证据均不在本开发记录内。未触碰旧文件、外网或 git 写操作。
