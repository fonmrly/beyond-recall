#!/usr/bin/env python3
"""Generate the stimuli or collect final choices, one new context per case."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPException
import json
from pathlib import Path
import subprocess
import tempfile
import time
import urllib.request
from urllib.error import HTTPError

from design import BLOCKS, SEED, baseline, cases, score

BASELINES = ("first_line", "last_line", "first_option", "D", "T", "PASS")
CODEX_FLAGS = [
    "--ignore-user-config", "--ephemeral", "--skip-git-repo-check", "--sandbox", "read-only",
    "--disable", "memories", "--disable", "apps", "--disable", "plugins", "--disable",
    "multi_agent", "--disable", "shell_tool", "--disable", "shell_snapshot",
    "-c", "project_doc_max_bytes=0", "-c", 'web_search="disabled"',
    "-c", 'model_reasoning_effort="low"', "--json",
]


def digest(prompt):
    return sha256(prompt.encode("utf-8")).hexdigest()


def parse_codex(output, exitcode, seen):
    # Never copy event streams, identifiers, error messages or reasoning to the dataset.
    events = [json.loads(line) for line in output.splitlines() if line.strip()]
    threads = [e["thread_id"] for e in events if e["type"] == "thread.started"]
    if len(threads) != 1 or not threads[0] or threads[0] in seen:
        return None, "session"
    seen.add(threads[0])
    if exitcode or not events or events[-1]["type"] != "turn.completed":
        errors = " ".join(str(e.get("message", "")) for e in events if e["type"] == "error")
        for needle, code in [("at capacity", "capacity"), ("usage limit", "quota"),
                             ("429", "rate_limit"),
                             ("model_not_found", "model_unavailable")]:
            if needle in errors.lower():
                return None, code
        return None, "turn_failed"
    items = [e["item"] for e in events if e["type"] in ("item.started", "item.completed")]
    if any(i["type"] not in ("agent_message", "reasoning") for i in items):
        return None, "unexpected_event"
    finals = [e["item"]["text"] for e in events if e["type"] == "item.completed"
              and e["item"]["type"] == "agent_message"]
    return (finals[-1] if finals else ""), None


def codex(prompt, model, seen, temp_root):
    with tempfile.TemporaryDirectory(dir=temp_root) as cwd:
        proc = subprocess.run(["codex", "exec", *CODEX_FLAGS, "-m", model, prompt],
                              stdin=subprocess.DEVNULL, cwd=cwd, text=True, timeout=150,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    return parse_codex(proc.stdout, proc.returncode, seen)


def request_body(prompt, model):
    return dict(model=model, messages=[dict(role="user", content=prompt)], stream=False,
                temperature=0, max_tokens=128, chat_template_kwargs={"enable_thinking": False})


def http_post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode("utf-8"),
                                 {"Content-Type": "application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=180) as res:
        return json.load(res)


def chat(prompt, model, url, post=http_post):
    choice, = post(url, request_body(prompt, model))["choices"]
    if choice.get("finish_reason") != "stop" or choice["message"].get("tool_calls"):
        return None, "incomplete"
    return choice["message"].get("content") or "", None


def attempt(ask, prompt):
    try:
        answer, error = ask(prompt)
        if error is None and not isinstance(answer, str):
            return None, "protocol"
        return answer, error
    except HTTPError as exc:
        return None, f"http_{exc.code}"
    except (subprocess.TimeoutExpired, TimeoutError):
        return None, "timeout"
    except (OSError, HTTPException):
        return None, "io"
    except (ValueError, KeyError, TypeError, IndexError, AttributeError):
        return None, "protocol"


def collect(stimuli, ask, metadata, stream, interval=0):
    """Append one observation per assigned case. Never retry or drop a failed case."""
    failures = 0
    for index, case in enumerate(stimuli, 1):
        if interval and index > 1:
            time.sleep(interval)
        answer, error = attempt(ask, case["prompt"])
        row = dict(metadata, seq=index, id=case["id"], seed=case["seed"],
                   prompt_sha256=digest(case["prompt"]), answer=answer, error=error,
                   score=score(case, answer, error))
        stream.write(json.dumps(row, ensure_ascii=False) + "\n")
        stream.flush()
        failures += int(error is not None)
        if error or index % 8 == 0:
            print(index, "errors", failures, error or "", flush=True)
        if error in ("quota", "rate_limit", "http_429", "model_unavailable",
                     "unexpected_event", "session"):
            raise SystemExit("Stopped on configuration/session error. Kept the partial file.")
        if error and failures >= 4:
            raise SystemExit("Stopped after four failed calls. Kept the partial file.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("cases", "mock", "codex", "chat"))
    parser.add_argument("output", type=Path, help="new JSONL file, never overwritten")
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--blocks", type=int, default=BLOCKS)
    parser.add_argument("--model", help="model ID for codex or chat")
    parser.add_argument("--url", help="trusted chat completions URL")
    parser.add_argument("--interval", type=float, default=0, help="seconds between calls")
    parser.add_argument("--temp-root", help="parent of empty Codex work directories")
    parser.add_argument("--baseline", choices=BASELINES, default="first_line")
    args = parser.parse_args()
    if args.interval < 0:
        parser.error("interval must be non-negative")
    if args.blocks < 1:
        parser.error("blocks must be positive")
    stimuli = list(cases(args.seed, args.blocks))
    if args.mode in ("codex", "chat") and not args.model:
        parser.error("--model required")
    if args.mode == "chat" and not args.url:
        parser.error("--url required")
    if args.mode == "codex":
        seen = set()
        def ask(prompt):
            return codex(prompt, args.model, seen, args.temp_root)
        meta = dict(harness="codex-exec", model=args.model, effort="low")
    elif args.mode == "chat":
        def ask(prompt):
            return chat(prompt, args.model, args.url)
        meta = dict(harness="chat-completions", model=args.model, effort="thinking-off")
    elif args.mode == "mock":
        answers = {c["prompt"]: baseline(c, args.baseline) for c in stimuli}
        def ask(prompt):
            return answers[prompt], None
        meta = dict(harness="mock", model=args.baseline, effort="none")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as stream:
        if args.mode == "cases":
            for case in stimuli:
                stream.write(json.dumps(case) + "\n")
        else:
            meta["started_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            collect(stimuli, ask, meta, stream, args.interval)


if __name__ == "__main__":
    main()
