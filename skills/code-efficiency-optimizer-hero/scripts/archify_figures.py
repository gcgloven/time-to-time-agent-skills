"""Build and audit required Archify artifacts for each frozen review capture."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from install import check_skill, locate_skill, manifest, skill_roots

KINDS = ("architecture", "sequence")
LABELS = {"architecture": "Archify architecture", "sequence": "Archify execution sequence"}
GATES = ("validate", "deliver", "check", "browser-check")


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def jobs(pair):
    """Validate the native candidate contract before any build work."""
    policy = pair.get("figure_policy", "required")
    if policy not in ("required", "illustrative-only"):
        raise ValueError("Archify figure_policy must be required or illustrative-only")
    planned = []
    for side in ("baseline", "treatment"):
        if side not in pair:
            continue
        capture = pair[side]
        if policy == "illustrative-only":
            if capture["evidence_kind"] != "illustrative" or "archify" in capture:
                raise ValueError("Archify illustrative-only is reserved for fictional captures without candidates")
            continue
        revision = capture.get("source_revision", "")
        config = capture.get("archify")
        if not isinstance(config, dict) or not re.fullmatch(r"[0-9a-f]{40}", revision):
            raise ValueError(f"{side}: Archify requires source_revision and archify candidates for architecture and sequence")
        if not isinstance(config.get("repo_root"), str) or not config["repo_root"].strip():
            raise ValueError(f"{side}: Archify requires the capture's source snapshot repo_root")
        for kind in KINDS:
            spec = config.get(kind)
            if not isinstance(spec, dict) or spec.get("diagram_type") != kind:
                raise ValueError(f"{side}: Archify {kind} candidate required")
            meta = spec.get("meta", {})
            if meta.get("quality_profile", "showcase") not in ("showcase", "standard"):
                raise ValueError(f"{side}: Archify {kind} quality_profile must be showcase or standard")
            if meta.get("repository", {}).get("revision") != revision:
                raise ValueError(f"{side}: Archify {kind} repository revision must match source_revision")
            nodes = spec.get("components" if kind == "architecture" else "participants", [])
            code_nodes = [n for n in nodes if n.get("type") != "external"]
            if not code_nodes or any(not n.get("sources") or any(
                    not s.get("path") or type(s.get("line")) is not int or s["line"] < 1
                    for s in n["sources"]) for n in code_nodes):
                raise ValueError(f"{side}: Archify {kind} requires source line citations for code-owning nodes")
            # Output paths are owned by the builder, not by the candidate.
            spec = {**spec, "meta": {**meta, "output": f"{kind}.html",
                                     "quality_profile": meta.get("quality_profile", "showcase")}}
            planned.append((side, kind, capture, spec))
    return planned


def find_archify():
    item = next(item for item in manifest()["skills"] if item["name"] == "archify")
    folder = locate_skill(item, skill_roots())
    if folder is None:
        raise ValueError("Pinned Archify is required; see dependencies.json")
    ready, detail = check_skill(item, folder)
    if not ready:
        raise ValueError(f"Archify dependency check failed: {detail}")
    return (folder / "bin/archify.mjs").resolve()


def archify_environment():
    """Pass only the local runtime/display configuration, not unrelated credentials."""
    keys = ("PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT",
            "TMPDIR", "TMP", "TEMP", "LANG", "LC_ALL", "LC_CTYPE",
            "DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "XDG_CACHE_HOME",
            "ARCHIFY_CHROME")
    env = {key: os.environ[key] for key in keys if key in os.environ}
    # The pinned renderer supports separate update checks; local wiki generation
    # should not contact the update service without separate authorization.
    env["ARCHIFY_UPDATE_CHECK_DISABLED"] = "1"
    return env


def verify_receipts(kind, spec_data, html_data, summary, delivery):
    """Check the recorded successful CLI gates and exact artifact/spec bytes."""
    if (summary.get("ok") is not True or summary.get("command") != "finalize"
            or summary.get("type") != kind or summary.get("status") != "pass"
            or any(summary.get("gates", {}).get(g) != "pass" for g in GATES)):
        raise ValueError(f"Archify {kind}: incomplete finalize gates")
    if (delivery.get("status") != "current" or delivery.get("command") != "deliver"
            or delivery.get("type") != kind):
        raise ValueError(f"Archify {kind}: invalid delivery provenance")
    for receipt in (summary, delivery):
        for key, data in (("specification", spec_data), ("artifact", html_data)):
            evidence = receipt.get(key, {})
            if evidence.get("sha256") != sha(data) or evidence.get("bytes") != len(data):
                raise ValueError(f"Archify {kind}: stale {key} provenance")


def finalize(kind, capture, spec):
    """Use a native candidate and the actual pinned Git snapshot; never infer a trace."""
    archify = find_archify()
    node = shutil.which("node")
    if not node:
        raise ValueError("Archify requires a separately trusted Node.js 18+ runtime")
    repo = Path(capture["archify"]["repo_root"]).expanduser().resolve()
    if not repo.is_dir():
        raise ValueError(f"Archify {kind}: source snapshot not found: {repo}")
    spec_data = json_bytes(spec)
    with tempfile.TemporaryDirectory(prefix="hero-archify-") as tmp:
        work = Path(tmp)
        candidate = work / f"{kind}.json"
        candidate.write_bytes(spec_data)
        proc = subprocess.run([node, str(archify), "finalize", kind, candidate.name, f"{kind}.html",
                               "--repo-root", str(repo), "--quality", spec["meta"]["quality_profile"], "--json"],
                              cwd=work, env=archify_environment(), capture_output=True, text=True, timeout=180)
        if proc.returncode:
            raise ValueError(f"Archify {kind} finalize failed: {(proc.stdout or proc.stderr)[-3500:]}")
        summary = json.loads(proc.stdout)
        html_data = (work / f"{kind}.html").read_bytes()
        delivery_data = (work / f"{kind}.delivery.json").read_bytes()
        delivery = json.loads(delivery_data)
        verify_receipts(kind, spec_data, html_data, summary, delivery)
        return {".json": spec_data, ".html": html_data,
                ".finalize-summary.json": json_bytes(summary), ".delivery.json": delivery_data}


def artifacts(pair, output, *, existing=False):
    """Generate all diagrams before publication, or verify archived immutable bytes."""
    files, manifest = {}, {"figure_policy": pair.get("figure_policy", "required"), "figures": {}}
    for side, kind, capture, spec in jobs(pair):
        stem = f"figures/{side}/{kind}"
        try:
            if existing:
                parts = {suffix: (output / (stem + suffix)).read_bytes() for suffix in
                         (".json", ".html", ".finalize-summary.json", ".delivery.json")}
                if parts[".json"] != json_bytes(spec):
                    raise ValueError(f"Archify {kind}: stale candidate")
                verify_receipts(kind, parts[".json"], parts[".html"],
                                json.loads(parts[".finalize-summary.json"]), json.loads(parts[".delivery.json"]))
            else:
                parts = finalize(kind, capture, spec)
            files.update({stem + suffix: content for suffix, content in parts.items()})
            manifest["figures"][f"{side}/{kind}"] = {
                "renderer": "archify", "type": kind, "source_revision": capture["source_revision"],
                "capture_sha256": sha(json_bytes(capture)),
                "artifacts": {stem + suffix: sha(content) for suffix, content in parts.items()},
            }
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            raise ValueError(f"{side}: Archify {kind} artifact incomplete: {exc}") from exc
    manifest_data = json_bytes(manifest)
    if existing and manifest["figures"]:
        path = output / "figure-manifest.json"
        if not path.is_file() or path.read_bytes() != manifest_data:
            raise ValueError("Archify figure-manifest.json missing or stale")
    files["figure-manifest.json"] = manifest_data
    return files
