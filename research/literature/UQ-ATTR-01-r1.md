# UQ-ATTR-01-r1：LANL“Agentic Bayes 定量决策引擎”公开出处核查

- 任务日期：2026-12-16
- 范围：仅检索通用决策/不确定性方法及公开项目元数据；未上传项目资料，未执行代码或 shell。
- 检索预算：3 次公开检索、4 次定向抓取，已用满并停止。
- 证据前置检查：工作区 `research/literature/` 仅有 `UQ-PI-01-r1.md`，对 `Agentic|Bayes|decision engine|LANL|Los Alamos` 无命中；未发现可复用的既有证据。

## 结论摘要

1. **未核实到 LANL 拥有或发布过名为“Agentic Bayes quantitative decision engine（Agentic Bayes 定量决策引擎）”的原始公开出处。** 已核实的公开页面和检索结果中均未出现该完整名称、正式论文、技术报告、软件页面或 DOI。
2. 公开材料中存在**两个不同的 DOE Genesis Mission 项目**和**一张会议海报**，容易因名称相近而被混写：
   - **Sandia 主导项目**：`Agent Bayes: A Foundation Model for Bayesian Scientific Reasoning`（检索索引显示负责人 Tommie Catanach；亚利桑那大学研讨会摘要页由 Sandia 的 Ruben Villarreal 作报告）。来源未显示 LANL 主导。
   - **LANL 主导项目**：`An Autonomous AI Framework for Closed-Loop Nuclear Fuel Qualification`（检索索引显示 Conor Galvin，Los Alamos National Laboratory）。公开检索仅见资助名单条目，未找到技术机制。
   - **Sandia 海报**：`Agentic Bayes for Closed-Loop Nuclear Fuel Qualification`（Pieterjan Robbe，Sandia National Laboratories）。会议页面只有标题/作者/单位，没有摘要、方法或结果，也未列 LANL。
3. 最接近“定量决策机制”的可核实文字来自 **Sandia 的 Agent Bayes 研讨会摘要**，但其内容是未来工作目标：强化学习加概率编程、编排求解器、解释诊断、修复推断流程、结合领域判断，并用后验精度、校准和计算成本作训练信号；还提到推断阶段用序贯蒙特卡洛引导。**这不是 LANL 核燃料应用，也不是已证实可运行的“定量决策引擎”。**
4. 将上述 Sandia 通用/航空评估方法、会议海报标题或 LANL 资助条目**转移**为“LANL 核燃料定量决策引擎已具备某算法、某决策准则、某验证结果”的断言均缺乏证据。尤其“定量决策引擎”一词和任何具体决策规则（效用、损失、行动选择、停止规则等）均未在所核查来源中出现。

## 证据记录

### S1. 亚利桑那大学应用数学项目研讨会摘要（已抓取全文页面）

- **机构/ page owner**：University of Arizona, Program in Applied Mathematics（应用数学项目）。
- **标题**：`Abstract: Agent Bayes: A Foundation Model for Bayesian Scientific Reasoning`。
- **类型/出处**：研讨会摘要网页；页面署名报告人简介为 Ruben Villarreal，Sandia National Laboratories。页面未给出发表期刊、会议论文集、报告编号或 DOI；页面本身未标注年份/活动名称，不能据此认定正式出版日期。
- **规范 URL**：https://appliedmath.arizona.edu/abstract-agent-bayes-foundation-model-bayesian-scientific-reasoning
- **已核实位置**：页面标题、`Abstract` 段、`Bio` 段。
- **原文要点的忠实转述**（摘要用将来时表述目标）：
  - 目标：开发用于协作式贝叶斯科学推理的基础模型，覆盖先验 elicitation、模型构建、实验设计、推断和对照证据的核验。
  - 方法：将强化学习与概率编程结合，训练一个 agent 编排求解器、解释诊断、修复推断工作流，并在需要时纳入科学家的领域判断。
  - 训练/评价信号：后验精度、校准和计算成本等可核验量；同时用于量化相对零样本模型的 AI 优势。
  - 推断阶段：序贯蒙特卡洛引导（Sequential Monte Carlo steering）。
  - 计划评估：与 GE Aerospace 合作，在涡轮叶片建模和“工艺—结构—性能”关系等工业校准问题上评估。
  - 计划发布：通过 American Science Cloud 发布开放基准、训练好的模型适配器和可复用技能，并与 ModCon 基础模型集成。
- **假设/条件/证据范围**：这是项目目标说明，不是方法论文或结果报告；评估对象为 GE Aerospace 工业校准问题，**未提核燃料、核燃料性能代码、LANL 或定量决策规则**。
- **局限**：无算法方程、模型结构、训练数据、样本量、指标数值、误差界、基线结果、代码或同行评议信息；未说明后验校准如何测量、如何防泄漏、计算成本如何计入；不提供“决策引擎”形式化定义。`Bio` 只说明报告人身份，不能据此认定其为项目负责人。
- **与问题的相关性**：用于区分“Agent Bayes 项目目标”与任何 LANL 核燃料决策断言；不能作为 LANL 归属或核燃料应用的证据。

### S2. SIAM NCC26 Poster Session 页面（已抓取全文页面）

- **出处**：SIAM Northern and Central California Section (NCC26) 会议网站，`Poster Session` 页面。
- **已核实条目**：第 (5) 条：`Pieterjan Robbe, Sandia National Laboratories, Agentic Bayes for Closed-Loop Nuclear Fuel Qualification`。
- **规范 URL**：https://sites.google.com/ucdavis.edu/siamncc26/poster-session?authuser=0
- **其他已核实页面信息**：海报环节为 Tuesday, October 27, 1:30–3:30 p.m.，地点 ARC Courtyard；页面未在已抓取正文中显示年份。
- **证据范围**：只有作者、单位、海报标题和会议安排。无论文全文、摘要、DOI、结果或代码。
- **局限/不可推断项**：条目列的是 Sandia National Laboratories，未列 LANL；不能据此确认该项目即 Agent Bayes 基金项目、由 LANL 主导或已用于核燃料资格论证。标题中的“Agentic Bayes”与“Agent Bayes”是否同一系统，现有证据未明确说明。
- **相关性**：这是“Agentic Bayes”与核燃料交叉的唯一已核实公开条目，但仅达到题名/会议展示层级。

### S3. DOE Genesis Mission RFA 资助名单（仅检索索引片段；全文抓取未成功）

- **出处**：U.S. Department of Energy, `Genesis Mission RFA Awards List`（DOE 页面及同名 PDF）。
- **规范 URL**：
  - https://energy.gov/documents/genesis-mission-rfa-awards-list
  - https://energy.gov/sites/default/files/2026-07/GM-RFA-Awards-List.pdf
- **核验级别**：仅搜索索引返回的片段。尝试抓取 OSTI 镜像 PDF `https://science.osti.gov/-/media/funding/pdf/Awards-Lists/2026/GM-RFA-Awards-List.pdf` 时工具返回不支持 `application/pdf`，未读取 PDF；受预算限制未再抓取 HTML 页。以下仅为检索片段所见，未逐页核对。
- **片段所示条目**：
  - `Catanach, Tommie` — `Agent Bayes: A Foundation Model for Bayesian Scientific Reasoning`（片段同时把项目归于 Sandia National Laboratories，见 S4 交叉线索；本页片段本身未完整显示单位行）。
  - `Galvin, Conor` — `An Autonomous AI Framework for Closed-Loop Nuclear Fuel Qualification` — `Los Alamos National Laboratory (LANL)`。
- **证据范围**：资助名单元数据，可用于识别项目名称、负责人和单位，不含技术机制、验证结果或正式论文 DOI。
- **局限**：未核实完整表格上下文、资助编号、摘要及日期；不能把名单中相邻条目的负责人/单位互相拼接。

### S4. Sandia 新闻稿（仅检索索引片段，未抓取）

- **标题**：`Sandia selected to lead six Genesis Mission projects, partner on 17 others`。
- **URL**：https://newsreleases.sandia.gov/sandia-selected-to-lead-six-genesis-mission-projects-partner-on-17-others
- **片段所示**：Sandia 将主导六个 Genesis 项目，其中包括 `Agent Bayes: A Foundation Model for Bayesian Scientific Reasoning`，由 Sandia 研究员 Tommie Catanach 主导。
- **核验级别/局限**：仅搜索索引摘要，未抓取全文；可作 S3 的一致性旁证，不能替代正式项目记录。
- **相关性**：支持 Agent Bayes 项目的 Sandia 归属，与 LANL 的独立项目相区分。

### S5. 其他检索线索（未作为主张依据）

- University of Michigan 新闻页 `https://news.umich.edu/u-m-selected-for-department-of-energy-genesis-mission-initiative`：抓取返回 HTTP 403，未取得正文。搜索片段同时提及 LANL 主导的闭式核燃料资格项目和 Sandia 主导的 Agent Bayes 项目；仅记录访问失败与分离线索。
- UQ–SciML Group 新闻存档 `https://uq.engin.umich.edu/news`：搜索片段显示 2026/10 Pieterjan Robbe 在 SIAM 展示上述海报；未抓取，故仅作日期线索，未用于核心主张。
- 同名检索命中 `https://alexfarhang.github.io/assets/pdf/AgentBayes-preprint.pdf`：搜索片段称介绍名为 AgentBayes 的系统，但未核实作者机构、与 Sandia/LANL 项目的关联或版本。**按同名/易混材料处理，未纳入本项目归属或机制证据。**

## 原文、推测与不支持转移的边界

| 陈述 | 证据状态 |
|---|---|
| DOE 资助名单中存在 LANL 主导的 `An Autonomous AI Framework for Closed-Loop Nuclear Fuel Qualification`（Conor Galvin） | 检索索引片段支持（S3）；全文未抓取 |
| 存在 Sandia 主导的 `Agent Bayes: A Foundation Model for Bayesian Scientific Reasoning`（Tommie Catanach） | 检索片段 S3/S4；摘要页 S1 由 Sandia 报告人介绍项目目标 |
| Sandia 的 Pieterjan Robbe 有海报 `Agentic Bayes for Closed-Loop Nuclear Fuel Qualification` | 已抓取页面确认题名、作者、单位（S2）；无摘要 |
| `Agentic Bayes` / `Agent Bayes` 项目已形成“定量决策引擎” | **未核实**；已核实文字没有该术语、形式化决策规则或结果 |
| 该引擎由 LANL 开发并用于核燃料性能计算 | **未核实且与现有归属线索冲突**；已核实材料把 Agent Bayes 置于 Sandia，把 LANL 项目置于另一标题 |
| S1 的“强化学习 + 概率编程、SMC、求解器编排”就是 LANL 引擎机制 | **不支持转移**：S1 为 Sandia 报告目标，应用示例是 GE Aerospace 校准，未涉及 LANL/核燃料 |
| S1 的后验精度/校准/计算成本指标已经验证 | **不成立**：原文是 aim/train/evaluate 的未来计划，未给数值或验证结果 |
| S2 海报标题证明 LANL 参与或证明存在可用软件/决策流程 | **不支持**：条目仅列 Sandia，且无论文、软件或结果 |

**最可能但未证实的解释**（明确标为推测）：用户所提名称可能混合了 Sandia 的 `Agent Bayes` 项目、Sandia 的 `Agentic Bayes` 核燃料海报题名，以及 LANL 的 `Closed-Loop Nuclear Fuel Qualification` 资助项目。现有证据不足以确定三者之间的技术或组织关系。

## 对 SciUQ 的可用性判断

- 这些材料只能作为**项目/会议存在性和名称消歧线索**，不能作为核燃料性能 UQ 的算法依据、有效性证据或基准来源。
- 不能据其推断概率分布、不确定性传播、决策准则、模型适用域或跨代码/跨工况可迁移性；也不能引用为“LANL 已验证的 Bayes 决策引擎”。
- 若后续需要方法级引用，应补充核查：DOE 原始资助摘要或 OSTI 技术报告、LANL 项目正式出版物或代码库、Sandia `Agent Bayes` 的同行评议/预印本及版本、SIAM 海报 PDF、开放基准和代码的实际发布记录；并核对 DOI、版本、响应定义、假设、评估条件与证据范围。当前受检索预算限制未继续；上述为缺口，不是否定其存在。

## 检索与抓取审计

- 检索 1：`Los Alamos National Laboratory "Agentic Bayes" quantitative decision engine`
- 检索 2：`"quantitative decision" "Agentic Bayes" OR "Agent Bayes" Los Alamos`
- 检索 3：`"Agentic Bayes for Closed-Loop Nuclear Fuel Qualification" OR "Agent Bayes" OR "quantitative decision engine" Los Alamos National Laboratory`
- 抓取 1：U-M 新闻 URL → HTTP 403。
- 抓取 2：SIAM NCC26 Poster Session → 成功（S2）。
- 抓取 3：OSTI 镜像的 GM-RFA-Awards-List.pdf → 工具不支持 PDF，未取得内容。
- 抓取 4：Arizona 应用数学摘要页 → 成功（S1）。
- 未发现可引用的 DOI；所有网页均按网页/会议页/资助名单处理，不冒充同行评议论文。
