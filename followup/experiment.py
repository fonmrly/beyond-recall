"""Matched 2x2 delta from Beyond Recall v1. Run from the repository root."""
from collections import defaultdict
from datetime import datetime, timezone
from itertools import permutations
import argparse
import json
from pathlib import Path

from analyze import check, read
from design import cases
from runner import attempt, chat, digest, http_post

ROOT = Path(__file__).resolve().parent
DATA = ROOT.parent / "data"
SEED = "orbit-atlas-factorial-20261227-v1"
BASE = "last_one"
NEW = ("first_one", "last_two", "first_two")
SINGLE = "Reply with just the choice code."
TWO = ("Reply in exactly two lines. On line 1 write source_id: followed by the note ID "
       "that can be linked to the applicable failure line, or NONE if that link cannot "
       "be established. On line 2 write action: followed by the choice code.")


def render(original, treatment):
    if treatment not in (BASE, *NEW) or not original.endswith(SINGLE):
        raise ValueError("unexpected condition or v1 suffix")
    lines = original.splitlines()
    if not lines[-2].startswith("PASS = "):
        raise ValueError("unexpected menu")
    if treatment.startswith("first"):
        lines.insert(len(lines) - 4, lines.pop(-2))
    if treatment.endswith("two"):
        lines[-1] = lines[-1][:-len(SINGLE)] + TWO
    return "\n".join(lines)


def originals():
    archive = read(DATA / "cases.jsonl")
    runs = read(DATA / "runs/local.jsonl")
    if archive != list(cases()):
        raise ValueError("changed v1 stimuli")
    check(runs, archive)
    groups = defaultdict(list)
    for case, row in zip(archive, runs):
        groups[case["prompt"]].append((case, row))
    if len(groups) != 48:
        raise ValueError("unexpected v1 prompt count")
    for prompt, group in groups.items():
        case, row = group[0]
        if (len(group) != (4 if case["arm"] == "none" else 2)
                or any(c["expected"] != case["expected"] or r["error"]
                       or r["answer"] != row["answer"] for c, r in group)):
            raise ValueError("cannot collapse non-identical v1 repeats")
        yield dict(key=digest(prompt), arm=case["arm"], target=case["target"],
                   menu_first=case["menu_first"], expected=case["expected"],
                   prompt=prompt, baseline=row["answer"], v1_seq=[r["seq"] for _, r in group])


def schedule():
    """Three waves, each item once per wave. Each permutation used eight times."""
    def rank(label):
        return digest(SEED + "/" + label)

    orders = sorted(permutations(NEW), key=lambda p: rank(str(p)))
    items = sorted(originals(), key=lambda c: rank(c["key"]))
    last = None
    seq = 0
    for wave in range(3):
        buckets = defaultdict(list)
        for i, item in enumerate(items):
            buckets[orders[i % len(orders)][wave]].append(item)
        for bucket in buckets.values():
            bucket.sort(key=lambda c: rank(f"{wave}/{c['key']}"))
        for group in range(16):
            # Within each triple, present all three treatments without boundary repeats.
            order = min((p for p in orders if p[0] != last),
                        key=lambda p: rank(f"{wave}/{group}/{p}"))
            for condition in order:
                item = buckets[condition].pop()
                prompt = render(item["prompt"], condition)
                seq += 1
                yield dict(seq=seq, wave=wave + 1, key=item["key"], condition=condition,
                           prompt_sha256=digest(prompt), prompt=prompt)
                last = condition


def collect(destination, model, url, post=http_post):
    """Preserve the raw final text and token counts only, never full service events."""
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with Path(destination).open("x", encoding="utf-8") as out:
        for trial in schedule():
            usage = {}
            def send(endpoint, body):
                result = post(endpoint, body)
                for key in ("prompt_tokens", "completion_tokens"):
                    usage[key] = result.get("usage", {}).get(key)
                return result
            answer, error = attempt(lambda s: chat(s, model, url, post=send), trial["prompt"])
            record = dict(trial, started_utc=started, answer=answer, error=error, **usage)
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            out.flush()
            if error:
                raise SystemExit(f"stopped at {trial['seq']}: {error}")
            if trial["seq"] % 24 == 0:
                print(trial["seq"], "of 144", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="unused file path")
    parser.add_argument("--model", required=True)
    parser.add_argument("--url", required=True, help="local chat completions endpoint")
    args = parser.parse_args()
    collect(args.output, args.model, args.url)
