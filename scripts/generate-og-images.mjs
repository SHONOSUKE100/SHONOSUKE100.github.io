import { readFile, readdir, mkdir } from 'node:fs/promises';
import { relative, resolve } from 'node:path';
import { Resvg } from '@resvg/resvg-js';
import sharp from 'sharp';

const root = process.cwd();
const publicDirectory = resolve(root, 'public');
const ogVersion = process.env.GITHUB_SHA?.slice(0, 12) ?? 'local';
const outputDirectory = resolve(publicDirectory, 'og', ogVersion);
const fontPath = resolve(root, 'src/assets/fonts/NotoSansCJKjp-Regular.otf');
const profile = `data:image/png;base64,${(await readFile(resolve(publicDirectory, 'images/profile.png'))).toString('base64')}`;

async function filesIn(directory) {
  const entries = await readdir(directory, { withFileTypes: true });
  const nested = await Promise.all(entries.map(async (entry) => {
    const path = resolve(directory, entry.name);
    return entry.isDirectory() ? filesIn(path) : [path];
  }));
  return nested.flat();
}

function frontmatter(source) {
  const match = source.match(/^---\n([\s\S]*?)\n---/);
  if (!match) return {};
  const value = (key) => match[1].match(new RegExp(`^${key}:\\s*["']?(.+?)["']?\\s*$`, 'm'))?.[1]?.replace(/^['"]|['"]$/g, '');
  return {
    title: value('title'),
    locale: value('locale'),
    description: value('description'),
    summary: value('summary'),
    draft: value('draft'),
    ogImage: value('ogImage'),
    coverId: value('coverId'),
  };
}

function contentImageName(kind, locale, id) {
  return `${kind}-${locale}-${id.replace(/^ja\//, '').replaceAll('/', '-')}.png`;
}

function escapeXml(value) {
  return value.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

function titleLines(title, locale, { ja = title.length > 17 ? 14 : 17, en = 24, max = 3 } = {}) {
  let lines;
  if (locale === 'ja') {
    lines = title.match(new RegExp(`.{1,${ja}}`, 'g')) ?? [title];
  } else {
    lines = [];
    let line = '';
    for (const word of title.split(' ')) {
      if (`${line} ${word}`.trim().length > en && line) {
        lines.push(line);
        line = word;
      } else line = `${line} ${word}`.trim();
    }
    if (line) lines.push(line);
  }
  if (lines.length > max) lines = [...lines.slice(0, max - 1), `${lines[max - 1].slice(0, -1)}…`];
  return lines;
}

// 記事の表紙（src/covers/<id>/cover.svg）は最終状態の静止画なので、そのまま OG 画像に入れられる
async function coverMarkup(coverId) {
  const source = await readFile(resolve(root, 'src/covers', coverId, 'cover.svg'), 'utf8');
  return source
    .replace(/<svg[^>]*>/, '<svg x="0" y="0" width="440" height="247.5" viewBox="0 0 320 180" fill="none" stroke-linecap="round" stroke-linejoin="round">')
    .replace(/ style="[^"]*"/g, '');
}

function coverCardMarkup({ title, label, locale, cover }, offset = 0) {
  const isJapanese = locale === 'ja';
  const lines = titleLines(title, locale, { ja: 11, en: 19, max: 4 });
  const size = isJapanese ? 48 : 52;
  const lineHeight = 66;
  const text = lines.map((line, index) => `<tspan x="76" dy="${index === 0 ? 0 : lineHeight}">${escapeXml(line)}</tspan>`).join('');
  const dots = Array.from({ length: 40 }, (_, row) => Array.from({ length: 72 }, (_, col) => `<circle cx="${3 + col * 6.11}" cy="${3 + row * 6.11}" r=".75"/>`).join('')).join('');
  return `<g transform="translate(0 ${offset})">
    <rect width="1200" height="630" fill="#f8f2e8"/>
    <text x="76" y="104" fill="#a85a00" font-family="Noto Sans CJK JP" font-size="25" font-weight="700" letter-spacing="2">■  ${escapeXml(label)}</text>
    <text x="76" y="196" fill="#08232d" font-family="Noto Sans CJK JP" font-size="${size}" font-weight="700">${text}</text>
    <g transform="translate(684 150)">
      <rect width="440" height="247.5" fill="#f1e8d8"/>
      <g fill="#08232d" fill-opacity=".11">${dots}</g>
      ${cover}
      <rect width="440" height="247.5" fill="none" stroke="#08232d" stroke-width="2"/>
    </g>
    <path d="M76 512 H1124" stroke="#24434a" stroke-width="1.5"/>
    <text x="76" y="566" fill="#08232d" font-family="Noto Sans CJK JP" font-size="25" font-weight="700" letter-spacing="3">SHO IKEDA</text>
    <circle cx="1112" cy="557" r="9" fill="#ffad09" stroke="#08232d" stroke-width="2"/>
  </g>`;
}

function cardMarkup({ title, label, locale }, offset = 0) {
  const isJapanese = locale === 'ja';
  const lines = titleLines(title, locale);
  const titleSize = isJapanese ? 66 : 72;
  const lineHeight = isJapanese ? 84 : 86;
  const text = lines.map((line, index) => `<tspan x="76" dy="${index === 0 ? 0 : lineHeight}">${escapeXml(line)}</tspan>`).join('');
  return `<g transform="translate(0 ${offset})">
    <rect width="1200" height="630" fill="#f8f2e8"/>
    <rect x="865" width="335" height="630" fill="#031d27"/>
    <text x="76" y="104" fill="#b76800" font-family="Noto Sans CJK JP" font-size="27" font-weight="700" letter-spacing="2">■  ${escapeXml(label)}</text>
    <text x="76" y="220" fill="#08232d" font-family="Noto Sans CJK JP" font-size="${titleSize}" font-weight="700">${text}</text>
    <text x="76" y="558" fill="#08232d" font-family="Noto Sans CJK JP" font-size="25" font-weight="700" letter-spacing="3">SHO IKEDA</text>
    <image href="${profile}" x="898" y="220" width="270" height="405" preserveAspectRatio="xMidYMax meet"/>
  </g>`;
}

const labels = {
  en: { home: 'Portfolio', about: 'About', work: 'Projects', writing: 'Writing', memories: 'Memory Map', mountains: 'Mountains', 'not-found': '404 / Lost route', writingItem: 'Writing', memoryItem: 'Memory' },
  ja: { home: 'ポートフォリオ', about: 'プロフィール', work: 'プロジェクト', writing: '記事', memories: '思い出の地図', mountains: '山の記録', 'not-found': '404 / 迷子のページ', writingItem: '記事', memoryItem: '思い出' },
};
const staticCards = [
  ['home', 'Sho Ikeda — Build, Learn, Explore', 'Sho Ikeda — つくる、学ぶ、探究する'],
  ['about', 'About Sho', 'Sho Ikedaについて'],
  ['work', 'Selected Projects', 'プロジェクト'],
  ['writing', 'Field Notes', '記事'],
  ['memories', 'Memory Map', '思い出の地図'],
  ['mountains', 'Mountains', '山の記録'],
  ['not-found', 'Wrong Turn', '道に迷いました'],
];

await mkdir(outputDirectory, { recursive: true });
const cards = staticCards.flatMap(([page, enTitle, jaTitle]) => [
  { filename: `${page}-en.png`, title: enTitle, label: labels.en[page], locale: 'en' },
  { filename: `${page}-ja.png`, title: jaTitle, label: labels.ja[page], locale: 'ja' },
]);

for (const [kind, sourceDirectory, labelKey] of [
  ['writing', resolve(root, 'src/content/writings'), 'writingItem'],
  ['memory', resolve(root, 'src/content/memories'), 'memoryItem'],
]) {
  for (const path of (await filesIn(sourceDirectory)).filter((file) => file.endsWith('.md'))) {
    const data = frontmatter(await readFile(path, 'utf8'));
    if (data.draft === 'true' || !data.title || !['en', 'ja'].includes(data.locale)) continue;
    const id = relative(sourceDirectory, path).replace(/\.md$/, '');
    cards.push({
      filename: contentImageName(kind, data.locale, id),
      title: data.title,
      label: labels[data.locale][labelKey],
      locale: data.locale,
      cover: kind === 'writing' && data.coverId ? await coverMarkup(data.coverId) : undefined,
    });
  }
}

// 1 枚の大きな SVG にまとめると、カードが増えたときに文字列の上限を超える。12 枚ずつ描く
const batchSize = 12;
for (let start = 0; start < cards.length; start += batchSize) {
  const batch = cards.slice(start, start + batchSize);
  const spriteSvg = `<svg width="1200" height="${batch.length * 630}" viewBox="0 0 1200 ${batch.length * 630}" xmlns="http://www.w3.org/2000/svg">${batch.map((card, index) => (card.cover ? coverCardMarkup(card, index * 630) : cardMarkup(card, index * 630))).join('')}</svg>`;
  const sprite = new Resvg(spriteSvg, {
    font: {
      fontFiles: [fontPath],
      loadSystemFonts: false,
      defaultFontFamily: 'Noto Sans CJK JP',
    },
  }).render().asPng();
  await Promise.all(batch.map((card, index) => sharp(sprite).extract({ left: 0, top: index * 630, width: 1200, height: 630 }).png().toFile(resolve(outputDirectory, card.filename))));
}
console.log(`Generated Open Graph images in ${relative(root, outputDirectory)}.`);
