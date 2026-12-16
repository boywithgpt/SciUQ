# UQ-PI-01 r1 文献证据备忘录

**任务**：核查公开通用 split conformal 回归绝对残差预测区间的有限样本覆盖定理。  
**日期**：2026-12-15  
**范围**：仅文献核查；未写代码、未运行 shell 命令、未访问或提交任何私有项目内容。  
**核查结论**：建议来源成立。Lei 等（arXiv:1604.04173v2）在 §2.2、Algorithm 2 与 Theorem 2.2 中给出了 split conformal 对称绝对残差区间的有限样本**边际**覆盖下界，并在连续分布条件下给出上界。期刊版 DOI 元数据与预印本 DOI 状态已分别核查；但期刊版正文的定理编号/页码未直接核对。

---

## 1. 原始文献与 DOI 状态

### 1.1 预印本（本次定理正文核查所用版本）

- **作者**：Jing Lei, Max G'Sell, Alessandro Rinaldo, Ryan J. Tibshirani, Larry Wasserman
- **标题**：*Distribution-Free Predictive Inference For Regression*
- **版本**：arXiv:1604.04173v2 [stat.ME]，2017-03-08 修订；v1 为 2016-04-14
- **规范 URL**：https://arxiv.org/abs/1604.04173
- **本次正文 URL**：https://arxiv.org/html/1604.04173v2
- **预印本 DOI**：https://doi.org/10.48550/arXiv.1604.04173
  - 依据：arXiv 摘要页 "Cite as" 与 "arXiv-issued DOI via DataCite" 栏；核查时显示 `arXiv:1604.04173v2` 和该 DOI。
- **核查位置**：§2.2 "Split Conformal Prediction Sets"，Algorithm 2，Theorem 2.2（HTML 锚点 `#S2.SS2`、`#alg2`、`#S2.Thmtheorem2`）。原文称证明见 §A.1；本次仅核对定理陈述与条件，未逐行核对附录证明正文（抓取输出被截断且抓取额度已满）。

### 1.2 期刊版（书目元数据核查）

- **作者**：Jing Lei, Max G'Sell, Alessandro Rinaldo, Ryan J. Tibshirani, Larry Wasserman
- **标题**：*Distribution-Free Predictive Inference for Regression*
- **期刊**：*Journal of the American Statistical Association*
- **卷期页**：Vol. 113, No. 523, pp. 1094–1111
- **出版信息**：online 2018-06-08；print 2018-07-03
- **出版商**：Informa UK Limited (Taylor & Francis)
- **期刊版 DOI**：10.1080/01621459.2017.1307116
  - 规范 URL：https://doi.org/10.1080/01621459.2017.1307116
- **DOI 状态**：通过 Crossref API `https://api.crossref.org/works/10.1080/01621459.2017.1307116` 返回 `status: ok` 的期刊论文元数据，标题、作者、卷期页与上述书目一致，故期刊版 DOI 已登记且元数据匹配。未访问出版商落地页或 PDF，未核对版本记录中的定理编号和页码。
- **版本差异限制**：本次可直接核对的定理定位为 arXiv v2 的 Section 2.2 / Algorithm 2 / Theorem 2.2。期刊版可能保留相同编号，也可能因排版调整而变化；本备忘录不把 arXiv 编号冒充为期刊版已核实编号。

### 1.3 文中给出的来源定位

- §2.2 称 Algorithm 2 "is adapted from Lei et al. (2015)"，并称 split conformal 的类似思想在在线预测文献中称为 inductive conformal inference（引用 Papadopoulos et al., 2002；Vovk et al., 2005）。
- 这些早期文献的完整书目细节未在本次抓取中独立验证，故仅作为 Lei 等原文的历史定位陈述，不作为独立证据引用。

---

## 2. 定理的精确内容、条件与结论

以下按 arXiv:1604.04173v2 §2.2 的 Algorithm 2 与 Theorem 2.2 记录，符号做必要整理。

### 2.1 算法设置（Algorithm 2）

设有观测样本
\[
(X_i,Y_i),\quad i=1,\ldots,n,
\]
以及一个新样本 \((X_{n+1},Y_{n+1})\)。原文为简化假定 \(n\) 为偶数；奇数 \(n\) 只需很小改动。

1. 随机把 \(\{1,\ldots,n\}\) 分成两个等大小子集 \(\mathcal I_1,\mathcal I_2\)。
2. 仅用 \(\mathcal I_1\) 训练回归算法：
   \[
   \widehat{\mu}=\mathcal A\bigl(\{(X_i,Y_i):i\in\mathcal I_1\}\bigr).
   \]
3. 在 \(\mathcal I_2\) 上计算绝对残差：
   \[
   R_i=\lvert Y_i-\widehat{\mu}(X_i)\rvert,\qquad i\in\mathcal I_2.
   \]
4. 令
   \[
   k=\bigl\lceil (n/2+1)(1-\alpha)\bigr\rceil,
   \]
   \(d\) 为 \(\{R_i:i\in\mathcal I_2\}\) 中第 \(k\) 小的值。
5. 返回对称预测区间
   \[
   C_{\mathrm{split}}(x)=\bigl[\widehat{\mu}(x)-d,\ \widehat{\mu}(x)+d\bigr].
   \]

### 2.2 有限样本覆盖定理（Theorem 2.2）

**下界（原文直接给出）**：若 \((X_i,Y_i), i=1,\ldots,n\) 独立同分布，且 \((X_{n+1},Y_{n+1})\) 为同分布的独立新抽样，则对 Algorithm 2 构造的 band，
\[
\mathbb P\!\left(Y_{n+1}\in C_{\mathrm{split}}(X_{n+1})\right)\ge 1-\alpha .
\]

**附加上界（原文直接给出）**：若再假定残差 \(R_i,\ i\in\mathcal I_2\) 具有连续联合分布，则
\[
\mathbb P\!\left(Y_{n+1}\in C_{\mathrm{split}}(X_{n+1})\right)\le 1-\alpha+\frac{2}{n+2}.
\]

**证明位置**：§2.2 原文注明 Theorem 2.2 在 §A.1 证明。本次未核对证明全文，仅核对定理与算法陈述。

### 2.3 覆盖定理的假设结构

- **对数据分布 \(P\)**：Theorem 2.2 陈述仅要求样本同分布独立（i.i.d.）；不做线性模型正确、误差高斯、同方差或分布已知等假设。§2 开头的样本分位数论证还指出，分位数交换性论证可在更弱的 exchangeability 下成立。
- **对回归估计器 \(\mathcal A\)**：覆盖下界不要求 \(\widehat{\mu}\) 一致、稳定或模型正确；但算法须把拟合限制在 \(\mathcal I_1\)，并在未参与拟合的 \(\mathcal I_2\) 上计算校准绝对残差，且新点与校准样本可交换。
- **连续性**：上界额外要求校准残差 \(R_i,\ i\in\mathcal I_2\) 的联合分布连续，用来排除排序并列；下界本身在定理陈述中未加此连续性条件。
- **覆盖口径**：概率对训练样本、随机划分、校准样本和新样本联合取平均，属于**边际（平均）覆盖**，不是给定 \(X_{n+1}=x\) 的条件覆盖。
- **有限样本性**：上下界对固定有限 \(n\) 成立，不依赖渐近近似。

---

## 3. 限制与使用边界（均按原文或明确标注的核对注记）

1. **仅为边际覆盖，不是条件覆盖。** Remark 2.3 明确区分
   \[
   \mathbb P(Y_{n+1}\in C(X_{n+1}))\ge 1-\alpha
   \]
   与给定 \(X_{n+1}=x\) 的条件覆盖，并指出后者是更强性质，在没有模型/估计器正则性与一致性假设时有限长度区间无法达到；原文仅在特定条件下讨论渐近条件覆盖（Theorem 3.5）。
2. **“distribution-free”仅指有限样本覆盖保证，不指区间长度或效率。** Remark 2.5 说明：覆盖对任意分布和任意对称估计器成立，但 conformal 区间长度取决于初始估计器质量；Remark 2.2 也指出更好的 \(\widehat{\mu}\) 通常使区间更短。
3. **等大小二分与有限校准集离散性。** 定理陈述按原文设 \(n\) 为偶数且等分；Remark 2.7 说明也可做 \(|I_1|=\rho n\)、\(|I_2|=(1-\rho)n\) 的不平衡划分（需处理取整），但本文重点为 \(\rho=0.5\)。小样本时校准残差排序离散，下界可能保守；连续条件下上界允许超出 \(2/(n+2)\)。
4. **连续性与并列。** 上界依赖残差连续联合分布；存在并列时覆盖通常偏保守。Remark 2.1 在讨论 full conformal 定理时提出随机打破并列可避免连续性假设；该 remark 并非针对 split Theorem 2.2 的独立重述，不能把这句无保留地当成 split 上界的已证明替代条件。
5. **索引超过校准集大小的边界。** Algorithm 2 文本把 \(d\) 定义为 \(\{R_i:i\in\mathcal I_2\}\) 的第 \(k\) 小值；若 \(\alpha\) 很小导致 \(k>|\mathcal I_2|=n/2\)，该集合中不存在第 \(k\) 小值。§2 开头式 (2) 的样本分位数约定在索引超过样本数时取 \(\infty\)。因此实际使用需保证 \(k\le n/2\)，或明确采用无限分位数/增大校准折等处理；Algorithm 2 本身未重述该分支。这是本次对原文的核对注记，不是 Theorem 2.2 的新结论。
6. **区间形式固定为以 \(\widehat{\mu}(x)\) 为中心的常宽对称区间。** 它不自动产生随 \(x\) 变化的局部宽度；原文 §5.2 另行讨论 locally-weighted conformal inference 以适配异方差。边际覆盖也不保证对每个 \(x\) 都有名义覆盖。
7. **数据依赖与划分独立性。** 定理按原文使用独立于数据的随机划分、\(\mathcal I_1\) 拟合与 \(\mathcal I_2\) 校准分离以及新样本可交换性。若在实际流程中复用数据、数据驱动地选择划分或让新样本与校准集不满足可交换性，Theorem 2.2 的原始条件不再直接适用，需要另行论证（这是对假设边界的推论说明）。
8. **随机划分带来额外变动性。** §2.3 讨论多次划分与 Bonferroni 交集；在 Theorem 2.4 的额外条件下指出重复划分可能因 Bonferroni 效应使区间变宽，并建议单次划分。该点属于效率/稳定性限制，不影响 Theorem 2.2 的有限样本下界。
9. **证据层级限制。** 本次只核对公开论文中的定理陈述、条件与书目元数据，未核对附录证明全文，未做数值验证，也不将其视为项目验收或外部数据验证。

---

## 4. 与 UQ-PI-01 r1 的相关性

- 该来源可直接支持以下一般性陈述：对绝对残差评分 \(R=|Y-\widehat{\mu}(X)|\)，用独立训练折拟合的 split conformal 对称区间在 i.i.d./可交换样本与合理校准分位数定义下具有有限样本边际覆盖下界 \(1-\alpha\)，且无需假设回归模型正确。
- 它**不支持**把该保证表述为条件覆盖、异方差下局部有效、或有限样本下区间必然紧致/最优；这些命题需要额外假设、其他方法或单独证据。
- 期刊版 DOI 与卷期页可用于正式书目引用；具体定理/算法定位在期刊版页码未核对前，应注明引用的是 arXiv:1604.04173v2 §2.2 / Algorithm 2 / Theorem 2.2。

---

## 5. 检索与抓取记录（限额与缺口）

- **Web 搜索**：0 次（未使用 `websearch`）。
- **抓取**：共 4 次，未超过“最多 3 次搜索、4 次抓取”上限：
  1. `https://arxiv.org/abs/1604.04173` — 成功；核对版本、作者、预印本 DOI。
  2. `https://arxiv.org/pdf/1604.04173` — 失败；工具返回 `Unsupported fetched file content type: application/pdf`。
  3. `https://api.crossref.org/works/10.1080/01621459.2017.1307116` — 成功；核对期刊版 DOI、卷期页与作者。
  4. `https://arxiv.org/html/1604.04173v2` — 成功；核对 §2.2、Algorithm 2、Theorem 2.2、Remarks 2.1–2.7。
- 已获批域名仅为 arXiv、Crossref DOI 元数据 API（以及允许的 doi.org）；未访问其他域名，未绕过付费墙。
- **工具缺口**：尝试检索工作区外技能目录时被 `external_directory` 权限拒绝；随后已加载可用的 `browser` 技能说明。因抓取额度用尽且 arXiv HTML 已提供定理正文，未再进行浏览器导航或额外抓取。PDF 抓取失败是内容类型工具限制，不是来源不可用。
- **未完成核查**：附录 §A.1 证明正文、期刊版具体页码上的定理编号、早期 split/inductive conformal 原始文献的独立书目核查。
