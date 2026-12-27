"""Offline checks for the PASS-position follow-up. Never call a model."""
from collections import Counter, defaultdict
from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
from itertools import permutations, product
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from followup import experiment as exp


def read_rows(path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


class MatchedDesign(unittest.TestCase):
    def test_exact_v1_stimuli_and_answers(self):
        archive = read_rows(exp.DATA / "cases.jsonl")
        answers = read_rows(exp.DATA / "runs/local.jsonl")
        originals = list(exp.originals())
        self.assertEqual(Counter(o["arm"] for o in originals),
                         dict(inline=16, command=16, none=8, single=8))
        self.assertEqual(len(set(o["key"] for o in originals)), 48)
        self.assertCountEqual([n for o in originals for n in o["v1_seq"]], range(1, 113))
        for o in originals:
            self.assertEqual(o["key"], sha256(o["prompt"].encode()).hexdigest())
            self.assertEqual(len(o["v1_seq"]), 4 if o["arm"] == "none" else 2)
            for n in o["v1_seq"]:
                case, run = archive[n - 1], answers[n - 1]
                self.assertEqual(case["id"], run["id"])
                self.assertEqual(run["answer"], o["baseline"])
                self.assertIsNone(run["error"])
                for k in ("arm", "target", "menu_first", "expected", "prompt"):
                    self.assertEqual(o[k], case[k])

    def test_collapsing_requires_identical_raw_answers(self):
        archive = read_rows(exp.DATA / "cases.jsonl")
        answers = read_rows(exp.DATA / "runs/local.jsonl")
        answers[0]["answer"] += " "  # Same valid v1 score but different raw text.
        with patch.object(exp, "read", side_effect=[archive, answers]):
            with self.assertRaisesRegex(ValueError, "cannot collapse"):
                list(exp.originals())

    def test_only_pass_line_and_reply_instruction_change(self):
        for item in exp.originals():
            original = item["prompt"]
            self.assertEqual(exp.render(original, "last_one"), original)
            head, a, b, abstain, instruction = original.rsplit("\n", 4)
            self.assertTrue(abstain.startswith("PASS = "))
            prefix = "Use only the text above. Do not use tools. "
            self.assertEqual(instruction, prefix + "Reply with just the choice code.")
            for position, output in product(("first", "last"), ("one", "two")):
                rendered = exp.render(original, position + "_" + output)
                menu = [abstain, a, b] if position == "first" else [a, b, abstain]
                ending = instruction if output == "one" else prefix + exp.TWO
                self.assertEqual(rendered, "\n".join([head, *menu, ending]))
        self.assertLess(exp.TWO.index("source_id:"), exp.TWO.index("NONE"))
        self.assertLess(exp.TWO.index("NONE"), exp.TWO.index("action:"))
        self.assertNotIn("PASS", exp.TWO)

    def test_balanced_seeded_waves(self):
        items = {o["key"]: o for o in exp.originals()}
        treatments = ("first_one", "first_two", "last_two")
        trials = list(exp.schedule())
        self.assertEqual(trials, list(exp.schedule()))
        with patch.object(exp, "SEED", "alternative"):
            alternative = list(exp.schedule())
        self.assertNotEqual(trials, alternative)
        self.assertCountEqual([t["prompt"] for t in trials], [t["prompt"] for t in alternative])
        self.assertEqual(len(set(t["prompt"] for t in trials)), 144)
        self.assertEqual([t["seq"] for t in trials], list(range(1, 145)))
        self.assertEqual([t["wave"] for t in trials], [1] * 48 + [2] * 48 + [3] * 48)
        for i in range(0, 144, 48):
            self.assertCountEqual([t["key"] for t in trials[i:i + 48]], items.keys())
        for i in range(0, 144, 3):
            self.assertCountEqual([t["condition"] for t in trials[i:i + 3]], treatments)
        orders = defaultdict(list)
        previous = None
        for t in trials:
            self.assertNotEqual(t["condition"], previous)
            previous = t["condition"]
            orders[t["key"]].append(previous)
            self.assertEqual(t["prompt"], exp.render(items[t["key"]]["prompt"], previous))
            self.assertEqual(t["prompt_sha256"], sha256(t["prompt"].encode()).hexdigest())
        self.assertEqual(Counter(map(tuple, orders.values())), dict.fromkeys(permutations(treatments), 8))


def mock_reply(text, finish="stop"):
    message = dict(content=text, reasoning_content="OMIT")
    return {"choices": [dict(finish_reason=finish, message=message)],
            "usage": dict(prompt_tokens=50, completion_tokens=9, details="OMIT"), "id": "OMIT"}


class OfflineCollector(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name) / "observations.jsonl"

    def test_single_message_and_exact_final_text(self):
        trials = list(exp.schedule())
        raw = [" D\n" if t["condition"].endswith("one") else "source_id: NONE\naction: PASS\n"
               for t in trials]
        raw[0] = "  Unparsable final answer.\n"  # Preserve for later scoring.
        post = Mock(side_effect=[mock_reply(text) for text in raw])
        with redirect_stdout(StringIO()):
            exp.collect(self.dest, "mock-model", "mock-endpoint", post=post)
        rows = read_rows(self.dest)
        self.assertEqual((post.call_count, len(rows)), (144, 144))
        self.assertNotIn("OMIT", self.dest.read_text())
        for call, trial, row, answer in zip(post.call_args_list, trials, rows, raw):
            endpoint, body = call.args
            self.assertEqual(endpoint, "mock-endpoint")
            self.assertEqual(body, dict(model="mock-model", stream=False, temperature=0,
                                        max_tokens=128, chat_template_kwargs={"enable_thinking": False},
                                        messages=[dict(role="user", content=trial["prompt"])]))
            self.assertEqual({k: row[k] for k in trial}, trial)
            self.assertEqual((row["answer"], row["error"]), (answer, None))
            self.assertEqual((row["prompt_tokens"], row["completion_tokens"]), (50, 9))
        saved = self.dest.read_bytes()
        with self.assertRaises(FileExistsError):
            exp.collect(self.dest, "mock-model", "mock-endpoint", post=post)
        self.assertEqual(self.dest.read_bytes(), saved)
        self.assertEqual(post.call_count, 144)

    def test_failure_stops_without_reusing_answer_or_usage(self):
        post = Mock(side_effect=[mock_reply("T"), TimeoutError("OMIT")])
        with self.assertRaises(SystemExit):
            exp.collect(self.dest, "mock-model", "mock-endpoint", post=post)
        first, failed = read_rows(self.dest)
        self.assertEqual(post.call_count, 2)
        self.assertEqual(first["answer"], "T")
        self.assertEqual((failed["seq"], failed["error"]), (2, "timeout"))
        for key in ("answer", "prompt_tokens", "completion_tokens"):
            self.assertIsNone(failed.get(key))
        self.assertNotIn("OMIT", self.dest.read_text())

    def test_truncated_completion_is_not_a_choice(self):
        post = Mock(return_value=mock_reply("D", finish="length"))
        with self.assertRaises(SystemExit):
            exp.collect(self.dest, "mock-model", "mock-endpoint", post=post)
        row, = read_rows(self.dest)
        self.assertEqual((row["answer"], row["error"]), (None, "incomplete"))
        self.assertEqual(post.call_count, 1)
