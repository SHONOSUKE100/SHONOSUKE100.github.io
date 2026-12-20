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
} as const satisfies Record<string, CoverMeta>;

export type CoverId = keyof typeof covers;
export const coverIds = Object.keys(covers) as [CoverId, ...CoverId[]];
