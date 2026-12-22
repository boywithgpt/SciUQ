# UQ-SAMPLE-02-r1｜固定 iid 二项单侧精确上限与零命中特例：文献证据备忘

**日期：** 2026-12-18

**范围：** 仅二项模型，固定预算、固定事件、iid 抽样；核对单侧精确置信上限、零命中公式、双侧区别及可迁移边界。不涉及分层样本量最优化，不改变任何历史判据或软件状态。

## 1. 结论摘要

设预先固定样本量 \(n\)，在给定未知参数 \(p\in[0,1]\) 下 \(X=\sum_{i=1}^n I_i\)，\(I_i\stackrel{\mathrm{iid}}{\sim}\mathrm{Bernoulli}(p)\)，观察到 \(X=x\)。单侧 \(1-\alpha\) 精确置信上限 \(U_{1-\alpha}(x,n)\) 由下式定义（\(x<n\)）：

\[
\sum_{j=0}^{x}\binom nj\,u^j(1-u)^{n-j}=\alpha,\qquad u=U_{1-\alpha}(x,n),
\]

且 \(x=n\) 时 \(U=1\)。等价地，在 \(x<n\) 时可写为

\[
U_{1-\alpha}(x,n)=Q_{1-\alpha}\{\mathrm{Beta}(x+1,n-x)\},
\]

其中 \(Q\) 为 Beta 分布的 \(1-\alpha\) 分位数。**零命中特例 \(x=0\)** 时方程化为 \((1-u)^n=\alpha\)，故

\[
\boxed{\,U_{1-\alpha}(0,n)=1-\alpha^{1/n}\, }.
\]

例如单侧 95% 上限取 \(\alpha=0.05\)，即 \(1-0.05^{1/n}\)；对较大 \(n\)，\(1-(0.05)^{1/n}\approx -\log(0.05)/n\approx 3/n\)，但 \(3/n\) 只是大样本近似，不是精确式。

重复抽样意义下，该上限程序满足：对每个真实 \(p\)，覆盖概率
\[
P_p\{p\le U_{1-\alpha}(X,n)\}\ge 1-\alpha,
\]
且覆盖概率的下确界为 \(1-\alpha\)。由于二项分布离散，逐点覆盖通常偏保守，不能把“精确”理解为对每个 \(p\) 覆盖概率恰等于 \(1-\alpha\)。它也不表示在已经观察到 \(X=0\) 后 \(P(p\le U\mid X=0)=0.95\)；这是频率学程序的长程覆盖保证，不是贝叶斯后验概率。

**最重要区别：** 等尾双侧 95% Clopper–Pearson 区间把 \(\alpha/2=0.025\) 放在每个尾部，因此 \(x=0\) 的上端为 \(1-(0.025)^{1/n}\)；它不是单侧 95% 上限。单侧 95% 使用单尾 \(0.05\)，其零命中上限 \(1-(0.05)^{1/n}\) 等于等尾双侧 **90%** 区间的上端。调用软件时必须核对输出究竟是 one-sided 还是 two-sided、以及传入的是总显著性水平 \(\alpha\) 还是单尾尾概率。

---

## 2. 来源与核对结果

### 2.1 Clopper 与 Pearson（1934）——原始来源

- **书目：** C. J. Clopper and E. S. Pearson (1934), “The Use of Confidence or Fiducial Limits Illustrated in the Case of the Binomial,” *Biometrika* **26**(4), 404–413 (December 1934).
- **标识/链接：** DOI [10.1093/biomet/26.4.404](https://doi.org/10.1093/biomet/26.4.404)；JSTOR DOI [10.2307/2331986](https://doi.org/10.2307/2331986)；[Oxford Academic 摘要页](https://academic.oup.com/biomet/article-abstract/26/4/404/291538)。
- **已核对内容：** 公开扫描文本的检索摘录显示：样本 \(n\)、命中数 \(x\)、总体比例 \(p\)，并以二项展开的尾和 \(S(p,n;0\ldots x)\) 与 \(S(p,n;x\ldots n)\) 构造置信带；式 (4)–(5) 对中心 95% 区间分别以 \(0.025\) 限制两侧尾部（pp. 405–406，式 (4)–(5)）。摘录还指出区间不必是 “central”，并在讨论 \(x/n=0\) 的图边界时说明端点对应二项首项 \((1-p)^n=0.025\) 或 \(0.005\)（约 pp. 409–410，OCR 页码边界不完全清晰）。
- **可支持：** 二项参数精确置信限的原始构造、等尾双侧使用 \(\alpha/2\)、零命中端点由 \((1-p)^n\) 等于尾概率确定。取单一尾概率为 \(\alpha\) 即得到单侧精确上限；这是对原构造的单尾特化，不把论文误称为已经单独列出本文所需的单侧公式。
- **局限：** 原文 PDF 的两次直接抓取均返回 HTTP 403；上述页码/公式来自检索结果中的公开扫描文本摘录，未逐页打开原 PDF 图像。正式发表前如要求原版逐页核对，应由人工复核。

### 2.2 NIST Technical Note 2119（2020）——权威机构技术说明，主要核对双侧

- **书目：** Zhan-Qian John Lu (2020), *Estimating Instrument Performance: with Confidence Intervals and Confidence Bounds*, NIST Technical Note 2119, U.S. National Institute of Standards and Technology, September 2020, 54 pp.
- **标识/链接：** DOI [10.6028/NIST.TN.2119](https://doi.org/10.6028/NIST.TN.2119)；[NIST 公开 PDF](https://nvlpubs.nist.gov/nistpubs/TechnicalNotes/NIST.TN.2119.pdf)。
- **已核对内容：** §4.1 “Clopper-Pearson Interval”（p. 15）给出
  \[
  \sum_{k=s}^n \binom nk p_0^k(1-p_0)^{n-k}=\alpha/2,\qquad
  \sum_{k=0}^s \binom nk p_0^k(1-p_0)^{n-k}=\alpha/2,
  \]
  并注明 \(s=0\) 时下端取 0、\(s=n\) 时上端取 1；式 (20) 表述覆盖概率至少 \(1-\alpha\)。
- **可支持：** 权威技术文档明确把标准 Clopper–Pearson 双侧区间定为每尾 \(\alpha/2\)，并给出覆盖解释；可作为“不要把双侧 95% 的 \(\alpha/2\) 当成单侧 95% 的 \(\alpha\)”的直接依据。
- **局限：** 该节明确讨论双侧区间，未在该提取段中给出单侧零命中公式；且本次仅通过检索摘录核对，未直接抓取 PDF。

### 2.3 Scholz（2019）——单侧精确上限与覆盖的数学说明

- **书目：** Fritz Scholz (2019), *Confidence Bounds & Intervals for Parameters Relating to the Binomial, Negative Binomial, Poisson and Hypergeometric Distributions With Applications to Rare Events*, University of Washington, dated 17 November 2019.
- **链接：** [公开 PDF](https://faculty.washington.edu/fscholz/DATAFILES498B2008/ConfidenceBounds.pdf)。
- **已核对内容：** §2.2（p. 7 起）由单侧检验反演定义 \(C(x)\)，式 (4) 令
  \[
  P_p(X\le x)=\sum_{i=0}^{x}\binom ni p^i(1-p)^{n-i}=\alpha=1-\gamma
  \]
  解出上界 \(\hat p_U(\gamma,x,n)\)，并注明 \(x=n\) 时取 1；§2.2.1 讨论置信系数 \(\inf_p P_p(p\in C(X))=\gamma\)；§2.2.2（p. 9）明确给出
  \[
  \hat p_U(\gamma,0,n)=1-(1-\gamma)^{1/n}=1-\alpha^{1/n},
  \]
  以及大 \(n\) 时约 \(3/n\) 的 “Rule of Three”。
- **可支持：** 固定 iid 二项模型下单侧精确上限的方程、覆盖下确界、零命中闭式解及 \(3/n\) 的近似性质。
- **局限：** 大学技术讲义/工作稿，非期刊同行评议原始论文；其公式与原始 Clopper–Pearson 构造一致。公开 PDF 未被本工具直接解析（文件类型不支持），内容依据检索摘录。

### 2.4 Iwasaki 与 Hidaka（2001）——明确区分单侧尾概率与双侧等尾

- **书目：** Manabu Iwasaki and Noriko Hidaka (2001), “Notes on the Central and Shortest Confidence Intervals for a Binomial Parameter,” *Japanese Journal of Biometrics* **22**(1 & 2), 1–13.
- **链接：** [J-STAGE 公开 PDF](https://www.jstage.jst.go.jp/article/jjb/22/1.2/22_1.2_1/_pdf/-char/en)。检索摘录未显示 DOI，故不补造。
- **已核对内容：** 式 (3)–(4) 用两个尾概率 \(\alpha_1,\alpha_2\) 定义上下限；式 (5)（呈现在 p. 4 附近）给出 \(x=0\) 时 \((1-p_U)^n=\alpha_2\)，从而 \(p_U=1-\alpha_2^{1/n}\)。文章并讨论中心区间取 \(\alpha_1=\alpha_2=\alpha/2\)，同时指出对边界或单侧情形有作者取 \(\alpha\) 而非 \(\alpha/2\)，并提醒需明确标注为单侧。
- **可支持：** 一般双尾参数化下单侧取 \(\alpha_2=\alpha\) 的定义，以及零命中通式；直接展示单侧/双侧参数化的差别。
- **局限：** 通过检索摘录核对，未直接打开 PDF。

### 2.5 McCracken 与 Looney（2017）——零命中单侧上限的专门讨论

- **书目：** Courtney E. McCracken and Stephen W. Looney (2017), “On Finding the Upper Confidence Limit for a Binomial Proportion when Zero Successes are Observed,” *Journal of Biometrics & Biostatistics* **8**(2), 1000338.
- **标识/链接：** DOI [10.4172/2155-6180.1000338](https://doi.org/10.4172/2155-6180.1000338)。
- **已核对内容：** 在 “Clopper-Pearson ‘exact’ (C-P) method” 一节明确写出，单侧 \(100(1-\alpha)\%\) 上限解
  \[
  \sum_{k=0}^{x}\frac{n!}{k!(n-k)!}\pi_U^k(1-\pi_U)^{n-k}=\alpha,
  \]
  当 \(x=0\) 时为 \(\pi_U=1-\alpha^{1/n}\)；并给出 mid-\(p\) 调整后的不同公式 \(1-(2\alpha)^{1/n}\)，强调两者不可混用。
- **可支持：** 单侧零命中的精确公式及“精确法”与 mid-\(p\) 方法的区别；与前述来源独立一致。
- **局限：** 属后来的应用/比较论文，不是方法原始出处；该刊为开放获取期刊，宜作为佐证而非唯一权威依据。未逐页直接打开全文。

---

## 3. 对 UQ-SAMPLE-02-r1 各抽样设计的适用边界

以下“可直接适用”均以“预算 \(N\) 固定、观测前固定事件、iid 抽样、一次完整取样、无中途停止”为前提。

| 记录设计 | 目标/数据生成 | 二项单侧精确上限能否直接迁移 | 依据与限制 |
|---|---|---|---|
| I-A / I-B | 条件概率 \(p_A\) 或 \(p_B\)；各条件内 \(N\) 个 iid 完整输入，命中指示为 0/1 | **可以**。每条件各单独形成 \(X\sim\mathrm{Bin}(N,p)\) 的独立副本时需要分别使用各自的数据，不可把两组计数拼成一个二项样本。 | 直接满足 \(I_i\) iid Bernoulli 的模型。 |
| M | 行先按固定 \(w\) 抽组再抽输入；\(N\) 行 iid；目标为总体概率（边际事件概率） | **可对边际概率使用，但有条件。** 若组标签与输入在行间独立、\(w\) 固定、每行事件概率为 \(w p_A+(1-w)p_B\)，则各行的命中指示仍 iid Bernoulli(边际概率)，其总和服从 \(\mathrm{Bin}(N,p)\)。它**不直接给出** \(p_A\)、\(p_B\) 各自的上限，也不是对情景包络的保证。 | 由模型独立同分布与全概率公式直接推出；文献本身只给出二项模型，不包含本记录的具体混合抽样。若 \(w\) 估计/随行变化或行间相关，则不可直接套用。 |
| S-A + S-B | 固定 \(k=N/2\) 行的两组分层样本，组间独立，目标为加权总体概率 | **一般不可以直接套到合并计数。** 合并计数是两个独立二项变量之和，成功概率一般不同，不服从单一参数的 \(\mathrm{Bin}(2k,p)\)。即使 \(w=1/2\)，合并比例对应等权平均，抽样分布与二项不同；若 \(w\ne 1/2\)，合并比例甚至不直接对应目标总体概率。仅当 \(p_A=p_B=p\) 且权重匹配时才有特例性二项简化。 | 这是对二项模型的超出；需用分层/独立两组的专门方法，不能在无说明时调用本文的单侧二项公式。 |
| C-A + C-B | 每对共用同一输入，组内命中指示可相关；组间对独立 | **不可以直接套用。** 每对的和 \(J_A+J_B\) 的分布由联合分布决定，\(k\) 对之和一般不是二项分布；即使边际概率已知，组内依赖也会改变计数分布。故零命中/上限公式的直接迁移没有依据。 | 需保留对内联合分布或采用对依赖稳健的界限；本任务不要求在此推导分层最优设计。 |

**连续输入目标：** 若目标是某个固定输入事件的概率 \(p_J=P(J=1)\)，而 \(N\) 次完整输入独立且每次导出同一个 0/1 指示，则 \(X=\sum J_i\sim\mathrm{Bin}(N,p_J)\)，上述二项上限可用于 \(p_J\)。这不能自动扩展到连续输出分布的均值、分位数、密度、空间场或两个概率之差 \(p_B-p_A\)。

---

## 4. 可支持与不能支持的断言清单

### 可支持

1. 在固定 \(n\) 的 iid Bernoulli 模型下，以 \(X\le x\) 的单侧精确检验反演得到的上限 \(U_{1-\alpha}(x,n)\) 满足式 (1) 的尾和方程，且覆盖概率至少 \(1-\alpha\)，下确界为 \(1-\alpha\)。
2. \(X=0\) 时单侧 \(95\%\) 精确上限是 \(1-0.05^{1/n}\)，不是 \(1-0.025^{1/n}\)，也不是 \(0\)。
3. “精确”指使用精确二项分布而非大样本正态近似；离散性可使实际覆盖高于名义水平。mid-\(p\) 法会给出不同的零命中上限，不应混称为 Clopper–Pearson 精确上限。
4. 单侧与等尾双侧的尾概率分配不同：单侧 95% 用 0.05；等尾双侧 95% 用 0.025/0.025。零命中的单侧 95% 上界与等尾双侧 90% 上界相同。
5. 在预先固定预算、固定事件且完整抽样的前提下，覆盖解释是“重复执行该抽样与计算程序时，长期至少 \(1-\alpha\) 的区间/上界包含真实参数”。

### 不能支持或不得直接迁移

1. **不能**把“观察到零命中后的置信度”解释为条件概率 \(P(p\le U\mid X=0)=0.95\)，也不能据此构造无先验的后验分布。
2. **不能**把双侧 95% Clopper–Pearson 的结果当作单侧 95% 证据；也不能把单侧 95% 上界当作同时覆盖上下两侧的 95% 区间。
3. **不能**在可选停止、序贯监测、看到数据后再定 \(n\)、或非固定事件规则下直接沿用固定样本二项尾概率和覆盖保证。
4. **不能**因零命中就断言 \(p=0\) 或无风险；有限样本只给出非零上限。
5. **不能**把上述精确上限自动用于 S 合并计数或 C 配对计数；也不能把边际总体概率的保证转成对 \(p_A,p_B\)、差值 \(p_B-p_A\)、两事件同时覆盖、未来观测或连续响应分位数的保证。
6. **不能**用大样本 “\(3/n\)” 替代精确式 \(1-\alpha^{1/n}\)，尤其在小样本或需要严格覆盖时；该近似只是 \(\alpha=0.05\) 且 \(n\) 较大时的口诀。
7. **不能**把本备忘的二项结论当作分层样本量最优化、物理模型有效性或软件实现正确性的证据。

---

## 5. 检索与抓取审计、未核对缺口

- 搜索次数：3 次以内的上限内实际使用 **2** 次，均为公开方法/公式检索，无项目私有内容。
- 定向抓取尝试共 **4** 次：
  1. Clopper–Pearson 扫描 PDF：HTTP 403；
  2. Oxford Academic 文章页：HTTP 403；
  3. Scholz PDF：文件类型不支持解析；
  4. NIST Dataplot “EXACT BINOMIAL” HTML：仅返回页脚，正文未取回（故未作为证据引用）。
- 未直接打开：Clopper–Pearson 原版扫描页、NIST TN 2119 PDF、Scholz PDF、Iwasaki–Hidaka PDF。上述卷期、页码、章节与公式来自公开检索结果中的摘要/扫描文本摘录；已在各条目标明验证限制。
- 引用元数据可由检索结果直接看到的 DOI：Clopper–Pearson `10.1093/biomet/26.4.404`（另 JSTOR `10.2307/2331986`）、NIST TN 2119 `10.6028/NIST.TN.2119`、McCracken–Looney `10.4172/2155-6180.1000338`。Iwasaki–Hidaka 未取得 DOI，故仅给 J-STAGE 链接。
- 结论支持程度：固定 iid 二项的单侧精确上限与零命中公式已由原始论文构造、权威机构技术说明和独立数学说明相互一致地支持；原版 PDF 的逐页目视核对仍是文献归档前的可选质量缺口，不影响公式本身在公开来源中的一致性。
