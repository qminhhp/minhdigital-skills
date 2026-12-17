// newsprint-editorial: cream newsprint with paper grain, bold serif headlines, a yellow highlighter bar that sweeps behind the key words,
// cut-paper objects (white scissor edge + drop shadow), charts that draw themselves (bars grow, lines run), a paper clock, rule cards,
// and page turns (the old page folds away, or a new sheet slides up). Canvas 2D only (no 3D).
// Sample topic: "Why do we need a leap year?" (6 scenes, every number checkable). Engine: video-styles free mode.
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (paper, serif text, headline + highlighter, paper cut-outs, bars, clock, stamp, page turn).
//   - Each scene of kich-ban.json names a "shot" and has "kicker" (small red words in the masthead), "source" (footer line),
//     "turn" ('flip' | 'slide': how the page arrives), "labels" (every word on the picture) and "sync" (name -> spoken word).
//   - Page is 1080 x 1920. Keep drawings between y = 480 and y = 1280 (headline above, subtitle band below, source line at the bottom).
//   - Timing: {word: Y.name} starts an item when that word is said, {at: seconds} at a time; otherwise items run one after another.
//   - The picture must be a function of t only: no Math.random, Date, timers. Use api.rng(seed) for the rough scissor edges.

export const options = { subtitleStyle: 'label', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
const PAPER = '#F2EAD3', INK = '#1B1A17', RED = '#D8442F', YEL = '#FFD23F', BLUE = '#2F6DB5', GREEN = '#3E9B5A', ORG = '#F4A21D', CREAM = '#FFFAEC', SKY = '#BFE0F5', GREY = '#8C8470';
const PW = 1080, PH = 1920, TURN = 0.7;                            // page size, length of a page turn
const SERIF_B = "NPSerifB, Georgia, 'Times New Roman', serif", SERIF = "NPSerif, Georgia, 'Times New Roman', serif";
let A, GR, TEX, PAGES = [], LT = 0, SYNC = [];

async function loadFonts() {                                       // fonts/ sits beside canh.js; if missing, the fallback stack is used
  for (const [name, file, w] of [['NPSerifB', 'DejaVuSerif-Bold.ttf', '700'], ['NPSerif', 'DejaVuSerif.ttf', '400']]) {
    try { const f = new FontFace(name, 'url(' + new URL('./fonts/' + file, import.meta.url).href + ')', { weight: w }); await f.load(); document.fonts.add(f); } catch (e) { /* fallback fonts */ }
  }
}
function makePaper(api) {                                          // newsprint: cream, fibres, specks, faint halftone dots, yellowed edges; made once
  const c = document.createElement('canvas'); c.width = PW; c.height = PH; const g = c.getContext('2d'), R = api.rng('paper');
  g.fillStyle = PAPER; g.fillRect(0, 0, PW, PH);
  for (let i = 0; i < 30000; i++) { const x = R() * PW, y = R() * PH, d = R(); g.fillStyle = d < 0.55 ? 'rgba(110,90,55,0.06)' : 'rgba(255,255,255,0.08)'; g.fillRect(x, y, 1 + R() * 2, 1 + R() * 2); }
  for (let i = 0; i < 260; i++) { const x = R() * PW, y = R() * PH, a = (R() - 0.5) * 0.6; g.strokeStyle = 'rgba(120,100,60,0.07)'; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 46, y + Math.sin(a) * 46); g.stroke(); }
  g.fillStyle = 'rgba(120,95,50,0.05)';                            // halftone dots fading out from the bottom edge
  for (let y = PH - 260; y < PH; y += 12) for (let x = ((y / 12) % 2) * 6; x < PW; x += 12) { const r = 0.4 + 2.4 * (y - (PH - 260)) / 260; g.beginPath(); g.arc(x, y, r, 0, Math.PI * 2); g.fill(); }
  const v = g.createRadialGradient(PW / 2, PH * 0.48, PH * 0.3, PW / 2, PH * 0.5, PH * 0.78); v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(150,115,50,0.20)');
  g.fillStyle = v; g.fillRect(0, 0, PW, PH);
  return c;
}
function makeTexture(api) {                                        // light fibre texture multiplied over coloured paper, made once
  const c = document.createElement('canvas'); c.width = PW; c.height = PH; const g = c.getContext('2d'), R = api.rng('tex');
  g.fillStyle = '#ffffff'; g.fillRect(0, 0, PW, PH);
  for (let i = 0; i < 22000; i++) { g.fillStyle = 'rgba(90,80,60,' + (0.04 + R() * 0.07) + ')'; g.fillRect(R() * PW, R() * PH, 1 + R() * 2, 1 + R() * 2); }
  for (let i = 0; i < 200; i++) { const x = R() * PW, y = R() * PH, a = R() * Math.PI; g.strokeStyle = 'rgba(80,70,50,0.07)'; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 36, y + Math.sin(a) * 36); g.stroke(); }
  return c;
}
// ---- shapes (point lists in page coordinates); "rough" gives the slightly uneven edge of a scissor cut, fixed once (never boils)
function dense(pts, step = 34) { const o = []; for (let i = 0; i < pts.length; i++) { const a = pts[i], b = pts[(i + 1) % pts.length], n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / step)); for (let j = 0; j < n; j++) o.push([A.lerp(a[0], b[0], j / n), A.lerp(a[1], b[1], j / n)]); } return o; }
function rough(pts, seed, amt = 1.6) { const R = A.rng(seed); return dense(pts).map(([x, y]) => [x + (R() - 0.5) * amt * 2, y + (R() - 0.5) * amt * 2]); }
const rectP = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
const discP = (cx, cy, r, n = 56) => Array.from({ length: n }, (_, i) => { const a = i / n * Math.PI * 2; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; });
const zigP = (cx, cy, r1, r2, n = 16) => Array.from({ length: n * 2 }, (_, i) => { const a = i / (n * 2) * Math.PI * 2 - Math.PI / 2, r = i % 2 ? r1 : r2; return [cx + r * Math.cos(a), cy + r * Math.sin(a)]; });
const blobP = (cx, cy, rx, ry, seed, n = 18) => { const R = A.rng(seed); return Array.from({ length: n }, (_, i) => { const a = i / n * Math.PI * 2, k = 0.78 + R() * 0.38; return [cx + rx * k * Math.cos(a), cy + ry * k * Math.sin(a)]; }); };
const ribbonP = (x, y, w, h, notch = 34) => [[x, y], [x + w, y], [x + w - notch, y + h / 2], [x + w, y + h], [x, y + h], [x + notch, y + h / 2]];
function lens(pts) { const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return L; }
function trace(g, pts) { g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); }

// ---- paper cut-out: white scissor edge, soft drop shadow (light from the top left), fibre texture, a little shading
function paperCut(g, pts, col, o = {}) {
  const sh = o.sh === undefined ? 1 : o.sh; g.save();
  g.shadowColor = 'rgba(70,50,15,' + (0.36 * sh) + ')'; g.shadowBlur = 18 * sh; g.shadowOffsetX = 7 * sh; g.shadowOffsetY = 12 * sh;
  trace(g, pts); g.lineJoin = 'round'; g.lineWidth = o.edge || 14; g.strokeStyle = CREAM; g.fillStyle = CREAM; g.stroke(); g.fill();
  g.shadowColor = 'transparent'; trace(g, pts); g.fillStyle = col; g.fill();
  g.save(); trace(g, pts); g.clip();
  g.globalCompositeOperation = 'multiply'; g.globalAlpha = 0.55; g.drawImage(TEX, 0, 0); g.globalCompositeOperation = 'source-over';
  let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9; pts.forEach(([x, y]) => { x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); });
  const gr = g.createLinearGradient(x0, y0, x1, y1); gr.addColorStop(0, 'rgba(255,255,255,0.20)'); gr.addColorStop(0.5, 'rgba(255,255,255,0)'); gr.addColorStop(1, 'rgba(60,40,10,0.10)');
  g.globalAlpha = 1; g.fillStyle = gr; g.fillRect(x0 - 4, y0 - 4, x1 - x0 + 8, y1 - y0 + 8); g.restore(); g.restore();
}
function around(g, it, fn) {                                       // apply the item's rotation about its pivot, and a pop-in scale
  const pv = it.pivot || [0, 0]; g.save(); g.translate(pv[0], pv[1]); g.rotate((it.rot || 0) * Math.PI / 180); if (it.sc) g.scale(it.sc, it.sc); g.translate(-pv[0], -pv[1]); fn(); g.restore();
}
function popIn(p) { return A.ease.outBack(A.clamp(p / 0.55)); }
// ---- text: serif (bold or regular) or sans; wiped in left to right; auto-shrinks to fit the page width
function setFont(g, it, size) {
  const f = it.font || 'serifb'; g.font = (f === 'sans' ? '800 ' : f === 'serif' ? '400 ' : '700 ') + Math.round(size) + 'px ' + (f === 'sans' ? A.font : f === 'serif' ? SERIF : SERIF_B);
}
function fitSize(g, it, txt, size, maxW) { setFont(g, it, size); const w = g.measureText(txt).width; return w > maxW ? size * maxW / w : size; }
function drawText(g, it, p) {
  if (p <= 0) return null; g.save(); const txt = String(it.txt).normalize('NFC'), maxW = it.maxW || 900;
  const size = fitSize(g, it, txt, it.size, maxW); setFont(g, it, size); g.textBaseline = 'alphabetic'; g.textAlign = 'left';
  const w = g.measureText(txt).width; let x0 = it.align === 'left' ? it.x : it.align === 'right' ? it.x - w : it.x - w / 2;
  x0 = Math.max(60, Math.min(PW - 60 - w, x0));
  around(g, it, () => {
    g.beginPath(); g.rect(x0 - 12, it.y - size * 1.1, (w + 24) * A.clamp(p * 1.15), size * 1.5); g.clip();
    if (it.bg) { g.fillStyle = it.bg; g.fillRect(x0 - 10, it.y - size * 0.9, w + 20, size * 1.15); }
    g.fillStyle = it.col || INK; g.fillText(txt, x0, it.y);
  });
  g.restore(); return [x0 + w * A.clamp(p), it.y - size * 0.3];
}
function drawHead(g, it, p) {                                      // headline: lines inked in one after another, a yellow bar sweeps behind the key phrase
  if (p <= 0) return null; const n = it.lines.length; let size = it.size;
  it.lines.forEach(l => { size = Math.min(size, fitSize(g, it, l, it.size, 920)); });
  g.save(); setFont(g, it, size); g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.letterSpacing = '-1px';
  const lh = size * 1.12;
  if (it.hlAt !== undefined && it.hl) {
    const hp = A.ease.out(A.clamp((LT - it.hlAt) / 0.5));
    if (hp > 0) { const j = it.lines.findIndex(l => l.includes(it.hl)); if (j >= 0) {
      const l = it.lines[j], a = g.measureText(l.slice(0, l.indexOf(it.hl))).width, w = g.measureText(it.hl).width, y = it.y + j * lh;
      g.save(); g.translate(90 + a + w / 2, y - size * 0.3); g.rotate(-0.012); g.fillStyle = YEL; g.globalAlpha = 0.97;
      g.beginPath(); g.rect(-w / 2 - 12, -size * 0.55, (w + 24) * hp, size * 0.74); g.fill(); g.restore(); } }
  }
  g.fillStyle = INK; let tip = null;
  it.lines.forEach((l, j) => {
    const u = A.clamp(p * n - j); if (u <= 0) return; const w = g.measureText(l).width, y = it.y + j * lh;
    g.save(); g.beginPath(); g.rect(80, y - size, (w + 24) * u, size * 1.3); g.clip(); g.fillText(l, 90, y); g.restore(); tip = [90 + w * u, y - size * 0.3];
  });
  g.restore(); return tip;
}
function drawKicker(g, it, p) {                                    // small red caps above a headline, with a short rule
  if (p <= 0) return null; g.save(); g.font = '800 34px ' + A.font; g.letterSpacing = '3px'; g.fillStyle = RED; g.textBaseline = 'alphabetic';
  const w = g.measureText(it.txt).width; g.beginPath(); g.rect(80, it.y - 40, (w + 20) * A.clamp(p * 1.2), 60); g.clip(); g.fillText(it.txt, 90, it.y); g.restore(); return null;
}
function drawPath(g, it, p) {                                      // ink / colour line drawn up to fraction p of its length
  const pts = it.pts, L = it.L || (it.L = lens(pts)), tot = L[L.length - 1], lim = tot * A.clamp(p); if (lim <= 0) return null;
  g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); let tip = pts[0];
  for (let i = 1; i < pts.length; i++) {
    if (L[i] <= lim) { g.lineTo(pts[i][0], pts[i][1]); tip = pts[i]; }
    else { const u = (lim - L[i - 1]) / Math.max(1e-6, L[i] - L[i - 1]); tip = [A.lerp(pts[i - 1][0], pts[i][0], u), A.lerp(pts[i - 1][1], pts[i][1], u)]; g.lineTo(tip[0], tip[1]); break; }
  }
  g.save(); g.lineCap = 'round'; g.lineJoin = 'round'; g.setLineDash(it.dash || []); g.strokeStyle = it.col || INK; g.lineWidth = it.w || 5; g.stroke(); g.restore(); return tip;
}
function drawCut(g, it, p) {                                       // a paper cut-out dropped on the page
  if (p <= 0) return null; const u = popIn(p), s = Object.assign({}, it, { sc: 0.8 + 0.2 * u });
  g.save(); g.globalAlpha = A.clamp(p * 6); around(g, s, () => paperCut(g, it.pts, it.col, { sh: it.sh, edge: it.edge })); g.restore(); return null;
}
function drawBar(g, it, p) {                                       // chart bar (paper strip) growing up from its base
  if (p <= 0) return null; const h = it.h * A.ease.out(A.clamp(p)); if (h < 2) return null;
  paperCut(g, rectP(it.x, it.y - h, it.w, h), it.col, { sh: 0.7, edge: 10 }); return [it.x + it.w / 2, it.y - h];
}
function drawStamp(g, it, p) {                                     // red rubber stamp slammed on the page
  if (p <= 0) return null; const u = A.ease.outBack(A.clamp(p / 0.4)), s = 1.5 - 0.5 * u; g.save(); g.globalAlpha = A.clamp(p * 6) * 0.95;
  g.translate(it.x, it.y); g.rotate((it.rot || -5) * Math.PI / 180); g.scale(s, s);
  const size = it.size || 56; g.font = '800 ' + size + 'px ' + A.font; g.letterSpacing = '2px'; g.textAlign = 'center'; g.textBaseline = 'middle';
  let w = g.measureText(it.txt).width; if (w > (it.maxW || 800)) { const f = (it.maxW || 800) / w; g.font = '800 ' + Math.round(size * f) + 'px ' + A.font; w = it.maxW || 800; }
  g.strokeStyle = it.col || RED; g.fillStyle = it.col || RED; g.lineWidth = 8; g.strokeRect(-w / 2 - 28, -size * 0.85, w + 56, size * 1.7); g.lineWidth = 3; g.strokeRect(-w / 2 - 40, -size * 0.85 - 12, w + 80, size * 1.7 + 24);
  g.fillText(it.txt, 0, 4); g.restore(); return null;
}
function fmt(v, dec) { const vi = A.lang === 'vi', s = Math.abs(v).toFixed(dec || 0).split('.'); s[0] = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, vi ? '.' : ','); return s.join(vi ? ',' : '.'); }
function drawNum(g, it, p) {                                       // big number that counts up (decimals fill in)
  if (p <= 0) return null; const v = A.lerp(it.from === undefined ? 0 : it.from, it.to, A.ease.out(A.clamp(p)));
  return drawText(g, Object.assign({}, it, { txt: fmt(v, it.dec) + (it.suffix || '') }), 1);
}
function drawClock(g, it, p) {                                     // paper clock; the orange wedge shows the hours (12 h face)
  if (p <= 0) return null; const { cx, cy, r } = it, u = A.ease.out(A.clamp((p - 0.25) / 0.75)), ang = (it.hours * 30 * u - 90) * Math.PI / 180;
  g.save(); g.globalAlpha = A.clamp(p * 6); paperCut(g, discP(cx, cy, r, 64), CREAM, { sh: 1, edge: 14 });
  g.fillStyle = ORG; g.beginPath(); g.moveTo(cx, cy); g.arc(cx, cy, r * 0.84, -Math.PI / 2, ang); g.closePath(); g.fill();
  g.strokeStyle = INK; g.lineCap = 'round'; for (let j = 0; j < 12; j++) { const a = j / 12 * Math.PI * 2 - Math.PI / 2, l = j % 3 === 0 ? 0.2 : 0.1; g.lineWidth = j % 3 === 0 ? 7 : 4; g.beginPath(); g.moveTo(cx + Math.cos(a) * r * 0.9, cy + Math.sin(a) * r * 0.9); g.lineTo(cx + Math.cos(a) * r * (0.9 - l), cy + Math.sin(a) * r * (0.9 - l)); g.stroke(); }
  g.lineWidth = 9; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(ang) * r * 0.55, cy + Math.sin(ang) * r * 0.55); g.stroke();
  g.lineWidth = 6; const ma = (it.hours % 1 * 360 * u - 90) * Math.PI / 180; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(ma) * r * 0.78, cy + Math.sin(ma) * r * 0.78); g.stroke();
  g.fillStyle = RED; g.beginPath(); g.arc(cx, cy, 11, 0, Math.PI * 2); g.fill(); g.restore(); return null;
}
function drawPlanet(g, it, p) {                                    // Earth cut-out travelling once round an elliptical orbit
  if (p <= 0) return null; const a = -Math.PI / 2 + Math.PI * 2 * it.turns * A.clamp(p), x = it.cx + it.rx * Math.cos(a), y = it.cy + it.ry * Math.sin(a);
  g.save(); g.globalAlpha = A.clamp(p * 8); paperCut(g, discP(x, y, it.r, 40), BLUE, { sh: 0.9, edge: 10 });
  paperCut(g, blobP(x - it.r * 0.25, y - it.r * 0.2, it.r * 0.42, it.r * 0.34, 'e1'), GREEN, { sh: 0.25, edge: 3 }); paperCut(g, blobP(x + it.r * 0.3, y + it.r * 0.32, it.r * 0.3, it.r * 0.26, 'e2'), GREEN, { sh: 0.25, edge: 3 });
  g.restore(); return null;
}
const DRAW = { path: drawPath, text: drawText, head: drawHead, kicker: drawKicker, cut: drawCut, bar: drawBar, stamp: drawStamp, num: drawNum, clock: drawClock, planet: drawPlanet };

// timeline: items get start/length; {word} starts on that word; everything is squeezed to end before the page turn
function plan(items, i, dur) {
  let cur = 0.2; const out = [];
  for (const it of items) {
    const wt = it.word ? A.wordTime(it.word, i) : null; let at = wt !== null ? Math.max(0, wt - 0.1) : (it.at !== undefined ? it.at : cur);
    if (it.seq) at = Math.max(at, cur);                          // seq: start on the spoken word, but never before the item written just above it
    const d = it.d || (it.k === 'head' ? 0.5 + it.lines.length * 0.35 : it.k === 'text' || it.k === 'kicker' ? Math.max(0.35, it.txt.length * 0.04) : it.k === 'num' ? 1.4 : it.k === 'planet' ? 3.6 : it.k === 'clock' ? 1.2 : it.k === 'bar' ? 0.8 : it.k === 'cut' ? 0.5 : it.k === 'stamp' ? 0.4 : Math.max(0.3, (it.L = lens(it.pts))[it.L.length - 1] / 1200));
    const o = Object.assign({}, it, { at, d });
    if (it.k === 'cut' && !it.pivot) o.pivot = [it.pts.reduce((a, q) => a + q[0], 0) / it.pts.length, it.pts.reduce((a, q) => a + q[1], 0) / it.pts.length];
    if (it.k === 'head' && it.hlWord) { const hw = A.wordTime(it.hlWord, i); o.hlAt = hw !== null ? hw : at + d; }
    out.push(o); cur = at + d + 0.04;
  }
  const end = Math.max(...out.map(o => o.at + o.d)), lim = dur - (i === A.dsCanh.length - 1 ? 0.9 : TURN / 2 + 0.2);
  if (end > lim) { const f = lim / end; out.forEach(o => { o.at *= f; o.d *= f; if (o.hlAt !== undefined) o.hlAt *= f; }); }
  return out;
}

// ============================================================ SHOTS (edit these for a new topic)
// each returns a list of items; every word on the picture comes from the scene's "labels", sync words from "sync" (Y)
const sansT = (txt, x, y, size, col, o = {}) => Object.assign({ k: 'text', txt, x, y, size, col, font: 'sans' }, o);
const SHOTS = {
  // 1. front page: headline + a cut-paper February calendar.   labels: [kicker, headline 1, headline 2, highlight, "FEBRUARY", "29", "?"]  sync: leap
  front_page(L, Y) {
    const hl = L[3] || 'LEAP YEAR', cx = 540, cy = 900, rot = -4, pv = [cx, cy];
    return [
      { k: 'kicker', txt: L[0] || 'SCIENCE EXPLAINED', y: 215, d: 0.3, at: -0.15 },
      { k: 'head', lines: [L[1] || 'WHY DO WE NEED', L[2] || 'A LEAP YEAR?'], size: 98, y: 318, hl, hlWord: Y.leap, at: -0.1 },
      { k: 'cut', pts: rough(rectP(300, 650, 480, 560), 'cb'), col: '#9CC9E6', rot: 7, pivot: pv, at: 0.5, d: 0.5 },
      { k: 'cut', pts: rough(rectP(310, 640, 460, 540), 'cf'), col: '#FBF6E6', rot, pivot: pv, d: 0.5 },
      { k: 'cut', pts: rough(rectP(310, 640, 460, 120), 'ch'), col: RED, rot, pivot: pv, d: 0.4 },
      { k: 'cut', pts: discP(400, 640, 14, 20), col: INK, rot, pivot: pv, sh: 0.4, edge: 4, d: 0.1 }, { k: 'cut', pts: discP(680, 640, 14, 20), col: INK, rot, pivot: pv, sh: 0.4, edge: 4, d: 0.1 },
      Object.assign(sansT(L[4] || 'FEBRUARY', 540, 735, 52, CREAM, { rot, pivot: pv, d: 0.45 })),
      { k: 'text', txt: L[5] || '29', x: 540, y: 1075, size: 300, col: INK, rot, pivot: pv, d: 0.6, maxW: 400 },
      { k: 'cut', pts: rough(zigP(170, 690, 70, 98, 14), 'sun'), col: ORG, rot: 8, pivot: [170, 690], at: 1.0, d: 0.5 },
      { k: 'cut', pts: discP(170, 690, 56, 40), col: YEL, rot: 0, pivot: [170, 690], d: 0.3 },
      { k: 'cut', pts: discP(900, 1170, 78, 48), col: RED, rot: 0, pivot: [900, 1170], word: Y.leap, d: 0.5 },
      { k: 'text', txt: L[6] || '?', x: 900, y: 1208, size: 120, col: CREAM, d: 0.3, maxW: 100 },
    ];
  },
  // 2. one orbit: the Sun, Earth travelling, the number, the paper clock.   labels: [headline 1, headline 2, highlight, "DAYS PER YEAR", "+5 h 49 min", "EXTRA EVERY YEAR"]  sync: sun, six
  year_length(L, Y) {
    const cx = 540, cy = 690, rx = 360, ry = 150, orbit = Array.from({ length: 96 }, (_, i) => { const a = i / 95 * Math.PI * 2; return [cx + rx * Math.cos(a), cy + ry * Math.sin(a)]; });
    return [
      { k: 'head', lines: [L[0] || "EARTH'S TRIP", L[1] || 'AROUND THE SUN'], size: 98, y: 255, hl: L[2] || 'SUN', hlWord: Y.sun, at: -0.2 },
      { k: 'path', pts: orbit, col: GREY, w: 5, dash: [18, 14], d: 0.9, at: 0.4 },
      { k: 'cut', pts: rough(zigP(cx, cy, 78, 108, 16), 'sun2'), col: ORG, rot: 6, pivot: [cx, cy], d: 0.5, at: 0.5 },
      { k: 'cut', pts: discP(cx, cy, 62, 40), col: YEL, rot: 0, pivot: [cx, cy], d: 0.3 },
      { k: 'planet', cx, cy, rx, ry, r: 46, turns: 1, at: 0.9, d: 3.2 },
      { k: 'num', from: 365, to: 365.2422, dec: 4, x: 540, y: 1005, size: 130, col: INK, d: 1.4, at: 1.0, maxW: 760 },
      sansT(L[3] || 'DAYS PER YEAR', 540, 1062, 36, RED, { d: 0.45 }),
      { k: 'clock', cx: 235, cy: 1175, r: 100, hours: 5.8128, word: Y.six, d: 1.3 },
      { k: 'text', txt: L[4] || '+5 h 49 min', x: 690, y: 1170, size: 80, col: INK, d: 0.6, maxW: 570 },
      sansT(L[5] || 'EXTRA EVERY YEAR', 690, 1232, 34, GREY, { d: 0.5 }),
    ];
  },
  // 3. line chart: the calendar slips by 0.2422 days a year.   labels: [headline 1, headline 2, highlight, "DAYS OFF", "YEARS", "4 YEARS: 1 DAY", "100 YEARS: ≈ 24 DAYS"]  sync: day, century
  drift_chart(L, Y) {
    const X0 = 180, X1 = 950, Y0 = 1160, Y1 = 600, px = (yr) => X0 + (X1 - X0) * yr / 100, py = (d) => Y0 + (Y1 - Y0) * d / 25, items = [
      { k: 'head', lines: [L[0] || 'NO LEAP DAYS?', L[1] || 'THE CALENDAR SLIPS'], size: 98, y: 255, hl: L[2] || 'SLIPS', hlWord: Y.slips, at: -0.2 },
      sansT(L[3] || 'DAYS OFF', X0, 570, 34, GREY, { align: 'left', d: 0.4, at: 0.4 }),
      { k: 'path', pts: [[X0, Y1 - 10], [X0, Y0], [X1 + 20, Y0]], col: INK, w: 6, d: 0.6, at: 0.5 },
    ];
    for (const d of [5, 10, 15, 20, 25]) { items.push({ k: 'path', pts: [[X0, py(d)], [X1, py(d)]], col: 'rgba(27,26,23,0.22)', w: 2, dash: [3, 10], d: 0.15 }); items.push(sansT(String(d), X0 - 22, py(d) + 11, 32, INK, { align: 'right', d: 0.15 })); }
    for (const yr of [0, 20, 40, 60, 80, 100]) items.push(sansT(String(yr), px(yr), Y0 + 50, 32, INK, { d: 0.12 }));
    items.push(sansT(L[4] || 'YEARS', X1, Y0 + 100, 34, GREY, { align: 'right', d: 0.3 }));
    items.push({ k: 'path', pts: [[px(0), py(0)], [px(100), py(24.22)]], col: RED, w: 11, d: 2.0, word: Y.day });
    items.push({ k: 'cut', pts: discP(px(4), py(0.9688), 15, 24), col: YEL, rot: 0, pivot: [px(4), py(0.9688)], sh: 0.7, edge: 6, d: 0.2 });
    items.push({ k: 'path', pts: [[px(4) + 20, py(0.9688)], [px(4) + 300, py(0.9688)]], col: INK, w: 3, d: 0.25 });
    items.push(sansT(L[5] || '4 YEARS: 1 DAY', px(4) + 310, py(0.9688) + 10, 36, INK, { align: 'left', d: 0.5, maxW: 440 }));
    items.push({ k: 'cut', pts: discP(px(100), py(24.22), 30, 36), col: RED, rot: 0, pivot: [px(100), py(24.22)], word: Y.century, d: 0.4 });
    items.push(sansT(L[6] || '100 YEARS: ≈ 24 DAYS', px(100) - 52, py(24.22) + 12, 38, RED, { align: 'right', d: 0.55, maxW: 600 }));
    return items;
  },
  // 4. bar chart: spare hours pile up, then February 29.   labels: [headline 1, headline 2, highlight, "YEAR 1", "5.8 h", "11.6 h", "17.4 h", "23.3 h", "1 DAY = 24 h", "AVERAGE: 365.25 DAYS", "YEAR 2", "YEAR 3", "YEAR 4"]  sync: four, feb
  bars_fix(L, Y) {
    const base = 1190, sc = 560 / 24, bw = 130, x0 = 190, gap = 48, vals = [5.8128, 11.6256, 17.4384, 23.2512], names = [L[3] || 'YEAR 1', L[10] || 'YEAR 2', L[11] || 'YEAR 3', L[12] || 'YEAR 4'], vl = [L[4] || '5.8 h', L[5] || '11.6 h', L[6] || '17.4 h', L[7] || '23.3 h'];
    const items = [
      { k: 'head', lines: [L[0] || 'SPARE HOURS PILE UP', L[1] || 'THEN: FEB 29!'], size: 98, y: 255, hl: L[2] || 'FEB 29', hlWord: Y.feb, at: -0.2 },
      { k: 'path', pts: [[x0 - 30, base], [x0 + 4 * bw + 3 * gap + 40, base]], col: INK, w: 6, d: 0.5, at: 0.4 },
      { k: 'path', pts: [[x0 - 30, base - 24 * sc], [x0 + 4 * bw + 3 * gap + 40, base - 24 * sc]], col: RED, w: 4, dash: [16, 12], d: 0.6, at: 0.6 },
      sansT(L[8] || '1 DAY = 24 h', x0 - 30, base - 24 * sc - 22, 34, RED, { align: 'left', d: 0.5, at: 0.6 }),
    ];
    vals.forEach((v, i) => {
      const x = x0 + i * (bw + gap), h = v * sc;
      items.push({ k: 'bar', x, y: base, w: bw, h, col: i === 3 ? ORG : '#7DB6DE', d: 0.8, word: i === 0 ? Y.pile : i === 3 ? Y.four : undefined, seq: i === 3 });
      items.push(sansT(vl[i], x + bw / 2, base - h - 20, 40, INK, { d: 0.35 }));
      items.push(sansT(names[i], x + bw / 2, base + 50, 32, GREY, { d: 0.25 }));
    });
    items.push({ k: 'cut', pts: rough(ribbonP(500, 495, 480, 90), 'rb'), col: YEL, rot: -3, pivot: [740, 540], word: Y.feb, seq: true, d: 0.5 });
    items.push(sansT(L[9] || 'AVERAGE: 365.25 DAYS', 745, 550, 32, INK, { rot: -3, pivot: [740, 540], d: 0.6, maxW: 390 }));
    return items;
  },
  // 5. rule cards: divisible by 4, not by 100, unless by 400.   labels: [headline 1, headline 2, highlight, "DIVISIBLE BY 4", "LEAP", "2024, 2028", "BUT BY 100", "NOT LEAP", "1900, 2100", "UNLESS BY 400", "LEAP", "2000"]  sync: c1, c2, c3
  rule_cards(L, Y) {
    const items = [{ k: 'head', lines: [L[0] || 'THE LEAP-YEAR', L[1] || 'RULE IN 3 STEPS'], size: 98, y: 255, hl: L[2] || '3 STEPS', hlWord: Y.c1, at: -0.2 }];
    const rows = [[L[3] || 'DIVISIBLE BY 4', L[4] || 'LEAP', L[5] || '2024, 2028', GREEN, true, Y.c1], [L[6] || 'BUT BY 100', L[7] || 'NOT LEAP', L[8] || '1900, 2100', RED, false, Y.c2], [L[9] || 'UNLESS BY 400', L[10] || 'LEAP', L[11] || '2000', GREEN, true, Y.c3]];
    rows.forEach(([q, tag, ex, col, ok, w], i) => {
      const y = 520 + i * 250, rot = [-1.2, 1, -0.8][i], pv = [540, y + 100];
      items.push({ k: 'cut', pts: rough(rectP(100, y, 880, 205), 'rc' + i), col: '#FBF6E6', rot, pivot: pv, word: w, d: 0.5 });
      items.push({ k: 'cut', pts: rough(rectP(100, y, 34, 205), 'rt' + i, 0.8), col, rot, pivot: pv, sh: 0.2, edge: 3, d: 0.3 });
      items.push(sansT(q, 160, y + 80, 46, INK, { align: 'left', rot, pivot: pv, d: 0.5, maxW: 520 }));
      items.push({ k: 'text', txt: ex, x: 160, y: y + 150, size: 44, font: 'serif', col: GREY, align: 'left', rot, pivot: pv, d: 0.4, maxW: 520 });
      items.push({ k: 'cut', pts: rough(rectP(700, y + 38, 250, 130), 'rg' + i), col, rot, pivot: pv, sh: 0.7, edge: 8, d: 0.35 });
      items.push(sansT(tag, 825, y + 118, 38, CREAM, { rot, pivot: pv, d: 0.4, maxW: 220 }));
      const mx = 600, my = y + 102, pts = ok ? [[mx - 22, my], [mx - 6, my + 22], [mx + 26, my - 22]] : [[mx - 20, my - 20], [mx + 20, my + 20], [mx + 20, my - 20], [mx - 20, my + 20]];
      items.push({ k: 'path', pts: ok ? pts : [pts[0], pts[1]], col, w: 11, rot, d: 0.25 });
      if (!ok) items.push({ k: 'path', pts: [pts[2], pts[3]], col, w: 11, d: 0.2 });
    });
    return items;
  },
  // 6. the result: calendar year vs real year, off by 1 day in about 3,000 years.   labels: [headline 1, headline 2, highlight, "OUR CALENDAR", "97 LEAP YEARS PER 400", "THE SUN", "EARTH'S REAL YEAR", "OFF BY 1 DAY IN ≈ 3,000 YEARS", "≈"]  sync: calendar, off
  final_result(L, Y) {
    return [
      { k: 'head', lines: [L[0] || 'SMALL FIX,', L[1] || 'SEASONS ON TIME'], size: 98, y: 255, hl: L[2] || 'ON TIME', hlWord: Y.seasons, at: -0.2 },
      { k: 'cut', pts: rough(rectP(150, 540, 780, 250), 'fa'), col: '#FBF6E6', rot: -1.5, pivot: [540, 665], word: Y.calendar, d: 0.5 },
      sansT(L[3] || 'OUR CALENDAR', 540, 596, 34, RED, { rot: -1.5, pivot: [540, 665], d: 0.4 }),
      { k: 'num', from: 365, to: 365.2425, dec: 4, x: 540, y: 718, size: 118, col: INK, rot: -1.5, pivot: [540, 665], d: 1.2, maxW: 640 },
      sansT(L[4] || '97 LEAP YEARS PER 400', 540, 770, 32, GREY, { rot: -1.5, pivot: [540, 665], d: 0.4, maxW: 640 }),
      { k: 'cut', pts: discP(540, 850, 52, 40), col: RED, rot: 0, pivot: [540, 850], d: 0.4 },
      sansT(L[8] || '≈', 540, 880, 78, CREAM, { d: 0.2, maxW: 70 }),
      { k: 'cut', pts: rough(rectP(150, 905, 780, 250), 'fb'), col: YEL, rot: 1.2, pivot: [540, 1030], d: 0.5 },
      sansT(L[5] || 'THE SUN', 540, 961, 34, RED, { rot: 1.2, pivot: [540, 1030], d: 0.4 }),
      { k: 'num', from: 365, to: 365.2422, dec: 4, x: 540, y: 1083, size: 118, col: INK, rot: 1.2, pivot: [540, 1030], d: 1.2, maxW: 640 },
      sansT(L[6] || "EARTH'S REAL YEAR", 540, 1135, 32, GREY, { rot: 1.2, pivot: [540, 1030], d: 0.4, maxW: 640 }),
      { k: 'cut', pts: rough(zigP(930, 570, 56, 80, 14), 'fs'), col: ORG, rot: 10, pivot: [930, 570], word: Y.seasons, d: 0.5 },
      { k: 'cut', pts: discP(930, 570, 46, 36), col: YEL, rot: 0, pivot: [930, 570], d: 0.3 },
      { k: 'path', pts: discP(915, 558, 5, 10).concat([discP(915, 558, 5, 10)[0]]), col: INK, w: 8, d: 0.1 }, { k: 'path', pts: discP(945, 558, 5, 10).concat([discP(945, 558, 5, 10)[0]]), col: INK, w: 8, d: 0.1 },
      { k: 'path', pts: Array.from({ length: 14 }, (_, i) => { const a = 0.25 * Math.PI + i / 13 * 0.5 * Math.PI; return [930 + 24 * Math.cos(a), 566 + 24 * Math.sin(a)]; }), col: INK, w: 6, d: 0.25 },
      { k: 'stamp', txt: L[7] || 'OFF BY 1 DAY IN ≈ 3,000 YEARS', x: 540, y: 1245, size: 44, col: RED, rot: -2, maxW: 760, word: Y.off },
    ];
  },
};
const ORDER = ['front_page', 'year_length', 'drift_chart', 'bars_fix', 'rule_cards', 'final_result'];
const BOXES = {                                                    // main subjects, for the checker (not cut by the edge, not under a subtitle)
  front_page: [[280, 620, 800, 1230]], year_length: [[170, 540, 910, 840]], drift_chart: [[130, 560, 980, 1250]],
  bars_fix: [[160, 480, 980, 1260]], rule_cards: [[90, 500, 990, 1250]], final_result: [[130, 520, 950, 1290]],
};

// ============================================================ build once
export async function khoiTao(api) {
  A = api; await loadFonts(); GR = makePaper(api); TEX = makeTexture(api);
  PAGES = api.dsCanh.map((sc, i) => {
    const name = sc.shot || ORDER[i % ORDER.length], f = SHOTS[name];
    if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
    return plan(f(sc.labels || [], sc.sync || {}), i, sc.dur);
  });
}

// ============================================================ every frame
function pageBase(g, sc, i, n) {                                   // paper + masthead + rules + footer (the part of a page that is always there)
  g.drawImage(GR, 0, 0);
  g.save(); g.fillStyle = INK; g.textBaseline = 'alphabetic'; g.textAlign = 'left'; g.font = '700 40px ' + SERIF_B; g.letterSpacing = '1px';
  g.fillText(sc.mast || 'THE DAILY EXPLAINER', 90, 118);
  g.textAlign = 'right'; g.font = '800 28px ' + A.font; g.letterSpacing = '2px'; g.fillStyle = RED; g.fillText(sc.kicker || '', 990, 116);
  g.fillStyle = INK; g.fillRect(90, 140, 900, 7); g.fillRect(90, 155, 900, 2.5);
  g.fillStyle = 'rgba(27,26,23,0.5)'; g.fillRect(90, 1738, 900, 2.5);
  g.textAlign = 'left'; g.letterSpacing = '0px'; g.font = '400 italic 30px ' + SERIF; g.fillStyle = 'rgba(27,26,23,0.75)'; g.fillText(sc.source || '', 90, 1790, 760);
  g.textAlign = 'right'; g.font = '700 34px ' + SERIF_B; g.fillStyle = INK; g.fillText(String(i + 1), 990, 1792);
  g.restore();
}
function drawPage(g, k, lt) {                                      // one whole page at local time lt (a finished page stays drawn), with a slow push-in
  const sc = A.dsCanh[k], n = A.dsCanh.length, z = 1 + 0.03 * A.ease.inOut(A.clamp(lt / sc.dur));
  LT = lt; g.save(); g.translate(PW / 2, 960); g.scale(z, z); g.translate(-PW / 2, -960);
  pageBase(g, sc, k, n);
  for (const it of PAGES[k]) { const p = (lt - it.at) / it.d; if (p > 0) DRAW[it.k](g, it, p); }
  g.restore();
}
export function ve(t, api) {
  A = api; const g = api.ctx, S = api.dsCanh, n = S.length, sx = api.H / PH, ox = (api.W - PW * sx) / 2;
  g.fillStyle = '#CDBF9D'; g.fillRect(0, 0, api.W, api.H); g.save(); g.translate(ox, 0); g.scale(sx, sx); g.beginPath(); g.rect(0, 0, PW, PH); g.clip();
  let k = -1; for (let j = 0; j < n - 1; j++) if (Math.abs(t - S[j].t1) < TURN / 2) { k = j; break; }
  if (k < 0) drawPage(g, api.canh, api.tCanh);
  else {
    const u = (t - (S[k].t1 - TURN / 2)) / TURN, e = api.ease.inOutCubic(u), slide = S[k + 1].turn === 'slide';
    if (!slide) {                                                  // page turn: the old page folds away to the left spine, shading and casting a shadow
      drawPage(g, k + 1, t - S[k + 1].t0);
      const c = Math.cos(e * Math.PI / 2), w = PW * c;
      const sh = g.createLinearGradient(w, 0, w + 180, 0); sh.addColorStop(0, 'rgba(50,35,10,' + (0.42 * (1 - e)) + ')'); sh.addColorStop(1, 'rgba(50,35,10,0)'); g.fillStyle = sh; g.fillRect(w, 0, 180, PH);
      g.save(); g.beginPath(); g.rect(0, 0, w, PH); g.clip(); g.scale(c, 1); drawPage(g, k, t - S[k].t0); g.restore();
      g.fillStyle = 'rgba(40,28,8,' + (0.3 * e) + ')'; g.fillRect(0, 0, w, PH); g.fillStyle = 'rgba(255,253,244,0.9)'; g.fillRect(w - 3, 0, 3, PH);
    } else {                                                       // slide: the new sheet is laid over the old one from the bottom
      drawPage(g, k, t - S[k].t0); g.fillStyle = 'rgba(40,28,8,' + (0.25 * e) + ')'; g.fillRect(0, 0, PW, PH);
      const ty = (1 - e) * PH, sh = g.createLinearGradient(0, ty - 90, 0, ty); sh.addColorStop(0, 'rgba(50,35,10,0)'); sh.addColorStop(1, 'rgba(50,35,10,0.40)'); g.fillStyle = sh; g.fillRect(0, ty - 90, PW, 90);
      g.save(); g.translate(0, ty); drawPage(g, k + 1, t - S[k + 1].t0); g.restore(); g.fillStyle = 'rgba(255,253,244,0.9)'; g.fillRect(0, ty, PW, 3);
    }
  }
  g.restore();
}
export function hop(t, api) {                                      // boxes of the main subject in screen px (for qa.py)
  const sc = api.sc, b = BOXES[sc.shot] || [], s = api.H / PH, ox = (api.W - PW * s) / 2;
  return b.map(([x0, y0, x1, y1]) => [ox + x0 * s, y0 * s, ox + x1 * s, y1 * s]);
}
