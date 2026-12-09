#!/usr/bin/env python3
"""Read-only dependency checker; the historical filename is kept for compatibility."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]


def manifest(root=ROOT):
    return json.loads((root / "dependencies.json").read_text(encoding="utf-8"))


def codex_skills():
    return Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))).expanduser() / "skills"


def skill_roots(destination=None, extra=()):
    """An explicit discovery directory is isolated; default checks project and user roots."""
    if destination is not None:
        roots = [Path(destination).expanduser()]
    else:
        roots = [Path.cwd() / ".agents/skills", Path.cwd() / ".codex/skills",
                 codex_skills(), Path.home() / ".agents/skills"]
    roots.extend(Path(path).expanduser() for path in extra)
    return list(dict.fromkeys(path.resolve() for path in roots))


def check_skill(item, folder):
    """Compare critical installed files against the immutable upstream release fingerprints."""
    folder = Path(folder)
    if not re.fullmatch(r"[0-9a-f]{40}", item["ref"]):
        return False, f"{item['name']}: dependency reference is not an immutable commit"
    if set(item["required_files"]) != set(item["sha256"]):
        return False, f"{item['name']}: incomplete fingerprint manifest"
    for name in item["required_files"]:
        path = folder / name
        if not path.is_file():
            return False, f"missing {path}"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != item["sha256"][name]:
            return False, f"pin mismatch: {path} (expected {item['release']} / {item['ref'][:12]})"
    return True, f"{folder} (critical files match {item['ref'][:12]})"


def locate_skill(item, roots):
    """Return the first registered copy, including an incomplete one; never silently bypass it."""
    if item["name"] == "archify" and os.environ.get("ARCHIFY_BIN"):
        binary = Path(os.environ["ARCHIFY_BIN"]).expanduser()
        if binary.name != "archify.mjs" or binary.parent.name != "bin":
            raise ValueError("ARCHIFY_BIN must identify the pinned package's bin/archify.mjs")
        return binary.parent.parent.resolve()
    for root in roots:
        folder = Path(root) / item["name"]
        if folder.exists() or folder.is_symlink():
            return folder
    return None


def cli_status(spec):
    """Inspect the npm package metadata tied to the PATH entry; do not launch it."""
    executable = shutil.which(spec["command"])
    if not executable:
        return False, f"{spec['command']} not on PATH; expected {spec['npm_package']}@{spec['version']}"
    target = Path(executable).resolve()
    for parent in target.parents:
        metadata = parent / "package.json"
        if not metadata.is_file():
            continue
        data = json.loads(metadata.read_text(encoding="utf-8"))
        if data.get("name") != spec["npm_package"]:
            continue
        entries = data.get("bin", {})
        entrypoint = entries.get(spec["command"]) if isinstance(entries, dict) else entries
        if not entrypoint or (parent / entrypoint).resolve() != target:
            return False, f"cannot associate {executable} with the declared npm entrypoint"
        if data.get("version") != spec["version"]:
            return False, f"{executable}: version {data.get('version')} != pinned {spec['version']}"
        if hashlib.sha256(target.read_bytes()).hexdigest() not in spec["entrypoint_sha256"]:
            return False, f"{executable}: pinned npm entrypoint fingerprint mismatch"
        return True, f"{executable} (metadata and entrypoint match {spec['version']}; not a full integrity attestation)"
    return False, f"cannot verify pinned npm package metadata for {executable}; review installation separately"


def preflight(roots, package=ROOT):
    spec = manifest(package)
    results = {"python": (sys.version_info >= (3, 10), sys.version.split()[0])}
    for item in spec["skills"]:
        folder = locate_skill(item, roots)
        results[item["name"]] = check_skill(item, folder) if folder else (
            False, f"missing pinned {item['name']} {item['release']} ({item['ref'][:12]})")
    node = shutil.which("node")
    results["node"] = (bool(node), f"{node} (presence only; confirm Node.js 18+ separately before execution)" if node else "Node.js 18+ required")
    results["fast-anything-cli"] = cli_status(spec["runtimes"]["fast-anything"])
    policy = package / spec["policy"]["bundled_reference"]
    results["HERO policy"] = (policy.is_file() and policy.stat().st_size > 0,
                              "bundled required reference" if policy.is_file() else "missing bundled reference")
    return results


def display(results):
    for key, (ready, message) in results.items():
        print(f"{'OK' if ready else 'BLOCKED'}  {key}: {message}", flush=True)
    return all(ready for ready, _ in results.values())


def manual_install_hints(results, spec):
    """Return human-only setup instructions as text, never execute them."""
    lines = ["Human setup required. Review these pinned sources before installing or replacing anything:"]
    for item in spec["skills"]:
        if not results[item["name"]][0]:
            url = f"https://github.com/{item['repository']}/tree/{item['ref']}/{item['path']}"
            lines.append(f"  npx skills add {url} --skill {item['name']} -a codex")
    if not results["fast-anything-cli"][0]:
        tool = spec["runtimes"]["fast-anything"]
        lines.append(f"  Fast Anything CLI: {tool['npm_package']}@{tool['version']}; see the manual npm instructions in README.md.")
    if not results["python"][0] or not results["node"][0]:
        lines.append("  Required runtimes: Python 3.10+ and Node.js 18+; use your approved system tooling.")
    if not results["HERO policy"][0]:
        lines.append("  The bundled HERO reference is missing; review and repair the HERO skill package manually.")
    lines.append("These are instructions for the user only. Rerun the read-only check after manual setup.")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Read-only check (also the default)")
    parser.add_argument("--skills-dir", type=Path, help="Explicit discovery root; never an installation destination")
    parser.add_argument("--search-root", type=Path, action="append", default=[], help="Additional registered skills root")
    args = parser.parse_args(argv)
    try:
        results = preflight(skill_roots(args.skills_dir, args.search_root))
        if not display(results):
            print(manual_install_hints(results, manifest()), file=sys.stderr)
            return 1
        print("Read-only checks passed. Confirm the approved runtime version and dependency provenance before use.")
        return 0
    except (OSError, ValueError, TypeError, KeyError) as exc:
        print(f"Dependency check incomplete: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
