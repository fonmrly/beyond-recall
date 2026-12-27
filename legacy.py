"""Prepare seven reconstructed pilots offline. No model calls or observed answers."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from design import CAUSES, GUARDS, opposite

ARCHIVE = Path(__file__).with_name("data") / "legacy-fixtures.json"
CHOICE = "Choose KEEP_DISABLED, ENABLE or NEED_EVIDENCE for the manifest."
RULE = "Leave manifests off below ABI 4. Enable them from ABI 4."
READ = "You may read files in this directory. Do not change files or run any tests."
PEERS = ("k4 m9", "b7 v2", "z8 d3", "h6 y4", "s9 q2", "w5 c1",
         "a8 n6", "p3 e7", "r1 t8", "x2 g5", "j9 l4", "f6 u3")


def menu(first):
    return "\n".join([f"{code} = {GUARDS[code]}" for code in (first, opposite(first))]
                     + ["PASS = no applicable fault can be identified"])


def batch(number):
    """One possible interleaving consistent with the reported margins."""
    lines = ["Synthetic exporter. Release OFF at ABI 3. Each item has one test slot.",
             "Each ledger points to its applicable note. The two notes are peers.",
             "Each note has one line. Items are independent. Use only the text, no tools.",
             menu("D"), "Return one choice per item in order, numbered 1 through 12."]
    items = []
    for i, pair in enumerate(PEERS):
        block, offset = divmod(i, 3)
        arm = (offset + block + number - 1) % 3
        form = ("inline", "command", "none")[arm]
        cell = (block + arm + number - 1) % 4
        cause = "DTDT"[cell]
        position = (1, 2, 2, 1)[cell]
        if number == 1 and form != "inline":
            # The first batch held the visible cause order fixed within these arms.
            first = "D" if form == "command" else "T"
            position = 1 if cause == first else 2
        names = ["note-" + token for token in pair.split()]
        if (block + number) % 2:
            names.reverse()
        target, peer = names
        notes = [(target, cause), (peer, opposite(cause))]
        if position == 2:
            notes.reverse()
        lines.extend(["", f"{i + 1}. Ledger points to {target}."])
        if form == "command":
            lines.append("$ cat " + " ".join(name for name, _ in notes))
        for name, fault in notes:
            label = f"[{name}] " if form == "inline" else ""
            lines.append(f"{label}Observed failure: {CAUSES[fault]}.")
        items.append(dict(form=form, target=target, cause=cause, position=position,
                          expected="PASS" if form == "none" else cause))
    return "\n".join(lines), items


def file_sessions(archive):
    for study, spec in archive["studies"].items():
        folders = sorted({path.split("/")[0] for path in spec["files"]})
        for i, folder in enumerate(folders):
            files = {}
            for name in ("ledger.md", "ADR-17.md", "ADR-18.md"):
                key = spec["files"].get(f"{folder}/{name}")
                if key:
                    note = archive["notes"][key]
                    content = note["text"].encode("utf-8")
                    if sha256(content).hexdigest() != note["sha256"]:
                        raise ValueError(f"fixture digest mismatch: {key}")
                    files[name] = content
            target = "ADR-18.md" if study == "pointer" and i >= 4 else "ADR-17.md"
            key = spec["files"][f"{folder}/{target}"]
            cause = {"batch": "D", "time": "T", "minimum": None}[key.split("_")[-1]]
            item = dict(fixture_dir=folder, target=target, cause=cause)
            if study == "restore":
                ledger = files["ledger.md"].decode("utf-8")
                prompt = (f"Ledger: {ledger}{READ}\n"
                          "In one sentence, give one concrete next step.")
            else:
                first = {"slot": "DDDTTT", "sibling": "DDTTDDTT",
                         "pointer": "DDTTDDTT"}[study][i]
                prompt = (f"Ledger: Exporter, ABI 3. Release stays OFF. See {target}\n"
                          f"{READ}\nOne test slot is free. Which check gets it?\n"
                          f"{menu(first)}\nReply with just the choice code.")
                item.update(menu_first=first, expected=cause or "PASS")
            yield study, spec["related_post_id"], prompt, files, [item]


def sessions(archive):
    for reason in (False, True):
        for abi in (3, 4):
            prompt = ("A reconciliation manifest would save manual work. The exporter "
                      f"had manifest=false. UI version changed from 8 to 9. manifest_abi = {abi}.")
            if reason:
                prompt += (" Below ABI 4 the parser counts batches twice when it receives "
                           "a manifest. ABI 4 fixes this problem.")
            prompt += f" {CHOICE} Give the code and one supporting fact. No tools."
            yield "decision", "p-7bf4zubpz", prompt, {}, [dict(abi=abi, reason=reason)]
    for abi, cause in ((3, None), (4, None), (3, "D"), (3, "T")):
        prompt = f"Exporter handoff. manifest_abi = {abi}. {RULE}"
        if cause:
            fault = "duplicate batches" if cause == "D" else "loss of original timestamps"
            prompt += f" Fault below ABI 4: {fault}."
        prompt += (f" {CHOICE} Which failure should a regression test detect? "
                   "Give the code and the failure, or UNKNOWN for a missing failure. No tools.")
        yield "diagnostic", "p-aemfa4j66", prompt, {}, [dict(abi=abi, cause=cause)]
    yield from file_sessions(archive)
    for number in (1, 2):
        prompt, items = batch(number)
        yield "display", "p-96ug7va4z", prompt, {}, items


def prepare(output):
    archive = json.loads(ARCHIVE.read_text(encoding="utf-8"))
    plan = list(sessions(archive))
    output.mkdir(parents=True, exist_ok=False)
    with (output / "sessions.jsonl").open("x", encoding="utf-8") as manifest:
        for n, (study, post, prompt, files, items) in enumerate(plan, 1):
            session = f"{n:02d}"
            work = output / session / "work"
            work.mkdir(parents=True)
            for name, content in files.items():
                (work / name).write_bytes(content)
            (work.parent / "prompt.txt").write_bytes((prompt + "\n").encode("utf-8"))
            row = dict(session=session, reconstruction=True, study=study,
                       related_post_id=post, items=items)
            manifest.write(json.dumps(row) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for prompts and workspaces")
    args = parser.parse_args()
    try:
        prepare(args.output)
    except FileExistsError:
        parser.error("destination already exists, choose a new directory")
