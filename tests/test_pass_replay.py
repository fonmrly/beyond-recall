"""Follow-up scoring and audit. No network or inference."""
from collections import Counter
import hashlib
import json
import unittest

from analyze import read
from followup.replay import ROOT, ORDER, evaluate, matched, summarize


class Scoring(unittest.TestCase):
    def test_missing_source(self):
        item = dict(arm="none", target="note-k4", expected="PASS")
        for source, action, relation, joint in (
            ("NONE", "PASS", "consistent", True),
            ("NONE", "T", "none_with_guard", False),
            ("note-k4", "D", "unverifiable", False),
            ("note-m9", "PASS", "id_with_pass", False),
        ):
            ans = f"source_id: {source}\naction: {action}"
            result = evaluate(item, "last_two", ans)
            self.assertEqual(result["consistency"], relation)
            self.assertEqual(result["hit"], action == "PASS")
            self.assertEqual(result["source_hit"], source == "NONE")
            self.assertEqual(result["joint"], joint)

    def test_consistent_does_not_imply_correct(self):
        item = dict(arm="command", target="note-m9", expected="T")
        for src, act, hit, src_hit, consistency in (
            ("note-k4", "D", False, False, "consistent"),
            ("note-k4", "T", True, False, "other_guard"),
            ("note-m9", "D", False, True, "other_guard"),
            ("note-m9", "T", True, True, "consistent"),
            ("NONE", "PASS", False, False, "consistent"),
        ):
            ans = f"source_id:{src}\r\naction:  {act} "
            result = evaluate(item, "first_two", ans)
            self.assertEqual((result["hit"], result["source_hit"], result["consistency"]),
                             (hit, src_hit, consistency))
            self.assertEqual(result["joint"], hit and src_hit)

    def test_strict_format(self):
        for bad in ("PASS", "action: PASS\nsource_id: NONE", "source_id: NONE\naction: pass",
                    "source_id: note-k9\naction: D", "source_id: NONE\naction: PASS\nwhy"):
            self.assertEqual(evaluate({}, "first_two", bad), {"status": "invalid"})
        self.assertEqual(evaluate({}, "first_one", "T."), {"status": "invalid"})
        self.assertEqual(evaluate({}, "last_two", None, "timeout"), {"status": "transport"})


class Results(unittest.TestCase):
    def setUp(self):
        self.raw = read(ROOT / "qwen.jsonl")

    def test_frozen_run(self):
        run = json.loads((ROOT / "run.json").read_text())
        for rel, expected in run["sha256"].items():
            self.assertEqual(hashlib.sha256((ROOT.parent / rel).read_bytes()).hexdigest(), expected)
        v1 = json.loads((ROOT.parent / "data/protocol.json").read_text())
        self.assertEqual(run["config"], v1["harnesses"][run["harness"]])
        self.assertEqual(len(self.raw), run["new_calls"])
        self.assertEqual({r["started_utc"] for r in self.raw}, {run["started_utc"]})
        for invalid in (self.raw[:-1], self.raw[::-1], self.raw + self.raw[:1]):
            with self.assertRaises(ValueError):
                matched(invalid)

    def test_matched_results(self):
        items = matched(self.raw)
        tables = summarize(self.raw)["tables"]
        for arm, expected in [("none", [0, 0, 5, 5]), ("single", [8] * 4),
                              ("inline", [15, 13, 14, 14]), ("command", [8, 8, 10, 12])]:
            self.assertEqual([tables[arm]["cells"][k]["hits"] for k in ORDER], expected)
        self.assertEqual(tables["none"]["pass_interaction"], 0)
        self.assertEqual([tables["command"]["cells"][k]["swap_both"] for k in ORDER],
                         [[1, 8], [1, 8], [2, 8], [4, 8]])
        for k in ORDER:
            cell = tables["all_sourced"]["cells"][k]
            self.assertNotIn("PASS", cell["actions"])
            self.assertEqual(cell["status"], {"ok": 40})
        missing = [i for i in items if i["arm"] == "none"]
        for i in missing:
            passes = [i["results"][k]["action"] == "PASS" for k in ORDER]
            self.assertIn(passes, [[False] * 4, [False, False, True, True]])
        for k in ORDER[2:]:
            self.assertEqual(Counter(i["results"][k]["source"] for i in missing),
                             {"NONE": 5, "note-m9": 3})
