"""Regression tests for score replay and matched comparisons."""
from copy import deepcopy
import json
from collections import Counter
import unittest

from analyze import DATA, check, published, read, summarize
from design import cases


class AnalysisTest(unittest.TestCase):
    def setUp(self):
        self.stimuli = list(cases())
        self.rows = read(DATA / "runs/local.jsonl")

    def test_input_score_and_metadata_integrity(self):
        check(self.rows, self.stimuli)
        check(self.rows[:7], self.stimuli, partial=True)
        for key, value in dict(id="other", model="other", seq=0, prompt_sha256="",
                               answer=None, error="timeout", score="invalid", extra="").items():
            with self.subTest(field=key), self.assertRaises(ValueError):
                bad = deepcopy(self.rows)
                bad[1][key] = value
                check(bad, self.stimuli)
        for bad in ([], self.rows[1:], self.rows[::-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                check(bad, self.stimuli)
        with self.assertRaises(ValueError):
            check(self.rows, self.stimuli, partial=True)

    def test_pair_metric_rejects_constant_action(self):
        constant = [dict(answer="D", score="correct" if c["expected"] == "D" else
                         "unsupported" if c["arm"] == "none" else
                         "wrong_guard" if c["arm"] == "single" else "wrong_sibling")
                    for c in self.stimuli]
        summary = summarize(constant, self.stimuli)
        for arm in ("inline", "command"):
            self.assertEqual(summary["arms"][arm]["hits"], 16)
            self.assertEqual(summary["arms"][arm]["both_in_pair"], [0, 16])
        self.assertEqual(summary["inline_vs_command"], {"both": 16, "neither": 16})

    def test_protocol_and_published_choices(self):
        protocol = json.loads((DATA / "protocol.json").read_text())
        self.assertEqual(self.stimuli, list(cases(protocol["seed"], protocol["blocks"])))
        self.assertEqual(len({c["prompt"] for c in self.stimuli}), 48)
        for block in (1, 2):
            self.assertEqual(Counter(c["arm"] for c in self.stimuli if c["block"] == block),
                             protocol["assignments_per_block"])
        for run in protocol["incomplete_attempts"]:
            rows = read(DATA / run["file"])
            self.assertEqual(len(rows), run["attempts"])
            self.assertEqual(Counter(r["error"] for r in rows if r["error"]), run["failure_codes"])
        for folder in ("runs", "partial"):
            for path in (DATA / folder).glob("*.jsonl"):
                for row in read(path):
                    self.assertIn(row["answer"], ("D", "T", "PASS", None))

    def test_archive(self):
        summary = published()
        self.assertEqual(set(summary["runs"]), {"local", "sol"})
        self.assertEqual(set(summary["partial"]), {"terra-01", "terra-02"})
        for arm, s in summary["runs"]["sol"]["arms"].items():
            expected = 16 if arm == "single" else 32
            self.assertEqual((s["hits"], s["n"]), (expected, expected))
            self.assertEqual(s["outcomes"]["appropriate_pass"], 32 if arm == "none" else 0)
        local = summary["runs"]["local"]
        self.assertEqual(local["inline_vs_command"], dict(both=16, inline_only=14, neither=2))
        for arm, n, hits, pairs in [("inline", 32, 30, 14), ("command", 32, 16, 2),
                                    ("none", 32, 0, 0), ("single", 16, 16, 0)]:
            s = local["arms"][arm]
            self.assertEqual((s["hits"], s["n"]), (hits, n))
            self.assertEqual(s["both_in_pair"], [pairs, 0 if arm == "single" else 16])
            self.assertEqual(s["repeat_agreement"], [n // 2, n // 2])
        for name, count in (("terra-01", 4), ("terra-02", 1)):
            stats = summary["partial"][name]["arms"].values()
            self.assertEqual(sum(s["outcomes"]["transport_error"] for s in stats), count)
