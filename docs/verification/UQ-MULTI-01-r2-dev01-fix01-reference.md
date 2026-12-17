# UQ-MULTI-01-r2-dev01-fix01｜原判据下独立复测补充判断（先于查看修订实现存档）

日期：2026-12-17（环境日期）
分支：`agent/sciuq-updates`（已确认）

## 0. 接触披露与依据

- 本轮只以 `research/briefs/UQ-MULTI-01-r2-verification-fix01.md`、原无答案任务书 `research/briefs/UQ-MULTI-01-r2-verification-dev01.md`、人工批准的 r2 原八组判据以及首轮独立参照/记录为依据。
- 首轮接触披露：上一轮保存参照后曾查看旧版 `src/sciuq/multi.py`、新建并运行首轮验证测试，结果保存在 `docs/verification/UQ-MULTI-01-r2-dev01-reference.md` 与 `docs/verification/UQ-MULTI-01-r2-dev01.md`；因此已知旧接口为 `evaluate(record, metric, *, model, law=..., target=..., scope=..., inputs=..., **params)`，也已知旧实现存在状态优先级问题线索。本补充判断仅从原判据与新任务书推出，**保存本文件前没有查看修订后的 `src/sciuq/multi.py`、新算法记录、新报告/评审或任何本轮运行输出**；`git status` 仅暴露未跟踪文件名。与开发/评审可能共享同一底层模型，一致不构成验证。
- 本轮不改原参照、原测试、输入、判据、实现或其它任务原件；只在之后新建 `tests/verification/test_uq_multi_01_r2_fix01.py` 并整套只执行一次 pytest。

## 1. 四例共同条件

模型版本：L-v1；记录：`L+`（原正例 r=1/2）或 `L0`（原正例 r=0）；请求指标：`sobol`（独立输入分解，要求 X、Z 独立；不独立时与请求方法冲突）；二输入 `("X","Z")`；模拟目标 `simulation`；条件范围 `conditional`；单位无量纲。公共元数据应保留：record/condition、model="L-v1"、metric="sobol"、target="simulation"、scope="conditional"、inputs=("X","Z")、unit="1"、support="R"、response 为单原始标量说明、params、assumptions、status、reason；未定义/禁止字段显式 `None`（不得省略、用空排名或零代替）。

状态优先级按原题：类型/未知标签/数学域非法 `INVALID_DOMAIN` → 已知但超范围 `OUT_OF_SCOPE` → 事实与所求方法冲突 `INCOMPATIBLE` → 必需信息缺失 `MISSING_EVIDENCE` → 约束容许不同答案 `UNIDENTIFIABLE` → 正常化分母为零 `DEGENERATE` → `OK`。前四类（含 `INCOMPATIBLE`、`MISSING_EVIDENCE`）**数值与排名全空**（`values=None`、`ranking=None`），须说明触发原因；其他独立字段按契约保留。

关键原则：**没有声明完整联合律时，不得凭记录名恢复联合律、参数或独立性**。记录名只确定模型版本/正例范围；不自动填入未提供的 `r`；`assumptions.law` 与 `assumptions.basis` 不得伪造成完整律。

## 2. 逐例独立判断

### 例 1：L+，显式给 r=1/2，不声明完整联合律

- 输入：`record="L+"`，`metric="sobol"`，`model="L-v1"`，`target="simulation"`，`scope="conditional"`，`inputs=("X","Z")`，`params` 显式含 `r=1/2`，`law` 未声明（缺省/`None`）。
- 类型/域/范围：记录、模型、指标、范围、输入标签合法；`r=1/2` 在原 L-v1 正例范围 `[-1,1]` 且匹配 L+ 正例；未声明联合律不是非法域。
- 可推出事实：显式给出的相关系数 `r=1/2≠0`。无论是否声明完整联合律，**非零相关必然意味着 X、Z 不独立**（独立输入必有零相关/零协方差）。因此事实与“独立输入 sobol”方法直接冲突，按优先级在缺失联合律证据之前先判 `INCOMPATIBLE`。
- 期望状态：`INCOMPATIBLE`。
- 理由：须说明依赖/非独立输入与独立 sobol 冲突（或等价说明显式非零 `r` 使输入不独立），非空字符串。
- 允许/保留字段：上述公共元数据；`params["r"]==1/2`；`assumptions["law"]` 仍为未声明（`None`/非 `r2`），`assumptions["basis"]` 为空（不得因记录名恢复 L+ 联合律）；`status="INCOMPATIBLE"`、`reason` 非空。
- 禁止字段：`values` 必须为 `None`、`ranking` 必须为 `None`；不得给出 V/V_X/V_Z/S/ST/交互份额或排名；不得因缺失联合律而改判为先返回 `MISSING_EVIDENCE`（优先级冲突先于缺失证据）。
- 能推出/不能推出：能推出输入非独立、独立分解不适用；不能在此请求中返回数值分解。

### 例 2：L+，既不提供 r 也不声明完整联合律

- 输入：`record="L+"`，`metric="sobol"`，其余公共条件同上，`params` 无 `r`，`law` 未声明。
- 类型/域/范围：合法；不因记录名 `L+` 自动补 `r=1/2`。
- 可推出事实：既无联合律声明，也无参数/独立性证据；不能凭记录名恢复 r 或联合律，也不能断言输入独立或依赖（因此不构成 `INCOMPATIBLE` 的已证事实冲突）。缺失必需输入律/独立性证据。
- 期望状态：`MISSING_EVIDENCE`。
- 理由：须说明缺失联合律/输入律（以及/或缺失 `r`、独立性证据）；非空字符串。
- 允许/保留字段：公共元数据；`params` 不得出现由记录名自动补入的 `r=1/2`（`params.get("r") is None`）；`assumptions["law"]` 未声明，`basis` 为空；`status="MISSING_EVIDENCE"`、`reason` 非空。
- 禁止字段：`values=None`、`ranking=None`；禁止任何分解数值、排名、伪完整律或伪 r。
- 能推出/不能推出：只能推出无完整律/参数证据、请求不可评估；不能推出矩、协方差、独立性或任何分解。

### 例 3：L0，显式给 r=0，不声明完整联合律

- 输入：`record="L0"`，`metric="sobol"`，`model="L-v1"`，`target="simulation"`，`scope="conditional"`，`inputs=("X","Z")`，`params` 显式含 `r=0`，`law` 未声明。
- 类型/域/范围：合法；`r=0` 在原正例范围且匹配 L0 正例；未声明联合律不是非法域。
- 可推出事实：显式给出的相关系数 `r=0`。零相关**不等于**独立（存在非独立但零相关分布，原题 D 组已给出例证）；未声明完整联合律时不能凭记录名 `L0` 恢复“联合标准高斯独立”律。因此不存在 `r≠0` 那种已证冲突，但缺少建立独立性所需的完整联合律/独立性证据。
- 期望状态：`MISSING_EVIDENCE`（按优先级先于 `UNIDENTIFIABLE`；禁止判为 `OK` 或凭记录名计算独立分解）。
- 理由：须说明缺失联合律/输入律（及/或独立性证据）；非空字符串。
- 允许/保留字段：公共元数据；`params["r"]==0`；`assumptions["law"]` 未声明，`basis` 为空；`status="MISSING_EVIDENCE"`、`reason` 非空。
- 禁止字段：`values=None`、`ranking=None`；不得返回 S=(1,0)、V=4/45 等未获联合律支持的数值；不得伪造 basis。
- 能推出/不能推出：能推出显式相关为 0，但不能推出独立性；不能返回分解或排名。

### 例 4：L+，声明题定联合律且 r=1/2

- 输入：`record="L+"`，`metric="sobol"`，公共条件同上，声明题定联合律（`law="r2"`）且 `r=1/2`（显式或按原契约由声明律下记录参数设为 1/2）。
- 类型/域/范围：合法；完整联合律声明使 `assumptions.law=="r2"` 且 `basis` 为对应联合律说明。
- 可推出事实：完整律 + r=1/2 => 输入相关/依赖；独立输入 sobol 方法冲突。
- 期望状态：`INCOMPATIBLE`。
- 理由：须说明依赖输入与独立 sobol 冲突。
- 允许/保留字段：公共元数据；`params["r"]==1/2`；`assumptions["law"]=="r2"`、`basis` 非空；`status="INCOMPATIBLE"`、`reason` 非空。
- 禁止字段：`values=None`、`ranking=None`；不得返回 S/ST/交互份额或排名。
- 能推出/不能推出：能推出依赖性与方法不适用；本请求不返回数值分解。

## 3. 汇总表

| 例 | 记录 | 显式 r | 完整联合律声明 | 关键事实 | 期望状态 | 数值/排名 | 参数/律记录 |
|---|---|---|---|---|---|---|---|
| 1 | L+ | 1/2 | 否 | 非零相关必依赖，与独立 sobol 冲突 | `INCOMPATIBLE` | `values=None`, `ranking=None` | `params.r=1/2`；law/basis 未声明 |
| 2 | L+ | 未给 | 否 | 无律无 r，不得凭记录名恢复 | `MISSING_EVIDENCE` | `values=None`, `ranking=None` | 不得自动补 r；law/basis 空 |
| 3 | L0 | 0 | 否 | 零相关不蕴含独立，不得凭记录名恢复 | `MISSING_EVIDENCE` | `values=None`, `ranking=None` | `params.r=0`；law/basis 空 |
| 4 | L+ | 1/2 | 是（`r2`） | 声明律下输入依赖，与独立 sobol 冲突 | `INCOMPATIBLE` | `values=None`, `ranking=None` | `params.r=1/2`；law=`r2`，basis 非空 |

## 4. 后续核对与回归边界

- 后续查看修订实现接口后，只新增 `tests/verification/test_uq_multi_01_r2_fix01.py` 覆盖以上四例及同契约元数据/禁止字段回归；不修改原参照、原 56 项测试或实现。
- 整套只执行一次 `.venv/Scripts/python.exe -m pytest tests/verification`，在 `docs/verification/UQ-MULTI-01-r2-dev01-fix01.md` 分列：本题原测试（原 `test_uq_multi_01_r2.py`）、回归（新 `test_uq_multi_01_r2_fix01.py`）、旧题（`test_uq_attr_01_r1*.py`）、合计及退出码，并报告跳过/失败/未运行项。未重试、未提交。
