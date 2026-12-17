// pixel-retro: bright 16-colour pixel art. Everything is drawn on a tiny 180 x 320 canvas with whole-pixel moves, then blown up
// 6x with nearest-neighbour (no blur) to 1080 x 1920. Sprites have 2-4 animation frames, the world scrolls in parallax layers,
// a 5x7 bitmap font (with Vietnamese marks) writes every in-picture word, scenes change with a pixel mosaic wipe.
// Sample topic: "Why do cats land on their feet?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (palette, primitives, bitmap text, sprite builder + blit, world layers, panel/chip, wipe).
//   - Replace the SPRITES part (mkCat) with your hero, then write one entry per scene in SHOTS. Positions are in low-res pixels
//     (x 0-179, y 0-319). Ground line GY = 200. Keep story objects between y = 40 and y = 205 (the subtitle band is y 218-268).
//   - Every word shown in the picture comes from the scene's "labels" (JSON). Timing: api.wordTime('word') or fractions of api.dur.
//   - The picture must be a function of t only: no Math.random, Date, timers. Use api.rng(seed) once in khoiTao.

export const options = { subtitleStyle: 'pop', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
const LW = 180, LH = 320, SC = 6, GY = 200;                  // low-res size, upscale factor, ground line
const PAL = ['#2d1b3d', '#fff7e6', '#7fd0ff', '#c4ecff', '#a6f27a', '#4fcf5a', '#2c9a55', '#e8a96a', '#c98450', '#9a5f3a', '#ff9f43', '#e0702a', '#ffe14d', '#ff5f8a', '#3b82f6', '#9b6bff'];
const INK = 0, WHITE = 1, SKY = 2, SKYL = 3, GRL = 4, GRS = 5, GRD = 6, DRL = 7, DRT = 8, DRD = 9, ORG = 10, ORD = 11, YEL = 12, PNK = 13, BLU = 14, PUR = 15;
let g, lo, A, HB = [], TILE = [], LAYER = {}, CAT = {};

const R = (x, y, w, h, c) => { g.fillStyle = PAL[c]; g.fillRect(Math.round(x), Math.round(y), w, h); };
const P = (x, y, c) => R(x, y, 1, 1, c);
function ell(cx, cy, rx, ry, c) { for (let y = -ry; y <= ry; y++) { const w = Math.round(rx * Math.sqrt(Math.max(0, 1 - (y * y) / ((ry + 0.5) * (ry + 0.5))))); R(cx - w, cy + y, 2 * w + 1, 1, c); } }
function ellOutline(cx, cy, rx, ry, c) { const n = Math.max(24, (rx + ry) * 5); for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2; P(Math.round(cx + Math.cos(a) * rx), Math.round(cy + Math.sin(a) * ry), c); } }
function ringCol(cx, cy, rx, ry, c, inner, th = 1) { ell(cx, cy, rx, ry, c); ell(cx, cy, rx - th, ry - th, inner); }
function lineTh(x0, y0, x1, y1, c, th = 1) {                   // Bresenham with a th x th pen
  x0 = Math.round(x0); y0 = Math.round(y0); x1 = Math.round(x1); y1 = Math.round(y1);
  const dx = Math.abs(x1 - x0), dy = -Math.abs(y1 - y0), sx = x0 < x1 ? 1 : -1, sy = y0 < y1 ? 1 : -1; let e = dx + dy;
  for (let n = 0; n < 600; n++) { R(x0 - (th >> 1), y0 - (th >> 1), th, th, c); if (x0 === x1 && y0 === y1) break; const e2 = 2 * e; if (e2 >= dy) { e += dy; x0 += sx; } if (e2 <= dx) { e += dx; y0 += sy; } }
}
const BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]];
function dith(x, y, w, h, c, d) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) if (BAYER[(y + j) & 3][(x + i) & 3] < d * 16) P(x + i, y + j, c); }   // ordered dither, density d 0-1

// ---- bitmap font 5x7 (+ Vietnamese marks). Every glyph is 7 rows of 5 columns.
const F = {
  A: '.###.|#...#|#...#|#####|#...#|#...#|#...#', B: '####.|#...#|#...#|####.|#...#|#...#|####.', C: '.###.|#...#|#....|#....|#....|#...#|.###.',
  D: '####.|#...#|#...#|#...#|#...#|#...#|####.', E: '#####|#....|#....|####.|#....|#....|#####', F: '#####|#....|#....|####.|#....|#....|#....',
  G: '.###.|#...#|#....|#.###|#...#|#...#|.###.', H: '#...#|#...#|#...#|#####|#...#|#...#|#...#', I: '###|.#.|.#.|.#.|.#.|.#.|###',
  J: '..###|...#.|...#.|...#.|...#.|#..#.|.##..', K: '#...#|#..#.|#.#..|##...|#.#..|#..#.|#...#', L: '#....|#....|#....|#....|#....|#....|#####',
  M: '#...#|##.##|#.#.#|#.#.#|#...#|#...#|#...#', N: '#...#|##..#|##..#|#.#.#|#..##|#..##|#...#', O: '.###.|#...#|#...#|#...#|#...#|#...#|.###.',
  P: '####.|#...#|#...#|####.|#....|#....|#....', Q: '.###.|#...#|#...#|#...#|#.#.#|#..#.|.##.#', R: '####.|#...#|#...#|####.|#.#..|#..#.|#...#',
  S: '.####|#....|#....|.###.|....#|....#|####.', T: '#####|..#..|..#..|..#..|..#..|..#..|..#..', U: '#...#|#...#|#...#|#...#|#...#|#...#|.###.',
  V: '#...#|#...#|#...#|#...#|#...#|.#.#.|..#..', W: '#...#|#...#|#...#|#.#.#|#.#.#|##.##|#...#', X: '#...#|#...#|.#.#.|..#..|.#.#.|#...#|#...#',
  Y: '#...#|#...#|.#.#.|..#..|..#..|..#..|..#..', Z: '#####|....#|...#.|..#..|.#...|#....|#####',
  0: '.###.|#...#|#..##|#.#.#|##..#|#...#|.###.', 1: '..#..|.##..|..#..|..#..|..#..|..#..|.###.', 2: '.###.|#...#|....#|...#.|..#..|.#...|#####',
  3: '####.|....#|....#|.###.|....#|....#|####.', 4: '...#.|..##.|.#.#.|#..#.|#####|...#.|...#.', 5: '#####|#....|####.|....#|....#|#...#|.###.',
  6: '.###.|#....|#....|####.|#...#|#...#|.###.', 7: '#####|....#|...#.|..#..|.#...|.#...|.#...', 8: '.###.|#...#|#...#|.###.|#...#|#...#|.###.',
  9: '.###.|#...#|#...#|.####|....#|....#|.###.', '.': '.|.|.|.|.|.|#', ',': '..|..|..|..|..|.#|#.', '!': '#|#|#|#|#|.|#', '?': '.###.|#...#|....#|...#.|..#..|.....|..#..',
  ':': '.|.|#|.|.|#|.', '-': '...|...|...|###|...|...|...', '+': '...|.#.|.#.|###|.#.|.#.|...', '=': '.....|.....|#####|.....|#####|.....|.....',
  '%': '##..#|##.#.|...#.|..#..|.#...|.#.##|#..##', '/': '....#|...#.|...#.|..#..|.#...|.#...|#....', "'": '#|#|.|.|.|.|.', '*': '.....|#.#.#|.###.|#####|.###.|#.#.#|.....',
  '>': '#..|.#.|..#|.#.|#..|...|...', '<': '..#|.#.|#..|.#.|..#|...|...', '(': '.#|#.|#.|#.|#.|#.|.#', ')': '#.|.#|.#|.#|.#|.#|#.', ' ': '...|...|...|...|...|...|...',
};
const GLY = {}; Object.keys(F).forEach(k => { GLY[k] = F[k].split('|'); });
const MARKS = {                                                 // combining mark -> [row offset above the letter, pattern]
  '́': [-2, ['...#.', '..#..']], '̀': [-2, ['.#...', '..#..']], '̉': [-3, ['.##..', '...#.', '..#..']], '̃': [-2, ['.##.#', '#..#.']],
  '̂': [-2, ['..#..', '.#.#.']], '̆': [-2, ['.#.#.', '..#..']],
};
function glyphs(str) {                                          // string -> [{rows, marks[], dot, horn, adv}]
  const out = []; const s = String(str).toLocaleUpperCase('vi').normalize('NFD');
  for (const ch of s) {
    if (/[̀-̛ͯ]/.test(ch) && out.length) { const o = out[out.length - 1]; if (ch === '̣') o.dot = true; else if (ch === '̛') { o.horn = true; o.adv += 2; } else o.marks.push(ch); continue; }
    const rows = GLY[ch] || GLY['?']; out.push({ ch, rows, marks: [], dot: false, horn: false, adv: rows[0].length + 1 });
    if (ch === 'Đ') { out[out.length - 1].rows = GLY.D; out[out.length - 1].bar = true; out[out.length - 1].adv += 1; }
  }
  return out;
}
const txtW = (str, sc = 1) => glyphs(str).reduce((a, o) => a + o.adv, -1) * sc;
function glyphPixels(o) {                                       // list of [x, y] (font pixels) for one glyph with its marks
  const px = []; o.rows.forEach((r, y) => { for (let x = 0; x < r.length; x++) if (r[x] === '#') px.push([x, y]); });
  const circ = o.marks.includes('̂') || o.marks.includes('̆');
  o.marks.forEach(m => { const mk = MARKS[m]; if (!mk) return; const tone = m !== '̂' && m !== '̆'; const up = tone && circ ? 1 : 0, rt = tone && circ ? 1 : 0;
    mk[1].forEach((row, j) => { for (let x = 0; x < row.length; x++) if (row[x] === '#') px.push([x + rt, mk[0] + j - up]); }); });
  if (o.dot) px.push([Math.floor(o.rows[0].length / 2), 8]);
  if (o.horn) { px.push([o.rows[0].length, 1], [o.rows[0].length, 2]); }
  if (o.bar) { px.push([-1, 3], [1, 3], [2, 3]); }
  return px;
}
// draw text; o = { align: 'l' | 'c' | 'r', outline: colour, shadow: colour, n: characters shown (typing), wrap: max width px, lh: line gap in font px }
function text(str, x, y, sc, col, o = {}) {
  const lines = o.wrap ? wrapText(str, sc, o.wrap) : [str], lh = (o.lh || 11) * sc; let shown = o.n === undefined ? 1e9 : o.n;
  lines.forEach((ln, li) => {
    const gl = glyphs(ln), w = gl.reduce((a, q) => a + q.adv, -1) * sc; let cx = o.align === 'c' ? x - Math.round(w / 2) : o.align === 'r' ? x - w : x; const cy = y + li * lh, all = [];
    for (const q of gl) { if (shown-- <= 0) break; glyphPixels(q).forEach(([px, py]) => all.push([cx + px * sc, cy + py * sc])); cx += q.adv * sc; }
    if (o.outline !== undefined) for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) if (dx || dy) all.forEach(([px, py]) => R(px + dx * Math.max(1, sc >> 1), py + dy * Math.max(1, sc >> 1), sc, sc, o.outline));
    if (o.shadow !== undefined) all.forEach(([px, py]) => R(px + sc, py + sc, sc, sc, o.shadow));
    all.forEach(([px, py]) => R(px, py, sc, sc, col));
  });
  return lines.length;
}
function wrapText(str, sc, maxW) {                              // greedy word wrap by measured width
  const words = String(str).split(/\s+/), lines = []; let cur = '';
  words.forEach(w => { const t = cur ? cur + ' ' + w : w; if (cur && txtW(t, sc) > maxW) { lines.push(cur); cur = w; } else cur = t; });
  if (cur) lines.push(cur); return lines;
}

// ---- sprites: a grid of palette indexes (255 = empty). Build with shapes, outline once, blit with flip / rotation / vertical twist.
const grid = (w, h) => ({ w, h, d: new Uint8Array(w * h).fill(255) });
const gset = (s, x, y, c) => { x = Math.round(x); y = Math.round(y); if (x >= 0 && y >= 0 && x < s.w && y < s.h) s.d[y * s.w + x] = c; };
function gEll(s, cx, cy, rx, ry, c) { for (let y = -ry; y <= ry; y++) { const w = Math.round(rx * Math.sqrt(Math.max(0, 1 - (y * y) / ((ry + 0.5) * (ry + 0.5))))); for (let x = -w; x <= w; x++) gset(s, cx + x, cy + y, c); } }
function gRect(s, x, y, w, h, c) { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) gset(s, x + i, y + j, c); }
function gTri(s, ax, ay, w, h, c) { for (let r = 0; r < h; r++) { const half = Math.round((w / 2) * (r + 1) / h); for (let x = -half; x <= half; x++) gset(s, ax + x, ay + r, c); } }
function gLine(s, x0, y0, x1, y1, c, th = 1) { const n = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0), 1); for (let i = 0; i <= n; i++) gRect(s, Math.round(x0 + (x1 - x0) * i / n) - (th >> 1), Math.round(y0 + (y1 - y0) * i / n) - (th >> 1), th, th, c); }
function gOutline(s) { const o = s.d.slice(); for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) if (s.d[y * s.w + x] === 255) { const n = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([a, b]) => { const X = x + a, Y = y + b; return X >= 0 && Y >= 0 && X < s.w && Y < s.h && s.d[Y * s.w + X] !== 255; }); if (n) o[y * s.w + x] = INK; } s.d = o; }
function gFlip(s) { if (s._f) return s._f; const f = grid(s.w, s.h); for (let y = 0; y < s.h; y++) for (let x = 0; x < s.w; x++) f.d[y * s.w + x] = s.d[y * s.w + (s.w - 1 - x)]; return (s._f = f); }
// blit: (x, y) = where the sprite's top-left lands. o: flip, rot (radians, about pivot px,py), ghost (dithered), sy (vertical twist -1..1 about py),
// c0/c1 (draw only columns c0..c1-1 of the sprite).
function blit(s, x, y, o = {}) {
  const sp = o.flip ? gFlip(s) : s, px = o.flip ? s.w - 1 - (o.px === undefined ? s.w / 2 : o.px) : (o.px === undefined ? s.w / 2 : o.px), py = o.py === undefined ? s.h / 2 : o.py;
  const rot = o.rot || 0, sy = o.sy === undefined ? 1 : o.sy, c0 = o.c0 || 0, c1 = o.c1 || s.w, cs = Math.cos(rot), sn = Math.sin(rot), r = Math.ceil(Math.hypot(s.w, s.h) / 2 + 2);
  const ox = Math.round(x + px), oy = Math.round(y + py);
  if (!rot && sy === 1) { for (let j = 0; j < s.h; j++) for (let i = c0; i < c1; i++) { const c = sp.d[j * s.w + i]; if (c !== 255 && !(o.ghost && ((i + j) & 1))) P(ox - Math.round(px) + i, oy - Math.round(py) + j, c); } return; }
  if (Math.abs(sy) < 0.12 && !rot) { for (let i = c0; i < c1; i++) { for (let j = 0; j < s.h; j++) { const c = sp.d[j * s.w + i]; if (c !== 255) { P(ox - Math.round(px) + i, oy, INK); break; } } } return; }   // edge-on: a thin ink line
  for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
    const ux = dx * cs + dy * sn, uy = -dx * sn + dy * cs;                                            // dest offset -> source offset (inverse rotation)
    const sx = Math.round(px + ux), sY = Math.round(py + uy / (Math.abs(sy) < 0.12 ? 0.12 : sy));
    if (sx < c0 || sx >= c1 || sY < 0 || sY >= s.h) continue;
    const c = sp.d[sY * s.w + sx]; if (c !== 255 && !(o.ghost && ((dx + dy) & 1))) P(ox + dx, oy + dy, c);
  }
}

// ---- world layers (built once into small canvases, scrolled with wrap-around: parallax)
const TW = 240;                                                 // layer tile width, every pattern repeats every TW pixels
function mkLayer(w, h, fn) { const c = document.createElement('canvas'); c.width = w; c.height = h; const gg = c.getContext('2d'); const sv = g; g = gg; fn(); g = sv; return c; }
function buildWorld(api) {
  const rg = api.rng('pixel-world');
  LAYER.sky = mkLayer(LW, GY, () => { R(0, 0, LW, GY, SKY); for (let y = 96; y < 134; y++) { const d = (y - 96) / 38; for (let x = 0; x < LW; x++) if (BAYER[y & 3][x & 3] < d * 16) P(x, y, SKYL); } R(0, 134, LW, GY - 134, SKYL); });
  LAYER.far = mkLayer(TW, GY, () => { for (let x = 0; x < TW; x++) { const h = 44 + 9 * Math.sin(x / TW * Math.PI * 2) + 5 * Math.sin(x / TW * Math.PI * 6 + 1); const y = Math.round(GY - h); R(x, y, 1, GY - y, GRL); P(x, y, GRS); } });
  LAYER.mid = mkLayer(TW, GY, () => {
    for (let x = 0; x < TW; x++) { const h = 22 + 6 * Math.sin(x / TW * Math.PI * 4 + 2) + 3 * Math.sin(x / TW * Math.PI * 10); const y = Math.round(GY - h); R(x, y, 1, GY - y, GRS); P(x, y, GRD); }
    [[34, 0], [148, 1]].forEach(([tx, v]) => { R(tx - 2, GY - 34, 5, 20, DRT); R(tx + 1, GY - 34, 2, 20, DRD); ell(tx, GY - 40, 13, 11, GRD); ell(tx - 3, GY - 43, 9, 7, GRS); dith(tx - 9, GY - 50, 10, 6, GRL, 0.5); if (v) { P(tx + 5, GY - 36, PNK); P(tx - 6, GY - 33, PNK); } });
    [[96, 5], [202, 4]].forEach(([bx, r]) => { ell(bx, GY - 7, r + 6, r + 1, GRD); ell(bx - 1, GY - 9, r + 3, r - 1, GRS); });
  });
  LAYER.ground = mkLayer(TW, LH - GY, () => {
    R(0, 0, TW, 6, GRS); R(0, 0, TW, 1, GRL); for (let i = 0; i < 26; i++) { const x = Math.floor(rg() * TW); R(x, 1, 1, 3, GRL); P(x + 1, 4, GRD); }
    for (let x = 0; x < TW; x += 4) { P(x, 6, GRD); P(x + 2, 7, GRD); }
    R(0, 8, TW, LH - GY - 8, DRT); R(0, 8, TW, 1, DRD);
    for (let y = 20; y < LH - GY; y += 22) for (let x = 0; x < TW; x += 2) if (((x >> 1) + (y >> 1)) % 3 === 0) P(x, y, DRD);                 // faint strata
    [[18, 84, PNK], [70, 100, YEL], [121, 80, BLU], [173, 96, PNK], [214, 86, YEL]].forEach(([x, y, c]) => { R(x, y, 5, 4, INK); R(x + 1, y + 1, 3, 2, c); P(x + 1, y + 1, WHITE); });          // gems buried in the dirt (below the subtitle band)
    [[40, 106], [150, 108]].forEach(([x, y]) => { R(x, y, 9, 3, INK); R(x + 1, y + 1, 7, 1, WHITE); R(x - 1, y - 1, 3, 2, WHITE); R(x - 1, y + 2, 3, 2, WHITE); R(x + 7, y - 1, 3, 2, WHITE); R(x + 7, y + 2, 3, 2, WHITE); });   // little bones
    for (let i = 0; i < 34; i++) { const x = Math.floor(rg() * TW), y = 12 + Math.floor(rg() * (LH - GY - 16)); if (rg() < 0.5) { P(x, y, DRL); P(x + 1, y, DRL); P(x, y + 1, DRD); } else { P(x, y, DRD); P(x + 1, y + 1, DRD); } }
  });
  const cloud = (w, h) => mkLayer(w, h, () => { const rr = api.rng('cl' + w); ell(w / 2, h - 7, w / 2 - 1, 6, WHITE); [0.3, 0.55, 0.78].forEach((u, k) => ell(Math.round(w * u), h - 11 - (k === 1 ? 4 : 1), 8 - k, 7 - (k === 1 ? 0 : 2), WHITE)); R(2, h - 3, w - 4, 3, SKYL); R(4, h - 4, w - 8, 1, SKYL); });
  LAYER.cloud = [cloud(44, 22), cloud(32, 17), cloud(54, 26)];
  // tile order of the mosaic wipe: diagonal sweep + noise
  const tw = Math.ceil(LW / 12), th = Math.ceil(LH / 12);
  for (let ty = 0; ty < th; ty++) for (let tx = 0; tx < tw; tx++) TILE.push({ x: tx * 12, y: ty * 12, k: ((tx / tw + ty / th) / 2) * 0.7 + rg() * 0.3 });
}
function world(t, cam, o = {}) {                                // sky, sun, clouds, far hills, mid hills + trees, ground. cam in world pixels
  g.drawImage(LAYER.sky, 0, 0);
  const sx = 144, sy = 112, f = Math.floor(t * 2) & 1; ell(sx, sy, 10, 10, YEL); ell(sx, sy, 7, 7, WHITE); ell(sx, sy, 6, 6, YEL);                // sun with a blinking ray ring
  for (let k = 0; k < 8; k++) { const a = k / 8 * Math.PI * 2 + (f ? Math.PI / 8 : 0); R(sx + Math.round(Math.cos(a) * 15), sy + Math.round(Math.sin(a) * 15), 2, 2, YEL); }
  [[20, 78, 0, 5], [120, 58, 1, 8], [64, 128, 2, 4], [150, 150, 1, 6]].forEach(([x, y, k, v]) => { const c = LAYER.cloud[k], xx = ((x - t * v - cam * 0.08) % (LW + 80) + LW + 80) % (LW + 80) - 50; g.drawImage(c, Math.round(xx), y); });
  const lay = (cv, f2, y0) => { const off = -(((cam * f2) % TW) + TW) % TW; g.drawImage(cv, Math.round(off), y0); g.drawImage(cv, Math.round(off + TW), y0); };
  lay(LAYER.far, 0.18, 0); lay(LAYER.mid, 0.45, 0); lay(LAYER.ground, 1, GY);
}
function shadow(x, y, rx) { ell(Math.round(x), y + 2, rx, 1, GRD); }
function panel(x, y, w, h, fill = WHITE, o = {}) {              // chunky retro window: hard shadow, ink border with cut corners
  R(x + 3, y + 3, w, h, INK); R(x + 1, y, w - 2, h, INK); R(x, y + 1, w, h - 2, INK); R(x + 2, y + 2, w - 4, h - 4, fill);
  if (fill !== WHITE) R(x + 2, y + 2, w - 4, 1, o.hi === undefined ? SKYL : o.hi);
}
function chip(str, cx, y, o = {}) {                             // label chip: panel around pixel text; returns its box
  const sc = o.sc || 1, ls = o.wrap ? wrapText(str, sc, o.wrap) : [str], w = Math.max(...ls.map(l => txtW(l, sc))) + 10, h = (ls.length - 1) * 11 * sc + 17;
  const x = Math.round(cx - w / 2); panel(x, y, w, h, o.fill === undefined ? WHITE : o.fill); text(str, Math.round(cx), y + 6 + (o.dy || 0), sc, o.col === undefined ? INK : o.col, { align: 'c', wrap: o.wrap }); return [x, y, w, h];
}
function arrow(x, y, dir, c, f = 0) {                           // small pixel arrow; dir 'u' 'd' 'l' 'r'; f = bob offset
  const d = { u: [0, -1], d: [0, 1], l: [-1, 0], r: [1, 0] }[dir]; x += d[0] * f; y += d[1] * f;
  for (let i = 0; i < 4; i++) { if (dir === 'u') R(x - i, y + i, 2 * i + 1, 1, c); if (dir === 'd') R(x - i, y - i, 2 * i + 1, 1, c); if (dir === 'l') R(x + i, y - i, 1, 2 * i + 1, c); if (dir === 'r') R(x - i, y - i, 1, 2 * i + 1, c); }
  if (dir === 'u') R(x - 1, y + 4, 3, 5, c); if (dir === 'd') R(x - 1, y - 8, 3, 5, c); if (dir === 'l') R(x + 4, y - 1, 5, 3, c); if (dir === 'r') R(x - 8, y - 1, 5, 3, c);
}
function spark(x, y, t, seed, c = WHITE) {                      // 4-frame twinkle
  const k = Math.floor(t * 6 + seed) & 3; if (k === 0) { P(x, y, c); return; }
  const r = k === 2 ? 3 : 2; R(x - r, y, 2 * r + 1, 1, c); R(x, y - r, 1, 2 * r + 1, c); if (k === 2) { P(x, y, WHITE); } }
function coin(x, y, t) { const w = [7, 5, 3, 5][Math.floor(t * 8) & 3]; ell(x, y, w >> 1, 3, INK); ell(x, y, (w >> 1) - 1 < 0 ? 0 : (w >> 1) - 1, 2, YEL); if (w > 4) P(x - 1, y - 1, WHITE); }
function heart(x, y, c = PNK) { R(x, y, 2, 2, c); R(x + 3, y, 2, 2, c); R(x - 1, y + 1, 7, 2, c); R(x, y + 3, 5, 1, c); R(x + 1, y + 4, 3, 1, c); P(x + 2, y + 5, c); }
function puff(x, y, u) { if (u <= 0 || u >= 1) return; const r = 1 + Math.floor(u * 6), a = u < 0.6 ? WHITE : SKYL; ell(Math.round(x - 4 - u * 10), y - r, r, r, a); ell(Math.round(x + 4 + u * 10), y - r, r, r, a); }
let TMP = null;
function ditherIn(d, fn) {                                       // draw fn() on a scratch canvas, then copy it to the frame through an ordered-dither mask of density d (0-1): a pixel dissolve instead of a slide
  if (d >= 1) { fn(); return; } if (d <= 0.01) return;
  const real = g; g = TMP; g.clearRect(0, 0, LW, LH); fn(); g = real;
  const im = TMP.getImageData(0, 0, LW, LH), a = im.data;
  for (let y = 0; y < LH; y++) for (let x = 0; x < LW; x++) { const i = (y * LW + x) * 4; if (a[i + 3] && !(BAYER[y & 3][x & 3] < d * 16)) a[i + 3] = 0; }
  TMP.putImageData(im, 0, 0); g.drawImage(TMP.canvas, 0, 0);
}
function wipe(api) {                                            // pixel mosaic between scenes: a diagonal sweep of white-ish tiles (never fully covers)
  const i = api.canh, n = api.dsCanh.length, tc = api.tCanh, d = 0.4; let cov = 0;
  if (i > 0) cov = Math.max(cov, 1 - api.ease.inOut(tc / d)); if (i < n - 1) cov = Math.max(cov, api.ease.inOut((tc - (api.dur - d)) / d));
  if (cov <= 0.01) return; const lim = cov * 0.96;
  TILE.forEach(q => { if (q.k < lim) { R(q.x, q.y, 12, 12, SKYL); R(q.x + 2, q.y + 2, 8, 8, WHITE); } });
}

// ============================================================ SPRITES: the hero (replace for a new topic)
// cat facing right, grid 40 x 30, feet at y = 27. o: sq (squash px), legs {bf,bn,ff,fn} = [dx, lift], tail [angle, curl], eye 'o' | '^' | 'w', mouth
function mkCat(o = {}) {
  const s = grid(40, 30), sq = o.sq || 0, by = 17 + sq, hip = by + 4, tl = o.tail || [-2.7, 0.14];
  const lg = Object.assign({ bf: [-3, 0], bn: [2, 0], ff: [-1, 0], fn: [3, 0] }, o.legs || {});
  const leg = (hx, k, col) => { const [dx, lift] = lg[k], fy = 27 - lift; gLine(s, hx, hip, hx + dx, fy, col, 3); gRect(s, hx + dx - 1, fy - 1, 3, 2, WHITE); };
  let tx = 6, ty = by - 2, a = tl[0];                                                       // tail: a curved chain of 3 x 3 blocks
  for (let i = 0; i < 15; i++) { gRect(s, tx - 1, ty - 1, 3, 3, i > 12 ? ORD : ORG); tx += Math.cos(a); ty += Math.sin(a); a += tl[1]; }
  leg(10, 'bf', ORD); leg(23, 'ff', ORD);
  gEll(s, 17, by, 11, 6, ORG); gEll(s, 17, by + 3, 8, 2, WHITE);
  [10, 14, 18, 22].forEach(x => gRect(s, x, by - 6, 1, 3, ORD));
  leg(8, 'bn', ORG); leg(21, 'fn', ORG);
  gEll(s, 29, by - 5, 7, 6, ORG); gTri(s, 25, by - 15, 7, 7, ORG); gTri(s, 32, by - 15, 7, 7, ORG);
  gRect(s, 25, by - 11, 1, 2, PNK); gRect(s, 32, by - 11, 1, 2, PNK); gRect(s, 28, by - 10, 3, 1, ORD); gRect(s, 30, by - 9, 1, 2, ORD);
  gEll(s, 33, by - 2, 3, 2, WHITE); gset(s, 35, by - 3, PNK); gset(s, 34, by - 3, PNK);
  gset(s, 28, by - 2, PNK);
  if (o.eye === '^') { gset(s, 30, by - 5, INK); gset(s, 31, by - 6, INK); gset(s, 32, by - 5, INK); }
  else if (o.eye === 'w') { gRect(s, 30, by - 7, 3, 4, WHITE); gRect(s, 31, by - 6, 2, 2, INK); }
  else { gRect(s, 30, by - 7, 2, 3, WHITE); gRect(s, 31, by - 6, 1, 2, INK); }
  if (o.mouth) { gRect(s, 33, by - 1, 2, 2, INK); }
  gOutline(s); return s;
}
function buildSprites() {
  const ph = k => { const p = k * Math.PI / 2, a = Math.round(3 * Math.sin(p)), b = Math.round(3 * Math.sin(p + Math.PI)), la = Math.max(0, Math.round(2 * Math.cos(p))), lb = Math.max(0, Math.round(2 * Math.cos(p + Math.PI))); return { bn: [a, la], ff: [a, la], bf: [b, lb], fn: [b, lb] }; };
  CAT.stand = [mkCat({ tail: [-2.7, 0.14] }), mkCat({ tail: [-2.2, 0.05] })];
  CAT.walk = [0, 1, 2, 3].map(k => mkCat({ legs: ph(k), tail: [-2.6, 0.1] }));
  CAT.happy = [mkCat({ eye: '^', tail: [-2.7, 0.2] }), mkCat({ eye: '^', tail: [-2.0, 0.0] })];
  CAT.air = mkCat({ legs: { bf: [-6, 4], bn: [-3, 3], ff: [6, 4], fn: [9, 3] }, eye: 'w', mouth: true, tail: [-2.9, 0.05] });
  CAT.tuck = mkCat({ legs: { bf: [0, 4], bn: [2, 4], ff: [2, 4], fn: [4, 4] }, eye: 'w', tail: [-2.4, 0.22] });
  CAT.land = mkCat({ sq: 4, legs: { bf: [-4, 0], bn: [-1, 0], ff: [2, 0], fn: [5, 0] }, eye: '^', tail: [-2.4, -0.1] });
  CAT.pre = mkCat({ sq: 2, legs: { bf: [-3, 0], bn: [0, 0], ff: [0, 0], fn: [3, 0] }, eye: 'w' });
}
const catBox = (fx, fy) => [(fx - 18) * SC, (fy - 29) * SC, (fx + 18) * SC, (fy + 1) * SC];
function drawCat(s, fx, fy, o = {}) { blit(s, Math.round(fx) - 20, Math.round(fy) - 27, Object.assign({ px: 17, py: 17 }, o)); }   // (fx, fy) = ground point under the cat
const frame = (arr, t, fps = 6) => arr[Math.floor(t * fps) % arr.length];
function wall(x, y, w) {                                        // brick wall from y down to the ground
  const h = GY - y; R(x, y, w, h, DRT); R(x, y, w, 3, DRL);
  for (let j = 0; j < h - 3; j += 6) { R(x, y + 3 + j, w, 1, DRD); for (let i = (j / 6 % 2) * 6; i < w; i += 12) R(x + i, y + 3 + j, 1, Math.min(6, h - 3 - j), DRD); }
  R(x, y, w, 1, INK); R(x, y, 1, h, INK); R(x + w - 1, y, 1, h, INK);
}
function bale(x, y, w, h) {                                     // hay bale (soft landing)
  R(x, y, w, h, YEL); for (let i = 3; i < w - 3; i += 5) { R(x + i, y + 2, 1, 4, ORG); R(x + i + 2, y + h - 6, 1, 4, ORG); } R(x + 8, y, 2, h, DRT); R(x + w - 10, y, 2, h, DRT);
  R(x, y, w, 1, INK); R(x, y + h - 1, w, 1, INK); R(x, y, 1, h, INK); R(x + w - 1, y, 1, h, INK); R(x + 1, y + 1, w - 2, 1, WHITE);
}

// ============================================================ SHOTS (edit these for a new topic)
// each draws one scene; tc = seconds in the scene, api.dur = scene length, api.sc.labels = words for the picture
const SHOTS = {
  // 1. hook: the cat on a wall slips off, somersaults, lands on a hay bale. labels: [title]
  wall_hop(tc, api) {
    const L = api.sc.labels || [], cam = tc * 2; world(tc, cam);
    const wx = 6 - cam, wy = 150, bx = 96 - cam; wall(wx, wy, 52); bale(bx, 184, 44, 16);
    const t0 = 1.0, fl = 1.15, u = api.clamp((tc - t0) / fl);                                   // take-off, flight length
    let s, o = {}, fx, fy;
    if (tc < t0) { fx = 26 - cam; fy = wy; s = tc > t0 - 0.35 ? CAT.pre : frame(CAT.stand, tc, 3); }
    else if (tc < t0 + fl) { fx = api.lerp(30, 108, api.ease.inOut(u)) - cam; fy = api.lerp(wy, 184, u * u) - 26 * Math.sin(Math.PI * u) * (1 - u * 0.3); o.rot = 2 * Math.PI * api.ease.inOut(api.clamp((u - 0.05) / 0.85)); s = u > 0.8 ? CAT.air : u < 0.1 ? CAT.air : CAT.tuck; }
    else { const k = tc - t0 - fl; fx = 108 - cam; fy = 184; s = k < 0.25 ? CAT.land : k < 0.5 ? CAT.pre : frame(CAT.walk, tc, 8); if (k > 0.5) { const q = ((k - 0.5) * 14) % 48; fx += q < 24 ? q : 48 - q; o.flip = q >= 24; } puff(fx, 184, api.clamp(k / 0.5)); }   // after landing the cat strolls back and forth on the bale
    drawCat(s, fx, fy, o);
    HB = [catBox(fx, fy)];
    if (tc > t0 + fl) [[-16, -34], [14, -30], [0, -40]].forEach(([dx, dy], k) => spark(Math.round(fx + dx), Math.round(fy + dy), tc, k * 1.3, YEL));
    const ty = 26 + 0;                                           // title: big yellow pixel letters, drops in with a bounce
    const pop = api.ease.outBack(api.clamp(tc / 0.35)), out = api.clamp((tc - 3.6) / 0.4);
    if (out < 1 && L[0]) { const sc = 2; text(L[0], 90, Math.round(ty - 30 * (1 - pop) - 40 * out), sc, YEL, { align: 'c', outline: INK, shadow: INK, wrap: 160, lh: 12 }); }
  },
  // 2. a tiny balance sensor in the ear: zoom window with 3 canal loops and a level bubble. labels: [ear, question]
  inner_ear(tc, api) {
    const L = api.sc.labels || [], cam = tc * 3; world(tc, cam);
    const fx = 56, fy = 200; shadow(fx, fy, 11); drawCat(frame(CAT.stand, tc, 3), fx, fy); HB = [catBox(fx, fy), [40 * SC, 56 * SC, 170 * SC, 146 * SC]];
    const pin = api.ease.outBack(api.clamp(tc / 0.45)); if (pin <= 0) return;
    const x = 12, y = 46, w = 156, h = 92;                                                          // window
    lineTh(fx + 12, fy - 24, 70, y + h + 3, INK, 1); lineTh(fx + 13, fy - 24, 71, y + h + 3, WHITE, 1);   // zoom line from the ear to the window
    panel(x, y, w, h, SKYL); R(x + 2, y + 2, w - 4, 12, BLU); text(L[0] || 'INNER EAR', x + w / 2, y + 4, 1, WHITE, { align: 'c' });
    const cx = x + 44, cy = y + 52;                                                                 // lens with three loops (semicircular canals)
    ell(cx, cy, 31, 31, INK); ell(cx, cy, 29, 29, WHITE);
    const w1 = api.wordTime('tiny') ?? 1.2, k = Math.floor(tc * 4);
    ringCol(cx, cy, 22, 8, PNK, WHITE, 2); ringCol(cx, cy, 8, 22, BLU, WHITE, 2); ringCol(cx + 3, cy + 1, 15, 15, ORG, WHITE, 2);
    ell(cx + 3, cy + 1, 4, 4, YEL); ell(cx + 3, cy + 1, 3, 3, ORG);                                  // the little stone that senses gravity
    P(cx - 20 + (k % 3), cy - 22, WHITE);
    const vx = x + 92, vy = y + 60, bub = api.clamp(0.5 + 0.5 * Math.sin(tc * 1.7 + 1.6));              // level vial with a bubble
    panel(vx, vy, 56, 16, WHITE); R(vx + 4, vy + 6, 48, 4, SKY); ell(vx + 8 + Math.round(bub * 40), vy + 8, 4, 3, WHITE); ell(vx + 8 + Math.round(bub * 40), vy + 8, 3, 2, SKYL); R(vx + 27, vy + 2, 1, 12, INK);
    const q = api.wordTime('which') ?? 3.2; if (tc > q - 0.1) { const bob = Math.round(Math.sin(tc * 6) * 2); arrow(x + 120, y + 36 + bob, 'u', YEL, 0); chip(L[1] || 'WHICH WAY IS UP?', 100, 148, { wrap: 156 }); }
  },
  // 3. a cat falls upside down: the front half twists first, the back half follows; dithered ghosts mark the 4 steps. labels: [front, back]
  twist_fall(tc, api) {
    const L = api.sc.labels || [], cam = tc * 2; world(tc, cam); bale(110 - cam, 184, 44, 16);
    const T0 = 0.3, T1 = api.dur - 1.0, u = api.clamp((tc - T0) / (T1 - T0)), sm = x => api.ease.inOut(api.clamp(x));
    const path = uu => [api.lerp(28, 132, uu), api.lerp(92, 184, uu * uu * 0.8 + uu * 0.2)];
    const roll = v => { const c = Math.cos(Math.PI * (1 - sm(v))); return (c < 0 ? -1 : 1) * Math.max(0.45, Math.abs(c)); };          // half-roll: -1 belly up .. 1 belly down, never edge-on
    const sy = uu => [roll((uu - 0.2) / 0.28), roll((uu - 0.5) / 0.28)];                  // [front, back] vertical twist: -1 = belly up, 1 = belly down
    const twist = (fx, fy, uu, o) => { const [a, b] = sy(uu), k = uu > 0.88 ? CAT.air : CAT.tuck; blit(k, Math.round(fx) - 20, Math.round(fy) - 27, Object.assign({ px: 17, py: 16, c0: 0, c1: 17, sy: b }, o)); blit(k, Math.round(fx) - 20, Math.round(fy) - 27, Object.assign({ px: 17, py: 16, c0: 17, c1: 40, sy: a }, o)); };
    [0.05, 0.35, 0.63].forEach((uu, k) => { if (u > uu + 0.03) { const [fx, fy] = path(uu); twist(fx, fy, uu, { ghost: true }); chip(String(k + 1), Math.round(fx) + 4, Math.round(fy) - 50, { fill: YEL }); } });
    let [fx, fy] = path(u); const landed = tc >= T1;
    if (!landed) twist(fx, fy, u, {}); else { const k = tc - T1; fx = 132; fy = 184; drawCat(k < 0.25 ? CAT.land : frame(CAT.happy, tc, 4), fx, fy); puff(fx, 184, api.clamp(k / 0.5)); }
    HB = [catBox(Math.round(fx), Math.round(fy))];
    const a = api.wordTime('front') ?? 1.4, b = api.wordTime('back') ?? 3.4;
    if (tc > a - 0.1) chip(L[0] || 'FRONT HALF FIRST', 104, 28, { fill: SKYL });
    if (tc > b - 0.1) chip(L[1] || 'THEN THE BACK', 104, 48, { fill: SKYL });
  },
  // 4. x-ray window: a pixel skeleton with a wavy spine and a flashing floating collarbone. labels: [spine, collarbones, header]
  x_ray(tc, api) {
    const L = api.sc.labels || [], cam = tc * 2; world(tc, cam);
    const px = 10, py = 52, pw = 160, ph = 146; panel(px, py, pw, ph, BLU); R(px + 2, py + 2, pw - 4, 12, INK); text(L[2] || 'X-RAY', px + 8, py + 4, 1, YEL);
    for (let y = py + 18; y < py + ph - 6; y += 8) for (let x = px + 6; x < px + pw - 6; x += 8) P(x, y, SKY);                                          // dot grid
    const sweep = (tc * 28) % (ph - 20); R(px + 3, py + 16 + Math.round(sweep), pw - 6, 1, SKYL); dith(px + 3, py + 17 + Math.round(sweep), pw - 6, 3, SKYL, 0.4);   // scan bar
    const arch = 0.65 + 0.35 * Math.sin(tc * 1.6), N = 13, sp = [];
    for (let i = 0; i <= N; i++) { const u = i / N; sp.push([Math.round(px + 40 + u * 94), Math.round(py + 72 - 14 * arch * Math.sin(Math.PI * u) + 2.5 * Math.sin(tc * 3 - i * 0.8))]); }
    const bone = (x0, y0, x1, y1) => { lineTh(x0, y0, x1, y1, INK, 5); lineTh(x0, y0, x1, y1, WHITE, 3); };
    const sh = sp[10], hipP = sp[2];
    bone(hipP[0], hipP[1] + 6, hipP[0] + 7, hipP[1] + 28); bone(hipP[0] + 7, hipP[1] + 28, hipP[0] - 3, hipP[1] + 46); bone(hipP[0] - 8, hipP[1] + 4, hipP[0] - 2, hipP[1] + 30); bone(hipP[0] - 2, hipP[1] + 30, hipP[0] - 11, hipP[1] + 46);
    bone(sh[0] + 4, sh[1] + 12, sh[0] + 6, sh[1] + 30); bone(sh[0] + 6, sh[1] + 30, sh[0] + 10, sh[1] + 46); bone(sh[0] - 3, sh[1] + 12, sh[0] - 1, sh[1] + 30); bone(sh[0] - 1, sh[1] + 30, sh[0] + 3, sh[1] + 46);
    for (let k = 0; k < 6; k++) { const q = sp[6 + k]; lineTh(q[0], q[1] + 3, q[0] + 2, q[1] + 17 - Math.abs(k - 2), INK, 4); lineTh(q[0], q[1] + 3, q[0] + 2, q[1] + 17 - Math.abs(k - 2), WHITE, 2); }   // ribs
    ell(hipP[0], hipP[1] + 2, 8, 6, INK); ell(hipP[0], hipP[1] + 2, 7, 5, WHITE);                                                                  // pelvis
    for (let i = 0; i < 6; i++) { const q = [px + 40 - i * 2 - 8, py + 78 + i * 3 + Math.round(Math.sin(tc * 4 - i) * 2)]; if (i === 0) { lineTh(hipP[0] - 5, hipP[1] + 4, q[0], q[1], INK, 4); } R(q[0] - 2, q[1] - 2, 4 - (i > 5 ? 1 : 0), 4 - (i > 5 ? 1 : 0), WHITE); }   // tail bones
    sp.forEach((q, i) => { R(q[0] - 3, q[1] - 3, 7, 6, INK); R(q[0] - 2, q[1] - 2, 5, 4, WHITE); });
    const hl = api.wordTime('bendy') ?? 0.8, fc = api.wordTime('floating') ?? 2.6;
    if (tc > hl) { const fl = Math.floor(tc * 5) & 1; sp.forEach(q => { if (fl) R(q[0] - 2, q[1] - 2, 5, 4, YEL); }); }
    const nk = sp[N]; ell(nk[0] + 9, nk[1] - 4, 11, 9, INK); ell(nk[0] + 9, nk[1] - 4, 10, 8, WHITE); R(nk[0] + 11, nk[1] - 7, 3, 4, INK); R(nk[0] + 15, nk[1] - 1, 3, 2, INK); gTriDraw(nk[0] + 3, nk[1] - 14, 7, 7); gTriDraw(nk[0] + 12, nk[1] - 14, 7, 7);
    const cb = [sh[0] + 2, sh[1] + 12];                                                                                                               // collarbone: a short floating bar, not joined to the other bones
    R(cb[0] - 5, cb[1] - 2, 11, 5, INK); R(cb[0] - 4, cb[1] - 1, 9, 3, YEL);
    if (tc > fc - 0.2) { const b2 = Math.floor(tc * 4) & 1; if (b2) ellOutline(cb[0], cb[1], 10, 8, YEL); }
    const c1 = chip(L[0] || 'BENDY SPINE', px + 56, py + 20, { fill: WHITE }); if (tc > hl - 0.1) arrow(px + 56, py + 54, 'd', YEL, Math.round(Math.sin(tc * 6) * 2));
    if (tc > fc - 0.1) { chip(L[1] || 'FLOATING COLLARBONES', px + 82, py + ph - 24, { fill: WHITE, wrap: 140 }); }
    HB = [[px * SC, py * SC, (px + pw) * SC, (py + ph) * SC]];
  },
  // 5. landing: legs bend like springs (zig-zag coils), tail swings, BOING. labels: [springs, tail, boing]
  spring_landing(tc, api) {
    const L = api.sc.labels || [], cam = tc * 2; world(tc, cam);
    const k = (tc % 2.4) / 2.4, ground = 200; let fy, s, fx = 82;
    if (k < 0.34) { const u = k / 0.34; fy = api.lerp(126, ground, u * u); s = u < 0.8 ? CAT.tuck : CAT.air; }
    else if (k < 0.5) { const u = (k - 0.34) / 0.16; fy = ground; s = u < 0.5 ? CAT.land : CAT.pre; }
    else if (k < 0.78) { const u = (k - 0.5) / 0.28; fy = ground - 12 * Math.sin(Math.PI * u); s = CAT.pre; } else { fy = ground; s = frame(CAT.happy, tc, 4); }
    shadow(fx, ground, 10); drawCat(s, fx, fy); HB = [catBox(fx, fy)];
    const showS = tc > (api.wordTime('springs') ?? 2.2) - 0.2;
    if (showS) { [[fx - 22], [fx + 22]].forEach(([sx]) => { const top = 176, bot = ground, comp = k >= 0.34 && k < 0.5 ? 0.45 : 1, h = Math.round((bot - top) * comp); for (let i = 0; i < 6; i++) { const y0 = bot - Math.round(h * i / 6), y1 = bot - Math.round(h * (i + 1) / 6); lineTh(sx + (i % 2 ? 5 : -5), y0, sx + (i % 2 ? -5 : 5), y1, INK, 3); lineTh(sx + (i % 2 ? 5 : -5), y0, sx + (i % 2 ? -5 : 5), y1, YEL, 1); } R(sx - 7, bot, 15, 2, INK); R(sx - 7, bot - h - 2, 15, 2, INK); }); chip(L[0] || 'SPRING LEGS', 90, 38, { fill: WHITE }); }
    const showT = tc > (api.wordTime('tail') ?? 4.0) - 0.2;
    if (showT) { chip(L[1] || 'TAIL = STEERING', 90, 58, { fill: SKYL }); const a = Math.floor(tc * 5) & 1; arrow(fx - 36, fy - 32, 'l', PNK, a ? 2 : 0); arrow(fx - 30, fy - 46, 'u', PNK, a ? 0 : 2); }
    if (k >= 0.34 && k < 0.62) { const sh = Math.floor((k - 0.34) * 40) & 1; text(L[2] || 'BOING!', 138 + sh, 140, 2, YEL, { align: 'c', outline: INK, shadow: INK }); }
    if (k >= 0.36 && k < 0.7) puff(fx, 200, (k - 0.36) / 0.34);
  },
  // 6. payoff: the cat trots through a scrolling world collecting coins; LEVEL CLEAR banner. labels: [banner, unlocked]
  level_clear(tc, api) {
    const L = api.sc.labels || [], end = api.dur - 2.1, run = Math.min(tc, end), cam = run * 46, fx = 70, fy = 200;
    world(tc, cam);
    for (let i = 0; i < 8; i++) { const wx = 150 + i * 46, sx = Math.round(wx - cam), got = cam + fx > wx; if (!got && sx < LW + 8) { coin(sx, 168 - (i % 3) * 6 + Math.round(Math.sin(tc * 5 + i) * 2), tc); } else if (got && cam + fx - wx < 28 && sx > -8) { spark(sx, 164, tc, i, YEL); R(sx - 2, 150 - Math.round((cam + fx - wx) * 0.4), 1, 1, WHITE); } }
    [[260, 0], [420, 1]].forEach(([wx, v]) => { const sx = Math.round(wx - cam); if (sx > -12 && sx < LW + 12) { R(sx, GY - 8, 1, 8, GRD); R(sx - 3, GY - 12, 7, 6, v ? PNK : YEL); R(sx - 1, GY - 10, 3, 2, WHITE); } });
    const walking = tc < end; shadow(fx, fy, 11); drawCat(walking ? frame(CAT.walk, tc, 10) : frame(CAT.happy, tc, 4), fx, fy - (walking ? 0 : Math.round(4 * Math.abs(Math.sin((tc - end) * 6)))));
    HB = [catBox(fx, fy)];
    const bu = api.ease.out(api.clamp((tc - end + 1.4) / 1.1));
    if (bu > 0.01) ditherIn(bu, () => { const by0 = 50; panel(14, by0, 152, 56, YEL); R(16, by0 + 2, 148, 52, SKYL); R(18, by0 + 4, 144, 48, WHITE); text(L[0] || 'LEVEL CLEAR!', 90, by0 + 8, 2, ORD, { align: 'c', shadow: INK }); text(L[1] || 'REFLEX UNLOCKED', 90, by0 + 36, 1, BLU, { align: 'c' }); [28, 152].forEach((x, i) => spark(x, by0 + 12 + i * 4, tc, i * 2, YEL)); });
    if (tc > end) { [[-12, -36], [14, -40], [0, -48]].forEach(([dx, dy], k) => heart(fx + dx - 2, fy + dy - Math.round(((tc - end) * 8 + k * 5) % 14), PNK)); }
    const conf = api.rng('conf'); const nc = Math.round(34 * api.clamp((tc - end + 0.6) / 1.2)); for (let i = 0; i < nc; i++) { const cx0 = conf() * LW, sp0 = 20 + conf() * 30, c = [YEL, PNK, BLU, GRL, ORG, PUR][i % 6]; R(Math.round(cx0 + Math.sin(tc * 2 + i) * 4), Math.round(((tc - end + 0.8) * sp0 + conf() * 40) % 205) + 10, 2, 2, c); }
  },
};
function gTriDraw(x, y, w, h) { for (let r = 0; r < h; r++) { const half = Math.round((w / 2) * (r + 1) / h); R(x - half, y + r, 2 * half + 1, 1, INK); } for (let r = 1; r < h; r++) { const half = Math.round((w / 2) * (r + 1) / h) - 1; if (half >= 0) R(x - half, y + r, 2 * half + 1, 1, WHITE); } }
const ORDER = ['wall_hop', 'inner_ear', 'twist_fall', 'x_ray', 'spring_landing', 'level_clear'];

// ============================================================ lifecycle
export async function khoiTao(api) {
  lo = document.createElement('canvas'); lo.width = LW; lo.height = LH; g = lo.getContext('2d'); g.imageSmoothingEnabled = false;
  const tc2 = document.createElement('canvas'); tc2.width = LW; tc2.height = LH; TMP = tc2.getContext('2d', { willReadFrequently: true }); TMP.imageSmoothingEnabled = false;
  buildWorld(api); g = lo.getContext('2d'); buildSprites();
}
export function ve(t, api) {
  A = api; const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  g = lo.getContext('2d'); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, LW, LH); HB = [];
  f(api.tCanh, api); wipe(api);
  const c = api.ctx; c.imageSmoothingEnabled = false; c.drawImage(lo, 0, 0, LW * SC, LH * SC);
}
export function hop(t, api) { return HB; }
