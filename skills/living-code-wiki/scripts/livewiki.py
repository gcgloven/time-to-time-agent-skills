#!/usr/bin/env python3
"""livewiki: build a human-readable engineering wiki that stays pinned to the code it explains.

Standard library only. Figures need Node.js and Archify; everything else needs Python 3.10+ and git.

  livewiki.py --wiki DIR init --title "Name"   scaffold DIR/src from the skill templates and vendor this script
  livewiki.py deps                              read-only prerequisite check from the target project root
  livewiki.py [--wiki DIR] build [--force] [--no-figures]
  livewiki.py [--wiki DIR] check [--strict]      verify sources, outputs and reviews without rendering
  livewiki.py [--wiki DIR] stale                 list pages whose cited code changed since a person reviewed them
  livewiki.py [--wiki DIR] sign PAGE --by NAME   record that NAME read PAGE against the current commit

Once init has vendored this file to DIR/src/livewiki.py, run it from there and omit --wiki.

Pages are Markdown in DIR/src/pages/<id>.md with a small front matter (lede, runs_on). Besides headings,
paragraphs, lists, tables, fenced code, > callouts (> !warning for a warning) and $inline$ / $$display$$
TeX, a page may use:

  [label](sym:pkg.module:Class.method)   a Python symbol, located and fingerprinted through its AST
  [label](span:path/file.cu#regex)       any language: the block that starts at the first line matching
                                         regex (brace or indentation block; add @@end-regex to set the end)
  [label](json:path/file.json#a.b)       a JSON value
  [label](file:path/to/file)             a whole file
  ::code <citation> [title="..."]        that code, excerpted at the pinned commit
  ::figure <id> caption="..."            an Archify figure from DIR/src/figures/<id>.<type>.json
  ::stages [id,id]                       the order strip from wiki.json "stages", given stages lit
  ::gen <name> [key=value ...]           a generated block (benchmarks, code size, imports, plugins)
  {{rev.short}} {{bench.<case>}} {{facts.<key>}}   generated values

Every citation a page or its figures make is fingerprinted. `sign` stores the fingerprints in
reviews.json; when the code changes, the page shows a warning and `stale` lists it until someone
reads it again and signs.
"""

import argparse
import ast
import datetime as dt
import hashlib
import html
import importlib.util
import json
import math
import os
import re
import shlex
import shutil
import subprocess
import sys
import textwrap
from pathlib import Path

SCRIPT = Path(__file__).resolve()
SKILL_DIR = SCRIPT.parents[1]
KATEX_CDN = "https://cdn.jsdelivr.net/npm/katex@0.16/dist"
ABSOLUTE_PATH = re.compile(r"(?<![\w.])/(home|Users|sessions|root|mnt|private/var)/[A-Za-z0-9_.-]+/")
PLACEHOLDER = re.compile(r"\[\[[^\]]*\]\]")
SITE_ASSETS = ("wiki.css", "math.js", "figure.js")
# Keep these pins inside the self-contained builder so vendoring or upgrading
# src/livewiki.py does not require a second dependency file.
DEPENDENCY_PINS = {
    "archify": {
        "repository": "tt-a1i/archify", "ref": "208acba8d412335185b2056fedf54b3405df43fb",
        "directory": "archify", "version": "3.2.0", "entrypoint": "bin/archify.mjs",
        "sha256": {
            "SKILL.md": "93434ad579983f4cff639c2b7230c311e0785cc48a25b66b1498e1802be7de91",
            "bin/archify.mjs": "3cebcee3fa339e3b98deacae8cb9a5570525e003d8823368d304d904ba9ceecd",
            "schemas/architecture.schema.json": "aef992b585a18a4016b8207254fe43a6227b0d45322a1ba95e0f69a80fc8f8c1",
            "schemas/sequence.schema.json": "97af565f8b6d8fbd4b5be40ddb52f4943accab2cf4f386d695e800d367dd4f89",
            "schemas/common.schema.json": "3bb6bde1122ebc1d47f73cf12400015baa0c7e5650e5780b0e89773d7ead4def",
        },
    },
    "hallmark": {
        "repository": "Nutlope/hallmark", "ref": "04977e15f3dfd6ee4b74c887dac3eb52665d6c92",
        "directory": "skills/hallmark", "version": "2.0.0", "entrypoint": "scripts/sloplint.mjs",
        "sha256": {
            "SKILL.md": "25a1ff92d925b2389e8409f42fb8ad7e033fceca8b5d1f07ed4ca4c28da53dc3",
            "scripts/sloplint.mjs": "23fb94903ae0e3b709019380443163bdc50390a246911e3423b83695e4bc8037",
        },
    },
}
COMMENT_PREFIX = {
    "#": (".py", ".sh", ".bash", ".rb", ".pl", ".r", ".jl", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".cmake", ".mk"),
    "//": (".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".hh", ".cu", ".cuh", ".rs", ".go", ".js", ".mjs", ".ts", ".tsx",
           ".jsx", ".java", ".kt", ".scala", ".swift", ".cs", ".dart", ".zig", ".glsl", ".hlsl", ".wgsl", ".metal"),
    "--": (".sql", ".lua", ".hs", ".ada", ".vhd", ".vhdl"),
}
LANG_BY_EXT = {".py": "python", ".cu": "cuda", ".cuh": "cuda", ".c": "c", ".h": "c", ".cpp": "cpp", ".hpp": "cpp",
               ".cc": "cpp", ".rs": "rust", ".go": "go", ".js": "javascript", ".ts": "typescript", ".java": "java",
               ".jl": "julia", ".json": "json", ".toml": "toml", ".yaml": "yaml", ".yml": "yaml", ".sh": "bash"}


class WikiError(Exception):
    pass


def sha(data):
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


def load_json(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def run_git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout


# ---------------------------------------------------------------- local dependency checking (never installs or launches tools)

def dependency_roots(root):
    roots = [Path(root) / name for name in (".agents/skills", ".claude/skills", ".codex/skills")]
    if os.environ.get("CODEX_HOME"):
        roots.append(Path(os.environ["CODEX_HOME"]).expanduser() / "skills")
    roots += [Path.home() / name for name in (".agents/skills", ".claude/skills", ".codex/skills")]
    if SCRIPT.parent.name == "scripts" and SKILL_DIR.parent.name == "skills":
        roots.append(SKILL_DIR.parent)
    return list(dict.fromkeys(path.resolve() for path in roots))


def dependency_directory(name, root, *, override=None):
    if override:
        path = Path(override).expanduser()
        if not path.is_absolute():
            path = Path(root) / path
        entry = Path(DEPENDENCY_PINS[name]["entrypoint"])
        if path.name != entry.name or path.parent.name != entry.parent.name:
            raise WikiError(f"{name}: override must point to the pinned package's {entry}")
        return path.parent.parent.resolve()
    for parent in dependency_roots(root):
        folder = parent / name
        if folder.exists() or folder.is_symlink():
            return folder
    return None


def dependency_status(name, root, *, override=None):
    pin = DEPENDENCY_PINS[name]
    folder = dependency_directory(name, root, override=override)
    if folder is None:
        return False, f"missing pinned {name} {pin['version']} ({pin['ref'][:12]})", None
    for file, expected in pin["sha256"].items():
        path = folder / file
        if not path.is_file():
            return False, f"missing {path}", folder
        if sha(path.read_bytes()) != expected:
            return False, f"pin mismatch: {path} (expected {pin['version']} / {pin['ref'][:12]})", folder
    return True, f"{folder} (critical files match {pin['ref'][:12]})", folder


def manual_skill_hint(name):
    pin = DEPENDENCY_PINS[name]
    url = f"https://github.com/{pin['repository']}/tree/{pin['ref']}/{pin['directory']}"
    return f"npx skills add {url} --skill {name} -a codex"


def cmd_deps(args):
    # This command deliberately avoids Paths/Context: those use Git and load
    # project plugins. A preflight must never execute target project code.
    root = Path.cwd()
    config = {}
    if args.wiki:
        config = load_json(Path(args.wiki) / "src/wiki.json", {}) or {}
    elif SCRIPT.parent.name == "src":
        config = load_json(SCRIPT.parent / "wiki.json", {}) or {}
    required_ok = True
    for label, ready, detail, required in (
        ("python", sys.version_info >= (3, 10), sys.version.split()[0], True),
        ("git", bool(shutil.which("git")), shutil.which("git") or "Git required", True),
        ("node", bool(shutil.which("node")), (shutil.which("node") or "Node.js 18+ required") +
         " (presence only; confirm approved Node.js version separately)", not args.text_only),
    ):
        print(f"{'OK' if ready else 'BLOCKED' if required else 'OPTIONAL'}  {label}: {detail}", flush=True)
        required_ok &= ready or not required
    for name, required in (("archify", not args.text_only), ("hallmark", False)):
        override = (os.environ.get("ARCHIFY_BIN") or config.get("archify")) if name == "archify" else None
        try:
            ready, detail, _ = dependency_status(name, root, override=override)
        except (WikiError, OSError) as error:
            ready, detail = False, str(error)
        print(f"{'OK' if ready else 'BLOCKED' if required else 'OPTIONAL'}  {name}: {detail}", flush=True)
        if not ready:
            print(f"  Human-only setup after reviewing the pin: {manual_skill_hint(name)}")
        required_ok &= ready or not required
    print("Read-only dependency check. No downloads, installation, or tool execution. Hallmark is optional.")
    if not required_ok:
        print("Complete missing or mismatched required setup manually, then rerun deps.", file=sys.stderr)
        return 1
    return 0


def archify_environment():
    keys = ("PATH", "HOME", "USERPROFILE", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT",
            "TMPDIR", "TMP", "TEMP", "LANG", "LC_ALL", "LC_CTYPE", "DISPLAY",
            "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "XDG_CACHE_HOME", "ARCHIFY_CHROME")
    env = {key: os.environ[key] for key in keys if key in os.environ}
    env["ARCHIFY_UPDATE_CHECK_DISABLED"] = "1"
    return env


# ---------------------------------------------------------------- locations

class Paths:
    def __init__(self, wiki):
        self.wiki = wiki.resolve()
        try:
            self.root = Path(run_git(self.wiki if self.wiki.exists() else Path.cwd(), "rev-parse", "--show-toplevel").strip())
        except (subprocess.CalledProcessError, FileNotFoundError):
            raise WikiError("not inside a git repository (the wiki pins every page to a commit)") from None
        self.src = self.wiki / "src"
        self.pages = self.src / "pages"
        self.figures = self.src / "figures"
        self.site = self.src / "site"
        self.config = self.src / "wiki.json"
        self.plugins = self.src / "plugins.py"
        self.manifest = self.wiki / "manifest.json"
        self.reviews = self.wiki / "reviews.json"
        default_build = self.root / ".livewiki-build" / self.wiki.name
        self.build = Path(os.environ.get("LIVEWIKI_BUILD_DIR") or default_build)

    def rel(self, path):
        return Path(os.path.relpath(path, self.root)).as_posix()


def locate_wiki(arg):
    if arg:
        return Path(arg)
    if os.environ.get("LIVEWIKI_DIR"):
        return Path(os.environ["LIVEWIKI_DIR"])
    if SCRIPT.parent.name == "src" and (SCRIPT.parent / "wiki.json").exists():
        return SCRIPT.parents[1]
    raise WikiError("say which wiki: --wiki DIR (or run the copy that init vendors to DIR/src/livewiki.py)")


# ---------------------------------------------------------------- the pinned commit

class Revision:
    """Reads files at HEAD, so citations match committed bytes rather than working-tree edits."""

    def __init__(self, root):
        self.root = root
        self.sha = run_git(root, "rev-parse", "HEAD").strip()
        self.short = self.sha[:7]
        self.committed = dt.datetime.fromisoformat(run_git(root, "log", "-1", "--format=%cI").strip())
        self.files = set(run_git(root, "ls-tree", "-r", "--name-only", self.sha).split("\n")) - {""}
        try:
            remote = run_git(root, "remote", "get-url", "origin").strip()
        except subprocess.CalledProcessError:
            remote = ""
        self.origin = normalize_remote(remote)
        host = self.origin or ""
        self.provider = "gitlab" if "gitlab" in host else "bitbucket" if "bitbucket" in host else "github" if host else None
        self._text = {}

    def exists(self, path):
        return path in self.files

    def read(self, path):
        if path not in self._text:
            if path not in self.files:
                raise WikiError(f"{path} is not in the repository at commit {self.short}")
            self._text[path] = run_git(self.root, "show", f"{self.sha}:{path}")
        return self._text[path]

    def dirty(self, prefixes):
        out = run_git(self.root, "status", "--porcelain", "--", *prefixes)
        return sorted(line[3:].strip() for line in out.splitlines() if line.strip())


def normalize_remote(remote):
    if not remote:
        return None
    remote = re.sub(r"^git@([^:]+):", r"https://\1/", remote)
    remote = re.sub(r"^ssh://git@([^/]+)/", r"https://\1/", remote)
    remote = re.sub(r"^(https?://)[^@/]+@", r"\1", remote)
    return re.sub(r"\.git$", "", remote)


# ---------------------------------------------------------------- citations

def python_path(rev, config, module):
    if "/" in module or module.endswith(".py"):
        return module
    stem = module.replace(".", "/")
    for root in config.get("python_roots", ["src", "."]):
        prefix = "" if root in ("", ".") else root.rstrip("/") + "/"
        for candidate in (f"{prefix}{stem}.py", f"{prefix}{stem}/__init__.py"):
            if rev.exists(candidate):
                return candidate
    raise WikiError(f"sym: no module {module} under python_roots {config.get('python_roots', ['src', '.'])}")


def find_node(tree, qualname):
    scope, node = tree.body, None
    for name in qualname.split("."):
        node = None
        for item in scope:
            if isinstance(item, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and item.name == name:
                node = item
            elif isinstance(item, ast.Assign) and any(isinstance(t, ast.Name) and t.id == name for t in item.targets):
                node = item
            elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name) and item.target.id == name:
                node = item
            if node is not None:
                break
        if node is None:
            return None
        scope = getattr(node, "body", [])
    return node


def resolve_sym(rev, config, spec):
    module, _, qualname = spec.partition(":")
    path = python_path(rev, config, module)
    text = rev.read(path)
    if not qualname:
        return {"path": path, "start": 1, "end": max(1, len(text.splitlines())), "fingerprint": sha(text)}
    node = find_node(ast.parse(text), qualname)
    if node is None:
        raise WikiError(f"sym:{spec}: `{qualname}` is not defined in {path} at commit {rev.short}")
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    return {"path": path, "start": start, "end": node.end_lineno, "fingerprint": sha(ast.dump(node))}


def comment_prefix(path):
    suffix = Path(path).suffix.lower()
    return next((p for p, exts in COMMENT_PREFIX.items() if suffix in exts), None)


def normalized_block(lines, path):
    prefix = comment_prefix(path)
    kept = []
    for line in lines:
        text = line.strip()
        if not text:
            continue
        if prefix and (text.startswith(prefix) or (prefix == "//" and text.startswith(("/*", "*")))):
            continue
        kept.append(re.sub(r"\s+", " ", text))
    return "\n".join(kept)


def block_end(lines, start):
    """End of the block that starts at `start`: braces if a `{` opens first, indentation if a line ends in `:`."""
    for j in range(start, min(start + 6, len(lines))):
        code = re.sub(r'"(\\.|[^"\\])*"|\'(\\.|[^\'\\])*\'', "", lines[j])
        if "{" in code:
            depth = 0
            for k in range(j, len(lines)):
                code_k = re.sub(r'"(\\.|[^"\\])*"|\'(\\.|[^\'\\])*\'', "", lines[k])
                depth += code_k.count("{") - code_k.count("}")
                if depth <= 0 and ("}" in code_k or k > j):
                    return k
            return len(lines) - 1
        if code.rstrip().endswith(":"):
            base = len(lines[start]) - len(lines[start].lstrip())
            end = j
            for k in range(j + 1, len(lines)):
                if not lines[k].strip():
                    continue
                if len(lines[k]) - len(lines[k].lstrip()) <= base:
                    break
                end = k
            return end
    return start


def resolve_span(rev, spec):
    path, _, pattern = spec.partition("#")
    if not pattern:
        raise WikiError(f"span:{spec}: give a start pattern after #")
    start_rx, _, end_rx = pattern.partition("@@")
    lines = rev.read(path).splitlines()
    start = next((i for i, line in enumerate(lines) if re.search(start_rx, line)), None)
    if start is None:
        raise WikiError(f"span:{spec}: no line matches /{start_rx}/ in {path} at commit {rev.short}")
    if end_rx:
        end = next((j for j in range(start + 1, len(lines)) if re.search(end_rx, lines[j])), None)
        if end is None:
            raise WikiError(f"span:{spec}: no line after line {start + 1} matches /{end_rx}/")
    else:
        end = block_end(lines, start)
    return {"path": path, "start": start + 1, "end": end + 1,
            "fingerprint": sha(normalized_block(lines[start:end + 1], path))}


def resolve_json(rev, spec):
    path, _, dotted = spec.partition("#")
    text = rev.read(path)
    value = json.loads(text)
    keys = [k for k in dotted.split(".") if k] if dotted else []
    for key in keys:
        if isinstance(value, dict) and key in value:
            value = value[key]
        elif isinstance(value, list) and key.isdigit() and int(key) < len(value):
            value = value[int(key)]
        else:
            raise WikiError(f"json:{spec}: no key `{key}` in {path} at commit {rev.short}")
    lines = text.splitlines()
    line = 0
    for key in keys:
        if key.isdigit():
            continue
        rx = re.compile(r'"' + re.escape(key) + r'"\s*:')
        line = next((i for i in range(line, len(lines)) if rx.search(lines[i])), line)
    end = line
    if keys:
        depth, in_string, escaped = 0, False, False
        for index in range(line, len(lines)):
            segment = lines[index].split(":", 1)[1] if index == line and ":" in lines[index] else lines[index]
            for char in segment:
                if in_string:
                    escaped = (char == "\\") and not escaped
                    if char == '"' and not escaped:
                        in_string = False
                    continue
                if char == '"':
                    in_string = True
                elif char in "[{":
                    depth += 1
                elif char in "]}":
                    depth -= 1
            end = index
            if depth <= 0:
                break
    else:
        end = len(lines) - 1
    return {"path": path, "start": line + 1, "end": end + 1, "fingerprint": sha(json.dumps(value, sort_keys=True))}


def resolve_file(rev, spec):
    text = rev.read(spec)
    return {"path": spec, "start": 1, "end": max(1, len(text.splitlines())), "fingerprint": sha(text)}


CITATION_KINDS = ("sym", "span", "json", "file")


def resolve(ctx, target):
    kind, _, spec = target.partition(":")
    if kind == "sym":
        return resolve_sym(ctx.rev, ctx.config, spec)
    if kind == "span":
        return resolve_span(ctx.rev, spec)
    if kind == "json":
        return resolve_json(ctx.rev, spec)
    if kind == "file":
        return resolve_file(ctx.rev, spec)
    raise WikiError(f"unknown citation {target}: use one of {', '.join(k + ':' for k in CITATION_KINDS)}")


def code_url(ctx, found):
    rev, path, start, end = ctx.rev, found["path"], found["start"], found["end"]
    if rev.provider == "gitlab":
        return f"{rev.origin}/-/blob/{rev.sha}/{path}#L{start}-{end}"
    if rev.provider == "bitbucket":
        return f"{rev.origin}/src/{rev.sha}/{path}#lines-{start}:{end}"
    if rev.provider == "github":
        return f"{rev.origin}/blob/{rev.sha}/{path}#L{start}-L{end}"
    return Path(os.path.relpath(ctx.paths.root / path, ctx.paths.wiki)).as_posix() + f"#L{start}"


# ---------------------------------------------------------------- benchmark evidence

class Bench:
    """Frozen benchmark campaigns in the livewiki-benchmark/1 schema (see references/05-benchmarks.md)."""

    def __init__(self, sets):
        self.sets = sets  # name -> data
        self.default = next(iter(sets), None)

    @classmethod
    def load(cls, ctx):
        spec = ctx.config.get("benchmarks") or {}
        if isinstance(spec, str):
            spec = {"main": spec}
        sets = {}
        for name, path in spec.items():
            if ctx.rev.exists(path):
                text = ctx.rev.read(path)
            elif (ctx.paths.root / path).exists():
                text = (ctx.paths.root / path).read_text()
            else:
                raise WikiError(f"benchmark set {name}: {path} not found (repository-relative path)")
            data = json.loads(text)
            data["_path"], data["_sha"] = path, sha(text)
            for case in data.get("cases", []):
                trials = case.get("trials") or []
                if "value" not in case and not trials:
                    raise WikiError(f"benchmark {path}: case {case.get('id')} has no trials or value")
                case["mean"] = case.get("value", sum(trials) / len(trials) if trials else None)
                case["low"] = min(trials) if trials else case["mean"]
                case["high"] = max(trials) if trials else case["mean"]
            sets[name] = data
        return cls(sets)

    def data(self, name=None):
        name = name or self.default
        if name not in self.sets:
            raise WikiError(f"no benchmark set {name}; wiki.json lists {', '.join(self.sets) or 'none'}")
        return self.sets[name]

    def case(self, ref):
        name, _, case_id = ref.rpartition(":")
        data = self.data(name or None)
        for case in data["cases"]:
            if case["id"] == case_id:
                return data, case
        raise WikiError(f"no benchmark case {ref}")

    def select(self, name, where):
        data = self.data(name)
        out = []
        for case in data["cases"]:
            if all(str(case["variables"].get(k)) == str(v) for k, v in where.items()):
                out.append(case)
        return data, out

    @staticmethod
    def fmt(data, value, unit=True):
        metric = data.get("metric", {})
        if value is None:
            return "not run"
        spec = metric.get("format")
        if spec:
            text = spec.format(value)
        else:
            text = f"{value:.2f}" if abs(value) < 10 else f"{value:.1f}" if abs(value) < 100 else f"{value:,.0f}"
        u = metric.get("unit", "")
        if not unit or not u:
            return text
        return text + u if u in ("×", "x", "%") else f"{text} {u}"

    @staticmethod
    def variable(data, var_id):
        for var in data.get("variables", []):
            if var["id"] == var_id:
                return var
        raise WikiError(f"benchmark has no variable {var_id}")

    @staticmethod
    def level_label(var, value):
        labels = var.get("labels", {})
        shown = f"{value:,}" if isinstance(value, int) and not isinstance(value, bool) else str(value)
        if isinstance(value, str) and value.isdigit():
            shown = f"{int(value):,}"
        label = labels.get(str(value), shown)
        return f"{label} {var['unit']}" if var.get("unit") and str(value) not in labels else label

    def case_label(self, data, case):
        if case.get("label"):
            return case["label"]
        parts = [self.level_label(v, case["variables"][v["id"]]) for v in data.get("variables", []) if v["id"] in case["variables"]]
        return ", ".join(parts) or case["id"]

    def better(self, data):
        return data.get("metric", {}).get("better", "higher")

    def values(self, tz):
        out = {}
        for name, data in self.sets.items():
            prefix = "bench." if name == self.default else f"bench.{name}:"
            for case in data["cases"]:
                key = prefix + case["id"]
                out[key] = self.fmt(data, case["mean"])
                out[key + ".low"] = self.fmt(data, case["low"])
                out[key + ".high"] = self.fmt(data, case["high"])
                out[key + ".range"] = f"{self.fmt(data, case['low'], unit=False)} to {self.fmt(data, case['high'])}"
                stages = case.get("stages") or {}
                total = sum(stages.values())
                for stage, seconds in stages.items():
                    out[f"{key}.share.{stage}"] = f"{100 * seconds / total:.0f}%" if total else "n/a"
                for index, target in enumerate(data.get("targets", [])):
                    suffix = "" if index == 0 else f".{index + 1}"
                    if case["mean"]:
                        ratio = target["value"] / case["mean"] if self.better(data) == "higher" else case["mean"] / target["value"]
                        out[f"{key}.gap{suffix}"] = f"{ratio:.1f}×"
            meta = {"captured": data.get("captured", ""), "title": data.get("title", "")}
            if meta["captured"]:
                try:
                    when = dt.datetime.fromisoformat(meta["captured"]).astimezone(tz)
                    meta["captured"] = when.strftime("%-d %b %Y, %H:%M")
                except ValueError:
                    pass
            trials = sorted({len(c.get("trials") or []) for c in data["cases"]})
            meta["trials"] = str(trials[0]) if len(trials) == 1 else f"{trials[0]} to {trials[-1]}" if trials else "0"
            meta["metric"] = data.get("metric", {}).get("label", "")
            for index, target in enumerate(data.get("targets", [])):
                meta["target" + ("" if index == 0 else f".{index + 1}")] = self.fmt(data, target["value"])
            for key, value in (data.get("environment") or {}).items():
                meta[f"env.{key}"] = str(value)
            for key, value in (data.get("protocol") or {}).items():
                meta[f"protocol.{key}"] = str(value)
            for key, value in meta.items():
                out[(prefix + key)] = value
        return out


def parse_where(text):
    where = {}
    for item in filter(None, (text or "").split(",")):
        key, _, value = item.partition("=")
        where[key.strip()] = value.strip()
    return where


def bars_html(rows, data, scale_to=None, marks=()):
    if not rows:
        return "<p>No cases match.</p>"
    top = scale_to or max(value for _, value, _ in rows) or 1
    items = []
    for label, value, lead in rows:
        width = 100 * value / top if top else 0
        items.append(f'<li class="bars__row"><span class="bars__label">{html.escape(label)}</span>'
                     f'<span class="bars__track"><span class="bars__bar{" bars__bar--lead" if lead else ""}" style="width: {width:.1f}%"></span></span>'
                     f'<span class="bars__value measured">{html.escape(Bench.fmt(data, value) if data else f"{value:.3g}")}</span></li>')
    note = "".join(f'<li class="bars__mark">{html.escape(m)}</li>' for m in marks)
    return f'<ol class="bars">{"".join(items)}</ol>' + (f'<ul class="bars__marks">{note}</ul>' if note else "")


def gen_bench_matrix(page, **o):
    """A two-variable table of the metric: rows x cols, every other variable fixed by where=."""
    bench, rows, cols, where = page.ctx.bench, o.get("rows"), o.get("cols"), parse_where(o.get("where"))
    if not rows or not cols:
        raise WikiError("bench-matrix needs rows=<variable> and cols=<variable>")
    data, cases = bench.select(o.get("set"), where)
    rvar, cvar = bench.variable(data, rows), bench.variable(data, cols)
    grid = {}
    for case in cases:
        key = (str(case["variables"].get(rows)), str(case["variables"].get(cols)))
        if key in grid:
            free = sorted(k for k in case["variables"] if k not in (rows, cols) and k not in where)
            raise WikiError(f"several cases share {rows}={key[0]}, {cols}={key[1]}; fix {', '.join(free)} with where=")
        grid[key] = case
    head = [rvar["label"]] + [bench.level_label(cvar, c) for c in cvar["values"]]
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    for r in rvar["values"]:
        cells = []
        for c in cvar["values"]:
            case = grid.get((str(r), str(c)))
            cells.append(f"{bench.fmt(data, case['mean'])} ({bench.fmt(data, case['low'], False)} to "
                         f"{bench.fmt(data, case['high'], False)})" if case else "not run")
        lines.append(f"| {bench.level_label(rvar, r)} | " + " | ".join(cells) + " |")
    return "md", "\n".join(lines)


def gen_bench_bars(page, **o):
    """Every matching case as a bar, best first; lead=<case> highlights one; targets are listed under it."""
    bench, where = page.ctx.bench, parse_where(o.get("where"))
    data, cases = bench.select(o.get("set"), where)
    higher = bench.better(data) == "higher"
    rows = []
    for case in sorted(cases, key=lambda c: -c["mean"] if higher else c["mean"]):
        label = case.get("label") or ", ".join(
            bench.level_label(v, case["variables"][v["id"]]) for v in data.get("variables", [])
            if v["id"] in case["variables"] and v["id"] not in where) or case["id"]
        rows.append((label, case["mean"], case["id"] == o.get("lead")))
    marks = [f"{t['label']}: {bench.fmt(data, t['value'])}" for t in data.get("targets", [])]
    return "html", bars_html(rows, data, marks=marks)


def gen_bench_split(page, **o):
    """Where one case spends its time: stage times and shares."""
    bench = page.ctx.bench
    data, found = bench.case(o.get("case") or "")
    stages = found.get("stages") or {}
    if not stages:
        raise WikiError(f"case {o.get('case')} has no stage times")
    labels = {s["id"]: s.get("label", s["id"]) for s in data.get("stages", [])}
    total, top = sum(stages.values()), max(stages.values())
    unit = data.get("stage_unit", "s")
    short = unit.split()[0]
    items = []
    for stage, seconds in stages.items():
        items.append(f'<li class="bars__row"><span class="bars__label">{html.escape(labels.get(stage, stage))}</span>'
                     f'<span class="bars__track"><span class="bars__bar" style="width: {100 * seconds / top:.1f}%"></span></span>'
                     f'<span class="bars__value measured">{seconds:.3g} {html.escape(short)}, {100 * seconds / total:.0f}%</span></li>')
    largest = max(stages.values()) / total if total else 0
    note = (f"Stage times in {unit}; shares of their sum. Removing the largest stage entirely would speed the whole "
            f"up by at most {1 / (1 - largest):.2f}×." if largest < 1 else f"Stage times in {unit}.")
    return "html", f'<ol class="bars">{"".join(items)}</ol><p class="bars__note">{html.escape(note)}</p>'


def gen_bench_compare(page, **o):
    """Two cases side by side, possibly from two campaigns (set:case): metric and every stage, with ratios."""
    bench, base, other = page.ctx.bench, o.get("base"), o.get("other")
    if not base or not other:
        raise WikiError("bench-compare needs base=<case> and other=<case> (set:case for another campaign)")
    data_a, a = bench.case(base)
    data_b, b = bench.case(other)
    ratio = f"{b['mean'] / a['mean']:.2f}×" if a["mean"] else "n/a"
    lines = [f"| | {bench.case_label(data_a, a)} | {bench.case_label(data_b, b)} | Ratio |", "| --- | --- | --- | --- |",
             f"| {data_a.get('metric', {}).get('label', 'Metric')} | {bench.fmt(data_a, a['mean'])} | {bench.fmt(data_b, b['mean'])} | {ratio} |"]
    labels = {s["id"]: s.get("label", s["id"]) for s in data_a.get("stages", []) + data_b.get("stages", [])}
    sa, sb = a.get("stages") or {}, b.get("stages") or {}
    unit = data_a.get("stage_unit", "s")
    for stage in dict.fromkeys(list(sa) + list(sb)):
        va, vb = sa.get(stage), sb.get(stage)
        fa = f"{va:.3g} {unit}" if va is not None else "not timed"
        fb = f"{vb:.3g} {unit}" if vb is not None else "not timed"
        lines.append(f"| {labels.get(stage, stage)} | {fa} | {fb} | {f'{vb / va:.2f}×' if va and vb is not None else 'n/a'} |")
    return "md", "\n".join(lines)


def gen_bench_effect(page, **o):
    """Effect of one variable with every other variable held equal: paired ratios and their geometric mean."""
    bench, var, where = page.ctx.bench, o.get("var"), parse_where(o.get("where"))
    data, cases = bench.select(o.get("set"), where)
    variable = bench.variable(data, var or "")
    base = str(o.get("base", variable["values"][0]))
    groups = {}
    for case in cases:
        rest = tuple(sorted((k, str(v)) for k, v in case["variables"].items() if k != var))
        groups.setdefault(rest, {})[str(case["variables"].get(var))] = case
    others = [str(v) for v in variable["values"] if str(v) != base]
    head = ["Held equal"] + [f"{bench.level_label(variable, x)} vs {bench.level_label(variable, base)}" for x in others]
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    ratios = {x: [] for x in others}
    names = {v["id"]: v for v in data.get("variables", [])}
    for rest, levels in sorted(groups.items()):
        if base not in levels:
            continue
        label = ", ".join(bench.level_label(names[k], v) for k, v in rest if k in names) or "everything else"
        cells = []
        for x in others:
            if x in levels and levels[base]["mean"]:
                ratio = levels[x]["mean"] / levels[base]["mean"]
                ratios[x].append(ratio)
                cells.append(f"{ratio:.2f}×")
            else:
                cells.append("not run")
        lines.append(f"| {label} | " + " | ".join(cells) + " |")
    geo = [f"{math.exp(sum(map(math.log, ratios[x])) / len(ratios[x])):.2f}×" if ratios[x] else "n/a" for x in others]
    lines.append("| **Geometric mean** | " + " | ".join(f"**{g}**" for g in geo) + " |")
    return "md", "\n".join(lines)


def gen_bench_protocol(page, **o):
    """What was measured, how and where: metric, variables, protocol and environment."""
    bench = page.ctx.bench
    data = bench.data(o.get("set"))
    metric = data.get("metric", {})
    unit = f" ({metric['unit']})" if metric.get("unit") else ""
    rows = ["| Item | Value |", "| --- | --- |",
            f"| Metric | {metric.get('label', '')}{unit}, {metric.get('better', 'higher')} is better |"]
    if metric.get("definition"):
        rows.append(f"| Definition | {metric['definition']} |")
    for var in data.get("variables", []):
        rows.append(f"| Variable: {var['label']} | " + ", ".join(bench.level_label(var, v) for v in var["values"]) + " |")
    for group in ("protocol", "environment"):
        for key, value in (data.get(group) or {}).items():
            rows.append(f"| {key.replace('_', ' ').capitalize()} | {value} |")
    if data.get("commit"):
        rows.append(f"| Code measured | commit `{data['commit'][:7]}` |")
    return "md", "\n".join(rows)


def gen_bench_readings(page, **o):
    """Large readings for a few named cases (cases=a,b,set:c)."""
    bench = page.ctx.bench
    panels = []
    for ref in filter(None, (o.get("cases") or "").split(",")):
        data, case = bench.case(ref)
        panels.append(f'<div class="panel"><p class="panel__label">{html.escape(bench.case_label(data, case))}</p>'
                      f'<p class="panel__value measured">{html.escape(bench.fmt(data, case["mean"]))}</p></div>')
    return "html", '<div class="panels">' + "".join(panels) + "</div>"


def gen_bench_cases(page, **o):
    """Every matching case with its variable levels, metric range and trial count."""
    bench = page.ctx.bench
    data, cases = bench.select(o.get("set"), parse_where(o.get("where")))
    variables = data.get("variables", [])
    head = ["Case"] + [v["label"] for v in variables] + [data.get("metric", {}).get("label", "Metric"), "Trials"]
    lines = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    for case in cases:
        cells = [f"`{case['id']}`"] + [bench.level_label(v, case["variables"].get(v["id"], "")) for v in variables]
        cells += [f"{bench.fmt(data, case['mean'])} ({bench.fmt(data, case['low'], False)} to {bench.fmt(data, case['high'], False)})",
                  str(len(case.get("trials") or []))]
        lines.append("| " + " | ".join(cells) + " |")
    return "md", "\n".join(lines)


# ---------------------------------------------------------------- code-structure generators

def gen_code_size(page, **o):
    """Files and lines per folder at the pinned commit (root=src depth=1 ext=.py,.cu)."""
    rev, root, depth = page.ctx.rev, o.get("root", "src"), int(o.get("depth", 1))
    exts = tuple(e if e.startswith(".") else "." + e for e in o["ext"].split(",")) if o.get("ext") else None
    prefix = "" if root in ("", ".") else root.rstrip("/") + "/"
    totals = {}
    for path in sorted(rev.files):
        if not path.startswith(prefix) or (exts and not path.endswith(exts)):
            continue
        parts = path[len(prefix):].split("/")
        group = "/".join(parts[:min(depth, len(parts) - 1)]) + "/" if len(parts) > 1 else "(files at the top)"
        try:
            count = rev.read(path).count("\n")
        except (WikiError, UnicodeDecodeError):
            count = 0
        files, lines = totals.get(group, (0, 0))
        totals[group] = (files + 1, lines + count)
    rows = ["| Folder | Files | Lines |", "| --- | --- | --- |"]
    for group, (files, lines) in sorted(totals.items(), key=lambda item: -item[1][1]):
        label = f"`{prefix}{group}`" if not group.startswith("(") else f"`{prefix or './'}` {group}"
        rows.append(f"| {label} | {files} | {lines:,} |")
    return "md", "\n".join(rows)


def python_package_graph(rev, package):
    """Import edges between the direct children (subpackages and modules) of one Python package."""
    package = package.rstrip("/")
    name = package.split("/")[-1]
    units = {}
    for path in sorted(rev.files):
        if path.startswith(package + "/") and path.endswith(".py"):
            rest = path[len(package) + 1:].split("/")
            unit = rest[0][:-3] if len(rest) == 1 else rest[0]
            if unit not in ("__init__", "__main__"):
                units.setdefault(unit, []).append(path)
    edges, lines = set(), {}
    for unit, files in units.items():
        lines[unit] = sum(rev.read(f).count("\n") for f in files)
        for f in files:
            try:
                tree = ast.parse(rev.read(f))
            except SyntaxError:
                continue
            package_parts = f[len(package) + 1:-3].split("/")[:-1]
            for node in ast.walk(tree):
                candidates = []
                if isinstance(node, ast.Import):
                    candidates = [a.name.split(".")[1:] for a in node.names if a.name.split(".")[0] == name]
                elif isinstance(node, ast.ImportFrom):
                    if node.level:
                        up = node.level - 1
                        if up > len(package_parts):
                            continue
                        module = package_parts[:len(package_parts) - up] + (node.module.split(".") if node.module else [])
                    elif node.module and node.module.split(".")[0] == name:
                        module = node.module.split(".")[1:]
                    else:
                        continue
                    candidates = [module] + [module + [a.name] for a in node.names]
                for parts in candidates:
                    if parts and parts[0] in units and parts[0] != unit:
                        edges.add((unit, parts[0]))

    def reaches(a, c, skip):
        stack, seen = [b for x, b in edges if x == a and (x, b) != skip], set()
        while stack:
            b = stack.pop()
            if b == c:
                return True
            if b not in seen:
                seen.add(b)
                stack.extend(y for x, y in edges if x == b)
        return False

    reduced = {(a, c) for a, c in edges if not reaches(a, c, (a, c))}
    level, cyclic = {u: 0 for u in units}, False
    for rounds in range(len(units) + 1):
        changed = False
        for a, b in edges:
            if level[a] < level[b] + 1:
                level[a], changed = level[b] + 1, True
        if not changed:
            break
        if rounds == len(units):
            cyclic = True
    return {"units": units, "edges": edges, "reduced": reduced, "lines": lines, "level": level, "cyclic": cyclic}


def gen_py_imports(page, package=None, reduce="no", **_):
    """Modules of one Python package by layer, with imports both ways. reduce=yes drops an import that a
    longer chain already implies, which keeps large packages readable."""
    if not package:
        raise WikiError("py-imports needs package=<path to the package folder>")
    graph = python_package_graph(page.ctx.rev, package)
    described = page.ctx.config.get("descriptions", {})
    reduced = reduce in ("yes", "true", "1")
    imports_head = "Imports (chains implied)" if reduced else "Imports"
    rows = [f"| Module | Layer | Lines | {imports_head} | Imported by | Holds |", "| --- | --- | --- | --- | --- | --- |"]
    edges = graph["reduced"] if reduced else graph["edges"]
    for unit in sorted(graph["units"], key=lambda u: (graph["level"][u], u)):
        uses = ", ".join(f"`{b}`" for a, b in sorted(edges) if a == unit) or "none"
        users = ", ".join(f"`{a}`" for a, b in sorted(graph["edges"]) if b == unit) or "none"
        rows.append(f"| `{unit}` | {graph['level'][unit]} | {graph['lines'][unit]:,} | {uses} | {users} | {described.get(unit, '')} |")
    note = ("\n\n> !warning **Import cycle.** Some modules import each other, so layers are approximate."
            if graph["cyclic"] else "")
    return "md", "\n".join(rows) + note


def gen_py_layers(page, package=None, **_):
    if not package:
        raise WikiError("py-layers needs package=<path to the package folder>")
    graph = python_package_graph(page.ctx.rev, package)
    rows = []
    for lvl in sorted(set(graph["level"].values()), reverse=True):
        chips = "".join(f'<li class="layer__pkg"><code>{html.escape(u)}</code><span class="measured">{graph["lines"][u]:,}</span></li>'
                        for u in sorted(u for u in graph["units"] if graph["level"][u] == lvl))
        rows.append(f'<li class="layer"><span class="layer__name">Layer {lvl}</span><ul class="layer__pkgs">{chips}</ul></li>')
    return "html", '<ol class="layers" aria-label="Layers, top imports bottom">' + "".join(rows) + "</ol>"


BUILTIN_GENERATORS = {
    "bench-matrix": gen_bench_matrix, "bench-bars": gen_bench_bars, "bench-split": gen_bench_split,
    "bench-compare": gen_bench_compare, "bench-effect": gen_bench_effect, "bench-protocol": gen_bench_protocol,
    "bench-readings": gen_bench_readings, "bench-cases": gen_bench_cases,
    "code-size": gen_code_size, "py-imports": gen_py_imports, "py-layers": gen_py_layers,
}


# ---------------------------------------------------------------- page rendering

APOSTROPHE = re.compile(r"(?<=\w)'(?=\w)|(?<=s)'(?=\s)")
CODE_SPAN = re.compile(r"`([^`]+)`")
MATH_SPAN = re.compile(r"(?<![\\$])\$(?!\$)(.+?)(?<!\\)\$")
LINK = re.compile(r"\[([^\]]+)\]\(((?:\\.|[^)\s\\])+)\)")
BOLD = re.compile(r"\*\*(.+?)\*\*")
ITALIC = re.compile(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])")
LIST_ITEM = re.compile(r"^\s*(-|\d+\.)\s+")
VALUE = re.compile(r"\{\{\s*((?:rev|bench|facts)\.[^\s}]+)\s*\}\}")
VIEWBOX = re.compile(r'viewBox="0 0 ([\d.]+) ([\d.]+)"')


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"<[^>]+>|`", "", text).lower()).strip("-") or "section"


def split_row(row):
    row = row.strip()
    row = row[1:-1] if row.endswith("|") else row[1:]
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", row)]


def strip_tags(text):
    return re.sub(r"<[^>]+>", "", text)


class PageRenderer:
    def __init__(self, ctx, page):
        self.ctx, self.page = ctx, page
        self.cited, self.figures, self.toc, self.anchors, self.has_math = {}, [], [], set(), False

    def where(self):
        return f"{self.page['id']}.md"

    def ref(self, target):
        try:
            found = resolve(self.ctx, target)
        except WikiError as error:
            raise WikiError(f"{self.where()}: {error}") from None
        self.cited[target] = found
        return found

    def inline(self, text):
        kept = []

        def stash(fragment):
            kept.append(fragment)
            return f"\x00{len(kept) - 1}\x00"

        def link(m):
            label, target = m.group(1), m.group(2)
            if target.split(":", 1)[0] in CITATION_KINDS:
                found = self.ref(target)
                where = f"{found['path']}, lines {found['start']} to {found['end']}"
                return stash(f'<a class="ref" href="{html.escape(code_url(self.ctx, found))}" title="{html.escape(where)}">'
                             f'{self.inline(label)}</a>')
            return stash(f'<a href="{html.escape(target)}">{self.inline(label)}</a>')

        text = LINK.sub(link, text)
        text = CODE_SPAN.sub(lambda m: stash(f"<code>{html.escape(m.group(1))}</code>"), text)

        def math_span(m):
            self.has_math = True
            return stash(f'<span class="math">\\({html.escape(m.group(1))}\\)</span>')

        text = MATH_SPAN.sub(math_span, text)
        text = html.escape(text, quote=False)
        text = APOSTROPHE.sub("’", text)
        text = BOLD.sub(r"<strong>\1</strong>", text)
        text = ITALIC.sub(r"<em>\1</em>", text)
        return re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m.group(1))], text)

    def unique(self, anchor):
        base, n = anchor, 2
        while anchor in self.anchors:
            anchor, n = f"{base}-{n}", n + 1
        self.anchors.add(anchor)
        return anchor

    def code_block(self, code, lang, title):
        caption = f"<figcaption>{self.inline(title)}</figcaption>" if title else ""
        return (f'<figure class="code">{caption}<pre><code data-lang="{html.escape(lang or "text")}">'
                f"{html.escape(code)}</code></pre></figure>")

    def table(self, rows):
        head = split_row(rows[0])
        body = [split_row(r) for r in rows[1:] if not re.match(r"^\|\s*:?-{3,}", r.strip())]
        th = "".join(f'<th scope="col">{self.inline(c)}</th>' for c in head)
        labels = [html.escape(strip_tags(self.inline(c)), quote=True) for c in head]
        trs = "".join("<tr>" + "".join(f'<td data-label="{labels[i] if i < len(labels) else ""}">{self.inline(c)}</td>'
                                       for i, c in enumerate(r)) + "</tr>" for r in body)
        return f'<div class="table-wrap"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>'

    def markdown(self, text):
        lines, out, para, i = text.split("\n"), [], [], 0

        def flush():
            if para:
                out.append(f"<p>{self.inline(' '.join(para))}</p>")
                para.clear()

        while i < len(lines):
            stripped = lines[i].strip()
            if not stripped:
                flush()
                i += 1
            elif stripped.startswith("```"):
                flush()
                info, title = stripped[3:].strip(), ""
                m = re.search(r'title="([^"]*)"', info)
                if m:
                    title, info = m.group(1), info[: m.start()].strip()
                body, i = [], i + 1
                while i < len(lines) and not lines[i].strip().startswith("```"):
                    body.append(lines[i])
                    i += 1
                out.append(self.code_block("\n".join(body), info, title))
                i += 1
            elif stripped.startswith("$$"):
                flush()
                rest = stripped[2:]
                if rest.endswith("$$") and rest:
                    tex, i = rest[:-2], i + 1
                else:
                    parts, i = ([rest] if rest else []), i + 1
                    while i < len(lines) and not lines[i].strip().endswith("$$"):
                        parts.append(lines[i])
                        i += 1
                    if i < len(lines):
                        parts.append(lines[i].strip()[:-2])
                    tex, i = "\n".join(parts), i + 1
                self.has_math = True
                out.append(f'<div class="math math--display">\\[{html.escape(tex.strip())}\\]</div>')
            elif re.match(r"^#{2,3}\s", stripped):
                flush()
                level = len(stripped) - len(stripped.lstrip("#"))
                title = stripped[level:].strip()
                anchor = self.unique(slug(title))
                if level == 2:
                    self.toc.append((anchor, title))
                out.append(f'<h{level} id="{anchor}">{self.inline(title)}</h{level}>')
                i += 1
            elif stripped.startswith("::"):
                flush()
                out.append(self.directive(stripped[2:]))
                i += 1
            elif stripped.startswith(">"):
                flush()
                body = []
                while i < len(lines) and lines[i].strip().startswith(">"):
                    body.append(lines[i].strip()[1:].strip())
                    i += 1
                kind = "callout--warning" if body and body[0].startswith("!warning") else ""
                if kind:
                    body[0] = body[0][len("!warning"):].strip()
                out.append(f'<aside class="callout {kind}">{self.markdown(chr(10).join(body))}</aside>')
            elif stripped.startswith("|"):
                flush()
                rows = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    rows.append(lines[i])
                    i += 1
                out.append(self.table(rows))
            elif LIST_ITEM.match(stripped):
                flush()
                ordered, items = not stripped.startswith("-"), []
                while i < len(lines) and LIST_ITEM.match(lines[i]):
                    items.append(LIST_ITEM.sub("", lines[i]).strip())
                    i += 1
                    while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and not LIST_ITEM.match(lines[i]):
                        items[-1] += " " + lines[i].strip()
                        i += 1
                tag = "ol" if ordered else "ul"
                out.append(f"<{tag}>" + "".join(f"<li>{self.inline(x)}</li>" for x in items) + f"</{tag}>")
            else:
                para.append(stripped)
                i += 1
        flush()
        return "\n".join(out)

    def directive(self, text):
        try:
            words = shlex.split(text)
        except ValueError as error:
            raise WikiError(f"{self.where()}: cannot read ::{text}: {error}") from None
        name, options, positional = words[0], {}, []
        for word in words[1:]:
            key, eq, value = word.partition("=")
            if eq and re.fullmatch(r"[a-z_]+", key):
                options[key] = value
            else:
                positional.append(word)
        if name == "figure":
            return self.figure(positional[0], options)
        if name in ("stages", "pipeline"):
            return stages_html(self.ctx, positional[0] if positional else "")
        if name == "code":
            return self.code_excerpt(positional[0], options)
        if name == "gen":
            generator = self.ctx.generators.get(positional[0])
            if generator is None:
                raise WikiError(f"{self.where()}: unknown generator {positional[0]}; known: {', '.join(sorted(self.ctx.generators))}")
            try:
                kind, body = generator(self, **options)
            except WikiError as error:
                raise WikiError(f"{self.where()}: ::gen {positional[0]}: {error}") from None
            return self.markdown(body) if kind == "md" else body
        raise WikiError(f"{self.where()}: unknown directive ::{name}")

    def figure(self, figure_id, options):
        if figure_id not in self.ctx.figure_specs:
            raise WikiError(f"{self.where()}: no figure {figure_id} in src/figures or generated_figures")
        self.figures.append(figure_id)
        caption = options.get("caption", "")
        built = self.ctx.paths.wiki / "figures" / f"{figure_id}.html"
        if not built.exists():
            return (f'<figure class="figure"><p class="figure__missing">Figure <code>{html.escape(figure_id)}</code> is not built yet. '
                    f'Run build with Archify available.</p><figcaption>{self.inline(caption)}</figcaption></figure>')
        return (f'<figure class="figure"><iframe src="figures/{figure_id}.html?embed=1" title="{html.escape(strip_tags(caption))}" '
                f'loading="lazy" style="{figure_size(built, options)}"></iframe>'
                f'<figcaption>{self.inline(caption)} <a href="figures/{figure_id}.html">Open the interactive figure</a></figcaption></figure>')

    def code_excerpt(self, target, options):
        found = self.ref(target)
        lines = self.ctx.rev.read(found["path"]).splitlines()[found["start"] - 1:found["end"]]
        title = options.get("title", f"{found['path']}, lines {found['start']} to {found['end']}, at {self.ctx.rev.short}")
        lang = options.get("lang", LANG_BY_EXT.get(Path(found["path"]).suffix.lower(), "text"))
        return self.code_block(textwrap.dedent("\n".join(lines)), lang, f"[{title}]({target})")


def figure_size(built, options):
    """Size the frame from the drawing's viewBox so its height follows the column width."""
    found = None if "fixed" in options else VIEWBOX.search(built.read_text(errors="ignore"))
    if not found:
        return f"height: {int(options.get('height', 560))}px"
    width, height = float(found.group(1)), float(found.group(2))
    return f"height: calc((100cqw - 16px) * {height / width:.4f} + 22px)"


def stages_html(ctx, current):
    stages = ctx.config.get("stages") or []
    if not stages:
        raise WikiError("::stages needs a \"stages\" list in wiki.json")
    lit = set(filter(None, current.split(",")))
    unknown = lit - {s["id"] for s in stages}
    if unknown:
        raise WikiError(f"::stages: unknown stage {', '.join(sorted(unknown))}")
    items = []
    for number, stage in enumerate(stages, 1):
        here = stage["id"] in lit
        extra = ' stages__step--current" aria-current="step' if here else ""
        target = f'{stage["page"]}.html' if stage.get("page") else "#"
        items.append(f'<li class="stages__step{extra}"><a href="{target}">'
                     f'<span class="stages__n measured">{number}</span><span class="stages__label">{html.escape(stage["label"])}</span>'
                     f'<span class="stages__where">{html.escape(stage.get("where", ""))}</span></a></li>')
    label = html.escape(ctx.config.get("stages_label", "Order of one step"))
    return f'<nav class="stages" aria-label="{label}" style="--stage-count: {len(stages)}"><ol>' + "".join(items) + "</ol></nav>"


# ---------------------------------------------------------------- figures (Archify)

def find_archify(paths, config):
    ready, detail, folder = dependency_status("archify", paths.root,
        override=os.environ.get("ARCHIFY_BIN") or config.get("archify"))
    if not ready:
        raise WikiError(f"Archify dependency check failed: {detail}. Review the pinned source and run deps.")
    return (folder / DEPENDENCY_PINS["archify"]["entrypoint"]).resolve()


def bench_waterfall(ctx, figure_id, spec):
    data, case = ctx.bench.case(spec["case"])
    stages = case.get("stages") or {}
    order = [s for s in data.get("stages", []) if s["id"] in stages] or [{"id": k, "label": k} for k in stages]
    scale = {"s": 1, "ms": 1e3, "us": 1e6, "ns": 1e9}[spec.get("unit", "us")]
    divide = float(spec.get("divide_by", 1))
    repeat = int(spec.get("repeat", 1))
    sources = spec.get("sources", {})
    spans, t = [], 0.0
    for n in range(1, repeat + 1):
        begin, children = t, []
        for stage in order:
            duration = round(scale * stages[stage["id"]] / divide / repeat, 3)
            span = {"id": f"r{n}-{stage['id']}", "name": stage.get("label", stage["id"]), "service": stage.get("group", stage.get("label", stage["id"])),
                    "start": round(t, 3), "duration": duration}
            if repeat > 1:
                span["parent"] = f"r{n}"
            if stage["id"] in sources:
                span["sources"] = [{"cite": sources[stage["id"]]}]
            children.append(span)
            t += duration
        if repeat > 1:
            spans.append({"id": f"r{n}", "name": spec.get("repeat_label", "Iteration {n} of {total}").format(n=n, total=repeat),
                          "service": "Iteration", "start": round(begin, 3), "end": round(t, 3)})
        spans += children
    return "waterfall", {"schema_version": 1, "diagram_type": "waterfall",
                         "meta": {"title": spec.get("title", f"Where one iteration spends its time: {ctx.bench.case_label(data, case)}"),
                                  "subtitle": spec.get("subtitle", "Mean stage times from the benchmark, laid out in call order."),
                                  "evidence": "illustrative", "unit": spec.get("unit", "us"), "quality_profile": "showcase"},
                         "spans": spans}


GENERATED_FIGURE_KINDS = {"bench-waterfall": bench_waterfall}


def load_figure_specs(ctx):
    specs = {}
    if ctx.paths.figures.exists():
        for path in sorted(ctx.paths.figures.glob("*.json")):
            stem = path.name[: -len(".json")]
            if "." not in stem:
                raise WikiError(f"figure {path.name}: name it <id>.<archify type>.json, e.g. request.sequence.json")
            figure_id, kind = stem.rsplit(".", 1)
            specs[figure_id] = (kind, json.loads(path.read_text()))
    for figure_id, spec in (ctx.config.get("generated_figures") or {}).items():
        make = GENERATED_FIGURE_KINDS.get(spec.get("kind"))
        if make is None:
            raise WikiError(f"generated figure {figure_id}: unknown kind {spec.get('kind')}")
        specs[figure_id] = make(ctx, figure_id, spec)
    for figure_id, make in ctx.plugin_figures.items():
        specs[figure_id] = make(ctx)
    return specs


def resolve_figure(ctx, figure_id, spec):
    spec, cited = json.loads(json.dumps(spec)), {}

    def walk(node):
        if isinstance(node, dict):
            if isinstance(node.get("sources"), list):
                resolved = []
                for source in node["sources"]:
                    target = source.get("cite") or next((f"{k}:{source[k]}" for k in CITATION_KINDS if k in source), None)
                    if target:
                        try:
                            found = resolve(ctx, target)
                        except WikiError as error:
                            raise WikiError(f"figure {figure_id}: {error}") from None
                        cited[target] = found
                        source = {"path": found["path"], "line": found["start"], "end_line": found["end"]}
                    if source not in resolved:
                        resolved.append(source)
                node["sources"] = resolved[:3]
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(spec)
    meta = spec.setdefault("meta", {})
    meta["output"] = f"{figure_id}.html"
    if ctx.rev.origin:
        meta["repository"] = {"url": ctx.rev.origin, "revision": ctx.rev.sha, "provider": ctx.rev.provider, "link_mode": "local-only"}
    meta.setdefault("quality_profile", "showcase")
    return spec, cited


def render_figure(ctx, figure_id, kind, spec):
    archify = find_archify(ctx.paths, ctx.config)
    node = shutil.which("node")
    if not node:
        raise WikiError("figures need a separately trusted Node.js 18+ runtime")
    if spec["meta"]["quality_profile"] not in ("showcase", "standard"):
        raise WikiError(f"figure {figure_id}: unsupported Archify quality profile")
    folder = ctx.paths.build / "figures" / figure_id / sha(json.dumps(spec, sort_keys=True))[:12]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{figure_id}.json").write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n")
    result = subprocess.run([node, str(archify), "finalize", kind, f"{figure_id}.json", f"{figure_id}.html",
                             "--repo-root", str(ctx.paths.root), "--quality", spec["meta"]["quality_profile"], "--json"],
                            cwd=folder, env=archify_environment(), capture_output=True, text=True, timeout=180)
    if result.returncode != 0:
        try:
            receipt = json.loads(result.stdout)
        except ValueError:
            receipt = {}
        gates = receipt.get("gates", {})
        no_browser = any(d.get("code") == "viewer/chrome-unavailable" for d in receipt.get("diagnostics", []))
        if not (no_browser and gates.get("browser-check") == "skipped"
                and all(gates.get(g) == "pass" for g in ("validate", "deliver", "check"))):
            detail = (result.stdout or result.stderr).strip()[-2500:]
            hint = ("\nhint: Archify publishes with hard links; on a mount without them set LIVEWIKI_BUILD_DIR to a local folder."
                    if "EPERM" in detail or "link" in detail.lower() else "")
            raise WikiError(f"Archify could not finalize figure {figure_id}:\n{detail}{hint}")
        print(f"  note: {figure_id}: validate, deliver and check passed; browser check skipped (no Chrome; set ARCHIFY_CHROME)")
    return folder / f"{figure_id}.html"


# ---------------------------------------------------------------- context, review state, pages

class Context:
    def __init__(self, paths):
        self.paths = paths
        self.config = load_json(paths.config)
        if self.config is None:
            raise WikiError(f"{paths.rel(paths.config)} is missing; run init first")
        self.rev = Revision(paths.root)
        self.tz = dt.timezone(dt.timedelta(hours=self.config.get("utc_offset_hours", 0)))
        self.reviews = load_json(paths.reviews, {}) or {}
        self.generators = dict(BUILTIN_GENERATORS)
        self.plugin_figures, self.plugin_values = {}, None
        self.load_plugins()
        self.bench = Bench.load(self)
        self.figure_specs = load_figure_specs(self)
        self.resolved_figures, self.figure_cites = {}, {}
        self.page_figures = {}
        for figure_id, (kind, spec) in self.figure_specs.items():
            resolved, cited = resolve_figure(self, figure_id, spec)
            self.resolved_figures[figure_id] = (kind, resolved)
            self.figure_cites[figure_id] = cited

    def load_plugins(self):
        if not self.paths.plugins.exists():
            return
        spec = importlib.util.spec_from_file_location("livewiki_plugins", self.paths.plugins)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.generators.update(getattr(module, "GENERATORS", {}))
        self.plugin_figures = dict(getattr(module, "FIGURES", {}))
        self.plugin_values = getattr(module, "values", None)

    def values(self):
        out = {"rev.short": self.rev.short, "rev.sha": self.rev.sha,
               "rev.date": self.rev.committed.astimezone(self.tz).strftime("%-d %b %Y")}
        out.update(self.bench.values(self.tz))
        if self.plugin_values:
            out.update({f"facts.{k}": str(v) for k, v in self.plugin_values(self).items()})
        return out

    def rebuild_command(self):
        vendored = self.paths.src / "livewiki.py"
        script = self.paths.rel(vendored) if vendored.exists() else self.paths.rel(SCRIPT) + f" --wiki {self.paths.rel(self.paths.wiki)}"
        return f"python3 {script} build"


def review_state(page_id, cited, reviews):
    review = reviews.get(page_id)
    if not review:
        return {"state": "unreviewed", "changed": []}
    changed = [key for key, found in cited.items() if review.get("fingerprints", {}).get(key) != found["fingerprint"]]
    return {"state": "changed" if changed else "current", "changed": changed, "by": review["by"], "date": review["date"]}


def chip(state):
    if state["state"] == "current":
        return f'<span class="chip chip--person">Reviewed by {html.escape(state["by"])}, {html.escape(state["date"])}</span>'
    if state["state"] == "changed":
        return '<span class="chip chip--changed">Code changed since review</span>'
    return '<span class="chip">Not reviewed yet</span>'


def side_nav(ctx, current):
    groups = []
    for group in ctx.config["groups"]:
        here = ' aria-current="page"'
        links = "".join(
            f'<li><a href="{p["id"]}.html"{here if p["id"] == current else ""}>{html.escape(p["title"])}</a></li>'
            for p in ctx.config["pages"] if p["group"] == group["id"])
        groups.append(f'<li class="sidenav__group"><p class="sidenav__title">{html.escape(group["title"])}</p><ul>{links}</ul></li>')
    return ('<nav class="sidenav" aria-label="Wiki pages"><ul><li class="sidenav__group"><ul><li><a href="index.html">Home</a></li></ul></li>'
            + "".join(groups) + "</ul></nav>")


def page_meta(source):
    meta, body = {}, source
    if source.startswith("---\n"):
        head, _, body = source[4:].partition("\n---\n")
        for line in head.splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, body


def head_html(ctx, title, description, extra=""):
    fonts = ctx.config.get("fonts_css", "https://fonts.googleapis.com/css2?family=Host+Grotesk:wght@400;500"
                                        "&family=Atkinson+Hyperlegible+Mono:wght@400;500&display=swap")
    font_link = (f'<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                 f'<link href="{html.escape(fonts)}" rel="stylesheet">\n') if fonts else ""
    return (f'<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
            f"<title>{html.escape(title)}</title>\n<meta name=\"description\" content=\"{html.escape(description)}\">\n"
            f'{font_link}<link rel="stylesheet" href="assets/wiki.css">\n{extra}')


def math_head(ctx):
    base = ctx.config.get("katex", KATEX_CDN).rstrip("/")
    return (f'<link rel="stylesheet" href="{base}/katex.min.css">\n<script defer src="{base}/katex.min.js"></script>\n'
            f'<script defer src="{base}/contrib/auto-render.min.js"></script>\n<script defer src="assets/math.js"></script>\n')


def render_page(ctx, page):
    path = ctx.paths.pages / f"{page['id']}.md"
    if not path.exists():
        raise WikiError(f"page {page['id']}: {ctx.paths.rel(path)} is missing")
    source = re.sub(r"<!--.*?-->\n?", "", path.read_text(), flags=re.S)  # authoring notes stay out of the page
    holes = PLACEHOLDER.findall(source)
    if holes:
        raise WikiError(f"{page['id']}.md still has placeholders to fill: {', '.join(holes[:4])}")
    values = ctx.values()

    def substitute(match):
        if match.group(1) not in values:
            near = ", ".join(sorted(k for k in values if k.split(".")[0] == match.group(1).split(".")[0])[:8])
            raise WikiError(f"{page['id']}.md: unknown value {{{{{match.group(1)}}}}}; some known: {near}")
        return values[match.group(1)]

    meta, body = page_meta(VALUE.sub(substitute, source))
    renderer = PageRenderer(ctx, page)
    content = renderer.markdown(body)
    ctx.page_figures[page["id"]] = tuple(renderer.figures)
    lede = renderer.inline(meta.get("lede", ""))
    cited = dict(renderer.cited)
    for figure_id in renderer.figures:
        cited.update(ctx.figure_cites[figure_id])
    if re.search(r"\{\{\s*bench\.|::gen\s+bench-", source):
        for data in ctx.bench.sets.values():
            if ctx.rev.exists(data["_path"]):
                cited[f"file:{data['_path']}"] = resolve_file(ctx.rev, data["_path"])
    state = review_state(page["id"], cited, ctx.reviews)
    group = next((g["title"] for g in ctx.config["groups"] if g["id"] == page["group"]), "")
    warning = ""
    if state["state"] == "changed":
        names = ", ".join(f"<code>{html.escape(k.split(':', 1)[1][:60])}</code>" for k in state["changed"][:6])
        sign_cmd = ctx.rebuild_command().replace(" build", f" sign {page['id']} --by NAME")
        warning = (f'<aside class="callout callout--warning"><p><strong>Code changed since {html.escape(state["by"])} reviewed this page on '
                   f'{html.escape(state["date"])}:</strong> {names}. Read the sections that cite it, then run '
                   f'<code>{html.escape(sign_cmd)}</code>.</p></aside>')
    toc = "".join(f'<li><a href="#{a}">{renderer.inline(t)}</a></li>' for a, t in renderer.toc)
    extra = ('<script defer src="assets/figure.js"></script>\n' if renderer.figures else "") + (math_head(ctx) if renderer.has_math else "")
    review_line = ("Not reviewed yet" if state["state"] == "unreviewed"
                   else f"{html.escape(state['by'])}, {html.escape(state['date'])}" + (" (code changed since)" if state["state"] == "changed" else ""))
    description = strip_tags(lede).replace("\\(", "").replace("\\)", "")
    title = ctx.config.get("title", "Project")
    runs_on = f'<div><dt>Runs on</dt><dd>{html.escape(meta["runs_on"])}</dd></div>\n' if meta.get("runs_on") else ""
    document = f"""<!doctype html>
<html lang="en">
<head>
{head_html(ctx, f"{page['title']} | {title} wiki", description, extra)}</head>
<body>
<header class="topbar"><div class="topbar__inner"><a class="wordmark" href="index.html">{html.escape(title)} <span class="wordmark__sub">wiki</span></a>
<p class="topbar__pin">Pinned to <span class="measured">{ctx.rev.short}</span></p></div></header>
<div class="layout">
{side_nav(ctx, page['id'])}
<main class="doc" id="main">
<p class="doc__group">{html.escape(group)}</p>
<h1>{html.escape(page['title'])}</h1>
<p class="lede">{lede}</p>
{warning}
{content}
<footer class="doc__status">
<dl>
<div><dt>Pinned commit</dt><dd class="measured">{ctx.rev.short}</dd></div>
<div><dt>Code this page cites</dt><dd>{len(cited)} citation{"" if len(cited) == 1 else "s"}, fingerprinted</dd></div>
{runs_on}<div><dt>Human review</dt><dd>{review_line}</dd></div>
<div><dt>Rebuild</dt><dd><code>{html.escape(ctx.rebuild_command())}</code></dd></div>
</dl>
</footer>
</main>
<aside class="toc" aria-label="On this page"><p class="toc__title">On this page</p><ol>{toc}</ol></aside>
</div>
</body>
</html>
"""
    return document, cited, state


def render_home(ctx, manifest):
    template_path = ctx.paths.site / "home.template.html"
    template = template_path.read_text() if template_path.exists() else (SKILL_DIR / "assets" / "site" / "home.template.html").read_text()
    sections = []
    for group in ctx.config["groups"]:
        rows = []
        for page in [p for p in ctx.config["pages"] if p["group"] == group["id"]]:
            state = manifest["pages"].get(page["id"], {}).get("review", {"state": "unreviewed"})
            rows.append(f'<li class="index__row"><a class="index__link" href="{page["id"]}.html">'
                        f'<span class="index__title">{html.escape(page["title"])}</span>'
                        f'<span class="index__summary">{html.escape(page.get("summary", ""))}</span></a>{chip(state)}</li>')
        sections.append(f'<li class="index__group"><h2 class="index__heading">{html.escape(group["title"])}</h2>'
                        f'<ol class="index__list">{"".join(rows)}</ol></li>')
    readings = ""
    if ctx.config.get("home_readings"):
        panels = []
        for ref in ctx.config["home_readings"]:
            data, case = ctx.bench.case(ref)
            panels.append(f'<div class="panel"><p class="panel__label">{html.escape(ctx.bench.case_label(data, case))}</p>'
                          f'<p class="panel__value measured">{html.escape(ctx.bench.fmt(data, case["mean"]))}</p></div>')
        readings = '<section class="home__readings" aria-label="Measured"><div class="panels">' + "".join(panels) + "</div></section>"
    built = dt.datetime.fromisoformat(manifest["built_at"]).astimezone(ctx.tz)
    replacements = {
        "head": head_html(ctx, f"{ctx.config.get('title', 'Project')} wiki", ctx.config.get("tagline", "")),
        "title": html.escape(ctx.config.get("title", "Project")), "tagline": html.escape(ctx.config.get("tagline", "")),
        "page_sections": "\n".join(sections), "readings": readings, "short_sha": ctx.rev.short,
        "first_page": ctx.config["pages"][0]["id"] + ".html", "first_title": html.escape(ctx.config["pages"][0]["title"]),
        "committed": ctx.rev.committed.astimezone(ctx.tz).strftime("%-d %b %Y, %H:%M"),
        "built": built.strftime("%-d %b %Y, %H:%M"), "tz": "UTC" + built.strftime("%z")[:3],
        "rebuild": html.escape(ctx.rebuild_command()),
    }
    return re.sub(r"\{\{(\w+)\}\}", lambda m: replacements.get(m.group(1), m.group(0)), template)


def redirect_page(target):
    return (f'<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>Moved</title>'
            f'<meta http-equiv="refresh" content="0; url={target}.html"><meta name="description" content="This page moved to {target}.html.">'
            f'<style>/* Hallmark · shape: redirect stub for a retired page */ html,body{{overflow-x:clip}}'
            f'a:focus-visible{{outline:2px solid currentColor;outline-offset:2px}}</style></head>'
            f'<body><p>This page moved to <a href="{target}.html">{target}.html</a>.</p></body></html>\n')


def collect_names(node, mode):
    if mode == "names":
        return sorted({t.id for item in getattr(node, "body", []) if isinstance(item, (ast.Assign, ast.AnnAssign))
                       for t in (item.targets if isinstance(item, ast.Assign) else [item.target]) if isinstance(t, ast.Name)})
    return sorted({n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value.strip()})


def figure_policy_errors(ctx):
    policy = ctx.config.get("figure_policy", "required")
    if policy == "text-only":
        return [] if str(ctx.config.get("text_only_reason", "")).strip() else [
            "text-only figure policy requires a documented user-approved reason"]
    if policy != "required":
        return ["figure_policy must be required or text-only"]
    overview = ctx.config.get("overview_page", "overview")
    for figure_id in ctx.page_figures.get(overview, ()):
        kind, _ = ctx.resolved_figures[figure_id]
        if kind == "sequence" and ctx.figure_cites[figure_id]:
            return []
    return ["overview requires an embedded, code-cited Archify sequence figure; "
            "add src/figures/<id>.sequence.json and a ::figure directive"]


def checks(ctx, rendered):
    errors = figure_policy_errors(ctx)
    page_ids = {p["id"] for p in ctx.config["pages"]}
    for page in ctx.config["pages"]:
        if page["group"] not in {g["id"] for g in ctx.config["groups"]}:
            errors.append(f"page {page['id']}: unknown group {page['group']}")
    holes = PLACEHOLDER.findall(ctx.paths.config.read_text())
    if holes:
        errors.append(f"wiki.json still has placeholders: {', '.join(holes[:4])}")
    for name, data in ctx.bench.sets.items():
        if PLACEHOLDER.search(json.dumps(data)):
            errors.append(f"benchmark set {name} ({data['_path']}) is still the example data; point wiki.json at a real campaign")
    for rule in ctx.config.get("coverage", []):
        module, _, qualname = rule["sym"].partition(":")
        path = python_path(ctx.rev, ctx.config, module)
        node = find_node(ast.parse(ctx.rev.read(path)), qualname) if qualname else ast.parse(ctx.rev.read(path))
        if node is None:
            errors.append(f"coverage: {rule['sym']} not found")
            continue
        source = (ctx.paths.pages / f"{rule['page']}.md").read_text()
        missing = [n for n in collect_names(node, rule.get("collect", "names")) if f"`{n}`" not in source]
        if missing:
            errors.append(f"{rule['page']}.md does not name these from {rule['sym']}: " + ", ".join(missing))
    for page_id, (document, _, _) in rendered.items():
        for target in re.findall(r'href="([A-Za-z0-9_-]+)\.html', document):
            if target not in page_ids | {"index"} | set(ctx.config.get("retired", {})):
                errors.append(f"{page_id}.html links to a page that does not exist: {target}.html")
    for stage in ctx.config.get("stages", []):
        if stage.get("page") and stage["page"] not in page_ids:
            errors.append(f"stage {stage['id']} points to unknown page {stage['page']}")
    return errors


# ---------------------------------------------------------------- commands

def cmd_init(paths, args):
    if paths.config.exists():
        raise WikiError(f"{paths.rel(paths.config)} exists; init only scaffolds a new wiki")
    templates, assets = SKILL_DIR / "templates", SKILL_DIR / "assets" / "site"
    paths.pages.mkdir(parents=True, exist_ok=True)
    paths.figures.mkdir(parents=True, exist_ok=True)
    paths.site.mkdir(parents=True, exist_ok=True)
    config = (templates / "wiki.json").read_text().replace("[[project title]]", args.title)
    paths.config.write_text(config)
    for page in sorted((templates / "pages").glob("*.md")):
        shutil.copyfile(page, paths.pages / page.name)
    for asset in sorted(assets.iterdir()):
        shutil.copyfile(asset, paths.site / asset.name)
    shutil.copyfile(templates / "plugins.py", paths.plugins)
    (paths.src / "benchmarks").mkdir(exist_ok=True)
    shutil.copyfile(templates / "benchmark.example.json", paths.src / "benchmarks" / "example.json")
    data = json.loads(paths.config.read_text())
    data["benchmarks"] = {"main": paths.rel(paths.src / "benchmarks" / "example.json")}
    write_json(paths.config, data)
    shutil.copyfile(SCRIPT, paths.src / "livewiki.py")
    write_json(paths.reviews, {})
    print(f"scaffolded {paths.rel(paths.src)}: wiki.json, pages/, figures/, site/, benchmarks/, plugins.py, livewiki.py")
    print("next: analyse the code (references/01-analyze.md), fill every [[...]] placeholder, then run")
    print(f"  python3 {paths.rel(paths.src / 'livewiki.py')} build")
    ignored = subprocess.run(["git", "check-ignore", "-q", str(paths.build)], cwd=paths.root).returncode == 0
    if not ignored and not os.environ.get("LIVEWIKI_BUILD_DIR"):
        print(f"also add {paths.rel(paths.root / '.livewiki-build')}/ to .gitignore (Archify scratch and receipts)")


def build_figures(ctx, args, previous):
    out = ctx.paths.wiki / "figures"
    out.mkdir(parents=True, exist_ok=True)
    figures = {}
    for figure_id, (kind, spec) in ctx.resolved_figures.items():
        digest = sha(json.dumps(spec, sort_keys=True))
        target = out / f"{figure_id}.html"
        old = previous.get("figures", {}).get(figure_id, {})
        if args.no_figures:
            figures[figure_id] = old if target.exists() else {"type": kind, "skipped": True}
            continue
        if (args.force or old.get("renderer") != "archify" or old.get("spec_sha256") != digest
                or not target.exists() or old.get("html_sha256") != sha(target.read_bytes())):
            print(f"figure {figure_id} ({kind}) ...", flush=True)
            shutil.copyfile(render_figure(ctx, figure_id, kind, spec), target)
        figures[figure_id] = {"type": kind, "renderer": "archify", "spec_sha256": digest,
                              "html_sha256": sha(target.read_bytes())}
    return figures


def cmd_build(paths, args):
    ctx = Context(paths)
    if args.no_figures and ctx.config.get("figure_policy", "required") != "text-only":
        raise WikiError("--no-figures is only allowed for explicitly approved text-only wikis")
    watch = ctx.config.get("watch", ["src"])
    dirty = ctx.rev.dirty(watch)
    if dirty:
        print(f"note: pinned to commit {ctx.rev.short}; {len(dirty)} uncommitted change(s) under {', '.join(watch)} are not described")
    rendered = {page["id"]: render_page(ctx, page) for page in ctx.config["pages"]}
    errors = checks(ctx, rendered)
    if errors:
        raise WikiError("\n".join(errors))
    previous = load_json(paths.manifest, {}) or {}
    figures = build_figures(ctx, args, previous)
    rendered = {page["id"]: render_page(ctx, page) for page in ctx.config["pages"]}  # again, now sized to the figures
    pages = {}
    for page in ctx.config["pages"]:
        document, cited, state = rendered[page["id"]]
        target = paths.wiki / f"{page['id']}.html"
        if not target.exists() or target.read_text() != document:
            target.write_text(document)
            print(f"page   {page['id']}")
        pages[page["id"]] = {"title": page["title"], "html_sha256": sha(document), "review": state,
                             "cites": {k: {"path": f["path"], "lines": f"{f['start']}:{f['end']}", "fingerprint": f["fingerprint"]}
                                       for k, f in sorted(cited.items())}}
    for old_id, new_id in ctx.config.get("retired", {}).items():
        (paths.wiki / f"{old_id}.html").write_text(redirect_page(new_id))
    assets = paths.wiki / "assets"
    assets.mkdir(exist_ok=True)
    for name in SITE_ASSETS:
        source = paths.site / name if (paths.site / name).exists() else SKILL_DIR / "assets" / "site" / name
        shutil.copyfile(source, assets / name)
    benchmarks = {name: data["_sha"] for name, data in ctx.bench.sets.items()}
    manifest = {"revision": ctx.rev.sha, "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "benchmarks": benchmarks, "pages": pages, "figures": figures}
    if previous.get("built_at") and all(previous.get(k) == manifest[k] for k in ("revision", "benchmarks", "pages", "figures")):
        manifest["built_at"] = previous["built_at"]
    write_json(paths.manifest, manifest)
    if not paths.reviews.exists():
        write_json(paths.reviews, {})
    (paths.wiki / "index.html").write_text(render_home(ctx, manifest))
    print(f"wrote {len(pages)} pages, {len(figures)} figures and index.html, pinned to {ctx.rev.short}")
    stale = [pid for pid, p in pages.items() if p["review"]["state"] == "changed"]
    if stale:
        print("pages whose cited code changed since review: " + ", ".join(stale))


def cmd_check(paths, args):
    ctx = Context(paths)
    manifest = load_json(paths.manifest)
    if manifest is None:
        raise WikiError("manifest.json is missing; run build")
    rendered = {page["id"]: render_page(ctx, page) for page in ctx.config["pages"]}
    errors, warnings = checks(ctx, rendered), []
    if manifest["revision"] != ctx.rev.sha:
        warnings.append(f"wiki was built at {manifest['revision'][:7]}, HEAD is {ctx.rev.short}: run build")
    for page_id, (document, _, state) in rendered.items():
        target = paths.wiki / f"{page_id}.html"
        entry = manifest["pages"].get(page_id)
        if not entry or not target.exists():
            errors.append(f"{page_id}: not rendered; run build")
            continue
        if sha(target.read_bytes()) != entry["html_sha256"]:
            errors.append(f"{page_id}.html does not match the manifest (edited by hand, or a build was interrupted); "
                          f"edit src/pages/{page_id}.md if needed and run build")
        elif target.read_text() != document:
            if ctx.config.get("figure_policy", "required") == "required" and page_id == ctx.config.get("overview_page", "overview"):
                errors.append(f"{page_id}: required overview output is stale; run build")
            else:
                warnings.append(f"{page_id}: sources or generated facts changed; run build")
        if state["state"] == "changed":
            warnings.append(f"{page_id}: cited code changed since {state['by']} reviewed it on {state['date']}")
    for figure_id, (kind, spec) in ctx.resolved_figures.items():
        entry = manifest.get("figures", {}).get(figure_id)
        target = paths.wiki / "figures" / f"{figure_id}.html"
        if entry and entry.get("skipped"):
            (errors if ctx.config.get("figure_policy", "required") == "required" else warnings).append(
                f"figure {figure_id}: skipped (built with --no-figures)")
        elif entry and entry.get("renderer") != "archify":
            errors.append(f"figure {figure_id}: no Archify render recorded; run build --force")
        elif not entry or not target.exists():
            errors.append(f"figure {figure_id}: not rendered; run build")
        elif sha(target.read_bytes()) != entry["html_sha256"]:
            errors.append(f"figures/{figure_id}.html was edited by hand; edit its spec and rebuild")
        elif entry["spec_sha256"] != sha(json.dumps(spec, sort_keys=True)):
            errors.append(f"figure {figure_id}: its cited code or data changed; run build")
    home = paths.wiki / "index.html"
    if not home.exists() or home.read_text() != render_home(ctx, manifest):
        warnings.append("index.html is out of date; run build")
    for path in paths.wiki.rglob("*"):
        rel = path.relative_to(paths.wiki)
        if path.is_file() and path.suffix in (".html", ".json", ".css", ".md", ".js") and rel.parts[0] not in ("src", "_to_delete"):
            if ABSOLUTE_PATH.search(path.read_text(errors="ignore")):
                errors.append(f"{paths.rel(path)} contains an absolute machine path")
    for line in warnings:
        print("warning: " + line)
    for line in errors:
        print("error: " + line)
    if errors or (args.strict and warnings):
        sys.exit(1)
    print(f"check passed: {len(rendered)} pages and {len(ctx.resolved_figures)} figures pinned to {manifest['revision'][:7]}"
          + (f", {len(warnings)} warning(s)" if warnings else ""))


def cmd_stale(paths, args):
    ctx = Context(paths)
    for page in ctx.config["pages"]:
        _, cited, state = render_page(ctx, page)
        if state["state"] == "changed":
            print(f"{page['id']:<22} changed since {state['by']} reviewed it on {state['date']}:")
            for key in state["changed"]:
                print(f"    {key}  ({cited[key]['path']}:{cited[key]['start']})")
        elif state["state"] == "unreviewed":
            print(f"{page['id']:<22} not reviewed yet")
        else:
            print(f"{page['id']:<22} current (reviewed by {state['by']}, {state['date']})")


def cmd_sign(paths, args):
    ctx = Context(paths)
    page = next((p for p in ctx.config["pages"] if p["id"] == args.page), None)
    if page is None:
        raise WikiError(f"unknown page {args.page}")
    if args.no_figures and ctx.config.get("figure_policy", "required") != "text-only":
        raise WikiError("--no-figures is only allowed for explicitly approved text-only wikis")
    rendered = {p["id"]: render_page(ctx, p) for p in ctx.config["pages"]}
    errors = checks(ctx, rendered)
    if errors:
        raise WikiError("\\n".join(errors))
    _, cited, _ = rendered[args.page]
    reviews = load_json(paths.reviews, {}) or {}
    reviews[args.page] = {"by": args.by, "date": dt.datetime.now(ctx.tz).strftime("%-d %b %Y"), "revision": ctx.rev.sha,
                          "fingerprints": {key: found["fingerprint"] for key, found in sorted(cited.items())}}
    write_json(paths.reviews, reviews)
    print(f"recorded {args.by}'s review of {args.page} at {ctx.rev.short}")
    cmd_build(paths, argparse.Namespace(force=False, no_figures=args.no_figures))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--wiki", help="the wiki folder (holds src/wiki.json)")
    sub = parser.add_subparsers(dest="command", required=True)
    deps = sub.add_parser("deps", help="read-only pinned dependency check; never installs or launches tools")
    deps.add_argument("--text-only", action="store_true", help="check for a separately user-approved text-only wiki")
    init = sub.add_parser("init", help="scaffold a new wiki from the skill templates")
    init.add_argument("--title", required=True)
    build = sub.add_parser("build", help="regenerate facts, figures and pages")
    build.add_argument("--force", action="store_true", help="re-render every figure")
    build.add_argument("--no-figures", action="store_true", help="skip Archify; keep existing figures")
    check = sub.add_parser("check", help="verify without rendering")
    check.add_argument("--strict", action="store_true", help="treat warnings as errors")
    sub.add_parser("stale", help="pages whose cited code changed since review")
    sign = sub.add_parser("sign", help="record a human review of a page")
    sign.add_argument("page")
    sign.add_argument("--by", required=True)
    sign.add_argument("--no-figures", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.command == "deps":
            return cmd_deps(args)
        paths = Paths(locate_wiki(args.wiki))
        {"init": cmd_init, "build": cmd_build, "check": cmd_check, "stale": cmd_stale, "sign": cmd_sign}[args.command](paths, args)
    except (WikiError, OSError, subprocess.SubprocessError, json.JSONDecodeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
