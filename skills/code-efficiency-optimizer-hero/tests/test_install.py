"""Dependency enforcement tests with isolated skill directories."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import install as installer  # noqa: E402 - standalone skill script


def fake_skill(root, name):
    item = next(item for item in installer.manifest()["skills"] if item["name"] == name)
    for file in item["required_files"]:
        path = root / name / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nname: {name}\ndescription: Test fixture\n---\n" if file == "SKILL.md" else "fixture")


def ready_version(command):
    return {"node": "v22.0.0", "fast-anything": "fast-anything 0.8.6"}.get(command)


class DependencyTests(unittest.TestCase):
    def test_default_discovery_includes_target_project_not_collection(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp).resolve()
            with patch.object(installer.Path, "cwd", return_value=project):
                roots = installer.skill_roots()
            self.assertEqual(roots[:2], [project / ".agents/skills", project / ".codex/skills"])
            self.assertNotIn(ROOT.parent, roots)

    def test_default_install_destination_is_project_local(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp).resolve()
            with (patch.object(installer.Path, "cwd", return_value=project),
                  patch.object(sys, "argv", ["install.py"]),
                  patch.object(installer, "install_missing") as missing,
                  patch.object(installer, "copy_package") as copy):
                self.assertEqual(installer.main(), 0)
            destination = project / ".agents/skills"
            self.assertEqual(missing.call_args.args[1], destination)
            copy.assert_called_once_with(destination)

    @patch.object(installer, "version", side_effect=ready_version)
    def test_preflight_requires_both_skills_and_archify_package(self, _version):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertFalse(all(value[0] for value in installer.preflight([root]).values()))
            fake_skill(root, "archify")
            fake_skill(root, "fast-anything")
            self.assertTrue(all(value[0] for value in installer.preflight([root]).values()))
            (root / "archify/bin/archify.mjs").unlink()
            self.assertFalse(installer.preflight([root])["archify"][0])

    @patch.object(installer, "version", side_effect=lambda command: "v16.1.0" if command == "node" else None)
    def test_missing_runtime_blocks_preflight(self, _version):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_skill(root, "archify")
            fake_skill(root, "fast-anything")
            status = installer.preflight([root])
            self.assertFalse(status["node"][0])
            self.assertFalse(status["fast-anything-cli"][0])

    @patch.object(installer, "version", side_effect=ready_version)
    def test_incomplete_dependency_is_not_overwritten(self, _version):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            old = root / "archify"
            old.mkdir()
            (old / "SKILL.md").write_text("existing private content")
            with self.assertRaisesRegex(ValueError, "incomplete"):
                installer.install_missing([root], root, root / "missing-installer.py")
            self.assertEqual((old / "SKILL.md").read_text(), "existing private content")

    @patch.object(installer, "version", side_effect=ready_version)
    def test_missing_dependencies_install_into_explicit_root_before_copy(self, _version):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            helper = root / "installer.py"
            helper.touch()
            destination = root / "skills"
            commands = []

            def simulate_install(command, **kwargs):
                commands.append(command)
                path = command[command.index("--path") + 1]
                fake_skill(destination, Path(path).name)

            with patch.object(installer.subprocess, "run", side_effect=simulate_install):
                installer.install_missing([destination], destination, helper)
            self.assertEqual(len(commands), 2)
            self.assertTrue(all(value[0] for value in installer.preflight([destination]).values()))
            target = installer.copy_package(destination)
            self.assertTrue((target / "SKILL.md").is_file())
            self.assertTrue((target / "dependencies.json").is_file())
            with self.assertRaisesRegex(ValueError, "already exists"):
                installer.copy_package(destination)

    def test_cli_is_installed_only_when_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fake_skill(root, "archify")
            fake_skill(root, "fast-anything")
            installed = False
            commands = []

            def version(command):
                return "v22.0.0" if command == "node" else ("fast-anything 1.0" if installed else None)

            def run(command, **kwargs):
                nonlocal installed
                commands.append(command)
                installed = True

            with (patch.object(installer, "version", side_effect=version),
                  patch.object(installer.shutil, "which", side_effect=lambda name: "/fixture/npm" if name == "npm" else None),
                  patch.object(installer.subprocess, "run", side_effect=run)):
                with self.assertRaisesRegex(ValueError, "allow-global-cli-install"):
                    installer.install_missing([root], root, root / "unused.py")
                self.assertEqual(commands, [])
                installer.install_missing([root], root, root / "unused.py", allow_global_cli_install=True)
                self.assertEqual(commands, [["/fixture/npm", "install", "-g", "@el4cteo/fast-anything"]])
                installer.install_missing([root], root, root / "unused.py")
                self.assertEqual(len(commands), 1)


if __name__ == "__main__":
    unittest.main()
