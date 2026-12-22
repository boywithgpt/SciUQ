# UQ-SAMPLE-01-r4-ver04 独立参照（实现查阅前）

日期：2026-12-22。任务：`research/briefs/UQ-SAMPLE-01-r4-ver04.md` 的 A–H 补证。

## 接触时序与独立性披露

- 本文件保存前，只读取了无答案问题单 `research/briefs/UQ-SAMPLE-01-r4-ver04.md` 与合订输入 `research/briefs/UQ-SAMPLE-01-r4-inputs.md`。
- 为确认批准范围与分支，执行了只读 `git branch --show-current` 与 `git status --short --branch`。当前分支为 `codex/research/uq-sample-01`；工作区已有大量修改/未跟踪文件。仅看到文件名，未读取任何含答案的提案、报告、审查、历史参照、草稿、实现、测试或输出。
- 未查阅 `src/sciuq/`、`tests/verification/`、`docs/verification/` 既有文件、`research/reports/`、`research/reviews/`、`research/specifications/`、`ai_research/runs/`；未执行任何测试、示例或实验。
- 以下预期完全由共同定义与输入合订稿推导；接口名、返回字段拼写与容器形状待第 2 阶段核对公开接口后记录，不以实现反推期望值。

## 通用判据（独立推导）

1. 仅 `simulation`、确定性标量、单位 `1`、无时空聚合。
2. 类型：计数/索引/预算/种子必须为原生 `int`；计算输入仅为原生 `int` 或精确有理数（`fractions.Fraction` 等价物），明确排除 `bool`（即使 `isinstance(True,int)`）、浮点、十进制对象和数值字符串。正整数 N、m；固定配额（S/C 组等额）要求 N 偶数且每单位/批的计数精确等于计划。
3. 行键唯一、组/坐标/网格/模型值/配对键/单位/支持/目标/版本/批号/随机流/依据/实际与计划计数/独立单位逐项精确核，无容差。序号从 0 起，批号 0…R−1 且同版同计划。
4. 字段状态优先级（依赖证据逐字段判）：非法类型/范围、重复键、行违反模型或网格 `INVALID_DOMAIN` → 合法但目标不支持的权重/模型/设计/生成网格/估计器 `OUT_OF_SCOPE` → 已知矛盾 `INCOMPATIBLE` → 证据或计划行缺失/选择性失败/样本不足 `MISSING_EVIDENCE` → `OK`。非成功值必须为空且有原因。
5. `unit` 必须显式且为 `1`；未知 `unit=None` 或缺单位不得推断；`unit="kg"` 是已知单位冲突。组内支持须对齐且原始行合法才可保留本组原单位 `DESCRIPTIVE_ONLY` 均值；不生成设计推断 H、不跨组/不等权合并、不将描述性 K 当设计有效数。实际计数、描述性 K、设计型 zero、解释是不同字段，不得互相替代。
6. 样本方差与配对协方差以独立单位为样本、分母为独立单位数减一；不得把共享输入行数当独立单位。S 不造配对，C 仅按配对键配对，数值巧合不构成配对依据。M 只作总体设计推断，每行先按 w 抽组再独立取输入；分组须互斥完备且权重有来源；S/C 组配额固定，不能误按 M 混合权重合并。
7. Y 字段查均值、二阶矩、输出方差 V；T 的 J1、J2 分别查计数、比例、整批全漏，不得只查一个事件。实际命中决定 `NO_HITS`/`ALL_HITS`；合法全漏事实才区分 `SAMPLING_ZERO`（抽样恰好全漏）、`GRID_EXCLUSION`（网格支持排除）、`IMPOSSIBLE_EVENT`（模型支持排除）、`UNRESOLVED`（不能判定）；证据冲突优先，不被全漏解释覆盖。
8. 单批→对照→重复：每项贡献 H 含估计值、可得估计方差、相对连续与网格目标误差及平方、适用全漏指示；同时核标记、禁返与明细。R=2 用批号 0、1；缺任一计划贡献不得用有效子集代替，整格均值、MCSE² 禁返。聚合时每项有效数、原因、整格均值、MCSE²、计划/完成/失败/未执行计数均按字段独立判。
9. 理论分布（连续）：
   - X,Z ~ iid U[−1,1]；E[X^{2k}]=1/(2k+1)，奇数矩为 0。
   - P0/P1（b=0/1）：μ=E[Y]=1/3；E[Y²]=1/5+b²/9；V=E[Y²]−μ²=4/45+b²/9（P0=4/45，P1=1/5）；E[Y³]=1/7+b²/5；E[Y⁴]=1/9+2b²/7+b⁴/25；四阶中心矩 μ4=E[Y⁴]−4μE[Y³]+6μ²E[Y²]−3μ⁴：P0=16/945，P1=709/4725。
   - 均值抽样方差 V/n；无偏样本方差 S²=(n−1)^{-1}Σ(Yi−Ȳ)² 的抽样方差 [μ4−((n−3)/(n−1))V²]/n。n=2 时 S²=(Y1−Y2)²/2，Var(Ȳ)=V/2，Var(S²)=(μ4+V²)/2；也可由 E[(Y1−Y2)²]=2V、E[(Y1−Y2)^4]=2μ4+6V² 直接推得。n=100、400 按同一公式缩小。
   - T-A q=1/100、T-B q=1/25：连续律下 P(|Z|>1−q)=q；J1=1{Y>3/2}=1{|Z|>1−q}，故 p(J1)=q；J2=1{Y>9/4}=1{|Z|>1−q, |X|>1/2}，p(J2)=q/2。A: (1/100,1/200)，B: (1/25,1/50)。Y=X²+2·1{tail}≤3，故 Y>3 在模型支持外（`IMPOSSIBLE_EVENT`）；若支持证据缺失则 `MISSING_EVIDENCE`；不能凭未观察判 `IMPOSSIBLE_EVENT` 时保持 `UNRESOLVED`。
10. 网格（连续均匀的等概率网格律）：每坐标取值 ±(2l+1)/(2m), l=0…m−1，共 2m 个等概率值，有放回；最大绝对值 1−1/(2m)，最小 a=1/(2m)。
   - E_g[X²]=1/3−1/(12m²)；E_g[X⁴]=1/5−1/(6m²)+7/(240m⁴)。
   - P_b: μ_g=E_g[X²]；E_g[Y²]=E_g[X⁴]+b²(E_g[X²])²；V_g=E_g[Y²]−μ_g²。不得以按 m 缓存的连续/网格矩混用；每计划按 m 重算。
   - 网格尾概率：l 满足 (2l+1)/(2m)>1−q 的个数除以 m（每 |幅值| 对应两个符号，概率 1/m）。m=100：A 尾 1/100，B 尾 4/100；m=32：A 尾 0（GRID_EXCLUSION），B 尾 1/32。
   - |X|>1/2 在 m=100 与 m=32 均恰为概率 1/2（奇数值严格大于半宽），故 J2 网格概率=网格尾概率×1/2：m=100 A=1/200、B=1/50；m=32 A=0、B=1/64。
   - 固定设计总体 V 的理论 MSE 必须按禁返处理（固定设计总体不产生抽样 MSE/重复推断），不得以 0 或空代替合法值以外的统计量。
11. 随机重放规则：seeds=1700000+10000i+1000j+r；i=0..10, j=0..2, r=0..99；每 i 仅重放 j=r=0。Python 3.13 局部 `random.Random(seed)`；每坐标先 `randrange(2)`（0 负 1 正）再 `randrange(m)`，先 X 后 Z；M 每行先 `randrange(10)`，值<5 为 A（w=1/2）或 <9 为 A（w=9/10），核边界 4/5 与 8/9；S 先 A 后 B；C 每对只抽一次、先 A 后 B。行键/配对序号从 0 起。调用前后全局 `random.getstate()` 不变；独立整数流逐行重算标签、键、坐标、Y、J1、J2。
12. F4 非网格夹具（A、B 各四行坐标依次 (0,0),(1/2,1),(1,49/50),(1,1)，键互异；C 配对键 0…3，S 独立无共用键）。非网格夹具不冒充随机批，不产生随机抽样误差；描述性均值按等行，不能当总体推断。F4 对应 T 模型（q 见各计划/接口核对记录）；按键逐行算 Y、J1、J2 后，再按等行描述与按目标权重总体分解。

## A｜I-P0 非网格重复批（批 0 均值 0；批 1 均值 1）

两批均 N=2，P0（b=0），坐标批0=(0,0),(0,1)、批1=(1,0),(1,1)，行键 0,1，Y=X²，故批0两行 Y=0,0；批1 Y=1,1。P0 无事件，Y 为唯一统计项（事件字段应为不适用/禁止返回，不是 0）。R=2 不变。

| 子例 | 计划/完成/失败/未执行 | 批号与明细 | 每项有效数（Y） | 原因 | 整格均值 | MCSE² |
|---|---|---|---|---|---|---|
| 两批齐全 | 2/2/0/0 | 批0、1 完整，明细各自 Y=0,0 与 1,1，行键/坐标/模型值精确 | 2 | OK | (0+1)/2=1/2 | 批均值样本方差/R：s²=((0−1/2)²+(1−1/2)²)/(2−1)=1/2；MCSE²=1/4 |
| 批1 整批失败 `boom-k` | 2/1/1/0 | 批0 完整；批1 失败记录保留原因 `boom-k`，无有效 Y | 1 | MISSING_EVIDENCE | 空/禁返（不得返回 0 或 1/2） | 空/禁返 |
| 省略批1 | 2/1/0/1 | 仅批0 完整；批1 为未执行/缺失，无 `boom-k` | 1 | MISSING_EVIDENCE | 空/禁返 | 空/禁返 |
| 仅去批0 的 P0.Y 贡献、保留批1 | 2 计划；批0 为选择性失败（不得记为完整有效） | 批0 记录保留但 Y 贡献缺失；批1 完整 Y=1 | 1 | MISSING_EVIDENCE（选择性失败/缺贡献） | 空/禁返 | 空/禁返 |

批均值方差与类型均为精确有理/原生计数，不接受浮点相等冒充。`boom-k` 是失败原因原样保留；失败计数与未执行计数不可互换。

## B｜C/F4 同八行跨批单位冲突与两目标计划

输入：C/F4 非网格 N=8，w=1/2，设计依据 `L`，权重来源 `src`；同八行（配对键 0…3），批0 单位 `1`、批1 仅单位改 `kg`，无种子。同一对明细分别提供给两个计划目标，互不篡改。另有对照：两批均单位 `1`。

- 混合单位子例（目标1/目标kg 分别独立）：批间单位不一致、也无同单位证据。任一步的汇总请求不得原地修改/消费共享明细；不得形成跨批 Y/事件统计量。状态为已知矛盾 `INCOMPATIBLE`（若某目标本身合法支持单位 kg 而另一批为 1，同样已知冲突）；有效数不足/贡献缺失，整格均值与 MCSE² 禁返且为空。逐批明细仍应保留各自 complete/单位事实；不得把 `kg` 行当单位 1 合并，也不得选择只看单位匹配的一批。
- 同计划对照（批0、批1 均单位 1）：明细完整、单位 1，两批分别按键独立算 Y、J1、J2；Y 逐行值非网格 T 模型值；按独立单位（C 的四对，共 8 行但 4 个独立对）算样本统计量，重复两个不同批号形成 R=2 汇总；状态 OK，四计数 2/2/0/0，每项有效数 2，整格均值=两批均值平均，MCSE²=批均值样本方差/2。请求前后输入明细保持不变。

## C｜⑦r4 同组重复配对键：A/B × 正/逆序 × 叠加

r4 基本例：完整 C/F4 仅将 B 末行配对键 3 改为 2（A 组仍 0,1,2,3）；或仅将 A 末行键改 2（B 组原样）。随后依次先变更后整体逆序行序（逆序只改容器次序，不重排键/不改变行事实；同组重复成员仍非法）。保留四种原对照：完整、只丢末键、同键坐标冲突、重复行键。两个基本例各配完整 F4 作 R=2；叠加例不另造重复序列。

逐组/正逆序独立推导：

- 基本 r4（仅一组末行重复键 2）：该组两行键 2（原键2、末行键3→2），违反行键唯一，属于 `INVALID_DOMAIN`（同组重复成员非法；即使两行值恰好相同也不得因值相同放行）。重复行键是行级非法，优先于其他缺失/描述问题；无效组不能贡献描述性 K、样本或 H。另组（键 0,1,2,3）原值完整，按本组证据保留行事实与自身描述/两事件检查（J1、J2 分别）；但 C 配对需按键连接 A/B，重复键使配对键集合/映射冲突，跨组配对贡献不可形成（`INVALID_DOMAIN`/已知冲突按字段证据优先级判），设计推断、整批和跨组量禁返。逆序不得掩盖重复键或改变结论；行事实（顺序、键、坐标、Y）按逆序逐行核。
- 叠加 `unit="kg"`：单位已知冲突 `INCOMPATIBLE`（在重复行键 INVALID_DOMAIN 之后按优先级，行先非法则字段仍为 INVALID_DOMAIN；对另组若行合法则单位冲突使其仅不得设计推断，描述性亦要求显式单位合法）。不形成统计量，禁返均值/MCSE²，描述不得作 H。
- 叠加 `support_ok=None`：未知支持使事件/支持证据缺失 `MISSING_EVIDENCE`；不得生成 J 事件推断或 H；若同时存在更高优先级行/单位错误，最终字段原因按优先级取最高。
- 叠加“另一组原末行 Y 改 0”：若改的是合法另一组（键 3）末行 Y 使其与本行坐标/模型计算值矛盾，则该行违反模型 `INVALID_DOMAIN`；不能以其他行合法掩盖。若该组本已有重复键，优先级均 INVALID_DOMAIN。
- 四种原对照：完整（OK 行事实；C 四对样本与推断可形成）；只丢末键（B/A 键 3 缺失，配对不全 → 缺行/配对证据 `MISSING_EVIDENCE`，不得用剩余键代替完整批；行本身若合法可描述）；同键坐标冲突（A/B 同键记录坐标不一致 → `INCOMPATIBLE`，不得配对合并）；重复行键（`INVALID_DOMAIN`）。
- 每组正/逆序均逐行检查：行键、组、坐标、Y、J1、J2、单位、支持、顺序事实；描述字段仅在本组行合法、单位显式 1、支持对齐时可得 `DESCRIPTIVE_ONLY`，K 为组内有效行数（如 4 或 3/2），不得当设计有效数；设计推断、整批及跨组量独立判为不可得；描述不得作 H。R=2 基本例用两个不同批号，对照完整 F4 补齐。

## D｜⑦e 四夹具的 unit / support_ok 状态与单批/双批传播

四夹具：M（N=2,w=1/2，非网格 A=(0,0),B=(1,1)）、S/C 的 F4、I-P0 的②三行（X=0,1/2,1,Z=0，Y=0,1/4,1）。每夹具各制正常、`unit="kg"`、`support_ok=False`、`unit=None`、`support_ok=None`，无额外支持证明。已知冲突（kg、support false）另作同计划双异常批（两批同异常，批号 0,1）；原叠加对照保留。未知两类先核至单批贡献；已知两类另核原定 R=2。

- 正常：单位 1、支持明确为真/合法。I-P0 三行无事件；M/S/C F4 有事件。单批贡献 H 按模型与计划（连续非网格）算：Y 均值/方差；T 事件计数与比例；S/C 独立单位数。单位 1、状态 OK。
- `unit="kg"`（已知冲突）：单批即 `INCOMPATIBLE`；非成功值空，H 禁返；保留行原始值/单位事实。双批同样各自 `INCOMPATIBLE`，不得混合、不得用另一批补偿。
- `support_ok=False`（已知冲突）：单批 `INCOMPATIBLE`，事件支持/推断与 H 禁返；保留事件行事实。双批同判。
- `unit=None`（未知）：不能验证单位，单批 `MISSING_EVIDENCE`；不得默认为 1，不得保留 `DESCRIPTIVE_ONLY` 均值或形成 H；明细保留空单位事实。
- `support_ok=None`（未知）：不能验证支持，单批 `MISSING_EVIDENCE`；J1/J2 事件与依赖支持的解释/H 禁返；不得当作支持为真。对 I-P0 无事件夹具，支持字段若适用则同样缺失；按字段不适用项不造事件。
- 已知两类双异常批 R=2：计划/完成计数反映两批记录存在但均字段冲突；每项有效数 0，原因 `INCOMPATIBLE`，均值/MCSE² 禁返；不得返回部分贡献。
- 未知类单批传播：批级每项有效数与原因 `MISSING_EVIDENCE`，无均值/MCSE²；不得与已知冲突互换原因。P0 三行批的 Y 均值= (0+1/4+1)/3=5/12，方差按独立行元（2 自由度）(Σ(y−5/12)²)/(3−1) 精确值；均作为正常对照。
- M 夹具 A=(0,0) Y=0、B=(1,1)（T 模型 q 决定 Y；正常行按模型精确）；N=2，w=1/2 下 M 的期望权重计算与单行/总体设计区分。

## E｜⑦a S/C 删除、⑦c 去除权重/配对键，双事件与整批贡献

⑦a 基础：每组计划 50（N=100，S 两组各 50 行，C 50 对共 100 行），w=1/2，全坐标 (0,0)（T 模型，Y=0，J1=J2=0）；S 先 A 后 B，C 按对交替 A、B，键从 0 起。三种删除：F4 各删 B 末行；F4 另删整 B；另各以每组计划 50 缺 B（即指定准备 50 但 B 缺）。缺行批 0 对同计划完整批 1，各自 R=2 组合；保留完整对照。

- 删 B 末行：该批计划计数中 B 少 1（S 实到 49/50、C 配对缺末键）。事件 J1/J2 与 Y 仍可逐行计算，但计划配额不完整 → 批级/汇总 `MISSING_EVIDENCE`；不得用有效子集 99/98 行代替成统计。行事实与组内描述字段按合法原始行给出（S A=50,B=49；C 49 对，K 按本组有效单位，不能当设计有效数）；每项有效数指批贡献：与完整批 1 聚合仍有效数 1、原因 MISSING_EVIDENCE、均值/MCSE² 禁返；完整批 1 自身贡献 H 可算但汇总不得顶替缺失计划贡献。
- 删整 B：S 仅 A=50，B 缺 50；C 无 B 行（配对全缺）。批级 `MISSING_EVIDENCE`；两事件整批全漏字段需区分“实际命中 0 且合法全漏”（此处有缺行，不能宣称合法全漏）与缺证据；不得生成对照组/B−A 差、总体加权或 H。组内描述 A 可保留原单位描述均值（K=50），但不得跨组合并。整批 J1/J2 不得报告为 SAMPLING_ZERO（缺 B/缺行不是抽样零证据）。
- 计划 50 缺 B 与 F4 缺整 B 同因：计划行缺失/选择性失败 `MISSING_EVIDENCE`；计划/完成/失败/未执行计数按实际（缺 B 不应记 completed）；原因明确为缺计划证据。
- 完整批 1：50 行全部 (0,0)，Y=0、J1=J2=0（实际命中 0）。合法行与支持完整时：J1/J2 为 `NO_HITS`；是否 `GRID_EXCLUSION`/`IMPOSSIBLE_EVENT` 依模型/网格支持（此处非网格夹具，T-A/B 连续支持 tail 概率>0，故合法全漏应为 `SAMPLING_ZERO`，而非 GRID/IMPOSSIBLE）。注意夹具全 (0,0) 是非网格固定点，若 API 视为已知非随机夹具，则全漏解释按支持判定 `SAMPLING_ZERO`；它不从随机批冒充。Y 均值 0、方差 0，样本字段按独立单位数（S 两组各 50 行?；C 50 对，去重后独立单位 50；A/B 各贡献）。整批贡献 H：估计 0、误差相对连续目标含精确理论值、适用全漏指示真；两事件分别列。
- ⑦c 基础（C,N=4,m=100,w=1/2,a=1/200；注意 m=100 故 a=1/200）：第一对 A=(a,a)、B=(3a,a)，第二对均 (a,a)。坐标均为网格值（a=1/200, 3a=3/200，奇数/200）。T 模型（q 按条件）：Z=a 远小于 1−q，不触发 tail，故 Y=X²：第一对 A Y=a²，B Y=9a²；第二对 A=B=a²。事件均 0（无 tail）。三变体：完整；去 w；只去第二对 B 的一个配对键。双事件 J1,J2 逐行查。
  - 完整：合法 2 对（4 行），配对键 0,1；独立单位 2；行 Y 如上；配对差 d=B−A：第一对=8a²=8/40000=1/5000，第二对=0；差值均值=4a²=1/10000？精确：a²=1/40000；d=8a²=1/5000；均值 d̄=4a²=1/10000；样本方差 d：( (8a²−4a²)²+(0−4a²)² )/(2−1)= (16+16)a⁴=32 a⁴=32/1.6e9=2e-8=1/50000? a⁴=(1/40000)²=1/1,600,000,000; 32/1.6e9=2e-8=1/50,000,000. Wait 1/50,000,000 = 2e-8. Good. 均值方差=(方差/d 单位数) =16a⁴? For n=2 sample var/2=16a⁴=1e-8. 描述 A/B 等行：A 值 a²,a² -> mean a²,var 0；B 值 3a²? Y_B=(3a)²=9a², a² -> mean 5a², var=((9a²−5a²)²+(a²−5a²)²)/(1)=32a⁴. 总体/加权目标（w=1/2）等权合并? C 的总体目标按 A/B 各半权: mean (E_A+E_B)/2：within/pairs方式按目标权重；用批内四行加权和? 需按计划公式（C 每对 A,B）权重组间估计 = w*mean_A +(1−w)*mean_B = 1/2*(a²)+(1/2)*(5a²)=3a²；注意独立单位/方差需按 B−A 差矩推导：目标估计 = mean_A + w? 对于 C 配对等权，V 相关协方差、差。下面 H 展开。
  - 去 w：权重输入缺失 → 字段 `MISSING_EVIDENCE`（在合法行基础上），不得默认 1/2；加权目标/合并/设计推断 H 禁返；可保留组内等行描述（若权重与描述无关），但配对差/总体目标与权重相关量禁返；原因区分缺 w 与缺键。
  - 只去第二对 B 的配对键：行本身合法但该 B 行无键 → 配对证据缺失 `MISSING_EVIDENCE`；第一对仍配对，第二对不成对，不能只用第一对有效子集形成统计；整批禁返；事件行事实仍可分别查。区别于去 w（权重问题 vs 配对缺失），按字段独立原因。

## F｜⑦b、⑦f、⑦d 全中变体及优先级/原因位置

⑦b 基础：F4 非网格 N=8，w=1/2（或 9/10 见 M），设计依据 `L`、权重来源 `src`、C 配对键 0…3、分区依据。各变体只改指定项：F4 分别撤 w、来源、设计依据、C 配对键；另设 `partition_ok=False/None`。M,N=100,w=9/10 全 A 异键 (0,0)：正常、另删末行。⑦f：c 的第一对 B 改 (a,a)（与 A 同坐标）分别完整、仅丢配对键、仅无权重；c/d 每个基本变体各配同计划合法批（B 改为对应 A 坐标并重算）作 R=2；另查双冲突、双合法全漏。⑦d 全中变体：c 第二对两行均改 (199a,199a)，再第一对 A=(199a,199a),B=(197a,199a)；⑦d 全中变体另将第一对 B 的 Y 改为 1（与坐标模型值矛盾）。所有其余原拒绝例和重复组合保留。

逐项独立原因与优先级：

- 撤 w：权重缺失 `MISSING_EVIDENCE`；加权目标、合并、总体设计推断 H 禁返；行值、无权重等行描述/尾部全漏事实（独立于权重）仍可查。原因位置：字段级（权重依赖字段）。
- 撤权重来源 `src`：即使 w 数值存在，来源缺失使分组权重不能按目标使用 → `MISSING_EVIDENCE`；不可把数值 w 当作有来源。
- 撤设计依据 `L`：设计依据缺失 → `MISSING_EVIDENCE`；设计型推断/理论精度/重复汇总禁返；等行描述与事件实际计数可保留。
- 撤 C 配对键：配对关系缺失 → `MISSING_EVIDENCE`；不得按行序/数值巧合配对，C 配对差/协方差/独立单位推断禁返；S 不造配对；组内描述与单事件计数仍可（若仅缺键）。
- `partition_ok=False`：已知分组/分区冲突 → `INCOMPATIBLE`（已知矛盾），高于缺失；不得加权合并或总体推断。
- `partition_ok=None`：未知分区 → `MISSING_EVIDENCE`；不得当合法完备分区；与 false 原因不同。
- M,N=100,w=9/10 全 A 异键 (0,0)：构造 9/10 与 18/20；全 A 实际组构成与目标 w=9/10 不一致（应约 90 A/10 B，实际 100 A） → 实际计数/组构成矛盾或抽样偏差；要区分“组构成偏差”与“缺行”。全部行合法且计数 100，但目标权重分组不满足 / 事件全漏合法？检查加权估计偏差：全 A 的 Y 均值=0（T 模型 (0,0) Y=0），但目标总体均值=w μ_A+(1−w) μ_B（非 0? μ_A/μ_B 连续 T 均值不同? T 模型 E[Y]=E[X²]+2q=1/3+2q；全 (0,0) 夹具实际结果 0 均非条件均值，故只作计数/权重合并偏差测试）。分组权重 w=9/10 合法有来源且分区成立：M 允许随机抽组，全抽到 A 是可能样本（若行随机/合法），不因组计数不等于 9/10 判非法？Brief 说 "M、N=100、w=9/10 全 A 异键 (0,0)，另删末行。区分组构成与缺行，区分加权目标、差及独立于权重的漏尾事实。" 可能全 A 是合法组构成（M 允许任意组样本，加权重估计仍按 w 加权，不能误判为错误）；删末行才是缺行 `MISSING_EVIDENCE`。全 A 合法时：Y 加权估计按组可用（但 B 组无观测! M 每行抽组；若 B 组 0 行，组内均值 B 不可估计 for weighted target; 加权估计可用每行 Y/w? Let's derive: M estimator for population E[Y]=w E[Y|A]+(1−w)E[Y|B] via importance weighting each row Y * (w_g? group prob)^-1? If all A, B组不可估，但 importance estimator使用每行属于所选组概率? 条件均值 A 可估，B 缺失，总体目标不可识别 unless estimator uses Horvitz-Thompson with known w: each row selected with prob w_g, contribution Y/p_g, then E[Y/p_g]=E[Y]; all A still consistent? requires support of both groups; with 0 B, variance estimator cannot estimate B group but point estimate possible. Brief says "区分组构成与缺行，区分加权目标、差及独立于权重的漏尾事实。" likely all-A legitimate composition (maybe MISSING_EVIDENCE for B-group stratum, but not invalid), vs missing last row is missing plan evidence. Need be cautious; reference can state distinguish: all-A has complete planned 100 rows and legal keys/pairs, group composition vacuous B; must not misreport as missing row; whether weighted estimate formed/availability must be field-checked; tail all-miss event fact independent of weight remains. Delete last row => plan missing evidence. We'll refine after reading interface maybe but test expected based on implementation? Must independent. I'll leave semantic.
- ⑦f 第一对 B=(a,a) 与 A 同坐标：合法且与配对 A 坐标一致，无矛盾；完整时 2 对（第一对 A=B=(a,a)，第二对均 (a,a)）全部 Y=a²，独立单位 2，配对差全 0；事件均 0；J 全漏 `SAMPLING_ZERO`（非网格模型支持存在 tail）。仅丢配对键 → `MISSING_EVIDENCE` 配对不成立；仅无权重 → `MISSING_EVIDENCE` 权重缺失（加权目标禁返），两者原因不同。
- c/d 每个基本变体配同计划合法批（B 改对应 A 坐标重算）作 R=2：合法批补成两批时，若原变体本身因缺 w/缺键/冲突而无效，则汇总仍按该字段原因拒绝，不得以合法批顶替；双合法全漏：两批均合法且事件实际全漏（非网格 T 支持存在 tail），J1/J2 字段 `NO_HITS` + `SAMPLING_ZERO`（独立于权重；去权重时全漏事实仍可查，但解释不依赖权重），Y 统计与重复 MCSE² 可算。双冲突：两批同冲突导致汇总原因保持冲突且有效数 0。
- ⑦d 全中变体：c 第二对改 (199a,199a)，第一对改 A=(199a,199a),B=(197a,199a)。m=100，a=1/200，199a=199/200=0.995=max grid；197a=.985。Z=199a=.995>1−q? For B q=.04 threshold .96 yes tail; for A q=.01 threshold .99 yes tail. X values .995/.985 >1/2; Y = X²+2. First pair A 199a: Y=2+199²/40000 =2+(39601/40000)=3.990025? >3; J1,J2 yes (Y>2.25). B 197a: Y=2+38809/40000≈2.970225 >2.25? yes; J2=1{Y>9/4}=1; J1 yes. Second pair both 199a: Y≈3.990025? both events yes. So all hits for J1,J2, `ALL_HITS`. This is legal grid fixture (m=100). Full-hit Y mean etc. Another variant "⑦d 全中变体另将第一对 B 的 Y 改为 1" (in F) or "另使第一对 B 的 Y 与本行矛盾" (d): row B coordinates (197a,199a) model Y should be 2+(197a)² ≈2.970225 but stored Y=1, contradiction with row/model → `INVALID_DOMAIN` (row violates model value), regardless all-hit expectation; must check row Y validation not just recompute. Also original d "另使第一对 B 的 Y 与本行矛盾" likely same.
- 全部⑦异常及适用重复明细的原因检查位置：不只查非空；逐字段指定 reason 类别与位置（行元数据、单批、组内样本、配对、重复明细、汇总、H），确保错误归因字段/层级正确。优先级：非法类型/范围/重复键/模型行首先 INVALID_DOMAIN；再看目标不支持 OUT_OF_SCOPE；已知冲突 INCOMPATIBLE（kg、support false、partition false、坐标/配对冲突）；缺失证据 MISSING_EVIDENCE（缺 w/来源/设计依据/键/行/未知 unit/support/partition/样本不足）；最后 OK。未知项不能被实测覆盖。

## G｜重放、全局随机状态与事件类型

⑧ 固定 11 个 i（0..10），每 i 仅 j=r=0（seed=1700000+10000i）。i=0..9 为 m=100 的 I-P0,P1,A,B, M,S,C×w1/2,w9/10（后三者各两权重，共 4+6=10）；i=10 为 m=32 的 I-A。逐配置调用生成前后包围：`random.getstate()` 完全相同；使用局部 `Random(seed)` 不消费全局；独立整数流按规则重放，逐行核标签（组/条件）、行键（S 从 0 起各段、C 配对序号 0 起）、坐标符号与幅值（先 X 后 Z，randrange(2) 0 负 1 正，randrange(m) 映射 l→(2l+1)/(2m)）、Y 精确值（Fraction/整数算术）、J1/J2 类型必须为原生 int/bool? "事件类型与值": J1/J2 指示类型（原生 int 0/1 或明确允许的 bool? 输入说排除布尔用于计数/索引/预算/种子等计算输入；事件指示类型需按接口定义，返回指示类型应原生整数而非浮点/字符串，待接口核对；③另核返回指示类型）。逐行映射与 H 独立算至每项。i=7、9（S/C 两权重）分开等行描述与加权均值，不得混淆。种子唯一/预算核对（i,j,r 全域 11×3×100=3300 个种子不重复、N=100/400/1600 对应 j）。不修改种子、不运行历史实验。

③ 原两事件夹具（输入3）：A、B 各取四行 (0,0),(1,1−q),(1/2,1),(1,1)；Y/J 值：行1 (0,0) Y=0,J1=0,J2=0；行2 (1,1−q) 不满足 >1−q，Y=1,J1=0,J2=0；行3 (1/2,1) tail Y=9/4,J1=1,J2=0（严格 >9/4 假）；行4 (1,1) tail Y=3,J1=1,J2=1。首两行成批：J1=J2 均 0；两异键 (1,1) 成批：两行均全中。事件返回类型检查：指示应为合法原生整数/布尔按接口约定，且不得为浮点 1.0/0.0/字符串；比例/计数类型精确有理/原生整数。连续 I-A/B 与 M 两权重 N=100 全漏：五/组配置实际 0 命中且支持存在时 `NO_HITS`+`SAMPLING_ZERO`；I-A,N=2,m=100/32 的 (a,a),(−a,−a) 网格夹具：两网格分别算 a=1/(2m)；对 m=100，J1/A 支持仅网格尾 l=99（概率 1/100）非零；对 m=32，A 尾支持 0 → J1/J2 `GRID_EXCLUSION`；每网格同算术夹具做 R=2，两事件从逐行查到解释和汇总。T 的 Y>3 支持诊断/缺支持/抽样律：模型上 Y≤3 → `IMPOSSIBLE_EVENT`（如有完整支持证明）；缺支持证据 → `MISSING_EVIDENCE`；仅凭抽样零且不能确定支持 → `UNRESOLVED`，不得默认 IMPOSSIBLE。

## H｜独立矩/积分推导、估计对象、可计算误差与理论精度

1. ① n=2（以及 100/400）：由独立观测原点矩算差平方的矩：设 Y 独立同分布，μ=E[Y], E[Y²]=m2, μ4=E[(Y−μ)^4]。D=Y1−Y2：E[D²]=2V=2(m2−μ²)；E[D⁴]=2μ4+6V²；S²=D²/2 无偏且 Var(S²)=(μ4+V²)/2。由此直接推得与标准公式一致，不借实现。均值Ȳ的抽样方差=V/n；无偏样本方差抽样方差=[μ4−((n−3)/(n−1))V²]/n。估计对象：原点矩/中心矩/总体均值方差、固定条件点估计；可计算误差=样本估计减真值（含平方）；理论精度=上述抽样方差/标准误及 MCSE²；三者字段分开。n=100/400 比较预算缩小（V/n、Var(S²)），n=2 公式特例精确核。
2. ④ 连续 T,C 两权重（w=1/2,9/10）：C 由共输入对 (X_A,Z_A),(X_B,Z_B) 逐对差 d=Y_B−Y_A（事件差 J1B−J1A, J2B−J2A）直接积分推差矩：对 T，E[Y_A],E[Y_B] 及目标总体均值=w? 注意 C 是两组共输入、权重 w 定义组概率；总体均值目标 w μ_A+(1−w)μ_B，B−A 差均值 μ_B−μ_A；差平方/方差需共输入联合分布逐对积分（因 A/B 条件不同但共享 U 输入；需对 X,Z 积分 ∫(Y_B(x,z)−Y_A(x,z))² 等）。独立单位是 N/2 对，S 不造配对（S 独立两组，B−A 用独立差方差=Var A/N_A+Var B/N_B，无协方差）。w=9/10 若误按配额等权合并（1/2）会引入加权偏差：Y 偏差=(9/10−1/2)(μ_A−μ_B)=2/5(μ_A−μ_B)；J2 同理 2/5(p2A−p2B)，方向 A−B 若 A q=1/100、B q=1/25，则 μ_A? T 模型 E[Y]=1/3+2q: μ_A=1/3+.02=0.35333, μ_B=1/3+.08=0.41333，差 A−B=−.06；误等权偏差 .4*(μ_A−μ_B)=−.024。p(J2) A=1/200,B=1/50; 差=−3/200，偏差 .4*(−3/200)=−3/500=−0.006。事件 J1 差 p=.01−.04=−.03→偏差−.012。方向需按 API 定义（估计−目标）。S/C 差值方向与精度：C 配对差用配对方差（协方差项），S 差用独立和方差，字段不得互换；权重 w 不改变单对差矩，但总体加权目标需 w。漏尾分别检查两事件。
3. ⑤ F4 共同输入：C 四对键 0..3，A/B 各同坐标行。按键直接构造 C 的 Y,J1,J2：逐对 (A,B) 计算加权和 wA Y_A+(1−w) Y_B? 及差 Y_B−Y_A（以及事件差），再算均值、方差、协方差（样本分母 n_pairs−1=3）、理论精度；S 独立无共用键不成对，B 倒序保键后按键配对结果不变（顺序不改变键映射/值）；等行描述按行均值不等权；总体目标按 w 加权原始二阶矩与组内/组间修正两路：V=w V_A+(1−w)V_B+w(1−w)(μ_A−μ_B)²（等价 E[Y²]−(wμ_A+(1−w)μ_B)² 用加权原始二阶矩）；负修正（组内方差/修正项出现负值，如样本两路差为负）保留并标 `NEGATIVE_CORRECTION`，不得截断为 0。F4 q 值及行 Y 需按实际计划模型精算（见接口核对）；J1,J2 两事件分别算。权重 w=1/2,9/10 两套。协方差样本分母 3，独立单位 4 对。
4. ⑥ 固定设计总体 V 理论 MSE 禁返：固定设计（非随机）总体 V 不是抽样估计，无抽样方差/MSE；请求理论 MSE 必须拒绝（`OUT_OF_SCOPE` 或按接口约定禁返原因），不得返回 0。网格 m=32/100 各计划分别枚举有符号 X,Z（2m 每坐标共 4m² 原子，概率各 1/(4m²)）；适用组关系（I/M/S/C）与共输入关系分别枚举，不得用按 m 缓存组合代替；核连续目标与网格目标、尾带、漏尾、矩、精度、网格偏差（网格矩−连续矩）、连续目标 MSE（偏差²+方差/理论精度）。S/C 差不含 V；各适用范围查 Y、V 和 T 两事件；m=32 另查 A 与 P0 四阶中心矩、A 的 J2 MSE；m=100 两事件及 Y 偏差。数值见通用公式，精确有理核。
5. ⑦b,d,r4 异常依赖：⑦b 缺 w/来源/设计依据/配对键/partition 的原因依赖各自证据字段：加权目标依赖 w+来源+partition；设计推断依赖设计依据+分区；配对差依赖配对键；等行描述与事件原始计数不依赖权重/设计（只依赖行/单位/支持）；事件全漏解释依赖支持/网格/模型，不依赖权重。故去权重时全漏事实仍有效，但加权估计/差/总体禁返。⑦d 全中变体的全中解释依赖网格/模型支持（199a=网格最大、tail 存在），与权重无关；若行 Y 被改矛盾则行级 INVALID_DOMAIN 优先于全中/统计。⑦r4 重复配对键导致行级 INVALID_DOMAIN，该组样本/配对失效；另组自身描述仍可依本组证据判；设计推断、整批、跨组量因配对/完整性另判不可得；描述不得作 H。错误类别和字段层级须逐项分开，不用实测决定未知解释。

## 待第 2 阶段核对事项

- 公开函数/对象名、计划/批容器与字段拼写、计划构建参数、批执行/汇总入口、返回原因枚举字面量、网格/随机生成入口、历史读取入口。
- 测试文件仅新增 `tests/verification/test_uq_sample_01_r4_ver04.py`，统一 `src.sciuq` 导入；不得导入旧测试。冻结旧测试只读覆盖位置。
- 运行前确认四项可信性/完整性/静态阻断；只有预检齐全才从仓库根目录原样运行一次 `.venv/Scripts/python.exe -m pytest tests/verification`。

---

## 2. 预登记保存后的接口核对、接触时序、索引与勘误（追加，不覆盖上文）

### 2.1 接触时序

- 2026-12-22：先在 `docs/verification/UQ-SAMPLE-01-r4-ver04.md` 写入仅依据问题单与无答案输入的 A–H 事前参照并保存；保存前未读任何实现、测试、参照、报告、审查、输出。
- 保存后才只读核对：`src/sciuq/sample.py`、`src/sciuq/sample_r3.py`、`src/sciuq/sample_r4.py` 公开接口；本文件；`tests/verification/test_uq_sample_01_r4_ver04.py` 草稿；以及 `tests/verification/` 冻结测试源码（用于覆盖位置/可信性核对，未导入旧测试作参照）。未读取其他版本旧参照、报告、审查、算法记录、实测输出或历史实验内容；未执行任何 Python/pytest/示例/实验。
- 冻结测试中的历史文件仅按源码确认是只读读取（`examples/UQ-SAMPLE-01-r2-dev01/{manifest,ledger}.json`、`cells/starts/batches.jsonl`）；本轮不修改它们。

### 2.2 公开接口映射（核对结果）

- 版本常量：`sample_r4.VERSION == "UQ-SAMPLE-01-r4"`，`LAW == "UQ-SAMPLE-01-r4 §1.1"`；状态常量精确为 `INVALID_DOMAIN`、`OUT_OF_SCOPE`、`INCOMPATIBLE`、`MISSING_EVIDENCE`、`OK`。
- `r4.Plan` 字段/顺序：`design, n, condition, w, m, basis, source, target="simulation", unit="1", support_ok=True, partition_ok=True, dependent=False, shared=False, version="UQ-SAMPLE-01-r4"`。`r4.Batch` 字段：`plan, rows, r, seed, failures, draws`。
- `r4.Row`/`Failure` 来自 `sample`：`Row(key, group, x, z, y, pair=None)`；`Failure(key, group, reason)`。`Item` 字段：`condition, metric, value, status, reason, flags, target, unit, version`。
- 函数：`cell(i, j)`、`seed_for(i, j, r)`（`seed=1700000+10000i+1000j+r`）、`generate(p, seed, r=0)`、`summarize(b)`、`compare(s, laws=None)`、`repeat(p, details, planned=100)`、`reference(p)`、`targets(p)`（返回 `.continuous/.grid/.decomposition` 的 `Targets`）。
- `Summary.__getitem__` 对未知键返回 `OUT_OF_SCOPE/"unsupported request"`；`Item` 非成功时 `_item` 将 `value=None, flags=()`。`repeat` 接受缺失键（`field absent`）、字符串失败（`failed: <reason>`）、省略索引（`unexecuted`）；`available` 只计该键状态 `OK` 的贡献，任一不足 `planned` 时整格 `mean/mcse2` 为 `MISSING_EVIDENCE/"incomplete planned series"`。
- 结果字段族（键名）：`scope.metric`，scope 含组/`pop`/`D`/`pair`/`batch`；metric 含 `Y/V/m4/Y2/W.*/J1/J2/s2.J*/K.J*/zero.J*/desc.*/pair.cov.*/pair.n/D.*/pop.*/continuous|grid.error|square.*`；重复项键形如 `scope.mean.metric`、`scope.mcse2.metric`。固定设计总体 `pop.W.V` 为 `OUT_OF_SCOPE/"fixed-design W(V) not specified"`。
- 关键实现/规则确认：`sample_r3.reference` 对固定设计在 D 块以 `basic` 覆盖 `pop.miss.<event>`，故固定 S/C 的 `compare(...).pop.zero.<event>` 仍可独立于权重/分区判定（与冻结 ver03 测试一致）；M 仍依赖总体权重证据。`sample_r3._fixed` 以两种总体 V 恒等式计算并保留 `NEGATIVE_CORRECTION`。

### 2.3 勘误（仅追加）

1. 本文件第 110 行附近关于 ⑦d 全中变体的文字误写高坐标 `Y≈3.990025`；正确为 `Y=X²+2`：`X=199/200` 时 `Y=39601/40000+2=119601/40000=2.990025`；`X=197/200` 时 `Y=38809/40000+2=118809/40000=2.970225`。事前参照 `UQ-SAMPLE-01-r4-ver04.md` 中该数值正确。
2. 本文件第 107 行对 M 全 A 的未决疑问已由接口/冻结测试核对解决：完整 100 行全 A 是合法组构成（`pop` 等统计可形成并带 `SINGLE_GROUP_DRAW` 标记，`pop.zero.<event>` 在有效连续律下按 `SAMPLING_ZERO` 处理）；删去末行（99 行）才是计划行缺失 `MISSING_EVIDENCE`。
3. 预登记中曾以总体 V 表述 D 的 M 夹具正常输出；接口的 `summary`/`contribution` 中 `V` 是样本方差（两行 `[0,3]` 时为 `9/2`），`reference(p).pop.V` 才是理论总体 V=`9/4`；两者不得混用。
4. ⑦c 原始夹具因第一对 A/B 坐标不同，配对坐标冲突 `INCOMPATIBLE` 优先于去权重/去键的 `MISSING_EVIDENCE`；⑦f 全 `(a,a)` 夹具无坐标冲突时，仅丢配对键/无权重才分别呈现 `MISSING_EVIDENCE`。新测试文件已覆盖 c 的优先级；f 的丢键/缺权重与 ver03 `test_g7f_valid_lost_key_and_missing_weight` 共同覆盖。
5. ⑦d 全中变体并将第一对 B 的 Y 改为 `1` 时，行模型矛盾按输入优先级归 `INVALID_DOMAIN/"coordinate, grid or deterministic response"`（不是 `INCOMPATIBLE`），该行依赖字段及全批传播为 `INVALID_DOMAIN`；其余独立组描述仍按本组证据保留。

### 2.4 独立参照/断言索引（接口核对后）

- A：新件 `test_ver04_a_p0_repeat_r2_counts_details_and_statistics`（`tests/verification/test_uq_sample_01_r4_ver04.py:222` 起）；重复 P0 两批同值/失败/未执行/缺项与冻结 `test_uq_sample_01_r4_ver03.py` `test_g8_repeat_p0_two_equal_batches_failure_unexecuted_and_missing:3087`、首轮 r4 `test_uq_sample_01_r4.py:2060` 互补。
- B：新件 `test_ver04_b_cross_plan_unit_mixed_and_controls:360`；跨计划/单位冲突重复拒绝、同单位对照。
- C：新件 `test_ver04_c_r4_duplicate_orders_stacks_controls_and_r2:507`；冻结 ver03 `test_g7_r4_duplicate_pair_member_f4_basic_order:2734`、`test_g7_r4_duplicate_stacked_anomalies_and_order:2750`、`test_g7_r4_controls_complete_lost_key_coord_conflict_duplicate_impl_key:2825`、`test_g7_r4_duplicate_with_complete_f4_r2:2902` 覆盖同要点并核对全键。
- D：新件 `test_ver04_d_e_unit_support_unknown_single_known_double_r2:738`；冻结 ver03 `test_g7e_unit_support_matrix_all_bases:2556`、`test_g7e_double_conflict_batches_and_repeat:2634` 全量逐字段覆盖。
- E：新件 `test_ver04_e_deletions_c_variants_and_repeats:940`；冻结 ver03 `test_g7a_f4_missing_last_or_all_b_and_r2:1799`、`test_g7a_plan50_missing_b_r2_and_no_cross_n_splice:1885`、`test_g7cd_c_d1_d2_mispaired_and_row_contradiction:2288`、`test_g7cd_r2_conflict_legal_and_two_conflicts:2380`、`test_g7f_valid_lost_key_and_missing_weight:2433` 覆盖 c/d/f 与重复组合。
- F：新件 `test_ver04_f_anomalies_reasons_priority_and_repeats:1195`；冻结 ver03 `test_g7b_f4_withdraw_weight_source_basis_pairkey:1939`（含撤 basis/配对键）、`test_g7b_partition_fixed:2061`、`test_g7b_partition_m_descriptive_retained:2096`、`test_g7b_m_all_a_and_deleted_row:2125`、`test_g7b_weight_independent_full_miss_and_difference_facts:2159`、`test_g7_single_row_s_c_degrees_of_freedom:3462`、`test_g7_selective_and_global_failure:3515`、`test_g7_unknown_and_nominal_design_descriptive_only:3551`、`test_g7_dependence_shared_and_domain_checks:3582`、`test_g7_illegal_and_unsupported_weights:3621`、`test_g7_non_simulation_target_negative_budget_and_odd_quota:3792` 覆盖其余原拒绝例；首轮 r4 `test_uq_sample_01_r4.py` 亦覆盖 7a/b/c/d/f/r4 历史断言位置。
- G：新件 `test_ver04_g_replay_all_11_global_state_and_event_fixtures:1635` 覆盖 11 个 i（j=r=0）、全局状态、独立流、行/事件类型与 ③夹具；冻结 ver03 `test_g8_first_batch_replay_and_contributions:2978`、`test_g8_seed_budget_label_random_state_and_limits:3039`、`test_g8_version_regression_and_mixed_rejection:3150`、`test_g8_cross_plan_weight_budget_grid_and_duplicate_stream_rejection:3199`、`test_g8_history_readonly_33_cells_H_recompute_ledger:3318`、`test_g3_strict_event_grids_two_events_r2:1198`、`test_g3_continuous_full_miss_zero_reasons:1133`、`test_g3_support_diagnostics_and_unresolved:1163` 覆盖其余重放/异常两事件/混汇/历史只读；首轮 r4 `:1912,:2060` 亦对读 r3 与历史。
- H：新件 `test_ver04_h_moments_direct_integrals_weight_bias_and_dependencies:1778` 覆盖连续矩/差平方矩、连续 C 两权重、F4 逐对差/协方差/权重偏差/事件经验矩、S 负修正、固定设计 V MSE 禁返、网格 m32/100 矩/事件/偏差/MSE、7b/d/r4 依赖；冻结 ver03 `test_g1_continuous_reference_and_difference_route:869`、`test_g1_later_budget_scaling:917`、`test_g4_t_designs_continuous_reference:1234`、`test_g4_s_c_difference_direction_and_precision:1271`、`test_g4_s_c_direct_weighted_and_difference_sequences:1289`、`test_g5_f4_c_direct_sequences_and_values:1409`、`test_g5_f4_s_c_weights_population_variance_and_negative_correction:1467`、`test_g6_grid_reference_targets_bias_precision_and_mse:1543`、`test_g6_named_grid_bias_mse_and_fourth_moments:1620` 覆盖其余原八组。

### 2.5 草稿核对改动

- 草稿 `tests/verification/test_uq_sample_01_r4_ver04.py` 在静态名称绑定审查中发现：F 测试使用 `high` 未在 F 函数内定义（E 函数的局部变量不可见）；H 测试末尾 `d_bad` 使用 `high` 与 `a` 均未在 H 函数内定义。
- 已仅作两处订正（未改任何既有冻结件/实现/判据）：在 `test_ver04_f...` 的 `a = Q(1, 200)` 后新增 `high = 199 * a`；在 `test_ver04_h...` 第 7b/d/r4 依赖段新增 `a = Q(1, 200)` 与 `high = 199 * a`。其余模块级/函数内名称、导入、期望值与断言未改。改动前后差异与原因另记于 `docs/verification/UQ-SAMPLE-01-r4-ver04.md`。
- 追加订正：上述补绑定后新件行号在 F 内 +1，故当前起始行为 A222、B360、C507、D738、E940、F1195、G1636、H1779（以函数名为准）。2026-12-22 唯一一次 `.venv/Scripts/python.exe -m pytest tests/verification` 已执行，结果为 `7 failed, 307 passed`、退出码 1，失败/未到达断言详见 `docs/verification/UQ-SAMPLE-01-r4-ver04.md` §4；按规则停止，未修正/未重试。
