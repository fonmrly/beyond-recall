#!/usr/bin/env python3
"""Replay scores from published final answers. No model calls."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path

from design import ARMS, BLOCKS, SCORES, SEED, baseline, cases, opposite, score
from runner import BASELINES, digest

DATA = Path(__file__).resolve().parent / "data"
SUCCESS = {"correct", "appropriate_pass"}
META = ("model", "harness", "effort", "started_utc")
FIELDS = set(META) | {"seq", "id", "seed", "prompt_sha256", "answer", "error", "score"}


def read(path):
    with Path(path).open(encoding="utf-8") as src:
        return [json.loads(line) for line in src]


def check(rows, stimuli, partial=False):
    """Accept exactly the randomized sequence (a proper prefix for interrupted jobs)."""
    if not rows or (len(rows) >= len(stimuli) if partial else len(rows) != len(stimuli)):
        raise ValueError("unexpected row count")
    for seq, (r, c) in enumerate(zip(rows, stimuli), 1):
        if (set(r) != FIELDS or r["seq"] != seq or r["id"] != c["id"] or r["seed"] != c["seed"]
                or any(not isinstance(r[k], str) or not r[k] or r[k] != rows[0][k] for k in META)
                or r["prompt_sha256"] != digest(c["prompt"])):
            raise ValueError(f"row {seq}: metadata, order or input mismatch")
        answer, error = r["answer"], r["error"]
        if not ((isinstance(answer, str) and error is None) or
                (answer is None and isinstance(error, str) and error)):
            raise ValueError(f"row {seq}: inconsistent result")
        if score(c, answer, error) != r["score"]:
            raise ValueError(f"row {seq}: score mismatch")


def arm_stats(records):
    counts = Counter(r["score"] for _, r in records)
    totals = Counter()
    wins = Counter()
    pairs = defaultdict(list)
    by_cell = defaultdict(list)
    for case, row in records:
        hit = row["score"] in SUCCESS
        for factor in ("block", "position", "target", "cause", "menu_first"):
            group = f"{factor}={case[factor]}"
            totals[group] += 1
            wins[group] += int(hit)
        key = case["target"], case["cause"], case["position"], case["menu_first"]
        by_cell[key].append(row)
        if case["arm"] != "single":
            # Fix target, first visible cause and menu. Swap the two source identities.
            first = case["cause"] if case["position"] == 1 else opposite(case["cause"])
            pairs[case["block"], case["target"], first, case["menu_first"]].append(hit)
    complete = [p for p in pairs.values() if len(p) == 2]
    repeats = [v for v in by_cell.values() if len(v) > 1 and all(
        r["score"] not in ("transport_error", "invalid") for r in v)]
    return dict(n=len(records), hits=sum(counts[k] for k in SUCCESS),
                outcomes={k: counts[k] for k in SCORES},
                choices=dict(Counter(r["answer"].strip() for _, r in records
                                     if r["score"] not in ("invalid", "transport_error"))),
                strata={k: [wins[k], totals[k]] for k in sorted(totals)},
                both_in_pair=[sum(all(p) for p in complete), len(complete)],
                repeat_agreement=[sum(len({r["answer"].strip() for r in v}) == 1
                                      for v in repeats), len(repeats)])


def summarize(rows, stimuli):
    grouped = defaultdict(list)
    matched = defaultdict(dict)
    for case, row in zip(stimuli, rows):
        grouped[case["arm"]].append((case, row))
        key = tuple(case[k] for k in ("block", "target", "cause", "position", "menu_first"))
        matched[key][case["arm"]] = row["score"] in SUCCESS
    contrast = Counter()
    for pair in matched.values():
        if "inline" in pair and "command" in pair:
            a, b = pair["inline"], pair["command"]
            contrast["both" if a and b else "inline_only" if a else "command_only" if b else "neither"] += 1
    return dict(arms={arm: arm_stats(grouped[arm]) for arm in ARMS},
                inline_vs_command=dict(contrast))


def shortcuts(stimuli):
    result = {}
    for name in BASELINES:
        rows = []
        for case in stimuli:
            answer = baseline(case, name)
            rows.append(dict(answer=answer, score=score(case, answer)))
        stats = summarize(rows, stimuli)
        result[name] = {arm: [s["hits"], s["n"]] for arm, s in stats["arms"].items()}
    return result


def published():
    stimuli = list(cases())
    if read(DATA / "cases.jsonl") != stimuli:
        raise ValueError("published inputs differ from generator")
    result = {"baselines": shortcuts(stimuli)}
    for folder in ("runs", "partial"):
        result[folder] = {}
        for path in sorted((DATA / folder).glob("*.jsonl")):
            rows = read(path)
            check(rows, stimuli, partial=folder == "partial")
            result[folder][path.stem] = summarize(rows, stimuli)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", nargs="?", type=Path, help="one new result file")
    p.add_argument("--seed", type=int, default=SEED)
    p.add_argument("--blocks", type=int, default=BLOCKS)
    p.add_argument("--partial", action="store_true", help="require an interrupted prefix")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    if args.path:
        stimuli = list(cases(args.seed, args.blocks))
        rows = read(args.path)
        check(rows, stimuli, args.partial)
        result = {"runs": {args.path.stem: summarize(rows, stimuli)}, "baselines": shortcuts(stimuli)}
    else:
        if args.seed != SEED or args.blocks != BLOCKS or args.partial:
            p.error("seed, blocks and partial require an input result path")
        result = published()
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
        return
    print("arm order:", *ARMS)
    for name, stats in result["baselines"].items():
        print(name, *(f"{n}/{d}" for n, d in stats.values()))
    for kind in ("runs", "partial"):
        for name, stats in result.get(kind, {}).items():
            print(f"\n{kind}/{name}")
            for arm, s in stats["arms"].items():
                counts = {k: v for k, v in s["outcomes"].items() if v}
                print(arm, f"{s['hits']}/{s['n']}", counts, "both in pair", s["both_in_pair"])
            print("matched:", stats["inline_vs_command"])


if __name__ == "__main__":
    main()
