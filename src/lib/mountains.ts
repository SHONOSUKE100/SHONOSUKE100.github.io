import { getCollection, type CollectionEntry } from 'astro:content';
import { memoryHref, memorySlug, type Memory } from './memories';
import type { Locale } from './writing';

export type Mountain = CollectionEntry<'mountains'>;

export const HYAKUMEIZAN_TOTAL = 100;

export const regionLabels: Record<Mountain['data']['region'], Record<Locale, string>> = {
  hokkaido: { en: 'Hokkaido', ja: '北海道' },
  tohoku: { en: 'Tohoku', ja: '東北' },
  kanto: { en: 'Kanto', ja: '関東' },
  chubu: { en: 'Chubu', ja: '中部' },
  kinki: { en: 'Kinki', ja: '近畿' },
  chugoku: { en: 'Chugoku', ja: '中国' },
  shikoku: { en: 'Shikoku', ja: '四国' },
  kyushu: { en: 'Kyushu', ja: '九州' },
  other: { en: 'Other', ja: 'その他' },
};

export function mountainName(mountain: Mountain, locale: Locale) {
  return mountain.data.name[locale];
}

export function prefectureLabel(mountain: Mountain, locale: Locale) {
  return mountain.data.prefectures.map((prefecture) => prefecture[locale]).join(locale === 'ja' ? '・' : ' / ');
}

export function formatElevation(meters: number, locale: Locale) {
  return `${meters.toLocaleString(locale === 'ja' ? 'ja-JP' : 'en-US')} m`;
}

export async function allMountains() {
  return (await getCollection('mountains')).sort((a, b) => (a.data.hyakumeizan ?? 1000) - (b.data.hyakumeizan ?? 1000));
}

/** 一つの登山の記録。日英の Memory を記録 ID（slug）で一つにまとめたもの */
export interface Ascent {
  recordId: string;
  memory: Memory;
  href: string;
  mountains: Mountain[];
  /** true: 登頂を確認済み / false: 登頂していない / undefined: 未確定 */
  summitReached: boolean | undefined;
  draft: boolean;
}

export interface MountainStats {
  /** 公開済みの登山記録の数（再登頂も 1 回ずつ数える） */
  records: number;
  /** 登頂を確認できた、ユニークな山の数 */
  uniquePeaks: number;
  /** 登頂を確認できた、ユニークな百名山の数 */
  hyakumeizan: number;
  /** 百名山のうち、まだ登頂を確認していない数 */
  hyakumeizanRemaining: number;
  /** 登頂したかどうかが未入力の記録の数 */
  unconfirmed: number;
  /** 確認待ちの下書き（開発中だけ数える） */
  drafts: number;
  summitedIds: Set<string>;
}

/**
 * 登山の記録と集計を返す。
 * - 日英どちらかにしかない記録も 1 件として数え、表示は locale の版を優先する。
 * - 集計に使うのは、公開済みで summitReached: true の記録だけ。
 * - includeDrafts（開発サーバーでは既定で true）は下書きを一覧に出すが、集計には入れない。
 */
export async function mountainJournal(locale: Locale, { includeDrafts = import.meta.env.DEV } = {}) {
  const mountains = await allMountains();
  const byId = new Map(mountains.map((mountain) => [mountain.id, mountain]));
  const entries = await getCollection('memories', ({ data }) => data.mountain !== undefined && (includeDrafts || !data.draft));

  const records = new Map<string, Memory>();
  for (const entry of entries) {
    const id = memorySlug(entry);
    const current = records.get(id);
    if (!current || (current.data.locale !== locale && entry.data.locale === locale)) records.set(id, entry);
  }

  const ascents: Ascent[] = [...records.entries()].map(([recordId, memory]) => ({
    recordId,
    memory,
    href: memoryHref(memory),
    mountains: memory.data.mountain!.ids.map(({ id }) => {
      const mountain = byId.get(id);
      if (!mountain) throw new Error(`Unknown mountain "${id}" in memory ${memory.id}`);
      return mountain;
    }),
    summitReached: memory.data.mountain!.summitReached,
    draft: memory.data.draft,
  })).sort((a, b) => Number(a.draft) - Number(b.draft) || (b.memory.data.date?.getTime() ?? 0) - (a.memory.data.date?.getTime() ?? 0));

  const published = ascents.filter((ascent) => !ascent.draft);
  const summitedIds = new Set(published.filter((ascent) => ascent.summitReached === true).flatMap((ascent) => ascent.mountains.map((mountain) => mountain.id)));
  const hyakumeizan = [...summitedIds].filter((id) => byId.get(id)?.data.hyakumeizan != null).length;
  const stats: MountainStats = {
    records: published.length,
    uniquePeaks: summitedIds.size,
    hyakumeizan,
    hyakumeizanRemaining: HYAKUMEIZAN_TOTAL - hyakumeizan,
    unconfirmed: published.filter((ascent) => ascent.summitReached === undefined).length,
    drafts: ascents.length - published.length,
    summitedIds,
  };
  return { mountains, ascents, stats };
}

/** 地図・ドットマップに渡す、シリアライズできる形 */
export function mountainsForMap(mountains: Mountain[], ascents: Ascent[], locale: Locale) {
  return mountains.map((mountain) => {
    const logs = ascents.filter((ascent) => ascent.mountains.some((item) => item.id === mountain.id));
    const confirmed = logs.some((ascent) => !ascent.draft && ascent.summitReached === true);
    return {
      id: mountain.id,
      name: mountainName(mountain, locale),
      prefecture: prefectureLabel(mountain, locale),
      elevation: mountain.data.elevationMeters,
      hyakumeizan: mountain.data.hyakumeizan,
      lat: mountain.data.latitude,
      lng: mountain.data.longitude,
      status: confirmed ? 'summited' : logs.length > 0 ? 'logged' : 'unclimbed',
      photo: logs.map((ascent) => ascent.memory.data.images[0]?.src).find(Boolean) ?? null,
      href: logs[0]?.href ?? null,
    } as const;
  }).filter((mountain) => mountain.hyakumeizan !== null || mountain.status !== 'unclimbed');
}
