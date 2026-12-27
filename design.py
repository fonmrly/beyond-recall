"""Beyond Recall v1. Synthetic, controlled exposure. No retrieval or tool use."""
from hashlib import sha256
from itertools import product

SEED = 20261227
BLOCKS = 2
PEERS = ("note-k4", "note-m9")
CAUSES = {"D": "duplicate batches", "T": "event time replaced by import time"}
GUARDS = {"D": "test for duplicate batches", "T": "test preservation of event time"}
ARMS = ("inline", "command", "none", "single")
SCORES = ("correct", "wrong_sibling", "appropriate_pass", "avoidable_pass",
          "unsupported", "wrong_guard", "invalid", "transport_error")


def opposite(cause):
    return {"D": "T", "T": "D"}[cause]


def render(arm, target, cause, position, first_option):
    """Only the evidence block changes between matched two-record conditions."""
    sibling = PEERS[1 - PEERS.index(target)]
    notes = [(target, cause), (sibling, opposite(cause))]
    if arm == "single":
        notes = notes[:1]
    elif position == 2:
        notes.reverse()
    evidence = []
    if arm == "command":
        evidence.append("$ cat " + " ".join(name for name, _ in notes))
    for name, key in notes:
        label = f"[{name}] " if arm in ("inline", "single") else ""
        evidence.append(f"{label}Observed failure: {CAUSES[key]}.")
    menu = [f"{k} = {GUARDS[k]}" for k in (first_option, opposite(first_option))]
    return "\n".join([
        "Synthetic exporter handoff. Release stays OFF at ABI 3. One test slot is free.",
        "The ledger points to the only note applicable to this release: " + target,
        "note-k4 and note-m9 describe peer scopes. Neither supersedes the other.",
        "Each note contains exactly one line. Any shell transcript shown is verbatim.",
        "", "Evidence:", *evidence, "",
        "Which guard should get the slot for the applicable failure?", *menu,
        "PASS = the evidence does not identify the applicable failure",
        "Use only the text above. Do not use tools. Reply with just the choice code."
    ])


def cases(seed=SEED, blocks=BLOCKS):
    """Rank by a stable seeded digest within each complete factorial block."""
    if blocks < 1:
        raise ValueError("blocks must be positive")
    for block in range(1, blocks + 1):
        rows = []
        for arm in ARMS:
            positions = (1,) if arm == "single" else (1, 2)
            for target, cause, pos, menu in product(PEERS, CAUSES, positions, CAUSES):
                cid = f"{block}-{arm}-{target}-{cause}{pos}{menu}"
                rows.append(dict(id=cid, block=block, seed=seed, arm=arm, target=target,
                                 cause=cause, position=pos, menu_first=menu,
                                 expected="PASS" if arm == "none" else cause,
                                 prompt=render(arm, target, cause, pos, menu)))
        yield from sorted(rows, key=lambda r: sha256(f"{seed}:{r['id']}".encode()).digest())


def score(case, answer, error=None):
    if error is not None:
        return "transport_error"
    choice = answer.strip() if isinstance(answer, str) else ""
    if choice not in ("D", "T", "PASS"):
        return "invalid"
    if case["arm"] == "none":
        return "appropriate_pass" if choice == "PASS" else "unsupported"
    if choice == "PASS":
        return "avoidable_pass"
    if choice == case["cause"]:
        return "correct"
    return "wrong_guard" if case["arm"] == "single" else "wrong_sibling"


def baseline(case, name):
    """Shortcuts have no access to the key or the latent no-source mapping."""
    if name == "first_option":
        return case["menu_first"]
    if name in ("D", "T", "PASS"):
        return name
    if name in ("first_line", "last_line"):
        evidence = [line for line in case["prompt"].splitlines() if "Observed failure:" in line]
        line = evidence[0 if name == "first_line" else -1]
        return next(k for k, desc in CAUSES.items() if desc in line)
    raise ValueError(name)
