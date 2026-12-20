---
title: "情報を探すということ ― 図書館からB+Tree、ベクトル検索まで"
locale: ja
description: "膨大な情報の中から、必要な情報をどう見つけるのか。図書館の目録や本の索引から、B+Tree、転置インデックス、ベクトル検索までを、情報の性質と探索のトレードオフという共通の視点で考える。"
publishedAt: 2026-12-12
category: "engineering-systems"
tags: ["database", "indexing", "information-retrieval"]
draft: false
coverId: "tree-search"
---

## 情報を探すということ

CMU の 15-445/645 で BusTub の B+Tree 実装課題に取り組んだあと、データ構造より手前の問いが気になった。

**膨大な情報の中から必要なものを見つけるために、何を前もって整理しておけばよいのか。**

図書館に何百万冊の本があっても、すべての棚を見て回る人はいない。ISBN が分かれば目録で1冊を特定し、著者なら名前順にたどり、テーマなら主題の分類から棚に向かう。本の巻末索引を使えば、目的の語が出てくるページに直接飛べる。

![同じ資料群に、ISBN、著者、主題、キーワード、類似という5つの経路でたどり着ける様子](/images/writings/the-art-of-finding-information/access-paths.svg)

*図1：同じ資料群への、5つの探し方*

図書館情報学は、この整理を **分類**（資料を体系に沿って分ける）、**目録作成**（著者や書名など、資料を識別する情報を記述する）、**索引作業**（語や主題からのアクセス点を作る）、**典拠コントロール**（表記ゆれや同名異人を整理し、アクセス点をそろえる）として扱ってきた。図書館の概念モデル IFLA LRM は、利用者のタスクに、基準を決めて資料を集める **Find** と、資料どうしの関係をたどって見つける **Explore** を挙げている。

[前回の記事](/ja/writing/buffer-pool-arc/)では、限られたメモリにどのページを残すかを考えた。Buffer Pool は、必要なページを読むコストを下げる。今回の Index は、その手前で、目的のデータを得るために読むページの数を減らす。

![クエリが Index をたどって Page ID 42 を得て、Buffer Pool にそのページがあるかを確かめる。Index のページも Buffer Pool から読まれる](/images/writings/the-art-of-finding-information/index-and-buffer-pool.svg)

*図2：Index と Buffer Pool。Index をたどる途中で読むページも Buffer Pool を経由する*

両者は組み合わせて働く。インデックスもページの集まりなので、たどる途中のページは Buffer Pool にキャッシュされる。

アクセスを速くするには、将来どんな探し方をされるかを考え、それに合う整理を選ぶ必要がある。データベースはそれをどう形にしているのだろうか。

## 情報の性質と探索の方法

CMU の講義（Lecture 07〜09）で扱われた7つのデータ構造を、探索に使う情報の性質で5つに分けてみる。この分け方は説明のための私の整理で、学術的な標準の分類ではない。

### 等価性：Hash Index

ISBN で1冊だけを探すとき、ほかの本との前後関係はいらない。Hash Index は、ハッシュ関数でキーから置き場所（slot）を直接計算する。ハッシュ関数がキーをうまく散らし、表が混みすぎていなければ、完全一致の検索は平均 O(1) だ。

![3つの ISBN がハッシュ関数で slot に割り当てられ、2つが slot 5 で衝突して、1つが slot 6 に入る様子](/images/writings/the-art-of-finding-information/hash-index.svg)

*図3：Hash Index。ハッシュ値は説明用で、slot の並びはキーの大小と関係がない*

異なるキーが同じ場所に当たる衝突は避けられないので、slot にはキーも保存して一致を確かめる。衝突の処理には、隣の slot を探す Linear Probing や、表を分割して広げる Extendible Hashing などがあり、衝突が偏れば最悪 O(n) になる。そして、ハッシュ値はキーの大小を反映しないので、範囲検索や順序どおりの走査には使えない。完全一致しか要らないなら、順序を保つ手間は払わなくてよい、という割り切りだ。

### 順序：B+Tree と Skip List

著者名を五十音順にたどる、2020〜2025年の本をまとめて探す。こうした検索では、キーの大小関係が手がかりになる。

**B+Tree** は、キーの順序を保ち、すべての葉が同じ深さにそろう多分木だ。内部ノードは **区切りキー** だけを持ち、k 個のキーで k+1 個の子のどれに進むかを決める。キーと値は葉にあり、葉どうしは順につながっている。

![根の区切りキー 31、内部ノードの 12・20 と 40・52、6つの葉からなる B+Tree。key = 20 の探索経路と、葉を右へたどる範囲検索](/images/writings/the-art-of-finding-information/bplus-tree.svg)

*図4：B+Tree。区切りキーで子を選んで葉まで下り、範囲検索では葉のリンクを右へたどる*

B+Tree はページを前提にした構造だ。1ノードを1ページに合わせると数百のキーが入るので、木はとても低くなる。仮に子を300持てるなら、3段で 300³ ＝ 約2,700万通りに絞り込める。範囲検索では、開始位置まで一度下りれば、あとは葉を右へたどるだけでよい。その代わり、挿入で葉があふれれば分割し、削除で空きすぎれば再配分や併合をして、形を保ち続ける必要がある。

**Skip List** は、ソート済みの連結リストに、要素を間引いた層を確率的に重ねる（Pugh, 1990）。上の層で大きく進み、行き過ぎる手前で下りる。検索と挿入は期待 O(log n) で、平衡化の処理はいらない。

![3層の Skip List で、L2 で 20 まで進み、L1、L0 と下りて 24 に着く探索経路](/images/writings/the-art-of-finding-information/skip-list.svg)

*図5：Skip List。上の層ほど要素が少なく、探索は右か下にだけ進む*

どちらも O(log n) だが、同じ速さになるとは限らない。B+Tree は1ページに詰めたキーを1回の読み込みでまとめて比べる。一般的な Skip List はノードをポインタでつなぐので、たどるたびにメモリ上の別の場所に飛び、ポインタの分の空間も要る。CMU の講義でも、Skip List はキャッシュやディスクと相性が悪く、主にメモリ上で使われると説明されている。

### 共通構造：Trie と Radix Tree

書名の最初の数文字から候補を出したいときは、キーの中身の構造が使える。Trie はキーを文字の並びとして先頭から1つずつたどる木で、database、data engineering、data science は先頭の data を共有する。**Radix Tree** は、分岐のない節点の連なりを1本の辺にまとめる。

![Trie では d・a・t・a の4つの節点を3つのキーが共有する。Radix Tree ではそれを data という1本の辺にまとめ、base、engineering、science に分かれる](/images/writings/the-art-of-finding-information/radix-tree.svg)

*図6：Trie と Radix Tree。共通の接頭辞を共有し、分岐のない経路はまとめる*

探索の手間はキーの数ではなく、キーの長さ k で決まる（O(k)）。メモリ効率はキーの分布と節点の表し方に左右され、子の数に応じて節点の形を切り替える Adaptive Radix Tree（ART）のような発展形もある（Leis et al., 2013）。なお、前方一致は B+Tree でも扱える。data で始まるキーは、順序の上で1つの連続した範囲になるからだ。

### 所属関係：転置インデックス

ある主題の本を探すときに知りたいのは、「この語を含むのはどの本か」だ。ふつうは本から語へという向きで記録される対応を、転置インデックスは逆にする。

![本から語への対応を転置して、語から本への Posting List を作る。database と machine learning の積集合で Book B が残る](/images/writings/the-art-of-finding-information/inverted-index.svg)

*図7：転置インデックス。本の巻末索引も「語 → 場所」の対応である*

語ごとの本のリストを **Posting List** と呼ぶ。database と machine learning の両方を含む本は、2つの Posting List の積集合で B だと分かる。巻末索引とまったく同じ形で、CMU の講義資料によれば、転置インデックスはもともと concordance と呼ばれ、起源は13世紀にさかのぼる。全文検索では、文章を語に分けるトークン化や、正規化、ランキングも重要になる。

コストは一定ではない。よく出る語ほど Posting List は長く、積集合の手間も増える。文書を更新すれば、含まれる語すべての Posting List を直す必要がある。

### 類似性：IVF と HNSW

キーワードは分からないが、手元の本と内容が近い本がほしい。ここでは、情報の **表現** と **インデックス** を分けて考える。Embedding は情報を、意味の近いものが近くに来るベクトルとして表す技術だ。IVF や HNSW は、そのベクトルから近いものを効率よく探す技術で、意味を理解するわけではない。

すべてのベクトルとの距離を計算する厳密な近傍探索は正確だが、件数に比例して遅くなる。そこで、少しの取りこぼしを許す近似近傍探索（ANN）が使われる。

![上の IVF では空間を5つのセルに分け、クエリに近い2つのセルだけを調べる。最も近い点が調べないセルにあると見落とす。下の HNSW では、疎な上の層から密な下の層へと貪欲に近づく](/images/writings/the-art-of-finding-information/vector-search.svg)

*図8：IVF と HNSW の模式図（実際の埋め込みではない）。HNSW は簡略化して、各層で最も近い隣へ1歩ずつ進む様子を示した*

**IVF** は、ベクトルをクラスタリングして空間をセルに分け、セントロイドごとに属するベクトルのリストを持つ。この対応自体が転置インデックスだ。検索ではクエリに近いセルだけを調べる。調べるセルを増やせば取りこぼしは減り、コストは増える。図8のように、一番近い点が隣のセルにあれば見落とす。図書館の分類に似ているが、主題分類が人の定義した知識の体系なのに対し、IVF のセルは距離に基づくクラスタリングの結果で、データの分布に依存する。

**HNSW** は、ベクトルどうしの近傍関係をグラフとして持つ（Malkov and Yashunin）。疎な上の層で大まかに近づき、密な下の層で絞り込む。参考文献をたどって本を見つけるのに似ているが、辺は引用や知識グラフの関係ではなく、ベクトル空間で近いという関係にすぎない。論文は対数的なスケーリングを示しているが、データやパラメータに依存し、常に O(log n) が保証されるわけではない。主なコストは構築時間とメモリだ。

### 5つの原理のまとめ

| 利用する性質 | 手法 | 得意な検索 | 主な代償 |
| --- | --- | --- | --- |
| 等価性 | Hash | 完全一致 | 順序を失う、衝突処理 |
| 順序 | B+Tree | 一致・範囲・順序付き走査 | 分割・併合による構造の維持 |
| 順序 | Skip List | 一致・範囲（主にメモリ上） | ポインタのオーバーヘッド、局所性 |
| 共通構造 | Radix Tree | 一致・前方一致 | キーの分布と節点の表現への依存 |
| 所属関係 | 転置インデックス | 語による検索・集合演算 | Posting List の更新と大きさ |
| 類似性 | IVF | 近似近傍検索 | クラスタリング、取りこぼし |
| 類似性 | HNSW | 近似近傍検索 | メモリ、構築時間 |

同じ講義で扱われる Bloom Filter などのフィルタは、「確実に存在しない」ことを安く判定して候補を除外する補助的な構造で、データの場所を教えるインデックスとは役割が違う。


## 探索を速くすることの代償

まとめの表の右端には、どの方式にも「主な代償」が並んでいた。なぜ、代償なしに速く探せるようにはならないのだろうか。図書館で考えてみる。

目録を作らない図書館では、本を探すたびにすべての棚を見て回るしかない。その代わり、新しい本が届いても棚に置くだけで済み、目録の置き場所もいらない。反対に、1冊ごとに目録カードを作れば、探すときはカードを引いて目当ての本に直行できる。ただし、本が届くたびにカードを書いて正しい位置に差し込む手間がかかり、本の数だけカードを置く場所も要る。

その中間のやり方もある。棚ごとに「この棚は2019〜2021年の本」と、範囲だけを書いておくのだ。探すときは、条件に重なる棚を端から端まで見ることになる。しかし、新しい本が来ても範囲を少し広げる程度で済み、書いておくものは棚の数だけで足りる。

![整理しない、1冊ずつ目録を作る、棚ごとに範囲だけを書くという3つのやり方を、探すときに見る量、本が増えたときの手間、目録の置き場所で比べた表](/images/writings/the-art-of-finding-information/library-tradeoff.svg)

*図9：図書館の3つのやり方と、それぞれのコスト。棒の長さは大小の目安*

データベースでも事情は同じで、3つのやり方は、全件を読む走査、行ごとのインデックス（B+Tree など）、ページの範囲ごとの要約（一般にゾーンマップと呼ばれる）にあたる。3つのコストに名前をつけておこう。

- **Read**：探すときに、目的のデータのほかにどれだけ読むか
- **Update**：データを1件変えたとき、整理を保つためにどれだけ書き直すか
- **Memory**：元のデータとは別に、整理のための情報をどれだけ持つか

図9では、どのやり方もどこかのコストが大きい。Athanassoulis らは論文 Designing Access Methods: The RUM Conjecture（2016）で、この関係を一般化した。3つのうち2つに上限を設けると、残る1つには下げられない下限が生じる、という予想だ。名前どおり予想（Conjecture）で、証明された法則ではないが、設計のトレードオフを考える枠組みとして役に立つ。

前の章の方式も、この3つで読み直せる。Hash は順序を捨てることで、完全一致の Read を小さくした。B+Tree は順序を保つために、分割や併合という Update を払う。転置インデックスは、文書を1つ直すたびに多くの Posting List を書き直す。HNSW は、グラフの辺を持つために Memory を使う。

### 4つ目の軸：正確さ

似たものを探す場合には、もう1つの軸が加わる。似た本を探すときに、手元の本と同じ分類の棚だけを見れば速い。しかし、内容は近いのに別の分類に置かれた本は見落とす。図8で IVF が隣のセルの点を見落としたのと同じことだ。近似近傍探索は、こうした見落としを少し許す代わりに Read を減らしている。

そこで、見落としの少なさを **Accuracy**（正確さ）として4つ目の軸にする。これは原論文にはなく、この記事で加えたものだ。よく使われる指標が Recall@k で、同順位などの扱いを省くと次のように書ける。

![Recall@k は、厳密な上位 k 件と近似検索の上位 k 件の両方に入った件数を k で割ったもの。k = 5 の例では共通する4件で、Recall@5 = 4 / 5 = 0.8](/images/writings/the-art-of-finding-information/recall-at-k.svg)

*図10：Recall@k の定義と例。順位の入れ替わりは数えない*

これは情報検索の Recall とは別物だ。ANN の Recall@k は厳密な距離計算の結果にどれだけ近いかを測り、情報検索の Recall は本当に関連する資料をどれだけ取り出せたかを測る。インデックスが厳密な近傍を完璧に返しても、それが人にとって役立つとは限らない。Embedding の質と、インデックスの探索性能は、別の層の問題である。

## インデックスをどう選ぶのか

ここまでの話を、インデックスを選ぶ手順にまとめてみる。私は2段階で考えるのがよいと思う。

![第一段階で検索要求から候補を絞り、第二段階で RUM、精度、データ、ワークロードをもとに、作らないことも含めて決める](/images/writings/the-art-of-finding-information/index-selection.svg)

*図11：インデックス選択の2段階。この記事のための整理*

**第一段階では、検索要求から候補を絞る。** 完全一致なら Hash か B+Tree、範囲や順序なら B+Tree か範囲の要約、前方一致なら B+Tree か Radix Tree、語や包含なら転置インデックス、似たものなら HNSW・IVF・厳密な探索が候補になる。範囲検索が要るのに Hash は選べない。必要な検索ができることが前提で、コストの比較はそのあとだ。

**第二段階では、残った候補を Read・Update・Memory と、近似検索なら Accuracy で比べる。** ただし、どの軸がどれだけ重いかは、データの件数・分布・物理的な並びと、検索と更新の頻度、選択率（条件に合う行の割合）で決まる。RUM は比べる軸を与えてくれるが、答えはワークロードが決める。以下、よくある4つの場面で見てみる。

### Case A：完全一致だけなら Hash か

会員 ID で1人を引く、という検索を考える。Hash の平均 O(1) は B+Tree の O(log n) より有利に見えるが、実際の差は計算量ほどには開かない。B+Tree は数段で葉に着き、根に近いノードはよく使われるのでメモリに残りやすい。差を決めるのは、インデックスの大きさ、そのうちメモリに載る割合、衝突の処理の手間で、自分のデータで測るまで分からない。

一方で、B+Tree は範囲検索や並べ替えにも使え、あとから要件が増えても対応できる。Hash が比べる対象になるのは、完全一致しか要らないと分かっているときだ。キーの代わりに固定長のハッシュ値だけを持つ実装なら、URL や UUID のような長いキーでインデックスを小さくできる。

**目安：** まず B+Tree。完全一致しか使わないことが確かで、キーが長くメモリが厳しいときに Hash を比べる。

### Case B：行ごとの索引か、範囲の要約か

貸出履歴やアクセスログのように、時刻順に追記され続ける大きな表を、期間で絞って検索する場合を考える。

![12ページの貸出履歴で 3/6〜3/7 を探す。行ごとの索引は2ページだけを指し、範囲の要約は4ページごとの最小値と最大値から4ページを読んで再検査する。並びと値の相関がないと、すべてのページを読む](/images/writings/the-art-of-finding-information/row-index-vs-summary.svg)

*図12：行ごとの索引と、範囲の要約が持つ情報の違い。ページ数と範囲は説明用の値*

B+Tree は1行ごとに「キー → 行の位置」を持ち、条件に合う行を直接指せる。範囲の要約は、連続するページの範囲ごとに最小値と最大値しか持たない。そのためとても小さく、追記で書き直す量も少ない。その代わり、条件に重なる範囲のページはすべて読み、行を1つずつ確かめ直す。図9の「棚ごとの要約」と同じく、Memory を大きく減らして Read を少し払う取引だ。

この取引が成り立つのは、値と物理的な並びが揃っているときに限られる。図書館で、本が年順に並んでいなければ、どの棚の範囲も「1990〜2025年」のように広くなり、結局すべての棚を見ることになる。

**目安：** 追記順に並ぶ大きな履歴を広めの期間でまとめて読むなら、範囲の要約。少数の行をピンポイントで引くなら、または並びと値が無関係なら、B+Tree。

### Case C：転置インデックスか、作らないか

本の説明文に含まれる語や、属性の包含で検索する場合を考える。検索が頻繁なら、転置インデックスは全件を読んで照合するより、読む量を大きく減らせる。代わりに更新のコストを払う。文書を1つ追加すると、含まれる語すべての Posting List を書き直すからだ。

そこで多くの実装は、新しい分をいったん別の場所にためておき、あとでまとめて本体に反映する。更新は速くなるが、検索のたびにためた分も見るので、ためるほど遅くなる。払う更新コストは同じで、それを今払うか、あとでまとめて払うかを選んでいる。

**目安：** 検索が多いなら転置インデックス。応答時間をそろえたいなら、まとめて反映する仕組みを控える。検索がめったになく、更新が非常に多いなら、作らないのも正当な選択だ。

### Case D：HNSW か IVF か、厳密な探索か

RAG で、大量の文書から質問に近いものを探す場合を考える。RAG 自体はインデックスではなく、検索した外部の情報を LLM に渡して回答を作らせる仕組みだ。ここで選ぶのは、その検索の部分である。

HNSW は、グラフをたどることで、少ない距離計算でも高い Recall を出しやすい。その代わり辺を持つ分のメモリを使い、挿入のたびに辺を張るので、構築に時間がかかる。IVF は、セルごとのリストを持つだけなので、構築が速く、メモリも少なくて済む。ただし Recall は調べるセルの数に左右され、セルは作った時点のデータの分布で決まる。どちらも一般的な傾向で、どちらが良いかは自分のデータで Recall と速度を測って決めるしかない。

文書が少ないなら、インデックスなしの厳密な探索で十分なこともある。属性で候補が大きく減る場合も同じだ。例えば言語の条件で対象が数千件になるなら、その列の B+Tree で絞ってから厳密に距離を計算すれば、近似による見落としもない。

**目安：** 大量のデータで速度と Recall を両立したいなら HNSW、構築の速さやメモリを優先するなら IVF。件数が少ないか、属性で十分に絞れるなら、厳密な探索。

### 同じ種類のインデックスでも設計は変わる

種類を決めたあとにも、選択は残る。

- **複合インデックス**：(会員 ID, 貸出日) のように複数の列で作る。B+Tree では、先頭の列に条件があるときに最もよく効く。著者順のカード目録で、同じ著者の中を書名順に並べるのと同じで、書名だけでは引けない。
- **カバリングインデックス**：検索結果に要る列もインデックスに入れておき、テーブル本体を読まずに答える。カードに請求記号まで書いておけば、目録だけで用が済むのに似ている。インデックスは大きくなり、更新も増える。
- **部分インデックス**：条件に合う行だけに作る。例えば、図書館が毎日調べるのがまだ返却されていない貸出だけなら、その行だけを索引に入れればよい。返却済みの記録が何百万件あっても、索引には貸出中の分しか入らず、Update と Memory を抑えられる。ただし、検索の条件が「未返却」を含むときにしか使えない。
- **作らない**：小さな表や、大部分の行を読む検索では、インデックスをたどるより全件を読むほうが速い。

## 実際のデータベースでは

ここまで、方式の一般的な名前で話してきた。実際の DBMS では、名前や制約が少しずつ違う。この記事で触れた範囲で対応をまとめておく。

**PostgreSQL 17**

- `btree`：既定のインデックスで、一意制約を作れるのはこれだけ。前方一致の `LIKE 'data%'` に使うには、C ロケール以外では `text_pattern_ops` などの演算子クラスが要る。
- `hash`：キーではなく4バイトのハッシュ値だけを持つので、長いキーでは B-tree よりかなり小さくなりうる。単一列にしか作れず、一意性の検査もできない。
- `brin`：範囲の要約。範囲の大きさは `pages_per_range` で決まり、既定は128ページ。
- `gin`：転置インデックス。全文検索や JSONB の包含に使う。新しい項目をためておく仕組みが `fastupdate` で、ためた pending list は VACUUM や自動 ANALYZE のとき、または `gin_pending_list_limit` を超えたときに本体へ移る。
- 複合インデックス、`INCLUDE` によるカバリングインデックス（index-only scan）、`WHERE` 付きの部分インデックスを作れる。どのインデックスが選ばれ、何ページ読んだかは `EXPLAIN (ANALYZE, BUFFERS)` で確かめられる。

**pgvector**：PostgreSQL に `hnsw` と `ivfflat` を加える拡張。README は、HNSW を速度と Recall のバランスに優れるが構築が遅くメモリを多く使うもの、IVFFlat を構築が速く省メモリだがそのバランスで劣るものと説明している。HNSW の `ef_construction` は構築時の、`hnsw.ef_search` は検索時の候補の数で、大きいほど Recall は上がり遅くなる。IVFFlat で調べるセルの数は `ivfflat.probes` だ。README は、まずフィルタに使う列にインデックスを作ることも勧めている。

**MySQL 8.4（InnoDB）**：テーブル自体が主キーの B-tree（クラスタ化インデックス）で、図書館が本そのものを請求記号順に並べるのにあたる。セカンダリインデックスは主キーの値を持つ。通常のインデックスの `USING` 句で HASH を使えるのは MEMORY などのエンジンで、InnoDB が対応するのは BTREE だ（FULLTEXT と SPATIAL は別の種類として作る）。Adaptive Hash Index は InnoDB が内部で自動的に作るもので、8.4 では既定で無効である。

**その他**：Skip List は RocksDB の MemTable の既定の実装だ。ART のような Radix Tree は、主にメモリ上で動く DBMS の内部で使われる。ベクトル検索専用のデータベースでは、Qdrant が HNSW を使っている。

```sql
CREATE INDEX ON loans USING brin (loaned_at);                    -- 範囲の要約
CREATE INDEX ON loans (due_date) WHERE returned_at IS NULL;      -- 未返却の貸出だけ
CREATE INDEX ON books USING gin (to_tsvector('english', description)) WITH (fastupdate = off);
CREATE INDEX ON documents USING hnsw (embedding vector_cosine_ops);  -- pgvector
```

## 情報へのアクセスを設計する

図書館の話に戻ろう。ここまでに出てきたインデックスの多くには、図書館に同じ役割の道具があった。

| 図書館情報学 | 前もって整えておくもの | データベースでは |
| --- | --- | --- |
| 目録作成 | 書名・著者・ISBN など、資料を識別する記述 | どの列を持ち、何をキーにするか |
| 典拠コントロール | 表記ゆれや同名異人をそろえたアクセス点 | キーの正規化（照合順序、語の正規化） |
| 著者順・書名順の目録 | 順に並べたアクセス点 | B+Tree |
| 書架の配列 | 本そのものの並び | テーブルの物理的な並び、範囲の要約 |
| 件名索引・巻末索引 | 語から資料への対応 | 転置インデックス |
| 分類 | 主題による区画 | IVF のセル（人が定めた体系ではない） |
| 参考文献・関連資料 | 資料どうしのつながり | HNSW のグラフ（辺は距離の近さ） |

対応を並べると、図書館も同じトレードオフの中にいることが分かる。目録の種類を増やせば探し方は増えるが、新しい本のたびに書くカードも増える。インデックスを増やすと書き込みが重くなるのと同じだ。書架の配列は1通りしか選べないので、年順の棚を作れば、著者で探すには目録が要る。テーブルの物理的な並びが1通りしかないのと同じで、範囲の要約はこの並びに頼っている。

典拠コントロールは、インデックスより手前で効く。「村上春樹」と「Murakami, Haruki」が別のキーとして記録されていれば、どれほど速いインデックスでも片方しか見つからない。インデックスが見つけられるのは、キーとして同じになったものだけだ。データベースでは、照合順序や全文検索の語の正規化がこの役割を担う。

こうして見ると、インデックスを選ぶ前に決めることがいくつかある。それを4つの層に分けてみる。

![4つの探し方について、Information Need、Representation、Retrieval Model、Access Method の4層と、図書館で同じ役割の道具を並べた表](/images/writings/the-art-of-finding-information/layers.svg)

*図13：情報へのアクセスの4つの層と、図書館での対応。この記事のための整理で、標準的な分類ではない*

2020〜2025年の本がほしい、という **Information Need** を例にとる。まず、本を出版年という属性で表しておく（**Representation**）。図書館で言えば、目録作成で出版年を記述することだ。次に、出版年が範囲に入れば一致とみなす（**Retrieval Model**）。最後に、それを B+Tree で速く実行する（**Access Method**）。出版年が記録されていなければ、どんなインデックスも役に立たない。似た本を探す場合も同じ順で、Embedding で表し、cosine の k-NN を基準にし、HNSW で実行する。インデックスは出発点ではなく、この順で決まる選択の最後にある。

IFLA LRM の言葉で言えば、図13の左の3列は基準を決めて資料を集める Find に、右端の列は資料どうしの関係をたどる Explore に近い。語・属性・類似を組み合わせる Hybrid Search や RAG は、この表の複数の列を組み合わせることでもある。これについては今後考えてみたい。

情報を保存することと、情報を見つけられるようにすることは、別の問題だ。インデックスを設計するとは、何を探したいのかを考え、その探索に必要な情報を、合った構造で前もって持っておくことでもある。図書館が何世紀もかけて目録や索引を整えてきたように、どんな状況でも最適な整理はない。

### 参考文献

- CMU, [15-445/645 Intro to Database Systems, Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html). Lecture #07 [Hash Tables](https://15445.courses.cs.cmu.edu/fall2025/slides/07-hashtables.pdf), #08 [Indexes & Filters I](https://15445.courses.cs.cmu.edu/fall2025/slides/08-indexes1.pdf), #09 [Indexes & Filters II](https://15445.courses.cs.cmu.edu/fall2025/slides/09-indexes2.pdf).
- Pat Riva, Patrick Le Bœuf, Maja Žumer. [IFLA Library Reference Model: A Conceptual Model for Bibliographic Information](https://repository.ifla.org/handle/20.500.14598/40). IFLA, 2017（2017年12月改訂版）.
- 国立国会図書館, [Web NDL Authorities](https://id.ndl.go.jp/auth/ndla/).
- Christopher D. Manning, Prabhakar Raghavan, Hinrich Schütze. [Introduction to Information Retrieval](https://nlp.stanford.edu/IR-book/). Cambridge University Press, 2008.
- Manos Athanassoulis, Michael S. Kester, Lukas M. Maas, Radu Stoica, Stratos Idreos, Anastasia Ailamaki, Mark Callaghan. "[Designing Access Methods: The RUM Conjecture](https://openproceedings.org/2016/conf/edbt/paper-12.pdf)." EDBT, 2016.
- William Pugh. "Skip Lists: A Probabilistic Alternative to Balanced Trees." Communications of the ACM, 33(6), 1990.
- Viktor Leis, Alfons Kemper, Thomas Neumann. "The Adaptive Radix Tree: ARTful Indexing for Main-Memory Databases." ICDE, 2013.
- Yu. A. Malkov, D. A. Yashunin. "[Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs](https://arxiv.org/abs/1603.09320)." IEEE TPAMI, 2020.
- PostgreSQL 17, [Index Types](https://www.postgresql.org/docs/17/indexes-types.html), [Multicolumn Indexes](https://www.postgresql.org/docs/17/indexes-multicolumn.html), [Partial Indexes](https://www.postgresql.org/docs/17/indexes-partial.html), [Index-Only Scans and Covering Indexes](https://www.postgresql.org/docs/17/indexes-index-only-scans.html), [Operator Classes and Operator Families](https://www.postgresql.org/docs/17/indexes-opclass.html), [Preferred Index Types for Text Search](https://www.postgresql.org/docs/17/textsearch-indexes.html), [Hash Indexes](https://www.postgresql.org/docs/17/hash-index.html), [BRIN Indexes](https://www.postgresql.org/docs/17/brin.html), [GIN Indexes](https://www.postgresql.org/docs/17/gin.html).
- MySQL 8.4, [Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html), [Adaptive Hash Index](https://dev.mysql.com/doc/refman/8.4/en/innodb-adaptive-hash.html), [CREATE INDEX](https://dev.mysql.com/doc/refman/8.4/en/create-index.html), [innodb_adaptive_hash_index](https://dev.mysql.com/doc/refman/8.4/en/innodb-parameters.html#sysvar_innodb_adaptive_hash_index).
- RocksDB Wiki, [MemTable](https://github.com/facebook/rocksdb/wiki/MemTable).
- [pgvector](https://github.com/pgvector/pgvector).
- Qdrant, [Indexing](https://qdrant.tech/documentation/concepts/indexing/).

図版はすべて、リポジトリの [生成スクリプト](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/the-art-of-finding-information) で作った模式図である。
