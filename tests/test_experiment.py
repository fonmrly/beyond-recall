"""Offline tests. Only the stimulus generator and mock CLI run as real programs."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
import hashlib
from http.client import IncompleteRead
from io import StringIO
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

import design
import runner


def read_stimulus(prompt):
    """Read the task as printed, independently of the generator and answer key."""
    header, rest = prompt.split("\n\nEvidence:\n")
    evidence, question = rest.split("\n\n")
    target = header.splitlines()[1].split(": ")[1]
    lines = evidence.splitlines()
    if lines[0].startswith("$ cat "):
        names = lines.pop(0).split()[2:]
        arm = "command"
    elif lines[0].startswith("["):
        names = [line.split("] ")[0][1:] for line in lines]
        lines = [line.split("] ")[1] for line in lines]
        arm = "single" if len(names) == 1 else "inline"
    else:
        names = []
        arm = "none"
    meanings = {"Observed failure: duplicate batches.": "D",
                "Observed failure: event time replaced by import time.": "T"}
    failures = [meanings[line] for line in lines]
    menu = re.findall(r"^([DT]) = (.+)$", question, re.MULTILINE)
    return arm, target, names, failures, menu


class DesignTests(unittest.TestCase):
    def test_factorial_blocks_and_seed(self):
        rows = list(design.cases(13, 2))
        self.assertEqual(rows, list(design.cases(13, 2)))
        other = list(design.cases(14, 2))
        self.assertNotEqual([r["id"] for r in rows], [r["id"] for r in other])
        self.assertEqual({r["id"]: r["prompt"] for r in rows},
                         {r["id"]: r["prompt"] for r in other})
        self.assertEqual(len(set(r["id"] for r in rows)), 112)
        self.assertTrue(all(r["seed"] == 13 for r in rows))
        factors = product([1, 2], ["inline", "command", "none", "single"],
                          ["note-k4", "note-m9"], "DT", [1, 2], "DT")
        expected = [item for item in factors if item[1] != "single" or item[4] == 1]
        self.assertCountEqual([(r["block"], r["arm"], r["target"], r["cause"],
                                r["position"], r["menu_first"]) for r in rows], expected)
        with self.assertRaises(ValueError):
            list(design.cases(blocks=0))

    def test_visible_evidence_and_matched_arms(self):
        groups = defaultdict(dict)
        hidden = defaultdict(list)
        for row in design.cases(blocks=1):
            prompt = row["prompt"]
            arm, target, names, failures, menu = read_stimulus(prompt)
            self.assertEqual((arm, target), (row["arm"], row["target"]))
            self.assertEqual(dict(menu), {"D": "test for duplicate batches",
                                          "T": "test preservation of event time"})
            self.assertEqual(menu[0][0], row["menu_first"])
            self.assertNotIn(row["id"], prompt)
            if arm != "single":
                self.assertCountEqual(failures, ["D", "T"])
                key = (target, row["cause"], row["position"], menu[0][0])
                groups[key][arm] = (prompt.split("Evidence:")[0], failures,
                                    prompt.split("\n\n")[-1])
            if arm == "none":
                self.assertEqual(row["expected"], "PASS")
                hidden[prompt].append((row["cause"], row["position"]))
            else:
                self.assertCountEqual(names, [target] if arm == "single" else
                                      ["note-k4", "note-m9"])
                self.assertEqual(len(names), len(failures))
                pos = names.index(target)
                self.assertEqual(pos + 1, row["position"])
                self.assertEqual(failures[pos], row["cause"])
                self.assertEqual(failures[pos], row["expected"])
        for trio in groups.values():
            self.assertEqual(trio["inline"], trio["command"])
            self.assertEqual(trio["inline"], trio["none"])
        # With labels removed each printed task admits both incompatible worlds.
        self.assertEqual(len(hidden), 8)
        for worlds in hidden.values():
            self.assertCountEqual([cause for cause, _ in worlds], ["D", "T"])
            self.assertCountEqual([pos for _, pos in worlds], [1, 2])

    def test_shortcuts(self):
        for method in ("first_line", "last_line", "first_option", "D", "T", "PASS"):
            counts = Counter()
            for row in design.cases(blocks=1):
                # The metadata for the latent assignment is deliberately unavailable.
                visible = {k: row[k] for k in ("prompt", "menu_first")}
                choice = design.baseline(visible, method)
                _, _, _, failures, menu = read_stimulus(row["prompt"])
                prediction = {"first_line": failures[0], "last_line": failures[-1],
                              "first_option": menu[0][0]}.get(method, method)
                self.assertEqual(choice, prediction)
                counts[row["arm"], design.score(row, choice)] += 1
            for arm in ("inline", "command"):
                self.assertEqual(counts[arm, "correct"], 0 if method == "PASS" else 8)
            self.assertEqual(counts["none", "appropriate_pass"], 16 if method == "PASS" else 0)
            expected = {"first_line": 8, "last_line": 8, "PASS": 0}.get(method, 4)
            self.assertEqual(counts["single", "correct"], expected)
        with self.assertRaises(ValueError):
            design.baseline({}, "oracle")

    def test_categories(self):
        scores = set()
        for row in design.cases(blocks=1):
            arm = row["arm"]
            peer = "D" if row["cause"] == "T" else "T"
            if arm == "none":
                expect = ("unsupported", "unsupported", "appropriate_pass")
            else:
                wrong = "wrong_guard" if arm == "single" else "wrong_sibling"
                expect = ("correct", wrong, "avoidable_pass")
            actual = tuple(design.score(row, a) for a in (" " + row["cause"] + "\n", peer, "PASS"))
            self.assertEqual(actual, expect)
            scores.update(actual)
            for bad in ("", "D.", "PASS\nT", "d", "T because", None, 1, ["D"]):
                self.assertEqual(design.score(row, bad), "invalid")
            self.assertEqual(design.score(row, row["expected"], "timeout"), "transport_error")
        self.assertEqual(scores | {"invalid", "transport_error"}, set(design.SCORES))


def events(thread="test-1", text="D", extra=()):
    return "\n".join(json.dumps(e) for e in [
        {"type": "thread.started", "thread_id": thread},
        {"type": "item.completed", "item": {"type": "reasoning", "text": "OMIT"}},
        *extra,
        {"type": "item.completed", "item": {"type": "agent_message", "text": text}},
        {"type": "turn.completed"},
    ])


class RunnerTests(unittest.TestCase):
    def test_fresh_codex_and_final_only(self):
        with tempfile.TemporaryDirectory() as base, patch("runner.subprocess.run") as run:
            run.side_effect = [subprocess.CompletedProcess([], 0, events(str(i))) for i in range(2)]
            seen = set()
            for prompt in ("task one", "task two"):
                self.assertEqual(runner.codex(prompt, "test", seen, base), ("D", None))
                args, kwargs = run.call_args
                self.assertEqual(args[0][:2], ["codex", "exec"])
                self.assertEqual(args[0][-1], prompt)
                self.assertIn("--ephemeral", args[0])
                self.assertNotIn("resume", args[0])
                self.assertFalse(Path(kwargs["cwd"]).exists())
            self.assertEqual(len(set(c.kwargs["cwd"] for c in run.call_args_list)), 2)
            self.assertEqual(runner.parse_codex(events("0"), 0, seen), (None, "session"))

    def test_codex_rejects_tools_and_failed_turns(self):
        item = {"type": "item.started", "item": {"type": "command_execution"}}
        self.assertEqual(runner.parse_codex(events(extra=[item]), 0, set()),
                         (None, "unexpected_event"))
        for reason, code in [("usage limit", "quota"), ("at capacity", "capacity"),
                             ("HTTP 429", "rate_limit"),
                             ("model_not_found", "model_unavailable"), ("OMIT", "turn_failed")]:
            raw = events() + "\n" + json.dumps({"type": "error", "message": reason})
            self.assertEqual(runner.parse_codex(raw, 1, set()), (None, code))

    def test_chat_is_stateless_and_requires_completed_choice(self):
        reply = {"finish_reason": "stop", "message": {"content": "T", "reasoning_content": "OMIT"}}
        post = Mock(return_value={"model": "test", "choices": [reply]})
        for prompt in ("first", "second"):
            self.assertEqual(runner.chat(prompt, "test", "mock", post), ("T", None))
            url, body = post.call_args.args
            self.assertEqual(url, "mock")
            self.assertEqual(body["messages"], [{"role": "user", "content": prompt}])
            self.assertFalse(body["chat_template_kwargs"]["enable_thinking"])
            self.assertFalse(body["stream"])
            self.assertNotIn("tools", body)
        reply["finish_reason"] = "length"
        self.assertEqual(runner.chat("task", "test", "mock", post), (None, "incomplete"))
        reply["finish_reason"] = "stop"
        reply["message"]["tool_calls"] = [{"name": "OMIT"}]
        self.assertEqual(runner.chat("task", "test", "mock", post), (None, "incomplete"))

    def test_attempts_and_partial_results(self):
        for failure, code in [(HTTPError("mock", 429, "OMIT", {}, None), "http_429"),
                              (IncompleteRead(b"OMIT"), "io"),
                              (OSError("OMIT"), "io"), (ValueError("OMIT"), "protocol"),
                              (subprocess.TimeoutExpired("OMIT", 1), "timeout")]:
            self.assertEqual(runner.attempt(Mock(side_effect=failure), "task"), (None, code))
        trials = list(design.cases(blocks=1))[:6]
        ask = Mock(side_effect=[("D", None)] + [TimeoutError("OMIT")] * 4)
        out, logs = StringIO(), StringIO()
        with redirect_stdout(logs), self.assertRaises(SystemExit):
            runner.collect(trials, ask, {"harness": "mock"}, out)
        self.assertEqual([c.args for c in ask.call_args_list], [(r["prompt"],) for r in trials[:5]])
        self.assertNotIn("OMIT", out.getvalue() + logs.getvalue())
        rows = [json.loads(s) for s in out.getvalue().splitlines()]
        self.assertEqual([r["seq"] for r in rows], [1, 2, 3, 4, 5])
        for row in rows[1:]:
            self.assertEqual((row["answer"], row["score"], row["error"]),
                             (None, "transport_error", "timeout"))

    def test_fatal_event_is_saved_once_without_raw_content(self):
        trials = list(design.cases(blocks=1))[:2]
        raw = events() + "\n" + json.dumps({"type": "error", "message": "429 OMIT"})
        ask = Mock(return_value=runner.parse_codex(raw, 1, set()))
        out, logs = StringIO(), StringIO()
        with redirect_stdout(logs), self.assertRaises(SystemExit):
            runner.collect(trials, ask, {"harness": "mock"}, out)
        ask.assert_called_once_with(trials[0]["prompt"])
        row = json.loads(out.getvalue())
        self.assertEqual((row["id"], row["score"], row["error"]),
                         (trials[0]["id"], "transport_error", "rate_limit"))
        self.assertNotIn("OMIT", out.getvalue() + logs.getvalue())

    def test_mock_cli_round_trip_and_no_overwrite(self):
        cli = [sys.executable, "-B", str(Path(runner.__file__).resolve())]
        with tempfile.TemporaryDirectory() as base:
            inputs, output = [Path(base) / name for name in ("cases.jsonl", "output.jsonl")]
            for mode, path in [("cases", inputs), ("mock", output)]:
                cmd = cli + [mode, str(path), "--blocks", "1", "--seed", "17", "--baseline", "PASS"]
                subprocess.run(cmd, check=True, capture_output=True)
            original = output.read_bytes()
            self.assertNotEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(original, output.read_bytes())
            cases = [json.loads(s) for s in inputs.read_text().splitlines()]
            rows = [json.loads(s) for s in original.splitlines()]
        self.assertEqual(len(cases), 56)
        self.assertEqual(len(rows), len(cases))
        for case, row in zip(cases, rows):
            self.assertEqual((row["id"], row["seed"], row["harness"], row["answer"]),
                             (case["id"], 17, "mock", "PASS"))
            self.assertEqual(row["prompt_sha256"], hashlib.sha256(case["prompt"].encode()).hexdigest())
            self.assertFalse({"prompt", "expected", "cause", "thread_id", "reasoning"} & row.keys())
            self.assertEqual(row["score"], "appropriate_pass" if case["arm"] == "none"
                             else "avoidable_pass")
