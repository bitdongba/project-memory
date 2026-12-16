#!/usr/bin/env python3
"""Find literal evidence in explicitly selected UTF-8 files. Return locations only."""

from __future__ import annotations

import argparse
import json
import os
import stat
import sys
import unicodedata
from pathlib import Path, PurePosixPath

if __name__ == "__main__":
    sys.dont_write_bytecode = True  # The skill may live inside the audited project.

from project_paths import is_portable_relative_path


TEXT_SUFFIXES = {".md", ".markdown", ".txt", ".rst", ".json", ".jsonl", ".ndjson", ".tsv", ".csv", ".log"}


class SkippedSource(Exception):
    """Only expose a controlled reason, never a path, input line or exception."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


def fold(text: str) -> str:
    return unicodedata.normalize("NFKC", text).casefold()


def source_path(root: Path, name: str) -> tuple[Path, os.stat_result]:
    """Reject traversal, links (including parents), devices and private control files."""
    path = PurePosixPath(name)
    if not is_portable_relative_path(name) or ":" in name or path.suffix.lower() not in TEXT_SUFFIXES:
        raise SkippedSource("unsupported_path")
    current = root
    for part in path.parts:
        if part.casefold() in {".git", ".hg", ".svn"} or part.casefold().startswith(".env"):
            raise SkippedSource("unsupported_path")
        current /= part
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise SkippedSource("link")
    if not stat.S_ISREG(info.st_mode):
        raise SkippedSource("not_regular")
    current.resolve(strict=True).relative_to(root)
    return current, info


def _open_readonly(path: str, flags: int) -> int:
    # Avoid following a replaced final symlink or blocking on a replacement FIFO.
    return os.open(path, flags | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))


def search_file(root: Path, name: str, terms: list[str], limit: int) -> dict:
    path, expected = source_path(root, name)
    locations = []
    matching_lines = 0
    with open(path, "r", encoding="utf-8-sig", opener=_open_readonly) as source:
        if not os.path.samestat(expected, os.fstat(source.fileno())):
            raise SkippedSource("changed")
        for line_no, line in enumerate(source, 1):
            if "\x00" in line:
                raise SkippedSource("binary")
            value = fold(line)
            if any(term in value for term in terms):
                matching_lines += 1
                if len(locations) < limit:
                    locations.append(line_no)
        final = os.fstat(source.fileno())
        if (expected.st_size, expected.st_mtime_ns) != (final.st_size, final.st_mtime_ns):
            raise SkippedSource("changed")
    return {"matching_lines": matching_lines, "lines": locations, "truncated": matching_lines > limit}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--file", action="append", required=True, help="approved root-relative file, repeatable")
    parser.add_argument("--term", action="append", required=True, help="literal or alias, repeat for OR")
    parser.add_argument("--limit", type=int, default=10, help="maximum line locations per file")
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args()
    terms = [fold(term).strip() for term in args.term]
    if args.limit < 1 or not all(terms):
        parser.error("use nonblank terms and a positive limit")
    try:
        root = args.project_root.resolve(strict=True)
        if not root.is_dir():
            parser.error("expected a project directory")
    except (OSError, RuntimeError, ValueError):
        parser.error("project root unavailable")

    searched = []
    skipped = []
    seen = set()
    for number, name in enumerate(args.file, 1):
        if name in seen:
            continue
        seen.add(name)
        try:
            result = search_file(root, name, terms, args.limit)
        except SkippedSource as exc:
            reason = exc.reason
        except UnicodeError:
            reason = "encoding"
        except FileNotFoundError:
            reason = "missing"
        except (OSError, ValueError, RuntimeError):
            reason = "unreadable"
        else:
            searched.append({"path": name, **result})
            continue
        skipped.append({"file_number": number, "reason": reason})

    matches = sum(item["matching_lines"] for item in searched)
    status = "incomplete" if skipped else ("matches" if matches else "no_matches")
    if args.format == "json":
        print(json.dumps({"status": status, "searched": searched, "skipped": skipped}, ensure_ascii=False))
    else:
        for item in searched:
            numbers = ", ".join(map(str, item["lines"])) or "-"
            suffix = " (more locations omitted)" if item["truncated"] else ""
            print(f'{item["path"]}: {item["matching_lines"]} matching lines: {numbers}{suffix}')
        for item in skipped:
            print(f'File #{item["file_number"]} skipped: {item["reason"]}')
        print(f"{status} (selected files only)")
    return 2 if skipped else (0 if matches else 1)


if __name__ == "__main__":
    sys.exit(main())
