"""Director file tool. One project-relative source -> destination, no shell arguments."""
import hashlib
import os
from pathlib import Path
import re
import stat
import sys

REQUEST = "ai_research/runs/move-request.md"
AREAS = {"research", "docs", "src", "tests", "examples", "benchmarks"}
ACTIVE = Path("tests/verification/active")
ARCHIVE = Path("tests/verification/archive")


def project_path(name: str) -> Path:
    """Reject aliases, alternate streams, hidden paths and sensitive files."""
    parts = name.split("/")
    for part in parts:
        if (not re.fullmatch(r"[\w() -][\w.() -]*", part)
                or part != part.strip() or part.endswith(".")
                or (os.name == "nt" and os.path.isreserved(part))
                or re.search(r"credentials|secrets|\.env(?:\.|$)", part, re.I)):
            raise ValueError(f"Invalid path: {name}")
    path = Path(*parts)
    if not (parts[0] in AREAS or parts[:2] == ["ai_research", "runs"]):
        raise ValueError("Outside project work directories")
    if path.name.lower() in {"agents.md", "opencode.json", "opencode.jsonc", "move-request.md"}:
        raise ValueError("Protected control file")
    return path


def check_move(src: Path, dst: Path) -> None:
    if "archive" in src.as_posix().lower().split("/") or src.suffix.lower() == ".orig":
        raise ValueError("Archived evidence cannot be moved")
    if dst.is_relative_to(ARCHIVE):
        if (src.parent != ACTIVE or dst.parent != ARCHIVE
                or not re.fullmatch(r"test_[a-zA-Z0-9_]+\.py", src.name)
                or not re.fullmatch(r"evidence_" + re.escape(src.stem[5:]) + r"(?:_\w+)?\.py\.orig", dst.name)):
            raise ValueError("Expected an active test and matching new evidence name")
        return
    if src.suffix != dst.suffix or src.suffix not in {".md", ".txt", ".csv", ".json", ".py", ".rst", ".pdf", ".png", ".svg"}:
        raise ValueError("Expected matching project file types")
    if src.suffix == ".py":
        if src.parts[0] not in {"src", "tests", "examples", "benchmarks"} or src.parts[0] != dst.parts[0]:
            raise ValueError("Python files must stay within their own tree")
        if src.parts[0] == "tests" and src.parent != dst.parent:
            raise ValueError("Keep test suites separate")


def local_file(root: Path, relative: Path, *, destination: bool = False) -> Path:
    folder = root
    for part in relative.parts[:-1]:
        folder = folder / part
        if destination and not os.path.lexists(folder):
            folder.mkdir()
        if folder.is_symlink() or os.path.isjunction(folder) or not folder.is_dir():
            raise ValueError(f"Invalid directory: {folder}")
    path = root / relative
    if destination:
        if os.path.lexists(path):
            raise FileExistsError(path)
    else:
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError("Expected a regular file without links")
    return path


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def move_file(root: Path) -> None:
    request = local_file(root, Path(REQUEST)).read_text(encoding="utf-8-sig").strip()
    src, dst = map(project_path, request.split(" -> "))
    check_move(src, dst)
    source = local_file(root, src)
    target = local_file(root, dst, destination=True)
    before = digest(source)
    if os.name == "nt":
        # Windows rename fails atomically if the destination already exists.
        source.rename(target)
    else:
        # POSIX rename would overwrite an existing file. Link exclusively first.
        os.link(source, target, follow_symlinks=False)
        source.unlink()
    if os.path.lexists(source) or digest(target) != before:
        raise RuntimeError(f"Inspect move manually. Original SHA-256: {before}")
    print(f"{src.as_posix()} -> {dst.as_posix()} SHA-256 {before}")


if __name__ == "__main__":
    if len(sys.argv) != 1:
        sys.exit("No arguments accepted")
    move_file(Path(__file__).resolve().parents[1])
