import { defineCollection, reference } from 'astro:content';
import { file, glob } from 'astro/loaders';
import { z } from 'astro/zod';
import { coverIds } from './covers/registry';

const writings = defineCollection({
  loader: glob({ base: './src/content/writings', pattern: '**/*.md' }),
  schema: z.object({
    title: z.string(),
    locale: z.enum(['en', 'ja']),
    description: z.string(),
    publishedAt: z.coerce.date(),
    updatedAt: z.coerce.date().optional(),
    category: z.enum(['software-design', 'ai-engineering', 'law-technology', 'learning-data', 'engineering-systems', 'design']),
    tags: z.array(z.string()).min(1).max(3),
    draft: z.boolean().default(false),
    ogImage: z.string().optional(),
    /** src/covers/registry.ts に登録した表紙。日英の記事で同じ値を書く。なければ既定の表紙になる */
    coverId: z.enum(coverIds).optional(),
    /** 表紙の説明を、この記事だけ上書きしたいとき */
    coverAlt: z.string().optional(),
  }),
});

/** 山そのもの（マスター）。scripts/fetch-mountains.mjs が Wikidata から作る */
const mountains = defineCollection({
  loader: file('./src/data/mountains.json'),
  schema: z.object({
    wikidata: z.string().regex(/^Q\d+$/),
    name: z.object({ en: z.string(), ja: z.string() }),
    prefectures: z.array(z.object({ en: z.string(), ja: z.string() })).min(1),
    region: z.enum(['hokkaido', 'tohoku', 'kanto', 'chubu', 'kinki', 'chugoku', 'shikoku', 'kyushu', 'other']),
    latitude: z.number().min(20).max(46),
    longitude: z.number().min(122).max(154),
    elevationMeters: z.number().int().positive(),
    /** 深田久弥『日本百名山』の番号（1〜100）。百名山でなければ null */
    hyakumeizan: z.number().int().min(1).max(100).nullable(),
  }),
});

/** 登山の記録（Memory の任意項目）。山と記録を分けるので、同じ山に何度登っても数え直さない */
const mountainLog = z.object({
  /** 登った山。src/data/mountains.json の id（縦走なら複数） */
  ids: z.array(reference('mountains')).min(1),
  /** 山頂に立ったか。本人が確かめるまでは書かない（未確定として扱い、集計に入れない） */
  summitReached: z.boolean().optional(),
  route: z.string().optional(),
  distanceKm: z.number().positive().optional(),
  /** 累積標高（登り）。GPX から求めた場合は、その方法を本文に書く */
  elevationGainMeters: z.number().nonnegative().optional(),
  durationMinutes: z.number().int().positive().optional(),
  /** public/ 以下の GPX / GeoJSON（後のフェーズで地図と標高グラフに使う） */
  track: z.string().optional(),
});

const memories = defineCollection({
  loader: glob({ base: './src/content/memories', pattern: '**/*.md' }),
  schema: z.object({
    title: z.string(),
    locale: z.enum(['en', 'ja']),
    /** 下書き（draft: true）のうちは空でもよい。日付を確かめてから書く */
    date: z.coerce.date().optional(),
    summary: z.string(),
    categories: z.array(z.enum(['nature', 'study', 'travel', 'reflection', 'mountain'])).min(1),
    latitude: z.number().min(-90).max(90),
    longitude: z.number().min(-180).max(180),
    locationLabel: z.string(),
    elevationMeters: z.number().nonnegative().optional(),
    images: z.array(z.object({ src: z.string(), alt: z.string() })).default([]),
    ogImage: z.string().optional(),
    mountain: mountainLog.optional(),
    draft: z.boolean().default(false),
  }).refine((memory) => memory.draft || memory.date, { message: 'A published memory needs a date.', path: ['date'] }),
});

export const collections = { writings, memories, mountains };
