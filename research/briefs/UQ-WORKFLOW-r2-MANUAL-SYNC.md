# UQ-WORKFLOW-r2｜受保护文件人工同步清单

2026-12-22 · 以下文件不在 Agent 写权限内，供你在外部直接对照修改。

> **好消息**：由于 `sciuq-reviewer` 改用 `deepseek/deepseek-flash#high`，**Gemini 4 仍然只绑定给 `sciuq-crosscheck`**，因此：
> - **`ai_research/check_models.py` 无需修改**
> - **`AGENTS.md` 无需修改**（Gemini 保留策略与 `/uq-smoke all` 跳过 Gemini 全部保持成立）

真正需要改的只有下面 **4 个文件**（其中改完第 1 个即可让 `pytest ai_research` 恢复 34/34 全绿）。

---

## 1. `ai_research/test_check_models.py`（必改，改完即全绿）

**位置**：第 79–90 行（`test_project_defaults` 中的 `expected` 字典）

**改为**：

```python
    def test_project_defaults(self):
        expected = {
            "sciuq-director": "openai/gpt-6.3-astra#medium",
            "sciuq-literature": "deepseek/deepseek-flash",
            "sciuq-mathematics": "openai/gpt-6.2-sol#high",
            "sciuq-statistics": "openai/gpt-6.2-sol#high",
            "sciuq-developer": "openai/gpt-6.3-astra",
            "sciuq-verification": "deepseek/deepseek-flash#high",
            "sciuq-reviewer": "deepseek/deepseek-flash#high",
            "sciuq-crosscheck": "google/gemini-4-neon#high",
        }
```

---

## 2. `ai_research/test_permissions.py`（建议同步，锁定新权限安全边界）

### 2.1 补充归档只读保护测试
**位置**：第 59–66 行（`test_separate_outputs` 末尾追加）

```python
        for path in (
            "tests/verification/archive/evidence_uq_attr_01_r1.py.orig",
            "tests/verification/archive/README.md",
            "tests/verification/evidence_old.py.orig",
        ):
            for role in OUTPUTS:
                self.assertEqual(decision(role, "edit", path), "deny", (role, path))
```

### 2.2 补充 `active` 与 `compileall` 精确命令测试
**位置**：第 84–95 行（`test_exact_test_commands` 末尾追加）

```python
            for command in (
                ".venv/Scripts/python.exe -m pytest tests/verification/active",
                "python -m pytest tests/verification/active",
                ".venv/Scripts/python.exe -m compileall -q tests/verification/active",
                "python -m compileall -q tests/verification/active",
            ):
                self.assertEqual(decision(role, "shell", command) == "allow",
                                 role == "verification", (role, command))
                self.assertNotEqual(decision(role, "shell", command + " -p plugin"),
                                    "allow", (role, command))
                self.assertNotEqual(decision(role, "shell", command + "; echo x"),
                                    "allow", (role, command))
```

---

## 3. `ai_research/OPENCode_SETUP.md`（建议同步，保持说明一致）

### 3.1 更新 §2 角色模型表与共享说明
**位置**：第 21–34 行

**改为**：

```markdown
| 角色 | 模型与档位 | 步骤上限 | 工作重点 |
| --- | --- | ---: | --- |
| `sciuq-director` | `openai/gpt-6.3-astra#medium` | 28 | 判断缺口、分派、复核审批、汇总 |
| `sciuq-literature` | `deepseek/deepseek-flash` | 12 | 核查原始来源和适用范围 |
| `sciuq-mathematics` | `openai/gpt-6.2-sol#high` | 10 | 定义、推导和误差分析 |
| `sciuq-statistics` | `openai/gpt-6.2-sol#high` | 10 | 假设、估计偏差和区间解释 |
| `sciuq-developer` | `openai/gpt-6.3-astra` | 24 | 按批准的规格实现和单元测试 |
| `sciuq-verification` | `deepseek/deepseek-flash#high` | 24 | 独立参考解、轻量 `active` 测试和复现 |
| `sciuq-reviewer` | `deepseek/deepseek-flash#high` | 14 | 独立检查证据、缺陷和结论边界 |
| `sciuq-crosscheck` | `google/gemini-4-neon#high` | 2 | 仅据所给信息复核一项关键假设，在对话中答复 |

截至 2026-12-16，[DeepSeek 官方模型表](https://api-docs.deepseek.com/quick_start/pricing)将 `deepseek-flash` 指向 V4.1-Flash-1214。项目仅使用这个直连入口，并从项目模型目录隐藏旧的 V4-Pro。入口对应的版本由服务商维护。升级时重新核对官方映射和本机目录，记录实际使用日期及版本。

负责人和开发共用 GPT-6.3 Astra（不同档位）。数学和统计共用 GPT-6.2 Sol，文献、验证和审稿共用 DeepSeek Flash（与 OpenAI 数学/开发跨厂商隔离）。推理档位不同也可能重复相同的错误，验证与审稿严禁以模型一致代替逐行核证。验证角色必须先从已批准的定义或独立来源推导并记录期望值，再看实现、数学草稿和实测输出，说明已接触过哪些答案。重大争议另交 Gemini 4（`sciuq-crosscheck`）作第三厂商复核。
```

### 3.2 更新 §5 权限表与免确认命令
**位置**：第 104 行与第 120 行

- 第 104 行 `sciuq-verification` 的免确认写入范围补注：`tests/verification/`（不含只读 `archive/` 与 `*.orig`）、`benchmarks/`、`docs/verification/*.md`
- 第 120 行补充验证角色允许的精确命令：
  ```powershell
  .venv/Scripts/python.exe -m compileall -q tests/verification/active
  python -m compileall -q tests/verification/active
  .venv/Scripts/python.exe -m pytest tests/verification/active
  python -m pytest tests/verification/active
  .venv/Scripts/python.exe -m pytest tests/verification
  .venv/Scripts/python.exe -m pytest ai_research
  ```

---

## 4. `ai_research/README.md`（建议同步，仅 1 处）

**位置**：第 5 行末句

**原句**：
```markdown
Literature and verification use the direct DeepSeek Flash endpoint.
```

**改为**：
```markdown
Literature, verification and reviewer use the direct DeepSeek Flash endpoint.
```

---

## 5. 改完后的本地自检命令

在仓库根目录执行以下两条命令确认全部通过：

```powershell
.venv/Scripts/python.exe -m pytest ai_research
.venv/Scripts/python.exe -m pytest tests/verification
```

预期结果：
- `ai_research`：全部通过（退出码 0）
- `tests/verification`：**272 passed**（退出码 0，历史失败件已只读归档于 `tests/verification/archive/`）
- 如需核对本机 OpenCode 模型目录：`python ai_research/check_models.py`
