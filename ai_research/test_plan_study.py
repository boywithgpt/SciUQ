"""Offline checks of study metadata and evidence prompts, without scientific estimation."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from .plan_study import plan
else:
    from plan_study import plan

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "benchmarks" / "study.example.json"


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.study = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.question = self.study["questions"][0]
        self.record = self.study["records"][0]

    def test_example_keeps_evidence_local_to_question(self):
        before = deepcopy(self.study)
        sections = plan(self.study).split("\n## ")
        self.assertEqual(len(sections), 7)
        self.assertEqual(before, self.study)
        self.assertIn("单次名义结果无法", sections[1])
        self.assertIn("无法重算", sections[1])
        self.assertIn("未登记 · 目标工况域与权重", sections[2])
        self.assertIn("已列情景范围", sections[3])
        self.assertNotIn("目标工况域与权重", sections[3])
        self.assertNotIn("M2-v1", sections[2])
        self.assertIn("M2-v1", sections[4])
        self.assertIn("按相同 X 配对", sections[4])
        self.assertIn("观测算子与测量误差", sections[5])
        self.assertNotIn("观测算子与测量误差", sections[6])
        for section in sections[5:]:
            self.assertIn("时空点", section)
            self.assertIn("独立评价与适用域", section)
            self.assertIn("未登记 · 联合依赖", section)

    def test_rerun_and_declared_evidence(self):
        self.study["questions"] = [self.question]
        self.record["can_rerun"] = True
        self.question["scopes"] = ["population"]
        self.question["evidence"] = {"population": "合成总体说明"}
        report = plan(self.study)
        self.assertIn("可规划补算", report)
        self.assertIn("待核对 · 目标工况域与权重", report)
        self.assertNotIn("未登记 · 目标工况域与权重", report)

    def test_other_designs(self):
        for design, expected in (("scenarios", "情景扫描"), ("repeats", "算法随机性"),
                                 ("convergence", "网格"), ("unknown", "追查计算设计")):
            with self.subTest(design=design):
                self.record["design"] = design
                self.assertIn(expected, plan(self.study))

    def test_invalid_links_and_types(self):
        for field, value in (("records", ["absent"]), ("records", ["A1", "A1"]),
                             ("scopes", ["contrast"]), ("scopes", []), ("scopes", ["absent"]),
                             ("target", "unknown"), ("evidence", {"weights": "typo"}),
                             ("evidence", {"inputs": ""}), ("estimand", 1)):
            with self.subTest(field=field, value=value):
                changed = deepcopy(self.study)
                changed["questions"][0][field] = value
                with self.assertRaises(ValueError):
                    plan(changed)
        for field, value in (("unit", " "), ("can_rerun", 1), ("shape", "bad"), ("design", None)):
            with self.subTest(field=field):
                changed = deepcopy(self.study)
                changed["records"][0][field] = value
                with self.assertRaises(ValueError):
                    plan(changed)

    def test_duplicate_or_empty_lists(self):
        for key in ("records", "questions"):
            for invalid in ([], [self.study[key][0]] * 2):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    plan({**self.study, key: invalid})

    def test_cli_reads_utf8_without_modifying_source(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            for content, code in ((EXAMPLE.read_bytes(), 0), (b"{}", 2), (b"{", 2)):
                source.write_bytes(content)
                result = subprocess.run(
                    [sys.executable, str(ROOT / "ai_research" / "plan_study.py"), str(source)],
                    cwd=directory, capture_output=True, encoding="utf-8", timeout=15,
                )
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(source.read_bytes(), content)
                if code == 0:
                    self.assertEqual(result.stdout.strip(), plan(self.study))
                else:
                    self.assertEqual(result.stdout, "")

    def test_study_command_and_model_checker_agree(self):
        config = json.loads((ROOT / "opencode.json").read_text(encoding="utf-8"))
        command = config["commands"]["uq-study"]
        self.assertEqual(command["agent"], "sciuq-director")
        self.assertIn("$ARGUMENTS", command["template"])
        self.assertIn("docs/STUDY_GUIDE.md", command["template"])


if __name__ == "__main__":
    unittest.main()
