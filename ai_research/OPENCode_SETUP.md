# SciUQ OpenCode 科研集群 | Setup and operating guide

Status: project configuration prototype; local inference and permission behavior have not yet been tested.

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
| sciuq-reviewer | `openai/gpt-6.2-astra` | Independent read-only scientific review; identify blockers and unresolved evidence. |

Model IDs match the locally reported OpenCode v2.4.1 catalog as of 2026-12-15. This is catalog membership only, not tested inference. Actual subscriptions, API billing, authorization, tool support and access vary by provider/project. The local catalog checker checks the selected provider/model IDs. It never substitutes an unknown model automatically. No keys are stored here.

## 3. Local setup (Windows PowerShell)

After checking out the setup branch or merging its PR, open PowerShell in the SciUQ directory. Check versions and the model catalog:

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

The custom agents default to denying unlisted actions. Research and review roles are read-only; the literature role asks before web tools. The director may request permission to write research notes. Developer and verification roles may request permission for separate path sets and shell commands. Push and merge commands are explicitly denied by selected shell patterns and prohibited by instructions. Unknown MCP actions are denied in the project default policy.

These rules are not an OS security sandbox. Other installed configuration, built-in agents, shell capabilities, plugins and future software versions may affect enforcement. Use a clean public-data-only workspace, review shell commands individually, avoid auto-approval, and check permission behavior locally before granting access. Do not approve shell commands that circumvent file boundaries, expose secrets or publish changes. Do not run this cluster against sensitive research materials.

Research acceptance requires a human-approved mathematical specification, predefined acceptance criteria, independent verification and documented limitations. An AI review cannot authorize an algorithm release. The director's suggested concurrency and revision limits are prompt-level instructions, not a hard scheduler or API spending cap. Set budgets through the provider account and supervise runs.

## 6. Documentation

- OpenCode Agents: https://opencode.ai/docs/agents/
- Permissions: https://opencode.ai/docs/permissions/
- Models: https://opencode.ai/docs/models/
- Commands: https://opencode.ai/docs/commands/
- V1 migration: https://opencode.ai/docs/migrate-v1/
