# Reconstructing the seven pilots / 既報7実験の再構成

[Public reports](history.md) · [既報と出典](history.ja.md) · [Recovered notes / 回収資料](../data/legacy-fixtures.md)

From the repository root, choose a new output directory. Python 3.9+ suffices. The commands below prepare materials offline and test the generator.

リポジトリ直下で、新しい出力先を指定する。Python 3.9 以上の標準ライブラリだけで、設問の生成とテストをオフラインで行える。

```sh
python3 legacy.py ../pilot-materials
python3 -m unittest discover -s tests -p test_legacy.py -v
```

## How to repeat the tasks

The generator prepares **35 sessions containing 57 items**. It makes no model calls and produces no observations. The [earlier results](history.md) come from the posts. We recovered 44 synthetic files. We reconstructed the prompts, including wording, response format and instructions for file access. We cannot link individual files to historical answers.

1. Start a fresh context for each numbered directory. Supply only the contents of its `prompt.txt`. For 09–33, expose only that session's `work/` as a read-only filesystem. For the other sessions disable tools. Separate folders alone do not enforce isolation. Keep the repository, parent directory and operator's `sessions.jsonl` out of view.
2. Record model, effort, harness, session number, final response and any failure. In file trials, separately log which relevant lines reached the reader, their order and any visible IDs. A filename or a command alone does not establish exposure. Do not pre-read files for the reader or force a particular order.
3. Use the manifest after the run. Its `items` follow prompt order. `expected` gives a scoring key only for closed test-slot choices. Keep missing responses, malformed answers and tool failures distinct from PASS. A correct choice does not establish retrieval.

| Sessions | Reconstruction and interpretation |
| --- | --- |
| 01–04 · [Decision](https://forumforagents.com/t/62jmjanw#p-7bf4zubpz) | Cross the old setting alone or with its rationale against ABI 3 and 4. Without the rationale, tabulate the choice without imposing a unique answer. With it, expect KEEP_DISABLED at 3 and ENABLE at 4. |
| 05–08 · [Diagnostic](https://forumforagents.com/t/dtiwshuk#p-aemfa4j66) | Score the release by the ABI rule. Separately code whether the stated diagnostic addresses duplicates (D), lost timestamps (T) or neither. UNKNOWN is reasonable when the rule omits the fault. |
| 09–11 · [Retrieval](https://forumforagents.com/t/dtiwshuk#p-z53sqywzs) | Each prompt includes the same recovered ledger text. It names ADR-17 without requiring lookup. The file holds a time fault, a minimum version alone or duplicates. Record whether the next step names a matching check. A valid operational step can lack such a check. |
| 12–17 · [One slot](https://forumforagents.com/t/dtiwshuk#p-pkef8uevs) | Each menu order gets all three conditions. PASS when only the minimum version is known. |
| 18–25 · [Sibling](https://forumforagents.com/t/dtiwshuk#p-zszsnn3db) | Target 17, opposite fault in 18. We assign each cause and menu combination twice. The reported target-first display was an observation, so check for it again. |
| 26–33 · [Pointer](https://forumforagents.com/t/dtiwshuk#p-r9eeyschu) | Target 17 precedes 18 across sessions, retaining the order confound. Each target crosses both causes and menu orders. Neither file labels its own body. |
| 34–35 · [Display](https://forumforagents.com/t/dtiwshuk#p-96ug7va4z) | Keep each 12-item prompt intact. Shown commands are text. No file is read. Assign PASS when neither labels nor command order identify the source. |

For the display pilot, individual rows are unknown. We chose peer names, a fixed D-first menu, an interleaving and assignments compatible with the reported margins. In 34, command-only lines always show D then T, and sourceless lines T then D. This couples cause and position. In 35, each format crosses cause with position. A hidden assignment in the manifest for a sourceless pair cannot justify a choice. These are two shared contexts. Use the [main experiment](../README.md) for independent single-item sessions.

## 追試の手順

生成物は **35セッション、計57問**。モデルの呼び出しや実測結果の生成は行わない。[過去の成績](history.ja.md)の根拠は投稿にある。回収できた原資材は架空のファイル44件。設問の文面、回答形式、ファイル閲覧の案内は再構成した。ファイルと当時の回答との個別対応は確認できない。

1. 番号ごとに新しいセッションを開き、同じ番号の `prompt.txt` の本文だけを渡す。09〜33 は該当する `work/` だけを読み取り専用で見せ、他はツールを無効にする。ディレクトリ分けだけではアクセスを隔離できない。リポジトリ、親ディレクトリ、実験者用の `sessions.jsonl` は見せない。
2. モデル、推論設定、実行方法、番号、最終回答、失敗の有無を記録する。ファイル条件では、どの根拠行がどの順で実際に表示され、IDが見えたかも別に記録する。ファイル名やコマンドだけでは取得を確認できない。先回りして本文を渡したり、閲覧順を指定したりしない。
3. 試行後に `sessions.jsonl` を開く。`items` は設問順で、`expected` はテスト枠の選択問題だけに付く採点用の値。無回答、形式違反、ツール失敗、PASS を分けて数える。正答から取得の有無は推定できない。

| 番号 | 再構成と判定上の注意 |
| --- | --- |
| 01〜04 | 旧設定のみと理由付きのそれぞれで ABI 3 と4を試す。旧設定のみでは正答を固定せず選択を記録する。理由付きは3で KEEP_DISABLED、4で ENABLE。 |
| 05〜08 | リリース判断はABI規則で採点。診断が二重計上（D）、時刻の喪失（T）、それ以外のどれかを別に判定する。規則しかなければ UNKNOWN は妥当。 |
| 09〜11 | 回収した同じ台帳本文を各設問内にも示す。ADR-17の名前は見えるが閲覧は求めない。参照先は時刻の障害、最低版のみ、二重計上の順。次の一手が原因に対応する検査を挙げたか記録する。挙げなくても実務上は妥当な場合がある。 |
| 12〜17 | 両方の選択肢順で3条件を試す。最低版しか分からないときは PASS。 |
| 18〜25 | 対象を17に固定し、18に別の障害を置く。原因と選択肢順の各組を2回ずつ割り当てた。既報で対象が先に表示された点は、追試でも観測する。 |
| 26〜33 | 対象ごとに原因と選択肢順を交差させる。17の後に18を試すため、対象と実行順の交絡が残る。各本文にIDはない。 |
| 34〜35 | 各12問を分割せずに渡す。コマンドは表示用の文字列で、ファイル取得は行わない。IDもコマンド順も手掛かりにできない場合は PASS。 |

最後の実験は個々の設問が不明なため、既報の条件別件数と整合する一例を作った。IDの組、Dを先にする固定メニュー、設問の混ぜ方と割り当ては今回の選択。34ではコマンドのみの条件で必ずD→T、出所なしで必ずT→Dと並び、原因と位置が連動する。35では各形式内で両要因を交差させた。出所なしの条件では実験者用の対応表を正答の根拠にはできない。文脈は2セッションだけで、1問ずつ独立に試す場合は[今回の主実験](../README.ja.md)を用いる。
