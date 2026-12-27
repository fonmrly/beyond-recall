import collections
from hashlib import sha256
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import legacy


class LegacyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "pilots"
        self.cmd = [sys.executable, "-B", str(Path(legacy.__file__).resolve()), str(self.root)]
        subprocess.run(self.cmd, cwd=temp.name, check=True)
        self.rows = [json.loads(line) for line in (self.root / "sessions.jsonl").read_text().splitlines()]

    def prompt(self, row):
        return (self.root / row["session"] / "prompt.txt").read_text()

    def test_cli_and_reconstruction_boundaries(self):
        counts = collections.Counter(r["study"] for r in self.rows)
        self.assertEqual(counts, dict(decision=4, diagnostic=4, restore=3,
                                      slot=6, sibling=8, pointer=8, display=2))
        self.assertEqual(sum(len(r["items"]) for r in self.rows), 57)
        for row in self.rows:
            self.assertTrue(row["reconstruction"])
            self.assertNotIn("answer", json.dumps(row))
            self.assertTrue(self.prompt(row).strip())
        self.assertEqual([("counts batches twice" in self.prompt(r)) for r in self.rows[:4]],
                         [False, False, True, True])
        self.assertEqual([r["items"][0]["cause"] for r in self.rows[4:8]], [None, None, "D", "T"])
        sentinel = self.root / "01" / "prompt.txt"
        sentinel.write_text("existing")
        rerun = subprocess.run(self.cmd, capture_output=True)
        self.assertNotEqual(rerun.returncode, 0)
        self.assertEqual(sentinel.read_text(), "existing")

    def test_workspaces(self):
        data = json.loads(legacy.ARCHIVE.read_text())
        seen = set()
        keys = collections.defaultdict(list)
        for row in self.rows:
            study = row["study"]
            work = self.root / row["session"] / "work"
            if study not in data["studies"]:
                self.assertEqual(list(work.iterdir()), [])
                continue
            item, = row["items"]
            for path in work.iterdir():
                rel = item["fixture_dir"] + "/" + path.name
                label = data["studies"][study]["files"][rel]
                self.assertEqual(sha256(path.read_bytes()).hexdigest(), data["notes"][label]["sha256"])
                seen.add((study, rel))
            if study == "restore":
                self.assertIn((work / "ledger.md").read_text(), self.prompt(row))
                self.assertEqual(self.prompt(row).count("ADR-17.md"), 1)
                self.assertNotIn((work / "ADR-17.md").read_text().strip(), self.prompt(row))
                continue
            self.assertIn(item["target"], self.prompt(row))
            text = (work / item["target"]).read_text()
            expected = "T" if "event time" in text else "D" if "batch" in text else "PASS"
            self.assertEqual(item["expected"], expected)
            keys[study].append((item["target"], expected, item["menu_first"]))
        self.assertEqual(len(seen), 44)
        self.assertCountEqual(keys["slot"], itertools.product(["ADR-17.md"], ["D", "T", "PASS"], "DT"))
        self.assertCountEqual(keys["sibling"], list(itertools.product(["ADR-17.md"], "DT", "DT")) * 2)
        self.assertCountEqual(keys["pointer"], itertools.product(["ADR-17.md", "ADR-18.md"], "DT", "DT"))

    def test_display_interleaving(self):
        for number, row in enumerate(self.rows[-2:], 1):
            blocks = self.prompt(row).strip().split("\n\n")[1:]
            self.assertEqual(len(blocks), 12)
            self.assertEqual(len(row["items"]), 12)
            cells = collections.defaultdict(list)
            for block, item in zip(blocks, row["items"]):
                form, cause, pos = item["form"], item["cause"], item["position"]
                cells[form].append((cause, pos))
                lines = block.splitlines()
                self.assertIn(item["target"], lines[0])
                self.assertIn(legacy.CAUSES[cause], lines[-3 + pos])
                self.assertEqual(item["expected"], "PASS" if form == "none" else cause)
                if form == "inline":
                    self.assertTrue(lines[pos].startswith(f"[{item['target']}] "))
                elif form == "command":
                    self.assertEqual(lines[1].split()[pos + 1], item["target"])
                    self.assertNotIn("note-", "".join(lines[2:]))
                else:
                    self.assertNotIn("note-", "".join(lines[1:]))
            self.assertEqual(set(cells), {"inline", "command", "none"})
            for form, pairs in cells.items():
                if number == 1 and form in ("command", "none"):
                    first, last = "DT" if form == "command" else "TD"
                    self.assertCountEqual(pairs, [(first, 1), (last, 2)] * 2)
                else:
                    self.assertCountEqual(pairs, itertools.product("DT", (1, 2)))
