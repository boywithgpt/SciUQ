# SciUQ 核燃料性能不确定性研究集群

在 SciUQ 根目录运行 `opencode`，新建会话并选择 `sciuq-director`。直接提问适合简单问题。希望集群持续推进一个目标时，可以输入下面的命令。

```text
/uq-auto 任务 UQ-001，按 benchmarks/study.example.json 研究多工况总体、模型差值和时空联合不确定性。分别说明哪些量可以估计，哪些需要补充数据，保存草案并汇报待决定事项。
```

## 1. 自主工作范围

研究覆盖不同燃料体系、模型、稳态和瞬态历程，以及标量、多输出、曲线和空间场。负责人先核对任务编号、资料版本和现有成果，按[研究清单](../docs/STUDY_GUIDE.md)将每个问题关联到对应的计算记录。单一工况只是其中一种情况。它可以自行选择可逆的工作细节、分派缺失工作、整理证据和保存草案。缺少科研审批时，先完成不依赖审批的部分，再集中提出待决定事项。

如果对话或可追溯的决定记录已明确批准同一版数学规格、测试计划和验收标准，且当前在独立分支上，就按 [开发流程](../AGENTS.md#opencode-development-procedure) 继续。开发和验证分别运行自己的测试。发现可复现的实现缺陷时，可修复一次并独立复测一次，保留首次失败的记录。最后由审稿员检查当前版本。未完成、未执行和未通过的项目分别记录。

AI 无权批准科学假设、改变验收标准、合并或发布。数值核心不依赖语言模型。当前只使用公开文献和通用合成基准。禁止向模型或检索工具发送实际运行记录、内部资料、私有数据或凭据。仅需本地整理时，用 `python ai_research/plan_study.py benchmarks/study.example.json`，无需启动 OpenCode。

## 2. 模型与步骤上限

[项目配置](../opencode.json) 中的每个角色分别指定模型和[推理档位](https://opencode.ai/docs/models/#variants)。`#` 后为档位，文献和开发角色使用模型默认档。步骤上限控制工具循环。

| 角色 | 模型与档位 | 步骤上限 | 工作重点 |
| --- | --- | ---: | --- |
| `sciuq-director` | `openai/gpt-6.3-astra#medium` | 28 | 判断缺口、分派、复核审批、汇总 |
| `sciuq-literature` | `deepseek/deepseek-flash` | 12 | 核查原始来源和适用范围 |
| `sciuq-mathematics` | `openai/gpt-6.2-sol#high` | 10 | 定义、推导和误差分析 |
| `sciuq-statistics` | `openai/gpt-6.2-sol#high` | 10 | 假设、估计偏差和区间解释 |
| `sciuq-developer` | `openai/gpt-6.3-astra` | 24 | 按批准的规格实现和单元测试 |
| `sciuq-verification` | `deepseek/deepseek-flash#high` | 24 | 独立参考解、轻量 `active` 测试和复现 |
| `sciuq-reviewer` | `deepseek/deepseek-flash#high` | 14 | 独立检查证据、缺陷和结论边界 |
| `sciuq-crosscheck` | `google/gemini-4-neon#high` | 2 | 仅据所给信息复核一项关键假设，在对话中答复 |

截至 2026-12-16，[DeepSeek 官方模型表](https://api-docs.deepseek.com/quick_start/pricing)将 `deepseek-flash` 指向 V4.1-Flash-1214。项目仅使用这个直连入口，并从项目模型目录隐藏旧的 V4-Pro。入口对应的版本由服务商维护。升级时重新核对官方映射和本机目录，记录实际使用日期及版本。

负责人和开发共用 GPT-6.3 Astra（不同档位）。数学和统计共用 GPT-6.2 Sol，文献、验证和审稿共用 DeepSeek Flash（与 OpenAI 数学/开发跨厂商隔离）。推理档位不同也可能重复相同的错误，验证与审稿严禁以模型一致代替逐行核证。验证角色必须先从已批准的定义或独立来源推导并记录期望值，再看实现、数学草稿和实测输出，说明已接触过哪些答案。重大争议另交 Gemini 4（`sciuq-crosscheck`）作第三厂商复核。

### Gemini 4 的调用原则

用 `/uq-gemini` 主动请求第二意见。仅在 `/uq-auto` 或 `/uq-review` 的常规审稿后，仍有可能改变结论的关键争议时，负责人才可自主调用一次。复核聚焦一个问题，保留必要的定义、条件和证据，省去完整对话、附件、文件路径和无关材料。复用已有结论，禁止把 Gemini 用作批量回退模型。

选用 [Gemini 4 Neon](https://ai.google.dev/gemini-api/docs/pricing#gemini-4-neon) 的原生 [高思考档（high）](https://aistudio.google.com/docs/thinking#thinking-levels)。**项目不设置输入、输出 token 上限或回答字数上限。** 负责人检查答复是否覆盖问题和依据。若发现截断，只向原角色追问缺失部分，合并后再答复。若仍不完整，明确标出缺失内容，不以片段代替结论。服务商的上下文窗口、生成限制和网络状况仍会影响返回结果。

[OpenCode 的 steps 设置](https://opencode.ai/docs/agents/#steps)在最后一步关闭工具并要求总结。复核角色禁用工具，正常一次作答。步骤上限设为 2，避免首轮就被要求总结。新的用户输入会重置步骤计数。每次最多两个活跃子任务、文献每项任务最多三次搜索和四次抓取、其他可检索的研究角色各最多一次搜索和两次抓取，这些是提示词约定。一个子任务可能包含多次模型请求。

## 3. 本机检查与依赖

在 Windows PowerShell 中执行以下命令。模型目录检查可能刷新目录，不发起推理。

```powershell
opencode --version
python ai_research/check_models.py
python -m unittest discover -s ai_research
```

使用兼容 V2 的 OpenCode。默认检查[常驻服务](https://opencode.ai/docs/cli/#background-service)。使用 `opencode --standalone` 时，改用 `python ai_research/check_models.py --standalone` 检查独立服务。两个目录可能不同。也可以用 `--catalog models.txt` 检查已保存的 UTF-8 模型清单。

检查器核对默认模型、八个角色、八个命令以及命令中显式覆盖的模型。它要求复核角色使用 `google/gemini-4-neon#high`，拒绝其他 Gemini 绑定、旧 DeepSeek 型号和第三方 DeepSeek 路由。离线测试逐项核对八个角色的默认模型和档位。目录只证明列有基础 ID，无法确认变体、账户授权、费用或推理能力。已有会话可以保留单独选择的模型，命令也可以[覆盖会话模型](https://opencode.ai/docs/commands/#execution)。修改后在项目根目录新建会话。

如果出现 `MISSING`，先在相同运行模式下核对 `/connect` 和 `/models`。如果仅独立目录缺少负责人和开发共用的 `openai/gpt-6.3-astra`，可用常驻服务保留原分配。若独立目录列出了 `openai/gpt-6.2-sol`，也可以预览替换结果。

```powershell
python ai_research/check_models.py --standalone --fallback openai/gpt-6.2-sol
```

预览仍有缺项时返回非零。仅在确定采用替代模型后才追加 `--apply`。这会改写两种模式共用的项目配置，只替换不在目录中的默认或常规角色模型。替换会清除对应的推理档位，需重新核对。请检查共享角色提示和 `git diff -- opencode.json`。缺失 Gemini、命令覆盖无效或配置结构不完整时不会部分写入。Gemini 不可用时可跳过交叉复核，继续其他工作。

标准库可以运行配置测试。需要在新电脑上复现本项目的 Windows 测试环境时，若尚未创建 `.venv`，先运行 `python -m venv .venv`，再执行以下命令。无需额外的 OpenCode 插件。

```powershell
.venv/Scripts/python.exe -m pip install pytest==9.2.0
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m pytest ai_research
```

## 4. 命令与调用量

| 命令 | 默认行为 |
| --- | --- |
| `/uq-study 研究问题或公开合成清单路径` | 逐问题列出计算记录、目标、证据缺口与下一步，只做研究设计 |
| `/uq-auto 目标` | 复用同一版本的结果，完成已获授权的阶段并汇报 |
| `/uq-research 问题` | 只分派缺失的文献、数学或统计工作，停在方案阶段 |
| `/uq-develop 任务` | 审批和分支齐备后依次开发、独立验证、审稿 |
| `/uq-review 材料` | 审稿员主审，有具体争议才追加统计或验证角色 |
| `/uq-report 主题` | 复用同版本审稿，只对变化或未审主张追加审稿 |
| `/uq-gemini 公开问题` | 负责人整理必要上下文，交给 Gemini 4 Neon 复核，在对话中返回完整意见 |
| `/uq-smoke` | 默认只调文献角色一次，检查从主角色到另一服务商的调用 |

例如，输入 `/uq-gemini 各时刻的边际区间都有 95% 覆盖率，能否据此声称整条轨迹有 95% 同时覆盖率？请给出依据。`

`/uq-smoke sciuq-verification` 只检查指定角色。用 `/uq-smoke all` 检查六个常规子角色，跳过 Gemini。只有明确输入 `/uq-smoke sciuq-crosscheck` 才测试 Gemini。参数错误时应停止，不自动扩大范围。连通性检查会调用模型，可能产生费用，禁止写文件、执行命令或联网检索。只记录实际返回、失败、超时及未测试的角色。它不能证明数值软件正确。

用 `opencode stats --project . --days 7 --models --tools --cost` 查看近期模型步骤、令牌和工具失败情况。比较同类型任务时同时记录输入规模、证据是否复用、失败原因和输出质量。费用以服务商账单为准。

## 5. Permissions and scientific gates

负责人和六个常规子角色可读取和搜索普通项目文件。交叉复核角色禁用全部工具。表中目录包括子目录。新证据使用新任务编号或修订号，保留旧记录。

| 角色 | 免确认写入范围 | 其他免确认操作 |
| --- | --- | --- |
| `sciuq-director` | 项目根目录的 `opencode.json`、`research/briefs/*.md`、`research/specifications/*.md`、`research/reports/*.md`、`ai_research/runs/*.md` | 向用户提问、调度七个子角色、检查分支和工作区、用专用工具移动文件 |
| `sciuq-literature` | `research/literature/*.md` | 公开检索和指定学术来源 |
| `sciuq-mathematics` | `research/mathematics/*.md` | 公开检索和指定学术来源 |
| `sciuq-statistics` | `research/statistics/*.md` | 公开检索和指定学术来源 |
| `sciuq-developer` | `src/sciuq/`、`tests/unit/`、`examples/`、`docs/algorithms/*.md` | 检查分支和工作区、运行单元测试 |
| `sciuq-verification` | `tests/verification/`（不含只读的 `archive/` 与 `*.orig`）、`benchmarks/`、`docs/verification/*.md` | 检查分支和工作区、运行验证及配置测试 |
| `sciuq-reviewer` | `research/reviews/*.md` | 公开检索和指定学术来源、检查分支和工作区、查看差异统计 |
| `sciuq-crosscheck` | 无 | 仅在对话中回答，不读取文件或使用工具 |

公开检索允许 `websearch` 和访问 `doi.org`、`api.crossref.org`、`arxiv.org` 的 HTTPS 链接。其他 HTTPS 链接需确认。分支和工作区检查限于 `git branch --show-current` 和 `git status --short --branch`。审稿员还可运行 `git diff --stat` 和 `git diff --cached --stat`。

### 负责人移动文件和重命名

负责人可在任务授权范围内直接移动项目文件，归档失败测试时先核对主卡的归档决定与版本。保留代码内容和历史结果。此权限不授予通用 Shell 写入、修改测试或执行研究的权限。

1. 用文件编辑工具写入 `ai_research/runs/move-request.md`，每次仅一行 `源相对路径 -> 目标相对路径`，使用正斜杠，不加引号。例如 `research/briefs/demo.md -> research/briefs/archive/demo-r1.md`。只按当前任务填写，不执行遗留请求。
2. 从项目根目录执行固定命令 `.venv/Scripts/python.exe -I -S ai_research/move_file.py`（本机 Python 3.13）。工具按需建立目录，拒绝覆盖、链接、越界路径和已归档来源，核对移动前后的 SHA-256。失败时核对两端并报告，禁止改用任意 Shell 命令移动。
3. 成功后记录原路径、目标路径、摘要，清除临时请求，更新受影响的入口。多文件逐个处理。移动不等于提交、验证或验收。

适用范围为 `research/`、`docs/`、`ai_research/runs/`、`benchmarks/`、`examples/`、`src/`、`tests/` 下的常用文档和数据文件，保留扩展名。Python 文件在各自的源码、示例或基准目录树内移动，测试脚本可在原目录重命名。首败归档支持从 `tests/verification/active/test_<名称>.py` 移到 `tests/verification/archive/evidence_<名称>[_修订号].py.orig`。禁止从归档移出或覆盖旧件。人工审批由负责人按任务记录核实，工具只检查文件操作。

### 免确认测试命令

每次选择一种与套件匹配的运行方式。开发使用 `tests/unit`，验证使用 `tests/verification`。以开发为例，允许以下完整命令。

```powershell
.venv/Scripts/python.exe -m pytest tests/unit
python -m pytest tests/unit
python -m unittest discover -s tests/unit
```

验证角色可用以下完整命令。`compileall` 只检查语法。`active/` 用于轻量测试，完整回归使用 `tests/verification`。

```powershell
.venv/Scripts/python.exe -m compileall -q tests/verification/active
python -m compileall -q tests/verification/active
.venv/Scripts/python.exe -m pytest tests/verification/active
python -m pytest tests/verification/active
.venv/Scripts/python.exe -m pytest tests/verification
python -m pytest tests/verification
python -m unittest discover -s tests/verification
.venv/Scripts/python.exe -m pytest ai_research
```

只有开发和验证角色可以请求执行其他未被禁止的命令。不得批准越权读取、绕过文件限制、提交、推送、合并或发布的命令。

**只自动运行可信工作区内的测试。** 测试会执行代码并继承当前用户的系统权限。虚拟环境隔离 Python 依赖，无法限制文件或网络访问。工具规则不能验证审批状态，也无法识别文件中的全部敏感内容。请把敏感材料放在工作区外，不要使用 `--auto`。

### 核对实际模型、档位与权限

```powershell
$agents = opencode debug agents | ConvertFrom-Json
$agents | Where-Object id -Like 'sciuq-*' | Format-Table id, mode, steps,
    @{Name='Model'; Expression={$_.model.id}}, @{Name='Variant'; Expression={$_.model.variant}}
($agents | Where-Object id -EQ 'sciuq-verification').permissions | Format-Table action, resource, effect
```

应看到一个主角色和七个子角色。按 [OpenCode 权限规则](https://opencode.ai/docs/permissions/)，最后一条匹配的规则生效，子角色使用自己的权限。验证角色运行 `python -m pytest tests/verification` 应为 `allow`，追加参数应为 `ask`，编辑 `src/sciuq/model.py` 应为 `deny`。权限异常时在本机查看 `opencode debug config` 和 [policies](https://opencode.ai/docs/policies/)。不要分享完整配置输出。
