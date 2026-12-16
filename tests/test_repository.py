from __future__ import annotations

import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock
from urllib.parse import unquote, urlsplit


REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "project-memory"


def load_build_module():
    path = REPO / "scripts" / "build_release.py"
    spec = importlib.util.spec_from_file_location("build_release", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot import {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class RepositoryContractTests(unittest.TestCase):
    def test_skill_frontmatter_and_name(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        match = re.match(r"\A---\n(.*?)\n---\n", text, re.DOTALL)
        self.assertIsNotNone(match)
        fields = {}
        for line in match.group(1).splitlines():
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
        self.assertEqual(set(fields), {"name", "description"})
        self.assertEqual(fields["name"], SKILL.name)
        for trigger in ("audit", "migrate", "evolve", ".planning"):
            self.assertIn(trigger, fields["description"])

    def test_skill_references_exist(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        links = re.findall(r"\[[^]]+\]\((references/[^)#]+\.md)\)", text)
        self.assertGreaterEqual(len(links), 5)
        for link in links:
            self.assertTrue((SKILL / link).is_file(), link)

    def test_new_and_existing_project_guides_are_discoverable(self):
        english = REPO / "docs" / "workflows.md"
        chinese = REPO / "docs" / "workflows.zh-CN.md"
        self.assertTrue(english.is_file())
        self.assertTrue(chinese.is_file())
        self.assertIn("(docs/workflows.md)", (REPO / "README.md").read_text(encoding="utf-8"))
        self.assertIn(
            "(docs/workflows.zh-CN.md)",
            (REPO / "README.zh-CN.md").read_text(encoding="utf-8"),
        )

    def test_skill_routes_directly_to_initialization_protocol(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertRegex(
            text,
            r"\[[^]]+\]\(references/initialization\.md\)",
        )

    def test_openai_ui_metadata_contract(self):
        text = (SKILL / "agents" / "openai.yaml").read_text(encoding="utf-8")
        short = re.search(r'^\s*short_description:\s*"([^"]+)"\s*$', text, re.MULTILINE)
        prompt = re.search(r'^\s*default_prompt:\s*"([^"]+)"\s*$', text, re.MULTILINE)
        self.assertIsNotNone(short)
        self.assertIsNotNone(prompt)
        self.assertGreaterEqual(len(short.group(1)), 25)
        self.assertLessEqual(len(short.group(1)), 64)
        self.assertIn("$project-memory", prompt.group(1))

    def test_long_references_have_contents(self):
        for path in (SKILL / "references").glob("*.md"):
            text = path.read_text(encoding="utf-8")
            if len(text.splitlines()) > 100:
                self.assertIn("## Contents", text, path.name)

    def test_manifests_share_identity_and_version(self):
        codex = json.loads((REPO / ".codex-plugin" / "plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((REPO / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        antigravity = json.loads((REPO / ".antigravity-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(codex["name"], "project-memory")
        self.assertEqual(claude["name"], codex["name"])
        self.assertEqual(claude["version"], codex["version"])
        self.assertEqual(antigravity["name"], codex["name"])
        self.assertEqual(antigravity["version"], codex["version"])
        self.assertEqual(codex["skills"], "./skills/")
        self.assertRegex(codex["version"], r"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$")
        self.assertEqual(codex.get("license"), "MIT")

    def test_entry_markers_and_schema_are_consistent(self):
        entry = (SKILL / "references" / "entrypoints.md").read_text(encoding="utf-8")
        context = (SKILL / "references" / "core-templates.md").read_text(encoding="utf-8")
        migration = (SKILL / "references" / "migration.md").read_text(encoding="utf-8")
        self.assertIn("<!-- project-memory:start schema=1 -->", entry)
        self.assertIn("<!-- project-memory:start schema=1 ruleset=1 -->", entry)
        self.assertIn("<!-- project-memory:end -->", entry)
        self.assertIn("Project Memory schema: 1", context)
        self.assertIn("Project Memory ruleset: 1", context)
        self.assertIn("schema=1", migration)
        self.assertIn("ruleset=1", migration)

    def test_ruleset_health_assets_and_public_guidance_are_discoverable(self):
        health = SKILL / "references" / "health.md"
        router = SKILL / "scripts" / "route_project_memory.py"
        self.assertTrue(health.is_file())
        self.assertTrue(router.is_file())

        for name in ("README.md", "README.zh-CN.md"):
            text = (REPO / name).read_text(encoding="utf-8")
            self.assertIn("ruleset 1", text)
            self.assertIn("--health", text)
            self.assertIn("--format json", text)
            self.assertIn("--baseline-sha256", text)
            self.assertIn("route_project_memory.py", text)
            self.assertIn("advisory", text)

        english_workflow = (REPO / "docs" / "workflows.md").read_text(encoding="utf-8")
        chinese_workflow = (REPO / "docs" / "workflows.zh-CN.md").read_text(
            encoding="utf-8"
        )
        self.assertNotIn("high-level state", english_workflow)
        self.assertNotIn("高层状态", chinese_workflow)
        self.assertIn("ruleset opt-in", english_workflow)
        self.assertIn("ruleset 1", chinese_workflow)
        self.assertIn("partial or blocked", english_workflow)
        self.assertIn("部分完成或受阻", chinese_workflow)
        self.assertIn("trust anchor", (REPO / "README.md").read_text(encoding="utf-8"))
        self.assertIn("可信锚点", (REPO / "README.zh-CN.md").read_text(encoding="utf-8"))
        self.assertNotIn("exact fact fan-out", health.read_text(encoding="utf-8"))
        self.assertIn("guard_passed", health.read_text(encoding="utf-8"))

    def test_release_inputs_have_no_machine_path_or_junk(self):
        roots = [SKILL, REPO / ".codex-plugin", REPO / ".claude-plugin",
                 REPO / ".antigravity-plugin", REPO / "rules"]
        for root in roots:
            for path in root.rglob("*"):
                if not path.is_file():
                    continue
                self.assertNotEqual(path.name, ".DS_Store")
                if path.suffix in {".md", ".yaml", ".json", ".py"}:
                    text = path.read_text(encoding="utf-8")
                    self.assertNotRegex(text, r"/(?:Users|home)/[^/<`\s]+/")
                    self.assertNotIn("[TODO:", text)

    def test_repository_relative_markdown_links_resolve(self):
        link_re = re.compile(r"(?<!!)\[[^]\n]+\]\((<[^>\n]+>|[^\s)]+)")
        paths = (
            list(REPO.glob("*.md"))
            + list((REPO / "docs").rglob("*.md"))
            + list((SKILL / "references").glob("*.md"))
        )
        paths.append(SKILL / "SKILL.md")
        for path in paths:
            text = path.read_text(encoding="utf-8")
            text = re.sub(r"(?ms)^```.*?^```\s*$", "", text)
            text = re.sub(r"(?ms)^~~~.*?^~~~\s*$", "", text)
            for raw in link_re.findall(text):
                target = raw[1:-1] if raw.startswith("<") and raw.endswith(">") else raw
                parsed = urlsplit(target)
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue
                resolved = (path.parent / unquote(parsed.path)).resolve()
                self.assertTrue(resolved.exists(), f"{path.relative_to(REPO)} -> {target}")

    def test_migration_requires_zero_write_item_approval(self):
        text = (SKILL / "references" / "migration.md").read_text(encoding="utf-8")
        lowered = text.lower()
        self.assertIn("zero-write", lowered)
        self.assertRegex(text, r"MIG-\d{2}")
        self.assertRegex(lowered, r"item[- ]by[- ]item")
        self.assertIn("conversation", lowered)
        self.assertRegex(
            lowered,
            r"must not\s+create,\s+modify,\s+delete,\s+move,\s+or\s+rename",
        )
        self.assertIn("validation-closed", lowered)
        self.assertIn("atomic execution group", lowered)
        self.assertIn("not implicit permission", lowered)
        self.assertRegex(lowered, r"backup.+own `mig-\*` item")

    def test_migration_approval_expires_when_baseline_changes(self):
        text = (SKILL / "references" / "migration.md").read_text(encoding="utf-8")
        lowered = text.lower()
        self.assertIn("baseline", lowered)
        self.assertRegex(
            lowered,
            r"(?:affected approval(?: items|s)?|approval(?: items|s)? for affected items)\s+expire",
        )
        self.assertRegex(lowered, r"re-(?:audit|read|propose)")

    def test_collaborative_evolution_safety_contract(self):
        text = (SKILL / "references" / "evolution.md").read_text(encoding="utf-8")
        for phrase in (
            "30",
            "14",
            "3",
            "批准试用",
            "修改后试用",
            "驳回",
            "延后",
            "保持安静",
        ):
            self.assertIn(phrase, text)
        lowered = text.lower()
        self.assertTrue("cannot" in lowered or "不得" in text)
        self.assertIn("github", lowered)


class ReleaseBuildTests(unittest.TestCase):
    def test_packaged_clis_run_outside_repository(self):
        build_release = load_build_module()
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            project = root / "project"
            shutil.copytree(REPO / "tests/fixtures/health/healthy-ruleset", project)
            for artifact in build_release.build(REPO, root / "dist"):
                if artifact.suffix != ".zip":
                    continue
                with self.subTest(archive=artifact.name):
                    extracted = root / artifact.stem
                    with zipfile.ZipFile(artifact) as archive:
                        self.assertIsNone(archive.testzip())
                        archive.extractall(extracted)
                    packaged_skill = extracted / "project-memory"
                    if (packaged_skill / "skills").exists():
                        packaged_skill /= "skills/project-memory"
                    scripts = packaged_skill / "scripts"
                    self.assertTrue((scripts / "markdown_links.py").is_file())
                    commands = (
                        ("validate_project_memory.py", ["--health", "--format", "json"]),
                        ("route_project_memory.py", ["--kind", "stable-intent", "--format", "json"]),
                        ("search_project_memory.py", ["--file", ".planning/context.md",
                                                      "--term", "small example service", "--format", "json"]),
                    )
                    for script, options in commands:
                        result = subprocess.run(
                            [sys.executable, "-E", str(scripts / script), str(project), *options],
                            cwd=root, text=True, capture_output=True, check=False,
                        )
                        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                        self.assertFalse((scripts / "__pycache__").exists())
                        payload = json.loads(result.stdout)
                        if script.startswith("validate"):
                            self.assertTrue(payload["guard_passed"])
                            self.assertEqual([], payload["issues"])
                        elif script.startswith("route"):
                            self.assertEqual(".planning/context.md", payload["primary_path"])
                        else:
                            self.assertEqual("matches", payload["status"])
                            self.assertEqual(1, payload["searched"][0]["matching_lines"])

    def make_release_repo(self, root: Path) -> Path:
        repo = root / "repo"
        inputs = {
            "LICENSE": "Synthetic license\n",
            **{f".{host}-plugin/plugin.json": '{"name":"project-memory","version":"0.2.0"}\n'
               for host in ("codex", "claude", "antigravity")},
            "rules/AGENTS.md": "# Project rule\n",
            **{f"skills/project-memory/{name}": "Synthetic skill component\n"
               for name in load_build_module().SKILL_FILES},
        }
        for relative, content in inputs.items():
            path = repo / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        return repo

    def assert_symlink_rejected_before_read_or_write(self, repo: Path, dist: Path):
        build_release = load_build_module()
        with mock.patch.object(build_release, "load_version") as load_version:
            with self.assertRaisesRegex(SystemExit, "must not contain symlinks"):
                build_release.build(repo, dist)
            load_version.assert_not_called()
        self.assertFalse(dist.exists())

    def test_rejects_symlinked_selected_files_before_any_output(self):
        for relative in (
            "LICENSE",
            ".codex-plugin/plugin.json",
            ".claude-plugin/plugin.json",
            ".antigravity-plugin/plugin.json",
            "rules/AGENTS.md",
            "skills/project-memory/references/recall.md",
        ):
            with self.subTest(input=relative), tempfile.TemporaryDirectory() as temp:
                root = Path(temp).resolve()
                repo = self.make_release_repo(root)
                source = repo / relative
                outside = root / "external-input"
                source.rename(outside)
                source.symlink_to(outside)
                self.assert_symlink_rejected_before_read_or_write(repo, root / "dist")

    def test_rejects_symlinked_skill_root_and_input_ancestors(self):
        for relative in (
            "skills/project-memory",
            "skills",
            ".codex-plugin",
            ".claude-plugin",
            ".antigravity-plugin",
            "rules",
            "skills/project-memory/references",
        ):
            for internal_target in (False, True):
                with self.subTest(input=relative, internal=internal_target):
                    with tempfile.TemporaryDirectory() as temp:
                        root = Path(temp).resolve()
                        repo = self.make_release_repo(root)
                        source = repo / relative
                        target = (repo if internal_target else root) / "moved-input"
                        source.rename(target)
                        source.symlink_to(target, target_is_directory=True)
                        self.assert_symlink_rejected_before_read_or_write(
                            repo, root / "dist"
                        )

    def test_rejects_input_paths_outside_repository(self):
        build_release = load_build_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            repo = self.make_release_repo(root)
            outside = root / "external-input"
            outside.write_text("Synthetic external content\n", encoding="utf-8")
            for path in (outside, repo / ".." / outside.name):
                with self.subTest(path=path):
                    with self.assertRaisesRegex(SystemExit, "outside repository"):
                        build_release.validate_input_path(repo, path)

    def test_normalizes_repository_parent_alias_before_input_checks(self):
        build_release = load_build_module()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            repo = self.make_release_repo(root / "real-parent")
            alias = root / "parent-alias"
            alias.symlink_to(repo.parent, target_is_directory=True)
            artifacts = build_release.build(alias / repo.name, root / "dist")
            self.assertEqual(len(artifacts), 5)
            self.assertTrue(all(path.is_file() for path in artifacts))
            with zipfile.ZipFile(artifacts[0]) as archive:
                self.assertEqual(
                    archive.read("project-memory/LICENSE"), b"Synthetic license\n"
                )

    def test_host_version_mismatch_stops_before_packaging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = self.make_release_repo(root)
            (repo / ".antigravity-plugin/plugin.json").write_text(
                '{"name":"project-memory","version":"0.9.0"}', encoding="utf-8"
            )
            with self.assertRaisesRegex(SystemExit, "versions disagree"):
                load_build_module().build(repo, root / "dist")
            self.assertFalse((root / "dist").exists())

    def test_only_exact_skill_paths_are_packaged(self):
        for name, expected in (
            ("references/working-notes.md", "Unexpected files"),
            ("scripts/draft.py", "Unexpected files"),
            ("scripts/project_paths.py", "Missing skill files"),
        ):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                repo = self.make_release_repo(root)
                path = repo / "skills/project-memory" / name
                if expected == "Missing skill files":
                    path.unlink()
                else:
                    path.write_text("Local only", encoding="utf-8")
                with self.assertRaisesRegex(SystemExit, expected):
                    load_build_module().build(repo, root / "dist")
                self.assertFalse((root / "dist").exists())

    def test_all_packages_exclude_private_records_and_unselected_rules(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            repo = self.make_release_repo(root)
            for name in (".planning/ideas.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md",
                         "rules/local-only.md", "hooks.json", "mcp_config.json", "scratch/notes.md"):
                path = repo / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"synthetic-PRIVATE-sentinel")
            for artifact in load_build_module().build(repo, root / "dist"):
                if artifact.suffix != ".zip":
                    continue
                with self.subTest(package=artifact.name), zipfile.ZipFile(artifact) as archive:
                    for name in archive.namelist():
                        self.assertNotIn(b"synthetic-PRIVATE-sentinel", archive.read(name))
                        self.assertNotIn(".planning/", name)
                    self.assertEqual("antigravity-plugin" in artifact.name,
                                     "project-memory/rules/AGENTS.md" in archive.namelist())

    def test_builds_deterministic_allowlisted_archives(self):
        build_release = load_build_module()
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second:
            first_paths = build_release.build(REPO, Path(first))
            second_paths = build_release.build(REPO, Path(second))
            first_zips = [path for path in first_paths if path.suffix == ".zip"]
            second_zips = [path for path in second_paths if path.suffix == ".zip"]
            self.assertEqual([path.name for path in first_zips], [path.name for path in second_zips])
            for left, right in zip(first_zips, second_zips):
                self.assertEqual(hashlib.sha256(left.read_bytes()).digest(), hashlib.sha256(right.read_bytes()).digest())

            standalone, codex, claude, antigravity = first_zips
            with zipfile.ZipFile(antigravity) as archive:
                self.assertEqual(
                    archive.read("project-memory/rules/AGENTS.md"),
                    (REPO / "rules/AGENTS.md").read_bytes(),
                )
                self.assertIn("project-memory/plugin.json", archive.namelist())
                self.assertIn("project-memory/skills/project-memory/SKILL.md", archive.namelist())
            with zipfile.ZipFile(standalone) as archive:
                names = set(archive.namelist())
                self.assertIn("project-memory/SKILL.md", names)
                self.assertIn("project-memory/LICENSE", names)
                self.assertIn("project-memory/references/initialization.md", names)
                self.assertIn("project-memory/references/migration.md", names)
                self.assertIn("project-memory/references/health.md", names)
                self.assertIn("project-memory/scripts/route_project_memory.py", names)
                self.assertNotIn("project-memory/README.md", names)
                self.assertFalse(any(".codex-plugin" in name or ".claude-plugin" in name for name in names))
            with zipfile.ZipFile(codex) as archive:
                names = set(archive.namelist())
                self.assertIn("project-memory/.codex-plugin/plugin.json", names)
                self.assertIn("project-memory/skills/project-memory/SKILL.md", names)
                self.assertIn(
                    "project-memory/skills/project-memory/references/initialization.md",
                    names,
                )
                self.assertIn(
                    "project-memory/skills/project-memory/references/migration.md",
                    names,
                )
                self.assertIn(
                    "project-memory/skills/project-memory/references/health.md",
                    names,
                )
                self.assertIn(
                    "project-memory/skills/project-memory/scripts/route_project_memory.py",
                    names,
                )
                self.assertFalse(any(".claude-plugin" in name for name in names))
            with zipfile.ZipFile(claude) as archive:
                names = set(archive.namelist())
                self.assertIn("project-memory/.claude-plugin/plugin.json", names)
                self.assertIn("project-memory/skills/project-memory/SKILL.md", names)
                self.assertIn(
                    "project-memory/skills/project-memory/references/initialization.md",
                    names,
                )
                self.assertIn(
                    "project-memory/skills/project-memory/references/migration.md",
                    names,
                )
                self.assertIn(
                    "project-memory/skills/project-memory/references/health.md",
                    names,
                )
                self.assertIn(
                    "project-memory/skills/project-memory/scripts/route_project_memory.py",
                    names,
                )
                self.assertFalse(any(".codex-plugin" in name for name in names))


if __name__ == "__main__":
    unittest.main()
