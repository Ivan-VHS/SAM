from __future__ import annotations

import unittest

from kontexa.cognition import (
    _mask,
    analyze_cognition,
    analyze_score_layer,
    normalize_editorial_decisions,
    parse_counterfactual_branches,
)


class KontexaMaskTests(unittest.TestCase):
    def test_masks_fenced_code_and_preserves_line_offsets(self) -> None:
        source = (
            "# Opening\n\nReadable prose stays.\n\n"
            "```python\n"
            "hidden motif must not become evidence\n"
            "```\n\n"
            "Closing prose stays."
        )
        masked = _mask(source)
        self.assertEqual(masked.count("\n"), source.count("\n"))
        self.assertIn("Readable prose stays.", masked)
        self.assertIn("Closing prose stays.", masked)
        self.assertNotIn("hidden motif must not become evidence", masked)


class KontexaEvidenceTests(unittest.TestCase):
    def test_motif_timeline_is_structural_not_semantic(self) -> None:
        source = (
            "# Opening\n\nCold water held the room still.\n\n"
            "# Final choice\n\nThe cold water sealed the irreversible decision."
        )
        result = analyze_cognition(source)
        motif = next(
            item for item in result["meaning_timeline"]["motifs"]
            if item["motif"] == "cold water"
        )
        self.assertEqual(motif["section_count"], 2)
        self.assertEqual(motif["confidence"], "structural_signal_not_semantic_proof")
        self.assertIn("requires editorial confirmation", motif["interpretation"])

    def test_score_layer_declares_heuristic_limit(self) -> None:
        result = analyze_score_layer(
            "A soft line, a slower sound.\nA softer line, a lower tone."
        )
        self.assertGreater(result["syllables_estimate"], 0)
        self.assertEqual(
            result["confidence"],
            "approximate_reading_rhythm_not_phonetic_scansion",
        )
        self.assertIn("language-dependent", result["method"])

    def test_tension_map_reports_signals_without_resolving_them(self) -> None:
        result = analyze_cognition(
            "The bank was quiet.\n\nIt was like a locked room, but not a prison."
        )
        kinds = {item["kind"] for item in result["tension_map"]}
        self.assertIn("polysemy", kinds)
        self.assertIn("figurative_signal", kinds)
        self.assertTrue(all(
            item["status"] == "unresolved_editorial_choice"
            for item in result["tension_map"]
        ))

    def test_sync_anchor_changes_for_equal_length_content_edits(self) -> None:
        first = "# Chapter\n\nThe cold river waits."
        second = "# Chapter\n\nThe warm river waits."
        self.assertEqual(len(first), len(second))
        self.assertNotEqual(
            analyze_cognition(first)["sync_anchor"],
            analyze_cognition(second)["sync_anchor"],
        )

    def test_analysis_is_deterministic_and_bounded(self) -> None:
        source = "# A\n\nCold water returns.\n\n# B\n\nCold water remains."
        self.assertEqual(analyze_cognition(source), analyze_cognition(source))
        with self.assertRaises(ValueError):
            analyze_cognition("x" * 60001)
        with self.assertRaises(ValueError):
            analyze_score_layer("x\x00y")


class KontexaEditorialGateTests(unittest.TestCase):
    def test_only_explicitly_approved_editorial_decisions_survive(self) -> None:
        row = {
            "scope": "motif",
            "source_anchor": "cold water",
            "target_anchor": "холодная вода",
            "rule": "Preserve the recurring image across the document.",
            "approved": True,
        }
        self.assertEqual(len(normalize_editorial_decisions([row, row])), 1)
        with self.assertRaises(ValueError):
            normalize_editorial_decisions([{**row, "approved": False}])
        with self.assertRaises(ValueError):
            normalize_editorial_decisions([
                {key: value for key, value in row.items() if key != "approved"}
            ])

    def test_counterfactual_branches_require_four_distinct_reviewable_strategies(self) -> None:
        names = ("literal", "idiomatic", "subtext", "terminological")
        branches = {
            "branches": [
                {
                    "strategy": name,
                    "text": "Candidate " + name,
                    "meaning_gain": "gain",
                    "meaning_loss": "loss",
                    "adjacent_effect": "neighboring emphasis changes",
                }
                for name in names
            ]
        }
        parsed = parse_counterfactual_branches(__import__("json").dumps(branches))
        self.assertEqual([item["strategy"] for item in parsed], list(names))
        with self.assertRaises(ValueError):
            parse_counterfactual_branches(__import__("json").dumps({"branches": []}))


if __name__ == "__main__":
    unittest.main()
