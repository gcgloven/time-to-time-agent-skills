"""Dependency checks and a source-bound real Archify build in disposable repositories."""
from contextlib import redirect_stdout, redirect_stderr
from copy import deepcopy
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "scripts"))
import livewiki as wiki


def fixture(root, names=("archify", "hallmark")):
    pins = deepcopy(wiki.DEPENDENCY_PINS)
    for name in names:
        for relative in pins[name]["sha256"]:
            path = root / ".agents/skills" / name / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"synthetic {name} {relative}")
            pins[name]["sha256"][relative] = wiki.sha(path.read_bytes())
    return pins


class DependencyTests(unittest.TestCase):
    def test_read_only_check_without_project_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pins = fixture(root)
            config = root / "docs/wiki/src/wiki.json"
            config.parent.mkdir(parents=True)
            config.write_text("{}")
            plugin = config.with_name("plugins.py")
            plugin.write_text("raise RuntimeError('must not import this during preflight')")
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with (patch.object(wiki, "DEPENDENCY_PINS", pins), patch.object(wiki.Path, "cwd", return_value=root),
                  patch.dict(os.environ, {"ARCHIFY_BIN": ""}), patch.object(wiki.shutil, "which", return_value="/trusted/runtime"),
                  patch.object(subprocess, "run", side_effect=AssertionError("must not execute")),
                  redirect_stdout(io.StringIO()) as output):
                self.assertEqual(wiki.main(["--wiki", str(root / "docs/wiki"), "deps"]), 0)
            self.assertIn("critical files match", output.getvalue())
            self.assertEqual(before, {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()})

    def test_missing_required_and_optional_dependencies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with (patch.object(wiki, "dependency_roots", return_value=[root / "no-skills"]),
                  patch.dict(os.environ, {"ARCHIFY_BIN": ""}), patch.object(wiki.shutil, "which", return_value="/trusted/runtime"),
                  redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO())):
                self.assertEqual(wiki.main(["deps"]), 1)
                self.assertEqual(wiki.main(["deps", "--text-only"]), 0)
            self.assertFalse((root / "no-skills").exists())
            self.assertIn("BLOCKED  archify", output.getvalue())
            self.assertIn("OPTIONAL  hallmark", output.getvalue())
            for name in wiki.DEPENDENCY_PINS:
                self.assertIn(wiki.manual_skill_hint(name), output.getvalue())

    def test_optional_hallmark_absence_does_not_block(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pins = fixture(root, ("archify",))
            with (patch.object(wiki, "DEPENDENCY_PINS", pins), patch.object(wiki, "dependency_roots", return_value=[root / ".agents/skills"]),
                  patch.dict(os.environ, {"ARCHIFY_BIN": ""}), patch.object(wiki.shutil, "which", return_value="/trusted/runtime"),
                  redirect_stdout(io.StringIO()) as output):
                self.assertEqual(wiki.main(["deps"]), 0)
            self.assertIn("OPTIONAL  hallmark", output.getvalue())

    def test_renderer_checks_selected_pin_and_rejects_modified_override(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            pins = fixture(root, ("archify",))
            binary = root / ".agents/skills/archify/bin/archify.mjs"
            with (patch.object(wiki, "DEPENDENCY_PINS", pins), patch.dict(os.environ, {"ARCHIFY_BIN": str(binary)}),
                  patch.object(subprocess, "run", side_effect=AssertionError("must not execute"))):
                self.assertEqual(wiki.find_archify(SimpleNamespace(root=root), {}), binary)
                binary.write_text("modified")
                with self.assertRaisesRegex(wiki.WikiError, "pin mismatch"):
                    wiki.find_archify(SimpleNamespace(root=root), {})

    def test_archify_environment_excludes_node_hooks_and_credentials(self):
        with patch.dict(os.environ, {"PRIVATE_TOKEN": "example", "NODE_OPTIONS": "--require unknown", "NODE_PATH": "unknown"}):
            env = wiki.archify_environment()
        self.assertNotIn("PRIVATE_TOKEN", env)
        self.assertNotIn("NODE_OPTIONS", env)
        self.assertNotIn("NODE_PATH", env)
        self.assertEqual(env["ARCHIFY_UPDATE_CHECK_DISABLED"], "1")

    @unittest.skipUnless(os.environ.get("LIVEWIKI_ARCHIFY_INTEGRATION") == "1", "requires pinned Archify and Node")
    def test_vendored_builder_generates_real_source_cited_archify_sequence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            def run(*args):
                return subprocess.run(list(args), cwd=root, capture_output=True, text=True, check=True)
            run("git", "init", "-q")
            run("git", "remote", "add", "origin", "https://github.com/example/fixture.git")
            (root / "app.py").write_text("from normalize import normalize\n\ndef run(rows):\n    return normalize(rows)\n")
            (root / "normalize.py").write_text("def normalize(rows):\n    return [row.strip() for row in rows]\n")
            run("git", "add", "app.py", "normalize.py")
            run("git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "source")
            run(sys.executable, str(SKILL / "scripts/livewiki.py"), "--wiki", "docs/wiki", "init", "--title", "Fixture")
            out = root / "docs/wiki"
            src = out / "src"
            data = json.loads((src / "wiki.json").read_text())
            data.update(title="Fixture", tagline="Synthetic source-bound integration", watch=["app.py", "normalize.py"],
                        stages_label="Order", stages=[], groups=[{"id": "start", "title": "Start"}],
                        pages=[{"id": "overview", "title": "Overview", "group": "start", "summary": "Source-backed flow"}],
                        benchmarks={}, home_readings=[])
            (src / "wiki.json").write_text(json.dumps(data))
            (src / "pages/overview.md").write_text('---\nlede: The importer normalizes records.\nruns_on: Main thread\n---\n\n[Call site](sym:app:run) delegates to [normalize](sym:normalize:normalize).\n\n::figure step caption="One batch"\n')
            spec = {"schema_version": 1, "diagram_type": "sequence", "meta": {"title": "Normalize batch", "quality_profile": "showcase"},
                    "participants": [{"id": "app", "type": "backend", "label": "Importer", "sources": [{"sym": "app:run"}]},
                                     {"id": "normalize", "type": "backend", "label": "Normalize", "sources": [{"sym": "normalize:normalize"}]}],
                    "messages": [{"from": "app", "to": "normalize", "y": 175, "label": "normalize batch"},
                                 {"from": "normalize", "to": "app", "y": 240, "label": "normalized", "variant": "return"}]}
            (src / "figures/step.sequence.json").write_text(json.dumps(spec))
            builder = src / "livewiki.py"
            run(sys.executable, str(builder), "deps")
            try:
                run(sys.executable, str(builder), "build")
                run(sys.executable, str(builder), "check")
            except subprocess.CalledProcessError as exc:
                self.fail(exc.stdout + exc.stderr)
            manifest = json.loads((out / "manifest.json").read_text())
            self.assertEqual(manifest["figures"]["step"]["renderer"], "archify")
            self.assertTrue((out / "figures/step.html").is_file())
            self.assertIn("figures/step.html", (out / "overview.html").read_text())


if __name__ == "__main__":
    unittest.main()
