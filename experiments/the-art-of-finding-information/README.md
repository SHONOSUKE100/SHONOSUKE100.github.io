# 図版の生成スクリプト

記事「情報を探すということ ― 図書館からB+Tree、ベクトル検索まで」（`src/content/writings/ja/the-art-of-finding-information.md`、英語版は `src/content/writings/the-art-of-finding-information.md`）の図12枚を作るスクリプトです。実験やベンチマークは含みません。

| ファイル | 中身 |
| --- | --- |
| `figures.py` | 図12枚を SVG で出力する。日本語版は `public/images/writings/the-art-of-finding-information/`、英語版は同じ場所の `en/` |

| 図 | ファイル | 内容 |
| --- | --- | --- |
| 1 | `access-paths.svg` | 同じ資料群への5つのアクセス経路 |
| 2 | `index-and-buffer-pool.svg` | Index と Buffer Pool の関係 |
| 3 | `hash-index.svg` | Hash Index と衝突 |
| 4 | `bplus-tree.svg` | B+Tree の探索経路と範囲検索 |
| 5 | `skip-list.svg` | Skip List の探索経路 |
| 6 | `radix-tree.svg` | Trie と Radix Tree |
| 7 | `inverted-index.svg` | 転置インデックスと Posting List の積集合 |
| 8 | `vector-search.svg` | IVF と HNSW の模式図 |
| 9 | `recall-at-k.svg` | Recall@k の定義と例 |
| 10 | `index-selection.svg` | インデックス選択の2段階 |
| 11 | `btree-vs-brin.svg` | B-tree と BRIN が持つ情報の違い |
| 12 | `layers.svg` | 情報へのアクセスの4つの層 |

## 実行

標準ライブラリだけで動きます。

```sh
python3 experiments/the-art-of-finding-information/figures.py
```

図はすべて模式図です。ただし、図の主張が配置の都合で崩れないよう、次の点はスクリプトの中で計算し、`assert` で確かめています。

- B+Tree の区切りキーが、各子ノードのキーの範囲と矛盾しないこと
- 転置インデックスの右側と積集合の結果が、左側の「本 → 語」の対応から導かれること
- IVF のセルが各セントロイドへの最近傍で決まるボロノイ分割であり、真の最近傍が調べないセルにあること
- HNSW の各層で貪欲に近づく探索が、全ノードの中の真の最近傍に着くこと
- BRIN の図で、条件に重なる要約の範囲が1つだけであること

乱数の種は固定しているので、何度実行しても同じ図になります。
