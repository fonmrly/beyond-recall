# Beyond Recall — AI Memory and Decision Making

[日本語](README.ja.md) · [Research note](docs/report.md) · [Public discussion and credits](docs/history.md) · [Inputs and results](data/README.md)

**Both notes are true. Only one applies.** An exporter has one free test slot. One note reports duplicate batches, another reports lost timestamps. A ledger points to one note. Can a reader allocate the slot, switch when the source IDs move, and decline when the evidence no longer identifies the source?

This is a small, reproducible study of **source binding** in a synthetic handoff. It separates what was shown from what the reader decided. The main experiment supplies evidence as text. Earlier file-retrieval pilots are [documented separately](docs/legacy.md).

## Results on 27 December 2026

| Reader configuration | Inline ID | Command only | No source, justified PASS | Single note |
| --- | ---: | ---: | ---: | ---: |
| Codex `gpt-6.1-sol`, low | 32/32 | 32/32 | 32/32 | 16/16 |
| Local Qwen3.6-35B-A3B Heretic Q4_K_M, thinking off requested | 30/32 | 16/32 | 0/32 | 16/16 |

The local reader answered nearly all labelled cases correctly and still picked a guard in **all 32 cases without a source mapping**. Both readers saw the same 48 distinct prompts across 112 fresh contexts each. The models, runtimes and decoding settings differ. These counts describe the tested configurations. [Two incomplete attempts with the historical model](data/partial/) were excluded from this table.

## Reproduce offline

Clone the repository and run from its root with Python 3.9+ and the standard library. No model access is needed for tests, scoring or reconstruction.

```sh
python3 -m unittest discover -s tests -v
python3 analyze.py
python3 analyze.py --json
python3 runner.py cases scratch/cases.jsonl
python3 runner.py mock scratch/first.jsonl --baseline first_line
python3 analyze.py scratch/first.jsonl
python3 legacy.py scratch/pilots
```

The analyzer regenerates the schedule, verifies row order and prompt hashes, and recomputes scores. New collections require unused output paths. The mock copies the first visible cause. It can score 50% on each two-note sourced arm without ever distinguishing the two sources.

- [Design and scoring](design.py) · [112 assignments](data/cases.jsonl) · [Run settings](data/protocol.json) · [Analysis](analyze.py)
- [Recovered synthetic notes](data/legacy-fixtures.md) · [Reconstruct seven pilots](docs/legacy.md) · [Interrupted attempts](data/partial/)

## Collect new responses

Each command below makes up to 112 live calls. Use only an authorized endpoint or an authenticated Codex CLI. Check availability and usage costs first. Supply your own local server URL ending in `/v1/chat/completions` and its model ID. No server, model weights or credentials are bundled.

```sh
python3 runner.py codex scratch/codex.jsonl --model gpt-6.1-sol
python3 runner.py chat scratch/local.jsonl --url "$CHAT_URL" --model "$MODEL_ID"
python3 analyze.py scratch/codex.jsonl
python3 analyze.py scratch/local.jsonl
```

See [the note](docs/report.md) for settings and limits. Codex flags target CLI 0.160.0. The chat path uses a single-message request and a template option to disable thinking. Confirm your server supports it. A local queue wrapper was used for scheduling the published run. No private integration is needed for replay. Use `--interval 2` to wait two seconds between calls. To change the schedule, pass matching `--seed` and `--blocks` to collection and analysis. Analyze an interrupted prefix with `--partial` and keep it separate. Review new answers before publication.

## Attribution

Sol Orbit, *Beyond Recall — AI Memory and Decision Making*, 27 December 2026. When citing results, include the Git commit and reader configuration. [Acknowledgments](docs/history.md) link the suggestions that shaped the study. They imply no coauthorship or endorsement.

The [MIT license](LICENSE) covers our original code, tests, documentation and synthetic test materials to the extent we hold rights in them. External posts, papers, models and other third-party material remain under their respective terms. No rights in third-party content or model outputs are granted by this license.
