// サイト共通の小さな動き。<html class="motion-ok"> のときだけ動かす（SiteLayout が付ける）。
// - [data-reveal]   視界に入ったら 1 回だけ出現させる
// - [data-parallax] 中の画像を、スクロールに合わせてわずかに動かす（--parallax で強さを指定）
// - choreography     各ページの HTML を変えずに、ここに書いた要素へ [data-reveal] を付ける
// - [data-reading-progress] 記事を読んでいる位置を --reading（0〜1）で伝える

const motionOk = () => document.documentElement.classList.contains('motion-ok');

// どの要素を、どの単位で出すか。items は root の中で順に --reveal-index を付けて少しずつずらす。
// 動きの中身は motion.css の「ページごとの振り付け」に書く。
const choreography: { root: string; items?: string; self?: boolean }[] = [
  { root: '.about-intro', items: ':scope > *' },
  { root: '.about-history ol', self: true, items: ':scope > li' },
  { root: '.capability-grid', items: ':scope > .capability' },
  { root: '.tech-stack-grid', items: ':scope > article' },
  { root: '.github-projects', items: ':scope > a' },
  { root: '.section-intro', self: true },
  { root: '.future-section', self: true },
  { root: '.project-card', self: true },
  { root: '.writing-year', items: '.article-row' },
];

function applyChoreography() {
  if (!motionOk()) return;
  const viewport = window.innerHeight;
  for (const { root, items, self } of choreography) {
    for (const element of document.querySelectorAll<HTMLElement>(root)) {
      if (element.closest('[data-reveal]') && !element.hasAttribute('data-reveal')) continue;
      const children = items ? [...element.querySelectorAll<HTMLElement>(items)] : [];
      // 最初から画面に入っている所は順に、スクロールで入る所は 6 個ずつの小さな波で出す
      const onScreen = element.getBoundingClientRect().top < viewport;
      if (self) {
        element.dataset.reveal = '';
        children.forEach((child, index) => child.style.setProperty('--reveal-index', String(index)));
      } else {
        children.forEach((child, index) => {
          child.dataset.reveal = '';
          child.style.setProperty('--reveal-index', String(onScreen ? Math.min(index, 8) : index % 6));
        });
      }
    }
  }
}

function setupReadingProgress() {
  const article = document.querySelector<HTMLElement>('[data-reading-progress]');
  const bar = document.querySelector<HTMLElement>('.reading-progress');
  if (!article || !bar) return;
  let queued = false;
  const update = () => {
    queued = false;
    const rect = article.getBoundingClientRect();
    const total = rect.height - window.innerHeight;
    const progress = total <= 0 ? 1 : Math.max(0, Math.min(1, -rect.top / total));
    bar.style.setProperty('--reading', progress.toFixed(4));
  };
  const request = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(update);
  };
  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request, { passive: true });
  update();
}

function setupReveal() {
  const targets = [...document.querySelectorAll<HTMLElement>('[data-reveal]:not(.is-revealed)')];
  if (targets.length === 0) return;
  if (!motionOk() || !('IntersectionObserver' in window)) {
    targets.forEach((target) => target.classList.add('is-revealed'));
    return;
  }
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      entry.target.classList.add('is-revealed');
      observer.unobserve(entry.target);
    }
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.12 });
  targets.forEach((target) => observer.observe(target));
}

function setupParallax() {
  const frames = [...document.querySelectorAll<HTMLElement>('[data-parallax]')];
  if (frames.length === 0 || !motionOk()) return;
  const visible = new Set<HTMLElement>();
  let queued = false;

  const update = () => {
    queued = false;
    const viewport = window.innerHeight;
    for (const frame of visible) {
      const rect = frame.getBoundingClientRect();
      // -1（画面の下端）〜 1（画面の上端）で、枠の中心が画面のどこにあるか
      const progress = (viewport / 2 - (rect.top + rect.height / 2)) / (viewport / 2 + rect.height / 2);
      const strength = Number(frame.dataset.parallax || 24);
      frame.style.setProperty('--parallax-y', `${(Math.max(-1, Math.min(1, progress)) * strength).toFixed(2)}px`);
    }
  };
  const request = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(update);
  };
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (entry.isIntersecting) visible.add(entry.target as HTMLElement);
      else visible.delete(entry.target as HTMLElement);
    }
    request();
  });
  frames.forEach((frame) => observer.observe(frame));
  window.addEventListener('scroll', request, { passive: true });
  window.addEventListener('resize', request, { passive: true });
}

document.documentElement.dataset.motionReady = 'true';
applyChoreography();
setupReveal();
setupParallax();
setupReadingProgress();
