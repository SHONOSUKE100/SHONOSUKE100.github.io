# 世界の見方を学習する機械：実験コード

記事「世界の見方を学習する機械 ― 8つの小さな実験から考える、深層学習の面白さ」（`src/content/writings/ja/learning-to-see.md`、英語版は `src/content/writings/learning-to-see.md`）の実験です。図とアニメーションは、すべてここのコードで実際に学習させた結果から作っています。

## 構成

| ディレクトリ | 実験 | 主なファイル |
| --- | --- | --- |
| `01_nonlinear/` | 1. 世界は直線ではない | `data.py`（データ生成）、`models.py`（多項式と MLP）、`run.py`（学習と評価）、`plot.py`（図） |
| `02_space_transformation/` | 2. 世界を折り曲げる | `data.py`、`models.py`（2次元ボトルネックの MLP）、`run.py`、`plot.py` |
| `03_graph_embedding/` | 3. 地図を見せずに地図を作る | `town.py`（架空の街とランダムウォーク）、`metrics.py`（評価指標）、`run.py`、`plot.py` |
| `04_word_embedding/` | 4. 言葉には形がある | `corpus.py`（人工コーパス）、`analogy.py`（類推）、`run_toy.py`、`run_real.py`、`plot.py` |
| `05_world_model/` | 5. 未来を予測したら物理が見えた | `physics.py`（ボールの動画）、`model.py`、`train.py`、`evaluate.py`、`plot.py` |
| `06_emergent_communication/` | 6. 言葉を持たない AI が会話する | `game.py`（参照ゲームとモデル）、`analysis.py`（相互情報量と topsim）、`run.py`、`plot.py` |
| `07_neural_cellular_automata/` | 7. 一つの細胞から絵が育つ | `target.py`（目標の絵）、`nca.py`、`train.py`、`evaluate.py`、`plot.py` |
| `08_machine_illusion/` | 8. 機械にも錯視がある | `models.py`、`adversarial.py`、`shortcut.py`、`plot.py` |
| `common/style.py` | 共通 | 図の配色・フォント・保存先、乱数の種、デバイスの選択 |
| `results/` | 共通 | 評価結果（JSON）と、図に使う小さな配列（npz） |
| `tests/` | 共通 | 評価指標のテスト |

図は `public/images/writings/learning-to-see/`（日本語）と、その `en/`（英語）に出力されます。ブラウザのデモは `public/demos/learning-to-see/` にあります。

## 環境

Apple M4 Pro（メモリ 24 GB）の Mac、Python 3.12 で実行しました。ライブラリの版は `pyproject.toml` に記録しています。

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r pyproject.toml --extra test
```

PyTorch は Apple Silicon の GPU（MPS）が使えれば使い、なければ CPU で動きます。GPU を使ったのは実験5と7の学習だけで、ほかは CPU で数分以内に終わります。

## 実行

各実験は、それぞれのディレクトリで `run.py`（または `train.py`、`evaluate.py`）を実行してから `plot.py` を実行します。

```sh
cd 01_nonlinear && python run.py && python plot.py
cd 02_space_transformation && python run.py && python plot.py
cd 03_graph_embedding && python run.py && python plot.py
cd 04_word_embedding && python run_toy.py && python run_real.py /path/to/vectors && python plot.py
cd 05_world_model && python train.py 0 && python train.py 1 && python evaluate.py 0 && python evaluate.py 1 && python plot.py
cd 06_emergent_communication && python run.py && python plot.py
cd 07_neural_cellular_automata && python train.py && python evaluate.py && python plot.py
cd 08_machine_illusion && python adversarial.py && python shortcut.py && python plot.py
python -m pytest tests
```

おおよその実行時間は、実験5の学習が1シードあたり約20分、実験7の学習が約25分、ほかは1〜10分です。

### 外部データ

- **単語ベクトル（実験4B）**：[fastText の Common Crawl 版の単語ベクトル](https://fasttext.cc/docs/en/crawl-vectors.html)（CC BY-SA 3.0）。大きいのでリポジトリには含めていません。上位 20 万語だけを取り出して使います。

  ```sh
  curl -sL https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.ja.300.vec.gz | gunzip | head -n 200001 > cc.ja.200k.vec
  curl -sL https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.en.300.vec.gz | gunzip | head -n 200001 > cc.en.200k.vec
  ```

- **MNIST（実験8A）**：`adversarial.py` が torchvision 経由で `08_machine_illusion/data/` にダウンロードします。

ほかのデータ（関数、2次元の点、街、人工コーパス、ボールの動画、図形、花の絵）は、すべてコードの中で生成しています。

## 再現性と記録

- 乱数の種は各スクリプトで固定しています。実験1・2・3・4A・6・8B は5つ、実験8A は3つ、実験5は2つの種で実行しました。実験7は計算時間の都合で1回だけ学習しています。
- 学習条件は各スクリプトの `CONFIG` と、結果の JSON の `config` に記録しています。
- MPS での計算は完全には決定的でないため、実験5と7は同じ種でも数値が少し変わることがあります。

## 結果の読み方で注意すること

- 2次元に写した図（PCA）は、高次元の空間の一つの見え方にすぎません。数値の評価は、元の次元のまま行っています。
- 実験4の国と首都の図は、16組の候補から文字が重ならない7組を選んでいます。正解率は16組すべてで測っています。
- 実験6のメッセージの一覧は、記号の位置と属性の対応が最もはっきりした種の結果です。5つの種すべての相互情報量も図に載せています。
- 実験2では、5回のうち二重らせんで1回、XOR で1回、学習がうまくいきませんでした（正解率 84% と 74%）。平均値にはこれも含めています。
