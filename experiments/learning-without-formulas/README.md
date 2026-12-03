# 式で書けないものを学ぶ実験

記事「式で書けないものを、機械はどう覚えるのか ― 折れ線、猫、言葉の足し算」（`src/content/writings/ja/learning-without-formulas.md`）で使った実験です。

| ファイル | 中身 |
| --- | --- |
| `sin_fit.py` | NumPy だけで作った1層の ReLU ネットワークで sin(x) を学習し、`sin_fit.json` に書き出す |
| `gradcam.py` | 学習済みの ResNet-50（torchvision の `IMAGENET1K_V1`）で Grad-CAM を計算し、記事の写真の図を出力する |
| `gradcam_results.txt` | `gradcam.py` が表示した予測結果 |
| `word_arithmetic.py` | fastText の単語ベクトルで単語の足し算と、国と首都の主成分分析を行い、`word_arithmetic.json` に書き出す |
| `figures.py` | 記事の SVG の図を出力する。日本語版は `public/images/writings/learning-without-formulas/`、英語版は同じ場所の `en/` |

## 実行

Python 3.12 で、NumPy、PyTorch、torchvision、Pillow を使いました（PyTorch 2.15.0、torchvision 0.29.2）。`figures.py` は標準ライブラリだけで動きます。

```sh
python3 sin_fit.py
python3 word_arithmetic.py /path/to/vectors   # 下の手順で用意した単語ベクトルのディレクトリ
python3 gradcam.py /path/to/photos            # 下の手順で用意した写真のディレクトリ
python3 figures.py
```

`sin_fit.py` は乱数の種を固定しているので、何度実行しても同じ結果になります。

### 単語ベクトル

[fastText の Common Crawl 版の単語ベクトル](https://fasttext.cc/docs/en/crawl-vectors.html)（CC BY-SA 3.0）を使いました。大きいのでリポジトリには含めていません。出現頻度の高い上位 20 万語だけを取り出します。

```sh
curl -sL https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.ja.300.vec.gz | gunzip | head -n 200001 > cc.ja.200k.vec
curl -sL https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.en.300.vec.gz | gunzip | head -n 200001 > cc.en.200k.vec
```

国と首都の図は、16組の候補のうち、図の文字が重ならない7組を選んでいます。

### 写真

Wikimedia Commons のパブリックドメインまたは CC0 の写真を、幅 1,024 ピクセルの縮小版で取得し、`gradcam.py` の `PHOTOS` にあるファイル名で保存してください。

| ファイル名 | 元の写真 | 作者 | ライセンス |
| --- | --- | --- | --- |
| `Brown_tabby_cat_2018_G1.jpg` | [Brown tabby cat 2018 G1](https://commons.wikimedia.org/wiki/File:Brown_tabby_cat_2018_G1.jpg) | George Chernilevsky | パブリックドメイン |
| `Domestic_cat_2011_G02.jpg` | [Domestic cat 2011 G02](https://commons.wikimedia.org/wiki/File:Domestic_cat_2011_G02.jpg) | George Chernilevsky | パブリックドメイン |
| `Siamese_Cat_Andreas_LischkaPixabay.jpg` | [Siamese-Cat Andreas-LischkaPixabay](https://commons.wikimedia.org/wiki/File:Siamese-Cat_Andreas-LischkaPixabay.jpg) | webandi | CC0 |
| `Tabby_Cat_at_a_Cat_Cafe__Taipei_.jpg` | [Tabby Cat at a Cat Cafe (Taipei)](https://commons.wikimedia.org/wiki/File:Tabby_Cat_at_a_Cat_Cafe_(Taipei).jpg) | Battlesnake1 | CC0 |
| `Dog_and_cat__Arco__Madeira.jpg` | [Dog and cat, Arco, Madeira](https://commons.wikimedia.org/wiki/File:Dog_and_cat,_Arco,_Madeira.jpg) | Gerda Arendt | CC0 |

## 注意

- sin の実験は、仕組みを見るための小さなモデルです。図1は説明のために係数を手で決めたもので、学習の結果ではありません。
- Grad-CAM のヒートマップは、最後の畳み込み層（元の画像の 1/32 の解像度）から作っているので粗く、モデルの判断を完全に説明するものではありません。
- 単語の足し算は、慣例に従って式に使った3つの単語を答えの候補から除いています。除かない場合の結果も `word_arithmetic.json` の `raw` に記録しています。
