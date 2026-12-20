// 記事の表紙の再生を管理する。
// - 表紙の HTML はつねに最終状態。.is-playing を付けている間だけ、始まりから最終状態へ動く。
// - 動きを減らす設定・JavaScript なしでは何もしない（最終状態のまま）。
// - view : 視界に半分以上入ったら 1 回だけ再生。画面外に出たら一時停止する。
// - hover: ホバー・キーボードのフォーカスで再生。タッチ端末では、視界に入ったとき 1 回だけ。
//          一覧で多数の表紙が同時に動き続けることはない。

const playing = new WeakSet<HTMLElement>();

function animationsOf(cover: HTMLElement) {
  return cover.getAnimations({ subtree: true });
}

export function playCover(cover: HTMLElement) {
  if (playing.has(cover)) return;
  playing.add(cover);
  cover.classList.remove('is-playing', 'is-settled');
  void cover.offsetWidth; // 付け直したクラスで、アニメーションを最初から始める
  cover.classList.add('is-playing');
  const animations = animationsOf(cover);
  Promise.allSettled(animations.map((animation) => animation.finished)).then(() => {
    playing.delete(cover);
    // 最終状態は HTML と同じなので、クラスを外しても見た目は変わらない
    cover.classList.remove('is-playing');
    cover.classList.add('is-settled');
  });
}

function pause(cover: HTMLElement, paused: boolean) {
  if (!playing.has(cover)) return;
  animationsOf(cover).forEach((animation) => (paused ? animation.pause() : animation.play()));
}

const initialised = new WeakSet<HTMLElement>();

export function setupCoverPlayers(root: ParentNode = document) {
  if (!document.documentElement.classList.contains('motion-ok')) return;
  const covers = [...root.querySelectorAll<HTMLElement>('[data-cover-player]')].filter((cover) => !initialised.has(cover));
  if (covers.length === 0) return;
  covers.forEach((cover) => initialised.add(cover));

  const touch = window.matchMedia('(hover: none)').matches;
  const played = new WeakSet<HTMLElement>();
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      const cover = entry.target as HTMLElement;
      if (entry.isIntersecting && entry.intersectionRatio >= 0.5) {
        if (!played.has(cover)) {
          played.add(cover);
          playCover(cover);
        } else pause(cover, false);
      } else if (!entry.isIntersecting) pause(cover, true);
    }
  }, { threshold: [0, 0.5] });

  for (const cover of covers) {
    const mode = cover.dataset.coverPlayer;
    if (mode === 'view' || touch) observer.observe(cover);
    if (mode === 'hover' && !touch) {
      const trigger = cover.closest<HTMLElement>('[data-cover-trigger]') ?? cover;
      trigger.addEventListener('pointerenter', () => playCover(cover));
      trigger.addEventListener('focusin', () => playCover(cover));
    }
    const replay = cover.querySelector<HTMLButtonElement>('[data-cover-replay]');
    if (replay) {
      replay.hidden = false;
      replay.addEventListener('click', () => playCover(cover));
    }
  }
}

