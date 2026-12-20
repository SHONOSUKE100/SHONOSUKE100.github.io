// サイト共通の小さな動き。<html class="motion-ok"> のときだけ動かす（SiteLayout が付ける）。
// - [data-reveal]   視界に入ったら 1 回だけ出現させる
// - [data-parallax] 中の画像を、スクロールに合わせてわずかに動かす（--parallax で強さを指定）

const motionOk = () => document.documentElement.classList.contains('motion-ok');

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

setupReveal();
setupParallax();
