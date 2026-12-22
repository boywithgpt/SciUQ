# UQ-REVIEW-ROUTING-r2｜项目级分流配置

2026-12-21 · 用户同意分级方案并明确要求在写权限更新后完成配置。已查 `git branch --show-current` 与 `git status --short --branch`：`codex/research/uq-sample-01`，配置、权限测试和研究资料已有本地改动。根配置与角色表均已允许负责人编辑根目录 `opencode.json`。

仅定点更新 `agents.sciuq-director.system`、`agents.sciuq-literature.description/system`、`agents.sciuq-reviewer.system`、`commands.uq-review.description/template`，同步[派单说明](../../research/briefs/UQ-REVIEW-ROUTING-r2.md)及[研究入口](../../research/reports/README.md)。保留既有文件改动、八角色模型绑定、工具权限、步数、命令归属、独立验证与人工验收要求。未改代码或测试，不以整文件还原覆盖用户修改。

DOC-CHECK 使用现有 DeepSeek 文献角色；DELTA 与 FULL 分范围、不自动改 GPT 推理档。没有可供本会话核实普通档的模型目录工具，不猜变体、不更改全局审稿模型。未实际调用三档进行连通性或费用对比，不能量化节省额度。无科研执行或发布。

## 离线检查结果

验证角色执行一次 `.venv/Scripts/python.exe -m pytest ai_research`，Python 3.13.0、pytest 9.2.0，34 项通过，耗时 1.77 秒（模型配置 19、权限 8、研究清单 7）。未重试。验证者检查时 r2 说明尚未落盘；完成后负责人核对 `opencode.json:211` 的路径并直接读取了该文件，当前工作树引用有效。`ai_research/OPENCode_SETUP.md` §4 的旧命令概述未同步，详细分流以 [r2 说明](../../research/briefs/UQ-REVIEW-ROUTING-r2.md) 为准。

现有离线测试未覆盖提示词路由、实际模型调用或新会话加载。DOC-CHECK 禁用检索是该任务的提示词要求，不是移除文献角色的网络权限。
