# UQ-SAMPLE-02-v1-plan01 验证记录

## 上半区：运行前独立参照（冻结，运行后不得改写）

- 日期：2026-12-22
- 任务：UQ-SAMPLE-02-v1-plan01（用户明确批准该版规格与独立测试表 1–4）
- 分支/状态检查（授权命令 `git branch --show-current`、`git status --short --branch`）：
  - 当前分支 `codex/research/uq-sample-01`，跟踪 `origin/codex/research/uq-sample-01`。
  - 工作区不干净：存在与本任务无关的既有修改、删除与未跟踪文件。验证过程不修改任何实现、历史证据、公共基线或其他任务文件，只新增本记录与 `tests/verification/active/test_uq_sample_02_v1.py`。
- 接触边界与先前接触披露：
  - 仅用 `read` 读取 `research/specifications/UQ-SAMPLE-02-v1-plan01.md` 第 5–19 行（§1 无答案输入区，含测试表 1–4）；未读取其余行或整卡。
  - 读取了 `research/briefs/UQ-WORKFLOW-r2.md`（遵循工作流）。
  - 通过授权 git 分支/状态命令看到了既有文件名列表（仅文件名，未读内容）。
  - 未读取实现、算法/数学稿、报告、审稿、开发记录、单元测试、其他验证测试或任何运行输出。接口绑定仅采用任务给定的 `from src.sciuq.sample02 import upper, tail` 与属性 `.lo .hi .complete .calls`。
  - 本参照与判据在查看实现与任何实测值之前冻结。

### 1 对象、设计与得分（来自 §1 无答案输入）

- 固定批合成 T-v1 仅作为范围背景；本次接口验证只涉及精确离散尾概率 `tail` 与精确上界搜索 `upper`，不涉及 T-v1 模拟、连续律偏差、物理有效性、外推、包络、配对差或同时覆盖。
- 设计：
  - I：N 个同条件 iid Bernoulli 行；得分 `s =` 总命中数（0..N）。目标 θ 为该条件率。
  - M：N 个 iid 行，每行按总体权重重新抽组，不对组数条件化。每行命中概率 `θ = w_A p_A + w_B p_B`，其中 `w_A = a/(a+1)`, `w_B = 1/(a+1)`，行间独立，故总命中数 `T ~ Bin(N, θ)`；目标 θ 为该已知权重总体率。`a ∈ {1,9}`。
  - S：两组各 `k = N/2` 个独立同组 iid 行，组间独立；`K_A ~ Bin(k,p_A)`, `K_B ~ Bin(k,p_B)` 独立；得分 `s = a K_A + K_B`（a∈{1,9}）。目标 `θ = (a p_A + p_B)/(a+1)`。
  - C：`k = N/2` 个 iid 对，对内任意四格联合律 `(p00,p01,p10,p11)`。记每对得分 `a A + B`；总分 `T = a K_A + K_B`。目标 `θ = (a p_A + p_B)/(a+1)`，其中 `p_A = P(A=1)`, `p_B = P(B=1)`。
- I 的 `a` 传 `None`；M/S/C 的 `a ∈ {1,9}`。
- 严格事件只取 `Y > 3/2` 或 `Y > 9/4` 的固定模拟律事件率背景，不改变上述得分/参数域定义；测试不推断其他量。
- 左尾含并列：`P(T ≤ s)`，即包含 `T = s` 的质量。`tail(block,n,s)` 返回精确有理数 `P(Σ_{i=1}^n X_i ≤ s)`。

### 2 表 1 的独立参照（`tail`）

输入 block 为按得分 0 起索引的非负整数质量向量，总质量 `M = Σ block`；归一化后取 n 个 iid 块之和。独立参照为
`ref_tail(block,n,s) = (Σ_{d=0}^{s} [t^d] (Σ_i block[i] t^i)^n) / M^n`（`s` 超过最高次数时即 1），全部用整数多项式卷积与 `Fraction` 计算。

覆盖：
1. 显式块 `(1,19)`, `(0,1,0,3)`, `(3,0,1)`, `(0,2)`, `(1,0,0,1)`。
2. 在得分 `0,1,9,10` 上分配总质量 4 的全部非负整数向量：即全部非负整数四元组 `(c0,c1,c9,c10)` 满足 `c0+c1+c9+c10=4`，共 `C(7,3)=35` 个；构造为长度 11 的向量（索引 0,1,9,10 放置质量，其余为 0），按最高非零索引截取。
3. 对上述每个块，`n ∈ {1,2,4}`，`s` 从 0 到（该向量最高索引 × n）逐个遍历。
4. 额外检查 `(1,19)`、`n=1`、`s=0`：独立值为 `1/20`（等号阈值），确认左尾含并列且精确。

### 3 参数格（表 3）与 `upper` 的独立参照

按表 3 的字面定义，对给定正整数 `scale` 与设计/参数 `a`，参数格为：

- I/M：单率格 `θ = i/scale`，`i=0..scale`。对 M，因每行命中概率为总体率 θ 且行独立，`T ~ Bin(N,θ)`，故在相同 N,s,scale 下 M 与 I 的独立期望相同（与 a 无关；仍分别用 a=1、a=9 调用 M 测试）。
- S：两边际格 `p_A = i/scale`, `p_B = j/scale`，`i,j=0..scale`。
- 等权 C（a=1）：令 `x = P(W≥1) = P(A+B≥1)`（单命中总质量）、`z = P(W≥10)`（双命中质量；此处 W=A+B 或按 P(A=1,B=1)）。格为 `x = i/scale`, `z = j/scale`, `0 ≤ j ≤ i ≤ scale`。每对得分块质量：`P(V=0)=1−x`, `P(V=1)=x−z`, `P(V=2)=z`；目标 `θ = (x+z)/2`。
- 非等权 C（a=9）：记 `x=P(W≥1)`, `y=P(W≥9)=P(A=1)`, `z=P(W≥10)=P(A=1,B=1)`, `W=9A+B ∈ {0,1,9,10}`。`M₀ = scale`, `D = 32 M₀`。格点为整数索引 `0 ≤ z ≤ y ≤ x ≤ 1` 满足
  - `z = j/M₀`（j 整数），
  - `y = l/D`（l 整数，l=0..D），
  - `x = i/M₀`（i 整数，y≤x≤1）或 `x = y`（边界面精确加入）。
  每对得分块质量：`P(W=0)=1−x`, `P(W=1)=x−y`, `P(W=9)=y−z`, `P(W=10)=z`；目标 `θ = (9 p_A + p_B)/10 = (x+8y+z)/10`。

独立参照 `ref_U(design,N,a,scale,s)`：
`U = max { θ(law) : law ∈ 该格, P_law(T ≤ s) ≥ 1/20 }`，
其中比较用精确整数/有理数，且包含等号（`≥ 1/20`，并列同报）。所有尾概率由独立多项式卷积计算，不调用待测实现。

精确整数化实现参照：
- I/M：块 `[scale−i, i]` 的 N 次幂，分母 `scale^N`，`θ=i/scale`。
- S：块 A 为长度 `a+1`（0 处 `scale−i`、a 处 `i`），块 B 为 `[scale−j, j]`；各取 k 次幂后卷积，分母 `scale^(2k)`，`θ=(a i+j)/((a+1)scale)`。
- 等权 C：块 `[scale−i, i−j, j]` 的 k 次幂，分母 `scale^k`，`θ=(i+j)/(2 scale)`。
- 非等权 C：统分母 `D=32 scale` 的整数质量 `w0=D−X`, `w1=X−L`, `w9=L−Z`, `w10=Z`（`X=D x`, `L=D y=l`, `Z=D z`；`x=i/scale` 时 `X=32i`，`x=y` 时 `X=L`），块 11 项向量 `[w0,w1,0,...,w9,w10]` 的 k 次幂，分母 `D^k`，`θ=(X+8L+Z)/(10 D)`。

独立可达得分集合：
- I/M：s=0..N。
- S/C：k=N/2，s 取全部 `{a u + v : u,v=0..k}` 的不同值。

### 4 表 2 的预期判据

对表 2 全部组合：
- I：N∈{1,2,4}，a=None；M：N∈{1,2,4}，a∈{1,9}；S：N∈{2,4}，a∈{1,9}；C：N∈{2,4}，a∈{1,9}。
- 每种组合取 `scale ∈ {4,8}`、全部可达得分 s、`budget=10000`。
- 期望：`complete is True`，`lo == hi == ref_U(...)`；`0 ≤ lo ≤ hi ≤ 1`；`calls` 为不大于 budget 的非负整数；`lo,hi` 为有理数（`numbers.Rational`，非 bool/float）；`complete` 为 bool。
- 独立性质检查：对相同 (N,s,scale)，M 的返回与 I 相同（a=1,9 均验证）。
- 额外预算扫描：C、a=9、N=4、s=9、scale=8。先以 budget=10000 完整运行所得 `full_calls = res.calls` 作为该例完整运行次数（仅用于确定预算取值，不作为科学期望值）；对每个整数 `b = 0..full_calls` 调用 `upper(..., budget=b)`：
  - 类型/计数契约同上，且 `calls ≤ b`；
  - 括号有效：`lo ≤ ref_U(...) ≤ hi`，`0 ≤ lo ≤ hi ≤ 1`；
  - `b=0` 时 `calls == 0` 且 `complete is False`；
  - `b < full_calls` 时 `complete is False`；
  - `b == full_calls` 时 `complete is True` 且 `lo == hi == ref_U(...)`。
  - 不假定未在无答案输入中给出的 k=2 起始括号具体端点。

### 5 表 4 的解析起始范围分支与手算参照

非等权 C 起始括号（精确十进制有理数）：
- `lo₀ = max(0, s/(10k) − b)`, `hi₀ = min(1, s/(10k) + a₀)`。
- k=50：(a₀,b)=(0.176,0.0164)=(22/125, 41/2500)
- k=200：(a₀,b)=(0.088,0.0082)=(11/125, 41/5000)
- k=800：(a₀,b)=(0.044,0.0041)=(11/250, 41/10000)

表 4 用例（`N=2k`, a=9, scale=4）：
1. k=50,200,800，s=0，budget=0：
   - 期望 `lo=lo₀`, `hi=hi₀`, `complete=False`, `calls=0`：
     - k=50：`(lo,hi)=(0, 22/125)`
     - k=200：`(0, 11/125)`
     - k=800：`(0, 11/250)`
2. k=50,200,800，s=0，budget=10000：
   - s=0 时 `P(T=0)=(1−x)^k`，θ=(x+8y+z)/10，格 `D=128, M₀=4`。
   - 独立穷举结果（手算+格枚举双重核对）：
     - k=50：最大可行 `x=y=7/128, z=0`（`(121/128)^50≥1/20`；`x=1/4` 或 l=8 均失败），`U=63/1280`。
     - k=200：`x=y=1/128, z=0`（`(127/128)^200≥1/20`；l=2 失败），`U=9/1280`。
     - k=800：l=1 失败（`(127/128)^800<1/20`），仅 `x=y=z=0`，`U=0`。
   - 期望 `complete=True`, `lo=hi=上述 U`, `calls≤10000`。
3. k=50, s=250, scale=4, budget=10000（N=100, a=9）：
   - 独立分布卷积核查：穷举表 3 非等权 C 格（M₀=4,D=128），对每个格点构造 {0,1,9,10} 上整数质量块 `(D−X, X−L, L−Z, Z)`，精确计算 `P(T≤250)`（分母 `D^50`，含并列），求满足 `≥1/20` 的最大 `θ=(X+8L+Z)/(10D)`。
   - 利用已证单调性（固定 y,z 增大 x 使质量 0→1、固定 x,z 增大 y 使 1→9、固定 x,y 增大 z 使 9→10，均随机增大 W，故左尾不增；θ 随 x,y,z 均增）对格枚举作严格剪枝；独立卷积采用无进位大整数打包多项式幂，精确比对 `20·数值 ≥ 128^50`。
   - 期望 `complete=True`, `lo=hi=该独立格最大值`, `calls≤10000`。

### 6 统一契约与测试表设计

测试文件：`tests/verification/active/test_uq_sample_02_v1.py`（轻量、表驱动）。
- 导入严格绑定：`from src.sciuq.sample02 import upper, tail`；`upper` 结果仅以 `.lo .hi .complete .calls` 访问；不依赖实现内部类、内部函数或输出作期望。
- 独立参照函数全部由 `fractions.Fraction` 与整数多项式卷积实现，覆盖表 1–4 全部规定子例。
- 所有数值断言使用精确有理数相等；不设置容差、不依赖近似。

## 下半区：实测记录（运行后追加）

### 1 语法检查（0-token）

- 实际命令：`.venv/Scripts/python.exe -m compileall -q tests/verification/active`
- 结果：无输出，shell 退出状态 0（来自 shell 工具返回）。
- 说明：仅检查语法；运行前已人工逐项自核导入、变量绑定、契约类型、参照与子例完整性。

### 2 单次可信测试运行

- 实际命令：`.venv/Scripts/python.exe -m pytest tests/verification/active`
- 版本（来自 pytest 会话头）：
  - platform win32
  - Python 3.13.0
  - pytest 9.2.0
  - pluggy 1.7.0
  - rootdir: `<REPO_ROOT>`
- 收集/通过/失败/跳过：collected 4 items；0 passed；4 failed；0 skipped（输出未报告 skipped）；耗时 0.58s。
- 退出状态：shell 退出码 1（来源：shell 工具返回的 `Exit code: 1`；pytest 汇总 `4 failed`）。
- 首败与未到达项（未重试、未筛选、未修改参照或判据）：
  1. `test_tail_table1`：首个子例 `tail([1, 19], 1, 0)` 抛出 `TypeError: block must be a tuple`（`src\sciuq\sample02.py:64`，由 pytest 回溯显示）；其余全部表 1 块/`n`/`s` 及额外等号断言未到达。
  2. `test_upper_table2_main`：首个组合 `design="I", N=1, s=0, scale=4` 在 `assert lo == hi == expected` 失败，断言重写显示 `assert Fraction(3, 4) == Fraction(1, 1)`（此前 `_check_common` 与 `res.complete is True` 通过）；其后全部表 2 组合（I/M/S/C，含 M=I 比较）未到达。
  3. `test_upper_budget_sweep_c9`：完整预算 10000 调用后 `assert lo == hi == expected` 失败，断言重写显示 `assert Fraction(1153, 1280) == Fraction(1189, 1280)`（`_check_common` 与 `complete is True` 通过）；预算 0..full_calls 扫描循环未到达。
  4. `test_table4_non_equal_c`：k=50、s=0 的 budget=0 起始括号断言（`lo=0, hi=22/125, complete=False, calls=0`）及独立参照 `63/1280 == known` 通过；随后 budget=10000 的完整运行在 `assert flo == fhi == expected_u` 失败，断言重写显示 `assert Fraction(63, 1280) == Fraction(27, 256)`；其余 k=200、k=800 与 k=50、s=250 子例未到达。
- 结论：本轮实测未通过；本记录只追加实测，不修改上半区运行前独立参照与测试判据。
