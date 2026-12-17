// whiteboard-marker: warm paper, felt-tip marker lines that draw themselves while the voice talks, 4 marker colours,
// hand lettering, simple doodles that appear on the beat of the words. Canvas 2D only (no 3D).
// Sample topic: "A tree is built from thin air" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (paper, jittered marker lines, reveal, hatching, hand lettering, the pen, camera pan).
//   - Each scene of kich-ban.json names a "shot"; SHOTS below returns the list of drawing items for it.
//     For a new topic, copy the closest shot and change the shapes, words and colours. Doodle helpers: circle, blob,
//     leaf, arrow, sun, drop, tree, check, smile, wavy, box. Positions are in a 1080 x 1920 page; keep drawings
//     between y = 260 and y = 1250 (the subtitle band is below).
//   - Timing: give an item {word: 'sun'} to start it when that word is said, or {at: seconds}. Items are squeezed
//     to finish before the scene ends.
//   - The picture must be a function of t only: no Math.random, Date, timers. Use api.rng(seed) for jitter.

export const options = { subtitleStyle: 'ink', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
const INK = '#1f2a44', RED = '#d63a2f', BLUE = '#2a6fdb', GREEN = '#2f9e44', HL = 'rgba(255,214,64,0.55)';
const PAPER = '#f7f1e3', PW = 1080, PH = 1920, GAP = 1180;     // page size and distance between pages on the long board
let A, grain, PAGES = [];

function makeGrain(api) {                                         // warm paper with specks and a soft vignette, made once
  const c = document.createElement('canvas'); c.width = PW; c.height = PH; const g = c.getContext('2d'), R = api.rng('paper');
  g.fillStyle = PAPER; g.fillRect(0, 0, PW, PH);
  for (let i = 0; i < 26000; i++) { const x = R() * PW, y = R() * PH, d = R(); g.fillStyle = d < 0.5 ? 'rgba(120,100,70,0.05)' : 'rgba(255,255,255,0.06)'; g.fillRect(x, y, 1 + R() * 2, 1 + R() * 2); }
  for (let i = 0; i < 140; i++) { const x = R() * PW, y = R() * PH, a = R() * Math.PI; g.strokeStyle = 'rgba(140,120,90,0.06)'; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 30, y + Math.sin(a) * 30); g.stroke(); }
  const v = g.createRadialGradient(PW / 2, PH * 0.45, PH * 0.25, PW / 2, PH * 0.5, PH * 0.75); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(90,70,40,0.14)');
  g.fillStyle = v; g.fillRect(0, 0, PW, PH);
  return c;
}
// marker line: points jittered once (fixed wobble, no boiling), drawn up to fraction p of its length
function jit(pts, seed, amt = 2.2) { const R = A.rng(seed); return pts.map(([x, y], i) => [x + (R() - 0.5) * amt * 2, y + (R() - 0.5) * amt * 2]); }
function lens(pts) { const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return L; }
function drawPath(g, it, p) {
  const pts = it.pts, L = it.L || (it.L = lens(pts)), tot = L[L.length - 1], lim = tot * A.clamp(p); if (lim <= 0) return null;
  g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); let tip = pts[0];
  for (let i = 1; i < pts.length; i++) {
    if (L[i] <= lim) { g.lineTo(pts[i][0], pts[i][1]); tip = pts[i]; }
    else { const u = (lim - L[i - 1]) / Math.max(1e-6, L[i] - L[i - 1]); tip = [A.lerp(pts[i - 1][0], pts[i][0], u), A.lerp(pts[i - 1][1], pts[i][1], u)]; g.lineTo(tip[0], tip[1]); break; }
  }
  const lw = (it.w || 11) * 1.35;                                  // thick enough to read on a phone and at thumbnail size
  g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = it.col; g.globalAlpha = 0.93; g.lineWidth = lw; g.stroke();
  g.globalAlpha = 0.18; g.strokeStyle = '#ffffff'; g.lineWidth = Math.max(1.5, lw * 0.22); g.stroke();       // felt-tip streak
  g.globalAlpha = 1; return tip;
}
function drawHatch(g, it, p) {                                    // marker colouring: diagonal strokes clipped to a closed shape, swept left to right
  if (p <= 0) return null; const pts = it.pts; let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
  pts.forEach(([x, y]) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); });
  g.save(); g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.clip();
  g.globalAlpha = it.alpha || 0.45; g.strokeStyle = it.col; g.lineWidth = it.w || 14; g.lineCap = 'round';
  const gap = it.gap || 20, span = (x1 - x0) + (y1 - y0), lim = x0 - (y1 - y0) + span * A.clamp(p) + (y1 - y0) * 0; let tip = null;
  for (let s = x0 - (y1 - y0); s <= lim; s += gap) { g.beginPath(); g.moveTo(s, y1); g.lineTo(s + (y1 - y0), y0); g.stroke(); tip = [s + (y1 - y0) / 2, (y0 + y1) / 2]; }
  g.restore(); return tip;
}
function drawText(g, it, p) {                                     // hand lettering revealed left to right
  if (p <= 0) return null; g.save();
  let fs = Math.round(it.size * 1.1); g.font = '400 ' + fs + 'px ' + A.fontHand; g.textBaseline = 'middle'; let w = g.measureText(it.txt).width;
  if (it.fit && w > it.fit) { fs = Math.round(fs * it.fit / w); g.font = '400 ' + fs + 'px ' + A.fontHand; w = g.measureText(it.txt).width; }     // it.fit: longer words (other languages) shrink to this width instead of colliding
  const x0 = it.align === 'left' ? 0 : -w / 2;
  const L0 = it.x + x0, dx = L0 < 50 ? 50 - L0 : (L0 + w > PW - 50 ? PW - 50 - (L0 + w) : 0);     // longer words (other languages) stay on the page
  g.translate(it.x + dx, it.y); g.rotate((it.rot || 0) * Math.PI / 180);
  g.beginPath(); g.rect(x0 - 10, -it.size, (w + 20) * A.clamp(p), it.size * 2); g.clip();
  g.fillStyle = it.col; g.globalAlpha = 0.95; g.fillText(it.txt, x0, 0); g.restore();
  const tx = x0 + w * A.clamp(p), r = (it.rot || 0) * Math.PI / 180;
  return [it.x + dx + tx * Math.cos(r), it.y + tx * Math.sin(r) + it.size * 0.25];
}
function drawHl(g, it, p) {                                       // highlighter bar behind a word
  if (p <= 0) return null; g.save(); g.globalAlpha = 1; g.fillStyle = it.col || HL; g.beginPath(); g.roundRect(it.x, it.y, it.w * A.clamp(p), it.h, 10); g.fill(); g.restore();
  return [it.x + it.w * A.clamp(p), it.y + it.h * 0.7];
}
const DRAW = { path: drawPath, hatch: drawHatch, text: drawText, hl: drawHl };

// doodle shapes (return point lists in page coordinates)
const circle = (cx, cy, r, n = 64, over = 0.08, sq = 1) => Array.from({ length: n + 1 }, (_, i) => { const a = -Math.PI / 2 + (i / n) * Math.PI * 2 * (1 + over); return [cx + r * Math.cos(a), cy + r * sq * Math.sin(a)]; });
const blob = (cx, cy, r, bumps = 8, n = 140) => Array.from({ length: n + 1 }, (_, i) => { const a = (i / n) * Math.PI * 2; const k = 1 + 0.13 * Math.abs(Math.sin(a * bumps / 2)); return [cx + r * k * Math.cos(a), cy + r * 0.86 * k * Math.sin(a)]; });
const quad = (a, c, b, n = 30) => Array.from({ length: n + 1 }, (_, i) => { const u = i / n, v = 1 - u; return [v * v * a[0] + 2 * v * u * c[0] + u * u * b[0], v * v * a[1] + 2 * v * u * c[1] + u * u * b[1]]; });
const line = (a, b, n = 12) => quad(a, [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2], b, n);
function arrowHead(b, from, s = 34) { const a = Math.atan2(b[1] - from[1], b[0] - from[0]); return [[b[0] - s * Math.cos(a - 0.5), b[1] - s * Math.sin(a - 0.5)], b, [b[0] - s * Math.cos(a + 0.5), b[1] - s * Math.sin(a + 0.5)]]; }
const leaf = (x, y, len, ang) => { const c = Math.cos(ang), s = Math.sin(ang), P = (u, v) => [x + u * c - v * s, y + u * s + v * c]; return { edge: [...quad(P(0, 0), P(len * 0.5, -len * 0.42), P(len, 0)), ...quad(P(len, 0), P(len * 0.5, len * 0.42), P(0, 0)).slice(1)], rib: line(P(-len * 0.12, 0), P(len * 0.92, 0)), veins: [0.3, 0.5, 0.7].flatMap(u => [line(P(len * u, 0), P(len * (u + 0.14), -len * 0.17), 6), line(P(len * u, 0), P(len * (u + 0.14), len * 0.17), 6)]) }; };
const drop = (x, y, r) => [...quad([x, y - r * 1.9], [x + r * 0.2, y - r * 0.9], [x + r, y]), ...Array.from({ length: 21 }, (_, i) => { const a = (i / 20) * Math.PI; return [x + r * Math.cos(a), y + r * Math.sin(a)]; }).slice(1), ...quad([x - r, y], [x - r * 0.2, y - r * 0.9], [x, y - r * 1.9]).slice(1)];
const check = (x, y, s) => [[x - s * 0.5, y], [x - s * 0.15, y + s * 0.38], [x + s * 0.6, y - s * 0.5]];
const wavy = (x0, x1, y, amp, k) => Array.from({ length: 60 }, (_, i) => { const u = i / 59; return [x0 + (x1 - x0) * u, y + amp * Math.sin(u * Math.PI * 2 * k)]; });

// timeline: items get start/length; {word} starts on that word; everything is squeezed to end before the scene ends
function plan(items, i, dur) {
  let cur = 0.15; const out = [];
  for (const it of items) {
    const wt = it.word ? A.wordTime(it.word, i) : null, at = wt !== null ? Math.max(0, wt - 0.1) : (it.at !== undefined ? it.at : cur);
    const d = it.d || (it.k === 'text' ? Math.max(0.35, it.txt.length * 0.055) : it.k === 'hatch' ? 0.7 : Math.max(0.25, (it.L = lens(it.pts))[it.L.length - 1] / 1500));
    out.push(Object.assign({}, it, { at, d })); cur = at + d + 0.06;
  }
  const end = Math.max(...out.map(o => o.at + o.d)), lim = dur - 0.75;
  if (end > lim) { const f = lim / end; out.forEach(o => { o.at *= f; o.d *= f; }); }
  return out;
}
// the marker pen at the tip (body pointing up-right), so the drawing looks hand made
function pen(g, x, y, col, lift, alpha) {
  if (alpha <= 0.01) return; g.save(); g.globalAlpha = alpha; g.translate(x + lift * 10, y - lift * 22); g.rotate(-0.62);
  g.fillStyle = 'rgba(60,40,20,0.18)'; g.beginPath(); g.roundRect(14, -6 + 26 + lift * 18, 300, 50, 22); g.fill();      // shadow
  g.fillStyle = '#3b3b3b'; g.beginPath(); g.moveTo(0, 0); g.lineTo(26, -12); g.lineTo(26, 12); g.closePath(); g.fill();     // nib
  g.fillStyle = col; g.fillRect(-2, -3, 8, 6);
  g.fillStyle = '#fbfaf6'; g.beginPath(); g.roundRect(24, -24, 210, 48, 12); g.fill(); g.strokeStyle = '#2a2a2a'; g.lineWidth = 3; g.stroke();
  g.fillStyle = col; g.beginPath(); g.roundRect(150, -24, 18, 48, 4); g.fill(); g.beginPath(); g.roundRect(232, -26, 86, 52, 16); g.fill(); g.stroke();
  g.restore();
}

// ============================================================ SHOTS (edit these for a new topic)
// each returns a list of items; labels for words in the picture come from the scene's "labels" (so another language can replace them)
const SHOTS = {
  // 1. hook: a tree and the big question.        labels: [title, big word, sync word for the big word]
  tree_air(L) {
    const crown = blob(540, 640, 250, 9);
    return [
      { k: 'text', txt: L[0] || 'A TREE IS MADE OF...', x: 540, y: 330, size: 92, col: INK, rot: -2, d: 0.7, at: -0.3 },
      { k: 'path', pts: jit([...line([505, 1180], [500, 820]), ...line([500, 820], [460, 760], 4)], 't1'), col: INK, w: 12, at: 0.45, d: 0.35 },
      { k: 'path', pts: jit(line([585, 1180], [580, 820]), 't2'), col: INK, w: 12, d: 0.3 },
      { k: 'path', pts: jit(crown, 't3', 3), col: GREEN, w: 12, d: 0.8 },
      { k: 'hatch', pts: crown, col: GREEN, alpha: 0.35, d: 0.6 },
      { k: 'path', pts: jit(line([330, 1182], [760, 1182]), 't4'), col: INK, w: 10, d: 0.25 },
      { k: 'text', txt: L[1] || 'AIR?!', x: 770, y: 1000, size: 120, col: RED, rot: 8, word: L[2] || 'air', d: 0.5 },
      { k: 'path', pts: jit(circle(770, 1000, 125, 50, 0.1, 0.62), 't5'), col: RED, w: 9, d: 0.4 },
    ];
  },
  // 2. leaves breathe in carbon dioxide.        labels: [bottom caption, (unused), sync word for the molecules]
  leaf_co2(L) {
    const lf = leaf(250, 860, 600, -0.32), items = [
      { k: 'path', pts: jit(lf.edge, 'l1'), col: GREEN, w: 12, at: 0.1, d: 0.9 },
      { k: 'hatch', pts: lf.edge, col: GREEN, alpha: 0.32, d: 0.5 },
      { k: 'path', pts: jit(lf.rib, 'l2'), col: GREEN, w: 9, d: 0.35 },
      ...lf.veins.map((v, j) => ({ k: 'path', pts: jit(v, 'lv' + j, 1.2), col: GREEN, w: 7, d: 0.1 })),
    ];
    [[260, 400], [600, 300], [830, 470]].forEach(([x, y], j) => {
      items.push({ k: 'path', pts: jit(circle(x, y, 50, 36, 0.06), 'co' + j), col: INK, w: 8, word: j === 0 ? (L[2] || 'carbon') : undefined, d: 0.22 });
      items.push({ k: 'path', pts: jit(circle(x - 92, y, 40, 30, 0.06), 'oa' + j), col: RED, w: 8, d: 0.18 });
      items.push({ k: 'path', pts: jit(circle(x + 92, y, 40, 30, 0.06), 'ob' + j), col: RED, w: 8, d: 0.18 });
      items.push({ k: 'text', txt: 'C', x, y: y + 2, size: 56, col: INK, d: 0.12 });
      items.push({ k: 'text', txt: 'O', x: x - 92, y: y + 2, size: 44, col: RED, d: 0.08 }, { k: 'text', txt: 'O', x: x + 92, y: y + 2, size: 44, col: RED, d: 0.08 });
      const a = [x + 10, y + 70], b = [x * 0.55 + 300, y + 290]; items.push({ k: 'path', pts: jit([...quad(a, [a[0] + 60, (a[1] + b[1]) / 2], b, 16), ...arrowHead(b, [a[0] + 60, (a[1] + b[1]) / 2], 30)], 'ar' + j), col: BLUE, w: 8, d: 0.3 });
    });
    items.push({ k: 'text', txt: L[0] || 'CO2 from the air', x: 540, y: 1180, size: 74, col: INK, rot: -1, d: 0.6 });
    return items;
  },
  // 3. roots drink water, send it up the trunk. labels: [word 'water', formula, sync word roots, sync word trunk]
  roots_water(L) {
    const items = [
      { k: 'path', pts: jit(wavy(120, 960, 760, 8, 3), 'g1'), col: INK, w: 10, at: 0.1, d: 0.4 },
      { k: 'path', pts: jit(line([510, 300], [505, 760]), 'tr1'), col: INK, w: 12, d: 0.25 },
      { k: 'path', pts: jit(line([590, 300], [585, 760]), 'tr2'), col: INK, w: 12, d: 0.25 },
    ];
    [[[545, 760], [430, 900], [300, 960]], [[545, 760], [560, 940], [480, 1100]], [[545, 760], [690, 900], [820, 1000]], [[545, 760], [620, 1000], [700, 1150]]]
      .forEach((r, j) => items.push({ k: 'path', pts: jit(quad(r[0], r[1], r[2], 20), 'rt' + j), col: '#8a5a2b', w: 9, word: j === 0 ? (L[2] || 'roots') : undefined, d: 0.22 }));
    [[300, 1040], [470, 1180], [700, 1060], [860, 1150]].forEach(([x, y], j) => { items.push({ k: 'path', pts: jit(drop(x, y, 26), 'dr' + j, 1.2), col: BLUE, w: 8, d: 0.2 }); });
    items.push({ k: 'hatch', pts: [[492, 740], [492, 320], [602, 320], [602, 740]], col: BLUE, alpha: 0.3, gap: 18, word: L[3] || 'trunk', d: 0.7 });
    for (let j = 0; j < 3; j++) { const y = 690 - j * 150; items.push({ k: 'path', pts: jit([...line([548, y], [548, y - 90], 6), ...arrowHead([548, y - 90], [548, y], 24)], 'up' + j), col: BLUE, w: 8, d: 0.15 }); }
    items.push({ k: 'text', txt: L[0] || 'water', x: 830, y: 520, size: 84, col: BLUE, rot: -4, d: 0.4 });
    items.push({ k: 'text', txt: L[1] || 'H2O', x: 250, y: 560, size: 76, col: INK, rot: 3, d: 0.3 });
    return items;
  },
  // 4. sunlight gives the energy to join them.  labels: [word 'energy', bottom caption, sync word for the rays]
  sun_energy(L) {
    const items = [{ k: 'path', pts: jit(circle(270, 470, 120, 56, 0.08), 's1'), col: '#e8a317', w: 12, at: 0.1, d: 0.45 },
      { k: 'hatch', pts: circle(270, 470, 116, 40, 0), col: '#ffc531', alpha: 0.5, gap: 16, d: 0.4 }];
    for (let j = 0; j < 10; j++) { const a = j / 10 * Math.PI * 2, c = [270 + Math.cos(a) * 155, 470 + Math.sin(a) * 155], e = [270 + Math.cos(a) * 215, 470 + Math.sin(a) * 215]; items.push({ k: 'path', pts: jit(line(c, e, 4), 'ray' + j, 1), col: '#e8a317', w: 10, d: 0.07 }); }
    const lf = leaf(560, 1000, 380, -0.5);
    items.push({ k: 'path', pts: jit(lf.edge, 'sl'), col: GREEN, w: 11, d: 0.5 }, { k: 'hatch', pts: lf.edge, col: GREEN, alpha: 0.3, d: 0.35 });
    [[420, 600, 600, 850], [380, 640, 520, 900], [470, 560, 700, 800]].forEach(([a, b, c, d], j) => { const p = [[a, b], [c, d]]; items.push({ k: 'path', pts: jit([...line(p[0], p[1], 8), ...arrowHead(p[1], p[0], 28)], 'sa' + j), col: '#e8a317', w: 9, word: j === 0 ? (L[2] || 'power') : undefined, d: 0.2 }); });
    items.push({ k: 'path', pts: jit([[700, 380], [640, 520], [720, 520], [650, 680]], 'zz'), col: RED, w: 11, d: 0.3 });
    items.push({ k: 'text', txt: L[0] || 'energy!', x: 780, y: 260, size: 88, col: RED, rot: -6, d: 0.4, fit: 440 });
    items.push({ k: 'text', txt: L[1] || 'carbon + water', x: 560, y: 1200, size: 66, col: INK, rot: -1, d: 0.5 });
    return items;
  },
  // 5. the result: sugar + oxygen.              labels: [top line, word sugar, sync sugar, 'to grow', sync oxygen, 'we breathe it']
  equation(L) {
    return [
      { k: 'text', txt: L[0] || 'CO2 + H2O + light', x: 540, y: 420, size: 86, col: INK, rot: -1, at: 0.1, d: 0.8 },
      { k: 'path', pts: jit([...line([540, 500], [540, 640], 8), ...arrowHead([540, 640], [540, 500], 34)], 'eq1'), col: INK, w: 11, d: 0.25 },
      { k: 'hl', x: 150, y: 700, w: 340, h: 92, word: L[2] || 'sugar', d: 0.3 },
      { k: 'text', txt: L[1] || 'sugar', x: 320, y: 745, size: 92, col: GREEN, rot: -2, d: 0.35 },
      { k: 'text', txt: '+', x: 540, y: 745, size: 92, col: INK, d: 0.1 },
      { k: 'text', txt: 'O2', x: 740, y: 745, size: 100, col: BLUE, rot: 2, word: L[4] || 'oxygen', d: 0.25 },
      { k: 'path', pts: jit(circle(740, 748, 105, 50, 0.1, 0.7), 'o2c'), col: BLUE, w: 9, d: 0.35 },
      { k: 'path', pts: jit([...quad([330, 830], [300, 930], [260, 990], 12), ...arrowHead([260, 990], [300, 930], 26)], 'ga'), col: GREEN, w: 8, d: 0.2 },
      { k: 'text', txt: L[3] || 'to grow', x: 250, y: 1060, size: 70, col: GREEN, rot: -3, d: 0.35 },
      { k: 'path', pts: jit([...quad([750, 840], [790, 930], [830, 990], 12), ...arrowHead([830, 990], [790, 930], 26)], 'ba'), col: BLUE, w: 8, d: 0.2 },
      { k: 'text', txt: L[5] || 'we breathe it', x: 800, y: 1060, size: 70, col: BLUE, rot: 3, d: 0.4 },
    ];
  },
  // 6. a tree is mostly air and sunshine.       labels: [AIR, WATER, LIGHT, sync word air, sync word light]
  tree_final(L) {
    const crown = blob(540, 610, 230, 9);
    return [
      { k: 'path', pts: jit(line([505, 1100], [500, 790]), 'f1'), col: INK, w: 12, at: 0.1, d: 0.25 },
      { k: 'path', pts: jit(line([585, 1100], [580, 790]), 'f2'), col: INK, w: 12, d: 0.25 },
      { k: 'path', pts: jit(crown, 'f3', 3), col: GREEN, w: 12, d: 0.6 },
      { k: 'hatch', pts: crown, col: GREEN, alpha: 0.35, d: 0.45 },
      { k: 'path', pts: jit(circle(480, 590, 14, 14, 0.1), 'f4', 0.5), col: INK, w: 9, d: 0.08 },
      { k: 'path', pts: jit(circle(600, 590, 14, 14, 0.1), 'f4b', 0.5), col: INK, w: 9, d: 0.08 },
      { k: 'path', pts: jit(quad([470, 660], [540, 720], [610, 660], 14), 'f5', 0.6), col: INK, w: 9, d: 0.15 },
      { k: 'text', txt: L[0] || 'AIR', x: 190, y: 360, size: 92, col: BLUE, rot: -8, word: L[3] || 'air', d: 0.3 },
      { k: 'text', txt: L[1] || 'WATER', x: 840, y: 380, size: 84, col: BLUE, rot: 7, d: 0.35 },
      { k: 'text', txt: L[2] || 'LIGHT', x: 540, y: 300, size: 88, col: '#e8a317', rot: -2, word: L[4] || 'sunshine', d: 0.35 },
      { k: 'path', pts: jit(line([330, 1102], [760, 1102]), 'f6'), col: INK, w: 10, d: 0.2 },
      { k: 'path', pts: jit(check(860, 1000, 150), 'f7', 1), col: RED, w: 14, d: 0.3 },
    ];
  },
};
const ORDER = ['tree_air', 'leaf_co2', 'roots_water', 'sun_energy', 'equation', 'tree_final'];

// ============================================================ build once
export function khoiTao(api) {
  A = api; grain = makeGrain(api);
  PAGES = api.dsCanh.map((sc, i) => {
    const name = sc.shot || ORDER[i % ORDER.length], f = SHOTS[name];
    if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
    return plan(f(sc.labels || []), i, sc.dur);
  });
}

// camera over the long board: one page per scene, a quick slide at every cut, a slow push-in inside each scene
function camAt(api, t) {
  const S = api.dsCanh; let x = 0;
  const i = api.canh; x = i * GAP;
  for (let k = 0; k < S.length - 1; k++) { const c = S[k].t1, u = (t - (c - 0.42)) / 0.84; if (u > 0 && u < 1) { x = api.lerp(k * GAP, (k + 1) * GAP, api.ease.inOutCubic(u)); break; } }
  const z = 1.08 + 0.035 * api.ease.inOut(api.tCanh / api.dur);
  return { x, z };
}

// ============================================================ every frame
export function ve(t, api) {
  A = api; const g = api.ctx, cam = camAt(api, t), sx = api.W / PW;
  g.fillStyle = PAPER; g.fillRect(0, 0, api.W, api.H);
  g.save(); g.scale(sx, sx); g.translate(PW / 2, PH * 0.42); g.scale(cam.z, cam.z); g.translate(-PW / 2 - cam.x, -PH * 0.42);
  const k0 = Math.max(0, Math.floor(cam.x / GAP)), k1 = Math.min(PAGES.length - 1, k0 + 1);
  for (let k = k0; k <= k1; k++) g.drawImage(grain, k * GAP - (GAP - PW) / 2, 0, GAP, PH);
  let tipInfo = null;
  for (let k = k0; k <= k1; k++) {
    g.save(); g.translate(k * GAP, 0);
    const lt = t - api.dsCanh[k].t0;                              // time inside page k (a finished page stays drawn)
    for (const it of PAGES[k]) {
      const p = (lt - it.at) / it.d; if (p <= 0) continue;
      const tip = DRAW[it.k](g, it, p);
      if (k === api.canh && p < 1 && tip) tipInfo = { x: tip[0] + k * GAP, y: tip[1], col: it.col === HL || !it.col ? INK : it.col };
    }
    g.restore();
  }
  // pen: at the tip while drawing; between items it glides (lifted) to the next start; rests at the right when done
  const items = PAGES[api.canh], lt = api.tCanh, base = api.canh * GAP;
  let pp = null;
  if (tipInfo) pp = Object.assign({ lift: 0 }, tipInfo);
  else {
    const next = items.find(it => it.at > lt), prev = items.filter(it => it.at + it.d <= lt).pop();
    const rest = { x: base + 860, y: 1150 };
    const endOf = (it) => { const p = it.k === 'text' ? [it.x + 60, it.y] : it.k === 'hl' ? [it.x + it.w, it.y + it.h] : it.pts[it.pts.length - 1]; return { x: base + p[0], y: p[1] }; };
    const startOf = (it) => { const p = it.k === 'text' ? [it.x - 60, it.y] : it.k === 'hl' ? [it.x, it.y + it.h] : it.pts[0]; return { x: base + p[0], y: p[1] }; };
    const a = prev ? endOf(prev) : rest, b = next ? startOf(next) : rest, t0 = prev ? prev.at + prev.d : 0, t1 = next ? next.at : t0 + 0.6;
    const u = api.ease.inOut((lt - t0) / Math.max(0.05, t1 - t0)), col = (next || prev || {}).col || INK;
    pp = { x: api.lerp(a.x, b.x, u), y: api.lerp(a.y, b.y, u) - Math.sin(u * Math.PI) * 40, col: col === HL ? INK : col, lift: Math.sin(u * Math.PI) };
    if (!next) pp.done = api.clamp(1 - (lt - t0 - 0.25) / 0.45);         // page finished: the pen leaves instead of sitting on the edge
  }
  const fade = api.clamp((api.dur - lt - 0.35) / 0.3) * api.clamp(lt / 0.15 + 0.3);
  pen(g, pp.x, pp.y, pp.col, pp.lift, fade * (pp.done === undefined ? 1 : pp.done));
  g.restore();
}
