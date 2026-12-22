"""Exercise director moves only in temporary project trees."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from .move_file import REQUEST, move_file
else:
    from move_file import REQUEST, move_file


class DirectorMoves(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / REQUEST).parent.mkdir(parents=True)

    def move(self, src, dst):
        (self.root / REQUEST).write_text(f"{src} -> {dst}\n", encoding="utf-8")
        move_file(self.root)

    def file(self, name, data=b"test\r\n\x00\xff"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_moves_preserve_bytes(self):
        for src, dst in (
            ("research/briefs/a.md", "docs/记录/新记录 1.md"),
            ("src/sciuq/a.py", "src/sciuq/sub/b.py"),
            ("tests/verification/active/test_x.py", "tests/verification/archive/evidence_x_r1.py.orig"),
        ):
            source = self.file(src)
            before = source.read_bytes()
            self.move(src, dst)
            self.assertFalse(source.exists())
            self.assertEqual((self.root / dst).read_bytes(), before)

    def test_never_overwrite_evidence(self):
        src = "tests/verification/active/test_x.py"
        dst = "tests/verification/archive/evidence_x.py.orig"
        source = self.file(src, b"new")
        target = self.file(dst, b"old")
        with self.assertRaises(FileExistsError):
            self.move(src, dst)
        self.assertEqual(source.read_bytes(), b"new")
        self.assertEqual(target.read_bytes(), b"old")

    def test_refuse_protected_moves(self):
        for src, dst in (
            ("docs/a.md", "docs/../outside.md"),
            ("docs/a.md", "C:/outside.md"),
            ("docs/a.md", "docs/a.md:stream.md"),
            ("docs/a.md", "docs/.git/a.md"),
            ("docs/a.md", "docs/AGENTS.md"),
            ("docs/a.md", "docs/b.md\nother -> docs/c.md"),
            ("docs/a.md", "docs/a.py"),
            ("docs/credentials.json", "docs/b.json"),
            ("docs/archive/a.md", "docs/b.md"),
            ("tests/verification/archive/README.md", "docs/b.md"),
            ("tests/verification/active/test_a.py", "tests/verification/archive/evidence_b.py.orig"),
            ("tests/verification/test_a.py", "tests/verification/archive/evidence_a.py.orig"),
            ("tests/verification/active/test_a.py", "tests/unit/test_a.py"),
            ("tests/verification/active/test_a.py", "tests/verification/archive/test_a.py"),
            ("tests/unit/test_a.py", "ai_research/move_file.py"),
        ):
            with self.subTest(src=src, dst=dst):
                source = self.file(src)
                with self.assertRaises(ValueError):
                    self.move(src, dst)
                self.assertTrue(source.exists())

    def test_refuse_linked_source(self):
        source = self.file("docs/a.md")
        os.link(source, self.root / "docs/alias.md")
        with self.assertRaises(ValueError):
            self.move("docs/alias.md", "docs/b.md")
        self.assertTrue(source.exists())
