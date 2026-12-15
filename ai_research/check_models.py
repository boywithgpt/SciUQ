"""Check or bind the SciUQ research agents to locally listed OpenCode models.

No API requests are made by this script itself. OpenCode's own catalog command
may refresh its model catalog. A catalog entry does not prove inference access.
Run from any directory; the script never changes credentials or commits files.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "opencode.json"
PREFERRED = {
    "sciuq-director": ("gpt-6.1-sol", ("openai", "opencode")),
    "sciuq-literature": ("gemini-3.8-flash", ("google", "opencode")),
    "sciuq-mathematics": ("deepseek-v4-pro", ("deepseek", "opencode")),
    "sciuq-statistics": ("gpt-6.2-sol", ("openai", "opencode")),
    "sciuq-developer": ("gpt-5.3-codex", ("openai", "opencode")),
    "sciuq-verification": ("claude-sonnet-5-5", ("anthropic", "opencode")),
    "sciuq-reviewer": ("claude-opus-5-5", ("anthropic", "opencode")),
}
MODEL_ID = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.:/+-]+$")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, help="Use a saved opencode models output instead of running the CLI")
    parser.add_argument("--apply", action="store_true", help="Update only model bindings in the local project config")
    parser.add_argument("--fallback", help="Explicit model ID to use for roles whose preferred model is not listed")
    args = parser.parse_args()

    if args.catalog:
        output = args.catalog.read_text(encoding="utf-8-sig")
    else:
        cli = shutil.which("opencode")
        if not cli:
            parser.error("OpenCode CLI not found; install or expose it on PATH, or supply --catalog.")
        try:
            result = subprocess.run(
                [cli, "models"], cwd=ROOT, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=90, check=True,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            parser.error(f"Cannot read the local model catalog: {exc}")
        output = result.stdout

    # Match only explicit catalog entries; never guess a provider or model ID.
    clean = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", output)
    listed = {line.strip() for line in clean.splitlines() if MODEL_ID.fullmatch(line.strip())}
    if not listed:
        parser.error("No provider/model entries detected; use /models to inspect your project.")
    if args.fallback and args.fallback not in listed:
        parser.error("Explicit fallback is not present in the local catalog.")

    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    if not isinstance(config.get("agents"), dict):
        parser.error("Expected OpenCode V2 agents configuration.")
    chosen = {}
    missing = []
    for role, (name, providers) in PREFERRED.items():
        model = next((f"{p}/{name}" for p in providers if f"{p}/{name}" in listed), None)
        if model is None:
            current = config["agents"][role].get("model")
            if current in listed:
                model = current
            elif args.fallback:
                model = args.fallback
                print(f"WARNING: {role} uses your explicit fallback.")
        if model is None:
            missing.append(role)
            print(f"MISSING: {role} (preferred: {name})")
        else:
            chosen[role] = model
            print(f"{role}: {model}")

    if missing:
        print("No file changed. Check /connect and /models or select an explicit fallback.")
        return 2
    if len(set(chosen.values())) < len(chosen):
        print("WARNING: models are shared; this reduces model diversity, not numerical test requirements.")
    print("Catalog membership is not proof of authorization or successful inference. Run /uq-smoke.")
    if args.apply:
        for role, model in chosen.items():
            config["agents"][role]["model"] = model
        config["model"] = chosen["sciuq-director"]
        CONFIG.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("Updated local opencode.json. Review git diff; no commit was made.")
    else:
        print("Dry run. Use --apply after inspecting the selected models.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
