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

表の右端の列を一般化したのが、Athanassoulis らの論文 Designing Access Methods: The RUM Conjecture（2016）だ。アクセス方式のコストを、**Read**（必要なデータのために余分に読む量）、**Update**（1回の更新で実際に書き換える量）、**Memory**（元データに加えて持つ補助データの量）の3つで捉え、このうち2つに上限を設けると、残る1つに下げられない下限が生じる、と予想した。

読み取りを速くするために補助的な情報を持てば、その置き場所と、更新のたびに直す手間が要る。ただし、これは名前どおり予想（Conjecture）で、証明された法則ではない。設計のトレードオフを考える枠組みとして使うのがよいと思う。

近似近傍探索には、さらに **精度** の軸がある。これは原論文にはなく、この記事で加えたものだ。同順位などの扱いを省くと、Recall@k は次のように書ける。

```text
Recall@k = |厳密な上位 k 件 ∩ 近似検索の上位 k 件| / k
```

これは情報検索の Recall とは別物だ。ANN の Recall@k は厳密な距離計算の結果にどれだけ近いかを測り、情報検索の Recall は本当に関連する資料をどれだけ取り出せたかを測る。インデックスが厳密な近傍を完璧に返しても、それが人にとって役立つとは限らない。Embedding の質と、インデックスの探索性能は、別の層の問題である。

だからインデックスの評価では、計算量のほかに、検索条件と選択率、読み取りと更新の頻度、キーの型と分布、CPU キャッシュ・メモリ・ストレージ I/O、必要な精度を見る必要がある。

## 実際のデータベースではどう選ぶのか

データ構造としてできることと、DBMS でユーザーが選べるアクセス方式は同じではない。

**PostgreSQL 17** には6種類のインデックスがある。B-tree は既定で、完全一致・範囲・並べ替えに使え、一意制約を作れるのも B-tree だけだ。Hash は `=` だけ。GIN は配列や全文検索、JSONB のように複数の要素を含む値のための転置インデックスだ。補足として、BRIN はブロックの範囲ごとに値の要約だけを持ち、値が物理的な並びと相関する大きなテーブルで小さく済む。GiST と SP-GiST は特定の構造ではなく、演算子クラスでさまざまな探索構造を実装する枠組みで、SP-GiST は Radix Tree や四分木なども表せる。

**MySQL の InnoDB** では、テーブル自体が主キーの B-tree（クラスタ化インデックス）で、葉に行データが入る。セカンダリインデックスは主キーの値を持ち、そこから行をたどる。PostgreSQL の B-tree がヒープ上の行の位置を指すのとは配置が違う。InnoDB の Adaptive Hash Index は、よく使われる B-tree のページに InnoDB が自動で作るもので、ユーザーが作る Hash Index ではない。InnoDB で指定できる種類は BTREE だけだ。

**RocksDB** は LSM-Tree 系のストレージエンジンで、書き込みを受けるメモリ上の MemTable の既定の実装が Skip List だ。Skip List は RocksDB 全体ではなく、その部品の1つである。

**pgvector** は PostgreSQL の拡張で、インデックスがなければ厳密な探索を行い、近似インデックスとして HNSW と IVFFlat を作れる。README によれば、HNSW は速度と Recall のバランスで優れるが、構築が遅くメモリを多く使う。IVFFlat は構築が速く省メモリだが、そのバランスでは劣り、データを入れてから作る必要がある。どちらかが常に優れるわけではなく、小さなデータや厳密さが要る場面では厳密な探索も選択肢だ。検索の範囲と精度は `hnsw.ef_search` や `ivfflat.probes` で調整できる。専用のベクトルデータベースの Qdrant もベクトルのインデックスに HNSW を使う。Faiss はベクトル検索のライブラリで、DBMS ではない。

| 検索の要求 | 第一候補 | 注意点 |
| --- | --- | --- |
| ISBN の完全一致 | B-tree / Hash | 範囲検索や一意制約も要るか |
| 出版日の範囲検索 | B-tree | 選択率 |
| 時系列順に追記される大きな表 | BRIN | 物理的な並びとの相関 |
| 書名の前方一致 | B-tree（演算子クラス）/ Radix 系 | 照合順序 |
| 本文のキーワード検索 | 転置インデックス / GIN | トークン化、言語設定 |
| 内容が似た本 | HNSW / IVFFlat | Recall、メモリ、構築時間 |
| メモリ上での順序付きの更新 | Skip List / ART | 局所性、並行性 |
| 小さな表、多くの行を返す検索 | Scan | インデックスが効くとは限らない |

Skip List や ART は主に DBMS の内部で使われ、ユーザーが直接選ぶものではない。また、インデックスがあっても、表の大部分を読むなら、オプティマイザは順に読む Sequential Scan を選ぶことがある。

仮想的な電子図書館の `books` テーブルで、PostgreSQL での候補を並べてみる。pgvector を導入済みで、`embedding` の次元数は埋め込みモデルに合わせる前提だ。

```sql
CREATE EXTENSION IF NOT EXISTS vector;  -- pgvector（データベースごとに1回）

CREATE TABLE books (
  id           bigint PRIMARY KEY,
  isbn         text NOT NULL,
  title        text NOT NULL,
  published_at date,
  description  text,
  embedding    vector(768)
);

-- 以下は独立した候補で、すべてを作ることを勧めるものではない
CREATE INDEX ON books (published_at);                                   -- 範囲検索・並べ替え
CREATE INDEX ON books USING hash (isbn);                                -- 完全一致だけでよい場合
CREATE INDEX ON books (title text_pattern_ops);                         -- C ロケール以外での前方一致
CREATE INDEX ON books USING gin (to_tsvector('english', description));  -- 英語の全文検索
CREATE INDEX ON books USING hnsw (embedding vector_cosine_ops);         -- コサイン距離での類似検索
```

全文検索のインデックスは、クエリでも `to_tsvector('english', description) @@ to_tsquery('english', 'index & database')` と同じ式と言語設定を使ったときに使われる。類似検索は `ORDER BY embedding <=> $1 LIMIT 10` の形だ。どのインデックスが使われ、Buffer Pool から何ページ読んだかは `EXPLAIN (ANALYZE, BUFFERS)` で確かめられる。

## 情報へのアクセスを設計する

図書館の話に戻ろう。同じ本の集まりでも、ISBN で特定したいのか、出版年で絞りたいのか、キーワードで探したいのか、内容の近い本がほしいのかで、必要な整理は違った。これを4つの層に分けてみる。

![上から Information Need、Knowledge Representation、Retrieval Model、Access Method の4層と、似た本を探す例](/images/writings/the-art-of-finding-information/layers.svg)

*図9：情報へのアクセスの4つの層。この記事のための整理で、標準的な分類ではない*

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
- PostgreSQL 17, [Index Types](https://www.postgresql.org/docs/17/indexes-types.html), [Operator Classes and Operator Families](https://www.postgresql.org/docs/17/indexes-opclass.html), [Preferred Index Types for Text Search](https://www.postgresql.org/docs/17/textsearch-indexes.html).
- MySQL 8.4, [Clustered and Secondary Indexes](https://dev.mysql.com/doc/refman/8.4/en/innodb-index-types.html), [Adaptive Hash Index](https://dev.mysql.com/doc/refman/8.4/en/innodb-adaptive-hash.html), [CREATE INDEX](https://dev.mysql.com/doc/refman/8.4/en/create-index.html).
- RocksDB Wiki, [MemTable](https://github.com/facebook/rocksdb/wiki/MemTable).
- [pgvector](https://github.com/pgvector/pgvector).
- Qdrant, [Indexing](https://qdrant.tech/documentation/concepts/indexing/).

図版はすべて、リポジトリの [生成スクリプト](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/the-art-of-finding-information) で作った模式図である。
