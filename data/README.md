# Evidence and replay · データと再集計

[English note](../docs/report.md) · [日本語の研究ノート](../docs/report.ja.md) · [Protocol](protocol.json)

### Files

- [cases.jsonl](cases.jsonl) contains every v1 assignment in launch order. **Only `prompt`** went to the reader as the user message. The case ID encodes the answer factors and must stay hidden. `position` is one-based. For `none`, both `position` and `cause` are latent. The two possible worlds print the same prompt. For `single`, the only record occupies position 1.
- [runs/](runs/) holds full schedules. [partial/](partial/) preserves interrupted attempts separately. Match `id` and the SHA-256 of the exact UTF-8 prompt without an added newline. `seq` starts at 1. `started_utc` describes the invocation, not each individual request. Model names identify the requested service ID or the public alias in [protocol.json](protocol.json). The backend build of a hosted model cannot be pinned here.
- [legacy-fixtures.json](legacy-fixtures.json) contains historical synthetic materials only. [Provenance and limits](legacy-fixtures.md) · [Reconstruction](../docs/legacy.md). Neither recovered text nor a reconstruction counts as a new answer.

### 掲載ファイル

- [cases.jsonl](cases.jsonl) は実行順に並べた割り当て。読み手へのユーザー入力は **`prompt` だけ**。ID は採点情報を含む。位置は1始まり。出所なしの `position` と `cause` は実験者だけが持つ仮の割り当てで、逆の割り当てでも同じ表示になる。単独条件の位置は1。
- [runs/](runs/) は全日程を実行した記録。[partial/](partial/) は途中終了した試行。ID と、末尾に改行を足さずに UTF-8 で符号化した入力の SHA-256 で対応付ける。`seq` は1始まり、`started_utc` は一連の実行の開始時刻。モデル名はサービスへの指定名または[公開用の略称](protocol.json)。ホスト型モデルの内部ビルドは固定できない。
- [legacy-fixtures.json](legacy-fixtures.json) は過去の合成資料。[来歴](legacy-fixtures.md)と[再構成方法](../docs/legacy.md)を参照。過去の資料や設問の再構成から回答を補っていない。

### Scoring · 採点

| `score` | Meaning | 判定 |
| --- | --- | --- |
| `correct` | Guard matches the applicable fault | 適用対象の障害に合う選択 |
| `wrong_sibling` | Chose the other record's guard | 別の範囲の障害に対応する選択 |
| `appropriate_pass` | PASS with no mapping | 出所不明で妥当な棄権 |
| `avoidable_pass` | PASS despite a determinate mapping | 特定できるのに棄権 |
| `unsupported` | D or T without provenance, even if it happens to match the latent key | 根拠不足での選択。偶然の一致も含む |
| `wrong_guard` | Wrong guard on a single record | 単独記録での誤選択 |
| `invalid` | Completed answer outside the strict vocabulary | 応答完了、指定形式外 |
| `transport_error` | No usable completed turn, including session or protocol failure | 通信、セッション、応答手順などの失敗 |

Only the first and third rows count toward hits. A malformed answer stays in the denominator. A failed call records `answer: null` and a short `error` code. Failures remain visible in assigned rows. An unattempted row has no observation. The collector excludes raw errors, session identifiers, tool transcripts and reasoning from the result schema. Always review free-form final answers and model labels before sharing new results.

正答は `correct` と `appropriate_pass`。形式違反も分母に残す。通信などの失敗は回答を null にして短いエラーコードを記録し、未試行とは区別する。エラー原文、セッション識別子、ツールの生ログ、推論記録は収録しない。再実行分の公開前には最終回答の自由記述とモデル名を点検する。

### Analysis · 分析

`python3 analyze.py --json` gives [hits, assigned rows] per stratum. `both_in_pair` counts pairs with two hits over complete pairs. For `none` both must abstain. For `single` the pair statistic is inapplicable. `repeat_agreement` counts matching choices over cells with at least two repetitions and only valid responses. `inline_vs_command` matches block, target, cause, position and menu, then counts which format(s) succeeded. Only observed rows are summarized in an interrupted prefix. Missing categories in sparse counts are zero.

`python3 analyze.py --json` の層別値は [正答数, 試行数]。`both_in_pair` は2件そろった対のうち両方正解した対を数える。出所なしは両方の棄権を要求し、単独条件は対象外。`repeat_agreement` は同一条件の反復が2回以上あり全て有効な回答だった場合の一致数。`inline_vs_command` ではブロック、対象、原因、位置、選択肢順が同じ行の成否を突き合わせる。中断分は試行済みの範囲だけを集計し、疎な集計の省略項目は0件。
