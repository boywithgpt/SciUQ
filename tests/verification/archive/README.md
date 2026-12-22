# tests/verification/archive/

历史失败/废弃验证原件永久只读留档（`*.py.orig`），**不参与默认 pytest 收集，不运行，不修改任何字节**。
依据：`research/briefs/UQ-WORKFLOW-r2.md` §3。归档件仅作溯源证据；文件名以 `.orig` 结尾，
pytest 不会作为测试模块收集。

## 归档映射（UQ-WORKFLOW-r2）

| 原路径 | 归档路径 | 原运行结果 | 原失败原因 | 替代/当前保留测试 |
|---|---|---|---|---|
| `tests/verification/test_uq_attr_01_r1.py` | `tests/verification/archive/evidence_uq_attr_01_r1.py.orig` | 21 collected，20 passed，1 failed，退出码 1（`docs/verification/UQ-ATTR-01-r1.md`） | `test_3_pre_evidence_and_four_cell_strategy_enumeration` 中验证参照辅助枚举表算术错误：期望 `expected[("between","defer")] = Fraction(123,200)`，正确/实际为 `Fraction(27,50)` | `tests/verification/test_uq_attr_01_r1_ver02.py`（独立更正版，21/21 通过） |
| `tests/verification/test_uq_sample_01_r4.py` | `tests/verification/archive/evidence_uq_sample_01_r4.py.orig` | 13 tests，9 passed，4 failed（`docs/verification/UQ-SAMPLE-01-r4-dev01.md`、`docs/verification/UQ-SAMPLE-01-r4-ver04.md`） | 均为验证测试自身缺陷：① `test_group5_f4_and_independent_s_correction` 与 `test_group8_replay_j0r0_and_regression` 的事件指示辅助函数用 `int / int` 产生 float，与精确 `Fraction` 比较失败（如 `1/3` vs `0.3333333333333333`、`1/100` vs `0.01`）；② `test_group7a_b_removals_and_repetitions` 在 `planned=2` 重复计划中传入 `rnum=2`（批次索引合法范围 0..1），引发 `ValueError`；③ `test_group7e_unit_support_and_events` 对 M `unit="kg"` 的 `A.zero.J1` 期望 `INCOMPATIBLE`，实际按状态优先级为 `OUT_OF_SCOPE`（"not a conditional design"），期望过时 | `tests/verification/test_uq_sample_01_r4_ver03.py`（150/150 通过，独立承接首轮 r4 八组要求） |
| `tests/verification/evidence_uq_sample_01_r4_ver02.py.orig` | `tests/verification/archive/evidence_uq_sample_01_r4_ver02.py.orig` | 收集阶段 1 error，实际执行 0，退出码 1（`docs/verification/UQ-SAMPLE-01-r4-ver02.md`） | 旧件使用 `from sciuq import ...` 而未引导仓库根路径，在仓库根运行 pytest 时收集报 `ModuleNotFoundError: No module named 'sciuq'`；另有 m=2 网格定义误述、期望依赖被测输出等独立性问题 | `tests/verification/test_uq_sample_01_r4_ver03.py`（改用 `from src.sciuq import ...` 并加入仓库根路径，150/150 通过） |
| `tests/verification/test_uq_sample_01_r4_ver04.py` | `tests/verification/archive/evidence_uq_sample_01_r4_ver04.py.orig` | 8 tests，6 passed（A/C/D/F/G/H），2 failed（`docs/verification/UQ-SAMPLE-01-r4-ver04.md`） | 均为草稿期望缺陷：① `test_ver04_b_cross_plan_unit_mixed_and_controls` 对同计划单位 1 对照重复项 `pop.mean.zero.J1` 实际精确 `Fraction(0,1)`，草稿按 `int 0` 期望类型导致精确类型断言失败；② `test_ver04_e_deletions_c_variants_and_repeats` 对 S/C 删除整 B 时 `B.K.J1` 实际原因 `"empty group"`，草稿期望 `"planned rows absent"` | 基础 r4 回归由 `tests/verification/test_uq_sample_01_r4_ver03.py` 覆盖；ver04 新增 A–H 补证中的 B/E 草稿期望问题尚无通过替代件（待后续独立批准任务），本件按历史失败原样留档 |

## 明确未移动的 6 份稳定基线（保留在 `tests/verification/` 根目录原路径）

- `test_uq_attr_01_r1_ver02.py`
- `test_uq_multi_01_r2.py`
- `test_uq_multi_01_r2_fix01.py`
- `test_uq_sample_01_r2.py`
- `test_uq_sample_01_r3.py`
- `test_uq_sample_01_r4_ver03.py`

它们通过 `Path(__file__).resolve().parents[2]` 定位仓库根目录，移动会破坏相对路径；因此保持原路径不动。
归档仅做原样改名移动，未修改任何字节；归档件不得被编辑、重排或恢复为可收集测试。
