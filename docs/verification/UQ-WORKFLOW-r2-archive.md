# UQ-WORKFLOW-r2｜测试目录物理分层归档记录

日期：2026-12-22。依据 `research/briefs/UQ-WORKFLOW-r2.md` §3 及用户明确同意执行测试目录物理分层。本记录仅记录归档、文件核对与两次验证命令；不修改实现、判据、容差或 `ai_research/` 下任何 `.py` 文件，不安装、不提交、不推送、不合并。

## 1. 分支与执行前状态

```text
$ git branch --show-current
codex/research/uq-sample-01

$ git status --short --branch
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
 M ai_research/OPENCode_SETUP.md
 M ai_research/README.md
 M ai_research/check_models.py
 D ai_research/runs/UQ-ATTR-ROADMAP-r1.md
 M ai_research/test_check_models.py
 M ai_research/test_permissions.py
 M opencode.json
 D research/briefs/UQ-ATTR-ROADMAP-r1.md
 D research/reports/UQ-ATTR-01-r1.md
 D research/reports/UQ-ATTR-ROADMAP-r1.md
 D research/reports/UQ-MULTI-01-r1.md
?? ai_research/runs/UQ-INDEX-01-r1.md
?? ai_research/runs/UQ-REVIEW-ROUTING-r1.md
?? ai_research/runs/UQ-REVIEW-ROUTING-r2.md
?? ai_research/runs/UQ-SAMPLE-01-r4-dev01.md
?? ai_research/runs/UQ-SAMPLE-01-r4-ver02.md
?? ai_research/runs/UQ-SAMPLE-01-r4-ver03.md
?? ai_research/runs/UQ-SAMPLE-01-r4-ver04-exec01.md
?? ai_research/runs/UQ-SAMPLE-01-r4-ver04-exec02.md
?? ai_research/runs/UQ-SAMPLE-01-r4-ver04.md
?? ai_research/runs/UQ-WORKFLOW-r1.md
?? ai_research/runs/archive/
?? docs/algorithms/UQ-SAMPLE-01-r4-dev01.md
?? docs/verification/UQ-SAMPLE-01-r4-dev01-reference.md
?? docs/verification/UQ-SAMPLE-01-r4-dev01.md
?? docs/verification/UQ-SAMPLE-01-r4-ver02-reference.md
?? docs/verification/UQ-SAMPLE-01-r4-ver02.md
?? docs/verification/UQ-SAMPLE-01-r4-ver03-reference.md
?? docs/verification/UQ-SAMPLE-01-r4-ver03.md
?? docs/verification/UQ-SAMPLE-01-r4-ver04-reference.md
?? docs/verification/UQ-SAMPLE-01-r4-ver04.md
?? research/briefs/UQ-REVIEW-ROUTING-r1.md
?? research/briefs/UQ-REVIEW-ROUTING-r2.md
?? research/briefs/UQ-SAMPLE-01-r4-inputs.md
?? research/briefs/UQ-SAMPLE-01-r4-ver02.md
?? research/briefs/UQ-SAMPLE-01-r4-ver03.md
?? research/briefs/UQ-SAMPLE-01-r4-ver04.md
?? research/briefs/UQ-SAMPLE-01-r4-verification-dev01.md
?? research/briefs/UQ-WORKFLOW-CARD-r1.md
?? research/briefs/UQ-WORKFLOW-CARD-r2.md
?? research/briefs/UQ-WORKFLOW-r1.md
?? research/briefs/UQ-WORKFLOW-r2.md
?? research/briefs/archive/
?? research/reports/README.md
?? research/reports/UQ-SAMPLE-01-r4-dev01.md
?? research/reports/UQ-SAMPLE-01-r4-ver02.md
?? research/reports/UQ-SAMPLE-01-r4-ver03.md
?? research/reports/UQ-SAMPLE-01-r4-ver04-exec01.md
?? research/reports/UQ-SAMPLE-01-r4-ver04-exec02.md
?? research/reports/UQ-SAMPLE-01-r4-ver04.md
?? research/reports/archive/
?? research/reviews/UQ-SAMPLE-01-r4-dev01.md
?? research/reviews/UQ-SAMPLE-01-r4-ver03.md
?? research/reviews/UQ-SAMPLE-01-r4-ver04-exec01.md
?? research/reviews/UQ-SAMPLE-01-r4-ver04-exec02.md
?? research/specifications/UQ-SAMPLE-01-r4-ver02.md
?? research/specifications/UQ-SAMPLE-01-r4-ver03.md
?? research/specifications/UQ-SAMPLE-01-r4-ver04.md
?? src/sciuq/sample_r4.py
?? tests/unit/test_uq_sample_01_r4.py
?? tests/verification/evidence_uq_sample_01_r4_ver02.py.orig
?? tests/verification/test_uq_sample_01_r4.py
?? tests/verification/test_uq_sample_01_r4_ver03.py
?? tests/verification/test_uq_sample_01_r4_ver04.py
```

执行前 `tests/verification/` 根目录共 10 个文件（另含既有 `__pycache__/`）：

| 文件 | 字节数 | SHA-256 | Git 状态 |
|---|---:|---|---|
| `evidence_uq_sample_01_r4_ver02.py.orig` | 110233 | `4902C17549BD58522EB424D7B923EF6CDA797800BFF5F1D8D56C5B9F413BC711` | untracked |
| `test_uq_attr_01_r1.py` | 20937 | `579103C7857E238D238919BB51763AAAD1DB06D8DCF68B34AC37D158D218991E` | tracked |
| `test_uq_attr_01_r1_ver02.py` | 27601 | `249C8B04F0667797660F2B3F3106A91FB026ECA595B7638CF11EF2B83105AA9E` | tracked |
| `test_uq_multi_01_r2.py` | 30977 | `D1A651D0EAAC2C7F880901A3028E6CC3A3AE467BDBBD87186C5C39D26A97388C` | tracked |
| `test_uq_multi_01_r2_fix01.py` | 4324 | `1A385EDC89BF6618AEC8A898ECF586DB7F8CF937A7761388681FCBEF128619F7` | tracked |
| `test_uq_sample_01_r2.py` | 90116 | `6E9DB0434DAFE4813BB8D8A46D2D67AD7FFCF22E893BE1BC389BC40CF41D6951` | tracked |
| `test_uq_sample_01_r3.py` | 82358 | `338301B56D443B26E5CB6DBE1C55B0382E6AE51BE28EB0D94F02C9C6E5D835C1` | tracked |
| `test_uq_sample_01_r4.py` | 88866 | `661C69C602091C8C3D2709E21AAFDEC31F3267CACE8966F9A463FF040C942A29` | untracked |
| `test_uq_sample_01_r4_ver03.py` | 170481 | `70767EB8E3C13E98D8CB317A476A54F5ED182624D532D6A4A708C8E9B26A8132` | untracked |
| `test_uq_sample_01_r4_ver04.py` | 93618 | `FDF450D03977A9CA45942322D09BAF63239593B6BE08C5E7E11D154922B4E19A` | untracked |

## 2. 新建目录说明

- `tests/verification/active/README.md`：说明仅放已批准、当前推进的轻量表驱动 L2 验证测试；列出允许命令、`py_compile` 静态检查与不修改归档规则。
- `tests/verification/archive/README.md`：列明 4 份历史失败件的原路径、归档路径、原失败原因、替代/保留测试，以及 6 份未移动稳定基线清单。

## 3. 归档映射与移动操作

按顺序使用 PowerShell `Move-Item` 原样改名移动（未重抄、未编辑内容；移动命令返回无输出）。移动后确认哈希与移动前一致（字节无损）：

| 原路径 | 归档路径 | 原失败原因（证据位置） | 替代/保留测试 | 移动前/后 SHA-256（一致） |
|---|---|---|---|---|
| `tests/verification/test_uq_attr_01_r1.py` | `tests/verification/archive/evidence_uq_attr_01_r1.py.orig` | 21 collected / 20 pass / 1 fail；`test_3_pre_evidence_and_four_cell_strategy_enumeration` 验证参照辅助枚举表算术错误：期望 `Fraction(123,200)`，实际/正确 `Fraction(27,50)`（`docs/verification/UQ-ATTR-01-r1.md`） | `tests/verification/test_uq_attr_01_r1_ver02.py`（21/21 通过） | `579103C7857E238D238919BB51763AAAD1DB06D8DCF68B34AC37D158D218991E` / `579103C7857E238D238919BB51763AAAD1DB06D8DCF68B34AC37D158D218991E` |
| `tests/verification/test_uq_sample_01_r4.py` | `tests/verification/archive/evidence_uq_sample_01_r4.py.orig` | 13 tests / 9 pass / 4 fail：group5 与 group8 事件指示辅助函数 `int/int` 产生 float 与精确 `Fraction` 比较失败；group7a 在 `planned=2` 中传入 `rnum=2` 致 `ValueError`；group7e 对 M `unit="kg"` 的 `A.zero.J1` 期望 `INCOMPATIBLE` 实际 `OUT_OF_SCOPE`（`docs/verification/UQ-SAMPLE-01-r4-dev01.md`、`UQ-SAMPLE-01-r4-ver04.md`） | `tests/verification/test_uq_sample_01_r4_ver03.py`（150/150 通过） | `661C69C602091C8C3D2709E21AAFDEC31F3267CACE8966F9A463FF040C942A29` / `661C69C602091C8C3D2709E21AAFDEC31F3267CACE8966F9A463FF040C942A29` |
| `tests/verification/evidence_uq_sample_01_r4_ver02.py.orig` | `tests/verification/archive/evidence_uq_sample_01_r4_ver02.py.orig` | 收集阶段 1 error，执行 0；旧件 `from sciuq import ...` 未加入仓库根路径导致 `ModuleNotFoundError: No module named 'sciuq'`；另有 m=2 网格误述与独立性缺陷（`docs/verification/UQ-SAMPLE-01-r4-ver02.md`） | `tests/verification/test_uq_sample_01_r4_ver03.py`（改用 `from src.sciuq import ...`，150/150 通过） | `4902C17549BD58522EB424D7B923EF6CDA797800BFF5F1D8D56C5B9F413BC711` / `4902C17549BD58522EB424D7B923EF6CDA797800BFF5F1D8D56C5B9F413BC711` |
| `tests/verification/test_uq_sample_01_r4_ver04.py` | `tests/verification/archive/evidence_uq_sample_01_r4_ver04.py.orig` | 8 tests / 6 pass（A/C/D/F/G/H） / 2 fail：test B 草稿按 `int 0` 期望类型与精确 `Fraction(0,1)` 比较失败；test E 对删除整 B 时 `B.K.J1` 实际原因 `"empty group"`，草稿期望 `"planned rows absent"`（`docs/verification/UQ-SAMPLE-01-r4-ver04.md`） | 基础 r4 回归由 `tests/verification/test_uq_sample_01_r4_ver03.py` 覆盖；ver04 A–H 新增补证中 B/E 草稿期望问题尚无通过替代件，待后续独立批准任务 | `FDF450D03977A9CA45942322D09BAF63239593B6BE08C5E7E11D154922B4E19A` / `FDF450D03977A9CA45942322D09BAF63239593B6BE08C5E7E11D154922B4E19A` |

说明：`tests/verification/test_uq_attr_01_r1.py` 原为 Git 跟踪文件，移动后 `git status` 显示工作树 `D tests/verification/test_uq_attr_01_r1.py` 与未跟踪 `tests/verification/archive/`；未 `git add`、未提交。移动命令未被权限阻断（`Move-Item` 执行完成，随后文件存在性与哈希已核对）。

### 3.1 移动后文件核对

`tests/verification/` 根目录（仅剩 6 份已通过基线，SHA-256 与移动前一致）：

```text
test_uq_attr_01_r1_ver02.py  27601  249C8B04F0667797660F2B3F3106A91FB026ECA595B7638CF11EF2B83105AA9E
test_uq_multi_01_r2.py  30977  D1A651D0EAAC2C7F880901A3028E6CC3A3AE467BDBBD87186C5C39D26A97388C
test_uq_multi_01_r2_fix01.py  4324  1A385EDC89BF6618AEC8A898ECF586DB7F8CF937A7761388681FCBEF128619F7
test_uq_sample_01_r2.py  90116  6E9DB0434DAFE4813BB8D8A46D2D67AD7FFCF22E893BE1BC389BC40CF41D6951
test_uq_sample_01_r3.py  82358  338301B56D443B26E5CB6DBE1C55B0382E6AE51BE28EB0D94F02C9C6E5D835C1
test_uq_sample_01_r4_ver03.py  170481  70767EB8E3C13E98D8CB317A476A54F5ED182624D532D6A4A708C8E9B26A8132
```

`tests/verification/archive/`：

```text
evidence_uq_attr_01_r1.py.orig  20937  579103C7857E238D238919BB51763AAAD1DB06D8DCF68B34AC37D158D218991E
evidence_uq_sample_01_r4.py.orig  88866  661C69C602091C8C3D2709E21AAFDEC31F3267CACE8966F9A463FF040C942A29
evidence_uq_sample_01_r4_ver02.py.orig  110233  4902C17549BD58522EB424D7B923EF6CDA797800BFF5F1D8D56C5B9F413BC711
evidence_uq_sample_01_r4_ver04.py.orig  93618  FDF450D03977A9CA45942322D09BAF63239593B6BE08C5E7E11D154922B4E19A
README.md  3928  B5182339CD400F9A597209167161FB892C5E09652CCFF9B42794FD19A4B634AB
```

`tests/verification/active/`：`README.md`（无测试文件）。

移动后限定范围状态：

```text
$ git status --short --branch -- tests/verification
## codex/research/uq-sample-01...origin/codex/research/uq-sample-01
 D tests/verification/test_uq_attr_01_r1.py
?? tests/verification/active/
?? tests/verification/archive/
?? tests/verification/test_uq_sample_01_r4_ver03.py
```

（`test_uq_sample_01_r4_ver03.py` 在本任务之前即已为未跟踪文件，本任务未修改。）

## 4. 实际命令输出与退出状态

### 4.1 `tests/verification` 基线回归（移动确认后仅执行一次）

执行目录：`<REPO_ROOT>`
命令：`.venv/Scripts/python.exe -m pytest tests/verification`
环境：platform `win32`，Python `3.13.0`，pytest `9.2.0`，pluggy `1.7.0`，rootdir `<REPO_ROOT>`。
退出码来源：PowerShell `$LASTEXITCODE` 捕获，`PYTEST_EXIT=0`。
实际输出：

```text
============================= test session starts =============================
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <REPO_ROOT>
collected 272 items

tests\verification\test_uq_attr_01_r1_ver02.py .....................     [  7%]
tests\verification\test_uq_multi_01_r2.py .............................. [ 18%]
..........................                                               [ 28%]
tests\verification\test_uq_multi_01_r2_fix01.py .....                    [ 30%]
tests\verification\test_uq_sample_01_r2.py ............................. [ 40%]
...                                                                      [ 41%]
tests\verification\test_uq_sample_01_r3.py ........                      [ 44%]
tests\verification\test_uq_sample_01_r4_ver03.py ....................... [ 53%]
........................................................................ [ 79%]
.......................................................                  [100%]

============================ 272 passed in 22.00s =============================
PYTEST_EXIT=0
```

结果：272 collected，272 passed，0 failed，0 skipped，退出码 0；与预期 272/272 一致。

### 4.2 `ai_research` 配置测试（仅执行一次）

执行目录：`<REPO_ROOT>`
命令：`.venv/Scripts/python.exe -m pytest ai_research`
环境：同上（Python 3.13.0，pytest 9.2.0，pluggy 1.7.0）。
退出码来源：PowerShell `$LASTEXITCODE` 捕获，`PYTEST_EXIT=1`。
实际输出：

```text
============================= test session starts =============================
platform win32 -- Python 3.13.0, pytest-9.2.0, pluggy-1.7.0
rootdir: <REPO_ROOT>
collected 34 items

ai_research\test_check_models.py FF.........F.FF....                     [ 55%]
ai_research\test_permissions.py ........                                 [ 79%]
ai_research\test_plan_study.py .......                                   [100%]

================================== FAILURES ===================================
____________ ModelChecks.test_crosscheck_uses_native_high_variant _____________

self = <test_check_models.ModelChecks testMethod=test_crosscheck_uses_native_high_variant>

    def test_crosscheck_uses_native_high_variant(self):
        binding = {"providerID": "google", "model": "gemini-4-neon", "variant": "high"}
        self.agents["sciuq-crosscheck"]["model"] = binding
>       self.check()

ai_research\test_check_models.py:141: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
ai_research\test_check_models.py:61: in check
    self.assertEqual(code == 0, success, output.getvalue())
E   AssertionError: False != True : default: deepseek/deepseek-flash
E   sciuq-director: deepseek/deepseek-flash#high
E   sciuq-literature: deepseek/deepseek-flash
E   sciuq-mathematics: openai/gpt-6.2-sol#high
E   sciuq-statistics: openai/gpt-6.2-sol#high
E   sciuq-developer: openai/gpt-6.3-astra
E   sciuq-verification: deepseek/deepseek-flash#high
E   usage: check_models.py [-h] [--catalog CATALOG | --standalone] [--apply]
E                          [--fallback FALLBACK]
E   check_models.py: error: sciuq-reviewer: Gemini is reserved for sciuq-crosscheck
_______ ModelChecks.test_custom_models_are_preserved_with_ansi_catalog ________

self = <test_check_models.ModelChecks testMethod=test_custom_models_are_preserved_with_ansi_catalog>

    def test_custom_models_are_preserved_with_ansi_catalog(self):
        self.config["model"] = "sample/top"
        self.agents["sciuq-developer"]["model"] = "sample/custom#high"
        self.agents["sciuq-statistics"]["model"] = {
            "providerID": "sample", "model": "custom", "variant": "low"
        }
>       self.check("--apply")

ai_research\test_check_models.py:77: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
ai_research\test_check_models.py:61: in check
    self.assertEqual(code == 0, success, output.getvalue())
E   AssertionError: False != True : default: sample/top
E   sciuq-director: deepseek/deepseek-flash#high
E   sciuq-literature: deepseek/deepseek-flash
E   sciuq-mathematics: openai/gpt-6.2-sol#high
E   sciuq-statistics: sample/custom#low
E   sciuq-developer: sample/custom#high
E   sciuq-verification: deepseek/deepseek-flash#high
E   usage: check_models.py [-h] [--catalog CATALOG | --standalone] [--apply]
E                          [--fallback FALLBACK]
E   check_models.py: error: sciuq-reviewer: Gemini is reserved for sciuq-crosscheck
______________________ ModelChecks.test_project_defaults ______________________

self = <test_check_models.ModelChecks testMethod=test_project_defaults>

    def test_project_defaults(self):
        expected = {
            "sciuq-director": "openai/gpt-6.3-astra#high",
            "sciuq-literature": "deepseek/deepseek-flash",
            "sciuq-mathematics": "openai/gpt-6.2-sol#xhigh",
            "sciuq-statistics": "openai/gpt-6.2-sol#high",
            "sciuq-developer": "openai/gpt-6.3-astra#high",
            "sciuq-verification": "deepseek/deepseek-flash#high",
            "sciuq-reviewer": "openai/gpt-6.2-astra#high",
            "sciuq-crosscheck": "google/gemini-4-neon#high",
        }
>       self.assertEqual({name: agent["model"] for name, agent in self.agents.items()}, expected)
E       AssertionError: {'sciuq-director': 'deepseek/deepseek-flash#high', 'sciuq-lit[319 chars]igh'} != {'sciuq-director': 'openai/gpt-6.3-astra#high', 'sciuq-litera[322 chars]igh'}
E       Diff is 709 characters long. Set self.maxDiff to None to see it.

ai_research\test_check_models.py:90: AssertionError
_________ ModelChecks.test_repair_preserves_distinct_top_level_model __________

self = <test_check_models.ModelChecks testMethod=test_repair_preserves_distinct_top_level_model>

    def test_repair_preserves_distinct_top_level_model(self):
        self.config["model"] = "sample/top"
        self.agents["sciuq-developer"]["model"] = "sample/missing"
        self.check("--fallback", "sample/fallback", success=False)
>       self.check("--fallback", "sample/fallback", "--apply", changed=True)

ai_research\test_check_models.py:164: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
ai_research\test_check_models.py:61: in check
    self.assertEqual(code == 0, success, output.getvalue())
E   AssertionError: False != True : default: sample/top
E   sciuq-director: deepseek/deepseek-flash#high
E   sciuq-literature: deepseek/deepseek-flash
E   sciuq-mathematics: openai/gpt-6.2-sol#high
E   sciuq-statistics: openai/gpt-6.2-sol#high
E   MISSING: sciuq-developer: sample/missing
E     Proposed fallback: sample/fallback
E   sciuq-verification: deepseek/deepseek-flash#high
E   usage: check_models.py [-h] [--catalog CATALOG | --standalone] [--apply]
E                          [--fallback FALLBACK]
E   check_models.py: error: sciuq-reviewer: Gemini is reserved for sciuq-crosscheck
_______ ModelChecks.test_standalone_is_mutually_exclusive_with_catalog ________

self = <test_check_models.ModelChecks testMethod=test_standalone_is_mutually_exclusive_with_catalog>

    def test_standalone_is_mutually_exclusive_with_catalog(self):
        self.check("--standalone", success=False)
>       self.check("--standalone", standalone=True)

ai_research\test_check_models.py:214: 
_ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
ai_research\test_check_models.py:61: in check
    self.assertEqual(code == 0, success, output.getvalue())
E   AssertionError: False != True : default: deepseek/deepseek-flash
E   sciuq-director: deepseek/deepseek-flash#high
E   sciuq-literature: deepseek/deepseek-flash
E   sciuq-mathematics: openai/gpt-6.2-sol#high
E   sciuq-statistics: openai/gpt-6.2-sol#high
E   sciuq-developer: openai/gpt-6.3-astra
E   sciuq-verification: deepseek/deepseek-flash#high
E   usage: check_models.py [-h] [--catalog CATALOG | --standalone] [--apply]
E                          [--fallback FALLBACK]
E   check_models.py: error: sciuq-reviewer: Gemini is reserved for sciuq-crosscheck
=========================== short test summary info ============================
FAILED ai_research/test_check_models.py::ModelChecks::test_crosscheck_uses_native_high_variant
FAILED ai_research/test_check_models.py::ModelChecks::test_custom_models_are_preserved_with_ansi_catalog
FAILED ai_research/test_check_models.py::ModelChecks::test_project_defaults
FAILED ai_research/test_check_models.py::ModelChecks::test_repair_preserves_distinct_top_level_model
FAILED ai_research/test_check_models.py::ModelChecks::test_standalone_is_mutually_exclusive_with_catalog
======================== 5 failed, 29 passed in 2.10s =========================
PYTEST_EXIT=1
```

分文件结果：

- `ai_research/test_permissions.py`：8/8 全部通过。
- `ai_research/test_plan_study.py`：7/7 全部通过。
- `ai_research/test_check_models.py`：19 collected，14 passed，5 failed。

预期差异项说明（未修改 `ai_research/` 下任何 `.py`）：

- `opencode.json` 已按 UQ-WORKFLOW-r2 §5 将 `sciuq-reviewer` 改配为 `google/gemini-4-neon#high`，而 `check_models.py` 现行规则仍为 “Gemini is reserved for sciuq-crosscheck”，导致 4 个调用 `self.check()` 的用例在 CLI 校验阶段报错（`test_crosscheck_uses_native_high_variant`、`test_custom_models_are_preserved_with_ansi_catalog`、`test_repair_preserves_distinct_top_level_model`、`test_standalone_is_mutually_exclusive_with_catalog`）。
- `test_project_defaults` 的硬编码期望仍为旧路由（director `openai/gpt-6.3-astra#high`、mathematics `#xhigh`、developer `openai/gpt-6.3-astra#high`、reviewer `openai/gpt-6.2-astra#high`），与当前 `opencode.json` 新路由不一致。
- 以上 5 项为预期配置漂移差异，不由本归档任务修复；本任务未触碰 `ai_research/test_check_models.py`、`check_models.py`、`test_permissions.py`、`test_plan_study.py`。

## 5. 结论与边界

- 4 份历史失败原件已原样无损移入 `tests/verification/archive/`，SHA-256 移动前后逐件一致；`.orig` 后缀不参与 pytest 收集。
- 6 份稳定基线测试保留在 `tests/verification/` 根目录原路径且哈希未变；移动确认后单次执行 `.venv/Scripts/python.exe -m pytest tests/verification`：272 passed，退出码 0。
- `active/` 与 `archive/` 说明文件已建立；`ai_research` 单次执行结果为 29 passed / 5 failed（退出码 1），`test_permissions` 与 `test_plan_study` 全部通过，5 项失败全部位于 `test_check_models.py` 且与已记录的 `opencode.json` 模型改配一致。
- 未修改实现、测试判据或容差，未安装依赖，未提交/推送/合并；归档件为只读历史证据，不运行；数值/软件测试通过不构成物理验证或科学验收。
