# UQ-ATTR-01-r1 ver02｜第二批独立验证报告

日期：2026-12-16。任务书：`research/briefs/UQ-ATTR-01-r1-ver02.md` 及
其引用的 `research/briefs/UQ-ATTR-01-r1-verification-dev01.md`。
所有验证均为无量纲通用离散合成例；不是物理验证，不接入实际数据或求解器。

## 1. 分支与工作树核实（运行前）

命令与输出：

```text
git branch --show-current
agent/sciuq-updates

git status --short --branch
## agent/sciuq-updates
 M opencode.json
?? ai_research/runs/
?? docs/algorithms/
?? docs/verification/
?? examples/
?? research/
?? src/
?? tests/
```

既有修改/未跟踪路径均保留，未提交、推送或合并，未安装任何包。本批仅新增
任务书指定的三份文件：

- `docs/verification/UQ-ATTR-01-r1-ver02-reference.md`
- `tests/verification/test_uq_attr_01_r1_ver02.py`
- `docs/verification/UQ-ATTR-01-r1-ver02.md`

未修改任何旧文件、未改变测试收集、未隐藏/跳过/改写/删除既有测试。

## 2. 独立性、冻结顺序与先前接触披露

1. 在冻结推导前，仅读取两份盲题任务书（`UQ-ATTR-01-r1-ver02.md`、
   `UQ-ATTR-01-r1-verification-dev01.md`）以及执行任务书要求的分支/状态
   检查；未查看接口、源码、示例、基准、既有测试、原规格答案、其他推导或
   任何运行结果。
2. 独立完成全部整数/有理数推导、状态与九策略总损失矩阵，先保存并冻结
   `docs/verification/UQ-ATTR-01-r1-ver02-reference.md`。
3. 冻结之后才检查：`src/sciuq/__init__.py`、`src/sciuq/discrete.py`、
   `src/sciuq/decision.py`、`examples/uq_attr_01.py`、
   `benchmarks/study.example.json`、既有 `tests/verification/test_uq_attr_01_r1.py`，
   以及既有 `docs/verification/UQ-ATTR-01-r1-reference.md`、
   `docs/verification/UQ-ATTR-01-r1.md`、`docs/algorithms/UQ-ATTR-01-r1.md`
   （后三者仅用于了解既有范围与已知失败；未用于反推或修改本批冻结参照）。
4. 冻结参照后未再调整；测试文件写成后仅运行一次授权命令，失败后未改参照、
   未改判据、未改测试、未重跑。
5. 独立性局限：本验证模型与实现可能同属一个模型家族，不能排除共同建模偏差；
   推理与精确算术参照独立完成，但代理之间的一致不计为验证证据。新旧参照最终
   都源自同一两份公开盲题，并非外部独立来源。既有旧参照中已存在辅助表算术
   错误（见 §5）。结果只覆盖合成例的精确枚举，不构成物理有效性、实际覆盖或
   求解器验证。

## 3. 受测文件与可信性检查

实际受测/读取文件：

- 被测实现：`src/sciuq/discrete.py`、`src/sciuq/decision.py`
  （由测试文件导入 `Record`、`Sample`、`conditional`、`paired`、`paths`、
  `two_groups`、`decision`）。
- 测试文件：既有 `tests/verification/test_uq_attr_01_r1.py` 与新增
  `tests/verification/test_uq_attr_01_r1_ver02.py`。
- 新增测试还只读核对 `benchmarks/study.example.json` 的设计元数据
  （未改写基准）。
- 检查了实现接口与既有测试后确认：既有旧测试文件保留 21 项收集；其中
  `test_3_pre_evidence_and_four_cell_strategy_enumeration` 的辅助九策略表
  含已知算术错误（`123/200` 与后续 `83/200` 应为 `27/50` 与 `17/50`），
  属于旧验证文件错误，依任务书不得修改，保留收集并如实记录失败。其余实现
  接口与新增测试的可信性按冻结参照逐项检验。

## 4. 授权命令、环境与完整输出

仅执行一次（仓库根目录）：

```text
.venv/Scripts/python.exe -m pytest tests/verification
```

环境：Windows（win32），Python 3.13.0，pytest 9.2.0，pluggy 1.7.0，
rootdir `<repository-root>`。

完整命令输出：

```text
============================= test session starts =============================
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <repository-root>
collected 42 items

tests\verification\test_uq_attr_01_r1.py ...........F.........           [ 50%]
tests\verification\test_uq_attr_01_r1_ver02.py .....................     [100%]

================================== FAILURES ===================================
___________ test_3_pre_evidence_and_four_cell_strategy_enumeration ____________

    def test_3_pre_evidence_and_four_cell_strategy_enumeration():
        _, a2, b2, _ = build_records()
        out = decision("D", a2, b2, **decision_D())
        assert out["status"] == "ok"
        assert [h["rank"] for h in out["hypotheses"]] == ["between", "within"]
        assert out["current"]["risks"] == {
            "between": F(1, 2),
            "within": F(1, 2),
            "defer": F(3, 10),
        }
        assert out["current"]["risk"] == F(3, 10)
        assert out["current"]["action"] == "defer"
    
        # Direct four-cell joint enumeration P(H, label).
        cells = {
            ("H1", "A"): F(1, 4),
            ("H2", "A"): F(9, 20),
            ("H1", "B"): F(1, 4),
            ("H2", "B"): F(1, 20),
        }
        assert sum(cells.values()) == F(1)
        assert cells[("H1", "A")] + cells[("H2", "A")] == F(7, 10)
        assert cells[("H1", "B")] + cells[("H2", "B")] == F(3, 10)
    
        loss = {
            ("between", "H1"): F(0),
            ("between", "H2"): F(1),
            ("within", "H1"): F(1),
            ("within", "H2"): F(0),
            ("defer", "H1"): F(3, 10),
            ("defer", "H2"): F(3, 10),
        }
        actions = ("between", "within", "defer")
        expected = {
            (a, b): F(0)
            for a in actions
            for b in actions
        }
        for (h, label), mass in cells.items():
            for a in actions:
                for b in actions:
                    act = a if label == "A" else b
                    expected[(a, b)] += mass * loss[(act, h)]
        assert expected[("between", "between")] == F(1, 2)
        assert expected[("between", "within")] == F(7, 10)
>       assert expected[("between", "defer")] == F(123, 200)
E       assert Fraction(27, 50) == Fraction(123, 200)
E        +  where Fraction(123, 200) = F(123, 200)

tests\verification\test_uq_attr_01_r1.py:387: AssertionError
=========================== short test summary info ============================
FAILED tests/verification/test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration
======================== 1 failed, 41 passed in 0.18s =========================

Exit code: 1
```

## 5. 分文件可核查结果

| 文件 | 收集 | 通过 | 失败 | 跳过 | 未执行 |
|---|---:|---:|---:|---:|---:|
| `tests/verification/test_uq_attr_01_r1.py`（既有） | 21 | 20 | 1 | 0 | 0（收集项均执行） |
| `tests/verification/test_uq_attr_01_r1_ver02.py`（新增） | 21 | 21 | 0 | 0 | 0（收集项均执行） |
| **整体** | **42** | **41** | **1** | **0** | 0 |

- 退出状态：**1**。
- 未收集即未验证：两文件均已收集全部项；无跳过项。`tests/verification` 之外
  的套件（如开发单测、示例脚本运行、其他目录）未运行，不属于本次授权命令，
  记为未执行/未验证。
- 唯一失败：`tests/verification/test_uq_attr_01_r1.py::test_3_pre_evidence_and_four_cell_strategy_enumeration`
  （旧测试第 387 行）。失败原因为旧测试自身九策略辅助表算术错误：策略
  `(标签 A 报组间, 标签 B 暂缓)` 的精确四格损失为
  `(9/20)·1 + (1/4)(3/10) + (1/20)(3/10) = 9/20 + 3/40 + 3/200 = 27/50`，
  不是 `123/200`。旧参照还列有 `83/200`，正确值为
  `(1/4) + 3/40 + 3/200 = 17/50`（该断言因首个失败未到达）。该失败属于
  旧验证文件，不是本批实现失败；本批未修改旧文件、未重跑。
- 新增文件 21 项全部通过，分五组覆盖并逐项对照冻结参照：
  1. A1/A2/B2（7 项）：A1 名义值 10、状态 `nominal`、矩/标准差不可识别；
     A、B 组均值 21/2、29/2、方差 9/4；缺失 w 状态 `missing_weight`、
     总体为 `None`、有限包络 [9,17]、可行范围跨翻转时 `conditional`；
     使用六加权点直接累加一/二阶原点矩（不反推）核对 w=1/2 与 9/10 的
     均值、总方差、组内/组间、份额与排序；临界点精确代数恒等式
     `w=1/2±(1/8)√7`、`64w²−64w+9=0` 与区间探测；跨翻转可行区间不无条件
     排序；合成零总方差时 `shares=None`、`rank="tie"`。
  2. 配对与混杂（4 项）：按键 M2−M1 差值全为 1、均值 1、方差 0、方向
     `("A3","A2")`；保持原样本/顺序/质量/响应/输入撤销配对标识后状态
     `missing_or_ambiguous_key` 且差值与矩 `None`（单侧撤键同）；独立重排后
     按键差值与矩不变；同模型异工况及完全嵌套模型/工况均
     `no_common_condition`、不配对、不拆混杂。
  3. 决策 D（4 项）：由先验/似然独立构造四格联合概率
     (1/4,1/4,9/20,1/20)，先算按标签未归一化损失
     (9/20,1/4,21/100) 与 (1/20,1/4,9/100)，冻结九策略总损失矩阵并逐策略
     用四格联合直接枚举复核；最优策略唯一为标签 A 暂缓、标签 B 报组间较大，
     总损失 13/50，与实现标签动作、期望风险、EVSI 1/25、净值 1/50
     （成本 1/50，`consider=True`）一致；成本 1/25 净值 0
     （`consider=False`）；辅助平局例验证并列优先暂缓；缺先验/似然/损失
     均状态 `missing_evidence`、不补设，分别保留可识别量并令依赖输出为
     `None`。
  4. 非线性、无信息对照、先验变化（3 项）：先验均值组间方差 68/25 与
     平均权重 7/10 处组间方差 84/25 区分；无信息等概率标签后验等于先验、
     动作暂缓、EVSI=0、两成本下净值均为负且不推荐；仅改先验 P(H1)=4/5
     并保留原似然/成本/损失时，不取证最优报告为报组间较大（风险 1/5），
     完整更新 EVSI 3/500、净值 −7/500、不推荐。
  5. 两时点路径（3 项）：两条路径逐条取峰再平均 2 vs 逐点平均再取峰 1
     不等；十条路径逐条计数逐点覆盖 (9/10,9/10)、同时覆盖 4/5，不把逐点
     乘积 81/100 当同时覆盖；只读核对 `benchmarks/study.example.json`：
     T1 为 `ensemble`、M3-v1、series，F1 为 `planned`、M4-v1、field，
     Q5 target `observation`、Q6 target `physical`；调用 observation/physical
     返回 `unidentified` 及缺证，峰值/覆盖输出均为 `None`，不将合成路径
     当作 T1/F1 数据，不外推实际覆盖或网格间保证。

## 6. 未完成项与限制

- 旧文件 `tests/verification/test_uq_attr_01_r1.py` 的算术断言失败保持原样，
  因禁止修改旧文件和重跑而**未解决**；其正确的辅助策略值已在本报告与冻结
  参照中记录，但未写入旧文件。
- 未执行任何重试、额外测试命令、包安装、提交、推送或合并。
- T1/F1 仍为 `unidentified`：缺观测算子、测量误差、偏差、适用域及独立物理
  参考，未提供/未推断任何实际覆盖或网格间保证。
- 本次仅验证有限离散合成例的精确数值与状态；不涉及随机收敛、浮点稳定性、
  连续/高维支持、采样误差置信区间、求解器误差或物理有效性。通过数值测试
  不等于物理验证。
- 独立验证模型与实现可能共享模型家族偏差；未以代理一致替代独立证据。
