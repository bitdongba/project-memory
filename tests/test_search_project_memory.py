from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "skills/project-memory/scripts/search_project_memory.py"
sys.path.insert(0, str(SCRIPT.parent))
import search_project_memory as searcher  # noqa: E402


class SearchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "project"
        self.planning = self.root / ".planning"
        self.planning.mkdir(parents=True)
        self.topic = self.planning / "topic.md"
        self.topic.write_text(
            "Private sample text\n采购续约条款\nＳＩＧＮＥＤ 续约\nsigned v2\n", encoding="utf-8-sig"
        )

    def search(self, *args, code=0):
        result = subprocess.run(
            [sys.executable, "-E", "-B", str(SCRIPT), str(self.root), *args, "--format", "json"],
            capture_output=True, text=True, cwd=self.root.parent, check=False,
        )
        self.assertEqual(code, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stderr)
        for private in ("Private sample", "续约", "SIGNED", str(self.root), "omitted"):
            self.assertNotIn(private, result.stdout)
        return json.loads(result.stdout)

    def test_literal_aliases_short_chinese_terms_and_hidden_targets(self):
        original = self.topic.stat()
        report = self.search("--file", ".planning/topic.md", "--term", "续约", "--term", "SIGNED",
                             "--file", ".planning/topic.md", "--limit", "2")
        self.assertEqual("matches", report["status"])
        self.assertEqual([{"path": ".planning/topic.md", "matching_lines": 3,
                           "lines": [2, 3], "truncated": True}], report["searched"])
        self.assertEqual(original.st_mtime_ns, self.topic.stat().st_mtime_ns)
        self.assertEqual([self.topic], list(self.planning.iterdir()))

    def test_no_match_is_scoped_and_literals_are_not_regex(self):
        (self.root / "omitted.md").write_text("a.*b", encoding="utf-8")
        report = self.search("--file", ".planning/topic.md", "--term", "a.*b", code=1)
        self.assertEqual("no_matches", report["status"])
        self.assertEqual([], report["skipped"])
        self.assertEqual(1, len(report["searched"]))
        self.assertEqual([], report["searched"][0]["lines"])

    def test_partial_hit_does_not_hide_skips_or_invalid_text(self):
        (self.root / "broken.txt").write_bytes(b"signed\n\xff")
        (self.root / "binary.log").write_bytes(b"signed\0")
        report = self.search("--term", "SIGNED", "--file", ".planning/topic.md",
                             "--file", "missing.txt", "--file", "broken.txt", "--file", "binary.log",
                             code=2)
        self.assertEqual("incomplete", report["status"])
        self.assertEqual([3, 4], report["searched"][0]["lines"])
        self.assertEqual([{"file_number": 2, "reason": "missing"},
                          {"file_number": 3, "reason": "encoding"},
                          {"file_number": 4, "reason": "binary"}], report["skipped"])

    def test_rejects_links_traversal_and_non_files(self):
        outside = self.root.parent / "omitted.md"
        outside.write_text("signed", encoding="utf-8")
        (self.root / "alias.md").symlink_to(outside)
        (self.root / "folder").symlink_to(outside.parent, target_is_directory=True)
        (self.root / "inside.md").symlink_to(self.topic)
        (self.root / "dir.md").mkdir()
        for path in ("../omitted.md", str(outside), "folder/omitted.md", "alias.md", "inside.md",
                     "C:/omitted.md", ".git/info/file.md", ".env.log", "dir.md", "./dir.md",
                     "dir.md:secret.md", ".planning\\topic.md", "*.md"):
            with self.subTest(path=path):
                result = self.search("--file", path, "--term", "SIGNED", code=2)
                self.assertEqual([], result["searched"])
                self.assertEqual("incomplete", result["status"])
                self.assertEqual(1, len(result["skipped"]))

    def test_replaced_or_changed_file_is_not_reported_as_searched(self):
        path = ".planning/topic.md"
        original = searcher.source_path(self.root, path)
        replacement = self.planning / "second.md"
        replacement.write_text("New content.", encoding="utf-8")
        replacement.replace(self.topic)
        with mock.patch.object(searcher, "source_path", return_value=original):
            with self.assertRaisesRegex(searcher.SkippedSource, "changed"):
                searcher.search_file(self.root, path, ["new"], 10)

        original = searcher.source_path(self.root, path)
        self.topic.write_text("Longer new content.", encoding="utf-8")
        with mock.patch.object(searcher, "source_path", return_value=original):
            with self.assertRaisesRegex(searcher.SkippedSource, "changed"):
                searcher.search_file(self.root, path, ["new"], 10)


if __name__ == "__main__":
    unittest.main()
