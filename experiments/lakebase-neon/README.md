# Neon の Pageserver で Image の作り方を変える実験

記事「キャッシュミスの先に何があるのか ― Lakebase のストレージ設計を読み解く」（`src/content/writings/ja/lakebase-storage.md`）の「本物の Neon で確かめる」で使った実験です。

| ファイル | 中身 |
| --- | --- |
| `run_experiment.py` | `image_creation_threshold` を 1 / 3 / 10 / 1000 に変えて、書き込みと読み込みを流し、Pageserver のメトリクスを集める |
| `results.csv` | 実行結果 |

## 環境

- [neondatabase/neon](https://github.com/neondatabase/neon) のコミット `fa50421`（2026-08-31）を release ビルドしたもの
- `neon_local` で Pageserver 1台、Safekeeper 1台、Compute（Postgres 17）を起動。オブジェクトストレージの代わりにローカルのディレクトリを使う
- Compute は `neon_local` の初期設定のまま（`shared_buffers` 1MB、LFC なし）。ほぼすべての読み込みが Pageserver への `GetPage` になる
- Apple Silicon の Mac 1台

## 手順

```sh
# Neon のビルド（README の手順どおり）。
# macOS 27 では、pgxn/neon/Makefile が MACOSX_DEPLOYMENT_TARGET を SDK のバージョン（27.0）にするため、
# Rust の proc-macro が読み込めなくなる（mis-aligned LINKEDIT string pool）。11.0 を渡して上書きした。
BUILD_TYPE=release make MACOSX_DEPLOYMENT_TARGET=11.0 -j`sysctl -n hw.logicalcpu` -s

./target/release/neon_local init
./target/release/neon_local start

NEON_DIR=/path/to/neon python3 experiments/lakebase-neon/run_experiment.py
```

1つの threshold につき、次の流れで測る。全体で1時間ほどかかる。

1. 新しい tenant を作る（`checkpoint_distance` 8MB、`checkpoint_timeout` 30秒、GC なし）
2. `pgbench -i -s 10` で 100万行を入れる
3. Zipf 分布（パラメータ 1.1）で選んだ行を 20万回更新する
4. Layer の数が 2 分間変わらなくなるまで待つ
5. Compute を再起動してキャッシュを空にし、主キーで1行を読むクエリを 2万回流す（一様と Zipf の2通り）
6. 読み込みの前後で `pageserver_deltas_per_read_global` などのメトリクスを取り、差を記録する

## 注意

- Pageserver のヒストグラムの区切りは 0, 1, 2, 4, …, 256 なので、p50 / p90 / p99 は「その区切り以下」という粒度でしか分からない。`inf` は 256 を超えたことを表す
- 読み込みは書き込みが止まってから流している。書き込みと読み込みが同時に起きる本番とは条件が違う
- 各条件1回ずつの測定で、TPS は手元のマシンでの値。比較の目安としてだけ使う
