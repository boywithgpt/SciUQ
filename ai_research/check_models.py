"""Check actual SciUQ bindings against an OpenCode model catalog.

No API requests are made by this script itself. OpenCode's own catalog command
may refresh its model catalog. A catalog entry does not prove inference access.
Run from any directory; the script never changes credentials or commits files.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
import re
import shutil
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "opencode.json"
DIRECTOR = "sciuq-director"
ROLES = ("director", "literature", "mathematics", "statistics", "developer", "verification", "reviewer")
COMMANDS = ("uq-study", "uq-auto", "uq-research", "uq-develop", "uq-review", "uq-report", "uq-smoke")
MODEL_ID = re.compile(r"[^/#\s]+/[^#\s]+")


def model_name(value: object) -> str:
    """Normalize the two V2 config forms without changing the original binding."""
    if isinstance(value, dict):
        if (set(value) - {"providerID", "model", "variant"}
                or not all(isinstance(v, str) and v and "#" not in v for v in value.values())
                or "/" in value.get("providerID", "")):
            raise ValueError("invalid expanded model")
        value = f"{value.get('providerID', '')}/{value.get('model', '')}"
    if not isinstance(value, str):
        raise ValueError("expected a provider/model binding")
    # The model list exposes base IDs, not available reasoning variants.
    base, separator, variant = value.partition("#")
    if not MODEL_ID.fullmatch(base) or (separator and not re.fullmatch(r"[^#\s]+", variant)):
        raise ValueError("invalid provider/model or variant")
    return base


def bindings(config: dict) -> dict[str, dict]:
    """Return the live config nodes, including explicit command overrides."""
    if not isinstance(config, dict) or config.get("default_agent") != DIRECTOR:
        raise ValueError(f"expected default_agent {DIRECTOR}")
    agents = config.get("agents")
    commands = config.get("commands")
    if not isinstance(agents, dict) or not isinstance(commands, dict):
        raise ValueError("expected OpenCode V2 agents and commands")
    nodes = {"default": config}
    for role in ROLES:
        name = f"sciuq-{role}"
        agent = agents.get(name)
        mode = "primary" if name == DIRECTOR else "subagent"
        if (not isinstance(agent, dict) or agent.get("mode") != mode
                or agent.get("disabled") or agent.get("hidden")):
            raise ValueError(f"expected an available {mode} agent named {name}")
        nodes[name] = agent
    for name in COMMANDS:
        command = commands.get(name)
        if (not isinstance(command, dict) or command.get("agent") != DIRECTOR
                or not isinstance(command.get("template"), str) or not command["template"].strip()):
            raise ValueError(f"expected a /{name} template routed to {DIRECTOR}")
        if "model" in command:
            nodes[f"/{name}"] = command
    return nodes


def save(config: dict) -> None:
    data = json.dumps(config, indent=2, ensure_ascii=False) + "\n"
    with NamedTemporaryFile(dir=CONFIG.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        temp.write_text(data, encoding="utf-8")
        temp.replace(CONFIG)
    finally:
        temp.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--catalog", type=Path, help="Use a saved opencode models listing offline")
    source.add_argument("--standalone", action="store_true", help="Check the separate standalone server catalog")
    parser.add_argument("--apply", action="store_true", help="Apply the explicit fallback to unlisted bindings only")
    parser.add_argument("--fallback", help="Listed provider/model for unavailable agent or default models")
    args = parser.parse_args()

    if args.catalog:
        try:
            output = args.catalog.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            parser.error(f"Cannot read the saved catalog: {exc}")
    else:
        cli = shutil.which("opencode")
        if not cli:
            parser.error("OpenCode CLI not found; install or expose it on PATH, or supply --catalog.")
        command = [cli, "models"]
        if args.standalone:
            command.append("--standalone")
        try:
            result = subprocess.run(
                command, cwd=ROOT, capture_output=True, text=True,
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

    try:
        config = json.loads(CONFIG.read_text(encoding="utf-8-sig"))
        nodes = bindings(config)
    except (OSError, ValueError) as exc:
        parser.error(f"Cannot check opencode.json: {exc}")

    missing = []
    groups = defaultdict(list)
    for name, node in nodes.items():
        try:
            base = model_name(node.get("model"))
        except ValueError as exc:
            parser.error(f"{name}: {exc}")
        if base not in listed:
            missing.append(name)
            print(f"MISSING: {name}: {base}")
            if not args.fallback or name.startswith("/"):
                continue
            base = args.fallback
            print(f"  Proposed fallback: {base}")
        else:
            print(f"{name}: {base}")
        if name.startswith("sciuq-"):
            groups[base].append(name)

    for model, roles in groups.items():
        if len(roles) > 1:
            print(f"SHARED: {model}: {', '.join(roles)}. Check independence of evidence.")
    print("Catalog check only. Variants, authorization and inference were not tested.")
    if not missing:
        return 0
    if any(name.startswith("/") for name in missing):
        print("Correct the command override in opencode.json. No file changed.")
        return 2
    if not (args.apply and args.fallback):
        print("No file changed. Review /models or use --fallback PROVIDER/MODEL with --apply.")
        return 2
    for name in missing:
        nodes[name]["model"] = args.fallback
    try:
        save(config)
    except OSError as exc:
        parser.error(f"Cannot update opencode.json: {exc}")
    print("Updated unlisted bindings only. Review git diff -- opencode.json.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
