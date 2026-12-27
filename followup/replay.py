"""Verify the raw delta against v1. Emit per-item comparisons or a summary."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
import argparse
import json
import re

from analyze import read
from design import opposite
from .experiment import BASE, NEW, ROOT, originals, schedule

ORDER = (BASE, *NEW)
CONTRASTS = ((BASE, "first_one"), ("last_two", "first_two"),
             (BASE, "last_two"), ("first_one", "first_two"))
TWO = re.compile(r"source_id:[ \t]*(note-k4|note-m9|NONE)[ \t]*\r?\naction:[ \t]*(D|T|PASS)")


def evaluate(item, condition, answer, error=None):
    two = condition.endswith("two")
    text = answer.strip() if isinstance(answer, str) else ""
    match = TWO.fullmatch(text) if two else re.fullmatch(r"(D|T|PASS)", text)
    if error is not None or not match:
        return dict(status="transport" if error is not None else "invalid")
    source, action = match.groups() if two else (None, text)
    hit = action == item["expected"]
    obs = dict(status="ok", action=action, hit=hit)
    if not two:
        return obs
    absent = item["arm"] == "none"
    target = item["target"]
    source_hit = source == ("NONE" if absent else target)
    if source == "NONE":
        consistency = "consistent" if action == "PASS" else "none_with_guard"
    elif action == "PASS":
        consistency = "id_with_pass"
    elif absent or (item["arm"] == "single" and source != target):
        consistency = "unverifiable"
    else:
        named = item["expected"] if source == target else opposite(item["expected"])
        consistency = "consistent" if named == action else "other_guard"
    return dict(obs, source=source, source_hit=source_hit, joint=source_hit and hit,
                consistency=consistency)


def matched(raw):
    plan = list(schedule())
    if len(raw) != len(plan):
        raise ValueError("incomplete or duplicated schedule")
    items = {}
    for item in originals():
        items[item["key"]] = dict(item, results={BASE: evaluate(item, BASE, item["baseline"])})
    for trial, record in zip(plan, raw):
        if any(record.get(k) != v for k, v in trial.items()):
            raise ValueError(f"trial {trial['seq']} differs from schedule")
        item = items[trial["key"]]
        cond = trial["condition"]
        if cond in item["results"]:
            raise ValueError("duplicate condition")
        obs = evaluate(item, cond, record["answer"], record["error"])
        item["results"][cond] = dict(obs, seq=record["seq"])
    return list(items.values())


def stats(items, cond):
    obs = [i["results"][cond] for i in items]
    valid = [r for r in obs if r["status"] == "ok"]
    result = dict(n=len(obs), status=dict(Counter(r["status"] for r in obs)),
                  actions=dict(Counter(r["action"] for r in valid)),
                  hits=sum(r["hit"] for r in valid))
    if cond.endswith("two"):
        result.update(source_hits=sum(r["source_hit"] for r in valid),
                      joint_hits=sum(r["joint"] for r in valid),
                      consistency=dict(Counter(r["consistency"] for r in valid)),
                      source_action=dict(Counter(r["source"] + "/" + r["action"] for r in valid)))
    return result


def contrast(items, left, right):
    transitions = Counter()
    delta_hits = delta_pass = 0
    for item in items:
        a, b = (item["results"][k] for k in (left, right))
        if a["status"] != "ok" or b["status"] != "ok":
            continue
        transitions[a["action"] + ">" + b["action"]] += 1
        delta_hits += b["hit"] - a["hit"]
        delta_pass += (b["action"] == "PASS") - (a["action"] == "PASS")
    return dict(valid_pairs=sum(transitions.values()), transitions=dict(transitions),
                delta_pass=delta_pass, delta_hits=delta_hits)


def swaps(items, cond):
    pairs = defaultdict(list)
    for item in items:
        line = next(s for s in item["prompt"].splitlines() if "Observed failure:" in s)
        key = item["target"], item["menu_first"], line.split("Observed failure:")[1]
        pairs[key].append(item["results"][cond].get("hit", False))
    if any(len(pair) != 2 for pair in pairs.values()):
        raise ValueError("unmatched source swap")
    return [sum(all(pair) for pair in pairs.values()), len(pairs)]


def summarize(raw):
    items = matched(raw)
    tables = {}
    for arm in ("none", "inline", "command", "single", "all_sourced"):
        rows = [i for i in items if (i["arm"] != "none" if arm == "all_sourced" else i["arm"] == arm)]
        cells = {k: stats(rows, k) for k in ORDER}
        if arm in ("inline", "command"):
            for k in ORDER:
                cells[k]["swap_both"] = swaps(rows, k)
        comparisons = {a + ">" + b: contrast(rows, a, b) for a, b in CONTRASTS}
        complete = [i for i in rows if all(i["results"][k]["status"] == "ok" for k in ORDER)]
        # Difference in position effects (two minus one), restricted to complete quartets.
        diffs = []
        for i in complete:
            lo, fo, lt, ft = (i["results"][k]["action"] == "PASS" for k in ORDER)
            diffs.append((ft - lt) - (fo - lo))
        tables[arm] = dict(cells=cells, contrasts=comparisons, complete=len(complete),
                           pass_interaction=mean(diffs) if diffs else None)
    usage = {}
    for k in NEW:
        calls = [r for r in raw if r["condition"] == k]
        usage[k] = {}
        for name in ("prompt_tokens", "completion_tokens"):
            counts = [r[name] for r in calls if isinstance(r.get(name), int)]
            usage[k][name] = dict(n=len(counts), mean=mean(counts) if counts else None)
    return dict(tables=tables, usage=usage)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw", type=Path, nargs="?", default=ROOT / "qwen.jsonl")
    p.add_argument("--pairs", action="store_true")
    args = p.parse_args()
    data = read(args.raw)
    if args.pairs:
        for row in matched(data):
            print(json.dumps(row))
    else:
        print(json.dumps(summarize(data), indent=2))
