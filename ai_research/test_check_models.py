"""Offline regression tests for the OpenCode model checker."""
import io
import json
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

if __package__:
    from . import check_models
else:
    import check_models


class ModelChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "opencode.json"
        self.catalog = Path(tmp.name) / "models.txt"
        self.config = json.loads(check_models.CONFIG.read_text(encoding="utf-8"))
        self.agents = self.config["agents"]
        entries = [self.config, *self.agents.values(), *self.config["commands"].values()]
        models = {"sample/top", "sample/custom", "sample/fallback"}
        for entry in entries:
            model = entry.get("model")
            if isinstance(model, dict):
                models.add(f"{model['providerID']}/{model['model']}")
            elif model:
                models.add(model.split("#")[0])
        catalog = "\n".join(f"\x1b[32m{m}\x1b[0m" for m in sorted(models))
        self.catalog.write_text(catalog, encoding="utf-8")

    def check(self, *args, success=True, changed=False, standalone=False):
        if not self.path.exists():
            self.path.write_text(json.dumps(self.config), encoding="utf-8")
        # Detect needless rewrites even if the resulting bytes are identical.
        os.utime(self.path, (1_000_000_000, 1_000_000_000))
        before = self.path.read_bytes(), self.path.stat().st_mtime_ns
        argv = ["check_models.py", *args]
        if not standalone:
            argv.extend(["--catalog", str(self.catalog)])
        result = subprocess.CompletedProcess([], 0, self.catalog.read_text(encoding="utf-8"))
        output = io.StringIO()
        with (
            patch.object(check_models, "CONFIG", self.path),
            patch("sys.argv", argv),
            patch("shutil.which", return_value="opencode"),
            patch("subprocess.run", return_value=result) as run,
            redirect_stdout(output),
            redirect_stderr(output),
        ):
            try:
                code = check_models.main()
            except SystemExit as exc:
                code = exc.code
        self.assertIsInstance(code, int)
        self.assertEqual(code == 0, success, output.getvalue())
        if standalone:
            run.assert_called_once()
            self.assertIn("models", run.call_args.args[0])
            self.assertIn("--standalone", run.call_args.args[0])
        else:
            run.assert_not_called()
        if not changed:
            self.assertEqual(before, (self.path.read_bytes(), self.path.stat().st_mtime_ns))

    def test_custom_models_are_preserved_with_ansi_catalog(self):
        self.config["model"] = "sample/top"
        self.agents["sciuq-developer"]["model"] = "sample/custom#high"
        self.agents["sciuq-statistics"]["model"] = {
            "providerID": "sample", "model": "custom", "variant": "low"
        }
        self.check("--apply")

    def test_unknown_top_level_model(self):
        self.config["model"] = "sample/missing"
        self.check(success=False)

    def test_repair_preserves_distinct_top_level_model(self):
        self.config["model"] = "sample/top"
        self.agents["sciuq-developer"]["model"] = "sample/missing"
        self.check("--fallback", "sample/fallback", success=False)
        self.check("--fallback", "sample/fallback", "--apply", changed=True)
        self.agents["sciuq-developer"]["model"] = "sample/fallback"
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), self.config)

    def test_fallback_requires_consent_and_only_repairs_missing_bindings(self):
        self.config["model"] = "sample/missing"
        self.agents["sciuq-developer"]["model"] = "sample/absent"
        self.agents["sciuq-reviewer"]["model"] = "sample/custom#high"
        self.agents["sciuq-statistics"]["model"] = {
            "providerID": "sample", "model": "custom", "variant": "low"
        }
        self.check("--apply", success=False)
        self.check("--apply", "--fallback", "sample/unlisted", success=False)
        self.check("--fallback", "sample/fallback", success=False)
        self.check("--fallback", "sample/fallback", "--apply", changed=True)
        self.config["model"] = self.agents["sciuq-developer"]["model"] = "sample/fallback"
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), self.config)
        self.check("--fallback", "sample/fallback", "--apply")

    def test_missing_role(self):
        del self.agents["sciuq-verification"]
        self.check("--apply", "--fallback", "sample/fallback", success=False)

    def test_wrong_default_agent(self):
        self.config["default_agent"] = "sciuq-reviewer"
        self.check("--apply", success=False)

    def test_missing_workflow(self):
        for name in ("uq-auto", "uq-study"):
            with self.subTest(name=name):
                command = self.config["commands"].pop(name)
                self.check(success=False)
                self.config["commands"][name] = command
                self.path.unlink()

    def test_malformed_model(self):
        self.agents["sciuq-director"]["model"] = {"providerID": "sample"}
        self.check("--apply", "--fallback", "sample/fallback", success=False)

    def test_unlisted_command_override_blocks_even_partial_repair(self):
        self.config["model"] = "sample/missing"
        self.config["commands"]["uq-review"]["model"] = "sample/absent"
        self.check("--apply", "--fallback", "sample/fallback", success=False)

    def test_empty_catalog(self):
        self.catalog.write_text("", encoding="utf-8")
        self.check("--apply", success=False)

    def test_standalone_is_mutually_exclusive_with_catalog(self):
        self.check("--standalone", success=False)
        self.check("--standalone", standalone=True)


if __name__ == "__main__":
    unittest.main()
