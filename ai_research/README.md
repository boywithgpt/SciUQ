# Optional AI research support

OpenCode uses seven research roles and six commands defined in [opencode.json](../opencode.json). Start a project goal with `/uq-auto`. See the [setup guide](OPENCode_SETUP.md) and [local model checker](check_models.py).

No agent is a scientific authority or a runtime dependency. The initial scope is general-purpose mathematical research using public synthetic benchmarks. AI may draft research tasks and code; mathematical specifications, independent numerical verification and human review govern acceptance. See [AGENTS.md](../AGENTS.md).

See the [role permissions and local checks](OPENCode_SETUP.md#5-permissions-and-scientific-gates) for output paths and automatic test commands. Use `/uq-smoke` for one specialist or `/uq-smoke all` for all six. Both make model requests. The offline tests run with `python -m unittest discover -s ai_research`.
