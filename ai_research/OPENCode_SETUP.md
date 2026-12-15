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

[项目配置](../opencode.json) 是模型绑定的来源。下表为仓库默认值。步骤上限用于控制长时间循环，属于可调整的初始设置。

| 角色 | 基础模型 | 步骤上限 | 工作重点 |
| --- | --- | ---: | --- |
| `sciuq-director` | `openai/gpt-6.3-astra` | 28 | 判断缺口、分派、复核审批、汇总 |
| `sciuq-literature` | `deepseek/deepseek-flash` | 12 | 核查原始来源和适用范围 |
| `sciuq-mathematics` | `deepseek/deepseek-v4-pro` | 10 | 定义、推导和误差分析 |
| `sciuq-statistics` | `openai/gpt-6.2-sol` | 10 | 假设、估计偏差和区间解释 |
| `sciuq-developer` | `openai/gpt-6.1-terra` | 24 | 按批准的规格实现和单元测试 |
| `sciuq-verification` | `deepseek/deepseek-v4-pro` | 24 | 独立参考解、测试和复现 |
| `sciuq-reviewer` | `openai/gpt-6.2-astra` | 14 | 检查证据、缺陷和结论边界 |

数学与验证共用模型，可能重复同一种错误。验证角色必须先从已批准的定义或独立来源推导并记录期望值，再看实现、数学草稿和实测输出。所有角色都能读取普通项目文件，独立推导靠工作流程与证据核查保证，需说明已接触过哪些答案。

[OpenCode 的 steps 设置](https://opencode.ai/docs/agents/#steps)在最后一步关闭工具并要求总结。新的用户输入会重置额度。每次最多两个活跃子任务、文献每项任务最多三次搜索和四次抓取、其他研究角色各最多一次搜索和两次抓取，这些是提示词约定。一个子任务可能包含多次模型请求。费用上限需另在服务商处设置。

## 3. 本机检查与依赖

在 Windows PowerShell 中执行以下命令。模型目录检查可能刷新目录，不发起推理。

```powershell
opencode --version
python ai_research/check_models.py
python -m unittest discover -s ai_research
```

使用兼容 V2 的 OpenCode。默认检查[常驻服务](https://opencode.ai/docs/cli/#background-service)。使用 `opencode --standalone` 时，改用 `python ai_research/check_models.py --standalone` 检查独立服务。两个目录可能不同。也可以用 `--catalog models.txt` 检查已保存的 UTF-8 模型清单。

检查器核对默认模型、七个角色、七个命令以及命令中显式覆盖的模型。目录只证明列有基础 ID，无法确认变体、账户授权、费用或推理能力。已有会话可以保留单独选择的模型，命令也可以[覆盖会话模型](https://opencode.ai/docs/commands/#execution)。

如果出现 `MISSING`，先在相同运行模式下核对 `/connect` 和 `/models`。例如，当独立目录缺少主模型且列出了 `openai/gpt-6.2-sol` 时，可以预览替换结果。

```powershell
python ai_research/check_models.py --standalone --fallback openai/gpt-6.2-sol
```

预览仍有缺项时返回非零。仅在确定采用替代模型后才追加 `--apply`。这会改写两种模式共用的项目配置，只替换不在目录中的默认或角色模型。请检查共享角色提示和 `git diff -- opencode.json`。命令覆盖无效或配置结构不完整时不会部分写入。不要把收费授权交给自动回退。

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
| `/uq-smoke` | 默认只调文献角色一次，检查从主角色到另一服务商的调用 |

`/uq-smoke sciuq-verification` 只检查指定角色。用 `/uq-smoke all` 检查全部六个子角色。参数错误时应停止，不自动扩大范围。连通性检查会调用模型，可能产生费用，禁止写文件、执行命令或联网检索。只记录实际返回、失败、超时及未测试的角色。它不能证明数值软件正确。

用 `opencode stats --project . --days 7 --models --tools --cost` 查看近期模型步骤、令牌和工具失败情况。比较同类型任务时同时记录输入规模、证据是否复用、失败原因和输出质量。费用以服务商账单为准。

## 5. Permissions and scientific gates

七个角色可读取和搜索普通项目文件。表中目录包括子目录。新证据使用新任务编号或修订号，保留旧记录。

| 角色 | 免确认写入范围 | 其他免确认操作 |
| --- | --- | --- |
| `sciuq-director` | `research/briefs/*.md`、`research/specifications/*.md`、`research/reports/*.md`、`ai_research/runs/*.md` | 向用户提问、调度六个角色、检查分支和工作区 |
| `sciuq-literature` | `research/literature/*.md` | 公开检索和指定学术来源 |
| `sciuq-mathematics` | `research/mathematics/*.md` | 公开检索和指定学术来源 |
| `sciuq-statistics` | `research/statistics/*.md` | 公开检索和指定学术来源 |
| `sciuq-developer` | `src/sciuq/`、`tests/unit/`、`examples/`、`docs/algorithms/*.md` | 检查分支和工作区、运行单元测试 |
| `sciuq-verification` | `tests/verification/`、`benchmarks/`、`docs/verification/*.md` | 检查分支和工作区、运行验证及配置测试 |
| `sciuq-reviewer` | `research/reviews/*.md` | 公开检索和指定学术来源、检查分支和工作区、查看差异统计 |

公开检索允许 `websearch` 和访问 `doi.org`、`api.crossref.org`、`arxiv.org` 的 HTTPS 链接。其他 HTTPS 链接需确认。分支和工作区检查限于 `git branch --show-current` 和 `git status --short --branch`。审稿员还可运行 `git diff --stat` 和 `git diff --cached --stat`。

### 免确认测试命令

每次选择一种与套件匹配的运行方式。开发使用 `tests/unit`，验证使用 `tests/verification`。以开发为例，允许以下完整命令。

```powershell
.venv/Scripts/python.exe -m pytest tests/unit
python -m pytest tests/unit
python -m unittest discover -s tests/unit
```

验证角色将末尾路径替换成 `tests/verification`，还可用 `.venv/Scripts/python.exe -m pytest ai_research` 检查集群配置。只有开发和验证角色可以请求执行其他未被禁止的命令。不得批准越权读取、绕过文件限制、提交、推送、合并或发布的命令。

**只自动运行可信工作区内的测试。** 测试会执行代码并继承当前用户的系统权限。虚拟环境隔离 Python 依赖，无法限制文件或网络访问。工具规则不能验证审批状态，也无法识别文件中的全部敏感内容。请把敏感材料放在工作区外，不要使用 `--auto`。

### 核对实际权限

```powershell
$agents = opencode debug agents | ConvertFrom-Json
$agents | Where-Object id -Like 'sciuq-*' | Format-Table id, mode, steps
($agents | Where-Object id -EQ 'sciuq-verification').permissions | Format-Table action, resource, effect
```

应看到一个主角色和六个子角色。按 [OpenCode 权限规则](https://opencode.ai/docs/permissions/)，最后一条匹配的规则生效，子角色使用自己的权限。验证角色运行 `python -m pytest tests/verification` 应为 `allow`，追加参数应为 `ask`，编辑 `src/sciuq/model.py` 应为 `deny`。权限异常时在本机查看 `opencode debug config` 和 [policies](https://opencode.ai/docs/policies/)。不要分享完整配置输出。
