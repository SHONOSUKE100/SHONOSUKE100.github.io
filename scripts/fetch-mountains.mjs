// 山のマスターデータ（src/data/mountains.json）を Wikidata から作り直す。
//
//   node scripts/fetch-mountains.mjs
//
// - 日本百名山は、深田久弥『日本百名山』（1964）を Wikidata の Q1156761 に属する項目として取得する。
//   番号は深田の収録順（北から南）。Wikidata に番号が付いていない項目は ORDINAL_OVERRIDES で補う。
// - 百名山以外で登った山は EXTRA_MOUNTAINS に Wikidata の ID を足す。
// - Wikidata のデータは CC0。標高を補った値は国土地理院の公表値。
// - すでにある mountains.json の id は Wikidata の ID で引き継ぐので、URL や記録の参照は壊れない。
import { readFile, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';

const root = process.cwd();
const outputPath = resolve(root, 'src/data/mountains.json');
const endpoint = 'https://query.wikidata.org/sparql';
const userAgent = 'personal-site-build-script/1.0 (static site data refresh)';

const HYAKUMEIZAN = 'Q1156761';
/** Wikidata に収録順の番号がない百名山 */
const ORDINAL_OVERRIDES = {
  Q2154758: 1, // 利尻山
  Q3139453: 6, // トムラウシ山
  Q2620173: 7, // 十勝岳
  Q713836: 13, // 岩手山
  Q713826: 15, // 鳥海山
  Q31693466: 17, // 大朝日岳（朝日岳）
  Q3695789: 19, // 飯豊山
  Q2977103: 49, // 立山
  Q11573920: 69, // 瑞牆山
  Q3694522: 71, // 丹沢山
};
/** 百名山の一座の山頂として別に登録されている項目（八経ヶ岳は大峰山の最高峰） */
const EXCLUDE = new Set(['Q11391726']);
/** Wikidata に標高がない項目（国土地理院の値） */
const ELEVATION_OVERRIDES = {
  Q3047571: 1585, // 八甲田山（大岳）
  Q733710: 1592, // 阿蘇山（高岳）
};
/** Wikidata の所在地が片側の県だけになっている県境の山 */
const PREFECTURE_OVERRIDES = {
  Q6921518: [{ en: 'Tokyo', ja: '東京都' }, { en: 'Kanagawa', ja: '神奈川県' }], // 陣馬山
};
/** 百名山以外で、記録に使う山 */
const EXTRA_MOUNTAINS = [
  'Q6352347', // 武甲山
  'Q6921518', // 陣馬山
  'Q5120896', // 鋸山（千葉県）
];

const regionByPrefecture = {
  北海道: 'hokkaido',
  青森県: 'tohoku', 岩手県: 'tohoku', 宮城県: 'tohoku', 秋田県: 'tohoku', 山形県: 'tohoku', 福島県: 'tohoku',
  茨城県: 'kanto', 栃木県: 'kanto', 群馬県: 'kanto', 埼玉県: 'kanto', 千葉県: 'kanto', 東京都: 'kanto', 神奈川県: 'kanto',
  新潟県: 'chubu', 富山県: 'chubu', 石川県: 'chubu', 福井県: 'chubu', 山梨県: 'chubu', 長野県: 'chubu', 岐阜県: 'chubu', 静岡県: 'chubu', 愛知県: 'chubu',
  三重県: 'kinki', 滋賀県: 'kinki', 京都府: 'kinki', 大阪府: 'kinki', 兵庫県: 'kinki', 奈良県: 'kinki', 和歌山県: 'kinki',
  鳥取県: 'chugoku', 島根県: 'chugoku', 岡山県: 'chugoku', 広島県: 'chugoku', 山口県: 'chugoku',
  徳島県: 'shikoku', 香川県: 'shikoku', 愛媛県: 'shikoku', 高知県: 'shikoku',
  福岡県: 'kyushu', 佐賀県: 'kyushu', 長崎県: 'kyushu', 熊本県: 'kyushu', 大分県: 'kyushu', 宮崎県: 'kyushu', 鹿児島県: 'kyushu', 沖縄県: 'kyushu',
};

async function sparql(query) {
  const url = `${endpoint}?query=${encodeURIComponent(query)}`;
  const response = await fetch(url, { headers: { Accept: 'application/sparql-results+json', 'User-Agent': userAgent } });
  if (!response.ok) throw new Error(`Wikidata query failed: ${response.status} ${await response.text()}`);
  return (await response.json()).results.bindings;
}

const qid = (uri) => uri.slice(uri.lastIndexOf('/') + 1);
const values = EXTRA_MOUNTAINS.map((id) => `wd:${id}`).join(' ');
const memberFilter = `{ ?m wdt:P361 wd:${HYAKUMEIZAN} } UNION { VALUES ?m { ${values} } }`;

const [facts, prefectures] = await Promise.all([
  sparql(`SELECT ?m ?en ?ja ?coord ?elev ?ord WHERE {
    ${memberFilter}
    OPTIONAL { ?m p:P361 ?st . ?st ps:P361 wd:${HYAKUMEIZAN} . OPTIONAL { ?st pq:P1545 ?ord } }
    OPTIONAL { ?m wdt:P625 ?coord }
    OPTIONAL { ?m wdt:P2044 ?elev }
    OPTIONAL { ?m rdfs:label ?en FILTER(lang(?en) = "en") }
    OPTIONAL { ?m rdfs:label ?ja FILTER(lang(?ja) = "ja") }
  }`),
  sparql(`SELECT DISTINCT ?m ?pja ?pen WHERE {
    ${memberFilter}
    ?m wdt:P131+ ?p . ?p wdt:P31 wd:Q50337 .
    ?p rdfs:label ?pja FILTER(lang(?pja) = "ja")
    ?p rdfs:label ?pen FILTER(lang(?pen) = "en")
  }`),
]);

const items = new Map();
for (const row of facts) {
  const id = qid(row.m.value);
  if (EXCLUDE.has(id)) continue;
  const item = items.get(id) ?? { wikidata: id, en: row.en?.value, ja: row.ja?.value, ordinals: new Set(), coords: [], elevations: [] };
  if (row.ord) item.ordinals.add(Number(row.ord.value));
  if (row.coord && !item.coords.includes(row.coord.value)) item.coords.push(row.coord.value);
  if (row.elev) item.elevations.push(Number(row.elev.value));
  items.set(id, item);
}
const prefecturesById = new Map();
for (const row of prefectures) {
  const list = prefecturesById.get(qid(row.m.value)) ?? [];
  list.push({ en: row.pen.value.replace(/ Prefecture$/, ''), ja: row.pja.value });
  prefecturesById.set(qid(row.m.value), list);
}

let previous = [];
try { previous = JSON.parse(await readFile(outputPath, 'utf8')); } catch { /* 初回 */ }
const previousIds = new Map(previous.map((mountain) => [mountain.wikidata, mountain.id]));

const slugify = (value) => value
  .normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
  .replace(/^Mount\s+|^Mt\.?\s+/i, '').replace(/\s+(Mountains|Volcanic Group)$/i, '')
  .toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

const mountains = [...items.values()].map((item) => {
  const [lon, lat] = item.coords[0].replace(/^Point\(|\)$/g, '').split(' ').map(Number);
  const ordinal = ORDINAL_OVERRIDES[item.wikidata] ?? (item.ordinals.size ? Math.min(...item.ordinals) : null);
  const prefs = PREFECTURE_OVERRIDES[item.wikidata] ?? (prefecturesById.get(item.wikidata) ?? []).sort((a, b) => a.ja.localeCompare(b.ja, 'ja'));
  const elevation = ELEVATION_OVERRIDES[item.wikidata] ?? (item.elevations.length ? Math.max(...item.elevations) : null);
  if (elevation === null) throw new Error(`No elevation for ${item.wikidata} ${item.ja}`);
  return {
    wikidata: item.wikidata,
    name: { en: item.en, ja: item.ja },
    prefectures: prefs,
    region: regionByPrefecture[prefs[0]?.ja] ?? 'other',
    latitude: Number(lat.toFixed(5)),
    longitude: Number(lon.toFixed(5)),
    elevationMeters: Math.round(elevation),
    hyakumeizan: ordinal,
  };
});

// 同じ英語名（剱岳と剣山はどちらも Mount Tsurugi）は都道府県名で区別する
const baseSlugs = mountains.map((mountain) => slugify(mountain.name.en));
for (const [index, mountain] of mountains.entries()) {
  const base = baseSlugs[index];
  const duplicate = baseSlugs.filter((slug) => slug === base).length > 1;
  mountain.id = previousIds.get(mountain.wikidata) ?? (duplicate ? `${base}-${slugify(mountain.prefectures[0]?.en ?? '')}` : base);
}

mountains.sort((a, b) => (a.hyakumeizan ?? 1000) - (b.hyakumeizan ?? 1000) || a.id.localeCompare(b.id));
const numbered = mountains.filter((mountain) => mountain.hyakumeizan !== null).map((mountain) => mountain.hyakumeizan);
const missing = Array.from({ length: 100 }, (_, i) => i + 1).filter((n) => !numbered.includes(n));
if (numbered.length !== 100 || missing.length) throw new Error(`Hyakumeizan list is incomplete: ${numbered.length} entries, missing ${missing.join(', ')}`);
if (new Set(mountains.map((mountain) => mountain.id)).size !== mountains.length) throw new Error('Mountain ids are not unique.');

const ordered = mountains.map(({ id, ...rest }) => ({ id, ...rest }));
await writeFile(outputPath, `${JSON.stringify(ordered, null, 2)}\n`);
console.log(`Wrote ${ordered.length} mountains to ${outputPath}`);
