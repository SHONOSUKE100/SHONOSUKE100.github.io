// 記事の表紙（Animated Editorial Covers）の登録簿。
//
// 表紙を足すときは DESIGN.md の「記事の表紙」を読み、次の 3 つをそろえる。
//   1. src/covers/<id>/cover.svg   … 最終状態の静止画。viewBox="0 0 320 180"、id 属性・script 禁止
//   2. src/covers/<id>/motion.css  … .article-cover.is-playing[data-cover="<id>"] の中だけを動かす
//   3. この登録簿にエントリを足し、記事の frontmatter に coverId: <id> と書く
// `npm run check:covers` が 1〜3 の対応と禁止事項を確かめる。

export interface CoverMeta {
  /** 表紙が描いている比喩。DESIGN.md と同じ書き方で、1 文で書く */
  metaphor: string;
  /** 画面の読み上げ用。記事タイトルを繰り返さず、絵の内容を書く */
  alt: { en: string; ja: string };
}

export const covers = {
  'information-compression': {
    metaphor: '予測しやすい文字ほど短い符号になり、同じ文章が短く書ける。',
    alt: {
      en: 'A row of equal-sized blocks is read one by one by an orange dot; predictable blocks shrink into short codes and the message packs into a much shorter line.',
      ja: '同じ大きさのブロックの列をオレンジの点が順に読み、予測しやすいブロックほど短い符号に縮んで、全体が短い列にまとまる。',
    },
  },
  'tree-search': {
    metaphor: '索引の木を根から葉へたどり、すべてを見ずに目的のキーへ届く。',
    alt: {
      en: 'An orange dot descends a B+Tree from the root through one branch to the leaf holding the key, leaving the rest of the tree untouched.',
      ja: 'オレンジの点が B+Tree を根から一本の枝だけを通って葉までたどり、目的のキーに届く。ほかの枝には触れない。',
    },
  },
  'learning-to-see': {
    metaphor: '直線では分けられない点も、学習した表現の空間に移すと一本の線で分けられる。',
    alt: {
      en: 'Two classes of points arranged in a ring cannot be split by a straight line; mapped into a curved learned space, they separate cleanly along one line.',
      ja: '輪の形に混ざった二種類の点は直線で分けられないが、曲がった表現の空間へ移ると一本の線できれいに分かれる。',
    },
  },
  'lakebase-layers': {
    metaphor: '書き込みは WAL として流れて層に積もり、キャッシュミスしたページは層から組み立て直される。',
    alt: {
      en: 'Write-ahead log records flow from compute through safekeepers to the pageserver and settle as storage layers; on a cache miss, an orange dot fetches a page rebuilt from an image and its deltas.',
      ja: '書き込みの WAL がコンピュートから Safekeeper、Pageserver へ流れてストレージの層に積もり、キャッシュミスしたページはイメージと差分から組み立て直されて戻ってくる。',
    },
  },
  'readable-context': {
    metaphor: '読みやすいコードは文脈になる。ばらばらの行がそろい、読み手が一度で読み切って要点にまとめられる。',
    alt: {
      en: 'Ragged lines of code settle into consistent indentation and colours; an orange dot reads the whole file once and distils it into a short summary card.',
      ja: 'ばらばらだったコードの行が同じ字下げと色にそろい、オレンジの点がファイルを一度で読み切って、短い要約のカードにまとめる。',
    },
  },
  'shared-knowledge': {
    metaphor: '同じ知識だけを一か所にまとめ、見た目が似ているだけのものは分けたままにする。',
    alt: {
      en: 'Two modules hand the same piece of knowledge to one shared block, while two blocks that only look alike stay apart; a change touches just one of them.',
      ja: '二つのモジュールが同じ知識を一つの共有ブロックにまとめ、見た目が似ているだけの部品は別々のまま残る。変更はそのうち片方にだけ届く。',
    },
  },
  'convivial-tools': {
    metaphor: '人が中心にいて、道具を選び、作り変え、手放せる。',
    alt: {
      en: 'An orange hub connects to tools it chooses, turns one around to reshape it, and returns another to an open shelf.',
      ja: '中心のオレンジの点が道具を選んでつなぎ、一つの向きを変えて作り変え、もう一つを棚に戻して手放す。',
    },
  },
  'convivial-rules': {
    metaphor: 'ルールをつくり、通る人とぶつかる所を見直して、その一枚を手放す。',
    alt: {
      en: 'A fence is built section by section; where it blocks a walking path, one section is lifted away and an orange dot walks through.',
      ja: '柵が一枚ずつ立ち、人の通る道をふさいでいる一枚だけが外されて、オレンジの点がそこを通り抜ける。',
    },
  },
  'c4-zoom': {
    metaphor: '同じ地図を段階的に拡大する。システムからコンテナ、コンテナからコンポーネントへ。',
    alt: {
      en: 'A system box opens into its containers, and one container opens into its components, as an orange dot travels inward through each level.',
      ja: 'システムの箱が中のコンテナへ、さらに一つのコンテナが中のコンポーネントへと広がり、オレンジの点が一段ずつ内側へ進む。',
    },
  },
  'lakehouse-no-copy': {
    metaphor: 'アプリは行を書き、分析は同じテーブルを列で読む。コピーせずに一つのデータを両方が使う。',
    alt: {
      en: 'An application writes a row into a table while analytics reads the same table by column; where they cross, the newest value feeds a chart without a copy.',
      ja: 'アプリが表に行を書き込み、分析が同じ表を列で読む。交わった最新の値が、コピーを作らずにそのままグラフへ届く。',
    },
  },
  'cache-eviction': {
    metaphor: '追い出したページにまたアクセスが来たら後悔として学び、最近用と頻度用の境界を動かす。',
    alt: {
      en: 'Pages flow through a cache split into recent and frequent parts; when an evicted ghost page is requested again, the orange boundary shifts to give the recent side more room.',
      ja: '最近用と頻度用に分かれたキャッシュをページが流れ、追い出されたゴーストのページにまたアクセスが来ると、オレンジの境界が動いて最近用の側が広がる。',
    },
  },
  'texture-features': {
    metaphor: '式で書けない質感を、模様の統計に分け、並びの違う同じ質感として描き直す。',
    alt: {
      en: 'An orange dot scans a patterned tile, counts how often each motif appears in a small bar chart, and a new tile with the same counts but a different arrangement fills in.',
      ja: 'オレンジの点が模様のタイルを読み、それぞれの模様の数を棒グラフに数え上げると、同じ数で並びの違う新しいタイルが埋まっていく。',
    },
  },
} as const satisfies Record<string, CoverMeta>;

export type CoverId = keyof typeof covers;
export const coverIds = Object.keys(covers) as [CoverId, ...CoverId[]];
