---
title: "キャッシュミスの先に何があるのか ― Lakebase のストレージ設計を読み解く"
locale: ja
description: "ローカルディスクを手放した Postgres は、なぜ遅くならずに済むのか。ストレージ分離、WAL、ページの再構築をたどり、簡易的なページストアを Python で作り、本物の Neon でも確かめる。"
publishedAt: 2026-12-02
category: "engineering-systems"
tags: ["database", "storage", "cache"]
draft: false
coverId: "lakebase-layers"
---

## はじめに

以前、[LRU と LFU と ARC、ヒット率で勝つのはどれか](/ja/writing/buffer-pool-arc/) という記事で、キャッシュの置換方式を実装して比べた。限られたメモリにどのページを残しておけばよいか、という話だ。

その後、[Data + AI World Tour Tokyo 2026](/ja/writing/data-ai-world-tour-tokyo-2026/) で、Databricks が提供する Postgres である Lakebase の話を聞いた。Lakebase は計算とストレージを分離していて、データを永続化する先として S3 のようなオブジェクトストレージを使っている。

これを聞いて、少し不思議に思った。CMU のデータベースの講義では、ディスクへのアクセスをいかに減らすかという話が何度も出てくる。それなのに Lakebase は、ローカルのディスクよりもさらにアクセスの遅いストレージを、あえて土台に選んでいる。

前の記事で考えたのは、キャッシュに何を残すかだった。そこで今回は一歩先に進んで、キャッシュに欲しいページがなかったときに何が起きるのかを、Lakebase の設計を手がかりに考えてみたい。

先に結論を書いておく。

> データを永続化する場所と、データを高速に読み出す場所は、同じである必要はない。ただし、両者を分離するには、キャッシュだけではなく、書き込みとページの保存方法まで考え直す必要がある。

なお、Lakebase には LTAP（行指向と列指向の統合）という話題もあるが、この記事ではその土台にあたる OLTP のストレージに話を絞る。

## データベースは普段、どこからデータを読んでいるのか

まずは、普通の Postgres がどうやってデータを読んでいるかを確認しておく。

Postgres は、テーブルやインデックスをページという固定サイズの単位で管理している。標準のページサイズは 8 KB だ。必要なページがメモリ上のバッファプール（Postgres では `shared_buffers`）にあれば、ディスクまで読みに行く必要はない。

ただし、一般的な Postgres はバッファプールだけに頼っているわけではなく、OS のページキャッシュも併せて使っている。読み込みの経路を簡略化すると、次のようになる。

```text
Query Executor
    ↓
Shared Buffers      ← Postgres が管理
    ↓ miss
OS Page Cache       ← OS が管理
    ↓ miss
Data File (SSD)
```

このとき、1回の読み出しにかかる平均時間はヒット率で決まる。前回の記事では、メモリからの読み出しを 0.1 µs、SSD からの読み出しを 100 µs と仮定した。ヒット率を h とすると、平均時間は次の式で表せる。

```text
平均時間 = h × T_hit ＋ (1 − h) × T_miss
```

では、ミスしたときの読み出し先が 100 µs の SSD ではなく、10 ms かかるリモートストレージだったらどうなるか。ヒット率が同じ 99% でも、平均は約 1.1 µs から約 100.1 µs まで跳ね上がる。数字は説明のための仮定で、Postgres や Lakebase で計測した値ではないが、言いたいことは伝わると思う。

つまり、手前にキャッシュがあるからといって、その先のストレージが遅くてもかまわないわけではない。

## なぜ、それでもストレージを分離したいのか

それでも Lakebase がストレージを分離するのは、それに見合うメリットがあるからだ。その話に入る前に、Lakebase が何のためのデータベースかを確認しておく。

Lakebase は、アプリケーション向けの OLTP データベースだ。注文を登録する、ユーザー情報を取得する、分析基盤で計算した推薦結果をアプリに返す、といった処理に使う。大量のデータを走査する分析エンジンを置き換えるためのものではない。

こうした用途でストレージの分離が何を変えるのか、Read Replica を例に考えてみる。

1 TB のデータベースがあり、書き込みは十分にさばけているが、読み込みのリクエストが増えてきたとする。そこで、読み込みを担当するサーバーを2台増やしたい。

従来の Postgres の物理レプリケーションでは、Replica がそれぞれ自分のデータファイルを持ち、Primary から受け取った WAL を適用していく。欲しかったのは読み込み用の CPU とメモリだけなのに、データファイルのコピーまで用意しなければならない。

![従来の物理レプリケーションと共有ストレージ型の比較](/images/writings/lakebase-storage/replicas.svg)

*図1：1 TB のデータベースに Read Replica を2台追加する場合の概念図。ストレージ内部の耐障害性のための複製や履歴などは含まない。*

一方、Lakebase では永続ストレージが Compute から独立したサービスになっている。新しい Compute を起動し、同じストレージから必要なページを取ってくるだけで、データ全体をコピーすることなく読み込みの能力を増やせる。この設計の詳細は、[Databricks の Read Replica に関する記事](https://www.databricks.com/blog/rethinking-read-replicas-lakebase-architecture) にまとまっている。

Compute がデータを抱えていないので、同じ考え方でほかの操作も簡単になる。使われていない Compute を止めておく（Scale-to-Zero）ことも、故障した Compute を別のマシンで起動し直すこともできる。さらに、ストレージが過去の履歴を参照できれば、ある時点から新しいデータベースを枝分かれさせる Branching も実現できる。

ただし、誤解しやすい点が2つある。1つは、ここでいう分散が、1つの SQL を複数の Compute に分けて実行するという意味ではないことだ。Read Replica は、別々のクエリを別々の Compute に振り分けるための仕組みにすぎない。もう1つは、Replica を増やしても、Primary が受け持つ書き込みの能力は増えないことだ。

また、ストレージと計算を分けること自体は、Lakebase だけの発想ではない。通常の Postgres でも、EBS のようなネットワーク越しのブロックストレージを使えば、Compute を入れ替えることはできる。Lakebase が違うのは、単に物理的に分けるだけでなく、ページのバージョンを扱うデータベース専用のストレージ層を用意しているところだ。

なぜ専用のストレージ層が必要なのか。それは、オブジェクトストレージをそのままディスクの代わりに使おうとすると、うまくいかないからだ。

## ローカルディスクを S3 に置き換えるだけではうまくいかない

ローカルのファイルシステムなら、ファイルの中の好きな位置を読み書きできる。たとえば 8 KB のページを並べたファイルで、あるページの部分だけを書き換えることもできる。

ところが、通常のオブジェクトストレージはこうした部分的な上書きを前提としたブロックデバイスではない。Range GET で一部だけを読むことはできても、更新するときは基本的にオブジェクトを丸ごと作り直すか置き換えることになる。しかも、どのアクセスもネットワークを経由する。

| | ローカル SSD 上のファイル | オブジェクトストレージ |
| --- | --- | --- |
| アクセス | ローカル I/O | ネットワーク経由 |
| 小さな範囲の書き換え | 可能 | 通常のオブジェクトは不可 |
| 容量・耐久性 | マシンと構成に依存 | ストレージサービスが提供 |

だから、Postgres のデータファイルをそのまま S3 に置くわけにはいかない。データベースから見た読み書きのやり方そのものを変える必要がある。

そこで Lakebase は、読み込みと書き込みを非対称に扱う。

- 書き込み：ページを書き換える代わりに、変更のログを送る。
- 読み込み：「ある時点のこのページ」を要求する。

まずは書き込みの側から見ていこう。

## 書き込みを WAL として扱う

### WAL はなぜ必要なのか

変更のログを送るという考え方は、実は Lakebase が新しく考えたものではない。Postgres はもともと WAL というログを使っている。なぜログが必要なのかから確認しておきたい。

バッファプールのページを書き換えると、メモリ上のページとストレージ上のページの内容が一時的に食い違う。このようなページを dirty page と呼ぶ。

たとえば、残高 1000 のレコードを 1500 に変更したとする。変更したページがメモリ上にしかないうちにクラッシュすれば、その変更は失われてしまう。

これを防ぐ素直な方法は、コミットのたびに変更したページをすべてディスクに書き込むことだ。しかし、それでは複数のページへのランダム I/O が毎回発生するうえ、複数のページをまとめて原子的に更新する仕組みも別に必要になる。

そこで Postgres は WAL（Write-Ahead Logging）を使う。変更を復元するためのログを記録し、データページを永続化する前に、そのページに対応する WAL を必ず先に永続化する。通常の同期コミットでは、コミットレコードまでの WAL が永続化された時点で成功を返せるので、データページ自体をコミット時に書き出す必要はない。

もしクラッシュしても、ログを適用し直せば、データファイルに反映されていなかった変更を復元できる。この処理を Redo と呼ぶ。さらに、WAL は追記していくだけなので、変更されたページを1つずつ書き出すよりも I/O をまとめやすい。

ちなみに、WAL に記録されるのは SQL 文そのものではなく、ページやトランザクションに対するバイナリの変更記録だ。WAL の中の位置は LSN（Log Sequence Number）で表す。本物の LSN はログ上のバイト位置だが、以下では簡単のため整数で書く。

### Safekeeper と Pageserver

Lakebase は、この WAL の書き込み先を変えている。Compute が生成した WAL をローカルのディスクに書く代わりに、Safekeeper というサービスに送るのだ。Safekeeper は複数台あり、その過半数（quorum）が WAL を受け取ったと応答すれば、コミットは完了する。

これで書き込みの耐久性は確保できた。しかし、WAL を保存しただけではクエリは処理できない。Postgres の実行エンジンが欲しいのはログの一覧ではなく、8 KB のページだからだ。

そこで、WAL を受け取って、要求された時点のページを組み立てる Pageserver という仕組みが置かれている。全体の関係は次のようになる。

![LakebaseのCompute、Safekeeper、Pageserver、Object Storageの関係](/images/writings/lakebase-storage/architecture.svg)

*図2：Lakebase の読み書きの経路。Safekeeper からの WAL 転送や長期ストレージへの書き出しは、コミットの応答とは独立して進む。*

この構成のおかげで、コミットのたびにオブジェクトストレージへの書き込みを待つ必要はない。とはいえ、Safekeeper とのネットワーク通信や、過半数の応答を待つコストは残る。ローカルの SSD に同期するだけの構成と比べれば、その分の遅延は覚悟しなければならない。

このあたりは、[Postgres の WAL の公式ドキュメント](https://www.postgresql.org/docs/current/wal-intro.html) と [Object Storage + WAL](https://www.databricks.com/blog/object-storage-wal-lakebase-postgres-agentic-era) を参考にした。

## ページはどうやって再構築されるのか

書き込みはログとして受け取れるようになった。では、読み込みのときに、そのログからどうやってページを組み立てるのか。ここからが、いちばん気になっていた Pageserver の中身だ。

### Image Layer と Delta Layer

WAL は、変更が起きた順に並んでいる。Page A が変更され、次に Page B、そしてまた Page A、という具合に、いろいろなページの変更が混ざっている。

これではページ単位で読み出しにくいので、ログをページごとに引けるようにしておく必要がある。そのために Pageserver は、データを Page Key と LSN で識別し、主に2種類のファイルで管理している。

| ファイル | 保存するもの |
| --- | --- |
| Image Layer | あるキー範囲の、特定の LSN における完全なページの状態 |
| Delta Layer | キー範囲と LSN 範囲に含まれる変更記録（WAL やページイメージ） |

具体的な例で考えてみる。Page A の値が、LSN 100 で 1000 になり、その後 110 で +500、130 で +300、160 で +200 と変化したとしよう。もし LSN 140 の時点で新しい Image を作っておけば、LSN 170 の状態を求められたときに、その Image に 160 の変更を1つ適用するだけで済む。

![ImageとDeltaによるページの再構築](/images/writings/lakebase-storage/reconstruction.svg)

*図3：Image を基点に Delta を適用する例。数値の加算は説明のための表現で、実際はページの物理的な変更を再適用する。*

つまり、`GetPage(PageKey, LSN)` がやっているのは、指定された LSN から過去へさかのぼって必要な履歴を集め、基点となる Image に行き当たったら、集めた変更を古い順に適用していく、という処理だ。

ここで Image と Delta の役割分担が見えてくる。変更が小さいなら、毎回ページ全体を保存するより Delta として保存した方が容量を節約できる。ただし Delta ばかりになると、読み出しのたびに大量の変更を適用しなければならない。その手間を抑えるために、ときどき Image を作っておくわけだ。

### なぜ LSM-tree なのか

では、これらのファイルはどのように作られ、整理されていくのか。ここで、CMU の講義で学んだ Log-Structured Storage を思い出した。既存のファイルをランダムに書き換える代わりに、変更を新しいファイルに追記していき、あとからまとめて整理する、という設計だ。Pageserver も、これと似た考え方をとっている。

Pageserver は受け取った WAL をためておき、ある程度の量になったら新しい Delta Layer として書き出す（Flush）。一度作った Layer File は、原則として書き換えない。だからこそ、部分的な上書きが苦手なオブジェクトストレージとも相性がよい。

ただし、Flush されたファイルが増え続けると、あるページの履歴を探すために多くのファイルを見て回ることになる。そこで、Compaction によってファイルをキー範囲ごとに分け直す。

![LSN順に生成されたDelta Layerをキー範囲ごとに再編成する](/images/writings/lakebase-storage/compaction.svg)

*図4：Compaction の概念図。左の3つのファイルがそれぞれ A〜C を含む場合、右のようにキー範囲で分け直せば A を探す候補が減る。実際の区切りはファイルの大きさなどに依存する。*

この図では、Page A の履歴を探すときに見るファイルが3つから1つに減っている。ただし、Delta の個数そのものは変わっていない点に注意したい。読むファイルの数を減らすのが Compaction で、適用する変更の数を減らすのが Image の生成だ。両者は別の問題を解いている。

| 処理 | 主に削減するもの |
| --- | --- |
| Delta Compaction | 読み出し時に参照するファイル数（Read Amplification） |
| Image の生成 | ページの再構築に必要な Redo の量 |

また、どんな Layer が存在するかは Layer Map が管理していて、読み出しのときはここから目的の Page Key と LSN を含む Layer を探す。なお、ここでの LSM-tree はストレージ上の履歴を管理するためのもので、SQL の検索に使われる B-tree を置き換えるわけではない。

より詳しいファイルのライフサイクルやキー範囲の扱いは、Neon が公開している [Pageserver Storage Design](https://github.com/neondatabase/neon/blob/main/docs/pageserver-storage.md) に書かれている。ただ、この資料には過去の設計も含まれているので、ここでは基本的な考え方だけを紹介した。

## 実験：Image はどのくらいの頻度で作るべきか

ここまで読むと、1つ疑問が湧いてくる。Image は、頻繁に作れば作るほどよいのだろうか。Image を増やせば読み出しは楽になるが、そのぶん保存するデータは増えるはずだ。そこで、簡易的なページストアを Python で作り、Image を作る頻度によって保存量と読み出しの手間がどう変わるかを調べてみた。

### 実験のしかけ

8 KB のページを1つ用意し、ランダムに選んだ8バイトの領域を書き換える操作を 4,096 回行う。そのあと、LSN 0〜4096 から一様に選んだ時点のページを 1,024 回読み出す。乱数のシードは 20261202 に固定した。

比べる方式は次のとおりだ。公平に比べるため、どの方式でも任意の過去のバージョンを読み出せることを条件にした。現在のページだけを上書きしていく方式は、保存量こそ小さいものの過去の状態を取り出せないので、比較から外している。

| 方式 | 保存するデータ |
| --- | --- |
| Image only | 更新のたびにページ全体を保存 |
| Delta only | 初期 Image と全変更記録 |
| Image + Delta | 全変更記録に加え、16 / 64 / 256 / 1024 更新ごとに Image を保存 |

データの大きさは、Image を LSN 8 バイトとページ本体を合わせた 8,200 バイト、Delta を LSN 8 バイト、オフセット 4 バイト、書き換えるデータ 8 バイトを合わせた 20 バイトとした。実際の Postgres の WAL の形式とは異なる。

読み出し処理の中心は、次のとおりだ。

```python
from bisect import bisect_right

# VersionStore.get_page の中心部分（簡略化）
i = bisect_right(self.image_lsns, lsn) - 1
base = self.image_lsns[i]
page = bytearray(self.images[i][IMAGE_HEADER.size:])

for record in self.deltas[base:lsn]:
    redo(page, record)
```

要求された LSN 以前で最も新しい Image を二分探索で見つけ、そこから先の変更を順に適用している。コード全体は [pageserver.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/lakebase-pageserver/pageserver.py) に置いた。あくまで連続した整数を LSN とする1ページだけのモデルで、実際の Pageserver の Layer Map やファイル I/O、並行処理、PostgreSQL の WAL Redo を再現したものではない。

実装が正しいことは、すべてのバージョンを持っておく別の参照実装と比べて確かめた。6つの方式それぞれで、1,024 回のランダムな読み出しに加え、最初と最新の状態や Image の境界でも、結果がバイト単位で一致している。

### 結果①：保存容量

まずは保存容量から見ていく。

![方式とImage生成間隔による保存容量の違い](/images/writings/lakebase-storage/storage-cost.svg)

*図5：保持するバイナリデータの総バイト数。横軸は対数目盛。Python のオブジェクトの管理領域、ファイルのメタデータ、圧縮は含めていない。*

| 方式 | 保存量 (MiB) | 平均 Redo 数 | p99 Redo 数 |
| --- | ---: | ---: | ---: |
| Image only | 32.04 | 0 | 0 |
| Image + Delta (16) | 2.09 | 7.48 | 15 |
| Image + Delta (64) | 0.59 | 31.43 | 63 |
| Image + Delta (256) | 0.21 | 129.37 | 253 |
| Image + Delta (1024) | 0.12 | 521.87 | 1007 |
| Delta only | 0.09 | 2076.87 | 4051 |

*表：実行結果。p99 は nearest-rank 法で算出した。元データは [results.csv](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/lakebase-pageserver/results.csv)。*

更新のたびに Image を作ると、約 32 MiB が必要になった。これに対して、64 回に1回だけ Image を作るようにすると、約 0.59 MiB で済む。およそ 1/55 だ。

差がここまで開く理由は単純で、8バイトの変更を記録する Delta が 20 バイトなのに対し、Image は 8,200 バイトもあるからだ。小さな変更のたびにページ全体を保存するのは、それだけ無駄が大きい。

### 結果②：読み出しに必要な Redo

一方で、Image を減らすと読み出しの手間が増える。読み出し1回あたりに適用した Delta の数を比べたのが次の図だ。

![方式とImage生成間隔による平均およびp99のRedo回数の違い](/images/writings/lakebase-storage/replay-cost.svg)

*図6：履歴読み出し1回あたりの Redo レコード数。横軸は対数目盛で、Image only は常に 0 件。*

保存量が最も小さかった Delta only は、ランダムな時点のページを読むのに、平均で約 2,077 件もの Delta を適用する必要があった。これが、64 更新ごとに Image を作る方式では平均約 31 件まで減る。Redo の回数でいえば、およそ 1/66 だ。

この関係は、簡単な式でも説明できる。更新回数を N、Image を作る間隔を k、Image の大きさを P バイト、Delta の大きさを D バイトとすると、Image + Delta の保存量は次のようになる。

```text
保持量 S(k) = (1 + ⌊N ÷ k⌋) × P ＋ N × D
```

また、読み出す時点が各区間の中で一様にばらつくなら、Redo の回数は平均でおよそ (k − 1) ÷ 2、最大で k − 1 になる。実験で観測した平均が理論値と少しずれているのは、読み出しの回数が有限だからだ。

まとめると、Image を増やすほど読むときの仕事は減るが、そのぶん保存量が増え、Image を作るための書き込みや計算のコストもかかる。結局これは、**どれだけのページをあらかじめ組み立てておき、どれだけの仕事を読み出し時に残すか**という設計上の選択だといえる。

ただし、この実験で測ったのはバイト数と Redo の件数で、実際の処理時間ではない。Redo 1件のコストは WAL の種類によって変わるし、I/O や圧縮、キャッシュの効果も考えていない。Lakebase の性能を再現したものではなく、設計のトレードオフだけを切り出したモデルとして見てほしい。

## 本物の Neon で確かめる

とはいえ、ここまでの実験は自分で決めたルールで動くモデルなので、結果のほとんどは式から計算できてしまう。では、実際の Pageserver ではどうなのか。Lakebase のストレージは Neon の技術がもとになっていて、Neon はオープンソースで公開されている。そこで、Neon を手元の Mac でビルドして動かし、同じ問いを確かめてみた。

### 実際の Pageserver は、いつ Image を作るのか

まず、[ソースコード](https://github.com/neondatabase/neon/blob/fa504217c61bbcaf5c512d75830564541f917f8f/pageserver/src/tenant/timeline.rs) を読んで、Image を作る条件を調べた。実際の Pageserver は、前の実験のように一定の間隔で Image を作るわけではない。キー範囲ごとに、最後の Image より後ろに積み重なった Delta Layer の数を数え、それが `image_creation_threshold` 以上になったら、Compaction のついでに新しい Image を作る。初期値は 3 だ。

また、Pageserver は `GetPage` 1回あたりに適用した Delta の数を、`pageserver_deltas_per_read_global` というメトリクスに記録している。後で紹介する Databricks の記事でも、この数の p90 と p99 が報告されている。この2つを使えば、「Image の作り方を変えると、読み出し時の手間がどう変わるか」を本物で測れる。

### 測り方

`image_creation_threshold` を 1、3（初期値）、10、1000 の4通りに変え、それぞれ次の手順で測った。

1. pgbench で 100万行のテーブルを作る
2. Zipf 分布で選んだ行を 20万回更新する。一部の行に更新が集中する
3. Compaction が落ち着くまで待つ
4. Compute を再起動してキャッシュを空にし、主キーで1行を読むクエリを 2万回流す。行の選び方は、一様と Zipf の2通り

Zipf で読むと、更新が集中した行を中心に読むことになる。なお、Compute は `shared_buffers` が 1MB で LFC もない設定にして、ほぼすべての読み込みが Pageserver への `GetPage` になるようにした。Pageserver と Safekeeper は1台ずつで、オブジェクトストレージの代わりにローカルのディレクトリを使っている。

### 結果

![threshold ごとの Delta 適用数と Image の保存量](/images/writings/lakebase-storage/neon-threshold.svg)

*図7：Neon で `image_creation_threshold` を変えた結果。左は偏った読み込みでの `GetPage` 1回あたりの Delta 適用数の平均、右は Image Layer の保存量。*

| threshold | Delta 適用数の平均（一様／偏り） | 偏り：p99 | 読み込み TPS（一様／偏り） | Image の保存量 |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0 ／ 0 | 0 | 7,257 ／ 15,548 | 51.8 MiB |
| 3（初期値） | 0 ／ 0 | 0 | 7,204 ／ 15,780 | 22.8 MiB |
| 10 | 3.9 ／ 56.7 | 256 超 | 5,968 ／ 9,967 | 3.8 MiB |
| 1000 | 4.0 ／ 36.1 | 256 超 | 6,548 ／ 11,992 | 3.8 MiB |

*表：Neon での実行結果。Delta は全条件で約 300 MiB。p99 は Pageserver のヒストグラムの区切り（0, 1, 2, 4, …, 256）でしか分からない。元データは [GitHub](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/lakebase-neon)。*

threshold が 1 と 3 では、どちらの読み込みでも Delta を1件も適用せずに読めた。書き込みが止まったあとに Image が作られ、最新のページがそのまま Image に入っていたからだ。

一方、threshold が 10 と 1000 では、この実験の書き込み量では新しい Image が1つも作られなかった。その結果、偏った読み込みでは `GetPage` 1回あたり平均 36〜57 件の Delta を適用し、p99 は 256 件を超えた。読み込みの TPS も約1万〜1万2千と、Image がある場合の約1万5千より2〜4割低い。ところが一様な読み込みでは、Delta の適用は平均約4件で、TPS の差も小さかった。

ここが Python の実験では見えなかった点だ。Delta が長く積み重なるのは、更新が集中したページに限られる。そのため、Image の作り方が効いてくるのは平均よりも、よく更新されるページを読むときの遅い側（p99）だった。

代償も確かめられた。Image の保存量は、threshold 3 で 22.8 MiB、1 で 51.8 MiB に増える。Delta が約 300 MiB あるので、全体ではそれぞれ約 7% と 17% の増加になる。threshold 1 と 3 の読み込み性能はほぼ同じなので、この条件では初期値の 3 が、保存量と読み出しの手間の釣り合いがよい設定だった。

ただし、この結果にはいくつか注意がある。まず、これは Neon のオープンソース版を Mac 1台で動かしたもので、Databricks の本番の Lakebase の性能ではない。次に、キャッシュをわざと効かなくしているので、実際よりも Pageserver への読み込みがずっと多い。また、読み込みは書き込みが止まってから流している。書き込みと読み込みが同時に起きる本番では、Image を作ったあとにも Delta が積み重なるので、適用数は 0 にはならない。後で紹介する Databricks の本番の観測で、p90 が1未満、p99 が約6になっているのは、そうした状態での値だ。最後に、各条件1回ずつの測定で、TPS は手元のマシンでの値にすぎない。threshold 10 と 1000 の差のように、細かな違いは誤差の範囲だと考えている。

実験のスクリプトと結果は [GitHub](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/tree/main/experiments/lakebase-neon) に置いた。Mac でのビルドで詰まった点も、README にまとめている。

## キャッシュミスの先でも、すぐに S3 を読まない

ここまでで、Pageserver が履歴からページを組み立てる仕組みを見てきた。とはいえ、Compute がページを必要とするたびに Pageserver へ問い合わせているわけではない。実際の読み込みは、何段ものキャッシュを順にたどっていく。

![ComputeとPageserverのキャッシュ階層](/images/writings/lakebase-storage/cache-hierarchy.svg)

*図8：Lakebase の読み込み経路。各階層でデータを取得できなかったときに次の階層へ進む。*

Compute は、メモリ上の Shared Buffers に加えて、ローカルの NVMe を使った Local File Cache（LFC）を持てる。どちらにもページがなければ、ネットワーク越しに Pageserver に要求する。Pageserver は、必要な Layer を自分の NVMe 上に持っていればそこからページを組み立てて返し、持っていなければオブジェクトストレージから取ってくる。

では、実際にはどの階層でどれくらいのページが見つかっているのか。Databricks が 2026年11月17日に公開した [Built on object storage, served from cache](https://www.databricks.com/blog/built-object-storage-served-cache) では、本番環境のフリートの一部について、次のような観測結果が報告されている。

| 読み出し経路 | 観測値（概数） |
| --- | ---: |
| Compute 内で完結 | 11億ページアクセス/秒（99.46%） |
| Pageserver のローカル NVMe | 600万読み出し/秒（約0.54%） |
| Object Storage | 39リクエスト/秒 |

ほとんどの読み込みが Compute の中で完結し、オブジェクトストレージまで届くのはごくわずかだ。ただし、これは1台の性能ではなくフリート全体の集計値である。また、ページアクセス数とオブジェクトストレージへのリクエスト数は単位が違うので、3つの数字を同じ分母の割合として比べることはできない。

さらに興味深いのは、同じ記事が Pageserver でのページの組み立てにかかる負荷も報告していることだ。2026年10月13〜19日の米国東部リージョンの集計では、`GetPage` 1回あたりに適用した Delta の数は p90 で1未満だった。p99 も、Image をより積極的に作るように変更したあとは約6に収まっている。先ほどの実験で見たとおり、Image をこまめに作っておけば、長い Redo の連鎖を避けられるということだ。

つまり、Lakebase の速さを支えているのはキャッシュだけではない。キャッシュを外れた先でも、ページを組み立てる仕事が膨らみすぎないように工夫されている。

### OS を信用するな、という話を思い出した

キャッシュの階層について調べているうちに、CMU のバッファプールの講義を思い出した。講義では、OS と DBMS が同じページを二重にキャッシュしてしまう Double Buffering や、クエリの意味を知らない OS がページの追い出しを決めてしまう問題が紹介されていた。

Lakebase の場合、Pageserver からの読み込みは通常のファイル読み込みとは経路が違い、そもそも OS のページキャッシュを通らない。加えて、Shared Buffers は起動中に大きさを変えられない設定になっている。そこで、Compute の伸び縮みに合わせて大きさを変えられるキャッシュとして LFC が用意された。

ただ、キャッシュの階層を増やせば増やすほどよいというわけでもない。Neon が 2026年9月に公開した [Improving Lakebase Postgres Compute Cache, Part 1](https://neon.com/blog/improving-lakebase-compute-cache-part-1) では、一部の大きな固定サイズの Compute で LFC を無効にし、DRAM の 75% を Shared Buffers に割り当てる構成が紹介されている。

速い階層に Working Set の多くを載せられるなら、わざわざ別の階層を経由する必要はない、ということだろう。どこに何を置くかを考えるという点で、前の記事で扱ったキャッシュ管理の話ともつながっている。

## この設計が不利になるのはどんなときか

ここまでよい面を中心に見てきたが、もちろんこの設計にも弱いところはある。

まず、キャッシュがどれだけ効くかはワークロード次第だ。止めていた Compute を起動した直後や、古い時点から Branch を作った場合には、必要なデータがまだ手元にないことがある。Working Set がキャッシュの容量を大きく上回るワークロードでも、ネットワーク越しの読み込みが増える。

また、平均の待ち時間が小さくても、1つのクエリが何度もページを要求すれば、どこかで遅いアクセスに当たる確率は上がる。B-tree の探索のように、前のページを読まないと次のページが分からない処理では、1回1回のアクセスの遅さがそのまま積み重なる。だからこそ、平均のキャッシュヒット率だけでなく、p95 や p99 のクエリのレイテンシも見ておく必要がある。

さらに、ストレージ層を共有すると、Compute 同士の CPU やバッファプールは分けられる反面、Pageserver やネットワークで負荷がぶつかる可能性がある。Compaction には追加の書き込みが伴うし、古い履歴を残しておくにはそのぶんの容量も要る。

こうした点を考えると、ローカルのストレージで十分な性能と運用のしやすさが得られるなら、構成が単純でネットワークへの依存も少ない従来の Postgres の方がよい場合もある。Lakebase のメリットが大きくなるのは、Read Replica の追加や Compute の停止と再開、Branching といった操作が実際に必要になる場面だと思う。

## おわりに

これまで講義を聞きながら、ページとはディスクに保存されているもので、バッファプールはその一部をメモリに載せておく場所だ、と素朴に考えていた。

ところが Lakebase では、Compute から見れば同じ Postgres のページでも、保存する側ではページと変更履歴を組み合わせたまったく別の形で持っている。Compute に必要なページさえ返せれば、ストレージの作りは大きく変えてよい。そこが面白いと感じた。

キャッシュミスの先にあるのは、必ずしもデータファイルそのものではない。履歴からページを組み立てるストレージエンジンを置くこともできる。

とはいえ、ストレージを分離すること自体が目的なのではない。保存と計算を切り離すことで何を実現したいのか、そしてそれに伴うコストをどう抑えるのか。Lakebase の設計から学んだのは、この2つを必ずセットで考える必要がある、ということだった。

### 参考文献

- CMU, [15-445/645 Intro to Database Systems, Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html) — Database Storage、Memory Management、Log-Structured Storage の講義。
- PostgreSQL, [Database Page Layout](https://www.postgresql.org/docs/current/storage-page-layout.html)、[Resource Consumption](https://www.postgresql.org/docs/current/runtime-config-resource.html)、[Write-Ahead Logging](https://www.postgresql.org/docs/current/wal-intro.html)。
- Databricks, [Object Storage + WAL: Lakebase Postgres for the agentic era](https://www.databricks.com/blog/object-storage-wal-lakebase-postgres-agentic-era), 2026-08-27。
- Databricks, [Built on object storage, served from cache](https://www.databricks.com/blog/built-object-storage-served-cache)（[日本語版](https://www.databricks.com/jp/blog/built-object-storage-served-cache)）, 2026-11-17。
- Databricks, [Rethinking read replicas for the lakebase architecture](https://www.databricks.com/blog/rethinking-read-replicas-lakebase-architecture), 2026-11-26。
- Neon, [Pageserver Storage Design](https://github.com/neondatabase/neon/blob/main/docs/pageserver-storage.md)。
- Neon, [Improving Lakebase Postgres Compute Cache on Neon, Part 1](https://neon.com/blog/improving-lakebase-compute-cache-part-1), 2026-09-09。
- AWS, [Amazon S3 performance guidelines](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance-guidelines.html)。
