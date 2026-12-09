"""The dependency checker must not download, write, or execute local programs."""
import hashlib
import io
import json
import os
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import install as checker
import archify_figures


def fixture(root):
    package = root / "package"
    package.mkdir()
    spec = checker.manifest()
    skills = root / "skills"
    for item in spec["skills"]:
        for name in item["required_files"]:
            path = skills / item["name"] / name
            path.parent.mkdir(parents=True, exist_ok=True)
            content = f"fixture {item['name']} {name}".encode()
            path.write_bytes(content)
            item["sha256"][name] = hashlib.sha256(content).hexdigest()
    policy = package / spec["policy"]["bundled_reference"]
    policy.parent.mkdir()
    policy.write_text("fixture policy")
    (package / "dependencies.json").write_text(json.dumps(spec))
    npm = root / "npm" / "node_modules" / spec["runtimes"]["fast-anything"]["npm_package"]
    executable = npm / "bin" / "fast-anything.js"
    executable.parent.mkdir(parents=True)
    # Any accidental execution writes outside the expected read-only surface.
    marker = root / "executed"
    executable.write_text(f'#!/bin/sh\ntouch "{marker}"\n')
    executable.chmod(0o755)
    spec["runtimes"]["fast-anything"]["entrypoint_sha256"] = [hashlib.sha256(executable.read_bytes()).hexdigest()]
    (package / "dependencies.json").write_text(json.dumps(spec))
    (npm / "package.json").write_text(json.dumps({"name": "@el4cteo/fast-anything", "version": "0.8.6",
                                                  "bin": {"fast-anything": "bin/fast-anything.js"}}))
    node = root / "node"
    node.write_text(f'#!/bin/sh\ntouch "{marker}"\n')
    node.chmod(0o755)
    paths = {"node": str(node), "fast-anything": str(executable)}
    return package, skills, paths, marker


class DependencyTests(unittest.TestCase):
    def test_production_manifest_uses_immutable_refs_and_exact_versions(self):
        spec = checker.manifest()
        for item in spec["skills"]:
            self.assertRegex(item["ref"], r"^[0-9a-f]{40}$")
            self.assertEqual(set(item["sha256"]), set(item["required_files"]))
            for value in item["sha256"].values():
                self.assertRegex(value, r"^[0-9a-f]{64}$")
        self.assertRegex(spec["runtimes"]["fast-anything"]["version"], r"^\d+\.\d+\.\d+$")
        self.assertTrue(spec["runtimes"]["fast-anything"]["integrity"].startswith("sha512-"))

    def test_default_discovery_includes_target_project_not_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp).resolve()
            with patch.object(checker.Path, "cwd", return_value=project):
                roots = checker.skill_roots()
            self.assertEqual(roots[:2], [project / ".agents/skills", project / ".codex/skills"])
            self.assertNotIn(ROOT.parent, roots)

    def test_healthy_check_never_executes_or_writes(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"ARCHIFY_BIN": ""}):
            root = Path(tmp)
            package, skills, paths, marker = fixture(root)
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with (patch.object(checker.shutil, "which", side_effect=paths.get),
                  patch.object(subprocess, "run", side_effect=AssertionError("must not execute")),
                  patch.object(subprocess, "Popen", side_effect=AssertionError("must not execute"))):
                status = checker.preflight([skills], package)
            self.assertTrue(all(ready for ready, _ in status.values()), status)
            self.assertIn("presence only", status["node"][1])
            self.assertFalse(marker.exists())
            self.assertEqual(before, {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()})

    def test_missing_or_modified_skill_and_wrong_cli_version_block(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"ARCHIFY_BIN": ""}):
            package, skills, paths, _ = fixture(Path(tmp))
            (skills / "archify/bin/archify.mjs").write_text("modified")
            (skills / "fast-anything/SKILL.md").unlink()
            metadata = Path(paths["fast-anything"]).parent.parent / "package.json"
            data = json.loads(metadata.read_text())
            data["version"] = "9.9.9"
            metadata.write_text(json.dumps(data))
            with patch.object(checker.shutil, "which", side_effect=paths.get):
                status = checker.preflight([skills], package)
            self.assertIn("pin mismatch", status["archify"][1])
            self.assertFalse(status["archify"][0])
            self.assertFalse(status["fast-anything"][0])
            self.assertFalse(status["fast-anything-cli"][0])

    def test_modified_cli_entrypoint_blocks_even_with_matching_package_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            package, _, paths, _ = fixture(Path(tmp))
            Path(paths["fast-anything"]).write_text("modified CLI")
            with patch.object(checker.shutil, "which", side_effect=paths.get):
                ready, message = checker.cli_status(checker.manifest(package)["runtimes"]["fast-anything"])
            self.assertFalse(ready)
            self.assertIn("fingerprint mismatch", message)

    def test_missing_preflight_does_not_create_installation(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"ARCHIFY_BIN": ""}):
            root = Path(tmp) / "missing"
            messages = io.StringIO()
            with (patch.object(checker.shutil, "which", return_value=None),
                  patch.object(subprocess, "run", side_effect=AssertionError("must not execute")),
                  redirect_stdout(io.StringIO()), redirect_stderr(messages)):
                self.assertEqual(checker.main(["--skills-dir", str(root)]), 1)
                self.assertEqual(checker.main(["--check", "--skills-dir", str(root)]), 1)
            self.assertFalse(root.exists())
            for item in checker.manifest()["skills"]:
                self.assertIn(f"npx skills add https://github.com/{item['repository']}/tree/{item['ref']}/{item['path']} --skill {item['name']} -a codex", messages.getvalue())
            self.assertIn("@el4cteo/fast-anything@0.8.6", messages.getvalue())
            self.assertIn("instructions for the user only", messages.getvalue())

    def test_legacy_install_options_are_rejected(self):
        for flags in (["--allow-global-cli-install"], ["--github-installer", "/tmp/arbitrary"]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                checker.main(flags)
            self.assertEqual(caught.exception.code, 2)

    def test_incomplete_local_copy_is_not_silently_bypassed(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"ARCHIFY_BIN": ""}):
            root = Path(tmp)
            package, skills, paths, _ = fixture(root)
            local = root / "local/archify"
            local.mkdir(parents=True)
            with patch.object(checker.shutil, "which", side_effect=paths.get):
                status = checker.preflight([local.parent, skills], package)
            self.assertFalse(status["archify"][0])
            self.assertIn(str(local), status["archify"][1])

    def test_renderer_rejects_unpinned_archify_override_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            package, skills, _, _ = fixture(root)
            binary = skills / "archify/bin/archify.mjs"
            binary.write_text("unreviewed executable")
            with (patch.dict(os.environ, {"ARCHIFY_BIN": str(binary)}),
                  patch.object(archify_figures, "manifest", return_value=checker.manifest(package)),
                  patch.object(subprocess, "run", side_effect=AssertionError("must not launch"))):
                with self.assertRaisesRegex(ValueError, "pin mismatch"):
                    archify_figures.find_archify()
            with patch.dict(os.environ, {"ARCHIFY_BIN": str(root / "unreviewed.js")}):
                with self.assertRaisesRegex(ValueError, "must identify the pinned package"):
                    archify_figures.find_archify()

    def test_archify_child_environment_excludes_unrelated_credentials_and_node_hooks(self):
        with patch.dict(os.environ, {"TOKEN": "secret", "NODE_OPTIONS": "--require /tmp/unknown.js",
                                     "NODE_PATH": "/tmp/unknown", "ARCHIFY_UPDATE_CHECK_DISABLED": "0"}):
            env = archify_figures.archify_environment()
        self.assertNotIn("TOKEN", env)
        self.assertNotIn("NODE_OPTIONS", env)
        self.assertNotIn("NODE_PATH", env)
        self.assertEqual(env["ARCHIFY_UPDATE_CHECK_DISABLED"], "1")


if __name__ == "__main__":
    unittest.main()
