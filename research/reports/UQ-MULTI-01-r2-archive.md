# UQ-MULTI-01-r2｜研究归档索引与运行摘要

2026-12-17 · `agent/sciuq-updates`。本页供不含本机绝对路径的工作副本使用。归档不代表科学验收或发布。按用户决定，前期 ATTR 事项已结题；历史记录保留，不再列入待办。

## 研究入口

- [批准的数学规格与八组判据](../specifications/UQ-MULTI-01-r2.md) · [授权与过程记录](../../ai_research/runs/UQ-MULTI-01-r2-dev01.md) · [综合报告](UQ-MULTI-01-r2-dev01.md)
- [解析实现](../../src/sciuq/multi.py) · [接口和使用示例](../../docs/algorithms/UQ-MULTI-01-r2-dev01.md) · [开发单测](../../tests/unit/test_uq_multi_01_r2.py)
- [初始解析参照](../../docs/verification/UQ-MULTI-01-r2-dev01-reference.md) · [验证测试](../../tests/verification/test_uq_multi_01_r2.py) · [首次技术审查](../reviews/UQ-MULTI-01-r2-dev01.md)
- [修正后补充判断](../../docs/verification/UQ-MULTI-01-r2-dev01-fix01-reference.md) · [回归测试](../../tests/verification/test_uq_multi_01_r2_fix01.py)

## 两轮实测摘要

Windows、Python 3.13.0、pytest 9.2.0、pluggy 1.7.0。各轮在仓库根目录分别执行 `.venv/Scripts/python.exe -m pytest tests/unit` 和 `.venv/Scripts/python.exe -m pytest tests/verification` 各一次。下表来自原运行记录，归档时没有重新执行。两轮不可累加。

| 修订 | 本题单测 | 本题验证 | 整个单测目录 | 整个验证目录 | 跳过 |
|---|---:|---:|---:|---:|---:|
| dev01 | 82/82 | 56/56 | 95/95，0.23 s | 97/98，退出 1，0.24 s | 0 |
| fix01 | 83/83 | 61/61 | 96/96，0.20 s | 102/103，退出 1，0.18 s | 0 |

修正范围：显式非零相关已排除独立分解，即使未声明完整输入律，也应先判 `INCOMPATIBLE`。没有给出相关信息或只给零相关时，不能推出独立性。复测覆盖四项状态对照及一个声明联合高斯的独立正例。初始参照与实际状态断言的差异见综合报告第 3 节。证据只涉及指定的二输入无量纲解析合成例，不代表实际抽样表现或物理适用性。

## 仅本地保存的原始材料

以下三份原件含本机用户目录，未纳入本次暂存清单。早期文档若链接到这些文件，外部副本请参阅本页摘要。摘要不替代原始日志。

- `docs/algorithms/UQ-MULTI-01-r2-dev01-fix01.md`
- `docs/verification/UQ-MULTI-01-r2-dev01.md`
- `docs/verification/UQ-MULTI-01-r2-dev01-fix01.md`
