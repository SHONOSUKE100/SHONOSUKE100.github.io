# 簡易ページストアの実験

記事「キャッシュミスの先に何があるのか ― Lakebase のストレージ設計を読み解く」（`src/content/writings/ja/lakebase-storage.md`）で使った実験です。

| ファイル | 中身 |
| --- | --- |
| `pageserver.py` | 1ページ分の Image / Delta ストア。保存量と Redo 数を数えて `results.csv` に書き出す。`--plot` で記事用のグラフを `public/images/writings/lakebase-storage/` に出力する |
| `draw_diagrams.py` | 日本語版の説明図5枚を `public/images/writings/lakebase-storage/` に出力する（Noto Sans CJK JP が必要） |
| `draw_diagrams_en.py` | 英語版の説明図5枚を同じ場所の `en/` に出力する |
| `results.csv` | 実行結果 |

## 実行

実験そのものは標準ライブラリだけで動きます。

```sh
python3 experiments/lakebase-pageserver/pageserver.py
```

グラフと説明図を作り直すときは matplotlib が必要です。

```sh
python3 -m venv .venv
.venv/bin/pip install matplotlib
.venv/bin/python experiments/lakebase-pageserver/pageserver.py --plot
.venv/bin/python experiments/lakebase-pageserver/draw_diagrams.py
.venv/bin/python experiments/lakebase-pageserver/draw_diagrams_en.py
```

乱数の種は固定しているので、何度実行しても同じ結果になります。実際の Pageserver の性能を測るものではなく、保存量と読み出し時の処理量のトレードオフを切り出したモデルです。
