"""Offline contract checks for the SciUQ project rules, without running OpenCode."""
import json
import unittest
from fnmatch import fnmatchcase
from pathlib import Path


CONFIG = json.loads((Path(__file__).resolve().parents[1] / "opencode.json").read_text("utf-8"))
OUTPUTS = {
    "director": ("research/briefs/t.md", "research/specifications/t.md", "research/reports/t.md",
                 "ai_research/runs/t.md", "opencode.json"),
    "literature": ("research/literature/t.md",),
    "mathematics": ("research/mathematics/t.md",),
    "statistics": ("research/statistics/t.md",),
    "developer": ("src/sciuq/m.py", "tests/unit/t.py", "examples/m.py", "docs/algorithms/t.md"),
    "verification": ("tests/verification/t.py", "benchmarks/m.py", "docs/verification/t.md"),
    "reviewer": ("research/reviews/t.md",),
    "crosscheck": (),
}


def decision(role, action, resource):
    """Check ordered project rules on literal examples, excluding runtime overrides."""
    rules = CONFIG["permissions"] + CONFIG["agents"]["sciuq-" + role]["permissions"]
    for rule in reversed(rules):
        pattern = rule["resource"]
        if fnmatchcase(action, rule["action"]) and (
            fnmatchcase(resource, pattern) or (action == "shell" and pattern == resource + " *")
        ):
            return rule["effect"]
    return "ask"


class ProjectPermissions(unittest.TestCase):
    def test_step_limits(self):
        self.assertEqual(set(CONFIG["agents"]), {"sciuq-" + role for role in OUTPUTS})
        for role in OUTPUTS:
            steps = CONFIG["agents"]["sciuq-" + role].get("steps")
            self.assertIs(type(steps), int, role)
            self.assertGreater(steps, 0, role)

    def test_delegation(self):
        for role in OUTPUTS:
            for child in (*OUTPUTS, "unlisted"):
                allowed = role == "director" and child not in ("director", "unlisted")
                self.assertEqual(decision(role, "subagent", "sciuq-" + child),
                                 "allow" if allowed else "deny", (role, child))
            self.assertEqual(decision(role, "subagent", "general"), "deny", role)

    def test_crosscheck_can_answer_before_summary_and_has_no_tools(self):
        agent = CONFIG["agents"]["sciuq-crosscheck"]
        self.assertEqual(agent["steps"], 2)
        self.assertEqual(agent["permissions"], [
            {"action": "*", "resource": "*", "effect": "deny"}
        ])
        for action in ("read", "grep", "glob", "edit", "shell", "webfetch", "websearch"):
            self.assertEqual(decision("crosscheck", action, "README.md"), "deny", action)

    def test_separate_outputs(self):
        for role in OUTPUTS:
            for owner, paths in OUTPUTS.items():
                for path in paths:
                    self.assertEqual(decision(role, "edit", path),
                                     "allow" if owner == role else "deny", (role, path))
            for path in ("nested/opencode.json", "opencode.jsonc", "AGENTS.md", "docs/RESEARCH_PROTOCOL.md"):
                self.assertEqual(decision(role, "edit", path), "deny", (role, path))
        for path in (
            "tests/verification/archive/evidence_uq_attr_01_r1.py.orig",
            "tests/verification/archive/README.md",
            "tests/verification/evidence_old.py.orig",
        ):
            for role in OUTPUTS:
                self.assertEqual(decision(role, "edit", path), "deny", (role, path))

    def test_director_move_tool(self):
        command = ".venv/Scripts/python.exe -I -S ai_research/move_file.py"
        for role in OUTPUTS:
            self.assertEqual(decision(role, "shell", command) == "allow", role == "director", role)
            for extra in (" --force", " ../other.py", "; echo x"):
                self.assertNotEqual(decision(role, "shell", command + extra), "allow", role)
            self.assertEqual(decision(role, "edit", "ai_research/move_file.py"), "deny")
            self.assertEqual(decision(role, "edit", "ai_research/runs/move-request.md"),
                             "allow" if role == "director" else "deny")
        self.assertEqual(decision("director", "edit", "tests/verification/active/test_uq_x.py"), "deny")
        for cmd in ("mv a b", "Move-Item a b", "git mv a b"):
            self.assertEqual(decision("director", "shell", cmd), "deny")

    def test_sensitive_files(self):
        for name in (".env", ".env.local", ".ssh/id_rsa", "credentials.json", "secrets.txt"):
            path = "src/sciuq/" + name
            rules = [r for r in CONFIG["policies"] if r["action"] == "tool.use"
                     and fnmatchcase("edit:" + path, r["resource"])]
            self.assertTrue(rules, path)
            self.assertEqual(rules[-1]["effect"], "deny", path)
            for role in OUTPUTS:
                self.assertEqual(decision(role, "read", path), "deny", (role, path))

    def test_repository_boundaries(self):
        for role in OUTPUTS:
            self.assertEqual(decision(role, "external_directory", "C:/outside/*"), "deny", role)
            for command in ("git push", "git push origin main", "git merge", "git merge main", "gh pr merge 1"):
                self.assertEqual(decision(role, "shell", command), "deny", (role, command))

    def test_exact_test_commands(self):
        for role in OUTPUTS:
            self.assertNotEqual(decision(role, "shell", "python -c 'print(1)'"), "allow", role)
            for owner, suite in (("developer", "unit"), ("verification", "verification")):
                for runner in (".venv/Scripts/python.exe -m pytest", "python -m pytest",
                               "python -m unittest discover -s"):
                    command = runner + " tests/" + suite
                    self.assertEqual(decision(role, "shell", command) == "allow",
                                     role == owner, (role, command))
                    self.assertNotEqual(decision(role, "shell", command + " -p plugin"),
                                        "allow", (role, command))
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

    def test_public_research(self):
        for role in ("literature", "mathematics", "statistics", "reviewer"):
            self.assertEqual(decision(role, "websearch", "sampling error"), "allow", role)
            self.assertEqual(decision(role, "webfetch", "https://arxiv.org/abs/123"), "allow", role)
            for host in ("example.org", "arxiv.org.example.org"):
                self.assertEqual(decision(role, "webfetch", f"https://{host}/paper"), "ask", role)


if __name__ == "__main__":
    unittest.main()
