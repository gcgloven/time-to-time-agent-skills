#!/usr/bin/env python3
"""Check or install required optimizer skills and runtimes for Codex."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "code-efficiency-optimizer-hero"
PACKAGE_ITEMS = ("SKILL.md", "README.md", "dependencies.json", "agents",
                 "assets", "references", "examples", "scripts", "tests")


def manifest(root=ROOT):
    return json.loads((root / "dependencies.json").read_text(encoding="utf-8"))


def codex_skills():
    return Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).expanduser() / "skills"


def skill_roots(destination=None, extra=()):
    """An explicit destination is isolated; default discovery includes shared agent skills."""
    if destination is not None:
        roots = [Path(destination).expanduser()]
    else:
        roots = [Path.cwd() / ".agents" / "skills", Path.cwd() / ".codex" / "skills",
                 codex_skills(), Path.home() / ".agents" / "skills"]
    roots.extend(Path(path).expanduser() for path in extra)
    return list(dict.fromkeys(path.resolve() for path in roots))


def find_skill(item, roots):
    for root in roots:
        folder = root / item["name"]
        if not all((folder / file).is_file() for file in item["required_files"]):
            continue
        header = (folder / "SKILL.md").read_text(encoding="utf-8").split("---", 2)
        if len(header) < 3:
            continue
        if re.search(rf'^name:\s*["\']?{re.escape(item["name"])}["\']?\s*$', header[1], re.M):
            return folder
    return None


def version(command):
    executable = shutil.which(command)
    if not executable:
        return None
    try:
        result = subprocess.run([executable, "--version"], capture_output=True, text=True,
                                timeout=10, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    return (result.stdout or result.stderr).strip() or None


def preflight(roots, package=ROOT):
    spec = manifest(package)
    results = {}
    results["python"] = (sys.version_info >= (3, 10), sys.version.split()[0])
    for item in spec["skills"]:
        folder = find_skill(item, roots)
        results[item["name"]] = (folder is not None, str(folder) if folder else "missing required skill")
    node = version("node")
    match = re.search(r"(?:^v)?(\d+)\.", node or "")
    results["node"] = (bool(match and int(match.group(1)) >= 18), node or "Node.js 18+ required")
    tool = version(spec["runtimes"]["fast-anything"]["command"])
    results["fast-anything-cli"] = (bool(tool), tool or "fast-anything CLI required")
    policy = package / spec["policy"]["bundled_reference"]
    results["HERO policy"] = (policy.is_file() and policy.stat().st_size > 0,
                              "bundled required reference" if policy.is_file() else "missing bundled reference")
    return results


def display(results):
    for key, (ready, message) in results.items():
        print(f"{'OK' if ready else 'MISSING'}  {key}: {message}")
    return all(ready for ready, _ in results.values())


def install_missing(roots, destination, installer=None, *, allow_global_cli_install=False):
    spec = manifest()
    initial = preflight(roots)
    if not initial["python"][0]:
        raise ValueError("Python 3.10 or newer is required")
    if not initial["node"][0]:
        raise ValueError("Install Node.js 18 or newer first, then run this installer again")
    if not initial["HERO policy"][0]:
        raise ValueError("The source package is incomplete: its required HERO reference is missing")
    if not initial["fast-anything-cli"][0]:
        if shutil.which("fast-anything"):
            raise ValueError("Existing fast-anything CLI is not responding; repair it before continuing")
        if not allow_global_cli_install:
            raise ValueError("Fast Anything CLI is missing; install it on PATH or explicitly opt in with "
                             "--allow-global-cli-install")
        if not shutil.which("npm"):
            raise ValueError("npm is required to install the Fast Anything CLI; see its upstream installation guide")
    installer = Path(installer or codex_skills() / ".system/skill-installer/scripts/install-skill-from-github.py")
    for item in spec["skills"]:
        if find_skill(item, roots):
            continue
        if (destination / item["name"]).exists():
            raise ValueError(f"Existing {item['name']} is incomplete; repair it with your skill manager")
        if not installer.is_file():
            raise ValueError(
                f"Install {item['name']} from https://github.com/{item['repository']}/tree/"
                f"{item['ref']}/{item['path']} using your agent's skill manager, "
                f"or provide --github-installer PATH; then rerun"
            )
        subprocess.run([sys.executable, str(installer), "--repo", item["repository"],
                        "--path", item["path"], "--ref", item["ref"],
                        "--dest", str(destination)], check=True)
    if not version("fast-anything"):
        if shutil.which("fast-anything"):
            raise ValueError("Existing fast-anything CLI is not responding; repair it before continuing")
        npm = shutil.which("npm")
        if not npm:
            raise ValueError("npm is required to install the Fast Anything CLI; see its upstream installation guide")
        subprocess.run([npm, "install", "-g", spec["runtimes"]["fast-anything"]["npm_package"]], check=True)
    final = preflight(roots)
    if not display(final):
        raise ValueError("Required dependencies are still missing; optimizer installation not completed")


def copy_package(destination, source=ROOT):
    target = destination / NAME
    if target.resolve() == source.resolve():
        return target  # Direct imports can use this script to install their prerequisites.
    if target.exists():
        raise ValueError(f"{target} already exists; do not overwrite an existing skill")
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".optimizer-install-", dir=destination) as temp:
        staging = Path(temp) / NAME
        staging.mkdir()
        for name in PACKAGE_ITEMS:
            src = source / name
            if src.is_dir():
                shutil.copytree(src, staging / name,
                                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".pytest_cache", ".ruff_cache"))
            else:
                shutil.copy2(src, staging / name)
        staging.rename(target)
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Read-only dependency preflight")
    parser.add_argument("--skills-dir", type=Path, help="Explicit installation/discovery root (default: project .agents/skills)")
    parser.add_argument("--search-root", type=Path, action="append", default=[], help="Additional registered skills root")
    parser.add_argument("--github-installer", type=Path, help="Existing Codex GitHub skill installer script")
    parser.add_argument("--allow-global-cli-install", action="store_true",
                        help="Explicitly allow npm install -g for the missing Fast Anything CLI")
    args = parser.parse_args()
    destination = (args.skills_dir or Path.cwd() / ".agents" / "skills").expanduser().resolve()
    roots = skill_roots(args.skills_dir, args.search_root)
    try:
        if args.check:
            if not display(preflight(roots)):
                print("Run this installer to satisfy the required dependencies.", file=sys.stderr)
                return 1
            return 0
        target = destination / NAME
        if target.exists() and target.resolve() != ROOT.resolve():
            raise ValueError(f"{target} already exists; use the installed package's installer to repair dependencies")
        install_missing(roots, destination, args.github_installer,
                        allow_global_cli_install=args.allow_global_cli_install)
        installed = copy_package(destination)
        print(f"Ready: {installed}. Reload your agent's skill list before use.")
        return 0
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Installation incomplete: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
