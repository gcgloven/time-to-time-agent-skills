"""Test capture-specific Archify build and archived provenance gates."""
from copy import deepcopy
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from test_render_wiki import fixture, wiki
import archify_figures as figures


def bind_capture(capture, root, revision, *, optimized=False):
    """Native diagram candidates for a two-module fixture, not derived from timing rows."""
    source = lambda path, end: [{"path": path, "line": 1, "end_line": end}]
    nodes = [
        {"id": "app", "type": "backend", "label": "Importer", "sources": source("app.py", 4)},
        {"id": "normalize", "type": "backend", "label": "Normalize", "sources": source("normalize.py", 2)},
    ]
    def spec(kind, **kwargs):
        return {"schema_version": 1, "diagram_type": kind, "meta": {
            "title": f"Catalog {kind}", "output": f"{kind}.html", "quality_profile": "showcase",
            "repository": {"url": "https://example.com/catalog.git", "revision": revision, "link_mode": "local-only"}}, **kwargs}
    capture.update(source=f"{revision} — synthetic source fixture", evidence_kind="static", runs=[], metrics=[],
                   source_revision=revision, archify={"repo_root": str(root),
        "architecture": spec("architecture", components=[{**nodes[0], "pos": [80, 180], "size": [160, 64]},
                                                           {**nodes[1], "pos": [360, 180], "size": [160, 64]}],
                             connections=[{"from": "app", "to": "normalize", "label": "records"}]),
        "sequence": spec("sequence", participants=nodes,
                         messages=[{"from": "app", "to": "normalize", "y": 175, "label": "normalize batch" if optimized else "normalize record"},
                                   {"from": "normalize", "to": "app", "y": 240, "label": "normalized", "variant": "return"}])})
    return capture


def review_with_captures(root, before="a" * 40, after="b" * 40):
    data = fixture("comparison")
    data.pop("figure_policy")
    bind_capture(data["baseline"], root, before)
    bind_capture(data["treatment"], root, after, optimized=True)
    return data


def fake_finalize(kind, capture, spec):
    spec_data = figures.json_bytes(spec)
    width, height = (1000, 600) if kind == "architecture" else (600, 1400)
    html = (f'<html><body><svg viewBox="0 0 24 24"></svg>{kind} {capture["source_revision"]}'
            f'<div class="diagram-container"><svg viewBox="0 0 {width} {height}"></svg></div></body></html>').encode()
    evidence = {key: {"sha256": figures.sha(data), "bytes": len(data)}
                for key, data in (("specification", spec_data), ("artifact", html))}
    summary = {"ok": True, "command": "finalize", "type": kind, "status": "pass",
               "gates": dict.fromkeys(figures.GATES, "pass"), **evidence}
    delivery = {"command": "deliver", "type": kind, "status": "current", **evidence}
    return {".json": spec_data, ".html": html, ".finalize-summary.json": figures.json_bytes(summary),
            ".delivery.json": figures.json_bytes(delivery)}


class ArchifyTests(unittest.TestCase):
    def test_require_both_candidates_on_each_capture(self):
        data = review_with_captures("/tmp")
        del data["treatment"]["archify"]["sequence"]
        with self.assertRaisesRegex(ValueError, "treatment: Archify sequence"):
            wiki.validate(data)

    def test_reject_wrong_revision_and_missing_citation(self):
        data = review_with_captures("/tmp")
        wrong = deepcopy(data)
        wrong["treatment"]["archify"]["sequence"]["meta"]["repository"]["revision"] = "a" * 40
        with self.assertRaisesRegex(ValueError, "revision must match"):
            wiki.validate(wrong)
        del data["baseline"]["archify"]["architecture"]["components"][0]["sources"]
        with self.assertRaisesRegex(ValueError, "source line citations"):
            wiki.validate(data)

    def test_illustrative_policy_cannot_hide_a_real_capture(self):
        data = fixture()
        data["baseline"].update(evidence_kind="static", runs=[])
        with self.assertRaisesRegex(ValueError, "illustrative-only"):
            wiki.validate(data)

    def test_compare_build_integrates_both_figures_and_checks_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = review_with_captures(tmp)
            target = Path(tmp) / "edition"
            with patch.object(figures, "finalize", side_effect=fake_finalize) as run:
                wiki.write_review(data, target)
                self.assertEqual(run.call_count, 4)
                wiki.write_review(data, target, check=True)
                self.assertEqual(run.call_count, 4)  # No tool required for an archived edition.
            manifest = json.loads((target / "figure-manifest.json").read_text())
            for side in ("baseline", "treatment"):
                for kind in figures.KINDS:
                    path = f"figures/{side}/{kind}.html"
                    self.assertIn(f'src="{path}?embed=1"', (target / "index.html").read_text())
                    self.assertIn(f'src="../{path}?embed=1"', (target / "components/prepare.html").read_text())
                    self.assertIn(f'href="{path}"', (target / "index.html").read_text())
                    self.assertEqual(manifest["figures"][f"{side}/{kind}"]["renderer"], "archify")
            (target / "figures/treatment/sequence.html").write_text("modified")
            with self.assertRaisesRegex(ValueError, "stale artifact provenance"):
                wiki.write_review(data, target, check=True)

    def test_geometry_uses_native_drawing_not_toolbar_icon(self):
        self.assertEqual(wiki.figure_geometry({"a.html": b'<svg viewBox="0 0 24 24"></svg><div class="diagram-container"><svg viewBox="0 0 800 1600"></svg></div>'}), {"a.html": (800, 1600)})
        with self.assertRaisesRegex(ValueError, "no valid outer SVG viewBox"):
            wiki.figure_geometry({"bad.html": b'<svg viewBox="0 0 24 24"></svg>'})
        with self.assertRaisesRegex(ValueError, "no valid outer SVG viewBox"):
            wiki.figure_geometry({"bad.html": b'<div class="diagram-container"></div><svg viewBox="0 0 24 24"></svg>'})

    def test_height_varies_with_each_verified_native_drawing(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = review_with_captures(tmp)
            target = Path(tmp) / "edition"
            with patch.object(figures, "finalize", side_effect=fake_finalize):
                wiki.write_review(data, target)
            for page in ("index.html", "components/prepare.html"):
                text = (target / page).read_text()
                self.assertIn("--diagram-width:1000;--diagram-height:600;--diagram-ratio:0.6", text)
                self.assertIn("--diagram-width:600;--diagram-height:1400;--diagram-ratio:2.333333333", text)
                self.assertNotIn("height:420px", text)

    def test_missing_manifest_or_failed_receipt_cannot_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = review_with_captures(tmp)
            target = Path(tmp) / "edition"
            with patch.object(figures, "finalize", side_effect=fake_finalize):
                wiki.write_review(data, target)
            manifest = target / "figure-manifest.json"
            original = manifest.read_bytes()
            manifest.unlink()
            with self.assertRaisesRegex(ValueError, "figure-manifest.json missing"):
                wiki.write_review(data, target, check=True)
            manifest.write_bytes(original)
            receipt = target / "figures/baseline/sequence.finalize-summary.json"
            summary = json.loads(receipt.read_text())
            summary["gates"]["browser-check"] = "skipped"
            receipt.write_bytes(figures.json_bytes(summary))
            with self.assertRaisesRegex(ValueError, "incomplete finalize gates"):
                wiki.write_review(data, target, check=True)

    def test_archify_failure_leaves_no_published_wiki(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = review_with_captures(tmp)
            target = Path(tmp) / "edition"
            with patch.object(figures, "finalize", side_effect=[fake_finalize(*figures.jobs(data)[0][1:]), ValueError("failed gate")]):
                with self.assertRaisesRegex(ValueError, "failed gate"):
                    wiki.write_review(data, target)
            self.assertFalse(target.exists())

    def test_matrix_children_get_independent_required_figures(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = review_with_captures(tmp)
            data["cases"] = [{"id": "smaller", "label": "Another workload", "baseline": deepcopy(data["baseline"])}]
            target = Path(tmp) / "edition"
            with patch.object(figures, "finalize", side_effect=fake_finalize) as run:
                wiki.write_review(data, target)
                self.assertEqual(run.call_count, 6)
            child = target / "cases/smaller"
            wiki.write_review(json.loads((child / "review.json").read_text()), child, check=True)
            (child / "figures/baseline/architecture.delivery.json").unlink()
            with self.assertRaisesRegex(ValueError, "artifact incomplete"):
                wiki.write_review(data, target, check=True)

    @unittest.skipUnless(os.environ.get("HERO_ARCHIFY_INTEGRATION") == "1", "requires real Archify and Chrome")
    def test_real_archify_finalize_on_two_source_revisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            def git(*args):
                return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()
            git("init", "-q")
            git("remote", "add", "origin", "https://example.com/catalog.git")
            (root / "app.py").write_text("from normalize import normalize\n\ndef run(rows):\n    return [normalize(row) for row in rows]\n")
            (root / "normalize.py").write_text("def normalize(row):\n    return row.strip()\n")
            git("add", ".")
            git("-c", "user.name=Test Fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "baseline")
            before = git("rev-parse", "HEAD")
            (root / "app.py").write_text("from normalize import normalize\n\ndef run(rows):\n    return normalize(rows)\n")
            (root / "normalize.py").write_text("def normalize(rows):\n    return [row.strip() for row in rows]\n")
            git("add", ".")
            git("-c", "user.name=Test Fixture", "-c", "user.email=fixture@example.com", "commit", "-qm", "after")
            after = git("rev-parse", "HEAD")
            data = review_with_captures(root, before, after)
            # Baseline iterates six example rows, producing a genuinely tall
            # native sequence rather than testing only a compact canvas.
            messages = []
            for i in range(6):
                y = 175 + i * 130
                messages.extend([
                    {"from": "app", "to": "normalize", "y": y, "label": f"normalize row {i+1}"},
                    {"from": "normalize", "to": "app", "y": y+65, "label": "normalized", "variant": "return"},
                ])
            data["baseline"]["archify"]["sequence"]["messages"] = messages
            baseline = deepcopy(data)
            baseline.pop("treatment")
            baseline.pop("comparison")
            baseline_output = Path(tmp) / "baseline"
            wiki.write_review(baseline, baseline_output)
            wiki.write_review(baseline, baseline_output, check=True)
            baseline_manifest = (baseline_output / "figure-manifest.json").read_bytes()
            output = Path(tmp) / "round-001"
            wiki.write_review(data, output)
            wiki.write_review(data, output, check=True)
            self.assertEqual(len(list(output.glob("figures/*/*.html"))), 4)
            self.assertEqual(len(list(baseline_output.glob("figures/*/*.html"))), 2)
            self.assertEqual((baseline_output / "figure-manifest.json").read_bytes(), baseline_manifest)
            manifest = json.loads((output / "figure-manifest.json").read_text())
            for kind in figures.KINDS:
                self.assertEqual(manifest["figures"][f"baseline/{kind}"]["source_revision"], before)
                self.assertEqual(manifest["figures"][f"treatment/{kind}"]["source_revision"], after)
            if os.environ.get("HERO_ARCHIFY_EMBED_BROWSER") == "1":
                test = Path(__file__).with_name("test_archify_embed.cjs")
                subprocess.run(["node", str(test), str(output)], check=True)


if __name__ == "__main__":
    unittest.main()
