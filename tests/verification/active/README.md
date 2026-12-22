# tests/verification/active/

本目录仅放**当前正在推进的、已获人工批准的独立验证测试**（轻量表驱动 L2，建议约 100–300 行）。

- 依据：`research/briefs/UQ-WORKFLOW-r2.md` §3（测试目录物理分层）。
- 允许命令（一次执行，不筛选、不重试）：
  `.venv/Scripts/python.exe -m pytest tests/verification/active`
- 执行前先完成 0-token 静态检查：
  `.venv/Scripts/python.exe -m compileall -q tests/verification/active`
- 盲验遵循“隔答案不隔定义”：若主卡 §1 缺失接口类型、返回语义或验收判据，须未明即停并回报缺口，不猜测执行。
- 运行前须逐项自核变量绑定、导入、契约类型及 §1 全部测试表/子例零缺测；独立子项宜分函数或用 `parametrize`/`subTest`，避免首个断言短路掩盖后续独立检查。
- 只收录经批准的验证任务；测试应从 `docs/verification/<ID>.md` 上半区的独立参照推导期望，
  不使用实现内部结果或旧测试作为期望神谕，不放宽阈值；失败与未到达断言原样记录。
- 历史失败/废弃原件不放在此处，永久只读留档见 `tests/verification/archive/`。
- 已通过的稳定回归基线保留在 `tests/verification/` 根目录原路径（依赖
  `Path(__file__).resolve().parents[2]`），不移动、不复制到本目录。
- 通过数值测试不代表物理有效性或科学验收。
