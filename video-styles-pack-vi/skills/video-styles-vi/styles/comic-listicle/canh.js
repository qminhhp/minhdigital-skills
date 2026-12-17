// comic-listicle: a numbered list told as a roughly drawn comic, like it was made in a very simple paint program.
// Shaky hand-drawn outlines (redrawn 10 times a second), flat colour fills that spill past the lines, numbered badges (#1 #2 #3),
// loud banners, speech bubbles, caption boxes, "POP!" bursts, simple happy faces, comic page slides between items.
// Sample topic: "3 everyday things invented by happy accident" (5 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (shape, line, thick, burst, banner, bubble, caption, panel, guy, page slide).
//   - Each list item is one shot built by item(): badge + title banner + two stacked panels (A = the setup, B = the payoff).
//     For a new list, copy a panelXxx() pair, swap the props and the people. Icons (microwave, note, chip) are small functions.
//   - Every word in the picture comes from the scene's "labels" (items: [badge, title, caption A, caption B, bubble A, bubble B, burst word]);
//     "sync" holds spoken words that trigger the pop-ins, so a translation only edits JSON.
//   - The picture must be a function of t only: no random calls, no clock, no timers. Use hs(n) (hash noise) or api.rng(seed).

export const options = { subtitleStyle: 'label', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
const INK = '#14110f', PAPER = '#f6f2e4', OFFW = '#f3efe3', RED = '#e8312a', YEL = '#ffe21f', BLUE = '#2d6cdf', GREEN = '#2dbb4e', ORG = '#ff8f1f', PINK = '#ff7fb0',
  CYAN = '#4fd0ee', SKIN = '#ffd3a0', BROWN = '#7a4a21', GRAY = '#b9c1cc';
const TAU = Math.PI * 2, PW = 1080, PH = 1920;
let A, g, FR = 0;
const hs = (n) => { const s = Math.sin(n * 12.9898 + 78.233) * 43758.5453; return s - Math.floor(s); };

// ---- rough drawing primitives: every point carries a fixed hand error + a small re-draw wobble that changes 10 times a second
const circ = (cx, cy, r, n = 18) => Array.from({ length: n }, (_, i) => [cx + Math.cos(i / n * TAU) * r, cy + Math.sin(i / n * TAU) * r]);
const ell = (cx, cy, rx, ry, n = 18) => Array.from({ length: n }, (_, i) => [cx + Math.cos(i / n * TAU) * rx, cy + Math.sin(i / n * TAU) * ry]);
const rect = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
function sub(pts, closed = true, step = 70) {                       // cut long edges into pieces so they can shake
  const out = [], n = pts.length;
  for (let i = 0; i < (closed ? n : n - 1); i++) {
    const a = pts[i], b = pts[(i + 1) % n], k = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / step));
    for (let j = 0; j < k; j++) out.push([a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k]);
  }
  if (!closed) out.push(pts[n - 1]); return out;
}
const jp = (pts, seed, amt = 1) => pts.map(([x, y], i) => [x + ((hs(seed + i * 1.7) - 0.5) * 4.2 + (hs(seed + i * 5.1 + FR * 3.3) - 0.5) * 2.6) * amt, y + ((hs(seed + i * 2.9 + 40) - 0.5) * 4.2 + (hs(seed + i * 7.3 + FR * 2.1 + 9) - 0.5) * 2.6) * amt]);
function trace(P, closed) { g.beginPath(); P.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); if (closed) g.closePath(); }
// closed shape: flat fill drawn slightly OFF the outline (it spills over one side), then the shaky outline on top
function shape(pts, fill, seed, o = {}) {
  const P = jp(sub(pts, true, o.step || 70), seed, o.amt || 1);
  if (fill) { const sp = o.spill === undefined ? 8 : o.spill; g.save(); g.translate((hs(seed * 1.3) - 0.5) * 2 * sp, (hs(seed * 2.1) - 0.5) * 2 * sp); trace(P, true); g.fillStyle = fill; g.fill(); g.restore(); }
  if (o.line !== false) { trace(P, true); g.lineWidth = o.w || 8; g.strokeStyle = o.col || INK; g.lineJoin = 'round'; g.lineCap = 'round'; g.stroke(); }
}
function line(pts, seed, w = 8, col = INK, amt = 1) { const P = jp(sub(pts, false, 60), seed, amt); trace(P, false); g.lineWidth = w; g.strokeStyle = col; g.lineJoin = 'round'; g.lineCap = 'round'; g.stroke(); }
function thick(a, b, seed, w, col) { line([a, b], seed, w + 9, INK, 0.7); line([a, b], seed + 3, w, col, 0.7); }       // outlined limb (ink edge, flat colour inside)
function txt(str, x, y, size, fill, o = {}) {
  g.save(); g.translate(x, y); g.rotate((o.rot || 0) * Math.PI / 180); g.font = (o.font || '900') + ' ' + size + 'px ' + (o.hand ? A.fontHand : A.font);
  g.textAlign = o.align || 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  if (o.stroke !== 0) { g.lineWidth = o.stroke || Math.max(8, size * 0.14); g.strokeStyle = o.strokeCol || INK; g.strokeText(str, 0, 0); }
  g.fillStyle = fill; g.fillText(str, 0, 0); g.restore();
}
function fit(str, size, maxW, font = '900', hand = false) { g.font = font + ' ' + size + 'px ' + (hand ? A.fontHand : A.font); const w = g.measureText(str).width; return w > maxW ? Math.max(34, Math.floor(size * maxW / w)) : size; }
function burst(cx, cy, r, n, seed, fill, w = 8) { const P = []; for (let i = 0; i < n * 2; i++) { const a = i * Math.PI / n, k = i % 2 ? 0.68 : 1 + 0.1 * (hs(seed + i) - 0.5); P.push([cx + Math.cos(a) * r * k, cy + Math.sin(a) * r * k]); } shape(P, fill, seed, { w, step: 999 }); }
// loud banner (a skewed block) with fitted lettering
function banner(str, x, y, w, h, fill, color, seed, rot = 0, size = 70) {
  g.save(); g.translate(x + w / 2, y + h / 2); g.rotate(rot * Math.PI / 180); g.translate(-w / 2, -h / 2);
  shape([[24, 0], [w, 4], [w - 24, h], [0, h - 4]], fill, seed, { w: 10, spill: 9 });
  txt(str, w / 2, h / 2 + 3, fit(str, size, w - 90), color, { stroke: 12 }); g.restore();
}
// caption box (yellow narration rectangle, top-left of a panel)
function caption(str, x, y, seed) { g.font = '800 34px ' + A.font; const w = g.measureText(str).width + 30; shape(rect(x, y, w, 50), YEL, seed, { w: 6, spill: 4 }); txt(str, x + w / 2, y + 27, 34, INK, { stroke: 0, font: '800' }); }
// speech bubble with a tail pointing at (tx, ty); text in the hand font, wrapped to maxW
function bubble(str, cx, cy, tx, ty, pop, seed, maxW = 230, size = 44, lim = 920) {
  if (!str || pop <= 0) return; const sc = 0.4 + 0.6 * A.ease.outBack(pop); g.font = '400 ' + size + 'px ' + A.fontHand;
  const words = str.split(' '), lines = []; let cur = '';
  for (const w of words) { const t2 = cur ? cur + ' ' + w : w; if (g.measureText(t2).width > maxW && cur) { lines.push(cur); cur = w; } else cur = t2; } lines.push(cur);
  const tw = Math.max(...lines.map(l => g.measureText(l).width)), bw = tw + 64, bh = lines.length * size * 1.08 + 48; cx = Math.min(cx, lim - bw / 2 - 6);
  g.save(); g.translate(cx, cy); g.scale(sc, sc); g.translate(-cx, -cy);
  const dx = tx - cx, dy = ty - cy, L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L, ex = cx + ux * Math.min(bw / 2 - 20, 90) * 0.9, ey = cy + uy * (bh / 2 - 6);
  shape([[ex - 26 * -uy * 0 - 24, ey - 6], [tx, ty], [ex + 24, ey - 6]], PAPER, seed + 5, { w: 7, spill: 3, step: 999 });
  shape(ell(cx, cy, bw / 2 * 1.04, bh / 2 * 1.1, 22), PAPER, seed, { w: 7, spill: 3, step: 999 });
  g.save(); shape([[ex - 22, ey - 10], [ex + 22, ey - 10], [ex + 22, ey + 4], [ex - 22, ey + 4]], PAPER, seed + 9, { w: 0, line: false, spill: 0 }); g.restore();
  lines.forEach((l, i) => txt(l, cx, cy + (i - (lines.length - 1) / 2) * size * 1.08 + 3, size, INK, { hand: true, stroke: 0, font: '400' })); g.restore();
}
// panel: wobbly frame, flat fill that spills out, content clipped inside (draw in panel coordinates 0..w, 0..h)
function panel(x, y, w, h, fill, seed, rot, pop, content, noFade) {
  if (pop <= 0) return; const sc = 0.88 + 0.12 * A.ease.outBack(pop);
  g.save(); g.globalAlpha = noFade ? 1 : Math.min(1, pop * 3);                      // fade in over the first third of the pop: the frame never appears at full strength in one frame
  g.translate(x + w / 2, y + h / 2); g.rotate(rot * Math.PI / 180); g.scale(sc, sc); g.translate(-w / 2, -h / 2);
  g.fillStyle = 'rgba(0,0,0,0.22)'; g.fillRect(12, 14, w, h);
  shape(rect(0, 0, w, h), fill, seed, { w: 12, spill: 11, step: 90 });
  g.save(); g.beginPath(); g.rect(6, 6, w - 12, h - 12); g.clip(); content(); g.restore();
  line(sub(rect(0, 0, w, h), true, 90).concat([[0, 0]]), seed + 77, 12); g.restore();
}
function dots(c1, c2) {                                              // flat colour page with a big halftone-dot fade
  g.fillStyle = c1; g.fillRect(0, 0, PW, PH); g.fillStyle = c2;
  for (let y = 20; y < PH; y += 56) for (let x = (Math.floor(y / 56) % 2) * 28; x < PW + 30; x += 56) { const r = 3 + 11 * (1 - y / PH); g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); }
}
const T0 = (api, w, d) => { const v = w ? api.wordTime(w) : null; return v === null || v === undefined ? d : v; };

// ============================================================ WORLD: people and props (edit / re-skin for a new list)
// A person: o = {x, y (feet), s, t, ph, flip, shirt, pants, hair, skin, mood: happy|wow|grin|grumpy, armL/armR ([dx,dy] from the shoulder, null = hang+sway), hat: 'chef', glasses}
function guy(o) {
  const t = o.t, s = o.s || 1, sd = o.seed || 1, sw = Math.sin((t + (o.ph || 0)) * 4.5), skin = o.skin || SKIN;
  g.save(); g.translate(o.x, o.y); g.scale((o.flip ? -1 : 1) * s, s);
  for (const sg of [-1, 1]) { thick([sg * 24, -96], [sg * 28, -10], sd + sg, 15, o.pants || '#3b4a6b'); shape(ell(sg * 36, -6, 28, 12, 10), '#2b2b2b', sd + 10 + sg, { w: 6, spill: 2 }); }
  shape([[-52, -202], [52, -202], [62, -90], [-62, -90]], o.shirt || ORG, sd + 20, { w: 8, spill: 7 });
  if (o.shirt === OFFW) { line([[0, -200], [0, -92]], sd + 21, 5); for (const k of [0, 1, 2]) shape(circ(0, -170 + k * 30, 4, 6), INK, sd + 22 + k, { w: 2, spill: 0 }); }
  [[-1, o.armL], [1, o.armR]].forEach(([sg, tg], i) => {
    const sh = [sg * 52, -190], h = tg ? [sh[0] + tg[0] + (o.wave === (i ? 'R' : 'L') ? 20 * Math.sin(t * 9) : 0), sh[1] + tg[1]] : [sh[0] + sg * (22 + 6 * sw * sg), sh[1] + 84 + 6 * sw];
    thick(sh, h, sd + 30 + i, 15, o.shirt || ORG); shape(circ(h[0], h[1], 16, 10), skin, sd + 40 + i, { w: 6, spill: 3 });
  });
  shape(circ(0, -256, 58, 20), skin, sd + 50, { w: 8, spill: 7, step: 999 });
  if (o.hat === 'chef') { shape([[-48, -302], [48, -302], [44, -352], [-44, -352]], OFFW, sd + 60, { w: 7, spill: 4 }); for (const [x, r] of [[-38, 34], [0, 42], [38, 34]]) shape(circ(x, -372, r, 12), OFFW, sd + 62 + x, { w: 7, spill: 3 }); }
  else if (o.hair !== 'none') shape([[-60, -248], [-64, -292], [-34, -322], [8, -328], [50, -312], [64, -276], [58, -248], [42, -284], [0, -292], [-38, -284]], o.hair || BROWN, sd + 70, { w: 7, spill: 5 });
  const m = o.mood || 'happy', ey = -262;
  for (const sg of [-1, 1]) {
    if (m === 'wow') { shape(circ(sg * 21, ey, 13, 10), OFFW, sd + 80 + sg, { w: 5, spill: 1 }); shape(circ(sg * 21 + 2, ey, 5, 6), INK, sd + 82 + sg, { w: 2, spill: 0 }); }
    else if (m === 'grin' && o.closed) line([[sg * 21 - 10, ey + 3], [sg * 21, ey - 5], [sg * 21 + 10, ey + 3]], sd + 84 + sg, 6);
    else shape(circ(sg * 21, ey, 7, 8), INK, sd + 86 + sg, { w: 3, spill: 1 });
    if (m === 'grumpy') line([[sg * 21 - sg * 16, ey - 28 + sg * 6], [sg * 21 + sg * 10, ey - 16 - sg * 4]], sd + 90 + sg, 7); else line([[sg * 21 - 13, ey - 24], [sg * 21 + 13, ey - 26 - (m === 'wow' ? 6 : 0)]], sd + 92 + sg, 6);
  }
  if (o.glasses) { for (const sg of [-1, 1]) shape(circ(sg * 21, ey, 19, 12), 'rgba(255,255,255,0.35)', sd + 94 + sg, { w: 5, spill: 0 }); line([[-3, ey], [3, ey]], sd + 97, 5); }
  if (m === 'wow') shape(ell(0, -228, 13, 18 + 3 * sw, 10), '#7a1d1d', sd + 100, { w: 5, spill: 1 });
  else if (m === 'grin') shape([[-26, -238], [26, -238], [18, -216], [0, -210], [-18, -216]], OFFW, sd + 102, { w: 6, spill: 1 });
  else if (m === 'grumpy') line([[-18, -224], [0, -228], [18, -222]], sd + 104, 7);
  else line([[-24, -236], [-12, -222], [12, -222], [24, -236]], sd + 106, 7);
  g.restore();
}
function microwave(x, y, s, t, seed) {                                // small oven box with a glowing window and a dial
  g.save(); g.translate(x, y); g.scale(s, s);
  shape(rect(-100, -130, 200, 130), '#eef1f5', seed, { w: 8 }); shape(rect(-84, -112, 120, 92), '#2e3b55', seed + 1, { w: 6, spill: 3 });
  g.fillStyle = 'rgba(255,226,31,' + (0.55 + 0.25 * Math.sin(t * 9)) + ')'; g.fillRect(-72, -100, 96, 68);
  shape(circ(66, -92, 16, 10), RED, seed + 2, { w: 6, spill: 2 }); shape(circ(66, -50, 12, 10), BLUE, seed + 3, { w: 5, spill: 2 }); g.restore();
}
function note(x, y, s, rot, seed, mood) {                             // yellow sticky note with a curled corner (and optionally a face)
  g.save(); g.translate(x, y); g.rotate(rot); g.scale(s, s);
  shape(rect(-80, -80, 160, 160), '#ffe94a', seed, { w: 7, spill: 5 }); shape([[80, 40], [80, 80], [40, 80]], '#d9b92a', seed + 1, { w: 5, spill: 1, step: 999 });
  if (mood) { shape(circ(-28, -20, 7, 8), INK, seed + 2, { w: 2, spill: 0 }); shape(circ(28, -20, 7, 8), INK, seed + 3, { w: 2, spill: 0 }); line([[-28, 12], [-12, 30], [12, 30], [28, 12]], seed + 4, 7); }
  else for (const k of [0, 1, 2]) line([[-52, -40 + k * 34], [52 - k * 22, -40 + k * 34]], seed + 5 + k, 6, '#c76a1a');
  g.restore();
}
function chip(x, y, s, rot, seed) {                                   // wavy potato chip
  g.save(); g.translate(x, y); g.rotate(rot); g.scale(s, s);
  const P = Array.from({ length: 22 }, (_, i) => { const a = i / 22 * TAU, k = 1 + 0.1 * Math.sin(a * 5); return [Math.cos(a) * 62 * k, Math.sin(a) * 44 * k]; });
  shape(P, '#ffd24a', seed, { w: 7, spill: 4, step: 999 }); for (const [dx, dy] of [[-24, -8], [18, 12], [26, -16], [-6, 20]]) shape(circ(dx, dy, 5, 6), '#c77a1a', seed + dx, { w: 2, spill: 0 }); g.restore();
}
function radar(x, y, t, seed) {                                       // tower + dish + red radio waves
  g.save(); g.translate(x, y); shape(rect(-14, 0, 28, 150), '#9aa3ad', seed, { w: 7, spill: 4 });
  g.save(); g.rotate(-0.35); const P = []; for (let i = 0; i <= 10; i++) { const a = -1.15 + 2.3 * i / 10; P.push([Math.cos(a) * 80 * 0.55 + 20, Math.sin(a) * 80]); } shape(P, '#d4dbe3', seed + 1, { w: 8, spill: 4, step: 999 }); line([[20, 0], [70, -4]], seed + 2, 7); g.restore();
  for (let i = 0; i < 3; i++) { const u = ((t * 0.9 + i / 3) % 1), r = 70 + u * 130; g.save(); g.globalAlpha = 1 - u * 0.8; line(Array.from({ length: 9 }, (_, k) => { const a = -0.55 + 1.1 * k / 8; return [Math.cos(a) * r, -10 + Math.sin(a) * r]; }), seed + 10 + i, 8, RED); g.restore(); }
  g.restore();
}
function icon(kind, x, y, s, t, seed) {
  if (kind === 0) microwave(x, y + 60 * s, 1.0 * s, t, seed); else if (kind === 1) note(x, y, 1.0 * s, 0.1 * Math.sin(t * 3), seed, true); else { chip(x - 30 * s, y + 20 * s, 1.0 * s, -0.3, seed); chip(x + 40 * s, y - 20 * s, 0.9 * s, 0.4 + 0.1 * Math.sin(t * 3), seed + 3); }
}

// ============================================================ SHOTS (edit these for a new list)
// item(): one list item = number badge + title banner + two stacked panels. L = labels [badge, title, capA, capB, bubbleA, bubbleB, burst], S = sync words [A, B]
function item(tc, api, L, S, cfg) {
  dots(cfg.bg, cfg.bg2);
  const tA = Math.min(T0(api, S[0], 1.3), 2.0), tB0 = Math.min(T0(api, S[1], 5.2) - 0.6, api.dur * 0.38), tB = Math.min(T0(api, S[1], 5.2), tB0 + 2.6), sd = cfg.seed;
  const bp = api.ease.outBack(Math.min(1, tc / 0.45)); g.save(); g.translate(180, 400); g.scale(0.5 + 0.5 * bp, 0.5 + 0.5 * bp); g.rotate(-0.1 + 0.03 * Math.sin(tc * 4)); burst(0, 0, 150, 12, sd, YEL, 10); txt(L[0] || '#1', 0, 6, fit(L[0] || '#1', 128, 200), INK, { stroke: 0 }); g.restore();
  g.save(); g.translate(0, 0); banner(L[1] || 'TITLE', 330, 330, 700, 150, cfg.banner, OFFW, sd + 3, 2 * Math.sin(tc * 2) + 1.5, 74); g.restore();
  panel(70, 525, 940, 360, cfg.fillA, sd + 5, -0.7, api.clamp((tc - 0.25) / 0.4) * 1, () => { cfg.A(tc, api, L, S, tA); });
  panel(70, 915, 940, 360, cfg.fillB, sd + 9, 0.6, api.clamp((tc - tB0) / 0.4), () => { cfg.B(tc, api, L, S, tB); });
}
const SHOTS = {
  // 1. hook: big question title, three frames with "?" that wobble.  labels: [line 1, line 2, line 3, "#1", "#2", "#3"]
  hook(tc, api, L, S) {
    dots('#ffe21f', '#ffcc00');
    g.save(); g.translate(540, 520); g.rotate((-3 + 0.8 * Math.sin(tc * 2)) * Math.PI / 180);
    shape([[-480, -190], [480, -200], [496, 190], [-470, 200]], RED, 11, { w: 12, spill: 12, step: 999 });
    const l = [L[0] || '3 EVERYDAY THINGS', L[1] || 'INVENTED BY', L[2] || 'HAPPY ACCIDENT!'];
    txt(l[0], 0, -105, fit(l[0], 84, 880), OFFW, { stroke: 14 }); txt(l[1], 0, 0, fit(l[1], 112, 880), OFFW, { stroke: 16 }); txt(l[2], 0, 108, fit(l[2], 96, 880), YEL, { stroke: 16 }); g.restore();
    const t0 = T0(api, S[0], 2.2);
    [[60, CYAN, -2, '#1'], [390, PINK, 1.5, '#2'], [720, ORG, -1, '#3']].forEach(([x, col, rot, tag], i) => {
      const u = api.clamp((tc - (t0 + i * 0.45)) / 0.4); panel(x, 860, 300, 400, col, 20 + i, rot, 0.2 + u * 0.8 + 0.0, () => {
        const by = -Math.abs(Math.sin(tc * 3 + i * 1.3)) * 14; txt('?', 150, 220 + by, 280, OFFW, { stroke: 26 }); }, true);   // true = no fade: these cards are on screen from the first frame
      if (u > 0) { g.save(); g.translate(x + 38, 878); g.scale(0.5 + 0.5 * api.ease.outBack(u), 0.5 + 0.5 * api.ease.outBack(u)); burst(0, 0, 66, 10, 30 + i, YEL, 7); txt(L[3 + i] || tag, 0, 3, 54, INK, { stroke: 0 }); g.restore(); }
    });
    const o = api.ease.outBack((tc - 0.5) / 0.4); if (o > 0) { g.save(); g.translate(930, 760); g.rotate(0.2); g.scale(o, o); burst(0, 0, 100, 11, 41, OFFW, 8); txt(L[6] || 'OOPS!', 0, 4, fit(L[6] || 'OOPS!', 46, 128), RED, { stroke: 0 }); g.restore(); }
  },
  // 2. #1 microwave: engineer near a radar tube, candy bar melts; then popcorn.
  microwave(tc, api, L, S) {
    item(tc, api, L, S, {
      bg: '#9fe0f5', bg2: '#8bd5ee', banner: BLUE, seed: 100, fillA: '#e6f6ff', fillB: '#fff5c9',
      A(tc, api, L, S, tA) {
        g.fillStyle = '#c9b88f'; g.fillRect(0, 305, 940, 80); radar(130, 170, tc, 120);
        const wow = tc > tA - 0.3;
        guy({ x: 470, y: 315, s: 0.9, t: tc, seed: 130, shirt: OFFW, mood: wow ? 'wow' : 'happy', glasses: true, armL: [-20, 60], armR: [30, 40], hair: '#6b6b6b' });
        shape(rect(438, 160, 30, 42), BROWN, 140, { w: 5, spill: 3 }); const dr = (tc * 0.9) % 1; for (let i = 0; i < 2; i++) shape(circ(446 + i * 16, 212 + dr * 40 + i * 10, 6, 6), BROWN, 150 + i, { w: 2, spill: 0 });
        caption(L[2] || 'Radar lab, 1940s', 14, 10, 160); bubble(L[4] || 'Huh? My candy bar melted!', 780, 130, 560, 110, (tc - tA) / 0.4, 170);
      },
      B(tc, api, L, S, tB) {
        g.fillStyle = '#e4c98c'; g.fillRect(0, 305, 940, 80); microwave(200, 312, 1.4, tc, 200);
        for (let i = 0; i < 6; i++) { const u = ((tc * 0.8 + i * 0.17) % 1), x = 230 + i * 10 + u * (40 + i * 20), y = 140 - Math.sin(u * Math.PI) * (90 + i * 14) + u * 110; if (tc > tB - 0.2) { chip(x, y, 0.28, tc * 3 + i, 210 + i); } }
        const pop = api.clamp((tc - tB) / 0.3); if (pop > 0) { g.save(); g.translate(335, 66); g.rotate(-0.15); g.scale(pop * 0.78, pop * 0.78); burst(0, 0, 70, 10, 220, RED, 7); txt(L[6] || 'POP!', 0, 3, fit(L[6] || 'POP!', 54, 120), OFFW, { stroke: 10 }); g.restore(); }
        guy({ x: 520, y: 315, s: 0.9, t: tc, seed: 230, shirt: OFFW, mood: 'grin', glasses: true, armL: [-40, -80], armR: [40, -80], hair: '#6b6b6b', wave: 'R' });
        caption(L[3] || 'Next day', 14, 10, 240); bubble(L[5] || "Let's try popcorn!", 780, 130, 600, 130, (tc - tB - 0.5) / 0.4, 250);
      },
    });
  },
  // 3. #2 sticky notes: super-glue attempt fails, a weak glue becomes a bookmark.
  sticky(tc, api, L, S) {
    item(tc, api, L, S, {
      bg: '#ffc1d9', bg2: '#ffadc9', banner: '#c2358a', seed: 300, fillA: '#f1fbe3', fillB: '#fff3d1',
      A(tc, api, L, S, tA) {
        g.fillStyle = '#d9d2c2'; g.fillRect(0, 305, 940, 80);
        const sw = Math.sin(tc * 2.4) * 0.12; g.save(); g.translate(240, 90); g.rotate(0.35 + sw); g.translate(0, 0); shape(rect(-70, 0, 140, 190), OFFW, 310, { w: 7, spill: 4 }); for (const k of [0, 1, 2, 3]) line([[-46, 40 + k * 34], [46 - k * 14, 40 + k * 34]], 315 + k, 5, '#8da2c0'); g.restore();
        shape(circ(240, 90, 12, 8), '#e8e8a0', 320, { w: 4, spill: 1 });
        guy({ x: 500, y: 315, s: 0.9, t: tc, seed: 330, shirt: OFFW, mood: tc > tA - 0.3 ? 'wow' : 'happy', glasses: true, armL: [-20, 60], armR: [-60, 30], hair: '#8a8a8a' });
        shape(rect(470, 150, 30, 50), '#cfe9ff', 340, { w: 5, spill: 2 }); shape(rect(476, 134, 18, 16), '#e8312a', 341, { w: 4, spill: 1 });
        caption(L[2] || 'Making super glue...', 14, 10, 360); bubble(L[4] || 'Oops, barely sticky!', 780, 130, 590, 110, (tc - tA) / 0.4, 370);
      },
      B(tc, api, L, S, tB) {
        g.fillStyle = '#eadcb8'; g.fillRect(0, 305, 940, 80);
        shape(rect(70, 140, 270, 170), GREEN, 410, { w: 8, spill: 6 }); shape(rect(70, 140, 30, 170), '#1f8c3a', 411, { w: 6, spill: 3 }); line([[150, 185], [300, 185]], 412, 7, OFFW);
        const st = api.ease.outBack((tc - tB) / 0.4); g.save(); g.translate(240, 210); g.scale(Math.max(0.01, st), Math.max(0.01, st)); note(0, 0, 0.8, -0.12, 420, false); g.restore();
        const pop = api.clamp((tc - tB - 0.3) / 0.3); if (pop > 0) { g.save(); g.translate(335, 80); g.rotate(0.15); g.scale(pop * 0.75, pop * 0.75); burst(0, 0, 76, 10, 430, RED, 7); txt(L[6] || 'STUCK!', 0, 3, fit(L[6] || 'STUCK!', 46, 130), OFFW, { stroke: 9 }); g.restore(); }
        guy({ x: 520, y: 315, s: 0.9, t: tc, seed: 440, shirt: GREEN, mood: 'grin', armL: [-30, 70], armR: [40, -90], hair: '#c89030', wave: 'R' });
        note(640, 52 + 6 * Math.sin(tc * 3), 0.3, 0.2, 450, false);
        caption(L[3] || 'Years later', 14, 10, 460); bubble(L[5] || 'Perfect for bookmarks!', 790, 150, 620, 150, (tc - tB - 0.6) / 0.4, 470);
      },
    });
  },
  // 4. #3 potato chips: fries sent back, the chef slices thin, everyone loves chips.
  chips(tc, api, L, S) {
    item(tc, api, L, S, {
      bg: '#ffcd6b', bg2: '#ffbd45', banner: '#d8501f', seed: 500, fillA: '#fff0d2', fillB: '#e8f7d8',
      A(tc, api, L, S, tA) {
        g.fillStyle = '#d8c39a'; g.fillRect(0, 305, 940, 80); shape(rect(250, 230, 290, 24), BROWN, 510, { w: 7, spill: 4 }); shape(rect(268, 254, 20, 54), BROWN, 511, { w: 5, spill: 2 }); shape(rect(500, 254, 20, 54), BROWN, 512, { w: 5, spill: 2 });
        shape(ell(395, 226, 90, 18, 14), OFFW, 513, { w: 6, spill: 2 }); for (let i = 0; i < 7; i++) shape(rect(335 + i * 17, 158 + (i % 3) * 8, 16, 66), '#ffd24a', 520 + i, { w: 5, spill: 2 });
        guy({ x: 150, y: 315, s: 0.64, t: tc, seed: 530, shirt: OFFW, hat: 'chef', mood: 'wow', armL: [-20, 60], armR: [30, 30], hair: 'none' });
        guy({ x: 590, y: 315, s: 0.9, t: tc, seed: 540, shirt: BLUE, mood: 'grumpy', flip: true, armL: [-30, 20], armR: [-50, 10], hair: '#2e2e2e', ph: 1 });
        caption(L[2] || 'Restaurant, 1800s', 14, 10, 550); bubble(L[4] || 'Too thick! Again!', 800, 130, 670, 110, (tc - tA) / 0.4, 560, 200, 44, 932);
      },
      B(tc, api, L, S, tB) {
        g.fillStyle = '#cfe3b4'; g.fillRect(0, 305, 940, 80); shape(rect(250, 230, 290, 24), BROWN, 610, { w: 7, spill: 4 }); shape(rect(268, 254, 20, 54), BROWN, 611, { w: 5, spill: 2 }); shape(rect(500, 254, 20, 54), BROWN, 612, { w: 5, spill: 2 });
        shape(ell(395, 226, 90, 18, 14), OFFW, 613, { w: 6, spill: 2 }); for (let i = 0; i < 4; i++) chip(345 + i * 30, 198 - (i % 2) * 12, 0.34, 0.3 * i, 620 + i);
        for (let i = 0; i < 4; i++) { const u = ((tc * 0.9 + i * 0.25) % 1); if (tc > tB - 0.3) chip(210 + u * 150, 120 - Math.sin(u * Math.PI) * 100, 0.3, tc * 4 + i, 640 + i); }
        guy({ x: 150, y: 315, s: 0.64, t: tc, seed: 650, shirt: OFFW, hat: 'chef', mood: 'grin', armL: [20, -80], armR: [40, -70], hair: 'none', wave: 'R' });
        guy({ x: 590, y: 315, s: 0.9, t: tc, seed: 660, shirt: BLUE, mood: 'grin', closed: true, flip: true, armL: [-60, -30], armR: [-40, -60], hair: '#2e2e2e', ph: 1 });
        const pop = api.clamp((tc - tB) / 0.3); if (pop > 0) { g.save(); g.translate(395, 105); g.rotate(-0.12); g.scale(pop * 0.7, pop * 0.7); burst(0, 0, 80, 10, 670, RED, 7); txt(L[6] || 'CRUNCH!', 0, 3, fit(L[6] || 'CRUNCH!', 40, 140), OFFW, { stroke: 9 }); g.restore(); }
        caption(L[3] || "The chef's reply", 14, 10, 680); bubble(L[5] || 'Crunchy! More please!', 800, 160, 670, 130, (tc - tB - 0.5) / 0.4, 690, 200, 44, 932);
      },
    });
  },
  // 5. recap: the three frames now show their pictures; the host cheers.   labels: [title, "#1", "#2", "#3", bubble, name 1, name 2, name 3]
  recap(tc, api, L, S) {
    dots('#a8e8a0', '#93dc8b');
    banner(L[0] || 'HAPPY ACCIDENTS!', 50, 330, 980, 160, RED, YEL, 700, -2 + 1.2 * Math.sin(tc * 2.4), 84);
    [[60, CYAN, -2], [390, PINK, 1.5], [720, ORG, -1]].forEach(([x, col, rot], i) => {
      const u = api.clamp((tc - 0.3 - i * 0.35) / 0.4); panel(x, 560, 300, 360, col, 710 + i, rot, u, () => { icon(i, 150, 150, 1.0, tc, 720 + i); txt(L[5 + i] || ['MICROWAVE', 'STICKY NOTE', 'CHIPS'][i], 150, 300, fit(L[5 + i] || ['MICROWAVE', 'STICKY NOTE', 'CHIPS'][i], 40, 270), OFFW, { stroke: 10 }); });
      if (u > 0) { g.save(); g.translate(x + 38, 578); g.scale(0.5 + 0.5 * api.ease.outBack(u), 0.5 + 0.5 * api.ease.outBack(u)); burst(0, 0, 62, 10, 30 + i, YEL, 7); txt(L[1 + i] || '#' + (i + 1), 0, 3, 52, INK, { stroke: 0 }); g.restore(); }
    });
    guy({ x: 300, y: 1262, s: 1.05, t: tc, seed: 760, shirt: YEL, mood: 'grin', armL: [-50, -40 + 12 * Math.sin(tc * 6)], armR: [60, -110], hair: BROWN, wave: 'R' });
    bubble(L[4] || 'Mistakes can be brilliant!', 790, 1060, 520, 1010, (tc - T0(api, S[0], 2.6)) / 0.4, 770, 360, 56, 1040);
  },
};
const ORDER = ['hook', 'microwave', 'sticky', 'chips', 'recap'];
const BOX = { hook: [[60, 330, 1020, 1260]], microwave: [[70, 525, 1010, 1275]], sticky: [[70, 525, 1010, 1275]], chips: [[70, 525, 1010, 1275]], recap: [[60, 330, 1020, 1280]] };

// ============================================================ build once / every frame
export function khoiTao(api) { A = api; g = api.ctx; }
function page(api, idx, tc) {                                         // draw scene idx at scene time tc (used for the page slide too)
  const sc = api.dsCanh[idx], name = sc.shot || ORDER[idx % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  A = Object.assign({}, api, { sc, canh: idx, tCanh: tc, dur: sc.dur }); f(tc, A, sc.labels || [], sc.sync || []);
}
export function ve(t, api) {
  A = api; g = api.ctx; FR = Math.floor(t * 10);
  const s = Math.min(api.W / PW, api.H / PH); g.save(); g.translate((api.W - PW * s) / 2, (api.H - PH * s) / 2); g.scale(s, s);
  const tc = api.tCanh, i = api.canh;
  if (i > 0 && tc < 0.32) {                                           // comic page slide: the old page leaves to the left, the new one comes in
    const u = api.ease.inOut(tc / 0.32), prev = api.dsCanh[i - 1];
    g.save(); g.translate(-PW * u, 0); g.beginPath(); g.rect(0, 0, PW, PH); g.clip(); page(api, i - 1, prev.dur + tc); g.restore();
    g.save(); g.translate(PW * (1 - u), 0); g.beginPath(); g.rect(0, 0, PW, PH); g.clip(); page(api, i, tc); g.restore();
    g.fillStyle = INK; g.fillRect(PW * (1 - u) - 7, 0, 14, PH);
  } else page(api, i, tc);
  A = api; g.restore();
}
export function hop(t, api) { const n = api.sc.shot || ORDER[api.canh % ORDER.length]; return BOX[n] || [[60, 330, 1020, 1260]]; }
