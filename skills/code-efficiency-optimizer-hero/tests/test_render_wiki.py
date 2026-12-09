"""Tests against independent synthetic review data, not a particular application."""
import json
from copy import deepcopy
import sys
import tempfile
import unittest
from unittest.mock import patch
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import render_wiki as wiki  # noqa: E402 - the standalone renderer is not an installed package


def fixture(name="baseline"):
    return json.loads((ROOT / "examples" / f"catalog-{name}.json").read_text(encoding="utf-8"))


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.extend(value for key, value in attrs if key == "href")
        self.ids.update(value for key, value in attrs if key == "id")


class AccountingTests(unittest.TestCase):
    def test_weight_by_completed_work_not_number_of_trials(self):
        data = fixture()["baseline"]
        data["runs"] = [
            {"wall_ms": 20, "units": 1, "stages_ms": {"admit": 2}},
            {"wall_ms": 40, "units": 4, "stages_ms": {"admit": 10}},
        ]
        result = wiki.pool(data)
        self.assertEqual(result["wall"], 12)
        self.assertAlmostEqual(result["rate"], 5000 / 60)
        self.assertAlmostEqual(result["stage"]["admit"], 2.4)
        self.assertEqual(result["units"], 5)
        self.assertEqual(result["range"], (10, 20))

    def test_nested_and_overlapping_costs_are_not_additive(self):
        data = fixture()["baseline"]
        result = wiki.pool(data)
        self.assertAlmostEqual(result["wall"], 12.12)
        self.assertAlmostEqual(result["exclusive"], 12.04)
        self.assertAlmostEqual(result["residual"], 0.08)
        self.assertAlmostEqual(result["stage"]["parse"], 3)
        self.assertAlmostEqual(result["stage"]["writer-work"], 2.7)

    def test_uncaptured_stage_is_not_zero(self):
        review = fixture()
        del review["baseline"]["runs"][1]["stages_ms"]["prepare"]
        result = wiki.pool(review["baseline"])
        self.assertNotIn("prepare", result["stage"])
        page = wiki.build(review)["components/prepare.html"]
        self.assertIn('class="stage-cell">—<small>Timing unavailable', page)
        self.assertGreater(result["residual"], 4)

    def test_arithmetic_roundoff_does_not_create_residual_work(self):
        data = fixture()
        data["baseline"]["runs"] = [
            {"wall_ms": 0.3, "units": 1, "stages_ms": {"admit": .1, "prepare": .2}}
        ]
        wiki.validate(data)
        self.assertEqual(wiki.pool(data["baseline"])["residual"], 0)

    def test_disjoint_overcount_rejected(self):
        review = fixture()
        review["baseline"]["runs"][0]["stages_ms"]["admit"] += 1
        with self.assertRaisesRegex(ValueError, "exceed elapsed wall"):
            wiki.build(review)

    def test_nested_exclusive_rejected(self):
        review = fixture()
        next(b for b in review["baseline"]["blocks"] if b["id"] == "parse")["kind"] = "exclusive"
        with self.assertRaisesRegex(ValueError, "nested work"):
            wiki.build(review)

    def test_no_percentage_for_zero_or_negative_reference(self):
        self.assertEqual(wiki.difference(0, 1), ("+1.00", "—"))
        self.assertEqual(wiki.difference(-2, -1), ("+1.00", "—"))
        self.assertEqual(wiki.difference(4, 2), ("-2.00", "-50.00%"))


class ComparisonTests(unittest.TestCase):
    def test_matched_comparison_values_and_components(self):
        data = fixture("comparison")
        files = wiki.build(data)
        self.assertIn("Side-by-side benchmark", files["index.html"])
        self.assertIn("Illustrative — fictional timings", files["index.html"])
        self.assertIn("12.120 ms", files["index.html"])
        self.assertIn("5.060 ms", files["index.html"])
        self.assertIn("-58.25%", files["index.html"])
        self.assertIn("O(C + N)", files["components/prepare.html"])
        self.assertIn("O(N × C)", files["components/prepare.html"])
        self.assertIn("Open the preserved baseline edition", files["index.html"])

    def test_historical_comparison_does_not_calculate_speedup_or_deltas(self):
        data = fixture("comparison")
        data["comparison"]["status"] = "historical"
        data["treatment"]["environment"] = "Different host"
        files = wiki.build(data)
        self.assertIn("Comparable deltas and speedup are withheld", files["index.html"])
        self.assertNotIn("pooled throughput ratio:", files["index.html"])
        self.assertNotIn("-58.25%", files["index.html"])
        self.assertNotIn("-3.220", files["components/prepare.html"])

    def test_matched_different_scope_is_rejected(self):
        data = fixture("comparison")
        data["treatment"]["timer_boundary"] = "Only inner loop"
        with self.assertRaisesRegex(ValueError, "matched captures differ"):
            wiki.build(data)

    def test_changed_timing_class_is_not_comparable(self):
        data = fixture("comparison")
        before = next(b for b in data["baseline"]["blocks"] if b["id"] == "writer-work")
        after = next(b for b in data["treatment"]["blocks"] if b["id"] == "writer-work")
        after["kind"] = "nested"
        after["parent"] = "complete"
        self.assertFalse(wiki.block_comparable(data, before, after))
        self.assertIn("Change per completed unit: — (—).", wiki.build(data)["components/writer-work.html"])

    def test_missing_after_block_is_unavailable(self):
        data = fixture("comparison")
        after = data["treatment"]
        after["blocks"] = [b for b in after["blocks"] if b["id"] != "writer-work"]
        for run in after["runs"]:
            del run["stages_ms"]["writer-work"]
        files = wiki.build(data)
        self.assertIn("absence is not a zero-cost measurement", files["components/writer-work.html"])
        self.assertIn("Change per completed unit: — (—).", files["components/writer-work.html"])

    def test_accounting_deltas_require_same_measured_partition(self):
        data = fixture("comparison")
        del data["treatment"]["runs"][0]["stages_ms"]["prepare"]
        summaries = [wiki.pool(data["baseline"]), wiki.pool(data["treatment"])]
        html = wiki.summary_comparison(data, summaries)
        row = html.split("Known disjoint wall per unit</td>")[1].split("</tr>")[0]
        self.assertTrue(row.endswith("<td>—</td><td>—</td>"))
        self.assertIn("-58.25%", html)  # Overall wall is still comparable.

    def test_static_review_has_no_fabricated_measurement(self):
        data = fixture()
        base = data["baseline"]
        base.update(evidence_kind="static", runs=[], metrics=[])
        # Exercise the numerical/presentation unit without publishing a real edition.
        summaries = [wiki.pool(base)]
        files = {"index.html": wiki.overview(data, summaries),
                 "components/prepare.html": wiki.component(data, summaries, "prepare")}
        self.assertIn("Static only — no measured timings", files["index.html"])
        self.assertIn("No measured performance available.", files["index.html"])
        self.assertIn("No normal timed runs supplied.", files["index.html"])
        self.assertIn('class="stage-cell">—<small>Timing unavailable', files["components/prepare.html"])


class CaseMatrixTests(unittest.TestCase):
    def test_timing_categories_and_subtotal_have_distinct_semantics(self):
        data = fixture()
        capture = data["baseline"]
        result = wiki.pool(capture)
        blocks = wiki.blocks_by_id(capture)
        inline = wiki.stage_cell(data, capture, result, blocks["prepare"])
        nested = wiki.stage_cell(data, capture, result, blocks["parse"])
        wait = wiki.stage_cell(data, capture, result, blocks["complete"])
        parallel = wiki.stage_cell(data, capture, result, blocks["writer-work"])
        subtotal = wiki.elapsed_cell(data, result, "exclusive")
        self.assertIn('class="stage-bar"', inline)
        self.assertIn('class="stage-bar"', nested)
        self.assertIn("nested / inclusive · non-additive · inside", nested)
        self.assertNotIn("stage-bar-subtotal", nested)
        self.assertIn("stage-bar-wait", wait)
        self.assertIn("stage-bar-parallel", parallel)
        self.assertIn("stage-bar-subtotal", subtotal)
        self.assertIn("non-additive", subtotal)
        self.assertNotIn("stage-bar", wiki.elapsed_cell(data, result, "wall"))
        self.assertNotIn("stage-bar", wiki.elapsed_cell(data, result, "residual"))
        self.assertAlmostEqual(result["exclusive"] + result["residual"], result["wall"])

    def test_overview_and_component_share_timing_cell_and_theme(self):
        data = fixture("matrix-comparison")
        files = wiki.build(data)
        capture = data["baseline"]
        value = wiki.stage_cell(data, capture, wiki.pool(capture), wiki.blocks_by_id(capture)["prepare"])
        self.assertIn(value, files["index.html"])
        self.assertIn(value, files["components/prepare.html"])
        for name, page in files.items():
            if name.endswith(".html"):
                self.assertIn(f"<style>{wiki.CSS}</style>", page)
                self.assertIn('id="theme-toggle"', page)
                self.assertIn("Functional timing legend", page)
        self.assertIn('class="series-bar series-before"', files["index.html"])
        self.assertIn('class="series-bar series-after"', files["components/prepare.html"])

    def test_default_microseconds_total_share_and_per_unit(self):
        data = fixture()
        del data["display_unit"]
        capture = data["baseline"]
        block = wiki.blocks_by_id(capture)["prepare"]
        cell = wiki.stage_cell(data, capture, wiki.pool(capture), block)
        self.assertIn("10,050 µs", cell)  # Mean of the two timed-run stage totals.
        self.assertIn("33.2%", cell)     # Pooled stage / pooled case elapsed.
        self.assertIn("4,020.0 µs/batch", cell)
        self.assertIn("Cost (µs/unit)", wiki.build(data)["index.html"])

    def test_each_case_uses_its_own_wall_denominator(self):
        data = fixture()
        original = data["baseline"]
        other = deepcopy(original)
        for run in other["runs"]:
            run["wall_ms"] *= 2
        block = wiki.blocks_by_id(original)["prepare"]
        self.assertIn("33.2%", wiki.stage_cell(data, original, wiki.pool(original), block))
        self.assertIn("16.6%", wiki.stage_cell(data, other, wiki.pool(other), block))

    def test_case_groups_link_distinct_implementations_of_same_responsibility(self):
        files = wiki.build(fixture("matrix-comparison"))
        page = files["index.html"]
        inline = page.split("<summary>Inline output</summary>")[1].split("</details>")[0]
        self.assertEqual(inline.count("<td>Prepare row descriptors</td>"), 1)
        self.assertIn('href="components/prepare.html"', inline)
        self.assertIn('href="cases/large-inline/components/compile-descriptor.html"', inline)
        self.assertIn("Small batch · Before", inline)
        self.assertIn("Large batch · After", inline)
        self.assertIn("vs before:", inline)
        self.assertIn('<details class="panel case-panel"><summary>Buffered output', page)
        self.assertIn("125.0%", page)
        self.assertIn('class="stage-bar stage-bar-parallel"', page)
        self.assertIn("Explicit blocking", page)
        self.assertIn('class="stage-bar stage-bar-wait"', page)
        self.assertIn("Total elapsed wall", inline)
        self.assertIn("cases/large-buffered/index.html", files)

    def test_extra_case_matched_scope_is_validated(self):
        data = fixture("matrix-comparison")
        data["cases"][0]["treatment"]["timer_boundary"] = "Different scope"
        with self.assertRaisesRegex(ValueError, "matched captures differ"):
            wiki.build(data)

    def test_matrix_case_ids_cannot_collide(self):
        data = fixture("matrix-comparison")
        data["cases"][0]["id"] = data["primary_case"]["id"]
        with self.assertRaisesRegex(ValueError, "case ids"):
            wiki.build(data)


class ArtifactTests(unittest.TestCase):
    def test_benchmark_command_is_provenance_data_not_execution_input(self):
        review = fixture()
        review["baseline"]["command"] = "untrusted-command-from-capture"
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "edition"
            with patch.object(subprocess, "run", side_effect=AssertionError("must not run benchmark command")):
                wiki.write_review(review, target)
                wiki.write_review(review, target, check=True)
            self.assertIn("untrusted-command-from-capture", (target / "index.html").read_text())

    def test_real_review_requires_archify_before_writing(self):
        data = fixture()
        data["baseline"]["evidence_kind"] = "measured"
        data.pop("figure_policy", None)
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "edition"
            with self.assertRaisesRegex(ValueError, "Archify"):
                wiki.write_review(data, target)
            self.assertFalse(target.exists())

    def test_baseline_is_preserved_and_component_staleness_detected(self):
        baseline, comparison = fixture(), fixture("comparison")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "edition"
            wiki.write_review(baseline, target)
            before = (target / "index.html").read_bytes()
            with self.assertRaisesRegex(ValueError, "different edition"):
                wiki.write_review(comparison, target)
            self.assertEqual((target / "index.html").read_bytes(), before)
            # The frozen evidence model alone must be sufficient to rebuild.
            saved = json.loads((target / "review.json").read_text(encoding="utf-8"))
            wiki.write_review(saved, target, check=True)
            (target / "components/prepare.html").write_text("stale", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "components/prepare.html"):
                wiki.write_review(saved, target, check=True)
            wiki.write_review(saved, target)
            wiki.write_review(saved, target, check=True)

    def test_generated_internal_links_resolve_in_both_editions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki.write_review(fixture(), root / "baseline")
            wiki.write_review(fixture("comparison"), root / "round-001")
            pages = list(root.rglob("*.html"))
            self.assertGreater(len(pages), 10)
            parsed = {}
            for page in pages:
                parser = Links()
                parser.feed(page.read_text(encoding="utf-8"))
                parsed[page.resolve()] = parser
            for page, parser in parsed.items():
                for href in parser.hrefs:
                    parts = urlsplit(href)
                    if not parts.scheme and parts.path:
                        target = (page.parent / parts.path).resolve()
                        self.assertTrue(target.exists(), f"{page}: {href}")
                        if parts.fragment and target in parsed:
                            self.assertIn(parts.fragment, parsed[target].ids, f"{page}: {href}")

    def test_matrix_artifacts_and_each_child_can_be_regenerated(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki.write_review(fixture("matrix-baseline"), root / "baseline")
            target = root / "round-001"
            wiki.write_review(fixture("matrix-comparison"), target)
            children = list((target / "cases").glob("*/review.json"))
            self.assertEqual(len(children), 3)
            wiki.write_review(fixture("matrix-comparison"), target, check=True)
            for child in children:
                saved = json.loads(child.read_text(encoding="utf-8"))
                wiki.write_review(saved, child.parent, check=True)
            for page in root.rglob("*.html"):
                parser = Links()
                parser.feed(page.read_text(encoding="utf-8"))
                for href in parser.hrefs:
                    parts = urlsplit(href)
                    if not parts.scheme and parts.path:
                        self.assertTrue((page.parent / parts.path).exists(), f"{page}: {href}")

    def test_source_snippets_are_text_and_active_links_are_not_rendered(self):
        data = fixture()
        block = data["baseline"]["blocks"][0]
        block["sources"][0]["snippet"] = "<script>alert(1)</script>"
        block["sources"][0]["href"] = "javascript:alert(1)"
        page = wiki.build(data)["components/admit.html"]
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", page)
        self.assertNotIn("<script>", page)
        self.assertNotIn('href="javascript:', page)

    def test_relative_source_links_are_adjusted_for_component_page(self):
        data = fixture()
        data["baseline"]["blocks"][0]["sources"][0]["href"] = "../../src/example.py#L1"
        page = wiki.build(data)["components/admit.html"]
        self.assertIn('href="../../../src/example.py#L1"', page)

    def test_display_units_are_converted_not_reinterpreted(self):
        data = fixture()
        data["display_unit"] = "us"
        page = wiki.build(data)["index.html"]
        self.assertIn("12,120.00 µs", page)
        self.assertIn("Cost (µs/unit)", page)


if __name__ == "__main__":
    unittest.main()
