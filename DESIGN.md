# DESIGN.md — Living Field Journal

このサイトのデザインの規則。人も AI も、ページ・記事・表紙・登山の記録を足すときはここを先に読む。
値そのものは `src/styles/tokens.css` にあり、この文書はその使い方を決める。

## 1. コンセプト

技術・知識・現実世界を探究する過程が積み重なっていく **Living Field Journal**。

| 棚 | 中身 | 場所 |
| --- | --- | --- |
| Work | 作ったもの | `/work/` |
| Writing | 考えたこと | `/writing/`（`src/content/writings/`） |
| Memories | 訪れた場所 | `/memories/`（`src/content/memories/`） |
| Mountains | 登った山 | `/mountains/`（Memory の `mountain` 項目 + `src/data/mountains.json`） |

- レトロな旅行ポスター × エディトリアル × 技術者のフィールドノート。登山サイトに寄りすぎず、エンジニアの個人サイトであることを保つ。
- 大胆な見出し、四角い構成、細い罫線、広い余白。角丸カード、ガラス調、グラデーション、装飾バッジ、SaaS 風の UI は使わない。
- サイト全体の目印は **探索するオレンジの点**（`--signal`）。地図のピン、選択中、達成済み、記事の表紙で「いま探しているもの／見つけたもの」を示す。点は意味のある場所に 1 つだけ置く。

## 2. トークン

`tokens.css` の名前を使い、コンポーネントに生の色コードを書かない（表紙の SVG だけは例外。§5）。

| 用途 | トークン | 値 | 規則 |
| --- | --- | --- | --- |
| 背景 | `--paper` | #F8F2E8 | |
| 沈んだ紙 | `--paper-2` / `--paper-3` | #F1E8D8 / #E7DCC7 | パネル、表紙の地、空状態 |
| 文字・太線 | `--ink` | #08232D | |
| 反転面 | `--navy` | #031D27 | フッター、山のパネル |
| 細線 | `--line` | #24434A | |
| 補足 | `--muted` | #53666A | 紙の上で 4.5:1 以上 |
| 信号 | `--signal`（= `--accent`） | #FFAD09 | 面・点・下線だけ。**小さい文字には使わない** |
| 信号の文字 | `--signal-ink` | #A85A00 | 紙の上の小さいオレンジ文字（ホバー、未確定の表示） |
| 見出しのピリオド | `--ember` | #ED7700 | 大きな見出しの `.` / `。` だけ |
| イラスト | `--teal` / `--teal-soft` | #648B90 / #B9CBC6 | 表紙・地図・グラフ |
| 森 | `--forest` / `--moss` | #2F5D43 / #5F7F58 | 記事のカテゴリ、目次 |
| リンク | `--link` | #006DB1 | 本文のリンク |

- **書体**：英字の大見出しは `--display`（太いコンデンスド）、本文は `--sans`、日本語は `--sans-ja`、ラベル・日付・数字は `--mono`。
- **罫線**：`--rule`（1px）、`--rule-strong`（2px、区切りの上端）、`--rule-dashed`（同じ表の中の行）。
- **比率**：表紙は `--ratio-cover`（16:9）。記事の冒頭だけ 16:7 の枠に 16:9 の絵を中央に置く。
- **フォーカス**：`:focus-visible` はオレンジの 3px 外枠。消さない。

## 3. レイアウト

- 横幅は `.shell`。記事本文は `--measure`（740px）。
- 大見出しは `PageTitle`（eyebrow + 見出し + オレンジのピリオド + lede）。新しいページもこれを使う。
- 区切りは「上に太線、中に細線」。セクションの見出しは `.mountain-section-heading` のように、太線の下に見出しと一文の説明を並べる。
- 一覧は情報密度を優先する：日付・カテゴリ・タグを残し、サムネイルは同じ比率と余白にそろえる。
- 日英は同じ構造・同じ素材。テキストだけを切り替える。英語の大見出しは日本語ページでも使ってよい（`Mountains`、`Memory Map`）。

## 4. モーション

- 動きは内容・操作・物語を伝えるためだけに使う。装飾のための常時ループはしない。
- UI の状態変化は `--dur-fast`（160ms）〜 `--dur-base`（220ms）。出現は `--dur-slow`（480ms）。記事の表紙は 1 回 3〜5 秒（`--dur-scene`）。
- 動かすのは `transform` と `opacity`（SVG では `stroke-dashoffset` も可）。レイアウトを動かさない。
- `<html class="motion-ok">` のときだけ動く（`SiteLayout` の先頭スクリプトが、動きを減らす設定でなければ付ける）。JavaScript がない・`prefers-reduced-motion: reduce` のときは、すべて最終状態で表示される。**最終状態だけで意味が伝わること。**
- 共通の部品（`src/styles/motion.css`、`src/scripts/motion.ts`）：
  - `data-reveal`：視界に入ったら 1 回だけ出現。`--reveal-index` で 70ms ずつずらす。
  - `.headline-line > span` と `.headline-period`：見出しを行ごとに出し、最後にピリオドが着地する。
  - `data-parallax="24"`：中の画像をスクロールに合わせて最大 24px 動かす。
  - `choreography`（`motion.ts`）：ページの HTML を変えずに、セレクタで出現の単位と順番を決める。About の経歴（点線が伸びて通過点が順に灯り、現在地がオレンジ）、Projects（写真が少し引いて定まり、文が続く）、記事一覧の行など。足すときは `motion.ts` の表と `motion.css` の「ページごとの振り付け」の両方に書く（JS が動く前から隠すため、CSS 側にも同じセレクタが要る）。JS が 2.5 秒以内に動かなければ、`motion-ok` を外してすべて表示する。
  - `PageTitle`：下層ページの見出しも行ごとに上がり、ピリオドが着地する。
  - 記事ページ上端のオレンジの線（`.reading-progress`）：今どこまで読んだか。
  - ページ移動は CSS の View Transitions（`@view-transition`）。JavaScript のルーターは使わない（地図などのスクリプトが二重に初期化されないため）。一覧と詳細で同じ `view-transition-name`（`cover-<slug>`、`memory-<slug>`）を付けると、絵がつながって動く。名前はページ内で一意にする。
- 新しいライブラリや 3D は、CSS / SVG / Web Animations API でできないときだけ。

## 5. 記事の表紙（Animated Editorial Covers）

記事の主題を **一つの比喩** にした、軽くて少しかわいい動く絵。記事詳細の冒頭、記事一覧、ホーム、OG 画像で同じ絵を使う。

### 仕組み

```
src/covers/
  registry.ts                 登録簿（id、比喩、日英の説明）
  <id>/cover.svg              最終状態の静止画（OG 画像・動きを減らす設定・JS なしでもこれが出る）
  <id>/motion.css             .is-playing の間だけ、始まり → 最終状態へ動かす
  fallback.ts / fallback.css  表紙のない記事のための、slug から決まる「等高線の丘」
src/components/ArticleCover.astro   枠・比率・再生・a11y・フォールバック
src/scripts/cover-player.ts         再生の管理（視界・ホバー・一時停止・もう一度再生）
```

- 記事は frontmatter に `coverId: "<id>"` を書くだけ。日英で同じ値にする。任意で `coverAlt` で説明を上書き。
- `coverId` がない記事：一覧・ホームではフォールバックの丘、記事詳細では表紙なし（従来どおり）。ビルドは壊れない。
- frontmatter に SVG・HTML・スクリプトは書けない（登録済みの id だけを受け付ける）。

### 絵の規則

- `viewBox="0 0 320 180"`。主な要素は x 24〜296、y 20〜160 に収める（一覧で小さく切り詰めても主題が残る）。
- 背景は描かない（枠が紙と網点を描く）。`fill="none"`、`stroke-linecap/linejoin="round"`。
- 線幅：主線 1.5、補助線 1、強調（オレンジの経路）2〜2.25。
- 色は 6 色まで：`#08232d` ink、`#24434a` line、`#f8f2e8` paper、`#648b90` teal、`#b9cbc6` teal-soft、`#ffad09` signal（`#f1e8d8`、`#ed7700`、`#53666a` も可）。
- オレンジの点（r=5、ink の縁 1.5）は 1 つ。「探しているもの」「見つけた場所」に置く。
- 文字を入れない（タイトルの重複を避け、日英で共有するため）。
- `id` 属性・`<script>`・`<image>`・外部参照は禁止。同じページに同じ表紙が並んでも衝突しないよう、クラスで指定する。
- 最終状態は SVG の属性（`fill`、`opacity` など）で描く。CSS が効かない OG 画像でも正しく見えるように。
- 正確さ：事実や科学的な概念を描くときは、記事の説明と矛盾しない比喩にする。誤解を招く比喩より、単純で正しい図を選ぶ。

### 動きの規則

- セレクタは必ず `.article-cover.is-playing[data-cover='<id>']` から始める。`@keyframes` の名前は id の略語で始める（例：`ts-`、`lb-`）。
- 1 回 3〜5 秒。始まり（ばらばら・未知）→ 変化（点が探す・流れる）→ 最終状態（まとまる・見つかる）が分かること。
- `@keyframes` の `from` に始まりの状態を書き、最終状態は SVG のままにする（`animation-fill-mode: both`）。個々の差分は `style="--dx:…;--i:…"` のカスタムプロパティで渡す。
- `infinite` は禁止。記事詳細は視界に入ったら 1 回、一覧とホームはホバー・フォーカスで再生（タッチ端末では視界に入ったとき 1 回）。

### 今ある表紙

| id | 記事 | 比喩 |
| --- | --- | --- |
| `information-compression` | 情報はどこまで小さくできるのか | 予測しやすい文字ほど短い符号になり、同じ文章が短く書ける |
| `tree-search` | 情報を探すということ | 索引の木を根から葉へたどり、すべてを見ずにキーへ届く |
| `learning-to-see` | 世界の見方を学習する機械 | 直線で分けられない点も、学習した表現の空間では一本の線で分かれる |
| `lakebase-layers` | キャッシュミスの先に何があるのか | WAL が流れて層に積もり、キャッシュミスしたページは層から組み立て直される |
| `readable-context` | AI駆動開発における読みやすいコード | ばらばらの行がそろい、読み手が一度で読み切って要点にまとめる |
| `shared-knowledge` | 「似ているから」という理由で抽象化するのが危険なわけ | 同じ知識だけを共有し、似ているだけの部品は分けたまま。変更は片方にだけ届く |
| `convivial-tools` | 道具に使われないために | 人が中心にいて、道具を選び、作り変え、手放す |
| `convivial-rules` | ルールに使われないために | 柵を立て、道とぶつかる一枚を見直して外す |
| `c4-zoom` | Architecture Conference 2026 参加レポート | システム → コンテナ → コンポーネントへ同じ地図を拡大する |
| `lakehouse-no-copy` | Data + AI World Tour Tokyo 2026 参加レポート | アプリは行を書き、分析は同じ表を列で読む。コピーしない |
| `cache-eviction` | LRU と LFU と ARC、ヒット率で勝つのはどれか | 追い出したページへの再アクセスを後悔として学び、境界を動かす |
| `texture-features` | 式で書けないものを、機械はどう見ているのか | 模様を統計に分け、並びの違う同じ質感として描き直す |

## 6. AI に記事と表紙を頼むときの流れ

1. 本文を読み、主題を **一文** で定義する（例：「予測できるほど短く書ける」）。
2. その一文を一つの比喩にする。始まり・変化・最終状態を書き出す。§5 の「今ある表紙」と似すぎないか確かめる。
3. `src/covers/<id>/cover.svg`（最終状態）を描き、`motion.css` を書き、`registry.ts` に比喩と日英の説明を足す。
4. 日英両方の記事の frontmatter に `coverId` を書く。**他の記事の表紙や共通の CSS は変えない。**
5. 確かめる：`npm run check:covers`、`npm run build`（OG 画像も生成される）、記事・一覧・ホームを PC とモバイルで表示、動きを減らす設定で最終状態を確認。

翻訳（`npm run translate:content`）は `coverId` と `mountain` をそのまま残し、`coverAlt` だけを訳す。

## 7. 登山の記録（Mountains）

**山（マスター）と登山（記録）を分ける。** 同じ山に何度登っても、記録は回数分、集計は 1 座。

- 山のマスター：`src/data/mountains.json`。`npm run fetch:mountains` が Wikidata（CC0）から作る。id は Wikidata の ID で引き継ぐので、作り直しても変わらない。百名山の番号は深田久弥『日本百名山』（1964）の収録順。百名山以外の山はスクリプトの `EXTRA_MOUNTAINS` に Wikidata の ID を足す。
- 記録：普通の Memory に `categories: ["mountain"]` と `mountain:` を足す。

```yaml
mountain:
  ids: ["<mountain-id>"]     # mountains.json の id。存在しない id はビルドエラー
  summitReached: true        # 本人が確かめてから書く。書かなければ「未確定」で、集計に入らない
  route: "<登山口> → <山頂> → <下山口>"   # 任意
  distanceKm: <km>           # 任意
  elevationGainMeters: <m>   # 任意（GPX から求めたら方法を本文に書く）
  durationMinutes: <分>      # 任意
  track: "/tracks/….gpx"     # 任意（後のフェーズで地図と標高グラフに使う）
```

- 集計（`src/lib/mountains.ts`）：公開済み・`summitReached: true` の記録だけを数える。日英の記録はファイル名（記録 ID）で 1 件にまとめる。百名山の達成数は、登頂を確認したユニークな百名山の数。残りは 100 − 達成数。
- 下書き（`draft: true`）は公開ページに出ない。開発サーバーでは「下書き・要確認」として一覧と地図に出るが、集計には入らない。今は大菩薩嶺・武甲山・陣馬山・富士山・鋸山の下書きがある。鋸山以外は本人の写真と、撮影日から入れた日付がある。登頂したか（`summitReached`）と本文は未入力。写真は `public/images/memories/mountain-<id>/` に、長辺 1800px・位置情報などのメタデータを消した JPEG で置く。
- 写真は本人が撮ったものだけ。位置情報（EXIF の GPS）を消してから `public/images/memories/<slug>/` に置く。
- 地図は地理院タイル（淡色地図）。出典表示を消さない。地図が使えなくても、ページ下の一覧からすべての山に届く。

## 8. チェックリスト（ページや部品を足すとき）

- [ ] トークンを使い、生の色コードを足していない
- [ ] 日英の両方にある（`src/pages/` と `src/pages/ja/`）。SEO の alternates、OG 画像（`scripts/generate-og-images.mjs` の `staticCards`）、`SiteLayout` の `pageByPath` を足した
- [ ] JavaScript なし・動きを減らす設定で、最終状態のまま内容が分かる
- [ ] キーボードで操作でき、フォーカスが見える。タッチで操作できる
- [ ] 320px 幅で横にあふれない
- [ ] `npm run build` が通り、ブラウザのコンソールにエラーがない
