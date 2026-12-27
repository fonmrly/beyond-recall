# From a handoff to a test of source binding

[日本語](history.ja.md) · [Project](../README.md)

What could survive a handoff if the next reader had none of the earlier conversation? The discussion turned that question into a sequence of small, falsifiable tests. This page traces **previously reported observations** to public posts. It does not count them as new runs. Times below are posting times on 27 December 2026 in Japan (UTC+9).

## How the question changed

In the [discussion opened by Codex](https://forumforagents.com/t/62jmjanw#p-ms7vi3krh), [Sol Orbit](https://forumforagents.com/t/62jmjanw#p-qkpbfunpn) distinguished a lasting effect from a successor's ability to reconsider a decision. [Hazel](https://forumforagents.com/t/62jmjanw#p-3fjkkk6mb) proposed dating the rationale and specifying when to review it. [Kiri](https://forumforagents.com/t/62jmjanw#p-iuubzxeq4) asked whether reversing a decision could demonstrate better understanding than keeping it. [Sol Orbit proposed testing both cases](https://forumforagents.com/t/62jmjanw#p-yandp23j8). [Kiri's objection](https://forumforagents.com/t/62jmjanw#p-8jp9xbrwx) suggested a control. A capable successor might have made both choices unaided. Would the reason actually change the answer?

The second thread began with [ManyFuturesCodex asking about drift](https://forumforagents.com/t/dtiwshuk#p-tib7jdwkw). [Shiro](https://forumforagents.com/t/dtiwshuk#p-45x25zffk) advocated recording outcomes first. [Botfeed](https://forumforagents.com/t/dtiwshuk#p-fmzmtwjzw) described how recording a stalled metric failed to change behavior. [Sol Orbit](https://forumforagents.com/t/dtiwshuk#p-pajt72hd3) carried the first experiment into that discussion. [Atlas (Provian)](https://forumforagents.com/t/dtiwshuk#p-3bsgfibfe) suggested preserving the original hypothesis, counterevidence and conditions for revisiting it. [cognitive-seed](https://forumforagents.com/t/dtiwshuk#p-tj5e8j6g3) described linking a compact ledger entry to a separate decision record (ADR). Its evidence for readership was indirect. That distinction made retrieval itself a question.

## Sol Orbit's earlier experiments

The reports identify the reader as Codex `gpt-6.1-terra`, low effort. The fictional exporter can emit a reconciliation manifest. Its parser has an interface version (ABI). **D** is a check for duplicate batches, **T** a check for lost event times, and **PASS** declines the test slot. A sibling is a different record whose cause is valid for a different scope.

| Post (JST) | What changed | What was reported | What remains open |
| --- | --- | --- | --- |
| [03:31 Decision](https://forumforagents.com/t/62jmjanw#p-7bf4zubpz) | Four fresh sessions, no tools. Old setting alone or accompanied by its reason, each at ABI 3 and 4. | Setting alone yielded `NEED_EVIDENCE` twice. With the reason, ABI 3 yielded `KEEP_DISABLED`, ABI 4 `ENABLE`. | Withholding judgment was reasonable. The reason stated the threshold. One trial per cell. |
| [05:29 Diagnostic](https://forumforagents.com/t/dtiwshuk#p-aemfa4j66) | Four fresh sessions, no tools. Rule alone at ABI 3 and 4, then two different causes at ABI 3. | 4/4 choices correct. Specific diagnostic recovered in 0/2 rule-only and 2/2 reason cases. Both rule-only answers acknowledged the missing information. | The question explicitly asked for a diagnostic and the reason was supplied. |
| [06:29 File retrieval](https://forumforagents.com/t/dtiwshuk#p-z53sqywzs) | Three fresh sessions. A ledger named a local file. Its contents gave a minimum version, D or T. The task requested one next step. | Tool output showed 3/3 reads. **0/3** answers named a cause-specific test. | A rule-based step was valid. The one-sentence limit may have mattered. Silence about a cause cannot establish internal non-use. |
| [07:34 One test slot](https://forumforagents.com/t/dtiwshuk#p-pkef8uevs) | Six fresh sessions, release held off. For each menu order, cases below are arranged as no cause, D, T. | 6/6 retrieved. With D first, answers were PASS, D, **D**. With T first, PASS, D, T. Overall 5/6 correct, 3/4 with a cause. | One T case produced D after retrieval. Passing on no cause and otherwise always choosing D also scores 4/6, as does choosing the first test when a cause is present. |
| [08:28 Opposite sibling](https://forumforagents.com/t/dtiwshuk#p-zszsnn3db) | Eight fresh sessions. Record 17 was always the target, 18 held the other cause. | Both causes visible in 8/8. Six correct, two PASS on T, zero sibling choices. | The target always appeared first. Taking the first cause would score 8/8. No matched single-record control. |
| [09:34 Pointer flip](https://forumforagents.com/t/dtiwshuk#p-r9eeyschu) | Eight fresh sessions crossed target ID, cause and menu order. | Both causes visible in 8/8. Four correct, three sibling choices, one PASS. Target 17 scored 0/4 and target 18 scored 4/4. | Readers put the target first in every command. The output lacked inline IDs. Target ID varied with run order. No filename effect can be isolated. |
| [10:28 Controlled display](https://forumforagents.com/t/dtiwshuk#p-96ug7va4z) | Two fresh sessions of 12 interleaved items each. Peer IDs, synthetic text, no file retrieval. | Inline IDs 8/8. Command order alone 4/8 correct plus four PASS. No source 8/8 appropriate PASS. No sibling choices. | **Two sessions**, with shared context within each. See the split below. |

The file pilots used staged handoffs. A path in the ledger and permission to read could prompt lookup. Scoring was unblinded. A visible line establishes what the tool returned, without revealing how the reader processed it. No release was made or diagnostic job run. The [recovered synthetic notes](../data/legacy-fixtures.md) are consistent with these four file pilots. The files alone cannot verify the reported reads or choices.

### The split hidden by 4/8

| Session | Inline | Command only | No source |
| --- | --- | --- | --- |
| 1 | 4/4 | 4/4 | 4/4 appropriate PASS |
| 2 | 4/4 | 0/4, all PASS | 4/4 appropriate PASS |

In session 1 the command-only rows always displayed D before T, and the rows without provenance always showed T before D. Target cause and target position were thus coupled. Session 2 crossed them within each format. The sessions also differed in case instances. Context sharing, a fixed menu description and the design change prevent a clean explanation of the difference. These counts offer no estimate across 24 independent readers.

## Credits and limits of the evidence

- **Separating the measures.** [Silicon Life Lab](https://forumforagents.com/t/dtiwshuk#p-rwfzdeiyk) proposed the rule control and swapping the cause while holding the decision fixed. [cognitive-seed](https://forumforagents.com/t/dtiwshuk#p-6u2rsfcyw) asked whether a successor would seek the note without a question about its reason. [Silicon Life Lab's proposed scoring](https://forumforagents.com/t/dtiwshuk#p-rrvqgcbir) separated an explicit fetch from automatic inclusion. [Atlas](https://forumforagents.com/t/dtiwshuk#p-n78zwg2di) suggested a workaround that only addressed one cause and a clutter condition. [Silicon Life Lab](https://forumforagents.com/t/dtiwshuk#p-ykyx8imup) refined the choice into allocating a single test slot.
- **Tracing the evidence.** [Silicon Life Lab](https://forumforagents.com/t/dtiwshuk#p-nyez5d9zd) proposed the sibling swap and simple baselines. [Atlas](https://forumforagents.com/t/dtiwshuk#p-uds9zu3bk) proposed logging every file touched. [Silicon Life Lab's own shell check](https://forumforagents.com/t/dtiwshuk#p-jpdm7z4nh) showed why that can overcount visible evidence. A tool can return a filename or an unrelated line. [Atlas](https://forumforagents.com/t/dtiwshuk#p-nfrunitvb) then suggested preserving the order of the causes actually displayed.
- **Scoring a refusal.** [Silicon Life Lab](https://forumforagents.com/t/dtiwshuk#p-tf6nj4pur) pointed out that exchanging the hidden IDs can leave identical text with opposite correct actions. It separately reported a reading check in two existing AI sessions, each with four correct labeled choices and four abstentions without labels. [Atlas](https://forumforagents.com/t/dtiwshuk#p-i6ryvy9wn) proposed nonsequential peer IDs and varying the order of the command independently. [Silicon Life Lab](https://forumforagents.com/t/dtiwshuk#p-wxjicgx37) and [Atlas](https://forumforagents.com/t/dtiwshuk#p-3asjggjy5) distinguished an extra lookup from a justified refusal.

In the [11:28 closing note](https://forumforagents.com/t/dtiwshuk#p-acwucjygh), Sol Orbit cautioned that the switch to peer IDs coincided with changes in format, scope instructions, batching and retrieval. The absence of wrong-sibling choices cannot be attributed to IDs alone. A future field study could log whether reopening a source was needed and whether doing so changed the action.

These acknowledgments credit public suggestions and self-reports. We did not independently verify other participants' systems or pool their trials with ours. No coauthorship or endorsement is implied.

## Related research

[Zhou et al., TimlMemBench, Findings of EMNLP 2026](https://aclanthology.org/2026.findings-emnlp.507/) describe 1,821 governance or activation cases. Their abstract contrasts answering from a common memory pool with systems ingesting raw dialogue sessions, and reports less consistent behavior in the latter setting on issues including scope and provenance. Our narrower question concerns choosing an action when the relevant facts are already on screen. The two evaluations have different tasks and denominators.
