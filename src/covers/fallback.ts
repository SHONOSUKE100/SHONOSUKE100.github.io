// 表紙が登録されていない記事のための、静かな既定の表紙。
// 記事の slug から決まる「等高線の丘」と、そこへ続く道、頂上のオレンジの点を描く。
// 同じ slug なら必ず同じ絵になるので、日英で共有でき、一覧のリズムもそろう。

function hash(seed: string) {
  let h = 2166136261;
  for (let i = 0; i < seed.length; i += 1) {
    h ^= seed.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return () => {
    h ^= h << 13; h ^= h >>> 17; h ^= h << 5;
    return ((h >>> 0) % 10000) / 10000;
  };
}

const round = (value: number) => Math.round(value * 10) / 10;

/** 点の列を通る、閉じたなめらかな曲線（Catmull-Rom を 3 次ベジェにしたもの） */
function closedCurve(points: [number, number][]) {
  const n = points.length;
  let d = `M${round(points[0][0])} ${round(points[0][1])}`;
  for (let i = 0; i < n; i += 1) {
    const p0 = points[(i - 1 + n) % n], p1 = points[i], p2 = points[(i + 1) % n], p3 = points[(i + 2) % n];
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
    d += ` C${round(c1[0])} ${round(c1[1])} ${round(c2[0])} ${round(c2[1])} ${round(p2[0])} ${round(p2[1])}`;
  }
  return `${d}Z`;
}

export function fallbackCoverSvg(seed: string) {
  const random = hash(seed);
  const cx = 96 + random() * 136;
  const cy = 64 + random() * 40;
  const tilt = (random() - 0.5) * 1.4;
  const wobble = Array.from({ length: 8 }, () => 0.7 + random() * 0.55);
  const ringCount = 3 + Math.floor(random() * 3);
  const rings = Array.from({ length: ringCount }, (_, ring) => ring).map((ring) => {
    const rx = 16 + ring * 21;
    const ry = rx * 0.52;
    const points = wobble.map((w, i): [number, number] => {
      const angle = (i / wobble.length) * Math.PI * 2 + tilt;
      const k = 1 + (w - 1) * (0.4 + ring * 0.18);
      return [cx + Math.cos(angle) * rx * k, cy + Math.sin(angle) * ry * k];
    });
    return `<path d="${closedCurve(points)}" stroke="#24434a" stroke-width="${ring === 0 ? 1.5 : 1}" opacity="${(0.95 - ring * 0.15).toFixed(2)}"/>`;
  });
  // 道は左下か右下から、頂上へ向かう
  const fromLeft = cx > 160 || random() < 0.5;
  const startX = fromLeft ? 24 + random() * 40 : 256 + random() * 40;
  const side = fromLeft ? -1 : 1;
  const route = `M${round(startX)} 160 C${round(startX - side * 60)} 150 ${round(cx + side * 70)} ${round(cy + 50)} ${round(cx + side * 6)} ${round(cy + 4)}`;
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180" fill="none" stroke-linecap="round" stroke-linejoin="round">`
    + `<g class="fb-contours">${rings.join('')}</g>`
    + `<path class="fb-route" pathLength="1" d="${route}" stroke="#08232d" stroke-width="1.5" stroke-dasharray="0.012 0.018"/>`
    + `<circle class="fb-dot" cx="${round(cx)}" cy="${round(cy)}" r="5" fill="#ffad09" stroke="#08232d" stroke-width="1.5"/>`
    + `</svg>`;
}
