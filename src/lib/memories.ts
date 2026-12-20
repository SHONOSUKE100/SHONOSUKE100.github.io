import { getCollection, type CollectionEntry } from 'astro:content';
import type { Locale } from './writing';

export type Memory = CollectionEntry<'memories'>;
/** 公開済みの Memory は必ず日付を持つ（content.config.ts の refine で保証） */
export type DatedMemory = Memory & { data: Memory['data'] & { date: Date } };

/** 日英で共通の記録 ID。ja/ を除いたファイル名 */
export function memorySlug(memory: Memory) {
  return memory.id.replace(/^ja\//, '');
}

export function memoryHref(memory: Memory) {
  return memory.data.locale === 'ja' ? `/ja/memories/${memorySlug(memory)}/` : `/memories/${memorySlug(memory)}/`;
}

const byDateDesc = (a: Memory, b: Memory) => (b.data.date?.getTime() ?? 0) - (a.data.date?.getTime() ?? 0);

/** 公開済みの Memory を新しい順に返す */
export async function publishedMemories(locale: Locale) {
  const entries = await getCollection('memories', ({ data }) => !data.draft && data.locale === locale);
  return (entries as DatedMemory[]).sort(byDateDesc);
}

/** 地図や一覧に渡す、シリアライズできる形 */
export function memoryForMap(memory: DatedMemory) {
  const { mountain: _mountain, ...data } = memory.data;
  return { id: memory.id, ...data, date: memory.data.date.toISOString(), href: memoryHref(memory) };
}
