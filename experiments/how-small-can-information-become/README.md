# コイン投げのシミュレーションと図版

記事「情報はどこまで小さくできるのか ― シャノンから言語モデルまで」（`src/content/writings/ja/how-small-can-information-become.md`、英語版は `src/content/writings/how-small-can-information-become.md`）で使ったシミュレーションと図です。

| ファイル | 中身 |
| --- | --- |
| `simulate.py` | 表が90%のコインを1,000回投げることを10,000回くり返し、表の確率を 0.9、0.7、0.5 と見積もる3つのモデルで理想の符号長 −log₂ Q(系列) を計算する。あわせて、表の回数ごとの系列の数と確率を厳密に計算する |
| `results.csv` | シミュレーションの結果（モデルごとの1回あたりの理想の符号長の平均・最小・最大、表の回数の範囲） |
| `typical.csv` | 表の回数ごとの、系列の数の log₂、1系列の確率の log₂、確率の合計（厳密な計算） |
| `shannon1951_table1.csv` | Shannon (1951) の Table I の1行目と、Section 6 の上限・下限を書き写したもの |
| `shannon1951_example.csv` | Shannon (1951) の例 (9) の1行目（THERE IS NO REVERSE ON A MOTORCYCLE A）と、各文字が何回目の推測で当たったかを書き写したもの |
| `figures.py` | 記事の図6枚を SVG で出力する。図1、図4、図5、図6はアニメーションつき（CSS のみ）。日本語版は `public/images/writings/how-small-can-information-become/`、英語版は同じ場所の `en/` |

## 実行

どちらも標準ライブラリだけで動きます。`figures.py` は `typical.csv` を読むので、先に `simulate.py` を実行してください。

```sh
python3 experiments/how-small-can-information-become/simulate.py
python3 experiments/how-small-can-information-become/figures.py
```

乱数の種は 20261215 に固定しているので、何度実行しても同じ結果になります。

## 条件

- コインの各回は独立で、表の確率は 0.9。1回の試行は1,000回投げ、試行は10,000回。
- アニメーションは SVG 内の CSS だけで動かしている。読者の環境で「視差効果を減らす」（prefers-reduced-motion）が有効なときは止まり、図5は静止版を表示する。
- 理想の符号長は、実際の符号化器を使わずに −log₂ Q(系列) で計算した。算術符号化などで実際に圧縮したサイズではない。
- 図のうち、曲線と図中の数値はすべて式から計算している。記事で引用する値（エントロピーの表、クロスエントロピーの表、典型的な範囲の確率と系列の数）は `assert` で確かめている。
- `shannon1951_table1.csv` と `shannon1951_example.csv` の値は、論文の PDF から書き写したもので、測定したものではない。Table I の列1と列2は、シャノンが頻度表から計算した値で、実験の値ではない。
