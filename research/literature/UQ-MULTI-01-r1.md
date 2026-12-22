# UQ-MULTI-01-r1 文献证据备忘录

**任务**：仅核查通用数学/统计方法原始文献，区分（1）对事件指示变量做方差敏感性（目标/阈值敏感性）与（2）分位数导向敏感性，并核实依赖输入下条件方差 Shapley 效应的原始出处。  
**日期**：2026-12-16  
**范围**：仅公共数学关键词与公开文献；未提交私有项目材料，未写代码，未运行 shell，未审批。  
**证据前置检查**：工作区现有 `UQ-PI-01-r1.md`、`UQ-ATTR-01-r1.md` 与本问题无关；路线图仅提示“相关输入需明确联合分布与分配规则”，未提供可复用的原始文献证据。  
**检索预算**：3 次 Web 检索、4 次定向抓取，已用满后停止。

---

## 0. 结论摘要

1. **事件指示变量方差敏感性**是把输出变换为 \(Z=\mathbf 1_C(Y)\) 后，对伯努利方差 \(p_C(1-p_C)\) 做方差分解/归因。若 \(C=\{Y\ge c\}\)，它衡量各输入对**固定阈值事件发生概率** \(P(Y\ge c)\) 的影响；改变 \(c\) 可得到一族阈值曲线，但每个点仍是事件概率的敏感性，而不是分位数位置本身的敏感性。
2. **分位数导向敏感性分析（QOSA）**以分位数对比函数（pinball loss）\(\psi_\alpha(y,\theta)=(y-\theta)(\alpha-\mathbf 1_{\{y\le\theta\}})\) 为基础，比较总体最优分位数损失与条件最优分位数损失的期望。它目标的是 \(\alpha\)-分位数的对比损失，不是固定阈值事件的伯努利方差。即使把事件阈值设为总体分位数 \(q_\alpha(Y)\)，两条定义的条件化方式、被积函数和归一化分母仍不同；现有原始定义不支持二者相等或排序总是相同。
3. **依赖输入下条件方差 Shapley 效应**的直接原始出处应归于 **Song, Nelson & Staum (2016)**：他们分析 Owen (2014) 的方差型 Shapley 测度在输入相关时的性质，定义/使用条件方差成本函数，并证明两种等价成本函数及总方差求和性质在相关输入下仍成立。Owen (2014) 是独立输入情形的先行来源，而不是“依赖输入推广”的完整原始出处。
4. 以上只支持通用统计定义、条件与边界；**不支持**直接移用于核燃料性能模型、特定工况、特定阈值或声称输入排序具有因果含义。QOSE（分位数导向 Shapley）与条件方差 Shapley 是不同成本函数，不能互换。

---

## 1. 证据等级与来源清单

### A. 已直接抓取正文核对

#### S1. Maume-Deschamps & Niang, *Estimation of quantile oriented sensitivity indices*

- **书目**：Véronique Maume-Deschamps, Ibrahima Niang. arXiv:1702.00925v1 [math.ST], 2017-02-03。
- **规范链接**：https://arxiv.org/abs/1702.00925 ；本次抓取全文 HTML：https://arxiv.org/html/1702.00925v1
- **期刊版提示**：检索索引给出 DOI `10.1016/j.spl.2017.10.019`，题名相同；本次未抓取期刊页核实卷页/版本差异。
- **已核实位置**：§1 式 (1.1)–(1.2)；§2 定义、表 1、式 (2.2)–(2.3) 及其后 Remark；§3 Proposition 3.1、式 (3.2)；§4.1 Propositions 4.1–4.2、式 (4.3)–(4.6)；参考文献 [7]。
- **模型/响应**：\(Y=f(X_1,\ldots,X_k)\)，标量实值响应；QOSA 指数针对固定 \(\alpha\in(0,1)\)。
- **已核条件**：§2 明确假设输入 \(X_i\) **独立**；输出 \(Y\) 连续；存在唯一最小化 \(\mathbb E[\psi(Y,\theta)]\) 的 \(\theta\)。命题 3.1 假设 \(\mathbb E|Y|<\infty\)；渐近正态性 Proposition 4.2 另假设 \(Y\) 平方可积。指数定义式 (2.3) 为
  \[
  S_{X_i}^{\alpha}
  =\frac{\min_\theta \mathbb E[\psi_\alpha(Y,\theta)]
  -\mathbb E\!\left[\min_\theta\mathbb E(\psi_\alpha(Y,\theta)\mid X_i)\right]}
  {\min_\theta \mathbb E[\psi_\alpha(Y,\theta)]},
  \quad
  \psi_\alpha(y,\theta)=(y-\theta)(\alpha-\mathbf 1_{y\le\theta}).
  \]
  其 Remark 说明：若 \(Y\) 与 \(X_i\) 独立则指数为 0，若 \(Y\) 为 \(X_i\)-可测则指数为 1。
- **原文给出的等价解释**：Proposition 3.1 在 \(\mathbb E|Y|<\infty\) 下给出
  \[
  S_{X_i}^{\alpha}
  =1-\frac{\mathbb E\!\left(Y\mid Y>F_{Y\mid X_i}^{-1}(\alpha)\right)-\mathbb E(Y)}
  {\mathrm{CTE}_\alpha(Y)-\mathbb E(Y)}.
  \]
  这里阈值 \(F_{Y\mid X_i}^{-1}(\alpha)\) 随 \(X_i\) 变化，且分子含条件尾均值，不只是事件概率。
- **能支持的主张**：QOSA 的原始/早期正式定义与估计；它是以分位数对比函数定义的“目标导向”敏感性，不是对固定事件指示变量做方差分解；在所述独立输入与矩条件下有一致性和渐近正态估计结果。
- **局限/不能推论**：原始设定明确要求独立输入；不能把该文条件直接推广到依赖输入；未给出事件指示方差 Sobol 与 QOSA 的一般等价定理；其渐近结果依赖核条件分位数估计与平滑带宽，非有限样本保证。

#### S2. Elie-Dit-Cosaque & Maume-Deschamps, *On quantile oriented sensitivity analysis*

- **书目**：Kevin Elie-Dit-Cosaque, Véronique Maume-Deschamps. arXiv:2102.05895v1 [stat.ME], 2021-02-11。
- **规范链接**：https://arxiv.org/abs/2102.05895 ；本次抓取全文 HTML：https://arxiv.org/html/2102.05895v1 （输出显示至 §4.2；§5 正文未在本次可见输出中逐字核对）。
- **后续期刊版检索提示**：检索索引出现题名 *Goal-Oriented Shapley Effects with Special Attention to the Quantile-Oriented Case*，DOI `10.1137/21M1395247`，2022-09-16；摘要与本研究一致。因未抓取期刊页，本备忘录对该映射只作检索元数据记录，不把 arXiv 编号冒充期刊版已核编号。
- **已核实位置**：§2.1 Sobol 指数、§2.2 Shapley 效应；§3.1 式 (6) 及其后释义；§3.2 Lemma 1、Proposition 2、Proposition 3；§3.3 式 (11)、总 QOSA 指数及 Propositions 4–5；§4.1 乘积指数反例；§4.2 相关高斯线性模型。
- **模型/响应**：\(Y=\eta(\mathbf X)\)，标量响应；固定分位水平 \(\alpha\)。
- **已核定义**：§3.1 式 (6) 给出与 S1 相同的首阶 QOSA 定义，并明确说明：把 \(\psi_\alpha\) 换成 \((y-\theta)^2\) 才得到首阶 Sobol 指数；QOSA 比较的是“输出围绕其分位数的离散度”与“条件围绕条件分位数的离散度”。式 (6) 后还将其改写为左尾截断一阶矩
  \[
  S_i^\alpha
  =\frac{\mathbb E[Y\mathbf 1_{\{Y\le q^\alpha(Y\mid X_i)\}}]
  -\mathbb E[Y\mathbf 1_{\{Y\le q^\alpha(Y)\}}]}
  {\alpha\mathbb E[Y]-\mathbb E[Y\mathbf 1_{\{Y\le q^\alpha(Y)\}}]} ,
  \]
  进一步表明它不是指示变量方差之比。
- **已核限制**：§3.2 Proposition 2 给出平移不变、正缩放不变以及负缩放时 \(\alpha\mapsto1-\alpha\)。§3.3 指出高阶 QOSA 虽有“类似方差分解”的求和式，但并非唯一方差 ANOVA 分解；§4.1 的乘积指数模型显示，即使输入独立，首阶 QOSA 之和在尾部也可超过 1，总 QOSA 可低于首阶 QOSA，取决于 \(\alpha\) 与加性结构。故不能把经典 Sobol 的 \(S_i\le S_{T,i}\le1\)、非负高阶项或首阶和不超过 1 等规则无条件转到 QOSA。
- **依赖输入**：§3.1 后文与 §5 预告指出经典 QOSA 在输入依赖时出现解释问题，并提出基于 Shapley 值的 QOSE；本次未逐字核对 §5 的成本函数/定理。检索索引摘要仅支持“提出 QOSE 并研究其性质”，不能据此补写未核公式。
- **能支持的主张**：QOSA 与方差型 Sobol/事件指示变量方差敏感性的形式区别；QOSA 的性质及在非加性/尾部情形下不能套用 Sobol 分解规则；QOSA 与 Shapley 关系的研究存在但需单列。
- **局限/不能推论**：不能把 QOSE 与条件方差 Shapley 混同；不能把独立输入下 QOSA 性质无条件迁移到依赖输入；§5 的精确 QOSE 定义、归一化及对依赖输入的保证本次未核。

### B. 仅书目元数据或摘要/索引片段核对（未直接抓取正文）

#### S3. Fort, Klein & Rachdi (2016) — QOSA 构造的优先来源

- **书目**（据 S1 参考文献 [7] 与 S2 §1、§3.1 的一致引用）：Jean-Claude Fort, Thierry Klein, Nabil Rachdi. “New sensitivity analysis subordinated to a contrast.” *Communications in Statistics—Theory and Methods*, 45(15):4349–4364, 2016。
- **证据状态**：未直接取得原文；未核实 DOI。S1 与 S2 两份正文均把对比函数/分位数目标导向指数的提出归于该文，S2 明确称首阶 QOSA 指数“defined firstly in Fort et al. (2016)”。
- **可支持**：QOSA 的优先权归属与“基于 contrast function 的 goal-oriented sensitivity analysis”来源定位。
- **不可推论**：本次未核其原始假设、估计方法或是否允许依赖输入；具体公式应以 S1/S2 所载定义及其后续文献为直接证据，而非声称已读 Fort 等原文。

#### S4. Song, Nelson & Staum (2016) — 依赖输入条件方差 Shapley 效应的直接原始出处

- **书目**：Eunhye Song, Barry L. Nelson, Jeremy Staum. “Shapley Effects for Global Sensitivity Analysis: Theory and Computation.” *SIAM/ASA Journal on Uncertainty Quantification*, 4(1):1060–1083, 2016。DOI `10.1137/15M1048070`。规范链接：https://doi.org/10.1137/15M1048070
- **证据状态**：检索索引返回作者稿与 SIAM 页面的正文/摘要片段；未直接抓取 PDF/页面。期刊卷页与 DOI 在搜索结果的作者稿页眉与书目记录中一致显示。以下定位为片段中可见的节/式号，非按期刊页码逐页核对。
- **模型/响应**：\(Y=\eta(X_1,\ldots,X_d)\)，联合分布 \(G_D\) 可含输入概率依赖；标量输出，要求有限输出方差。
- **已核实的定义片段（§3.1）**：
  - Shapley 公式：式 (4)，对 \(\mathcal J\subseteq D\setminus\{i\}\) 按
    \[
    \frac{(d-|\mathcal J|-1)!|\mathcal J|!}{d!}
    \]
    加权增量。
  - Owen 的条件方差解释成本函数：式 (6)
    \[
    \tilde c(\mathcal J)=\operatorname{Var}\!\left(\mathbb E[Y\mid X_{\mathcal J}]\right)
    =\operatorname{Var}(Y)-\mathbb E\!\left[\operatorname{Var}(Y\mid X_{\mathcal J})\right].
    \]
  - 等价剩余方差成本：式 (7)
    \[
    c(\mathcal J)=\mathbb E\!\left[\operatorname{Var}(Y\mid X_{-\mathcal J})\right].
    \]
  - **Theorem 1**：用 \(\tilde c\) 与 \(c\) 定义的 Shapley 值等价；作者据此定义 Shapley effect。
- **已核实的依赖输入结论（§3.2）**：
  - 式 (10)：\(\sum_{i=1}^d \mathrm{Sh}_i=\operatorname{Var}(Y)\)，即使输入存在时间/概率依赖或输出结构交互也成立。
  - Theorem 2 及其说明：正相关输入下可出现 \(\sum_i V_i>\operatorname{Var}(Y)\)、\(\sum_i T_i<\operatorname{Var}(Y)\)；首阶效应与总效应甚至给出不同排序，因为相关贡献被重复或遗漏。
  - §4.2 明确指出相关输入的条件抽样必须按正确条件分布进行（可用 copula/NORTA 示例）；§4.1 给出需要嵌套条件方差估计的 Monte Carlo 算法。
- **能支持的主张**：依赖输入下“条件方差解释/剩余方差”Shapley 效应的直接原始方法来源；Shapley 效应在所有子集上平均边际方差贡献并求和到总方差；它不需要把相关输入强行当作独立 Sobol 因子。
- **假设/局限**：需明确联合输入分布以便定义和抽样条件分布；需有限二阶矩；条件方差成本通常需要嵌套模拟/条件抽样，计算成本高；Shapley 值是所选成本函数下的分配规则，不是因果贡献，也不能消除对联合分布假设的依赖。论文未给出对所有依赖分布的有限样本误差保证。
- **优先权说明**：S2 §2.2 与 S4 摘要/正文明确把 \(\tilde c(\mathcal J)=\operatorname{Var}(\mathbb E[Y|X_{\mathcal J}])\) 的 Shapley 思想归于 Owen (2014)；S4 的贡献是分析依赖输入、称其为 Shapley effect、证明等价成本并给出估算。因此“依赖输入下条件方差 Shapley 效应”应引 S4（必要时并列 Owen 2014 作为先行概念），不能只引 Owen 2014。

#### S5. 目标/条件敏感性与事件指示变量方差（期刊论文检索片段）

- **检索索引论文**：*Statistical developments for target and conditional sensitivity analysis: Application on safety studies for nuclear reactor*；ScienceDirect PII `S0951832021002465`，2021。链接：https://www.sciencedirect.com/science/article/abs/pii/S0951832021002465 （未抓取正文；以下仅来自搜索索引返回的正文片段。）
- **平行预印本（仅元数据与摘要）**：Hugo Raguet, Amandine Marrel. *Target and Conditional Sensitivity Analysis with Emphasis on Dependence Measures*. arXiv:1801.10047v2 [stat.ME], 2018-03-30。规范链接：https://arxiv.org/abs/1801.10047 。本次 arXiv HTML URL 返回 404，未读其正文；API 摘要说明其系统化“critical domain”敏感性、非参数依赖测度及不依赖输入独立性的相关比计算。预印本与上述期刊论文是否逐字同版未核。
- **片段中可见的定义/主张**：
  - 对事件 \(C\) 定义指示函数 \(\mathbf 1_C(Y)\)，首阶指标事件 Sobol 指标为
    \[
    S_1(X_i,\mathbf 1_C(Y))
    =\frac{\operatorname{Var}\!\left(\mathbb E[\mathbf 1_C(Y)\mid X_i]\right)}
    {\operatorname{Var}\!\left(\mathbf 1_C(Y)\right)}. \tag{2}
    \]
  - 将目标敏感性分析（TSA）定义为“输入对事件 \(\{Y\in C\}\) 发生的影响”，对一般权重 \(w(Y)\) 的首阶目标 Sobol 指标为
    \[
    T\!-\!S_{1,w}(X_i,Y)
    =\frac{\operatorname{Var}\!\left(\mathbb E[w(Y)\mid X_i]\right)}
    {\operatorname{Var}(w(Y))}. \tag{7}
    \]
  - 条件敏感性分析（CSA）是在条件分布 \(P^w\) 下分析“已知处于临界域时输出本身如何受输入影响”；原文指出条件化会破坏输入独立性，直接套用 pick-freeze 有问题，并提出加权变换 \(Y_w=w(Y)Y+(1-w(Y))y_0\) 的替代。
  - 片段指出：当临界事件稀少时，硬阈值指示会丢失接近边界样本的幅值信息；首阶指标常接近 0、总指标接近 1 可能来自联合失效机制，解释与估计均困难；可改用平滑权重，但那是不同的目标响应。
- **另有片段佐证**：*Variance-based reliability sensitivity analysis and the FORM α-factors*（TUM 公开 PDF，检索片段）给出 \(Z=\mathbf 1(g(X)\le0)\sim\mathrm{Bernoulli}(p_F)\)、\(\operatorname{Var}(Z)=p_F(1-p_F)\)，以及首阶/总可靠性 Sobol 指数。作者列表与正式出版信息未核。
- **能支持的主张**：事件指示变量方差敏感性是目标/临界域敏感性的一种，将响应变为二值 \(w=\mathbf 1_C\)；其方差分母为 \(p_C(1-p_C)\)；阈值/临界域固定后衡量的是事件概率的条件变异性；罕见事件与硬阈值有解释和估计限制。
- **不能推论**：不能把“临界域取在 \(q_\alpha(Y)\)”解释为 QOSA 的 \(\alpha\)-分位数敏感性；不能把硬阈值事件概率敏感性当作输出在临界域内幅值或严重程度的敏感性（S5 片段明确两者可大不相同）。

#### S6. Owen (2014) 与 Owen & Prieur (2017) — 先行/并列来源（仅索引）

- S2 §2.2 与 S4 正文均将条件方差 Shapley 构造归于 **Owen (2014)**，但本次未取得其独立书目页，未核实 DOI/卷页，故仅作为优先权线索，不作为完整书目依据。
- 检索索引另见 *On Shapley Value for Measuring Importance of Dependent Inputs*, DOI `10.1137/16M1097717`（2017；作者列表在本次片段中未核）。其摘要片段称 Shapley 值使用条件方差，并讨论相关/高斯输入。该文可作为后续并列理论来源，但依赖输入条件方差 Shapley 的直接完整证据仍以 S4 为主。

---

## 2. 两类敏感性的精确区别

### 2.1 事件指示变量方差敏感性（目标/阈值敏感性）

令临界域为 \(C\subseteq\mathbb R\)，例如 \(C=[c,\infty)\)，并令
\[
Z=\mathbf 1_C(Y),\qquad p_C=P(Y\in C).
\]
则
\[
\mathbb E[Z]=p_C,\qquad \operatorname{Var}(Z)=p_C(1-p_C).
\]
在输入独立且方差非零时，标准 Sobol 首阶与总指标为
\[
S_i^Z=\frac{\operatorname{Var}\!\left(P(Y\in C\mid X_i)\right)}{p_C(1-p_C)},\qquad
S_{T,i}^Z=1-\frac{\operatorname{Var}\!\left(P(Y\in C\mid X_{-i})\right)}{p_C(1-p_C)}.
\]
这里 \(P(Y\in C\mid X_i)\) 是条件事件概率，因此它确实是“输入如何影响事件发生概率”的方差归因。对相关输入，标准功能 ANOVA/Sobol 的唯一正交分解及加总解释失效（S2 §2.1；S4 §3.2），需要先按联合分布分组或使用联合分布导向的 Shapley 分配；不能直接沿用上述独立 Sobol 解释。

**关键点**：
- 若扫描阈值 \(c\)，每个 \(c\) 都定义一个新的二值响应 \(Z_c=\mathbf 1_{\{Y\ge c\}}\) 及其伯努利方差。给出的是“事件概率对 \(c\) 的敏感性曲线族”，不是对分位数函数本身求导。
- 当 \(p_C\to0\) 或 \(1\) 时，分母 \(p_C(1-p_C)\to0\)，归一化指标对稀有/几乎必然事件不稳定；事件越稀有，条件概率估计也越困难。首阶小、总阶接近 1 可能反映多输入联合机制。
- 二值化丢弃阈值两侧的距离/严重程度信息；靠近阈值与远离阈值的样本都记为同一类。平滑权重可缓解，但改变响应定义与估计目标。

### 2.2 分位数导向敏感性（QOSA）

对固定 \(\alpha\in(0,1)\)，对比函数为
\[
\psi_\alpha(y,\theta)=(y-\theta)(\alpha-\mathbf 1_{\{y\le\theta\}}),
\]
其最小化量为 \(\alpha\)-分位数 \(q^\alpha(Y)\)。首阶 QOSA 指数为
\[
S_i^\alpha=
\frac{\min_\theta\mathbb E[\psi_\alpha(Y,\theta)]
-\mathbb E[\min_\theta\mathbb E(\psi_\alpha(Y,\theta)\mid X_i)]}
{\min_\theta\mathbb E[\psi_\alpha(Y,\theta)]}.
\]
等价地，它比较总体分位数损失与使用 $X_i$ 后条件分位数损失的平均改善；其目标量是“分位数对比损失”的减少，而不是伯努利超阈概率的方差。
S1 Proposition 3.1 进一步表明，在有限一阶矩下可写为条件尾均值与无条件 CTE 的归一化差：
\[
S_i^\alpha
=1-\frac{\mathbb E\!\left(Y\mid Y>F^{-1}_{Y\mid X_i}(\alpha)\right)-\mathbb E(Y)}
{\mathrm{CTE}_\alpha(Y)-\mathbb E(Y)}.
\]
这里 \(F^{-1}_{Y\mid X_i}(\alpha)\) 是随 \(X_i\) 变化的随机条件分位数阈值，确保每个条件切片有相同的尾部概率水平；而事件指示 Sobol 使用固定 \(C\) 下的条件事件概率。两者条件化对象不同。

**关键点**：
- QOSA 固定的是分位水平 \(\alpha\)，不是固定一个输出阈值 \(c\)；它随条件分布移动阈值并计算非对称分位数损失/尾均值差。
- 即使在事件指示分析中取 \(c=q^\alpha(Y)\)，事件的全概率为 \(1-\alpha\)（或 \(\alpha\)），也只意味着分母固定，并不把事件的方差 Sobol 指数变成 QOSA。前者由 \(P(Y\ge c\mid X_i)\) 的方差驱动，后者由条件分位数损失及 \(Y\) 的截断矩驱动。
- QOSA 的加性和总效应规则不同于 Sobol：首阶和可超过 1，总 QOSA 可低于首阶，高阶项可为负；这些在 S2 §3.3、§4.1 已有说明/反例。不能把方差分解的“份额相加为 1、非负交互、总效应不低于首阶”等性质直接迁移。
- S2 §5 的 QOSE 是对分位数目标损失使用 Shapley 分配的另一构造；它不是把条件方差作为成本函数的 Shapley effect。

### 2.3 对照表

| 维度 | 事件指示方差敏感性（目标/阈值） | 分位数导向敏感性 QOSA |
|---|---|---|
| 变换/响应 | \(Z=\mathbf 1_C(Y)\)，二值事件 | 原连续/实值 \(Y\)，对 pinball 损失取最小化 |
| 目标量 | 事件概率 \(P(Y\in C)\) 的条件变异性 | \(\alpha\)-分位数的对比损失/条件尾均值差 |
| 阈值 | 固定临界域 \(C\)（如 \(Y\ge c\)）；可扫描 \(c\) | 固定 \(\alpha\)；条件阈值 \(q^\alpha(Y\mid X_i)\) 随输入变化 |
| 分母 | \(p_C(1-p_C)\) | \(\min_\theta E[\psi_\alpha(Y,\theta)]\)（一阶矩尺度） |
| 权重/幅值 | 阈值外全部输出同等编码，丢弃幅值 | 按 \(Y-\theta\) 的非对称分位数损失加权 |
| 加总规则 | 输入独立时为 ANOVA/Sobol 方差和；相关时需联合分布 Shapley 等 | 非唯一 ANOVA；高阶项可负、首阶和可 >1、总效应可低于首阶 |
| 主要适用限制 | 稀有事件/\(p\to0,1\) 不稳定；硬阈值信息损失 | 尾部水平、条件分位数估计、依赖输入下的解释问题 |
| 不可互推结论 | 不能证明分位数本身及条件尾均值排序 | 不能证明固定阈值事件概率敏感性 |

---

## 3. 依赖输入条件方差 Shapley 效应：来源、定义与边界

### 3.1 原始出处判定

- **直接来源**：Song, Nelson & Staum (2016), *Shapley Effects for Global Sensitivity Analysis: Theory and Computation*, SIAM/ASA JUQ 4(1):1060–1083, DOI `10.1137/15M1048070`（S4）。
- **先行概念**：Owen (2014) 将 \(\tilde c(\mathcal J)=\operatorname{Var}(\mathbb E[Y|X_{\mathcal J}])\) 的 Shapley 值引入方差型 GSA；Song 等称其依赖输入分析对象为 Shapley effect。Owen 的完整独立书目本次未核。
- **并列后续**：Owen & Prieur (2017) DOI `10.1137/16M1097717` 仅从索引见题名与摘要线索，未抓正文。
- **不能归因错误**：不能把“依赖输入下的完整定义、等价成本函数和总方差求和结论”只归于 Owen (2014)；也不能归给 QOSA/QOSE 文献。QOSE 是分位数目标下的另一 Shapley 构造（S2 §5，正文细节本次未核）。

### 3.2 定义与已核结论

对任意非空子集 \(\mathcal J\subseteq D=\{1,\ldots,d\}\)，Song 等使用：
\[
\tilde c(\mathcal J)=\operatorname{Var}\!\left(\mathbb E[Y\mid X_{\mathcal J}]\right),
\qquad
c(\mathcal J)=\mathbb E\!\left[\operatorname{Var}\!\left(Y\mid X_{-\mathcal J}\right)\right],
\]
且 \(\tilde c(\varnothing)=c(\varnothing)=0\)、\(\tilde c(D)=c(D)=\operatorname{Var}(Y)\)（有限方差下）。按 Shapley 公式
\[
\mathrm{Sh}_i
=\sum_{\mathcal J\subseteq D\setminus\{i\}}
\frac{(d-|\mathcal J|-1)!|\mathcal J|!}{d!}
\bigl(\tilde c(\mathcal J\cup\{i\})-\tilde c(\mathcal J)\bigr)
\]
定义，Theorem 1 说明换成 \(c\) 后各分量不变，Theorem/式 (10) 给出
\[
\sum_{i=1}^d \mathrm{Sh}_i=\operatorname{Var}(Y)
\]
即使输入相关也成立。该构造是对相关/交互造成的共享方差作对称平均分配；不要求输入独立，但**要求指定联合分布 \(G_D\)**，因为条件期望与条件方差由该联合分布决定。

### 3.3 假设、局限与不可推论

- **矩条件与退化**：需 \(\operatorname{Var}(Y)<\infty\)；若 \(\operatorname{Var}(Y)=0\)，归一化 Shapley 份额无定义（由定义直接可见；Song 片段未单独讨论此退化情形）。
- **依赖结构影响结果**：Shapley 值消除了独立 Sobol 在相关输入下的加总矛盾，但并不“消除”输入相关性。结果依赖联合分布、条件抽样规则和分组；改变 copula/相关结构会改变条件期望与条件方差。
- **分配规则非因果**：Shapley 效应是特定合作博弈成本函数的公平分配，不能解释为改变输入或物理干预的因果效应，也不能替代验证实验。
- **计算与估计**：需对 \(2^d\) 个子集或置换平均，且条件方差通常需嵌套蒙特卡洛/条件抽样；依赖输入时条件抽样必须来自正确的条件分布（S4 §4.1–4.2）。有限样本误差、条件模型误设与计算预算都会影响排序。
- **可把事件指示变量代入**：数学上可将任意有限方差响应（包括有界 \(Z=\mathbf 1_C(Y)\)）代入同一条件方差成本函数，得到事件概率的对数联合分布 Shapley 分配，其分量和为 \(p_C(1-p_C)\)。这是 Song 框架对一般标量 \(Y\) 的直接应用推论；本次未找到专门证明其与 QOSA 排序等价的来源，不能进一步推断两者关系。
- **与分位数目标 Shapley 的区别**：QOSE 使用分位数对比损失/目标导向成本，而条件方差 Shapley 使用 \(L^2\) 方差解释。二者的效率归集对象不同：前者对应分位数对比损失的总可解释减少，后者对应 \(\operatorname{Var}(Y)\)（或 \(\operatorname{Var}(Z)\)）。不能把一个的求和规则、非负性或排序自动迁移给另一个。

---

## 4. 可支持主张与不支持转移清单

| 主张 | 证据状态/边界 |
|---|---|
| \(Z=\mathbf 1_C(Y)\) 的方差为 \(p_C(1-p_C)\)，首阶事件 Sobol 指标为 \(\operatorname{Var}(P(C\mid X_i))/(p_C(1-p_C))\) | 支持；由指示变量定义直接得出，并与 S5 片段式 (2) 一致 |
| 扫描阈值 \(c\) 得到的是不同固定事件概率的敏感性曲线，不是分位数函数本身的敏感性 | 支持；由定义与分析目标区分可得 |
| QOSA 以 pinball 分位数对比函数定义，目标的是分位数损失/条件尾均值，不是固定事件的伯努利方差 | 支持；S1 §2–§3、S2 §3.1 已逐字核对 |
| QOSA 与事件指示 Sobol 在 \(c=q^\alpha(Y)\) 时会相等或排序必然相同 | 不支持；两者条件化对象、权函数和归一化分母不同，未找到一般等价定理 |
| QOSA 首阶和总效应满足经典 Sobol 的加总/单调排序规则 | 不支持；S2 §3.3、§4.1 指出非唯一分解、首阶和可 >1、总效应可低于首阶 |
| 依赖输入下条件方差 Shapley effect 的原始推广来源为 Song et al. (2016)，并具有总方差求和性质 | 支持；S4 §3.1–3.2（检索片段）与 S2 二次引用一致 |
| 条件方差 Shapley 效应不依赖联合分布、可直接由边缘分布+Sobol 替代 | 不支持；条件期望/抽样和成本函数均依赖联合分布 |
| QOSE 与条件方差 Shapley 是同一指标 | 不支持；成本函数不同：分位数对比损失 vs 条件方差；QOSE 精确公式本次未核 |
| 事件指示敏感性可反映超过阈值的严重程度 | 不支持；硬阈值只记录是否进入临界域，丢失距离/幅值；平滑权重是不同目标 |
| 稀有事件下归一化事件 Sobol 指数稳定且总指标容易可靠估计 | 不支持；分母小、首阶低/总阶高与高交互、稀有事件抽样和条件概率估计困难 |
| Song 等的结论直接证明某具体核燃料模型、工况或代码版本下的输入排序 | 不支持；这只是通用标量响应统计定义，具体模型需要单独联合分布、响应与数值验证 |

---

## 5. 未核实事项与缺口

1. **Fort, Klein & Rachdi (2016) 原文未读、DOI 未核**：书目由 S1 参考文献与 S2 正文交叉确定；其具体假设（尤其是否允许依赖输入）未直接核对。
2. **Song et al. (2016) 为搜索索引正文片段，未直接抓取全文页面**：式 (4)、(6)、(7)、定理 1、式 (10)、定理 2 与算法段落在索引片段中可见且与 S2 的复述一致；但未按期刊 PDF 页码逐行核对，也未核对全部证明和数值例子。
3. **期刊版页码/卷期**：S1 的 SPL DOI `10.1016/j.spl.2017.10.019` 仅索引元数据，卷页未核；S2 对应 SIAM DOI `10.1137/21M1395247` 的期刊题名与作者映射仅索引元数据；S5 的期刊论文 DOI/卷页未核，只核了 PII 与检索片段。
4. **arXiv:1801.10047v2 正文**：HTML 抓取返回 404；仅有 arXiv API 元数据/摘要。S5 的期刊论文与其预印本是否同版未核。
5. **S2 §5 QOSE 正文未核**：只知道其提出基于 Shapley 的目标导向指标并集中研究分位数情形；未核其成本函数、归一化、非负性、依赖输入性质和与条件方差 Shapley 的数学关系。故本备忘录仅把它作为“另一类 Shapley 构造”的证据，不作公式主张。
6. **Owen (2014) 与 Owen & Prieur (2017) 完整原文未核**：仅由 S2/S4 的引用和搜索索引记录先行/并列地位；未将未核书目细节写成确定结论。

---

## 6. 检索与抓取审计

- **Web 检索（3 次，均为公共数学关键词）**：
  1. `"quantile-oriented" sensitivity analysis global sensitivity analysis`
  2. `threshold exceedance indicator variance-based sensitivity analysis Sobol binary event`
  3. `Shapley effects dependent inputs conditional variance Song Nelson Staum DOI`
- **定向抓取（4 次）**：
  1. `https://export.arxiv.org/api/query?...Goal-Oriented...quantile oriented sensitivity...target and conditional sensitivity...` → 成功，返回 3 条 arXiv 元数据（2102.05895v1、1702.00925v1、1801.10047v2）。
  2. `https://arxiv.org/html/2102.05895v1` → 成功；核对至 §4.2；输出未包含 §5 全文。
  3. `https://arxiv.org/html/1801.10047v2` → HTTP 404；记录缺口，因预算耗尽未重试。
  4. `https://arxiv.org/html/1702.00925v1` → 成功；核对定义、假设、命题与估计结果。
- 未访问付费墙或绕过访问限制；所有片段均按公开页面/检索索引证据等级分别标注，未把未读全文的来源冒充为逐页核实。
