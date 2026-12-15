// @ts-check
import { defineConfig } from 'astro/config';
import { satteri } from '@astrojs/markdown-satteri';
import { defineMdastPlugin } from 'satteri';
import katex from 'katex';

// $…$ と $$…$$ を KaTeX で HTML にする。数式を書いた記事にだけ効く
const katexPlugin = defineMdastPlugin({
  name: 'katex',
  inlineMath(node, ctx) {
    ctx.replaceNode(node, { type: 'html', value: katex.renderToString(node.value, { throwOnError: true }) });
  },
  math(node, ctx) {
    ctx.replaceNode(node, { type: 'html', value: katex.renderToString(node.value, { displayMode: true, throwOnError: true }) });
  },
});

// https://astro.build/config
export default defineConfig({
  site: 'https://shonosuke100.github.io',
  i18n: {
    locales: ['en', 'ja'],
    defaultLocale: 'en',
    routing: { prefixDefaultLocale: false },
  },
  markdown: {
    processor: satteri({ features: { math: true }, mdastPlugins: [katexPlugin] }),
    // 森をテーマにした配色。紙色の背景になじむ明るい版を使う
    shikiConfig: { theme: 'everforest-light' },
  },
});
