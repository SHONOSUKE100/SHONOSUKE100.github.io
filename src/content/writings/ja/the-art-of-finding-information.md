---
title: "情報を探すということ ― 図書館からB+Tree、ベクトル検索まで"
locale: ja
description: "膨大な情報の中から、必要な情報をどう見つけるのか。図書館の目録や本の索引から、B+Tree、転置インデックス、ベクトル検索までを、情報の性質と探索のトレードオフという共通の視点で考える。"
publishedAt: 2026-12-12
category: "engineering-systems"
tags: ["database", "indexing", "information-retrieval"]
draft: false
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

探索の手間はキーの数ではなく、キーの長さ k で決まる（O(k)）。メモリ効率はキーの分布と節点の表し方に左右され、子の数に応じて節点の形を切り替える Adaptive Radix Tree（ART）のような発展形もある（Leis et al., 2013）。なお、前方一致は B+Tree でも扱える。PostgreSQL では `LIKE 'data%'` に B-tree を使えるが、C ロケール以外では `text_pattern_ops` などの演算子クラスが必要になる。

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

表の右端の列を一般化したのが、Athanassoulis らの論文 Designing Access Methods: The RUM Conjecture（2016）だ。アクセス方式のコストを、**Read**（必要なデータのために余分に読む量）、**Update**（1回の更新で実際に書き換える量）、**Memory**（元データに加えて持つ補助データの量）の3つで捉え、このうち2つに上限を設けると、残る1つに下げられない下限が生じる、と予想した。ただし、これは名前どおり予想（Conjecture）で、証明された法則ではない。設計のトレードオフを考える枠組みとして使うのがよいと思う。

近似近傍探索には、さらに **Accuracy**（精度）の軸がある。これは原論文にはなく、この記事で加えたものだ。同順位などの扱いを省くと、Recall@k は次のように書ける。

![Recall@k は、厳密な上位 k 件と近似検索の上位 k 件の両方に入った件数を k で割ったもの。k = 5 の例では共通する4件で、Recall@5 = 4 / 5 = 0.8](/images/writings/the-art-of-finding-information/recall-at-k.svg)

*図9：Recall@k の定義と例。順位の入れ替わりは数えない*

これは情報検索の Recall とは別物だ。ANN の Recall@k は厳密な距離計算の結果にどれだけ近いかを測り、情報検索の Recall は本当に関連する資料をどれだけ取り出せたかを測る。インデックスが厳密な近傍を完璧に返しても、それが人にとって役立つとは限らない。Embedding の質と、インデックスの探索性能は、別の層の問題である。

## 実際のデータベースではどう選ぶのか

ここまでの話を、インデックスを選ぶ手順にまとめてみる。私は2段階で考えるのがよいと思う。

![第一段階で検索要求から候補を絞り、第二段階で RUM、精度、データ、ワークロードをもとに、作らないことも含めて決める](/images/writings/the-art-of-finding-information/index-selection.svg)

*図10：インデックス選択の2段階。この記事のための整理*

**第一段階では、検索要求から候補を絞る。** PostgreSQL なら、完全一致は B-tree か Hash、範囲や順序は B-tree か BRIN、前方一致は演算子クラスを指定した B-tree、全文検索や JSONB の包含は GIN、近傍検索は HNSW・IVFFlat・厳密な探索になる。範囲検索が要るのに Hash は選べない。必要な検索ができることが前提で、コストの比較はそのあとだ。なお、Skip List や ART は、RocksDB の MemTable のような DBMS 内部の部品だ。

**第二段階では、残った候補を Read・Update・Memory と、近似検索なら Accuracy で比べる。** ただし、どの軸がどれだけ重いかは、データの件数・分布・物理配置と、検索と更新の頻度、選択率で決まる。RUM は比べる軸を与えてくれるが、答えはワークロードが決める。以下、4つの比較で見てみる。

### Case A：B-tree か Hash か

ISBN や会員 ID の完全一致では、PostgreSQL の第一候補は B-tree だ。範囲検索や並べ替えにも使え、一意制約を作れるのも B-tree だけである。Hash が比較対象になるのは、完全一致しか要らないと分かっている場合だ。Hash Index はキーではなく4バイトのハッシュ値だけを持つので、URL や UUID のような長いキーでは B-tree よりかなり小さくなりうる、と公式文書は説明している。一方で、単一列にしか作れず、一意性の検査もできない。

期待 O(1) という計算量だけで、Hash のほうが速いとは言えない。B-tree も根に近いページは Buffer Pool に残りやすく、数ページで葉に着く。実際の差は、インデックスの大きさ、メモリに載る割合、衝突やバケット分割の手間で決まり、自分のデータで測るまで分からない。

MySQL の InnoDB では前提が違う。テーブル自体が主キーの B-tree（クラスタ化インデックス）で、セカンダリインデックスは主キーの値を持つ。通常のインデックスの `USING` 句で HASH を使えるのは MEMORY などのエンジンで、InnoDB が対応するのは BTREE だ（FULLTEXT と SPATIAL は別の種類として作る）。Adaptive Hash Index は InnoDB が内部で自動的に作るもので、8.4 では既定で無効である。

### Case B：B-tree か BRIN か

貸出履歴やアクセスログのように、時刻順に追記され続ける大きなテーブルを、期間で絞って検索する場合を考える。

![12ページの貸出履歴で 3/6〜3/7 を探す。B-tree は行ごとのエントリから2ページだけを指し、BRIN は4ページごとの最小値と最大値から4ページを読んで再検査する。並びと値の相関がないと、すべてのページを読む](/images/writings/the-art-of-finding-information/btree-vs-brin.svg)

*図11：B-tree と BRIN が持つ情報の違い。ページ数と範囲は説明用の値*

B-tree は1行ごとに「キー → 行の位置」を持ち、条件に合う行を直接指せる。BRIN は、連続するページの範囲ごとに最小値と最大値のような要約しか持たない。範囲の大きさは `pages_per_range` で決まり（既定は128ページ）、小さくするほど要約は細かく、インデックスは大きくなる。

```sql
CREATE INDEX ON loans USING brin (loaned_at);  -- 必要なら WITH (pages_per_range = 32)
```

BRIN はとても小さく、追記で更新する量も少ない。その代わり、条件に重なる範囲のページはすべて読み、行を再検査する。Memory を大きく減らして Read を少し払う、RUM の分かりやすい例だ。この取引が割に合うのは、値と物理的な並びが相関しているときに限られる。並びが崩れると、どの範囲も広くなり、ほとんどのページを読むことになる。

### Case C：GIN か、インデックスなしか

本の説明文の全文検索や、JSONB の属性の包含検索を考える。検索が頻繁なら、GIN は全行を読んで照合する Sequential Scan より読み取りを大きく減らせる。代わりに更新のコストを払う。PostgreSQL の文書も、GIN の更新は転置インデックスの性質上遅くなりがちだと書いている。

その対策が `fastupdate` だ。新しい項目をいったん未整列の pending list に入れ、VACUUM や自動 ANALYZE のとき、または `gin_pending_list_limit` を超えたときに、まとめて本体に移す。更新は速くなるが、検索は pending list も走査するので、溜まるほど遅くなる。応答時間をそろえたいなら fastupdate を切る。同じ更新コストを、いつ払うかを選んでいるわけだ。

```sql
CREATE INDEX ON books USING gin (to_tsvector('english', description)) WITH (fastupdate = off);
```

検索がめったになく、更新が非常に多いなら、インデックスを作らないのも正当な選択だ。

### Case D：HNSW か IVFFlat か、厳密な探索か

RAG で大量の文書から質問に近いものを探す場合を考える。RAG 自体はインデックスではなく、検索した外部の情報を LLM に渡して回答を作らせる仕組みだ。ここで選ぶのは、その検索の部分である。

pgvector の README は、HNSW を速度と Recall のバランスに優れるが、構築が遅くメモリを多く使うもの、IVFFlat を構築が速く省メモリだが、そのバランスで劣るものと説明している。HNSW は挿入のたびにグラフに辺を張り、構築時の `ef_construction` を上げるほど Recall は上がり、挿入は遅くなる。これは一般的な傾向で、どちらが良いかは自分のデータで Recall と速度を測って決めるしかない。

文書が少ないなら、インデックスなしの厳密な探索で十分なこともある。属性で候補が大きく減る場合も同じだ。例えば言語の条件で対象が数千件になるなら、その列の B-tree で絞ってから厳密に距離を計算すれば、近似による取りこぼしもない。pgvector の README も、まずフィルタの列にインデックスを作ることを勧めている。

```sql
CREATE EXTENSION IF NOT EXISTS vector;                                 -- pgvector
CREATE INDEX ON documents USING hnsw (embedding vector_cosine_ops);    -- 近似検索用
CREATE INDEX ON documents (lang);                                      -- 絞り込み用
SELECT id FROM documents WHERE lang = 'ja' ORDER BY embedding <=> $1 LIMIT 10;
```

どちらのインデックスを使うかはオプティマイザが選ぶ。実際の選択と、Buffer Pool から何ページ読んだかは、`EXPLAIN (ANALYZE, BUFFERS)` で確かめられる。

### 同じ種類のインデックスでも設計は変わる

種類を決めたあとにも、選択は残る。

- **複合インデックス**：(member_id, loaned_at) のように複数の列で作る。B-tree では、先頭の列に条件があるときに最もよく効く。
- **カバリングインデックス**：`INCLUDE` で列を足し、テーブル本体を読まずに答える（index-only scan）。インデックスは大きくなり、更新の多い表では効果が薄い。
- **部分インデックス**：条件に合う行だけに作る。
- **作らない**：小さな表や、大部分の行を読む検索では、オプティマイザも Sequential Scan を選ぶ。

部分インデックスは、整理する対象を絞って Update と Memory を抑える例だ。図書館が毎日調べるのは、まだ返却されていない貸出だけかもしれない。

```sql
CREATE INDEX ON loans (due_date) WHERE returned_at IS NULL;  -- 未返却の貸出だけ
```

返却済みの記録が何百万件あっても、インデックスに入るのは貸出中の分だけになる。ただし、このインデックスが使われるのは、クエリの条件が `returned_at IS NULL` を含む場合に限られる。

## 情報へのアクセスを設計する

図書館の話に戻ろう。同じ本の集まりでも、ISBN で特定したいのか、出版年で絞りたいのか、キーワードで探したいのか、内容の近い本がほしいのかで、必要な整理は違った。これを4つの層に分けてみる。

![上から Information Need、Knowledge Representation、Retrieval Model、Access Method の4層と、似た本を探す例](/images/writings/the-art-of-finding-information/layers.svg)

*図12：情報へのアクセスの4つの層。この記事のための整理で、標準的な分類ではない*

似た本がほしいという **Information Need** があり、本を Embedding で表し（**Knowledge Representation**）、コサイン類似度での k-NN を基準にし（**Retrieval Model**）、それを HNSW で実行する（**Access Method**）。インデックスは出発点ではなく、この順で決まる選択肢の最後にある。

表現の層にも選択肢がある。図書館の統制語彙やシソーラスは、異なる表記や関連する主題を結びつける。オントロジーは概念と関係と制約を形式的に表し、Embedding は学習で情報をベクトル空間に写して距離で類似を扱う。これらは補い合えるが同じものではなく、どれもそれ自体はインデックスではない。キーワード検索、構造化された条件、ベクトル検索、知識グラフを組み合わせる Hybrid Search や RAG については、今後考えてみたい。

情報を保存することと、情報を見つけられるようにすることは、別の問題だ。インデックスを設計するとは、何を探したいのかを考え、その探索に必要な情報を、合った構造で前もって持っておくことでもある。情報の整理に唯一の正解がないように、どんな状況でも最適なインデックスもない。

### 参考文献

- CMU, [15-445/645 Intro to Database Systems, Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html). Lecture #07 [Hash Tables](https://15445.courses.cs.cmu.edu/fall2025/slides/07-hashtables.pdf), #08 [Indexes & Filters I](https://15445.courses.cs.cmu.edu/fall2025/slides/08-indexes1.pdf), #09 [Indexes & Filters II](https://15445.courses.cs.cmu.edu/fall2025/slides/09-indexes2.pdf).
- Pat Riva, Patrick Le Bœuf, Maja Žumer. [IFLA Library Reference Model: A Conceptual Model for Bibliographic Information](https://repository.ifla.org/handle/20.500.14598/40). IFLA, 2017（2017年12月改訂版）.
- 国立国会図書館, [Web NDL Authorities](https://id.ndl.go.jp/auth/ndla/).
- W3C, [SKOS Simple Knowledge Organization System Primer](https://www.w3.org/TR/skos-primer/), 2009. [OWL 2 Web Ontology Language Document Overview](https://www.w3.org/TR/owl-overview/).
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
