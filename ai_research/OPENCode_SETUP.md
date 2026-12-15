# SciUQ OpenCode 科研集群 | Setup and operating guide

The [permissions guide](#5-permissions-and-scientific-gates) lists each agent's output directories and how to inspect loaded rules. Model access and tool execution require separate checks.

## 1. Scope

OpenCode is the sole interactive entry point. The seven agents support general-purpose mathematical research and software verification on public synthetic benchmarks. They do not execute or approve scientific decisions within the formal numerical engine. No proprietary, internal, or restricted materials may enter this workspace or be sent to model providers.

## 2. Model assignments

The project configuration targets OpenCode V2. The initial model preferences are deliberately heterogeneous, not claims of mathematically proven superiority.

| Agent | Preferred model | Responsibility |
| --- | --- | --- |
| sciuq-director | `openai/gpt-6.3-astra` | Research director; coordinates evidence, theory, independent review and human gates. |
| sciuq-literature | `deepseek/deepseek-flash` | Find and verify primary references; distinguish source evidence from interpretation. |
| sciuq-mathematics | `deepseek/deepseek-v4-pro` | Independently derive general mathematical definitions, estimands and conditions. |
| sciuq-statistics | `openai/gpt-6.2-sol` | Critique probability assumptions, inference, estimators and interval semantics. |
| sciuq-developer | `openai/gpt-6.1-terra` | Implement human-approved generic mathematical software specifications on a topic branch. |
| sciuq-verification | `deepseek/deepseek-v4-pro` | Independently construct and run verification on public synthetic mathematical benchmarks. |
| sciuq-reviewer | `openai/gpt-6.2-astra` | Review artifacts independently and record findings in a separate memo. |

Model IDs match the locally reported OpenCode v2.4.1 catalog as of 2026-12-15. This is catalog membership only, not tested inference. Actual subscriptions, API billing, authorization, tool support and access vary by provider/project. The local catalog checker checks the selected provider/model IDs. It never substitutes an unknown model automatically. No keys are stored here.

## 3. Local setup (Windows PowerShell)

Open PowerShell in the SciUQ directory on the branch containing [opencode.json](../opencode.json). Check the version and model catalog.

```powershell
opencode --version
opencode models
python ai_research/check_models.py
```

If the version uses the older singular agent/permission schema, upgrade to a V2-compatible OpenCode version according to the official migration guide before using this configuration. Do not mix V1 and V2 permission fields. If Python is installed as the Windows launcher, use py -3 instead of python.

If preferred models are missing, inspect /connect and /models in OpenCode. Connecting a paid provider is the human's decision; do not authorize charges simply to satisfy a preferred model list. If you decide to use one listed model as an explicit fallback for missing roles, pass --fallback with its exact provider/model ID. Mathematics and verification intentionally share DeepSeek V4 Pro in separate contexts; this is not independent mathematical evidence. Other roles use distinct listed models. A shared model reduces diversity, but does not change mathematical acceptance criteria.

When all choices have been reviewed, optionally bind available model IDs:

```powershell
python ai_research/check_models.py --apply
git diff -- opencode.json
opencode
```

Select sciuq-director in a new session. If the current session model overrides the default, use /models to select the intended director model. Do not use automatic permission approval. Start with /uq-smoke to check actual child responses. A listed model is not proof of successful inference.

## 4. Research commands

| Command | Purpose |
| --- | --- |
| /uq-smoke | Read-only generic connectivity and delegation test |
| /uq-research [question] | Literature, mathematics and statistics; stop before implementation |
| /uq-develop [approved task] | Development after explicit human approval and branch isolation |
| /uq-review [artifact] | Independent critique and evidence review |
| /uq-report [topic] | Draft a report from reviewed evidence |

Example: /uq-research Compare the definitions of sampling error and model discrepancy in general mathematical modeling.

For the initial smoke test, record which agents really ran, which models responded and any authentication/permission error. No numerical algorithm has been verified by this test.

## 5. Permissions and scientific gates

### 各角色可以做什么

在项目根目录启动 OpenCode，新建会话并选择 `sciuq-director`。七个角色都可以读取和搜索项目内的普通文件。需要保存结果时，在任务中写明任务编号和交付物。例如，输入下面的命令，让三个研究角色分别保存笔记，再由负责人汇总。

```text
/uq-research 任务 UQ-001，比较采样误差与模型偏差。请文献、数学、统计角色分别保存 UQ-001.md，并将汇总写到 research/reports/UQ-001.md。仅做研究。
```

表中列出的文件可直接写入。目录包含其子目录。写入新证据时使用新的任务编号或修订号，保留原始记录。未列出的操作默认拒绝。

| 角色 | 可直接写入 | 其他权限 |
| --- | --- | --- |
| `sciuq-director` | `research/briefs/*.md`、`research/reports/*.md`、`ai_research/runs/*.md` | 可向用户提问、调度六个子角色、检查分支和工作区 |
| `sciuq-literature` | `research/literature/*.md` | 可直接搜索公开文献，直接访问 `doi.org`、`api.crossref.org`、`arxiv.org` 的 HTTPS 链接，其他 HTTPS 链接需确认 |
| `sciuq-mathematics` | `research/mathematics/*.md` | 经确认可搜索和访问公开 HTTPS 来源 |
| `sciuq-statistics` | `research/statistics/*.md` | 经确认可搜索和访问公开 HTTPS 来源 |
| `sciuq-developer` | `src/sciuq/`、`tests/unit/`、`examples/`、`docs/algorithms/*.md` | 可检查分支和工作区，运行测试需确认 |
| `sciuq-verification` | `tests/verification/`、`benchmarks/`、`docs/verification/*.md` | 可检查分支和工作区，独立运行验证需确认 |
| `sciuq-reviewer` | `research/reviews/*.md` | 可查看分支、工作区和差异统计，经确认可检索公开来源，不能修改被审文件 |

分支和工作区检查限于 `git branch --show-current` 和 `git status --short --branch`。审稿员还可运行 `git diff --stat` 和 `git diff --cached --stat`。只有开发和验证角色可申请执行其他未被禁止的命令。请逐条检查并选择单次允许，避免使用 `--auto`。不要批准绕过目录限制、读取凭据、提交、推送、合并或发布的命令。

### 如何核对权限

在项目根目录运行下面的 PowerShell 命令。它会列出本机加载的 SciUQ 角色，最后一行显示指定角色的规则。将 `sciuq-verification` 换成其他角色即可检查对应权限。

```powershell
$agents = opencode debug agents --standalone | ConvertFrom-Json
$agents | Where-Object id -Like 'sciuq-*' | Format-Table id, mode
($agents | Where-Object id -EQ 'sciuq-verification').permissions | Format-Table action, resource, effect
```

应看到一个主角色和六个子角色。[OpenCode 权限规则](https://opencode.ai/docs/permissions/)按顺序匹配，最后一条匹配的规则生效。子角色使用自己的权限。以验证角色为例，写入 `tests/verification/check.py` 应为 `allow`，运行 `python -m pytest tests/verification` 应为 `ask`，写入 `src/sciuq/model.py` 应为 `deny`。这三项只需核对规则，无需实际改文件。

如结果与预期不符，用 `opencode debug config --standalone` 在本机检查配置来源及 [policies](https://opencode.ai/docs/policies/)。不要分享完整配置输出。工具权限无法保证模型、搜索服务或网络可用。`/uq-smoke` 用于检查模型连接和任务分派，按指令禁止写入、执行命令和联网检索。

### 科研审批与数据边界

仅使用公开、通用的合成基准。检索词和网址可能发给外部服务，只能包含公开信息。项目规则拒绝访问外部目录，限制读取和修改匹配 `.env`、`.ssh`、`credentials`、`secrets` 等模式的文件，并默认拒绝未授权的 MCP 工具。文件名规则无法识别所有敏感内容，也无法隔离 Shell、搜索工具或插件。请将敏感材料保存在工作区外。

开发和验证开始前，必须由人确认数学规格和预先声明的测试，并核对独立分支。文件权限无法判断审批状态。负责人要保留实际运行证据、独立验证结果和局限性，交由人审查和决定是否发布。并发数、修订次数和只读任务限制由提示词约定，费用上限请在服务商账户中设置。

## 6. Documentation

- OpenCode Agents: https://opencode.ai/docs/agents/
- Permissions: https://opencode.ai/docs/permissions/
- Models: https://opencode.ai/docs/models/
- Commands: https://opencode.ai/docs/commands/
- V1 migration: https://opencode.ai/docs/migrate-v1/
