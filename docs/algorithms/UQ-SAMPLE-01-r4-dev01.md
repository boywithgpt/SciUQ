# UQ-SAMPLE-01-r4-dev01｜开发算法记录（草稿）

## 实现前登记

2026-12-21，[人工决定](../../ai_research/runs/UQ-SAMPLE-01-r4-dev01.md)批准
[r4](../../research/specifications/UQ-SAMPLE-01-r4.md)全文与其引用的
[r3](../../research/specifications/UQ-SAMPLE-01-r3.md)、[r2](../../research/specifications/UQ-SAMPLE-01-r2.md)
不变基线及全部预定测试。仅限软件；旧提案原文与历史结果只读。分支
`codex/research/uq-sample-01`，起点 `cfbb60d595644c8138142134d301bd78a68a7d60`。

- 仅 `simulation`，通用确定性合成输入。X、Z 独立均匀于 [−1,1] 或各自有放回取等概率符号和奇数中点幅值（m=32、100；m=2 仅 P0 枚举）。单次原值、单位 1，无时空聚合。P-v1/P0、P1：X²、X²+XZ，支持 [0,1]、[−1/4,2]；T-v1/A、B：X²+2·1{|Z|>1−q}，q=1/100、1/25，支持 [0,1]∪[2,3]。J1、J2 同键严格超越 3/2、9/4，分别报告。
- I 条件、M 混合均为 N 个独立实现；M 按题设 w=P(A)=1/2 或 9/10 抽组，不二次加权。S 为各 k=N/2 个独立边际；C 为 k 个独立共输入对，按 pair 而非行序匹配。批号、流、行键、失败和配对分开。总体要求分组互斥完备；等行描述不替代权重。对比分别为 B−A。
- 逐目标沿用 r2 §§3–5：Y 与事件均值、输出 V、均值及样本方差抽样方差、整批全漏；组内样本方差和配对协方差用 n−1、k−1；总体方差保留两恒等式及负修正。单条不能估样本方差；S/C 总体 V 的理论精度不支持。分列连续、网格、偏差、MSE 与批误差；每个 H 需 R 个合法贡献才报平均和 MCSE²=Σ(H−均值)²/[R(R−1)]。不构造区间、联合覆盖或排名。
- 唯一行为增量按 r4 §2：C 同键重复同组使设计失效，拒绝异常组描述和双方设计推断，不抹掉另一组合法描述。原单位、支持、实现键与行值单独核。状态优先级按 r3 §2，不补零、重抽、降级或重定预算。
- 判据为 r2 §6、r3 §§4–5、r4 §§2–3 原八组及所有补项，整数与 Fraction 精确判等，禁返项查状态、原因、空值和标记。确定性夹具、数学枚举、11 个 j=r=0 首批、历史 33 格只读；新增正式预算 0。首次单测失败即停，不重试。独立验证与审查另立证据。
- 来源为题设与上述推导，无另引外部文献、实测、私有数据、训练、校准或留出。只计输入、设计抽样及网格效应，不估求解噪声、模型偏差、测量或代理误差。无物理、观测或外推结论。

## 完成后追加｜2026-12-21

### 开发范围与复现条件

仅新增本记录、[r4 入口](../../src/sciuq/sample_r4.py)和[开发单测](../../tests/unit/test_uq_sample_01_r4.py)。未提交、推送或合并。起点与这两个工作区文件缺一不可；本地未跟踪文件不是远端复现证据。

编辑前 `git branch --show-current` 输出 `codex/research/uq-sample-01`，`git rev-parse HEAD` 输出 `cfbb60d595644c8138142134d301bd78a68a7d60`，`git status --short --branch` 输出：

```text
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
 M ai_research/OPENCode_SETUP.md
 M ai_research/README.md
 M ai_research/check_models.py
 M ai_research/test_check_models.py
 M opencode.json
?? ai_research/runs/UQ-SAMPLE-01-r4-dev01.md
```

预检：`git ls-files` 确认原 `src/sciuq` 六个 Python 文件、`tests/unit` 四个测试文件、`examples/uq_attr_01.py`、`benchmarks/study.example.json`、r2 驱动和历史五文件均已跟踪。r2 `sample.py` 与驱动的 `git ls-files --eol` 均 `i/lf w/lf attr/text eol=lf`。查看导入、读写与生成调用、目录和 `.venv/pyvenv.cfg`、已装包清单；虚拟环境不含系统站点包。读取根 `pyproject.toml` 返回 `File not found: pyproject.toml`，根目录无此文件，不以此为依赖依据。无新安装；依赖检查不等同于供应链鉴证。运行前最后一次 `git status --short --branch --untracked-files=all -- tests/unit src/sciuq examples benchmarks`：

```text
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
?? src/sciuq/sample_r4.py
?? tests/unit/test_uq_sample_01_r4.py
```

运行前后 `git hash-object src/sciuq/sample_r4.py tests/unit/test_uq_sample_01_r4.py` 同序输出：

```text
25490b77a81d5926bf71fc889894b1c030e7754d
3a92c7dd2a5da06f45fbf2c24fa8231fa0355a20
```

数值依赖：Python 3.13 标准库及仓库只读 `sample.py`、`sample_r3.py`，无 AI、联网或求解器。`cell` 的来源标签 `UQ-SAMPLE-01-r4 §1.1` 沿用版本化约定，定义指向继承的 **r3 §1.1**。r4 严格检查计划类型和版本后向固定生成规则、参照和分解传计划参数，返回 r4 类型；批审核、汇总调度、H 投影、重复身份与汇总由 r4 执行，不将旧摘要或贡献改版导入。复用基线的组内和固定设计运算。实现键问题仍全批阻断；C 重复成员按组收集，在本组原始合法性与双方设计有效性两处分别判非法。冲突及非法优先于缺键；配对不可用不返回配对明细。保留批的原行、失败和计划单位，实际独立单位数另判。

开发测试复用 `tests/unit/test_uq_sample_01_r3.py` 的纯期望算术（原点矩、中心化、误差映射、描述辅助函数）、解析器与只读历史审计。测试不改旧模块或全局绑定。新测试显式调用 r4，以独立于被测统计量的输入计算正常期望；`regression` 再以同一行输入对读 r3，比较除版本外的字段，不拿旧通过数替代。测试依赖 pytest 及现有项目单测依赖；旧目录还含其他合成课题的单测。

### 首次且唯一一次开发单测

在上述版本、同一批历史文件与已有 Windows 虚拟环境下，从仓库根目录执行 `.venv/Scripts/python.exe -m pytest tests/unit`。工具完整输出：

```text
============================= test session starts =============================
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <REPO_ROOT>
collected 228 items

tests\unit\test_uq_attr_01.py .............                              [  5%]
tests\unit\test_uq_multi_01_r2.py ...................................... [ 22%]
.............................................                            [ 42%]
tests\unit\test_uq_sample_01_r2.py ............................          [ 54%]
tests\unit\test_uq_sample_01_r3.py ..................................... [ 70%]
.............                                                            [ 76%]
tests\unit\test_uq_sample_01_r4.py ..................................... [ 92%]
.................                                                        [100%]

============================= 228 passed in 6.88s =============================
```

目录 228 收集、228 通过；r4 进度点 37+17=54，54 通过。失败、错误、跳过、取消选择和中断均未报告，无复测；工具未另打印数字退出码。未发现预定开发子例未收集或断言中断。运行后 `git status --short --branch`：

```text
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
 M ai_research/OPENCode_SETUP.md
 M ai_research/README.md
 M ai_research/check_models.py
 M ai_research/test_check_models.py
 M opencode.json
?? ai_research/runs/UQ-SAMPLE-01-r4-dev01.md
?? docs/algorithms/UQ-SAMPLE-01-r4-dev01.md
?? research/briefs/UQ-SAMPLE-01-r4-verification-dev01.md
?? src/sciuq/sample_r4.py
?? tests/unit/test_uq_sample_01_r4.py
```

原五项修改和授权记录未动；期间另见独立验证简报未跟踪，不是本开发任务所写，未读取或改动。

### 实际断言索引

下表仅指以上首次开发运行。`check` 对条件、指标、版本、目标、单位、精确值类型、标记和状态逐项断言；非成功要求空值、非空原因且无成功标记。特定原因另验关键词，不要求所有原因字符串逐字相同。`exact_map` 核完整键集。`pipeline` 查计划、模型、支持、实际计数、批号、流和失败。`combine` 以不同批号检查每个 H 的明细、可用数及平均和 MCSE²；R=2 完整项用差平方/4 对读，不完整均缺证且空。非网格合法批本就没有网格误差贡献。

| 组及测试名（省略 `test_`） | 实际执行与判定 |
|---|---|
| ① `1_continuous` | I 四条件、M 双权重、n=2/100/400；原点矩展开至四阶、混合后中心化、输出 V、均值和样本方差精度、漏尾，n=2 另展开两次观测差的二、四次矩；P0/P1/A 锚点及 V 不变、均值方差缩至 1/4。 |
| ② `2_exact`、`2_ordered_pairs`、`2_types` | P0 三行、逆序、常数、单条、禁 T，M N=100 的 9/10 与 18/20；0.0、0.9、布尔、字符串、Decimal 分别测行、索引、预算、权重等拒绝。m=2 独立 16 行样本 V=1/15；16×16 有序双行含 16 对角，逐批均值、差平方/2 与 /4；V 为 0、1/8 各 128，期望 1/16、方差 1/256；拒正式生成。 |
| ③ `3_strict`、`3_zero` | 两组等号、Y 与同键两指示、K=2/1、全漏/全中和连续二项零项；两网格异号与同值异键两行，逐事件查样本、H、R=2 全漏均值 1、MCSE² 0、连续/网格误差，区分抽样零、网格排除、Y>3 空集、证据不足及不可能记录。 |
| ④ `4_design` | N=100 M/S/C 两权重全参照；S 独立边际，C 按共用 Z 三带、X² 矩与 J2 半区直接积分加权和及 B−A 的一、二阶矩，查三量精度、单位数与两漏尾。误用等配额偏差 Y、J1、J2 分别 +3/125、+3/250、+3/500。 |
| ⑤ `5_f4`、`sample_values` | 两权重、S/C、B 逆序。C 按键显式组 Y、J1、J2 加权和及差序列，直接求均值与样本方差/k，另核协方差；S 用独立边际，非配对。等行描述与加权点值分列，两总体 V 公式恒等，半权 C 为 121/64、S 为 879/512，负修正 −89/128 不截零。丢键、非法成员见下。 |
| ⑥ `6_grid_matrix`、`enumerate_plan` | m=32/100 各十计划，逐计划双重枚举有符号 X、Z 和适用组，C 同输入累加积、加权和、差、双漏；完整连续/网格矩、目标、精度、漏尾及分解。160 偏差、152 MSE、8 个 S/C 总体 V 禁返；m=32 尾带、A 的 J2 MSE=1/40000 和四阶矩，m=100 事件及 −1/120000 锚点。 |
| ⑦a、⑧.4 `7a_8_partial` | S/C 各删 B 末行、整 B、每组 50 缺 B，与同 N=8 或 100 完整批组合六次。逐键查 A 有效估计、精度、两事件、误差及完整汇总；B/跨组受阻、缺行原因、无整批判断。非网格项可用数 A 2、其余 1；网格误差 0。 |
| ⑦b `7b_levels`、`7b_m_i`、`7_remaining_domain_and_priority` | 权重、来源、设计、依据、分组真假与未知；k=1、选择性失败、各 50 分组冲突；全 A 的 M 完成/缺行、I 缺行、依赖强套 iid、S 共用、名义值和缺证。重复键、行值/网格、坐标、非法概率、负/奇数预算、未知模型/设计、未支持合法权重、非模拟目标按字段拒绝。 |
| ⑦c/d、⑧.3 `7cd_8_conflict` | C N=4 m=100 的全漏、部分、全中，逐案核两组描述、两个 K 及用途、总体描述、整批 K 与 zero、设计量及所有 H 无成功标记；分别叠加缺 w、另一键遗失、行 Y 非法。合法+冲突、双冲突的每项可用数 1、0，整格均值与 MCSE² 均空；同计划双合法全漏 2、频率 1、MCSE² 0。 |
| ⑦e、⑧.4 `7e_8_alignment` | M 两行、S/C F4、P0 三行的正常及 kg、支持假、单位未知、支持未知，按正常完整字段集查样本、理论与 H，T 两事件均直接索引。M 正常 3/2，kg 时 A=0、B=3 原单位仅描述，禁止合并；M 本来无条件设计，组内设计型 zero 为 OUT。两种已知冲突各作同计划双批，所有 H 可用数 0。 |
| ⑦f `7f_pair_evidence`、`lost_pairs` | F4 与合法网格全漏 C，整批丢键及只丢末键保留边际、点值和计数，禁配对、依赖精度、修正 V 与整批 zero 贡献；仅缺 w 仍核差及整批抽样零解释。 |
| r4 §2 `r4_members` | 分别 B、A 末键 3→2，原序、逆序；完整、仅缺键、坐标冲突、重复实现键对照。保留 8 行、原键、计划与实际，另一组均值 25/16 或 33/16、描述比例及计数；异常组、双方推断、跨组、整批判断、误差与 H 非法。各叠加 kg、支持未知、另一组 Y 矛盾，按依赖判；与合法 F4 同计划 R=2 全项核明细与缺证汇总。B 重复两行 Y 同为 3 也未放行。 |
| ⑧.1 `8_streams` | 3300 个种子按 1700000+10000i+1000j+r、预算总数与 M 边界 4/5、8/9。仅 i=0…10、j=r=0 各 N=100 首批；I/M/S 各 100 单位，C 50 对。局部整数流独立建行键、组、配对、坐标、Y 和两事件，以期望行重算全部样本及 H，不从实得统计量填期望。i=7、9 分查等行/加权；正常样本、H、参照与 r3 分版本对读；全局随机状态不变。 |
| ⑧.2 `8_repeat_failure_and_omission`、`8_isolation` | P0 双常数批：平均 1/2、偏差 1/6、均方误差 5/18、平均批内精度 0、两 MCSE² 为 1/4、1/36；失败/未执行/缺项的计数、原因与明细分开。拒不同计划、网格、权重、版本、批号或重复流及替换字段。 |
| ⑧.2 `8_history_read_only` | 复用历史审计核 r2 源码及驱动摘要、33 格计划、启动、完成、失败、未执行、诊断和账本。另由历史批 `items` 与独立目标重算每项 H，对照存储后按原始和及平方和重算各格平均与 MCSE²；另对读 r4 理论。历史 3300 批、231 万求值、210 万独立单位、183 次负修正、0 单组 M，均非 r4 正式运行。 |

### 未核与停止点

以上无已知开发断言中断，不是覆盖率测量或独立验证。未重建历史原始行，未运行实验入口、配置测试、独立验证、技术审查或新增正式批次；未检验随机流独立性、物理适用性或收敛排名。历史两个摘要只标识 r2 源与驱动。软件总判定待独立核验和审查；科学接受与合并决定留给人工。
