// 記事の表紙が DESIGN.md の規則を守っているかを確かめる。prebuild で実行される。
//
//   npm run check:covers
//
// - 登録簿（src/covers/registry.ts）と src/covers/<id>/ の対応
// - cover.svg：viewBox、禁止要素（script・id・外部参照など）、色のパレット
// - motion.css：自分の data-cover の中だけを動かしているか、@keyframes の名前が他の表紙と衝突しないか
// - 記事：日英で同じ coverId を使っているか
import { readdir, readFile } from 'node:fs/promises';
import { join, relative, resolve } from 'node:path';

const root = process.cwd();
const coversDir = resolve(root, 'src/covers');
const writingsDir = resolve(root, 'src/content/writings');
const palette = new Set(['#08232d', '#24434a', '#f8f2e8', '#f1e8d8', '#648b90', '#b9cbc6', '#ffad09', '#ed7700', '#53666a']);
const errors = [];
const fail = (where, message) => errors.push(`${where}: ${message}`);

const registry = await readFile(join(coversDir, 'registry.ts'), 'utf8');
const body = registry.slice(registry.indexOf('export const covers'), registry.indexOf('} as const'));
const registered = [...body.matchAll(/^ {2}'([a-z0-9-]+)': \{/gm)].map((match) => match[1]);
const directories = (await readdir(coversDir, { withFileTypes: true })).filter((entry) => entry.isDirectory()).map((entry) => entry.name);

for (const id of directories) if (!registered.includes(id)) fail(`src/covers/${id}`, 'directory is not registered in registry.ts');

const keyframeOwners = new Map();
for (const id of registered) {
  const where = `src/covers/${id}`;
  let svg = '';
  let css = '';
  try { svg = await readFile(join(coversDir, id, 'cover.svg'), 'utf8'); } catch { fail(where, 'cover.svg is missing'); }
  try { css = await readFile(join(coversDir, id, 'motion.css'), 'utf8'); } catch { fail(where, 'motion.css is missing'); }

  if (svg) {
    if (!/^<svg [^>]*viewBox="0 0 320 180"/.test(svg)) fail(`${where}/cover.svg`, 'must start with <svg … viewBox="0 0 320 180">');
    if (/\sid="/.test(svg)) fail(`${where}/cover.svg`, 'id attributes collide when covers repeat on one page; use classes');
    if (/<script|<foreignObject|<image|\son[a-z]+=/i.test(svg)) fail(`${where}/cover.svg`, 'script, foreignObject, image and event handlers are not allowed');
    if (/(?:href|url\()\s*=?\s*["']?(?:https?:|\/\/)/i.test(svg)) fail(`${where}/cover.svg`, 'external references are not allowed');
    if (/<(?:text|tspan)/.test(svg)) fail(`${where}/cover.svg`, 'do not put words in the cover; titles stay in HTML so EN/JA share one cover');
    for (const color of svg.match(/#[0-9a-f]{3,8}\b/gi) ?? []) {
      if (!palette.has(color.toLowerCase())) fail(`${where}/cover.svg`, `color ${color} is outside the cover palette (DESIGN.md)`);
    }
    if (svg.length > 12000) fail(`${where}/cover.svg`, `is ${svg.length} bytes; keep covers under 12 KB`);
  }

  if (css) {
    const withoutKeyframes = css.replace(/@keyframes[^{]+\{(?:[^{}]*\{[^{}]*\})*[^{}]*\}/g, '').replace(/\/\*[\s\S]*?\*\//g, '');
    for (const rule of withoutKeyframes.matchAll(/([^{}]+)\{[^{}]*\}/g)) {
      for (const selector of rule[1].split(',').map((part) => part.trim()).filter(Boolean)) {
        if (!selector.startsWith(`.article-cover.is-playing[data-cover='${id}']`)) fail(`${where}/motion.css`, `selector "${selector}" must start with .article-cover.is-playing[data-cover='${id}']`);
      }
    }
    for (const match of css.matchAll(/@keyframes\s+([\w-]+)/g)) {
      const owner = keyframeOwners.get(match[1]);
      if (owner && owner !== id) fail(`${where}/motion.css`, `@keyframes ${match[1]} is also defined by ${owner}`);
      keyframeOwners.set(match[1], id);
    }
    for (const match of css.matchAll(/(?<![\w-])(\d+(?:\.\d+)?)(ms|s)\b/g)) {
      const ms = Number(match[1]) * (match[2] === 's' ? 1000 : 1);
      if (ms > 6000) fail(`${where}/motion.css`, `${match[0]} is longer than the 3–5 s scene (DESIGN.md)`);
    }
    if (/infinite/.test(css)) fail(`${where}/motion.css`, 'covers play once and settle; do not loop');
  }
}

async function markdownFiles(directory) {
  const entries = await readdir(directory, { withFileTypes: true });
  return (await Promise.all(entries.map((entry) => (entry.isDirectory() ? markdownFiles(join(directory, entry.name)) : [join(directory, entry.name)])))).flat().filter((file) => file.endsWith('.md'));
}
const coverOf = async (file) => (await readFile(file, 'utf8')).match(/^---\n[\s\S]*?^coverId:\s*["']?([\w-]+)["']?\s*$/m)?.[1];
const files = await markdownFiles(writingsDir);
const bySlug = new Map();
for (const file of files) {
  const slug = relative(writingsDir, file).replace(/^ja\//, '');
  const coverId = await coverOf(file);
  if (coverId && !registered.includes(coverId)) fail(relative(root, file), `coverId "${coverId}" is not registered`);
  const list = bySlug.get(slug) ?? [];
  list.push({ file: relative(root, file), coverId });
  bySlug.set(slug, list);
}
for (const [slug, versions] of bySlug) {
  if (versions.length === 2 && versions[0].coverId !== versions[1].coverId) fail(slug, `EN and JA use different covers (${versions.map((v) => v.coverId ?? 'none').join(' / ')})`);
}

if (errors.length) {
  console.error(`Cover check failed:\n- ${errors.join('\n- ')}`);
  process.exit(1);
}
console.log(`Covers OK: ${registered.length} registered, ${[...bySlug.values()].filter((v) => v.some((x) => x.coverId)).length} articles use one.`);
