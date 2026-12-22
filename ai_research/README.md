# Optional AI research support

OpenCode uses eight roles and eight commands defined in [opencode.json](../opencode.json). Start with `/uq-study benchmarks/study.example.json` to map a synthetic study or use `/uq-auto` to advance an authorized goal. See the [setup guide](OPENCode_SETUP.md) and [local model checker](check_models.py).

Use `/uq-gemini` with a public or synthetic question for a second opinion from Gemini 4 Neon (`high`). Only `/uq-auto` and `/uq-review` may initiate this check without a specific request, for a material dispute that remains after review. The role has no tools. The project sets no token cap. Literature, verification and reviewer use the direct DeepSeek Flash endpoint.

The research scope spans civil fuel performance calculations across models, operating histories and outputs. The [offline inventory](plan_study.py) checks links between records and questions without model calls. Only public references and general synthetic examples are in scope for this phase. No agent is a scientific authority or a numerical runtime dependency. See [AGENTS.md](../AGENTS.md).

See the [role permissions and local checks](OPENCode_SETUP.md#5-permissions-and-scientific-gates) for output paths and automatic test commands. Use `/uq-smoke` for one specialist or `/uq-smoke all` for the six routine specialists. Both make model requests and skip Gemini. Use `/uq-smoke sciuq-crosscheck` to test Gemini specifically. The offline tests run with `python -m unittest discover -s ai_research`.
