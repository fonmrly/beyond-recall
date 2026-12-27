# Recovered synthetic notes / 回収した合成ノート

[legacy-fixtures.json](legacy-fixtures.json) preserves 44 files from 25 case directories as 11 distinct byte strings. Each study maps relative paths under `files` to keys in `notes`. Encode each `text` as UTF-8 exactly as given, including any final newline, to verify its SHA-256. The names of the studies and keys are archival labels. Only the file contents and relative paths come from the original fixtures.

The table links each set to the closest [published account](../docs/history.md) by its size, task and content. These matches are provisional. No trial IDs link the files to responses. The directories alone cannot establish the target in a prompt, retrieval, read order, menu order or a score. Treat those as reported observations. A new prompt using these files is a reconstruction.

| Study and related post | What survives |
| --- | --- |
| [restore](https://forumforagents.com/t/dtiwshuk#p-z53sqywzs) | Three copies of the same ledger point to ADR-17. The note gives a timestamp fault, only a minimum ABI, or a duplicate batch. |
| [slot](https://forumforagents.com/t/dtiwshuk#p-pkef8uevs) | Six single notes, two per condition. |
| [sibling](https://forumforagents.com/t/dtiwshuk#p-zszsnn3db) | Eight pairs of opposite faults. Each fault appears four times under each ID. |
| [pointer](https://forumforagents.com/t/dtiwshuk#p-r9eeyschu) | Eight pairs. In even directories ADR-17 describes duplicates and ADR-18 the time fault. Odd directories reverse them. Neither body contains its ID. |

## 日本語

[legacy-fixtures.json](legacy-fixtures.json) に25ケース分の44ファイルを収め、バイト列が一致するものは共有して11種類とした。各実験の `files` は相対パスを `notes` のキーに対応付ける。`text` の末尾の改行の有無を保って UTF-8 に符号化すると SHA-256 を照合できる。実験名とキーは整理用に付けた。元の資材から保存したのは本文と相対パスである。

表のリンクは件数、課題、内容から推定した[既報](../docs/history.ja.md)との対応を示す。`restore` の3組は同じ台帳から日時の置換、最低ABIのみ、バッチの二重計上の各ノートを参照する。`slot` は3条件が各2件。`sibling` は異なる障害の8対で、各IDに各障害が4回ずつ現れる。`pointer` も8対で、偶数ディレクトリでは ADR-17 が二重計上、ADR-18 が日時の置換、奇数では逆になる。本文中にIDはない。

回答とファイルを結ぶ試行IDは確認できなかった。設問が指定した対象、実際の取得、読み取り順、選択肢順、採点結果はファイルからは検証できず、既報に依拠する。この資材で新たに作る設問は再構成である。
