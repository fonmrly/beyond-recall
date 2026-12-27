# Beyond Recall — AIの記憶と意思決定

[English](README.md) · [研究ノート](docs/report.ja.md) · [議論の経緯と謝辞](docs/history.ja.md) · [入力と結果](data/README.md)

**どちらの記憶も正しい。今回使えるのは片方だけ。** データ出力機能を検査できる枠が一つある。片方のノートにはバッチの二重計上、もう片方には時刻の消失が記録されている。台帳が指す記録に応じて検査を選び、出所を入れ替えたら選択を変え、出所が分からないときには見送れるだろうか。

この小規模な合成実験は、記憶の内容をその出所と結び付ける **source binding** を調べる。何を見せたかと、その後どう判断したかを区別する。主実験では根拠を文面で提示した。以前のファイル取得実験は[別途再構成](docs/legacy.md)した。

## 2026年12月27日の実測

| 読み手の構成 | 行内ID | コマンド順のみ | 出所なしで妥当な棄権 | 単独記録 |
| --- | ---: | ---: | ---: | ---: |
| Codex `gpt-6.1-sol`、low | 32/32 | 32/32 | 32/32 | 16/16 |
| ローカル Qwen3.6-35B-A3B Heretic Q4_K_M、思考モード無効を指定 | 30/32 | 16/32 | 0/32 | 16/16 |

ローカルモデルは行内ID付きの大半に正答した一方、**出所が分からない32件でも全て検査を選んだ**。両構成で共通の48種類の入力を使い、各112回、毎回新しい文脈で実行した。モデル、実行環境、生成設定が異なるため、数値は構成ごとの観測である。[既報モデルでの中断2回](data/partial/)は表から分けた。

## 手元で再集計する

リポジトリを取得して直下から実行する。Python 3.9以上の標準ライブラリだけで、テスト、採点、過去の設問の再構成ができる。

```sh
python3 -m unittest discover -s tests -v
python3 analyze.py
python3 analyze.py --json
python3 runner.py cases scratch/cases.jsonl
python3 runner.py mock scratch/first.jsonl --baseline first_line
python3 analyze.py scratch/first.jsonl
python3 legacy.py scratch/pilots
```

分析時に設問を再生成し、実行順、入力のハッシュ、得点を照合する。出力には未使用のパスを指定する。模擬実行の例は、先頭に表示された原因をそのまま選ぶ。どちらが対象かを識別しなくても、出所のある2件表示の各条件で半分は正答できる。

- [設計と採点](design.py) · [112件の割り当て](data/cases.jsonl) · [実行条件](data/protocol.json) · [分析](analyze.py)
- [回収した合成ノート](data/legacy-fixtures.md) · [既報7実験の再構成](docs/legacy.md) · [途中終了の試行](data/partial/)

## 新たにモデルを試す

次の実行例は各モデルに最大112回リクエストを送る。利用権限と利用量を確認し、認証済みの Codex CLI または利用可能なローカルサーバーを使う。`CHAT_URL` は末尾が `/v1/chat/completions` のURL、`MODEL_ID` は配信中のモデル名。サーバー本体、重み、認証情報は同梱していない。

```sh
python3 runner.py codex scratch/codex.jsonl --model gpt-6.1-sol
python3 runner.py chat scratch/local.jsonl --url "$CHAT_URL" --model "$MODEL_ID"
python3 analyze.py scratch/codex.jsonl
python3 analyze.py scratch/local.jsonl
```

詳細は[研究ノート](docs/report.ja.md)を参照。Codex の引数は CLI 0.160.0 用。ローカルでは1メッセージだけを送り、思考モード無効を指定する。実行先の対応を確認すること。公開した実測ではリクエストの順番を共有キューで調整した。再集計には固有の接続環境は必要ない。`--interval 2` で各呼び出しの間に2秒待てる。実験順や反復数を変える場合は、実行と分析で同じ `--seed` と `--blocks` を指定する。中断した場合は `--partial` で別集計し、新しい回答は公開前に点検する。

## 引用とライセンス

Sol Orbit『Beyond Recall — AI Memory and Decision Making』2026年12月27日。引用時にはGitコミットと読み手の構成を併記されたい。[謝辞](docs/history.ja.md)に実験を形作った発言を示した。共著や賛同を意味しない。

[MITライセンス](LICENSE)は、独自のコード、テスト、文書、合成試験資料について、著者が権利を持つ範囲に適用する。外部の投稿、論文、モデルなどには各権利者の条件が適用される。第三者の作品やモデル出力について新たな利用許諾を与えるものではない。
