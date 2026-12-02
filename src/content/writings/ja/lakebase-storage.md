---
title: "キャッシュミスの先に何があるのか ― Lakebase のストレージ設計を読み解く"
locale: ja
description: "ローカルディスクを手放した Postgres は、なぜ遅くならずに済むのか。ストレージ分離、WAL、ページの再構築をたどり、簡易的なページストアを Python で作って考える。"
publishedAt: 2026-12-02
category: "engineering-systems"
tags: ["database", "storage", "cache"]
draft: false
---

## はじめに

前に、[LRU と LFU と ARC、ヒット率で勝つのはどれか](/ja/writing/buffer-pool-arc/) という記事を書いた。限られたメモリにどのページを残せばよいか、実際にキャッシュの置換方式を実装して比べたものだ。

その後、[Data + AI World Tour Tokyo 2026](/ja/writing/data-ai-world-tour-tokyo-2026/) に参加し、Databricks が提供する Postgres、Lakebase の話を聞いた。Lakebase は計算とストレージを分離し、S3 のようなオブジェクトストレージを永続化の基盤にしている。

CMU のデータベースの講義を学んでいると、ディスクへのアクセスをどう減らすかという話が何度も出てくる。そんな中、ディスクよりもアクセスの遅いストレージをあえて採用するという設計が気になった。

前の記事で考えたのは、キャッシュに何を残すかだった。今回は、そのキャッシュに欲しいページがなかったとき、何が起きるのかを考えてみたい。

先に結論を書いておく。

> データを永続化する場所と、データを高速に読み出す場所は、同じである必要はない。ただし、両者を分離するには、キャッシュだけではなく、書き込みとページの保存方法まで考え直す必要がある。

この記事では、LTAP（行指向・列指向の統合）ではなく、その土台となる Lakebase の OLTP ストレージに話を絞る。

## データベースは普段、どこからデータを読んでいるのか

Postgres は、テーブルやインデックスをページという固定サイズの単位で管理する。標準のページサイズは 8 KB だ。必要なページがメモリ上のバッファプール（Postgres では `shared_buffers`）にあれば、ディスクまで読みに行く必要はない。

一般的な Postgres では、バッファプールに加えて OS のページキャッシュも使われる。読み込みの経路を簡略化すると次のようになる。

```text
Query Executor
    ↓
Shared Buffers      ← Postgres が管理
    ↓ miss
OS Page Cache       ← OS が管理
    ↓ miss
Data File (SSD)
```

前回の記事で使ったモデルでは、メモリにあるデータの読み出しを 0.1 µs、SSD への読み出しを 100 µs としていた。ヒット率を h とすると、平均時間は次のように表せる。

```text
平均時間 = h × T_hit ＋ (1 − h) × T_miss
```

仮にミスしたときのアクセス先が 100 µs の SSD ではなく、10 ms のリモートストレージだったらどうなるか。ヒット率 99% のままでは、平均は約 1.1 µs から約 100.1 µs になる。ここでの時間は説明用の仮定であり、Postgres や Lakebase の計測値ではない。

キャッシュがあるからといって、その先のストレージがどうなっていてもよいわけではない。

## なぜ、それでもストレージを分離したいのか

Lakebase はアプリケーション向けの OLTP データベースだ。例えば、注文の登録やユーザー情報の取得、あるいは分析基盤で計算した推薦結果をアプリに返すといった処理に使う。大量のデータを走査する分析エンジンを単純に置き換えるものではない。

ストレージの分離によって何が変わるのか、Read Replica を例に考える。

1 TB のデータベースがあり、書き込みは十分に処理できているものの、読み込みのリクエストが増えたとする。読み込みを担当するサーバーを2台増やしたい。

従来の Postgres の物理レプリケーションでは、Replica それぞれがデータファイルを持ち、Primary から受け取った WAL を適用する。読み込みのための CPU とメモリを追加したいだけなのに、データファイルのコピーも必要になる。

![従来の物理レプリケーションと共有ストレージ型の比較](/images/writings/lakebase-storage/replicas.png)

*図1：1 TB のデータベースに Read Replica を2台追加する場合の概念図。ストレージ内部の耐障害性のための複製や履歴などは含まない。*

Lakebase の場合、永続ストレージは Compute とは独立したサービスになっている。別の Compute を起動し、同じストレージから必要なページを取得することで、データ全体のコピーを作らずに読み込み能力を追加できる。[Databricks の Read Replica に関する記事](https://www.databricks.com/blog/rethinking-read-replicas-lakebase-architecture) に、この設計の詳細がある。

同じ考え方で、利用されていない Compute を停止する（Scale-to-Zero）、故障した Compute を別のマシンで再起動するといったこともやりやすくなる。また、履歴を参照できるストレージを組み合わせれば、過去の時点から新しいデータベースを分岐させる Branching も実現できる。

ここでいう分散は、1つの SQL を複数台の Compute に分割して実行するという意味ではない。Read Replica は主に異なるクエリを別々の Compute に振り分けるためのものだ。Primary が担当する書き込み能力が Replica の台数に比例して増えるわけでもない。

なお、通常の Postgres でも EBS のようなネットワーク越しのブロックストレージを使い、Compute を交換することはできる。Lakebase の特徴は単なる物理的な分離ではなく、ページのバージョンを扱うデータベース専用のストレージ層を設けているところにある。

## ローカルディスクを S3 に置き換えるだけではうまくいかない

ローカルのファイルシステム上にあるデータファイルなら、あるページに対応する範囲を指定して読み書きできる。例えば 8 KB のページを格納しているファイルの、ある位置だけを書き換えることができる。

通常のオブジェクトストレージは、こうした部分的な上書きを行うためのブロックデバイスではない。Range GET で部分読み出しはできるが、更新は基本的にオブジェクトの作成・置換という形になる。さらに、アクセスにはネットワークを介する。

| | ローカル SSD 上のファイル | オブジェクトストレージ |
| --- | --- | --- |
| アクセス | ローカル I/O | ネットワーク経由 |
| 小さな範囲の書き換え | 可能 | 通常のオブジェクトは不可 |
| 容量・耐久性 | マシンと構成に依存 | ストレージサービスが提供 |

そのため、Postgres が使うデータファイルをそのまま S3 に置くのではなく、データベースから見た読み書きのインターフェースを変える必要がある。

そこで Lakebase の設計では、読み込みと書き込みを非対称にする。

- 書き込み：変更のログを送る。
- 読み込み：ある時点のページを要求する。

## 書き込みを WAL として扱う

### WAL はなぜ必要なのか

バッファプールにあるページを書き換えると、ストレージにあるページとメモリ上のページの内容は一時的に異なる。このようなページを dirty page と呼ぶ。

例えば、残高が 1000 のレコードを 1500 に変更したとする。変更したページがメモリ上にしかない状態でクラッシュすると、その変更を失ってしまう。

コミットのたびにすべての変更ページをディスクに書き込めば耐久性を確保する助けになるが、複数のページに対するランダム I/O が発生し、複数ページの更新を原子的に扱う仕組みも別途必要になる。

Postgres は WAL（Write-Ahead Logging）を利用する。変更を復元するためのログを記録し、データページを永続化するより先に、そのページに対応する WAL を永続化する。通常の同期コミットでは、コミットレコードまでの WAL が永続化されれば成功を返せる。データページ自体をコミット時に書き出す必要はない。

クラッシュ後はログを適用し直すことで、データファイルに反映されていなかった変更を復元できる。この処理を Redo と呼ぶ。WAL は追記型なので、変更ページを一つずつ書き出すよりも I/O をまとめやすい。

WAL に保存されるのは SQL 文そのものではなく、ページやトランザクションに関するバイナリの変更記録だ。LSN（Log Sequence Number）は WAL ストリーム内の位置を表す。以下の説明では簡単のため整数で表すが、本物の LSN はログ上のバイト位置である。

### Safekeeper と Pageserver

Lakebase は、Compute が生成した WAL をローカルの永続ディスクに書く代わりに、Safekeeper というサービスへ送信する。複数の Safekeeper のうち過半数（quorum）が WAL を受け取ったと応答すれば、コミットは完了する。

しかし、WAL を保存しただけではクエリを処理できない。Postgres の実行エンジンが欲しいのはログの一覧ではなく、8 KB のページだからだ。

そこで、WAL を受け取り、必要な時点のページに再構築する Pageserver を置く。

![LakebaseのCompute、Safekeeper、Pageserver、Object Storageの関係](/images/writings/lakebase-storage/architecture.png)

*図2：Lakebase の読み書きの経路。Safekeeper からの WAL 転送や長期ストレージへの書き出しは、コミットの応答とは独立して進む。*

この構成では、オブジェクトストレージにファイルが書き込まれるまでコミットを待つ必要がない。一方、Safekeeper とのネットワーク通信や合意のコストは残る。ローカル SSD だけに同期する構成と比べれば、その分の遅延を考慮する必要がある。

詳細は [Postgres の WAL の公式ドキュメント](https://www.postgresql.org/docs/current/wal-intro.html) と [Object Storage + WAL](https://www.databricks.com/blog/object-storage-wal-lakebase-postgres-agentic-era) を参照した。

## ページはどうやって再構築されるのか

ここからが気になっていた Pageserver の中身だ。

### Image Layer と Delta Layer

WAL は変更が起きた順番に並んでいる。Page A の変更の次に Page B が変更され、その後にまた Page A が変更される、といった具合だ。

ページ単位で読み出すためには、ログをページごとに検索できるようにする必要がある。Pageserver はデータを Page Key と LSN によって識別し、主に2種類のファイルとして扱う。

| ファイル | 保存するもの |
| --- | --- |
| Image Layer | あるキー範囲の、特定の LSN における完全なページの状態 |
| Delta Layer | キー範囲と LSN 範囲に含まれる変更記録（WAL やページイメージ） |

Page A の状態が LSN 100 で 1000、110 で +500、130 で +300、160 で +200 と変化したとする。LSN 140 の時点で新たな Image を作っておけば、LSN 170 の状態を要求されたときに、160 の変更を1つ適用すればよい。

![ImageとDeltaによるページの再構築](/images/writings/lakebase-storage/reconstruction.png)

*図3：Image を基点に Delta を適用する例。数値の加算は説明のための表現で、実際はページの物理的な変更を再適用する。*

`GetPage(PageKey, LSN)` は、指定した LSN から過去へ向かって必要な履歴を集め、基点となる Image を見つけたら、集めた変更を古い順に適用するという処理だ。

毎回完全なページを保存するよりも、変更が小さければ Delta で保存した方が容量を節約できる。一方で Delta ばかりだと、読み出しのたびに大量の変更を適用することになる。Image はその再構築のコストを抑えるためのものだ。

### なぜ LSM-tree なのか

CMU の講義で Log-Structured Storage を学んだとき、既存のファイルに対してランダムな書き換えを行う代わりに、新しいファイルを作って変更を追記し、あとから整理するという設計が出てきた。Pageserver でも似た考え方が使われている。

受け取った WAL を蓄積し、一定量になったら新しい Delta Layer に書き出す（Flush）。作成された Layer File は原則として変更しない。そのため、部分的な上書きが難しいオブジェクトストレージとも相性がよい。

ただし、Flush されたファイルが増え続けると、特定のページの履歴を探すために複数のファイルを参照する必要がある。そこで Compaction を行い、ファイルをキー範囲ごとに再編成する。

![LSN順に生成されたDelta Layerをキー範囲ごとに再編成する](/images/writings/lakebase-storage/compaction.png)

*図4：Compaction の概念図。左の3つのファイルがそれぞれ A〜C を含む場合、右のようにキー範囲で分け直せば A を探す候補が減る。実際の区切りはファイルの大きさなどに依存する。*

この図では、Page A の履歴を探す候補のファイルが3つから1つに減る。Delta の個数自体は変わらない。Delta Compaction と、新しい Image を作る処理は別の効果を持つ。

| 処理 | 主に削減するもの |
| --- | --- |
| Delta Compaction | 読み出し時に参照するファイル数（Read Amplification） |
| Image の生成 | ページの再構築に必要な Redo の量 |

また、どんな Layer が存在するかは Layer Map が管理していて、読み出しのときはここから目的の Page Key と LSN を含む Layer を探す。ここでの LSM-tree はストレージ上の履歴を管理するもので、SQL の検索に使われる B-tree を置き換えるわけではない。

Neon の公開されている [Pageserver Storage Design](https://github.com/neondatabase/neon/blob/main/docs/pageserver-storage.md) にはファイルのライフサイクルやキー範囲が記載されている。一部は過去の設計も含む資料なので、ここでは基本的な考え方を扱っている。

## 実験：Image はどのくらいの頻度で作るべきか

ここまで読んで、Image を頻繁に作れば作るほどよいのかが気になった。Image の生成頻度によって必要な保存量と読み出し時の処理量がどう変化するのか、簡易的なページストアを Python で作って調べる。

### 実験のしかけ

1つの 8 KB ページを用意し、ランダムに選んだ8バイトの領域を書き換える操作を 4,096 回行う。その後、LSN 0〜4096 から一様に選んだ 1,024 回の履歴読み出しを行う。乱数シードは 20261202 で固定した。

今回はすべての方式で任意の過去バージョンを読み出せるという条件を揃える。現在のページだけを上書きする方式は保存量が小さくても過去の状態を取得できないため、この比較には含めない。

| 方式 | 保存するデータ |
| --- | --- |
| Image only | 更新のたびにページ全体を保存 |
| Delta only | 初期 Image と全変更記録 |
| Image + Delta | 全変更記録に加え、16 / 64 / 256 / 1024 更新ごとに Image を保存 |

Image は LSN 8 バイトとページ本体の計 8,200 バイト。Delta は LSN 8 バイト、オフセット 4 バイト、書き換えるデータ 8 バイトの計 20 バイトとした。実際の Postgres WAL の形式ではない。

実装の中心は、次のようになっている。

```python
from bisect import bisect_right

# VersionStore.get_page の中心部分（簡略化）
i = bisect_right(self.image_lsns, lsn) - 1
base = self.image_lsns[i]
page = bytearray(self.images[i][IMAGE_HEADER.size:])

for record in self.deltas[base:lsn]:
    redo(page, record)
```

最新の Image を二分探索し、その後の変更を順番に適用する。実際のコードは [pageserver.py](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/lakebase-pageserver/pageserver.py) に置いた。連続した整数を LSN として使用する1ページのモデルであり、実際の Pageserver の Layer Map、ファイル I/O、並行処理や PostgreSQL の WAL Redo を再現するものではない。

すべての読み出し結果を、全バージョンを保持している別の参照実装とバイト単位で比較した。全6方式の1,024回のランダム読み出しと、初期・最新・Image の境界などで一致を確認している。

### 結果①：保存容量

![方式とImage生成間隔による保存容量の違い](/images/writings/lakebase-storage/storage-cost.png)

*図5：保持するバイナリデータの総バイト数。縦軸は対数スケール。Python のオブジェクトの管理領域、ファイルのメタデータ、圧縮は含めていない。*

| 方式 | 保存量 (MiB) | 平均 Redo 数 | p99 Redo 数 |
| --- | ---: | ---: | ---: |
| Image only | 32.04 | 0 | 0 |
| Image + Delta (16) | 2.09 | 7.48 | 15 |
| Image + Delta (64) | 0.59 | 31.43 | 63 |
| Image + Delta (256) | 0.21 | 129.37 | 253 |
| Image + Delta (1024) | 0.12 | 521.87 | 1007 |
| Delta only | 0.09 | 2076.87 | 4051 |

*表：実行結果。p99 は nearest-rank 法で算出した。元データは [results.csv](https://github.com/SHONOSUKE100/SHONOSUKE100.github.io/blob/main/experiments/lakebase-pageserver/results.csv)。*

毎回 Image を作る方式では約 32 MiB の保存量が必要になる。一方、64 回に1回だけ Image を作ると、約 0.59 MiB に抑えられた。元の約 1/55 だ。

この差が生まれる理由は単純で、8バイトの変更を表す20バイトの Delta に対して、Image は 8,200 バイト必要だからだ。小さい変更に対して、毎回ページ全体を保存すると無駄が大きい。

### 結果②：読み出しに必要な Redo

![方式とImage生成間隔による平均およびp99のRedo回数の違い](/images/writings/lakebase-storage/replay-cost.png)

*図6：履歴読み出し1回あたりの Redo レコード数。縦軸はゼロ付近を線形、それ以外を対数で表した symlog スケール。*

Delta only は保存量が最も小さいが、ランダムに選んだ時点のページを読むために平均で約 2,077 件の Delta を適用する必要があった。64 更新ごとに Image を作る場合は平均約31件で、Redo の回数は約 1/66 になる。

この実験の設定では、N を更新回数、k を Image 生成間隔、P を Image のバイト数、D を Delta のバイト数とすると、Image + Delta の保持量は次の式で表せる。

```text
保持量 S(k) = (1 + ⌊N ÷ k⌋) × P ＋ N × D
```

各生成区間の内部に読み出し時点が一様に分布するなら、Redo の平均はおおよそ (k − 1) ÷ 2、最大値は k − 1 になる。実験の読み出し回数は有限なので、観測された平均は理論値から少しずれる。

Image を増やせば読むときの仕事が減る。その一方で、保存量だけでなく、Image を作るための書き込みや計算のコストも増える。つまり、**事前にどれだけページを具体化しておき、どれだけの処理を読み出し時に残すか**という設計上の選択になっている。

なお、ここで測ったのはバイト数と Redo レコード数で、実行レイテンシではない。1件の Redo のコストは実際の WAL の種類によって異なるし、I/O や圧縮、キャッシュの効果も考慮していない。Lakebase の性能を再現した実験ではなく、設計のトレードオフを切り出したモデルである。

## キャッシュミスの先でも、すぐに S3 を読まない

ここまで説明した Pageserver は、履歴からページを効率的に構築するためのものだ。しかし、毎回 Pageserver にページを要求する必要もない。

![ComputeとPageserverのキャッシュ階層](/images/writings/lakebase-storage/cache-hierarchy.png)

*図7：Lakebase の読み込み経路。各階層でデータを取得できなかったときに次の階層へ進む。*

Compute は、メモリ上の Shared Buffers に加えて、ローカルの NVMe を使った Local File Cache（LFC）を持てる。どちらにもなければ、ネットワーク経由で Pageserver に要求する。Pageserver は自身の NVMe 上に必要な Layer を保持していれば、それを用いてページを返せる。なければオブジェクトストレージから取得する。

Databricks が 2026年11月17日に公開した [Built on object storage, served from cache](https://www.databricks.com/blog/built-object-storage-served-cache) では、本番フリートの一部で次のような観測結果を報告している。

| 読み出し経路 | 観測値（概数） |
| --- | ---: |
| Compute 内で完結 | 11億ページアクセス/秒（99.46%） |
| Pageserver のローカル NVMe | 600万読み出し/秒（約0.54%） |
| Object Storage | 39リクエスト/秒 |

これは単一インスタンスの性能ではなく、フリートの集計値である。また、ページアクセス数と Object Storage のリクエスト数は測定単位が異なる。単純に3つの数字を同じ分母の確率とみなすことはできない。

興味深いのは、同じ記事が Pageserver におけるページ再構築の負荷も観測していることだ。2026年10月13〜19日の米国東部リージョンの集計では、`GetPage` あたりの Delta 適用数の p90 は1未満、Image をより積極的に生成する変更の後の p99 は約6と報告されている。実験で見たように、Image の生成によって長い Redo の連鎖を避けることができる。

つまり、速さを支えているのはキャッシュだけではない。キャッシュを外れた先でも、ページの再構築の仕事が大きくなりすぎないようにしている。

### OS を信用するな、という話を思い出した

CMU の Buffer Pool の講義では、OS と DBMS の両方が同じページをキャッシュする Double Buffering や、OS がクエリの意味を知らないままページの置換を決めることの問題が紹介されていた。

Lakebase では、Pageserver からの読み込みは通常のファイル読み込みとは経路が異なり、OS のページキャッシュを通らない。また、Shared Buffers は起動中に大きさを変えられない設定なので、Compute の伸び縮みに合わせて大きさを変えられるキャッシュとして LFC が用意された。

しかし、キャッシュ階層を増やすこと自体が最適とは限らない。Neon が 2026年9月に公開した [Improving Lakebase Postgres Compute Cache, Part 1](https://neon.com/blog/improving-lakebase-compute-cache-part-1) では、一部の大規模な固定サイズ Compute で LFC を無効にし、DRAM の75%を Shared Buffers に割り当てる構成を紹介している。

高速な階層により多くの Working Set を置けるなら、わざわざ別の階層を通過する必要はない。ここは前の記事で考えたキャッシュ管理の話とつながっている。

## この設計が不利になるのはどんなときか

キャッシュの効果はワークロードに依存する。直前に停止していた Compute を起動した場合や、古い履歴から Branch を作った場合、必要なデータがローカルに残っていないことがある。また、Working Set がキャッシュ容量を大きく上回るワークロードでは、ネットワーク越しの読み込みも増える。

平均値が小さくても、1つのクエリが何度もページを要求する場合、遅いアクセスに遭遇する可能性は高くなる。特に、前のページの結果がないと次のページを読めないような B-tree 探索などでは、個々のアクセスの遅延が効いてくる。平均のキャッシュヒット率だけでなく、p95 や p99 のクエリレイテンシも見る必要がある。

ストレージ層を共有すれば、Compute 同士の CPU や Buffer Pool を分離できる反面、Pageserver やネットワーク側で負荷が競合する可能性もある。さらに Compaction は追加の書き込みを伴うし、古い履歴を残すにはストレージ容量が要る。

ローカルストレージで十分な性能と運用性が得られるシステムなら、構成が単純でネットワークの依存も小さい従来の Postgres を使う方がよい場合もある。Lakebase のメリットは、Read Replica の追加、Compute の停止と再開、Branching といった操作が実際に必要となるほど大きくなると考える。

## おわりに

これまでデータベースの講義を聞きながら、ページはディスクに保存されているもので、バッファプールはその一部をメモリに載せるためのものだと考えていた。

Lakebase の設計を調べてみると、同じ Postgres のページを使っていても、保存側ではページと変更履歴を組み合わせた別の表現で扱っている。ストレージの設計を変えても、Compute には必要なページを返せればよいという点が面白かった。

キャッシュミスの先にあるものは、必ずしもデータファイルそのものではない。その先に、履歴からデータを組み立てるストレージエンジンを置くこともできる。

ストレージを分離すること自体が目的ではなく、保存と計算を独立して扱うことで何を実現したいのか、そしてそれに伴うコストをどのように抑えるのか。今回の Lakebase の設計から学んだのは、その2つをセットで考える必要があるということだった。

### 参考文献

- CMU, [15-445/645 Intro to Database Systems, Fall 2025](https://15445.courses.cs.cmu.edu/fall2025/schedule.html) — Database Storage、Memory Management、Log-Structured Storage の講義。
- PostgreSQL, [Database Page Layout](https://www.postgresql.org/docs/current/storage-page-layout.html)、[Resource Consumption](https://www.postgresql.org/docs/current/runtime-config-resource.html)、[Write-Ahead Logging](https://www.postgresql.org/docs/current/wal-intro.html)。
- Databricks, [Object Storage + WAL: Lakebase Postgres for the agentic era](https://www.databricks.com/blog/object-storage-wal-lakebase-postgres-agentic-era), 2026-08-27。
- Databricks, [Built on object storage, served from cache](https://www.databricks.com/blog/built-object-storage-served-cache)（[日本語版](https://www.databricks.com/jp/blog/built-object-storage-served-cache)）, 2026-11-17。
- Databricks, [Rethinking read replicas for the lakebase architecture](https://www.databricks.com/blog/rethinking-read-replicas-lakebase-architecture), 2026-11-26。
- Neon, [Pageserver Storage Design](https://github.com/neondatabase/neon/blob/main/docs/pageserver-storage.md)。
- Neon, [Improving Lakebase Postgres Compute Cache on Neon, Part 1](https://neon.com/blog/improving-lakebase-compute-cache-part-1), 2026-09-09。
- [AWS, Amazon S3 performance guidelines](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance-guidelines.html)。
