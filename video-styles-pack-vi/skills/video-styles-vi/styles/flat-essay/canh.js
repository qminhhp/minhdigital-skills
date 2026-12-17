// flat-essay: a tidy flat-vector lecture. Light grey page, big flat colour blocks (no ink outlines, no textures, no shadows),
// a faceless-minimal stick person, flat maps / clocks / number tiles / arrows, a slide-style top rail with progress bars,
// and page changes where the camera zooms out, glides to the next "page" on the desk and zooms back in. Canvas 2D only (no 3D).
// Sample topic: "Why are there 60 minutes in an hour?" (6 scenes). Engine: video-styles free mode.
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (colours, txt, head, tile, clock, fig, plan, pageBase, ve). Change the SHOTS and the words in kich-ban.json.
//   - Each scene of kich-ban.json names a "shot" and has: "kicker" (small grey caps in the top rail), "note" (footer line), "move"
//     ("slide" = the page arrives from the right, "rise" = from below), "labels" (every word drawn on the picture) and "sync"
//     (name -> spoken word; an item with {word: Y.name} starts when that word is said).
//   - Page is 1080 x 1920. Keep art between y = 450 and y = 1290 (headline above, subtitle band 1310-1600, footer below).
//   - The picture is a function of t only: no Math.random, Date, timers.

export const options = { subtitleStyle: 'classic', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
const BG = '#ECEBE6', DESK = '#C9C9C2', INK = '#2B3038', MID = '#7B818B', LIGHT = '#D6D6CF', WHITE = '#FAFAF7';
const RED = '#E8452C', BLUE = '#1F3F94', BLUE2 = '#8DA4D8', PALEB = '#CAD6EE', PALEY = '#F6E9B4';
const PW = 1080, PH = 1920, TR = 0.9, GAP = 90;                 // page size, length of a page change, gap between pages on the desk
let A, PAGES = [];

const pop = (p) => A.ease.outBack(A.clamp(p / 0.6));
function rr(g, x, y, w, h, r) { r = Math.min(r, w / 2, h / 2); g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
function disc(g, x, y, r, col) { g.beginPath(); g.arc(x, y, Math.max(0, r), 0, Math.PI * 2); g.fillStyle = col; g.fill(); }
function txt(g, s, x, y, size, col, o = {}) {                   // one line of text, auto-shrunk to maxW; returns its width
  s = String(s).normalize('NFC'); g.save(); g.textBaseline = 'alphabetic';
  const f = (sz) => (o.w || 800) + ' ' + Math.round(sz) + 'px ' + A.font;
  g.font = f(size); if (o.ls) g.letterSpacing = o.ls + 'px';
  let w = g.measureText(s).width, sz = size; const mx = o.maxW || 920;
  if (w > mx) { sz = size * mx / w; g.font = f(sz); w = mx; }
  g.fillStyle = col; g.globalAlpha *= (o.a === undefined ? 1 : o.a);
  const al = o.align || 'center', x0 = al === 'left' ? x : al === 'right' ? x - w : x - w / 2; g.fillText(s, x0, y); g.restore(); return w;
}
function rise(g, p, fn) {                                       // fade + rise 30 px
  g.save(); g.globalAlpha *= A.clamp(p * 4); g.translate(0, (1 - A.ease.out(A.clamp(p * 2.2))) * 30); fn(); g.restore();
}
function head(g, it, p) {                                       // slide title: lines wipe in one after another; *word* is red
  const segs = it.lines.filter(Boolean).map(l => l.split('*').map((t, i) => ({ t, red: i % 2 === 1 })).filter(s => s.t)), n = segs.length;
  g.save(); g.textBaseline = 'alphabetic'; g.letterSpacing = '-1px';
  let size = it.size || 88; const wOf = (sg, sz) => { g.font = '900 ' + sz + 'px ' + A.font; return sg.reduce((a, s) => a + g.measureText(s.t).width, 0); };
  segs.forEach(sg => { const w = wOf(sg, size); if (w > 920) size = size * 920 / w; }); size = Math.round(size);
  g.fillStyle = RED; rr(g, 80, it.y - size - 52, 96 * A.ease.out(A.clamp(p * 3)), 14, 7); g.fill();   // short red bar above the title
  segs.forEach((sg, j) => {
    const u = A.clamp(p * n - j); if (u <= 0) return; const y = it.y + j * size * 1.14, tw = wOf(sg, size);
    g.save(); g.beginPath(); g.rect(60, y - size, (tw + 40) * A.ease.out(u), size * 1.4); g.clip();
    let x = 80; g.font = '900 ' + size + 'px ' + A.font; sg.forEach(s => { g.fillStyle = s.red ? RED : INK; g.fillText(s.t, x, y); x += g.measureText(s.t).width; }); g.restore();
  });
  g.restore();
}
function tile(g, x, y, w, h, col, label, size, tcol, p, o = {}) { // flat rounded tile that pops in, with one centred label
  if (p <= 0) return; const s = 0.72 + 0.28 * pop(p);
  g.save(); g.globalAlpha *= A.clamp(p * 5); g.translate(x + w / 2, y + h / 2); g.scale(s, s); rr(g, -w / 2, -h / 2, w, h, o.r || 24); g.fillStyle = col; g.fill();
  if (label) txt(g, label, 0, size * 0.36, size, tcol, { w: 900, maxW: w - 36 }); g.restore();
}
function strokePath(g, pts, col, w, p, dash) {                  // flat line drawn up to fraction p of its length; returns the tip
  if (p <= 0) return null; const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const lim = L[L.length - 1] * A.clamp(p); g.save(); g.beginPath(); g.moveTo(pts[0][0], pts[0][1]); let tip = pts[0];
  for (let i = 1; i < pts.length; i++) {
    if (L[i] <= lim) { g.lineTo(pts[i][0], pts[i][1]); tip = pts[i]; }
    else { const u = (lim - L[i - 1]) / Math.max(1e-6, L[i] - L[i - 1]); tip = [A.lerp(pts[i - 1][0], pts[i][0], u), A.lerp(pts[i - 1][1], pts[i][1], u)]; g.lineTo(tip[0], tip[1]); break; }
  }
  g.lineCap = 'round'; g.lineJoin = 'round'; g.setLineDash(dash || []); g.strokeStyle = col; g.lineWidth = w; g.stroke(); g.restore(); return tip;
}
function arrowHead(g, x, y, ang, s, col) { g.save(); g.translate(x, y); g.rotate(ang); g.beginPath(); g.moveTo(0, 0); g.lineTo(-s, -s * 0.62); g.lineTo(-s, s * 0.62); g.closePath(); g.fillStyle = col; g.fill(); g.restore(); }
// ---- clock: dark rim, white face, 12 or 60 ticks, optional red wedge (minutes from 12 o'clock), hour and minute hands (minute = minutes, float)
function clock(g, cx, cy, r, o = {}) {
  const k = Math.PI / 30, n = o.ticks || 12, minute = o.minute || 0;
  disc(g, cx, cy, r, INK); disc(g, cx, cy, r * 0.91, WHITE);
  if (o.wedge && o.wedge[1] > o.wedge[0]) { g.beginPath(); g.moveTo(cx, cy); g.arc(cx, cy, r * 0.74, -Math.PI / 2 + o.wedge[0] * k, -Math.PI / 2 + o.wedge[1] * k); g.closePath(); g.fillStyle = o.wcol || RED; g.fill(); }
  const shown = o.tickShown === undefined ? n : o.tickShown; g.lineCap = 'butt';
  for (let i = 0; i < Math.min(n, shown); i++) {
    const a = i / n * Math.PI * 2 - Math.PI / 2, major = i % (n / 12) === 0, l = r * (major ? 0.12 : 0.055);
    g.strokeStyle = INK; g.lineWidth = r * (major ? 0.035 : 0.016); g.beginPath(); g.moveTo(cx + Math.cos(a) * r * 0.89, cy + Math.sin(a) * r * 0.89); g.lineTo(cx + Math.cos(a) * (r * 0.89 - l), cy + Math.sin(a) * (r * 0.89 - l)); g.stroke();
  }
  g.lineCap = 'round'; g.strokeStyle = INK;
  const ha = ((o.hour === undefined ? minute / 60 : o.hour) * 30 - 90) * Math.PI / 180, ma = (minute * 6 - 90) * Math.PI / 180;
  g.lineWidth = r * 0.06; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(ha) * r * 0.46, cy + Math.sin(ha) * r * 0.46); g.stroke();
  g.lineWidth = r * 0.04; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(ma) * r * 0.7, cy + Math.sin(ma) * r * 0.7); g.stroke();
  disc(g, cx, cy, r * 0.06, o.hub || RED);
}
// ---- the stick person: round head with two dot eyes and a small smile, red pill torso, slate straight limbs; angles in degrees: 0 = down, 90 = right, 180 = up
function limb(g, x, y, a, len, w) { const r = a * Math.PI / 180, ex = x + Math.sin(r) * len, ey = y + Math.cos(r) * len; g.lineWidth = w; g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.stroke(); return [ex, ey]; }
function fig(g, x, y, h, pose, t, col) {                        // x, y = feet; h = height
  const u = h / 10.2, bob = Math.sin(t * 3.1) * 0.12 * u, hipY = y - 4.2 * u + bob, shY = hipY - 3.2 * u, ink = col || INK;
  g.save(); g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = ink;
  limb(g, x - 0.8 * u, hipY, -7, 4.3 * u - bob, 0.62 * u); limb(g, x + 0.8 * u, hipY, 7, 4.3 * u - bob, 0.62 * u);          // legs
  const aL = pose.aL || [-8, -4], aR = pose.aR || [8, 4];
  [[x - 1.0 * u, aL], [x + 1.0 * u, aR]].forEach(([sx, a]) => { const e = limb(g, sx, shY + 0.7 * u, a[0], 2.3 * u, 0.62 * u); limb(g, e[0], e[1], a[1], 2.3 * u, 0.62 * u); });
  rr(g, x - 1.35 * u, shY - 0.3 * u, 2.7 * u, hipY - shY + 0.9 * u, 1.25 * u); g.fillStyle = RED; g.fill();                       // torso
  disc(g, x, shY - 1.85 * u, 1.25 * u, ink);                                                                                      // head
  disc(g, x - 0.45 * u, shY - 1.95 * u, 0.13 * u, WHITE); disc(g, x + 0.45 * u, shY - 1.95 * u, 0.13 * u, WHITE);
  g.strokeStyle = WHITE; g.lineWidth = 0.13 * u; g.beginPath(); g.arc(x, shY - 1.9 * u, 0.5 * u, 0.25 * Math.PI, 0.75 * Math.PI); g.stroke();
  g.restore();
}
const POSE = {
  idle: (t) => ({ aL: [-8 + 2 * Math.sin(t * 2), -4], aR: [8 - 2 * Math.sin(t * 2), 4] }),
  wave: (t) => ({ aL: [-10, -5], aR: [150, 150 + 28 * Math.sin(t * 7)] }),
  present: (t) => ({ aL: [-35, -160 + 6 * Math.sin(t * 3)], aR: [35, 160 - 6 * Math.sin(t * 3)] }),
  point: (t, ang) => ({ aL: [-8, -4], aR: [ang, ang + 6 * Math.sin(t * 3)] }),
};
// ---- big pale background blocks, one per page (they drift a little so the page is never frozen)
const DECO = [                                                   // all stay above y = 1330 so the subtitle card never sits on a colour block
  (g, lt) => disc(g, 1080, 0 + 8 * Math.sin(lt * 0.7), 520, PALEY),
  (g, lt) => disc(g, 0, 0 + 8 * Math.sin(lt * 0.7), 470, PALEB),
  (g, lt) => disc(g, 1080, 900 + 8 * Math.sin(lt * 0.7), 330, PALEB),
  (g, lt) => disc(g, 0, 1000 + 8 * Math.sin(lt * 0.7), 300, PALEY),
  (g, lt) => disc(g, 1080, 0 + 8 * Math.sin(lt * 0.7), 480, PALEB),
  (g, lt) => disc(g, 0, 0 + 8 * Math.sin(lt * 0.7), 500, PALEY),
];
function pageBase(g, sc, k, n, lt) {                            // background + block + top rail + footer (the part of a page that is always there)
  g.fillStyle = BG; g.fillRect(0, 0, PW, PH); DECO[k % DECO.length](g, lt);
  txt(g, String(k + 1).padStart(2, '0'), 80, 118, 54, RED, { w: 900, align: 'left' });
  txt(g, sc.kicker || '', 178, 114, 34, MID, { w: 800, align: 'left', ls: 3, maxW: 480 });
  for (let i = 0; i < n; i++) { g.fillStyle = i < k ? INK : i === k ? RED : LIGHT; rr(g, 1000 - (n - i) * 54 + 10, 96, 44, 12, 6); g.fill(); }
  g.fillStyle = RED; g.fillRect(0, 1872, 260, 48); g.fillStyle = BLUE; g.fillRect(260, 1872, 380, 48); g.fillStyle = PALEY; g.fillRect(640, 1872, 220, 48); g.fillStyle = INK; g.fillRect(860, 1872, 220, 48);
  if (sc.note) { g.fillStyle = RED; g.fillRect(80, 1796, 18, 18); txt(g, sc.note, 116, 1814, 32, MID, { w: 700, align: 'left', maxW: 880 }); }
}

// ---- timeline: items start one after another, or on a spoken word ({word: Y.name}) or at a time ({at}); everything ends before the page change
function plan(items, i, dur) {
  let cur = 0.15; const out = [], last = i === A.dsCanh.length - 1;
  for (const it of items) {
    const wt = it.word ? A.wordTime(it.word, i) : null; let at = wt !== null ? Math.max(0, wt - 0.12 + (it.lag || 0)) : (it.at !== undefined ? it.at : cur);
    if (it.at >= 99) at = Math.max(cur, ...out.map(o => o.at + o.d * 0.8));   // at: 99 = after everything written above it
    if (it.seq) at = Math.max(at, cur);
    const d = it.d || (it.k === 'head' ? 0.35 + 0.35 * it.lines.filter(Boolean).length : 0.55);
    out.push(Object.assign({}, it, { at, d })); cur = at + d * 0.7;
  }
  const end = Math.max(...out.map(o => o.at + o.d)), lim = dur - (last ? 0.9 : TR / 2 + 0.15);
  if (end > lim) { const f = lim / end; out.forEach(o => { o.at *= f; o.d *= f; }); }
  return out;
}
const DRAW = { head, fn: (g, it, p, lt) => it.f(g, p, lt) };

// ============================================================ SHOTS (edit these for a new topic)
// each returns a list of items {k:'head'|'fn', ...}; every word on the picture comes from the scene's "labels" (L), sync words from "sync" (Y)
const HEAD = (L, i0 = 0) => ({ k: 'head', lines: [L[i0], L[i0 + 1]], size: 88, y: 292, at: -0.1, d: 0.9 });
const SHOTS = {
  // 1. hook: big clock fills with red while 60 ticks appear; a 60 tile, then a faded "100?" tile on the word "hundred".
  //    labels: [title 1, title 2, "60", "100", "?"]   sync: hundred
  hook(L, Y) {
    return [
      HEAD(L),
      { k: 'fn', at: -0.1, d: 5.0, f: (g, p, lt) => { const m = A.clamp(lt / 4.6) * 60; clock(g, 540, 800, 270, { ticks: 60, tickShown: Math.ceil(60 * A.clamp(p * 5)), wedge: [0, m], minute: m }); } },
      { k: 'fn', at: 0.9, d: 0.5, f: (g, p) => tile(g, 80, 1130, 420, 150, RED, L[2] || '60', 104, WHITE, p) },
      { k: 'fn', word: Y.hundred, d: 0.6, f: (g, p) => { tile(g, 580, 1130, 420, 150, PALEB, L[3] || '100', 104, BLUE, p); if (p > 0.3) { disc(g, 1000, 1135, 46 * pop((p - 0.3) / 0.7), RED); txt(g, L[4] || '?', 1000, 1157, 64 * pop((p - 0.3) / 0.7), WHITE, { w: 900 }); } } },
    ];
  },
  // 2. flat map of Mesopotamia (two rivers, a pin), a stick person, tiles "BASE 60" and "WE USE 10".
  //    labels: [title 1, title 2, "MESOPOTAMIA", "TIGRIS", "EUPHRATES", "4,000+ YEARS AGO", "BASE 60", "WE USE 10"]   sync: map, sixties
  mesopotamia(L, Y) {
    const tig = [[300, 450], [380, 560], [470, 640], [545, 735], [610, 830], [690, 915], [705, 965]], eup = [[140, 470], [230, 600], [330, 700], [440, 790], [560, 880], [650, 965]];
    const pin = [392, 650];
    return [
      HEAD(L),
      { k: 'fn', at: 0.25, d: 0.8, f: (g, p) => {
        g.save(); g.globalAlpha *= A.clamp(p * 4); rr(g, 80, 450, 920, 560, 36); g.clip(); g.fillStyle = PALEB; g.fillRect(80, 450, 920, 560);
        g.beginPath(); [[80, 450], [1000, 450], [1000, 640], [930, 660], [880, 735], [905, 810], [835, 885], [745, 905], [705, 965], [655, 1010], [80, 1010]].forEach(([x, y], j) => j ? g.lineTo(x, y) : g.moveTo(x, y));
        g.closePath(); g.fillStyle = PALEY; g.fill(); g.restore(); } },
      { k: 'fn', d: 1.0, f: (g, p) => { strokePath(g, tig, BLUE, 17, p); strokePath(g, eup, BLUE, 17, A.clamp(p * 1.1 - 0.05)); } },
      { k: 'fn', d: 0.5, f: (g, p) => { rise(g, p, () => { txt(g, L[3] || 'TIGRIS', 650, 805, 34, BLUE, { w: 800, align: 'left', maxW: 260 }); txt(g, L[4] || 'EUPHRATES', 120, 850, 34, BLUE, { w: 800, align: 'left', maxW: 230 }); }); } },
      { k: 'fn', word: Y.map, d: 0.8, f: (g, p) => {
        const s = pop(p); strokePath(g, [[610, 555], [pin[0] + 20, pin[1] - 40]], INK, 5, p, [4, 14]);
        g.save(); g.translate(pin[0], pin[1]); g.scale(s, s); g.beginPath(); g.moveTo(0, 0); g.bezierCurveTo(-46, -50, -40, -96, 0, -96); g.bezierCurveTo(40, -96, 46, -50, 0, 0); g.fillStyle = RED; g.fill(); disc(g, 0, -62, 15, WHITE); g.restore();
        g.save(); g.globalAlpha *= A.clamp(p * 4); rr(g, 600, 500, 370, 80, 40); g.fillStyle = INK; g.fill(); txt(g, L[2] || 'MESOPOTAMIA', 785, 556, 42, WHITE, { w: 900, maxW: 330 }); g.restore(); } },
      { k: 'fn', d: 0.5, f: (g, p) => { g.save(); g.globalAlpha *= A.clamp(p * 4); rr(g, 110, 928, 400, 58, 29); g.fillStyle = RED; g.fill(); txt(g, L[5] || '4,000+ YEARS AGO', 310, 969, 34, WHITE, { w: 900, maxW: 370 }); g.restore(); } },
      { k: 'fn', word: Y.sixties, d: 0.7, f: (g, p, lt) => {
        g.save(); g.globalAlpha *= A.clamp(p * 4); fig(g, 200, 1290, 240, POSE.present(lt), lt); g.restore();
        tile(g, 350, 1100, 400, 140, BLUE, L[6] || 'BASE 60', 62, WHITE, p); tile(g, 780, 1100, 220, 140, LIGHT, L[7] || 'WE USE 10', 40, MID, A.clamp(p * 1.4 - 0.2)); } },
    ];
  },
  // 3. twelve chips (the even splits of 60) pop in on the spoken numbers, then bars: 60 -> 12 ways, 10 -> 4 ways.
  //    labels: [title 1, title 2, "60", "10", "12 ways", "4 ways"]   sync: sixty, two, three, four, five, six, ten, twelve, fifteen, twenty, thirty
  many_ways(L, Y) {
    const nums = [1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30, 60], keys = [Y.sixty, Y.two, Y.three, Y.four, Y.five, Y.six, Y.ten, Y.twelve, Y.fifteen, Y.twenty, Y.thirty, Y.sixty];
    const chips = nums.map((v, j) => ({ k: 'fn', word: keys[j], lag: j >= 6 && j < 11 ? 0.5 : 0, d: 0.45, seq: j > 0 && j < 11, f: (g, p) => {
      const c = j % 4, r = Math.floor(j / 4); tile(g, 81 + c * 236, 460 + r * 172, 210, 150, v === 60 ? RED : v === 1 ? INK : BLUE, String(v), 88, WHITE, p); } }));
    return [HEAD(L), ...chips,
      { k: 'fn', at: 99, d: 0.8, f: (g, p) => {                      // "at: 99" is squeezed by plan() to the end of the page: bars come after the last number
        const e = A.ease.out(A.clamp(p)); rise(g, p, () => { txt(g, L[2] || '60', 130, 1102, 66, INK, { w: 900 }); txt(g, L[3] || '10', 130, 1222, 66, INK, { w: 900 }); });
        g.fillStyle = RED; rr(g, 200, 1040, 696 * e, 84, 18); g.fill(); g.fillStyle = MID; rr(g, 200, 1160, 232 * e, 84, 18); g.fill();
        if (e > 0.6) { txt(g, L[4] || '12 ways', 230, 1100, 46, WHITE, { w: 900, align: 'left', maxW: 300 }); txt(g, L[5] || '4 ways', 450, 1220, 46, INK, { w: 900, align: 'left', maxW: 300 }); } } },
    ];
  },
  // 4. three clocks fill with a red wedge: half (30), third (20), quarter (15); sums under each; a stick person points.
  //    labels: [title 1, title 2, "1/2", "30 min", "60 ÷ 2 = 30", "1/3", "20 min", "60 ÷ 3 = 20", "1/4", "15 min", "60 ÷ 4 = 15"]   sync: half, third, quarter
  fractions(L, Y) {
    const col = (cx, m, key, j) => ({ k: 'fn', word: key, d: 1.0, f: (g, p, lt) => {
      const e = A.ease.inOut(A.clamp(p)), mm = m * e, s = 0.8 + 0.2 * pop(p * 2);
      g.save(); g.globalAlpha *= A.clamp(p * 5); g.translate(cx, 770); g.scale(s, s); g.translate(-cx, -770); clock(g, cx, 770, 150, { ticks: 12, wedge: [0, mm], minute: mm }); g.restore();
      rise(g, A.clamp((p - 0.3) / 0.7), () => { txt(g, L[2 + 3 * j] || '', cx, 1030, 100, INK, { w: 900, maxW: 300 }); txt(g, L[3 + 3 * j] || '', cx, 1100, 50, RED, { w: 900, maxW: 300 }); txt(g, L[4 + 3 * j] || '', cx, 1166, 38, MID, { w: 800, maxW: 300 }); }); } });
    return [HEAD(L), col(200, 30, Y.half, 0), col(540, 20, Y.third, 1), col(880, 15, Y.quarter, 2),
      { k: 'fn', at: 99, d: 0.6, f: (g, p, lt) => { g.save(); g.globalAlpha *= A.clamp(p * 4); fig(g, 960, 1300, 150, POSE.point(lt, 140), lt); g.restore(); } }];
  },
  // 5. three steps down the page joined by arrows: clay tablet (Babylon) -> circle cut in 6 x 60 (astronomers) -> clock (clocks).
  //    labels: [title 1, title 2, "BABYLON", "counted in base 60", "ASTRONOMERS", "circle = 6 × 60 = 360°", "CLOCKS", "show the minutes", "360°"]   sync: astronomers, clocks
  history(L, Y) {
    const rows = [540, 830, 1120], cx = 190;
    const row = (j, word, icon) => ({ k: 'fn', word, d: 0.7, f: (g, p, lt) => {
      const y = rows[j], s = pop(p); g.save(); g.translate(cx, y); g.scale(s, s); g.translate(-cx, -y); g.globalAlpha *= A.clamp(p * 5); icon(g, cx, y, lt); g.restore();
      rise(g, A.clamp((p - 0.2) / 0.8), () => { txt(g, L[2 + 2 * j] || '', 330, y - 4, 58, INK, { w: 900, align: 'left', maxW: 690 }); txt(g, L[3 + 2 * j] || '', 330, y + 52, 38, MID, { w: 700, align: 'left', maxW: 690 }); }); } });
    const tablet = (g, x, y) => { rr(g, x - 92, y - 74, 184, 148, 22); g.fillStyle = PALEY; g.fill(); g.fillStyle = RED;
      for (let q = 0; q < 6; q++) { const px = x - 62 + (q % 3) * 50, py = y - 36 + Math.floor(q / 3) * 56; g.beginPath(); g.moveTo(px, py - 16); g.lineTo(px + 30, py); g.lineTo(px, py + 16); g.closePath(); g.fill(); } };
    const circle = (g, x, y) => { for (let q = 0; q < 6; q++) { g.beginPath(); g.moveTo(x, y); g.arc(x, y, 96, -Math.PI / 2 + q * Math.PI / 3, -Math.PI / 2 + (q + 1) * Math.PI / 3); g.closePath(); g.fillStyle = q % 2 ? BLUE2 : BLUE; g.fill(); } disc(g, x, y, 52, WHITE); txt(g, L[8] || '360°', x, y + 12, 34, INK, { w: 900, maxW: 84 }); };
    const clk = (g, x, y, lt) => clock(g, x, y, 96, { ticks: 12, minute: (lt * 10) % 60 });
    return [HEAD(L), row(0, null, tablet), row(1, Y.astronomers, circle), row(2, Y.clocks, clk),
      { k: 'fn', word: Y.astronomers, d: 0.6, f: (g, p) => { strokePath(g, [[cx, 646], [cx, 692]], INK, 9, A.clamp(p * 1.4)); if (p > 0.7) arrowHead(g, cx, 716, Math.PI / 2, 26, INK); } },
      { k: 'fn', word: Y.clocks, d: 0.6, f: (g, p) => { strokePath(g, [[cx, 936], [cx, 982]], INK, 9, A.clamp(p * 1.4)); if (p > 0.7) arrowHead(g, cx, 1006, Math.PI / 2, 26, INK); } }];
  },
  // 6. answer: a big clock, a red check, a waving stick person, a blue banner.   labels: [title 1, title 2, "1 HOUR = 60 MIN", "an old habit, still useful"]   sync: sixty, share
  close(L, Y) {
    return [HEAD(L),
      { k: 'fn', at: 0.2, d: 1.2, f: (g, p, lt) => { const m = A.ease.inOut(A.clamp(p)) * 60; clock(g, 340, 760, 230, { ticks: 60, wedge: [0, m], minute: m }); } },
      { k: 'fn', word: Y.sixty, d: 0.6, f: (g, p) => { const s = pop(p); g.save(); g.translate(580, 560); g.scale(s, s); disc(g, 0, 0, 70, RED); g.strokeStyle = WHITE; g.lineWidth = 18; g.lineCap = 'round'; g.lineJoin = 'round'; g.beginPath(); g.moveTo(-30, 2); g.lineTo(-8, 26); g.lineTo(34, -24); g.stroke(); g.restore(); } },
      { k: 'fn', at: 1.0, d: 0.8, f: (g, p, lt) => { g.save(); g.globalAlpha *= A.clamp(p * 4); fig(g, 830, 1010, 420, POSE.wave(lt), lt); g.restore(); } },
      { k: 'fn', at: 2.4, d: 0.6, f: (g, p) => { tile(g, 80, 1070, 920, 110, BLUE, L[2] || '1 HOUR = 60 MIN', 66, WHITE, p); rise(g, A.clamp((p - 0.3) / 0.7), () => txt(g, L[3] || '', 540, 1250, 44, INK, { w: 800, maxW: 900 })); } },
    ];
  },
};
const ORDER = ['hook', 'mesopotamia', 'many_ways', 'fractions', 'history', 'close'];
const BOXES = {                                                 // main subjects (page px), for the checker: not cut by the edge, not under a subtitle
  hook: [[270, 530, 810, 1070]], mesopotamia: [[80, 450, 1000, 1010]], many_ways: [[80, 460, 1000, 960]],
  fractions: [[50, 620, 1030, 920]], history: [[90, 460, 1000, 1220]], close: [[100, 520, 600, 990]],
};

// ============================================================ build once
export async function khoiTao(api) {
  A = api;
  PAGES = api.dsCanh.map((sc, i) => {
    const name = sc.shot || ORDER[i % ORDER.length], f = SHOTS[name];
    if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
    return plan(f(sc.labels || [], sc.sync || {}), i, sc.dur);
  });
}

// ============================================================ every frame
function drawPage(g, k, lt) {                                    // one whole page at local time lt (a finished page stays drawn)
  const sc = A.dsCanh[k], n = A.dsCanh.length; pageBase(g, sc, k, n, lt);
  for (const it of PAGES[k]) { const p = (lt - it.at) / it.d; if (p > 0) DRAW[it.k](g, it, p, lt); }
}
export function ve(t, api) {
  A = api; const g = api.ctx, S = api.dsCanh, n = S.length, sx = api.H / PH, ox = (api.W - PW * sx) / 2;
  g.fillStyle = DESK; g.fillRect(0, 0, api.W, api.H); g.save(); g.translate(ox, 0); g.scale(sx, sx);
  let j = -1; for (let q = 0; q < n - 1; q++) if (Math.abs(t - S[q].t1) < TR / 2) { j = q; break; }
  const slow = (k, lt) => 1 + 0.03 * A.ease.inOut(A.clamp(lt / S[k].dur));      // slow push-in inside a page, so no frame is ever frozen
  if (j < 0) {
    const k = api.canh, z = slow(k, api.tCanh); g.translate(PW / 2, PH / 2); g.scale(z, z); g.translate(-PW / 2, -PH / 2); drawPage(g, k, api.tCanh);
  } else {                                                       // page change: zoom out, glide to the next page on the desk, zoom in
    const u = (t - (S[j].t1 - TR / 2)) / TR, e = A.ease.inOutCubic(u), D = S[j + 1].move === 'rise' ? [0, PH + GAP] : [PW + GAP, 0];
    const z = (1.03 + (1 - 1.03) * e) * (1 - 0.38 * Math.sin(Math.PI * e)), rad = 70 * A.clamp((1 - z) * 8);
    g.translate(PW / 2, PH / 2); g.scale(z, z); g.translate(-PW / 2 - D[0] * e, -PH / 2 - D[1] * e);
    [[j, 0, 0], [j + 1, D[0], D[1]]].forEach(([k, dx, dy]) => {
      g.save(); g.translate(dx, dy); rr(g, 0, 0, PW, PH, rad); g.clip(); drawPage(g, k, t - S[k].t0); g.restore();
    });
  }
  g.restore();
}
export function hop(t, api) {                                    // boxes of the main subject in screen px (for qa.py)
  const sc = api.sc, b = BOXES[sc.shot] || [], s = api.H / PH, ox = (api.W - PW * s) / 2;
  return b.map(([x0, y0, x1, y1]) => [ox + x0 * s, y0 * s, ox + x1 * s, y1 * s]);
}
