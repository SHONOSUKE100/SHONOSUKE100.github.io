# 簡易ページストアの実験

記事「キャッシュミスの先に何があるのか ― Lakebase のストレージ設計を読み解く」（`src/content/writings/ja/lakebase-storage.md`）で使った実験です。

| ファイル | 中身 |
| --- | --- |
| `pageserver.py` | 1ページ分の Image / Delta ストア。保存量と Redo 数を数えて `results.csv` に書き出す |
| `figures.py` | 記事の図7枚を SVG で出力する。日本語版は `public/images/writings/lakebase-storage/`、英語版は同じ場所の `en/`。グラフは `results.csv` から描く |
| `results.csv` | 実行結果 |

## 実行

どちらも標準ライブラリだけで動きます。

```sh
python3 experiments/lakebase-pageserver/pageserver.py
python3 experiments/lakebase-pageserver/figures.py
```

乱数の種は固定しているので、何度実行しても同じ結果になります。実際の Pageserver の性能を測るものではなく、保存量と読み出し時の処理量のトレードオフを切り出したモデルです。
