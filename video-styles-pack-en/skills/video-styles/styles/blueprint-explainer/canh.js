// blueprint-explainer: navy engineering drawing sheet with a fine grid; white and pale-blue lines draw themselves,
// orange dimension arrows / counters / labels, monospace lettering, a big counter that changes number on the spoken word,
// and an orange scan line that "re-plots" the sheet at every cut. Canvas 2D only (no 3D).
// Sample topic: "How many people holding hands would it take to circle the Earth?" (6 scenes). Engine: video-styles free mode.
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (background, mono lettering, line drawing, dimension arrows, counter, scan transition, frame).
//   - Each scene of kich-ban.json names a "shot" and has "tag" (title-block text) + "note" (title-block note) + "labels".
//     SHOTS below returns a list of items for the shot; for a new topic copy the closest shot and change shapes and words.
//   - Page is 1080 x 1920. Keep drawings between y = 250 and y = 1280 (the subtitle band is below, the title block at the very bottom).
//   - Timing: {word: Y.forty} starts an item when that word is said, {at: seconds} at a time; otherwise items run one after another.
//   - The picture must be a function of t only: no Math.random, Date, timers. Use api.rng(seed) for noise.

export const options = { subtitleStyle: 'classic', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
const NAVY0 = '#0B1D3A', NAVY1 = '#1B2A57', INK = '#EAF2FF', BLUE = '#8EC5FF', DIM = '#5F8FD6', OR = '#FFA42D';
const PW = 1080, PH = 1920, SCAN = 0.36, CY = 800;                 // page size, half length of the scan transition, camera centre y
const MONO = "BPMono, BeVietnamPro, Menlo, Consolas, monospace";   // DejaVu Sans Mono Bold (fonts/), falls back to system fonts
let A, BG, PAGES = [], TAGS = [];

async function loadFonts() {                                       // fonts/ sits beside canh.js; if missing, the fallback stack is used
  try {
    const f = new FontFace('BPMono', 'url(' + new URL('./fonts/DejaVuSansMono-Bold.ttf', import.meta.url).href + ')', { weight: '700' });
    await f.load(); document.fonts.add(f);
  } catch (e) { /* fallback fonts */ }
}
function makeBG(api) {                                             // navy gradient + soft glow + fine grid, made once
  const c = document.createElement('canvas'); c.width = PW; c.height = PH; const g = c.getContext('2d'), R = api.rng('bg');
  const gr = g.createRadialGradient(PW / 2, 760, 80, PW / 2, 900, 1300); gr.addColorStop(0, NAVY1); gr.addColorStop(1, NAVY0);
  g.fillStyle = gr; g.fillRect(0, 0, PW, PH);
  const glow = g.createRadialGradient(PW / 2, 760, 0, PW / 2, 760, 560); glow.addColorStop(0, 'rgba(96,150,240,0.30)'); glow.addColorStop(1, 'rgba(96,150,240,0)');
  g.fillStyle = glow; g.fillRect(0, 0, PW, PH);
  g.lineWidth = 1; g.strokeStyle = 'rgba(142,197,255,0.10)'; g.beginPath();
  for (let x = 0; x <= PW; x += 40) { g.moveTo(x + 0.5, 0); g.lineTo(x + 0.5, PH); }
  for (let y = 0; y <= PH; y += 40) { g.moveTo(0, y + 0.5); g.lineTo(PW, y + 0.5); } g.stroke();
  g.lineWidth = 2; g.strokeStyle = 'rgba(142,197,255,0.22)'; g.beginPath();
  for (let x = 0; x <= PW; x += 200) { g.moveTo(x, 0); g.lineTo(x, PH); }
  for (let y = 0; y <= PH; y += 200) { g.moveTo(0, y); g.lineTo(PW, y); } g.stroke();
  g.strokeStyle = 'rgba(234,242,255,0.5)'; g.lineWidth = 2; g.beginPath();       // small crosses where major lines meet
  for (let x = 200; x < PW; x += 200) for (let y = 200; y < PH; y += 200) { g.moveTo(x - 9, y); g.lineTo(x + 9, y); g.moveTo(x, y - 9); g.lineTo(x, y + 9); } g.stroke();
  for (let i = 0; i < 3500; i++) { g.fillStyle = 'rgba(255,255,255,' + (0.015 + R() * 0.03) + ')'; g.fillRect(R() * PW, R() * PH, 2, 2); }
  return c;
}
// monospace lettering: every character sits in a fixed cell (so it works for any language), typed left to right
function mono(g, txt, x, y, size, col, align, p, o = {}) {
  txt = String(txt).normalize('NFC'); const n = txt.length; if (!n) return null;
  let s = size; const maxW = o.maxW || 940; if (n * s * 0.62 > maxW) s = size * maxW / (n * size * 0.62);
  const cell = s * 0.62, W = n * cell; let x0 = align === 'left' ? x : align === 'right' ? x - W : x - W / 2;
  x0 = Math.max(70, Math.min(PW - 70 - W, x0));
  const shown = Math.ceil(n * A.clamp(p));
  g.save(); if (o.rot) { g.translate(x, y); g.rotate(o.rot * Math.PI / 180); g.translate(-x, -y); }
  if (o.bg) { g.fillStyle = 'rgba(11,29,58,0.94)'; g.fillRect(x0 - 12, y - s * 0.66, W + 24, s * 1.32); }
  g.font = '700 ' + Math.round(s) + 'px ' + MONO; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = col;
  for (let i = 0; i < shown; i++) g.fillText(txt[i], x0 + cell * (i + 0.5), y);
  if (o.ul && shown) { g.fillStyle = o.ul; g.fillRect(x0, y + s * 0.62, W * A.clamp(p), Math.max(4, s * 0.07)); }
  if (p < 1 && !o.noCursor) { g.fillStyle = OR; g.fillRect(x0 + cell * shown + 2, y - s * 0.48, cell * 0.55, s * 0.96); }
  g.restore(); return [x0 + cell * shown, y];
}
function lens(pts) { const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return L; }
function drawPath(g, it, p) {                                      // thin technical line, drawn up to fraction p of its length; soft glow underneath
  const pts = it.pts, L = it.L || (it.L = lens(pts)), tot = L[L.length - 1], lim = tot * A.clamp(p); if (lim <= 0) return null;
  g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); let tip = pts[0];
  for (let i = 1; i < pts.length; i++) {
    if (L[i] <= lim) { g.lineTo(pts[i][0], pts[i][1]); tip = pts[i]; }
    else { const u = (lim - L[i - 1]) / Math.max(1e-6, L[i] - L[i - 1]); tip = [A.lerp(pts[i - 1][0], pts[i][0], u), A.lerp(pts[i - 1][1], pts[i][1], u)]; g.lineTo(tip[0], tip[1]); break; }
  }
  g.save(); g.lineCap = 'round'; g.lineJoin = 'round'; g.setLineDash(it.dash || []); g.strokeStyle = it.col; const w = it.w || 5;
  g.globalAlpha = 0.16; g.lineWidth = w * 3.2; g.stroke(); g.globalAlpha = 1; g.lineWidth = w; g.stroke(); g.restore(); return tip;
}
function drawFill(g, it, p) {                                      // soft colour fill that fades in
  if (p <= 0) return null; g.save(); g.globalAlpha = (it.alpha || 0.2) * A.clamp(p); g.fillStyle = it.col; g.beginPath();
  it.pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.fill(); g.restore(); return null;
}
function drawHatch(g, it, p) {                                     // 45 degree section lines clipped to a closed shape, swept left to right
  if (p <= 0) return null; const pts = it.pts; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  pts.forEach(([x, y]) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); });
  g.save(); g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.clip();
  g.strokeStyle = it.col; g.globalAlpha = it.alpha || 0.5; g.lineWidth = it.w || 3; const gap = it.gap || 22, h = y1 - y0, lim = x0 - h + (x1 - x0 + h) * A.clamp(p);
  g.beginPath(); for (let s = x0 - h; s <= lim; s += gap) { g.moveTo(s, y1); g.lineTo(s + h, y0); } g.stroke(); g.restore(); return null;
}
function drawText(g, it, p) { if (p <= 0) return null; return mono(g, it.txt, it.x, it.y, it.size, it.col, it.align || 'center', p, it); }
function drawTicks(g, it, p) {                                     // ruler: n+1 ticks, every `major`-th one longer
  if (p <= 0) return null; const k = Math.ceil((it.n + 1) * A.clamp(p)); let tip = null;
  g.save(); g.strokeStyle = it.col || INK; g.lineCap = 'round'; g.lineWidth = 3; g.beginPath();
  for (let j = 0; j < k; j++) { const x = A.lerp(it.x0, it.x1, j / it.n), h = j % (it.major || 5) === 0 ? 38 : 20; g.moveTo(x, it.y); g.lineTo(x, it.y - h); tip = [x, it.y - h]; }
  g.stroke(); g.restore(); return tip;
}
function fmt(v, dec) {                                             // 25,046,875 in English, 25.046.875 in Vietnamese (decimal comma)
  const vi = A.lang === 'vi', s = Math.abs(v).toFixed(dec || 0).split('.'); s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, vi ? '.' : ',');
  return s.join(vi ? ',' : '.');
}
function drawCounter(g, it, p) {                                   // the big counter: boxed digits counting up; mode 'unknown' = digits flicker for ever
  if (p <= 0) return null; const size = it.size || 100, cell = size * 0.62, unit = it.unit ? ' ' + it.unit : '';
  let str; if (it.mode === 'unknown') { const f = Math.floor((A.tCanh || 0) * 12); str = it.mask.replace(/#/g, (m, k) => String(Math.floor(A.rand('un' + k + ':' + f) * 10))).replace(/,/g, A.lang === 'vi' ? '.' : ',') + unit; }
  else str = fmt(A.lerp(it.from || 0, it.to, A.ease.out(p)), it.dec) + unit;
  const W = str.length * cell + 64, H = size * 1.5, x0 = it.x - W / 2, y0 = it.y - H / 2, a = A.clamp(p * 8);
  g.save(); g.globalAlpha = a;
  g.fillStyle = 'rgba(8,20,44,0.78)'; g.fillRect(x0, y0, W, H);
  g.strokeStyle = OR; g.lineWidth = 6; g.beginPath();                                              // panel with cut corners
  const c = 22; g.moveTo(x0 + c, y0); g.lineTo(x0 + W - c, y0); g.lineTo(x0 + W, y0 + c); g.lineTo(x0 + W, y0 + H - c); g.lineTo(x0 + W - c, y0 + H); g.lineTo(x0 + c, y0 + H); g.lineTo(x0, y0 + H - c); g.lineTo(x0, y0 + c); g.closePath(); g.stroke();
  g.restore();
  mono(g, str, it.x, it.y, size, OR, 'center', 1, { noCursor: true, maxW: W });
  if (it.label) mono(g, it.label, it.x, y0 - size * 0.42, Math.min(40, size * 0.42), BLUE, 'center', A.clamp(p * 3), { noCursor: true });
  return [x0 + W, it.y];
}
function drawRing(g, it, p) {                                      // people holding hands around a circle: heads, bodies, orange hand links
  if (p <= 0) return null; const n = it.n, k = n * A.clamp(p); let tip = null;
  for (let j = 0; j < Math.ceil(k); j++) {
    const a = -Math.PI / 2 + (j / n) * Math.PI * 2, u = A.clamp(k - j), ca = Math.cos(a), sa = Math.sin(a);
    const P = (r) => [it.cx + ca * r, it.cy + sa * r], f = P(it.r), h = P(it.r + 40), top = P(it.r + 52);
    g.save(); g.globalAlpha = u; g.lineCap = 'round';
    g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(f[0], f[1]); g.lineTo(h[0], h[1]); g.stroke();
    g.fillStyle = INK; g.beginPath(); g.arc(top[0], top[1], 12, 0, Math.PI * 2); g.fill();
    const a2 = a + (Math.PI * 2) / n, ra = it.r + 30; g.strokeStyle = OR; g.lineWidth = 4;          // arms: an arc to the next person
    g.beginPath(); g.arc(it.cx, it.cy, ra, a, a2); g.stroke(); g.restore(); tip = top;
  }
  return tip;
}
const DRAW = { path: drawPath, fill: drawFill, hatch: drawHatch, text: drawText, ticks: drawTicks, counter: drawCounter, ring: drawRing };

// geometry helpers (return point lists in page coordinates)
const ell = (cx, cy, rx, ry, n = 72, a0 = 0, a1 = Math.PI * 2) => Array.from({ length: n + 1 }, (_, i) => { const a = a0 + (a1 - a0) * i / n; return [cx + rx * Math.cos(a), cy + ry * Math.sin(a)]; });
const circle = (cx, cy, r, n = 72) => ell(cx, cy, r, r, n, -Math.PI / 2, Math.PI * 1.5);
const line = (a, b) => [a, b];
function arrowHead(tip, from, s = 28) { const a = Math.atan2(tip[1] - from[1], tip[0] - from[0]); return [[tip[0] - s * Math.cos(a - 0.45), tip[1] - s * Math.sin(a - 0.45)], tip, [tip[0] - s * Math.cos(a + 0.45), tip[1] - s * Math.sin(a + 0.45)]]; }
function dim(a, b, off, label, o = {}) {                           // dimension: extension lines, orange line with arrow heads at both ends, label in the middle
  const dx = b[0] - a[0], dy = b[1] - a[1], Ln = Math.hypot(dx, dy), ux = dx / Ln, uy = dy / Ln, nx = -uy, ny = ux, sg = off < 0 ? -1 : 1;
  const a2 = [a[0] + nx * off, a[1] + ny * off], b2 = [b[0] + nx * off, b[1] + ny * off], ex = (p, q) => [q[0] + nx * 16 * sg, q[1] + ny * 16 * sg];
  const items = [
    { k: 'path', pts: line(a, ex(a, a2)), col: DIM, w: 3, d: 0.18, at: o.at },
    { k: 'path', pts: line(b, ex(b, b2)), col: DIM, w: 3, d: 0.18 },
    { k: 'path', pts: line(a2, b2), col: OR, w: 5, d: o.d || 0.45, word: o.word },
    { k: 'path', pts: arrowHead(a2, b2), col: OR, w: 5, d: 0.1 }, { k: 'path', pts: arrowHead(b2, a2), col: OR, w: 5, d: 0.1 },
  ];
  if (label) items.push({ k: 'text', txt: label, x: (a2[0] + b2[0]) / 2 + nx * 44 * sg, y: (a2[1] + b2[1]) / 2 + ny * 44 * sg, size: o.size || 52, col: o.col || OR, bg: !o.nobg, d: 0.5 });
  return items;
}
// timeline: items get start/length; {word} starts on that word; everything is squeezed to end before the scan to the next sheet
function plan(items, i, dur) {
  let cur = 0.2; const out = [];
  for (const it of items) {
    const wt = it.word ? A.wordTime(it.word, i) : null, at = wt !== null ? Math.max(0, wt - 0.08) : (it.at !== undefined ? it.at : cur);
    const d = it.d || (it.k === 'text' ? Math.max(0.35, it.txt.length * 0.045) : it.k === 'counter' ? 1.5 : it.k === 'ring' ? 2.6 : it.k === 'fill' || it.k === 'hatch' ? 0.6 : it.k === 'ticks' ? 0.8 : Math.max(0.25, (it.L = lens(it.pts))[it.L.length - 1] / 1500));
    out.push(Object.assign({}, it, { at, d })); cur = at + d + 0.05;
  }
  const end = Math.max(...out.map(o => o.at + o.d)), lim = dur - SCAN - 0.25;
  if (end > lim) { const f = lim / end; out.forEach(o => { o.at *= f; o.d *= f; }); }
  return out;
}
function cross(g, x, y, a) {                                       // the plotter cursor: orange ring + cross hair at the drawing tip
  g.save(); g.globalAlpha = a; g.strokeStyle = OR; g.lineWidth = 3.5; g.beginPath(); g.arc(x, y, 15, 0, Math.PI * 2);
  g.moveTo(x - 34, y); g.lineTo(x - 8, y); g.moveTo(x + 8, y); g.lineTo(x + 34, y); g.moveTo(x, y - 34); g.lineTo(x, y - 8); g.moveTo(x, y + 8); g.lineTo(x, y + 34); g.stroke();
  g.fillStyle = OR; g.beginPath(); g.arc(x, y, 4, 0, Math.PI * 2); g.fill(); g.restore();
}

// ============================================================ SHOTS (edit these for a new topic)
// each returns a list of items; every word on the picture comes from the scene's "labels" so a translation only edits JSON
const person = (cx, top, s, col = INK, ghostL = false) => {         // technical stick figure, arms out; s = arm span in px (also the height)
  const r = s * 0.085, hy = top + r, sh = top + s * 0.2, hip = top + s * 0.55, foot = top + s;
  return [
    { k: 'path', pts: circle(cx, hy, r, 40), col, w: 5, d: 0.25 },
    { k: 'fill', pts: [[cx - s * 0.12, sh], [cx + s * 0.12, sh], [cx + s * 0.09, hip], [cx - s * 0.09, hip]], col: BLUE, alpha: 0.25, d: 0.2 },
    { k: 'path', pts: [[cx - s * 0.12, sh], [cx + s * 0.12, sh], [cx + s * 0.09, hip], [cx - s * 0.09, hip], [cx - s * 0.12, sh]], col, w: 5, d: 0.3 },
    { k: 'path', pts: [[cx - s * 0.07, hip], [cx - s * 0.12, foot]], col, w: 5, d: 0.15 }, { k: 'path', pts: [[cx + s * 0.07, hip], [cx + s * 0.12, foot]], col, w: 5, d: 0.15 },
    { k: 'path', pts: [[cx - s / 2, sh + 12], [cx + s / 2, sh + 12]], col, w: 5, dash: ghostL ? [14, 12] : undefined, d: 0.35 },
  ];
};
const SHOTS = {
  // 1. hook: globe + the question + a counter that does not know the answer.   labels: [title 1, title 2, counter label, "EQUATOR"]
  hook_globe(L, Y) {
    const cx = 540, cy = 760, R = 300;
    const items = [
      { k: 'text', txt: L[0] || 'HOW MANY PEOPLE', x: 540, y: 290, size: 80, col: INK, at: -0.25, d: 0.55 },
      { k: 'text', txt: L[1] || 'CIRCLE THE EARTH?', x: 540, y: 385, size: 80, col: OR, d: 0.65 },
      { k: 'path', pts: circle(cx, cy, R, 90), col: INK, w: 6, at: 0.3, d: 0.9 },
      { k: 'path', pts: ell(cx, cy, R, R * 0.26), col: OR, w: 9, d: 0.7, word: Y.circle },
      { k: 'path', pts: ell(cx, cy, R * 0.42, R, 60), col: BLUE, w: 4, d: 0.35 }, { k: 'path', pts: ell(cx, cy, R * 0.78, R, 60), col: BLUE, w: 4, d: 0.35 },
      { k: 'path', pts: ell(cx, cy - R * 0.55, R * 0.835, R * 0.2, 60), col: BLUE, w: 4, d: 0.3 }, { k: 'path', pts: ell(cx, cy + R * 0.55, R * 0.835, R * 0.2, 60), col: BLUE, w: 4, d: 0.3 },
      { k: 'path', pts: [[cx, cy - R - 55], [cx, cy + R + 32]], col: INK, w: 3, dash: [22, 12], d: 0.4 },
      { k: 'path', pts: [[cx - R + 3, cy + 6], [180, 620], [100, 620]], col: OR, w: 4, d: 0.3 },
      { k: 'text', txt: L[3] || 'EQUATOR', x: 90, y: 585, size: 40, col: OR, align: 'left', d: 0.4 },
      { k: 'counter', mode: 'unknown', mask: '##,###,###', x: 540, y: 1215, size: 86, label: L[2] || 'PEOPLE NEEDED', d: 0.5, at: 1.1 },
    ];
    return items;
  },
  // 2. the trip: Earth seen from above, diameter, circumference.   labels: [title, diameter, formula, counter label]
  equator_len(L, Y) {
    const cx = 540, cy = 700, R = 250, a = [-0.55, 0.65, 1.9, 3.15, 4.4, 5.6].map(v => v + 0.0);
    const ring = ell(cx, cy, R + 52, R + 52, 90, -Math.PI / 2, Math.PI * 1.5);
    const items = [
      { k: 'text', txt: L[0] || 'THE TRIP', x: 540, y: 300, size: 84, col: INK, d: 0.5 },
      { k: 'path', pts: circle(cx, cy, R, 90), col: INK, w: 6, d: 0.8 },
      { k: 'fill', pts: circle(cx, cy, R, 60), col: BLUE, alpha: 0.12, d: 0.4 },
      { k: 'path', pts: line([cx - R, cy], [cx + R, cy]), col: BLUE, w: 4, dash: [18, 12], d: 0.4 },
      { k: 'path', pts: arrowHead([cx - R, cy], [cx, cy], 26), col: BLUE, w: 5, d: 0.1 }, { k: 'path', pts: arrowHead([cx + R, cy], [cx, cy], 26), col: BLUE, w: 5, d: 0.1 },
      { k: 'text', txt: L[1] || 'd = 12,756 km', x: cx, y: cy - 36, size: 44, col: BLUE, bg: true, d: 0.5 },
      { k: 'path', pts: ring, col: OR, w: 8, dash: [30, 16], d: 1.4, word: Y.equator },
      ...a.map((ang) => { const p = [cx + (R + 52) * Math.cos(ang), cy + (R + 52) * Math.sin(ang)], q = [cx + (R + 52) * Math.cos(ang + 0.05), cy + (R + 52) * Math.sin(ang + 0.05)];
        return { k: 'path', pts: arrowHead(q, [cx + (R + 52) * Math.cos(ang - 0.15), cy + (R + 52) * Math.sin(ang - 0.15)], 34), col: OR, w: 7, d: 0.1 }; }),
      { k: 'text', txt: L[2] || 'C = π × d', x: 540, y: 1062, size: 56, col: INK, d: 0.5 },
      { k: 'counter', to: 40075, unit: 'km', x: 540, y: 1220, size: 84, label: L[3] || 'AROUND THE EQUATOR', word: Y.forty, d: 1.6 },
    ];
    return items;
  },
  // 3. one person: arm span about 1.6 m, two people holding hands.   labels: [title, "HANDS", dimension, caption]
  one_person(L, Y) {
    const s = 460, top = 560, c1 = 310, c2 = 770, cl = [540, top + s * 0.2 + 12];
    return [
      { k: 'text', txt: L[0] || 'ONE PERSON', x: 540, y: 300, size: 84, col: INK, d: 0.5 },
      { k: 'path', pts: [[c1, top - 40], [c1, 1145]], col: DIM, w: 3, dash: [20, 12], d: 0.3, at: 0.3 }, { k: 'path', pts: [[c2, top - 40], [c2, 1145]], col: DIM, w: 3, dash: [20, 12], d: 0.3, at: 0.3 },
      ...person(c1, top, s, INK, true), ...person(c2, top, s, INK, true),
      { k: 'path', pts: circle(cl[0], cl[1], 32, 36), col: OR, w: 7, d: 0.35, word: Y.holding },
      { k: 'path', pts: [[540, cl[1] - 34], [540, cl[1] - 86]], col: OR, w: 4, d: 0.15 },
      { k: 'text', txt: L[1] || 'HANDS', x: 540, y: cl[1] - 118, size: 42, col: OR, d: 0.4 },
      ...dim([c1, 1075], [c2, 1075], 56, L[2] || '≈ 1.6 m', { word: Y.one, size: 64 }),
      { k: 'text', txt: L[3] || '1 PERSON ≈ 1.6 m', x: 540, y: 1255, size: 46, col: BLUE, d: 0.6 },
    ];
  },
  // 4. kilometres to metres.   labels: [title, line 1, line 2, line 3, ruler caption, "0"]
  to_metres(L, Y) {
    const x0 = 120, x1 = 960;
    return [
      { k: 'text', txt: L[0] || 'KM → METRES', x: 540, y: 300, size: 84, col: INK, d: 0.55 },
      { k: 'text', txt: L[1] || '40,075 km', x: 540, y: 510, size: 100, col: INK, d: 0.6 },
      { k: 'path', pts: [[540, 585], [540, 665]], col: BLUE, w: 5, d: 0.2 }, { k: 'path', pts: arrowHead([540, 665], [540, 585], 28), col: BLUE, w: 5, d: 0.1 },
      { k: 'text', txt: L[2] || '× 1,000 m per km', x: 540, y: 745, size: 56, col: OR, word: Y.metres, d: 0.6 },
      { k: 'path', pts: [[540, 815], [540, 895]], col: BLUE, w: 5, d: 0.2 }, { k: 'path', pts: arrowHead([540, 895], [540, 815], 28), col: BLUE, w: 5, d: 0.1 },
      { k: 'path', pts: [[90, 930], [990, 930], [990, 1070], [90, 1070], [90, 930]], col: OR, w: 6, d: 0.55, word: Y.forty },
      { k: 'fill', pts: [[90, 930], [990, 930], [990, 1070], [90, 1070]], col: OR, alpha: 0.12, d: 0.3 },
      { k: 'text', txt: L[3] || '= 40,075,000 m', x: 540, y: 1000, size: 88, col: INK, d: 0.8 },
      { k: 'path', pts: [[x0, 1210], [x1, 1210]], col: INK, w: 5, d: 0.4 },
      { k: 'ticks', x0, x1, y: 1210, n: 40, major: 10, col: INK, d: 0.9 },
      { k: 'text', txt: L[5] || '0', x: x0, y: 1250, size: 38, col: BLUE, d: 0.2 },
      { k: 'text', txt: L[4] || '1 km = 1,000 m', x: x1, y: 1250, size: 38, col: BLUE, align: 'right', d: 0.5 },
    ];
  },
  // 5. the division and the counter.   labels: [title, numerator, denominator, counter label, stamp, note]
  divide(L, Y) {
    return [
      { k: 'text', txt: L[0] || 'TRIP ÷ ONE REACH', x: 540, y: 290, size: 72, col: INK, d: 0.5 },
      { k: 'text', txt: L[1] || '40,075,000 m', x: 540, y: 440, size: 84, col: INK, d: 0.6 },
      { k: 'path', pts: [[120, 515], [960, 515]], col: OR, w: 7, d: 0.4, word: Y.divide },
      { k: 'text', txt: L[2] || '1.6 m', x: 540, y: 595, size: 84, col: INK, d: 0.4 },
      { k: 'counter', to: 25046875, x: 540, y: 900, size: 104, label: L[3] || 'PEOPLE', word: Y.lands, d: 1.9 },
      { k: 'path', pts: [[130, 1060], [950, 1060], [950, 1160], [130, 1160], [130, 1060]], col: OR, w: 6, d: 0.5 },
      { k: 'text', txt: L[4] || '≈ 25 MILLION', x: 540, y: 1112, size: 72, col: OR, d: 0.6 },
      { k: 'text', txt: L[5] || '1.7 m → 23.6 million', x: 540, y: 1230, size: 40, col: BLUE, d: 0.7 },
    ];
  },
  // 6. the ring of people around the planet, boats for the oceans.   labels: [title, big line, comparison, "BOATS"]
  ring_final(L, Y) {
    const cx = 540, cy = 720, r = 215;
    return [
      { k: 'text', txt: L[0] || 'HAND IN HAND', x: 540, y: 300, size: 84, col: INK, d: 0.55 },
      { k: 'path', pts: circle(cx, cy, r, 80), col: INK, w: 6, d: 0.7 },
      { k: 'fill', pts: circle(cx, cy, r, 60), col: BLUE, alpha: 0.14, d: 0.3 },
      { k: 'path', pts: ell(cx, cy, r, r * 0.26), col: OR, w: 6, d: 0.45 },
      { k: 'ring', cx, cy, r, n: 44, d: 2.6 },
      { k: 'text', txt: L[1] || '≈ 25 MILLION PEOPLE', x: 540, y: 1170, size: 62, col: OR, word: Y.shanghai, d: 0.8 },
      { k: 'text', txt: L[2] || '≈ SHANGHAI: 24.9 M (2020)', x: 540, y: 1245, size: 40, col: BLUE, d: 0.7 },
      { k: 'path', pts: [[830, 1010], [990, 1010], [962, 1056], [858, 1056], [830, 1010]], col: INK, w: 5, d: 0.35, word: Y.boats },
      { k: 'path', pts: [[910, 1010], [910, 925]], col: INK, w: 5, d: 0.15 }, { k: 'path', pts: [[910, 930], [975, 1000], [910, 1000], [910, 930]], col: OR, w: 5, d: 0.25 },
      { k: 'path', pts: Array.from({ length: 40 }, (_, i) => [800 + i * 6, 1078 + 8 * Math.sin(i * 0.9)]), col: BLUE, w: 4, d: 0.3 },
      { k: 'text', txt: L[3] || 'BOATS!', x: 990, y: 1112, size: 36, col: BLUE, align: 'right', d: 0.3 },
    ];
  },
};
const ORDER = ['hook_globe', 'equator_len', 'one_person', 'to_metres', 'divide', 'ring_final'];
const BOXES = {                                                    // main subjects, for the checker (not cut by the edge, not under a subtitle)
  hook_globe: [[236, 450, 844, 1072]], equator_len: [[188, 398, 892, 1002]], one_person: [[70, 540, 1010, 1030]],
  to_metres: [[90, 450, 990, 1075]], divide: [[120, 395, 960, 1170]], ring_final: [[210, 400, 870, 1050]],
};

// ============================================================ build once
export async function khoiTao(api) {
  A = api; await loadFonts(); BG = makeBG(api);
  const S = api.dsCanh;
  PAGES = S.map((sc, i) => {
    const name = sc.shot || ORDER[i % ORDER.length], f = SHOTS[name];
    if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
    const head = [{ k: 'text', txt: sc.tag || '', x: 92, y: 128, size: 34, col: BLUE, align: 'left', at: 0.0, d: 0.5, noCursor: true },
                  { k: 'text', txt: (i + 1) + '/' + S.length, x: 988, y: 128, size: 34, col: BLUE, align: 'right', at: 0.0, d: 0.3, noCursor: true }];
    return plan([...head, ...f(sc.labels || [], sc.sync || {})], i, sc.dur);
  });
}

// ============================================================ every frame
function drawPage(g, k, lt, y0, y1, pen) {                         // one drawing sheet at local time lt (a finished sheet stays drawn), clipped to y0..y1
  g.save(); g.beginPath(); g.rect(-50, y0, PW + 100, y1 - y0); g.clip();
  let tip = null;
  for (const it of PAGES[k]) {
    const p = (lt - it.at) / it.d; if (p <= 0) continue;
    const tp = DRAW[it.k](g, it, p); if (p < 1 && tp && it.k !== 'text' && it.k !== 'counter') tip = tp;
  }
  if (tip && pen) cross(g, tip[0], tip[1], 0.95);
  g.restore();
}
function frame(g, sc, i, n) {                                      // the fixed drawing-sheet border, zone marks and title block (not moved by the camera)
  g.save(); g.lineCap = 'butt';
  g.strokeStyle = 'rgba(142,197,255,0.9)'; g.lineWidth = 3; g.strokeRect(28, 28, PW - 56, PH - 56);
  g.strokeStyle = 'rgba(142,197,255,0.4)'; g.lineWidth = 1.5; g.strokeRect(48, 48, PW - 96, PH - 96);
  g.strokeStyle = OR; g.lineWidth = 6; g.beginPath();
  for (const [x, y, sx, sy] of [[28, 28, 1, 1], [PW - 28, 28, -1, 1], [28, PH - 28, 1, -1], [PW - 28, PH - 28, -1, -1]]) { g.moveTo(x, y + sy * 70); g.lineTo(x, y); g.lineTo(x + sx * 70, y); } g.stroke();
  g.strokeStyle = 'rgba(142,197,255,0.7)'; g.lineWidth = 2; g.beginPath();
  for (let j = 1; j < 8; j++) { const x = 28 + (PW - 56) * j / 8; g.moveTo(x, 28); g.lineTo(x, 48); g.moveTo(x, PH - 48); g.lineTo(x, PH - 28); }
  for (let j = 1; j < 14; j++) { const y = 28 + (PH - 56) * j / 14; g.moveTo(28, y); g.lineTo(48, y); g.moveTo(PW - 48, y); g.lineTo(PW - 28, y); } g.stroke();
  g.font = '700 22px ' + MONO; g.fillStyle = 'rgba(142,197,255,0.85)'; g.textAlign = 'center'; g.textBaseline = 'middle';
  for (let j = 0; j < 8; j++) { const x = 28 + (PW - 56) * (j + 0.5) / 8; g.fillText('ABCDEFGH'[j], x, 38); g.fillText('ABCDEFGH'[j], x, PH - 38); }
  // title block: [title | sheet | note]
  const X0 = 90, X1 = 990, Y0 = 1690, Y1 = 1830;
  g.fillStyle = 'rgba(8,20,44,0.7)'; g.fillRect(X0, Y0, X1 - X0, Y1 - Y0);
  g.strokeStyle = BLUE; g.lineWidth = 3; g.strokeRect(X0, Y0, X1 - X0, Y1 - Y0);
  g.beginPath(); g.moveTo(X0 + 560, Y0); g.lineTo(X0 + 560, Y0 + 70); g.moveTo(X0, Y0 + 70); g.lineTo(X1, Y0 + 70); g.stroke();
  mono(g, sc.tag || '', X0 + 16, Y0 + 35, 34, INK, 'left', 1, { noCursor: true, maxW: 530 });
  mono(g, (sc.sheet_word || 'SHEET') + ' ' + (i + 1) + '/' + n, X0 + 580, Y0 + 35, 34, OR, 'left', 1, { noCursor: true, maxW: 320 });
  mono(g, sc.note || '', X0 + 16, Y0 + 105, 32, BLUE, 'left', 1, { noCursor: true, maxW: 860 });
  g.restore();
}
export function ve(t, api) {
  A = api; const g = api.ctx, S = api.dsCanh, n = S.length, sx = api.H / PH, ox = (api.W - PW * sx) / 2;
  g.fillStyle = NAVY0; g.fillRect(0, 0, api.W, api.H);
  const z = 1 + 0.04 * api.u;                                      // slow push-in over the whole video (a drawing board being approached)
  g.save(); g.translate(ox, 0); g.scale(sx, sx); g.save();
  g.translate(PW / 2, CY); g.scale(z, z); g.translate(-PW / 2, -CY);
  g.drawImage(BG, 0, 0);
  let k = -1; for (let j = 0; j < n - 1; j++) if (Math.abs(t - S[j].t1) < SCAN) { k = j; break; }
  if (k >= 0) {                                                    // scan: the orange line sweeps down; above it the next sheet, below it the old one
    const u = api.ease.inOutCubic((t - (S[k].t1 - SCAN)) / (2 * SCAN)), ly = api.lerp(-30, PH + 30, u);
    drawPage(g, k + 1, t - S[k + 1].t0, -100, ly, true); drawPage(g, k, t - S[k].t0, ly, PH + 100, false);
    const gr = g.createLinearGradient(0, ly - 150, 0, ly); gr.addColorStop(0, 'rgba(255,164,45,0)'); gr.addColorStop(1, 'rgba(255,164,45,0.22)');
    g.fillStyle = gr; g.fillRect(0, ly - 150, PW, 150);
    g.fillStyle = OR; g.fillRect(0, ly - 3, PW, 6); g.fillStyle = 'rgba(255,230,180,0.9)'; g.fillRect(0, ly - 1, PW, 2);
  } else drawPage(g, api.canh, api.tCanh, -100, PH + 100, true);
  g.restore(); frame(g, S[api.canh], api.canh, n); g.restore();
}
export function hop(t, api) {                                      // boxes of the main subject in screen px (for qa.py)
  const sc = api.sc, b = BOXES[sc.shot] || [], s = api.H / PH, ox = (api.W - PW * s) / 2;
  return b.map(([x0, y0, x1, y1]) => [ox + x0 * s, y0 * s, ox + x1 * s, y1 * s]);
}
