# 式で書けないものを、機械はどう見ているのか：実験コード

記事「式で書けないものを、機械はどう見ているのか ― 猫の顔、ニューロンが好む模様、自然の質感」（`src/content/writings/ja/learning-without-formulas.md`、英語版は `src/content/writings/learning-without-formulas.md`）で使った実験です。どれも ImageNet で学習済みのモデル（torchvision の重み）を使い、モデル自体の学習はしていません。

| ファイル | 中身 |
| --- | --- |
| `gradcam.py` | ResNet-50（`IMAGENET1K_V1`）で Grad-CAM を計算し、猫の写真の図（図1〜3）を出力する |
| `gradcam_results.txt` | `gradcam.py` が表示した予測結果 |
| `feature_vis.py` | GoogLeNet（`IMAGENET1K_V1`）のチャンネルと出力クラスが反応する画像をノイズから描かせ、図4〜6 と `feature_vis.json` を出力する |
| `texture.py` | スペクトル、学習前の VGG-19、学習済みの VGG-19（`IMAGENET1K_V1`）の3つの方法で質感を描き直し、ResNet-50（`IMAGENET1K_V2`）の特徴で評価する。図7・8 と `texture.json` を出力する |

図は `public/images/writings/learning-without-formulas/` に出力されます。図には文字が入っていないので、英語版の記事も同じ画像を使っています。

## 実行

Apple M4 Pro の Mac、Python 3.12 で、PyTorch 2.15.0、torchvision 0.29.2、NumPy 2.5.5、Pillow 13.0.0 を使いました。Apple Silicon の GPU（MPS）が使えれば使い、なければ CPU で動きます。

```sh
python3 gradcam.py /path/to/photos       # 1分以内
python3 feature_vis.py                   # 約4分
python3 texture.py /path/to/textures     # 約12分
```

- `feature_vis.py` は、各層から4つのチャンネルを乱数（種 0）で選び、2つの乱数の種で描かせます。inception5a の 676番のチャンネルは出力が最初から 0 で、何も描けませんでした（記事にも記載）。
- `texture.py` は、各方法を3つの乱数の種で実行します。2回実行して、評価の値が小数第3位まで一致することを確かめました。ただし MPS での計算は完全には決定的でないため、環境によって少し変わることがあります。

## 写真

すべて Wikimedia Commons のパブリックドメインまたは CC0 の写真です。幅 1,024 ピクセルの縮小版を取得し、下の表のファイル名で保存してください。

### 猫の写真（`gradcam.py`）

| ファイル名 | 元の写真 | 作者 | ライセンス |
| --- | --- | --- | --- |
| `Brown_tabby_cat_2018_G1.jpg` | [Brown tabby cat 2018 G1](https://commons.wikimedia.org/wiki/File:Brown_tabby_cat_2018_G1.jpg) | George Chernilevsky | パブリックドメイン |
| `Domestic_cat_2011_G02.jpg` | [Domestic cat 2011 G02](https://commons.wikimedia.org/wiki/File:Domestic_cat_2011_G02.jpg) | George Chernilevsky | パブリックドメイン |
| `Siamese_Cat_Andreas_LischkaPixabay.jpg` | [Siamese-Cat Andreas-LischkaPixabay](https://commons.wikimedia.org/wiki/File:Siamese-Cat_Andreas-LischkaPixabay.jpg) | webandi | CC0 |
| `Tabby_Cat_at_a_Cat_Cafe__Taipei_.jpg` | [Tabby Cat at a Cat Cafe (Taipei)](https://commons.wikimedia.org/wiki/File:Tabby_Cat_at_a_Cat_Cafe_(Taipei).jpg) | Battlesnake1 | CC0 |
| `Dog_and_cat__Arco__Madeira.jpg` | [Dog and cat, Arco, Madeira](https://commons.wikimedia.org/wiki/File:Dog_and_cat,_Arco,_Madeira.jpg) | Gerda Arendt | CC0 |

### 質感の写真（`texture.py`）

| ファイル名 | 元の写真 | 作者 | ライセンス |
| --- | --- | --- | --- |
| `Pine_tree_bark_texture.jpg` | [Pine tree bark texture](https://commons.wikimedia.org/wiki/File:Pine_tree_bark_texture.jpg) | Titus Tscharntke | パブリックドメイン |
| `Green_healthy_seamless_vegetation_leaves_foliage_dense_bush_hedge_texture.jpg` | [Green healthy seamless vegetation leaves foliage dense bush hedge texture](https://commons.wikimedia.org/wiki/File:Green_healthy_seamless_vegetation_leaves_foliage_dense_bush_hedge_texture.jpg) | Sisters.seamless | CC0 |
| `Ripples_in_Calm_Water_at_Lake_Mead__e082fea3-1c90-4bf1-b543-00d8348e5c69_.jpg` | [Ripples in Calm Water at Lake Mead](https://commons.wikimedia.org/wiki/File:Ripples_in_Calm_Water_at_Lake_Mead_(e082fea3-1c90-4bf1-b543-00d8348e5c69).jpg) | Andrew Cattoir (Lake Mead National Recreation Area) | パブリックドメイン |
| `Apis_florea_nest_closeup2.jpg` | [Apis florea nest closeup2](https://commons.wikimedia.org/wiki/File:Apis_florea_nest_closeup2.jpg) | Sean.hoyland | パブリックドメイン |
| `Moss_and_lichen_tileable.jpg` | [Moss and lichen tileable](https://commons.wikimedia.org/wiki/File:Moss_and_lichen_tileable.jpg) | Coyau | パブリックドメイン |

写真そのものはリポジトリに含めていません（`textures/` は `.gitignore` で除外）。

## 注意

- Grad-CAM のヒートマップは、最後の畳み込み層（元の画像の 1/32 の解像度）から作っているので粗く、モデルの判断を完全に説明するものではありません。
- 特徴の可視化の見た目は、周波数での表現や、ずらし・拡大縮小・回転といった正則化の工夫に強く左右されます。
- 質感の評価は、別のモデル（ResNet-50）の特徴の分布の距離です。人が見て本物らしいかどうかを測ったものではありません。水面の写真は場所によって様子が大きく変わるので、「同じ写真の別の場所」との比較はあまり当てになりません。
