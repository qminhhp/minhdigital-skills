// paper-parallax: a 2.5D picture book. Flat watercolour-and-ink paintings stand in 5-8 layers (sky, far hills, mid hills, near hills,
// meadow, actors, foreground leaves) and the camera slides / pushes slowly, so near layers move more than far ones (parallax).
// Characters are paper cut-outs with simple joints (pivot hinges). Bright daylight. Canvas 2D paintings placed on planes in Three.js.
// Sample topic: "How does one tiny seed become a whole forest?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (painting toolkit `wash`, plane maker `lay`, label tag, camera helper, page-turn cut).
//   - Keep the WORLD layers (sky, sun, clouds, three hill layers, meadow, foreground leaves) or repaint them with other colours.
//   - Replace the ACTORS (kid, seed, sprout, trees, squirrel...) with your own: draw each part on a small canvas with `wash(...)`,
//     make it a plane with `lay(canvas, w, h, x, y, z, renderOrder, {px, py})` (px, py = hinge point inside the picture, 0..1),
//     then rotate / scale the plane in the shot. A joint = a part that is a child of another part's group.
//   - Each scene of kich-ban.json names a "shot"; SHOTS below poses everything for time tc (seconds inside the scene).
//     Words shown in the picture come from the scene's "labels"; things that appear on a spoken word come from "cues"
//     ({"drop": "lands"} -> cue('drop', 1.2) = the second that word is said, or 1.2 when it is not found).
//   - The picture must be a function of t only: no random calls, no clock. Use api.rng(seed) once while painting.
//   - Layers need a render order: higher = nearer. Keep it consistent with z (sky 0 ... meadow 95, actors 100+, foreground 120).

export const options = { subtitleStyle: 'ink', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
let T, A, scene, cam;
const INK = '#3a3358', CREAM = '#fff8e8';
const P = {                                                    // palette (STYLE.md "Look")
  skyTop: '#8fd0ee', skyMid: '#cdeee6', skyBot: '#fff1cf', hillFar: '#b9dcc2', hillFar2: '#a9d6a8', hillMid: '#9ed48a', hillMid2: '#8ccb7e',
  hillNear: '#7fc36c', hillNear2: '#6db860', meadow: '#8fd06c', meadow2: '#7ac45e', leaf: '#5aa95f', leaf2: '#7cc96b', leaf3: '#3f9a63',
  trunk: '#a8744c', trunkD: '#7d5236', soil: '#b88356', soil2: '#a2714a', soil3: '#8a5c3a', sun: '#ffd45c', coral: '#f2876a', pink: '#f7b6c2',
  teal: '#4fb3a9', blue: '#5b8fd9', skin: '#f6cba3', hair: '#6b432b', straw: '#f3c75a', water: '#6ec6ee', root: '#f5e4c3',
};
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
const hexRGB = h => { h = h.replace('#', ''); return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]; };
function mix(a, b, u) { const x = hexRGB(a), y = hexRGB(b); return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * u).toString(16).padStart(2, '0')).join(''); }
const lite = (c, u) => mix(c, '#ffffff', u), dark = (c, u) => mix(c, '#2b2140', u);

// ---- path builders (each returns a function g => builds the path on context g)
function smooth(pts, closed) {
  return g => {
    const n = pts.length, m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; g.beginPath();
    if (closed) { const s = m(pts[n - 1], pts[0]); g.moveTo(s[0], s[1]); for (let i = 0; i < n; i++) { const e = m(pts[i], pts[(i + 1) % n]); g.quadraticCurveTo(pts[i][0], pts[i][1], e[0], e[1]); } g.closePath(); }
    else { g.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < n - 1; i++) { const e = m(pts[i], pts[i + 1]); g.quadraticCurveTo(pts[i][0], pts[i][1], e[0], e[1]); } g.lineTo(pts[n - 1][0], pts[n - 1][1]); }
  };
}
const blob = (cx, cy, rx, ry, R, wob = 0.07, n = 14) => { const p = []; for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, k = 1 + (R() - 0.5) * 2 * wob; p.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]); } return smooth(p, true); };
const ells = list => g => { g.beginPath(); list.forEach(([x, y, rx, ry]) => { g.moveTo(x + rx, y); g.ellipse(x, y, rx, ry === undefined ? rx : ry, 0, 0, Math.PI * 2); }); };   // union of ellipses
const rr = (x, y, w, h, r) => g => { g.beginPath(); g.roundRect(x, y, w, h, r); };
const poly = (pts, close = true) => g => { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); if (close) g.closePath(); };

// ---- watercolour wash with ink outline: paper edge (optional), ink line, colour fill, blotches, grain, light/shade, pooled edge
function wash(g, build, col, R, o = {}) {
  const ow = o.ow === undefined ? 3.5 : o.ow, pe = o.edge || 0, bb = o.bb || [0, 0, g.canvas.width, g.canvas.height];
  const line = (c, lw, a) => { g.save(); build(g); g.lineJoin = 'round'; g.lineCap = 'round'; g.globalAlpha = a; g.strokeStyle = c; g.lineWidth = lw; g.stroke(); g.restore(); };
  if (o.shadow) { g.save(); g.shadowColor = 'rgba(60,45,90,0.34)'; g.shadowBlur = o.shadow; g.shadowOffsetY = o.sy === undefined ? 8 : o.sy; g.fillStyle = col; build(g); g.fill(); g.restore(); }
  if (pe) line(CREAM, 2 * (ow + pe), 1);
  if (ow) line(INK, 2 * ow, 0.8);
  g.save(); build(g); g.clip(); g.globalAlpha = o.alpha === undefined ? 0.97 : o.alpha; g.fillStyle = col; g.fill(); g.globalAlpha = 1;
  const bw = bb[2] - bb[0], bh = bb[3] - bb[1], area = bw * bh, sc = o.sc || 1;
  const n = o.blots === undefined ? Math.min(70, 6 + (area / 7000 | 0)) : o.blots;
  for (let i = 0; i < n; i++) {                                // soft colour blotches = uneven pigment
    const r = sc * (14 + R() * 70), x = bb[0] + R() * bw, y = bb[1] + R() * bh;
    g.globalAlpha = 0.07 + R() * 0.1; g.fillStyle = R() < 0.5 ? lite(col, 0.3 + R() * 0.25) : dark(col, 0.1 + R() * 0.12);
    g.beginPath(); g.ellipse(x, y, r, r * (0.5 + R() * 0.6), R() * 3, 0, Math.PI * 2); g.fill();
  }
  const nd = Math.min(1400, (area / 600) | 0);                 // paper grain: tiny specks
  for (let i = 0; i < nd; i++) { g.globalAlpha = 0.05 + R() * 0.05; g.fillStyle = R() < 0.5 ? '#ffffff' : dark(col, 0.3); g.fillRect(bb[0] + R() * bw, bb[1] + R() * bh, 1 + R() * 2, 1 + R() * 2); }
  const lg = g.createLinearGradient(bb[0], bb[1], bb[2], bb[3]);   // volume: light top-left, shade bottom-right
  lg.addColorStop(0, 'rgba(255,255,255,0.20)'); lg.addColorStop(0.5, 'rgba(255,255,255,0)'); lg.addColorStop(1, 'rgba(40,20,70,0.16)');
  g.globalAlpha = 1; g.fillStyle = lg; g.fillRect(bb[0], bb[1], bw, bh);
  if (o.fx) o.fx(g);                                           // extra marks inside the shape
  if (o.pool !== 0) { g.globalAlpha = 0.3; g.strokeStyle = dark(col, 0.28); g.lineWidth = o.pool || 10; build(g); g.stroke(); }   // pigment pools at the edge (pool: 0 for unions of circles)
  g.restore(); g.globalAlpha = 1;
}
function tube(g, pts, frac, w0, w1, col, o = {}) {              // tapered line (roots, stems, branches) drawn up to fraction `frac` of its length
  const L = [0]; for (let i = 1; i < pts.length; i++) L.push(L[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const lim = L[L.length - 1] * Math.min(1, Math.max(0, frac)); if (lim <= 0) return;
  const seg = [pts[0]]; for (let i = 1; i < pts.length; i++) { if (L[i] <= lim) seg.push(pts[i]); else { const u = (lim - L[i - 1]) / (L[i] - L[i - 1]); seg.push([pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * u, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * u]); break; } }
  for (const pass of [0, 1]) {
    for (let i = 1; i < seg.length; i++) {
      const u = (L[i] / (L[L.length - 1])), w = w0 + (w1 - w0) * Math.min(1, u);
      g.beginPath(); g.moveTo(seg[i - 1][0], seg[i - 1][1]); g.lineTo(seg[i][0], seg[i][1]); g.lineCap = 'round'; g.lineJoin = 'round';
      g.strokeStyle = pass ? col : INK; g.globalAlpha = pass ? 1 : 0.85; g.lineWidth = pass ? w : w + (o.ink || 7); g.stroke();
    }
  }
  g.globalAlpha = 1;
}
const inkLine = (g, pts, w = 3, a = 0.7) => { smooth(pts, false)(g); g.save(); g.lineCap = 'round'; g.strokeStyle = INK; g.globalAlpha = a; g.lineWidth = w; g.stroke(); g.restore(); };

// ---- planes in the 3D scene (one painted canvas = one flat layer). px, py = hinge/anchor inside the picture (0..1, py=0 is the bottom)
function lay(canvas, w, h, x, y, z, ro, o = {}) {
  const tx = new T.CanvasTexture(canvas); tx.colorSpace = T.SRGBColorSpace; tx.anisotropy = 4;
  const geo = new T.PlaneGeometry(w, h); const px = o.px === undefined ? 0.5 : o.px, py = o.py === undefined ? 0.5 : o.py; geo.translate((0.5 - px) * w, (0.5 - py) * h, 0);
  const m = new T.Mesh(geo, new T.MeshBasicMaterial({ map: tx, transparent: true, depthTest: false, depthWrite: false, toneMapped: false }));
  m.position.set(x, y, z); m.renderOrder = ro; (o.parent || scene).add(m); m.userData.tx = tx; return m;
}
const px3 = (x, y, z) => { const v = new T.Vector3(x, y, z).project(cam); return [(v.x * 0.5 + 0.5) * A.W, (1 - (v.y * 0.5 + 0.5)) * A.H]; };

// camera: slide / push between two poses over the whole scene (pure translation, no rotation, so layers stay flat pictures)
function camMove(a, b, u) {
  const e = A.ease.inOut(u); cam.position.set(A.lerp(a[0], b[0], e), A.lerp(a[1], b[1], e), A.lerp(a[2], b[2], e));
  cam.lookAt(cam.position.x, cam.position.y, cam.position.z - 10); cam.updateMatrixWorld();
}

// label: a paper tag with a string hole and an optional dotted leader to a world point (text comes from the scene's labels)
function label(txt, x, y, z, o = {}) {
  if (!txt) return; const pop = o.pop === undefined ? 1 : o.pop; if (pop <= 0.01) return;
  const g = A.ctx, p = px3(x, y, z), fs = o.size || 46; g.save(); g.font = '400 ' + fs + 'px ' + A.fontHand;
  const w = g.measureText(txt).width + 70, h = fs + 34, cx = Math.min(A.W - 36 - w / 2, Math.max(36 + w / 2, p[0])), cy = Math.min(1270, Math.max(300, p[1]));
  if (o.to) { const q = px3(o.to[0], o.to[1], o.to[2]); g.globalAlpha = Math.min(1, pop * 2); g.setLineDash([2, 12]); g.lineCap = 'round'; g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(cx, cy); g.lineTo(q[0], q[1]); g.stroke(); g.setLineDash([]); g.beginPath(); g.arc(q[0], q[1], 9, 0, 7); g.fillStyle = INK; g.fill(); }
  const s = 0.8 + 0.2 * A.ease.outBack(pop); g.globalAlpha = Math.min(1, pop * 2); g.translate(cx, cy); g.rotate((o.rot === undefined ? -2 : o.rot) * Math.PI / 180); g.scale(s, s);
  g.beginPath(); g.moveTo(-w / 2, 0); g.lineTo(-w / 2 + 30, -h / 2); g.lineTo(w / 2, -h / 2); g.lineTo(w / 2, h / 2); g.lineTo(-w / 2 + 30, h / 2); g.closePath();
  g.shadowColor = 'rgba(60,40,80,0.3)'; g.shadowBlur = 14; g.shadowOffsetY = 6; g.fillStyle = o.bg || CREAM; g.fill(); g.shadowColor = 'transparent';
  g.lineJoin = 'round'; g.lineWidth = 5; g.strokeStyle = INK; g.stroke();
  g.beginPath(); g.arc(-w / 2 + 28, 0, 7, 0, 7); g.fillStyle = '#d8c9a8'; g.fill(); g.lineWidth = 3; g.stroke();
  g.fillStyle = o.color || INK; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 14, 3); g.restore();
}
const cue = (name, def) => { const w = A.sc.cues && A.sc.cues[name], t = w ? A.wordTime(w) : null; return (t === null || t === undefined) ? def : t; };
const L = i => (A.sc.labels && A.sc.labels[i]) || '';
const win = (t, a, b) => A.clamp((t - a) / Math.max(1e-4, b - a));       // 0..1 progress of t between a and b

// page-turn cut: a cream page sweeps over the picture at the end of a scene and away at the start of the next one
function pageTurn(tc) {
  const g = A.ctx, W = A.W, H = A.H, d = 0.3; let x0 = -1, x1 = -1;
  if (A.canh > 0 && tc < d) { x0 = 0; x1 = W * (1 - A.ease.inOut(tc / d)); }                       // uncover: right edge sweeps left
  else if (A.canh < A.dsCanh.length - 1 && A.dur - tc < d) { x0 = W * (1 - A.ease.inOut((d - (A.dur - tc)) / d)); x1 = W; }  // cover: left edge sweeps left
  else if (A.canh === A.dsCanh.length - 1 && A.dur - tc < 0.35) { g.globalAlpha = A.clamp(1 - (A.dur - tc) / 0.35) * 0.96; g.fillStyle = CREAM; g.fillRect(0, 0, W, H); g.globalAlpha = 1; g.drawImage(W0.paper, 0, 0); return; }
  if (x1 <= x0 + 1) return;
  g.save(); g.fillStyle = CREAM; g.fillRect(x0, 0, x1 - x0, H); g.save(); g.beginPath(); g.rect(x0, 0, x1 - x0, H); g.clip(); g.drawImage(W0.paper, 0, 0); g.restore();   // paper fibres on the page (never a flat frame)
  const edge = x0 > 0 ? x0 : x1, dir = x0 > 0 ? -1 : 1, gr = g.createLinearGradient(edge, 0, edge + dir * 70, 0);
  gr.addColorStop(0, 'rgba(70,50,90,0.35)'); gr.addColorStop(1, 'rgba(70,50,90,0)'); g.fillStyle = gr; g.fillRect(dir > 0 ? edge : edge - 70, 0, 70, H); g.restore();
}

// ============================================================ WORLD (built once): sky, sun, clouds, 3 hill layers, meadow, foreground leaves
const W0 = {};
function treeBlob(g, x, y, s, col, R, ow = 2.2) {                // tiny tree used on hills
  wash(g, rr(x - s * 0.06, y - s * 0.55, s * 0.12, s * 0.58, 3), P.trunk, R, { ow: ow * 0.7, blots: 0 });
  wash(g, ells([[x, y - s * 0.78, s * 0.42, s * 0.4], [x - s * 0.26, y - s * 0.6, s * 0.28, s * 0.26], [x + s * 0.27, y - s * 0.62, s * 0.28, s * 0.26]]), col, R, { ow, blots: 2, pool: 0, bb: [x - s * 0.6, y - s * 1.2, x + s * 0.6, y - s * 0.3] });
}
function hillBand(g, R, w, h, yBase, amps, col, o = {}) {       // wavy hill silhouette; returns the crest function
  const ph = amps.map(() => R() * 6.28), fr = amps.map((a, i) => (1.3 + i * 1.7) * Math.PI * 2 / w * (o.f || 1));
  const crest = x => yBase - amps.reduce((s, a, i) => s + a * Math.sin(x * fr[i] + ph[i]), 0);
  const pts = []; for (let x = -30; x <= w + 30; x += 18) pts.push([x, crest(x)]);
  const build = g2 => { g2.beginPath(); pts.forEach((p, i) => i ? g2.lineTo(p[0], p[1]) : g2.moveTo(p[0], p[1])); g2.lineTo(w + 30, h + 30); g2.lineTo(-30, h + 30); g2.closePath(); };
  wash(g, build, col, R, { ow: o.ow === undefined ? 3.5 : o.ow, shadow: o.shadow || 0, sy: -10, sc: o.sc || 2, pool: o.pool || 14, bb: [0, yBase - 120, w, h] });
  return crest;
}
function paintSky(R) {
  const c = mk(768, 980), g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 980);   // top y=+14 ... bottom y=-14 (28 units over 980 px)
  gr.addColorStop(0, P.skyTop); gr.addColorStop(0.45, P.skyMid); gr.addColorStop(0.52, P.skyBot); gr.addColorStop(1, P.skyBot); g.fillStyle = gr; g.fillRect(0, 0, 768, 980);
  for (let i = 0; i < 70; i++) { g.globalAlpha = 0.05 + R() * 0.09; g.fillStyle = R() < 0.55 ? '#ffffff' : P.skyTop; g.beginPath(); g.ellipse(R() * 768, R() * 520, 40 + R() * 150, 12 + R() * 40, R() * 0.4 - 0.2, 0, 7); g.fill(); }
  for (let i = 0; i < 2600; i++) { g.globalAlpha = 0.04 + R() * 0.05; g.fillStyle = R() < 0.5 ? '#ffffff' : '#9fb8c8'; g.fillRect(R() * 768, R() * 980, 1 + R() * 2, 1 + R() * 2); }
  g.globalAlpha = 1; return c;
}
function paintCloud(R, w, col) {
  const c = mk(w, w * 0.5 | 0), g = c.getContext('2d'), h = c.height, s = w / 420;
  wash(g, ells([[w * 0.5, h * 0.62, 150 * s, 62 * s], [w * 0.32, h * 0.5, 75 * s, 62 * s], [w * 0.52, h * 0.38, 90 * s, 80 * s], [w * 0.72, h * 0.52, 70 * s, 58 * s]]), col, R, { ow: 3, blots: 5, pool: 0 });
  return c;
}
function paintSun(R) {
  const rays = mk(640, 640), g = rays.getContext('2d');
  for (let k = 0; k < 14; k++) { const a = k / 14 * Math.PI * 2, a2 = a + 0.11, a1 = a - 0.11; wash(g, poly([[320 + Math.cos(a1) * 150, 320 + Math.sin(a1) * 150], [320 + Math.cos(a) * 300, 320 + Math.sin(a) * 300], [320 + Math.cos(a2) * 150, 320 + Math.sin(a2) * 150]]), '#ffe28a', R, { ow: 3, blots: 0, pool: 4 }); }
  const disc = mk(340, 340), d = disc.getContext('2d'); wash(d, blob(170, 170, 138, 138, R, 0.02, 24), P.sun, R, { ow: 4, blots: 6, pool: 12 });
  return [rays, disc];
}
function paintHills(kind, R) {
  if (kind === 'far') {
    const c = mk(1536, 640), g = c.getContext('2d');
    hillBand(g, R, 1536, 640, 300, [60, 26], P.hillFar, { ow: 2.5, sc: 2.2, f: 0.8 });
    const cr = hillBand(g, R, 1536, 640, 360, [52, 22, 9], P.hillFar2, { ow: 2.8, shadow: 22, sc: 2.2 });
    for (let x = 40; x < 1500; x += 34 + R() * 40) treeBlob(g, x, cr(x) + 8, 40 + R() * 26, mix(P.hillFar2, P.leaf3, 0.35 + R() * 0.2), R, 1.8);
    return c;
  }
  if (kind === 'mid') {
    const c = mk(1536, 512), g = c.getContext('2d');
    const cr = hillBand(g, R, 1536, 512, 190, [38, 18, 7], P.hillMid, { ow: 3, shadow: 22, sc: 2 });
    for (let x = 30; x < 1520; x += 40 + R() * 46) treeBlob(g, x, cr(x) + 8, 46 + R() * 40, mix(P.leaf2, P.leaf3, R() * 0.6), R, 2.2);
    const cr2 = hillBand(g, R, 1536, 512, 330, [30, 16], P.hillMid2, { ow: 3, shadow: 22, sc: 2, f: 1.4 });
    for (let x = 60; x < 1500; x += 90 + R() * 80) treeBlob(g, x, cr2(x) + 6, 56 + R() * 40, mix(P.leaf, P.leaf2, R()), R, 2.4);
    return c;
  }
  const c = mk(2048, 614), g = c.getContext('2d');                // near
  const cr = hillBand(g, R, 2048, 614, 150, [26, 12], P.hillNear, { ow: 3.5, shadow: 24, sc: 2 });
  for (let x = 50; x < 2000; x += 80 + R() * 110) treeBlob(g, x, cr(x) + 10, 70 + R() * 60, mix(P.leaf2, P.leaf, R()), R, 2.8);
  const cr2 = hillBand(g, R, 2048, 614, 300, [20, 9], P.hillNear2, { ow: 3.5, shadow: 24, sc: 2, f: 1.5 });
  for (let x = 90; x < 1980; x += 150 + R() * 140) { const y = cr2(x) + 6, s = 34 + R() * 20; wash(g, ells([[x, y - s * 0.4, s, s * 0.72], [x + s * 0.8, y - s * 0.25, s * 0.7, s * 0.55]]), mix(P.leaf, P.leaf2, R()), R, { ow: 2.5, blots: 2, pool: 6 }); }
  return c;
}
function paintMeadow(R) {
  const c = mk(3072, 1250), g = c.getContext('2d'), pts = []; for (let x = -20; x <= 3100; x += 20) pts.push([x, 118 + 20 * Math.sin(x * 0.004) + 12 * Math.sin(x * 0.013 + 1)]);
  const build = g2 => { g2.beginPath(); pts.forEach((p, i) => i ? g2.lineTo(p[0], p[1]) : g2.moveTo(p[0], p[1])); g2.lineTo(3100, 1270); g2.lineTo(-20, 1270); g2.closePath(); };
  wash(g, build, P.meadow, R, { ow: 4, shadow: 26, sy: -10, sc: 3, pool: 16, bb: [0, 90, 3072, 1250], fx: g2 => {
    for (let i = 0; i < 70; i++) { g2.globalAlpha = 0.1 + R() * 0.1; g2.fillStyle = R() < 0.5 ? P.meadow2 : lite(P.meadow, 0.3); g2.beginPath(); g2.ellipse(R() * 3072, 140 + R() * 1100, 80 + R() * 220, 10 + R() * 30, 0, 0, 7); g2.fill(); }
    g2.globalAlpha = 1;
  } });
  for (let i = 0; i < 230; i++) { const y = 160 + R() * 1060, x = R() * 3072, k = 0.7 + (y - 118) / 1130 * 1.6; inkLine(g, [[x, y], [x - 5 * k + R() * 4, y - (18 + R() * 16) * k], [x + 4 * k, y - (30 + R() * 14) * k]], 3 * k, 0.5); inkLine(g, [[x + 10 * k, y + 2], [x + 14 * k, y - 14 * k], [x + 22 * k, y - (22 + R() * 10) * k]], 3 * k, 0.45); }
  const fl = ['#ffffff', P.pink, '#ffe27a', '#ff9b8a'];
  for (let i = 0; i < 110; i++) { const y = 170 + R() * 1050, x = R() * 3072, k = 0.7 + (y - 118) / 1130 * 1.7, r = (9 + R() * 8) * k; g.fillStyle = fl[i % 4]; g.strokeStyle = INK; g.lineWidth = 2.5 * k; for (let q = 0; q < 5; q++) { const a = q / 5 * 6.283; g.beginPath(); g.arc(x + Math.cos(a) * r * 0.8, y + Math.sin(a) * r * 0.8, r * 0.55, 0, 7); g.fill(); g.stroke(); } g.beginPath(); g.arc(x, y, r * 0.45, 0, 7); g.fillStyle = '#ffd24a'; g.fill(); g.stroke(); }
  return c;
}
function paintLeafBranch(R, flip) {                              // foreground leaves hanging in from a corner (large, slightly saturated)
  const c = mk(520, 640), g = c.getContext('2d');
  const stem = [[520, 40], [420, 120], [330, 190], [250, 300], [200, 420]];
  tube(g, stem, 1, 16, 7, P.trunkD, { ink: 6 });
  const spots = [[430, 112, 2.6, 150], [345, 180, 3.4, 190], [260, 270, 3.0, 170], [215, 380, 1.6, 140], [380, 60, 3.9, 120], [300, 230, 0.4, 130]];
  spots.forEach(([x, y, a, len], i) => {
    const w = len * 0.42, ca = Math.cos(a), sa = Math.sin(a), pt = (u, v) => [x + ca * u - sa * v, y + sa * u + ca * v];
    wash(g, smooth([pt(0, 0), pt(len * 0.4, -w), pt(len, 0), pt(len * 0.4, w)], true), [P.leaf, P.leaf2, P.leaf3][i % 3], R, { ow: 4, blots: 3, pool: 8, bb: [x - len, y - len, x + len, y + len], fx: g2 => { inkLine(g2, [pt(0, 0), pt(len * 0.5, 0), pt(len * 0.95, 0)], 3, 0.5); } });
  });
  if (flip) { const f = mk(520, 640), q = f.getContext('2d'); q.translate(520, 0); q.scale(-1, 1); q.drawImage(c, 0, 0); return f; }
  return c;
}
function buildWorld() {
  const R = A.rng('world');
  W0.sky = lay(paintSky(R), 22, 28, 0, 0.4, -30, 0);
  const [rays, disc] = paintSun(R); W0.rays = lay(rays, 5.0, 5.0, 4.3, 7.4, -28, 1); W0.sun = lay(disc, 2.5, 2.5, 4.3, 7.4, -28, 2);
  W0.clouds = [];
  [[-3.5, 6.2, 4.4, 330, 0.12], [2.2, 8.4, 3.2, 280, 0.09], [-6.0, 9.6, 3.6, 300, 0.07], [7.5, 5.6, 3.0, 260, 0.11], [0.5, 10.5, 2.8, 250, 0.08]].forEach(([x, y, w, pw, v], i) => {
    const m = lay(paintCloud(R, pw * 2, i % 2 ? '#ffffff' : '#fff6e6'), w, w * 0.5, x, y, -25, 3); m.userData.x0 = x; m.userData.v = v; W0.clouds.push(m);
  });
  W0.far = lay(paintHills('far', R), 18, 7.5, 0, 2.55, -22, 10);
  W0.mid = lay(paintHills('mid', R), 15, 5, 0, 0.5, -14, 30);
  W0.near = lay(paintHills('near', R), 12, 3.6, 0, -0.44, -8, 60);
  W0.meadow = lay(paintMeadow(R), 10.5, 4.27, 0, -1.425, -1, 95);
  const fc = mk(8, 8), fg = fc.getContext('2d'); fg.fillStyle = mix(P.meadow, P.meadow2, 0.4); fg.fillRect(0, 0, 8, 8);
  W0.fill = lay(fc, 10.5, 12, 0, -9.5, -1, 94);
  W0.fgR = lay(paintLeafBranch(R, false), 1.35, 1.66, 0.9, 1.6, 3, 120); W0.fgL = lay(paintLeafBranch(R, true), 1.2, 1.48, -0.9, 1.7, 3, 121);
  W0.fgR.userData.base = [1.12, 1.85]; W0.fgL.userData.base = [-1.0, 1.65];
}

// ============================================================ ACTORS (paper cut-outs with joints)
const AC = {};
function drawKidParts(R) {
  const part = {}; let c, g;
  c = mk(160, 172); g = c.getContext('2d'); part.head = c;                       // head: hat, hair, face (hinge at the neck)
  wash(g, rr(66, 140, 28, 30, 8), P.skin, R, { ow: 3, blots: 0, pool: 4 });
  wash(g, ells([[44, 104, 26, 34], [116, 104, 26, 34]]), P.hair, R, { ow: 3, blots: 2, pool: 5 });
  wash(g, ells([[80, 104, 54, 56]]), P.skin, R, { ow: 3.5, blots: 4, pool: 6 });
  wash(g, ells([[80, 58, 78, 15]]), P.straw, R, { ow: 3.5, blots: 2, pool: 5, edge: 0 });
  wash(g, g2 => { g2.beginPath(); g2.moveTo(38, 60); g2.bezierCurveTo(38, 6, 122, 6, 122, 60); g2.closePath(); }, P.straw, R, { ow: 3.5, blots: 3, pool: 5 });
  g.strokeStyle = P.coral; g.lineWidth = 11; g.lineCap = 'round'; g.beginPath(); g.moveTo(42, 50); g.quadraticCurveTo(80, 60, 118, 50); g.stroke();
  g.fillStyle = INK; [[62, 108], [98, 108]].forEach(([x, y]) => { g.beginPath(); g.ellipse(x, y, 4.8, 6.5, 0, 0, 7); g.fill(); });
  g.fillStyle = 'rgba(247,150,160,0.55)'; [[48, 124], [112, 124]].forEach(([x, y]) => { g.beginPath(); g.arc(x, y, 10, 0, 7); g.fill(); });
  g.strokeStyle = INK; g.lineWidth = 4; g.lineCap = 'round'; g.beginPath(); g.arc(80, 120, 16, 0.2 * Math.PI, 0.8 * Math.PI); g.stroke();
  c = mk(120, 170); g = c.getContext('2d'); part.torso = c;                       // torso: shirt + overalls
  wash(g, rr(16, 8, 88, 154, 26), P.coral, R, { ow: 3.5, blots: 3, pool: 6 });
  wash(g, rr(16, 80, 88, 82, 18), P.teal, R, { ow: 3.5, blots: 3, pool: 6 });
  g.strokeStyle = INK; g.lineWidth = 3.5; [[34, 80, 38, 30], [86, 80, 82, 30]].forEach(([x0, y0, x1, y1]) => { g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); });
  g.fillStyle = P.straw; [[36, 84], [84, 84]].forEach(([x, y]) => { g.beginPath(); g.arc(x, y, 6, 0, 7); g.fill(); g.stroke(); });
  c = mk(44, 150); g = c.getContext('2d'); part.arm = c;                          // arm: sleeve + hand (hinge at the shoulder)
  wash(g, rr(8, 6, 28, 118, 14), P.skin, R, { ow: 3, blots: 0, pool: 4 });
  wash(g, rr(8, 6, 28, 58, 14), P.coral, R, { ow: 3, blots: 1, pool: 4 });
  wash(g, ells([[22, 128, 15, 15]]), P.skin, R, { ow: 3, blots: 0, pool: 3 });
  c = mk(56, 170); g = c.getContext('2d'); part.leg = c;                          // leg: trousers, sock, shoe (hinge at the hip)
  wash(g, rr(12, 6, 30, 128, 14), P.teal, R, { ow: 3, blots: 2, pool: 4 });
  wash(g, rr(14, 128, 26, 22, 6), CREAM, R, { ow: 3, blots: 0, pool: 3 });
  wash(g, rr(6, 146, 48, 22, 10), '#8b4b3a', R, { ow: 3, blots: 0, pool: 3 });
  return part;
}
function buildKid(R) {
  const part = drawKidParts(R), K = { g: new T.Group() }; scene.add(K.g);
  const mkp = (cv, w, h, pxf, pyf, x, y, ro, parent) => lay(cv, w, h, x, y, 0, ro, { px: pxf, py: pyf, parent: parent });
  K.legL = mkp(part.leg, 0.28, 0.85, 0.5, 0.92, -0.13, 0.80, 101, K.g); K.legR = mkp(part.leg, 0.28, 0.85, 0.5, 0.92, 0.13, 0.80, 101, K.g);
  K.up = new T.Group(); K.up.position.y = 0.76; K.g.add(K.up);
  K.torso = mkp(part.torso, 0.6, 0.85, 0.5, 0.02, 0, 0, 102, K.up);
  K.armL = mkp(part.arm, 0.22, 0.75, 0.5, 0.9, -0.29, 0.66, 104, K.up); K.armR = mkp(part.arm, 0.22, 0.75, 0.5, 0.9, 0.29, 0.66, 104, K.up);
  K.head = mkp(part.head, 0.8, 0.86, 0.5, 0.07, 0, 0.74, 105, K.up);
  K.shadow = (() => { const c = mk(256, 64), g = c.getContext('2d'); g.translate(128, 32); g.scale(1, 0.26); const gr = g.createRadialGradient(0, 0, 4, 0, 0, 124); gr.addColorStop(0, 'rgba(60,90,50,0.5)'); gr.addColorStop(1, 'rgba(60,90,50,0)'); g.fillStyle = gr; g.fillRect(-130, -130, 260, 260); return lay(c, 1.3, 0.32, 0, 0.02, 0, 99, { parent: K.g }); })();
  K.seedSpot = new T.Group(); K.seedSpot.position.set(0, -0.58, 0.01); K.armR.add(K.seedSpot);   // where the seed sits in the right hand
  return K;
}
const KS = 0.8;
function poseKid(x, o = {}) {                                   // o: walk phase|null, aR, aL (arm raise, rad: 0 = down, 2.6 = up), head (rad), flip, y
  const K = AC.kid; K.g.visible = true; K.g.position.set(x, o.y || 0, 0); K.g.scale.set((o.flip ? -1 : 1) * KS, KS, 1);
  const w = o.walk; let ls = 0, bob = 0, sw = 0; if (w !== null && w !== undefined) { ls = Math.sin(w) * 0.36; bob = Math.abs(Math.cos(w)) * 0.035; sw = Math.sin(w) * 0.45; }
  K.legL.rotation.z = ls; K.legR.rotation.z = -ls; K.up.position.y = 0.76 + bob;
  K.armR.rotation.z = (o.aR === undefined ? 0.08 - sw : o.aR); K.armL.rotation.z = -(o.aL === undefined ? 0.08 + sw : o.aL);
  K.head.rotation.z = o.head || 0; K.shadow.scale.x = o.flip ? -1 : 1;
}

function paintSeed(R, size, open) {                              // apple-pip seed (brown, glossy, a pale stripe); `open` = cracked with a root tip
  const c = mk(size, size), g = c.getContext('2d'), s = size / 256; g.scale(s, s);
  wash(g, g2 => { g2.beginPath(); g2.moveTo(128, 24); g2.bezierCurveTo(206, 76, 206, 190, 128, 232); g2.bezierCurveTo(52, 190, 52, 76, 128, 24); g2.closePath(); }, '#9a5a2e', R, { ow: 9, blots: 4, pool: 14, bb: [50, 20, 210, 236], fx: g2 => {
    g2.globalAlpha = 0.5; g2.fillStyle = '#ffd9a0'; g2.beginPath(); g2.ellipse(104, 104, 20, 44, 0.3, 0, 7); g2.fill(); g2.globalAlpha = 1;
    if (open) { g2.strokeStyle = '#4a2a14'; g2.lineWidth = 9; g2.lineCap = 'round'; g2.beginPath(); g2.moveTo(128, 36); g2.lineTo(120, 90); g2.lineTo(134, 140); g2.lineTo(126, 220); g2.stroke(); }
  } });
  if (open) { tube(g, [[128, 222], [124, 244], [130, 256]], 1, 22, 12, P.root, { ink: 9 }); }
  return c;
}
function paintLeaf(R, col, w = 150, h = 90) {                    // leaf pointing right, hinge at the left end (8, h/2)
  const c = mk(w, h), g = c.getContext('2d');
  wash(g, g2 => { g2.beginPath(); g2.moveTo(8, h / 2); g2.bezierCurveTo(w * 0.25, -h * 0.1, w * 0.75, h * 0.05, w - 6, h * 0.46); g2.bezierCurveTo(w * 0.75, h * 0.98, w * 0.25, h * 1.05, 8, h / 2); g2.closePath(); }, col, R, { ow: 4, blots: 2, pool: 7,
    fx: g2 => { inkLine(g2, [[8, h / 2], [w * 0.5, h * 0.48], [w * 0.9, h * 0.46]], 3.5, 0.55); } });
  return c;
}
function paintStem(R) { const c = mk(64, 256), g = c.getContext('2d'); tube(g, [[32, 256], [30, 160], [34, 80], [32, 0]], 1, 22, 15, '#7cc96b', { ink: 8 }); return c; }
function paintTree(kind, leaf, name) {
  const c = mk(520, 760), g = c.getContext('2d'), R = A.rng('tree-' + name);
  const trunk = poly([[236, 748], [242, 600], [240, 420], [282, 420], [282, 600], [296, 748]]);
  wash(g, trunk, P.trunk, R, { ow: 4, blots: 4, pool: 8, bb: [230, 400, 300, 750], fx: g2 => { for (let i = 0; i < 7; i++) inkLine(g2, [[246 + R() * 36, 430 + i * 44], [248 + R() * 36, 460 + i * 44 + R() * 20]], 3, 0.35); } });
  let canopy, circ;
  if (kind === 'round') {
    circ = [[260, 230, 150, 140], [160, 270, 100, 95], [360, 270, 100, 95], [215, 150, 105, 98], [310, 150, 105, 98], [260, 310, 125, 80]];
    tube(g, [[258, 470], [210, 380], [180, 320]], 1, 18, 10, P.trunk, { ink: 7 }); tube(g, [[262, 450], [320, 370], [350, 310]], 1, 18, 10, P.trunk, { ink: 7 });
  } else if (kind === 'tall') {
    circ = [[260, 380, 105, 120], [260, 240, 100, 130], [260, 120, 78, 100], [200, 320, 62, 92], [322, 320, 62, 92]];
  } else {
    canopy = poly([[260, 30], [330, 205], [390, 215], [330, 330], [425, 345], [340, 470], [450, 490], [70, 490], [182, 470], [96, 345], [190, 330], [130, 215], [190, 205]]);
  }
  const build = canopy || ells(circ), bb = kind === 'pine' ? [60, 20, 460, 500] : [60, 40, 460, 400];
  wash(g, build, leaf, R, { ow: 4.5, blots: 8, pool: 0, bb, shadow: 12, sy: 6, fx: g2 => {
    g2.globalAlpha = 0.14; g2.fillStyle = dark(leaf, 0.4); (circ || [[260, 300, 190, 150]]).forEach(([x, y, rx, ry]) => { g2.beginPath(); g2.ellipse(x + 14, y + 22, rx * 0.8, ry * 0.7, 0, 0, 7); g2.fill(); });
    g2.globalAlpha = 0.07; g2.fillStyle = '#ffffff'; (circ || [[240, 200, 100, 90]]).forEach(([x, y, rx, ry]) => { g2.beginPath(); g2.ellipse(x - 30, y - 38, rx * 0.4, ry * 0.3, 0, 0, 7); g2.fill(); });
    g2.globalAlpha = 1; for (let i = 0; i < 34; i++) { const x = 90 + R() * 340, y = 60 + R() * (kind === 'pine' ? 420 : 320), a = R() * 6; inkLine(g2, [[x, y], [x + Math.cos(a) * 16, y + Math.sin(a) * 10], [x + Math.cos(a) * 30, y + Math.sin(a) * 6]], 3, 0.28); }
  } });
  return c;
}
function paintSamara(R) {                                         // winged maple seed
  const c = mk(80, 150), g = c.getContext('2d');
  wash(g, g2 => { g2.beginPath(); g2.moveTo(40, 62); g2.bezierCurveTo(8, 40, 10, 8, 40, 4); g2.bezierCurveTo(70, 8, 72, 40, 40, 62); g2.closePath(); }, '#e9c98a', R, { ow: 3.5, blots: 1, pool: 5 });
  wash(g, ells([[40, 96, 17, 20]]), '#b87a42', R, { ow: 3.5, blots: 0, pool: 4 });
  inkLine(g, [[40, 62], [40, 14]], 2.5, 0.5); return c;
}
function paintAcorn(R) {
  const c = mk(80, 90), g = c.getContext('2d');
  wash(g, ells([[40, 52, 22, 28]]), '#b8793c', R, { ow: 3.5, blots: 1, pool: 5 });
  wash(g, g2 => { g2.beginPath(); g2.moveTo(12, 38); g2.bezierCurveTo(12, 10, 68, 10, 68, 38); g2.closePath(); }, '#8a5a34', R, { ow: 3.5, blots: 1, pool: 4 });
  inkLine(g, [[40, 12], [44, 2]], 3.5, 0.8); return c;
}
function paintSquirrelParts(R) {
  const part = {}; let c, g;
  c = mk(230, 340); g = c.getContext('2d'); part.tail = c;                       // tail plume, hinge at the bottom left
  wash(g, smooth([[40, 330], [10, 220], [40, 110], [120, 30], [196, 70], [200, 150], [150, 230], [100, 320]], true), '#c8793f', R, { ow: 4, blots: 3, pool: 8, fx: g2 => { inkLine(g2, [[60, 300], [50, 200], [90, 110], [150, 60]], 3.5, 0.3); inkLine(g2, [[90, 300], [100, 200], [140, 140]], 3, 0.3); } });
  c = mk(190, 140); g = c.getContext('2d'); part.body = c;                       // body with a cream belly
  wash(g, ells([[95, 78, 80, 52]]), '#c8793f', R, { ow: 4, blots: 2, pool: 8 });
  wash(g, ells([[135, 96, 36, 30]]), '#f6e2c0', R, { ow: 3, blots: 0, pool: 4 });
  c = mk(130, 120); g = c.getContext('2d'); part.head = c;                       // head with ear, eye, nose
  wash(g, poly([[34, 36], [30, 4], [56, 26]]), '#b2652f', R, { ow: 3.5, blots: 0, pool: 3 });
  wash(g, ells([[64, 70, 50, 44]]), '#c8793f', R, { ow: 4, blots: 1, pool: 6 });
  wash(g, ells([[96, 86, 22, 18]]), '#f6e2c0', R, { ow: 3, blots: 0, pool: 3 });
  g.fillStyle = INK; g.beginPath(); g.ellipse(80, 62, 5.5, 7.5, 0, 0, 7); g.fill(); g.beginPath(); g.ellipse(115, 78, 6, 5, 0, 0, 7); g.fill();
  c = mk(46, 70); g = c.getContext('2d'); part.leg = c;
  wash(g, rr(8, 4, 30, 60, 14), '#a8592b', R, { ow: 3.5, blots: 0, pool: 3 }); part.leg = c;
  return part;
}
function paintBirdParts(R) {
  const part = {}; let c, g;
  c = mk(190, 120); g = c.getContext('2d'); part.body = c;
  wash(g, poly([[20, 60], [-8, 36], [-6, 82]]), '#3f6fb8', R, { ow: 3.5, blots: 0, pool: 3 });
  wash(g, ells([[84, 64, 66, 40]]), P.blue, R, { ow: 4, blots: 2, pool: 7 });
  wash(g, ells([[96, 80, 40, 22]]), '#f6ead0', R, { ow: 3, blots: 0, pool: 3 });
  wash(g, ells([[142, 44, 28, 26]]), P.blue, R, { ow: 4, blots: 1, pool: 5 });
  wash(g, poly([[164, 40], [194, 48], [164, 56]]), '#f2a43c', R, { ow: 3, blots: 0, pool: 2 });
  g.fillStyle = INK; g.beginPath(); g.arc(148, 40, 4.5, 0, 7); g.fill();
  c = mk(130, 100); g = c.getContext('2d'); part.wing = c;                       // wing, hinge at the shoulder (right-middle)
  wash(g, smooth([[116, 50], [70, 6], [10, 12], [24, 56], [70, 92]], true), '#3f6fb8', R, { ow: 4, blots: 1, pool: 6, fx: g2 => { inkLine(g2, [[100, 50], [50, 40]], 3, 0.4); inkLine(g2, [[96, 56], [46, 62]], 3, 0.4); } });
  return part;
}
function paintMound(R) { const c = mk(200, 90), g = c.getContext('2d'); wash(g, g2 => { g2.beginPath(); g2.moveTo(6, 84); g2.bezierCurveTo(30, 10, 170, 10, 194, 84); g2.closePath(); }, P.soil, R, { ow: 4, blots: 2, pool: 8 }); return c; }
function paintDrop(R) { const c = mk(44, 70), g = c.getContext('2d'); wash(g, g2 => { g2.beginPath(); g2.moveTo(22, 4); g2.bezierCurveTo(46, 36, 42, 66, 22, 66); g2.bezierCurveTo(2, 66, -2, 36, 22, 4); g2.closePath(); }, P.water, R, { ow: 3, blots: 0, pool: 4 }); return c; }
function paintStar(R) { const c = mk(70, 70), g = c.getContext('2d'); wash(g, poly([[35, 2], [43, 27], [68, 35], [43, 43], [35, 68], [27, 43], [2, 35], [27, 27]]), '#ffe27a', R, { ow: 3, blots: 0, pool: 3 }); return c; }
function paintSoil(R) {                                           // the cut-away soil panel (grass strip on top, layers, pebbles, a seed pocket)
  const c = mk(1100, 1100), g = c.getContext('2d'), top = 58, pts = []; for (let x = -10; x <= 1110; x += 16) pts.push([x, top + 8 * Math.sin(x * 0.03) + 5 * Math.sin(x * 0.11)]);
  const build = g2 => { g2.beginPath(); pts.forEach((p, i) => i ? g2.lineTo(p[0], p[1]) : g2.moveTo(p[0], p[1])); g2.lineTo(1110, 1110); g2.lineTo(-10, 1110); g2.closePath(); };
  wash(g, build, P.soil, R, { ow: 5, blots: 40, sc: 2.2, pool: 18, shadow: 20, sy: -6, bb: [0, 40, 1100, 1100], fx: g2 => {
    g2.globalAlpha = 0.5; g2.fillStyle = P.soil2; g2.beginPath(); g2.moveTo(0, 520); g2.bezierCurveTo(300, 470, 700, 600, 1100, 520); g2.lineTo(1100, 780); g2.bezierCurveTo(700, 840, 300, 700, 0, 780); g2.closePath(); g2.fill();
    g2.fillStyle = P.soil3; g2.globalAlpha = 0.45; g2.beginPath(); g2.moveTo(0, 900); g2.bezierCurveTo(300, 860, 700, 960, 1100, 900); g2.lineTo(1100, 1100); g2.lineTo(0, 1100); g2.closePath(); g2.fill();
    for (let i = 0; i < 260; i++) { g2.globalAlpha = 0.3; g2.fillStyle = R() < 0.5 ? '#6e4528' : '#e3b98a'; g2.fillRect(R() * 1100, 80 + R() * 1020, 2 + R() * 4, 2 + R() * 3); }
    g2.globalAlpha = 1;
  } });
  [[150, 360, 38], [900, 330, 30], [260, 640, 46], [820, 700, 40], [620, 860, 34], [140, 930, 30], [980, 960, 36], [430, 520, 24]].forEach(([x, y, r]) => wash(g, blob(x, y, r, r * 0.7, R, 0.1), mix('#d9c7a8', '#a99880', R() * 0.5), R, { ow: 4, blots: 1, pool: 6 }));
  wash(g, blob(550, 112, 66, 48, R, 0.05), P.soil3, R, { ow: 3.5, blots: 1, pool: 8 });                 // seed pocket
  const gp = []; for (let x = -10; x <= 1110; x += 16) gp.push([x, top - 22 + 6 * Math.sin(x * 0.05)]);
  wash(g, g2 => { g2.beginPath(); gp.forEach((p, i) => i ? g2.lineTo(p[0], p[1]) : g2.moveTo(p[0], p[1])); pts.slice().reverse().forEach(p => g2.lineTo(p[0], p[1] + 14)); g2.closePath(); }, P.meadow, R, { ow: 4, blots: 6, pool: 8, bb: [0, 20, 1100, 90] });
  for (let x = 6; x < 1100; x += 14 + R() * 12) { const h = 26 + R() * 30; inkLine(g, [[x, top - 8], [x - 5 + R() * 10, top - 8 - h * 0.6], [x - 8 + R() * 16, top - 8 - h]], 4, 0.55); }
  return c;
}
function paintRoots(g, p) {                                       // dynamic: grows the root system to progress p (0..1); canvas 700x512
  g.clearRect(0, 0, 700, 512);
  const main = [[350, 0], [342, 70], [358, 150], [338, 240], [350, 330], [340, 420], [346, 500]];
  const br = [[0.15, [[342, 70], [260, 100], [190, 160], [120, 200]]], [0.3, [[358, 150], [450, 175], [530, 225], [590, 262]]], [0.5, [[338, 240], [270, 285], [230, 350], [215, 410]]], [0.62, [[350, 330], [430, 370], [480, 430], [495, 480]]]];
  tube(g, main, A.ease.out(p), 34, 8, P.root, { ink: 9 });
  br.forEach(([s, pts]) => tube(g, pts, A.ease.out(win(p, s, Math.min(1, s + 0.42))), 22, 5, P.root, { ink: 8 }));
}
function paintWorm(g, t) {                                        // dynamic worm 300x110
  g.clearRect(0, 0, 300, 110); const pts = []; for (let i = 0; i <= 24; i++) { const u = i / 24; pts.push([30 + u * 230, 56 + Math.sin(u * 9 - t * 3.2) * 20 * (0.4 + u * 0.6)]); }
  for (const pass of [0, 1]) { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.lineCap = 'round'; g.lineJoin = 'round'; g.strokeStyle = pass ? '#f19aa8' : INK; g.lineWidth = pass ? 22 : 30; g.stroke(); }
  g.fillStyle = INK; g.beginPath(); g.arc(pts[24][0] + 4, pts[24][1] - 5, 4.5, 0, 7); g.fill();
  g.strokeStyle = 'rgba(180,90,110,0.7)'; g.lineWidth = 3; for (let i = 3; i < 22; i += 3) { g.beginPath(); g.moveTo(pts[i][0], pts[i][1] - 9); g.lineTo(pts[i][0], pts[i][1] + 9); g.stroke(); }
}
function buildActors() {
  const R = A.rng('actors'); AC.kid = buildKid(R);
  AC.seedC = paintSeed(R, 256, false); AC.seedOpenC = paintSeed(R, 256, true);
  AC.seed = lay(AC.seedC, 0.27, 0.27, 0, -0.05, 0.6, 140);
  AC.handSeed = lay(AC.seedC, 0.2, 0.2, 0, 0, 0.01, 106, { parent: AC.kid.seedSpot });
  AC.soil = lay(paintSoil(R), 3.8, 3.8, 0, -1.62, 0.4, 130);
  AC.wet = (() => { const c = mk(256, 256), g = c.getContext('2d'), gr = g.createRadialGradient(128, 128, 10, 128, 128, 126); gr.addColorStop(0, 'rgba(70,110,170,0.5)'); gr.addColorStop(1, 'rgba(70,110,170,0)'); g.fillStyle = gr; g.fillRect(0, 0, 256, 256); return lay(c, 1.6, 1.3, 0, -0.1, 0.45, 131); })();
  AC.rootC = mk(700, 512); AC.rootG = AC.rootC.getContext('2d'); AC.root = lay(AC.rootC, 1.3, 0.95, 0, -0.14, 0.5, 135, { px: 0.5, py: 1 });
  AC.wormC = mk(300, 110); AC.wormG = AC.wormC.getContext('2d'); AC.worm = lay(AC.wormC, 0.75, 0.275, 0.9, -0.9, 0.5, 134);
  AC.drops = []; const dc = paintDrop(R); for (let i = 0; i < 14; i++) AC.drops.push(lay(dc, 0.1, 0.16, 0, 0, 0.7, 150));
  AC.rainCloud = lay(paintCloud(R, 520, '#d9e4ee'), 1.7, 0.85, -0.2, 1.5, 0.6, 148);
  AC.stem = lay(paintStem(R), 0.2, 0.6, 0, -0.1, 0.55, 136, { px: 0.5, py: 0 });
  const lc = [paintLeaf(R, P.leaf2, 150, 90), paintLeaf(R, P.leaf, 220, 130), paintLeaf(R, '#8ed27a', 150, 90)];
  AC.cot = [lay(lc[0], 0.38, 0.23, 0, 0, 0.58, 137, { px: 8 / 150, py: 0.5, parent: scene }), lay(lc[0], 0.38, 0.23, 0, 0, 0.58, 137, { px: 8 / 150, py: 0.5, parent: scene })];
  AC.leaves = [0, 1, 2, 3].map(i => lay(lc[1 + (i % 2)], 0.6, 0.35, 0, 0, 0.57, 138, { px: 8 / 220, py: 0.5 }));
  AC.sunBeams = (() => { const c = mk(256, 512), g = c.getContext('2d'), gr = g.createLinearGradient(0, 0, 0, 512); gr.addColorStop(0, 'rgba(255,230,120,0.0)'); gr.addColorStop(1, 'rgba(255,230,120,0.5)'); g.fillStyle = gr; g.beginPath(); g.moveTo(128, 0); g.lineTo(256, 512); g.lineTo(0, 512); g.closePath(); g.fill(); return lay(c, 0.9, 2.6, 0, 0, 0.3, 125, { px: 0.5, py: 1 }); })();
  const tc = [paintTree('round', P.leaf, 'a'), paintTree('round', P.leaf2, 'b'), paintTree('tall', P.leaf3, 'c'), paintTree('pine', '#4d9f70', 'd'), paintTree('round', '#6dbb5f', 'e'), paintTree('tall', '#79c36a', 'f')];
  AC.treeTex = tc; AC.big = lay(tc[0], 2.0, 2.92, 0, 0, 0, 100, { px: 0.5, py: 0.015 });
  AC.bigShadow = (() => { const c = mk(256, 64), g = c.getContext('2d'); g.translate(128, 32); g.scale(1, 0.26); const gr = g.createRadialGradient(0, 0, 4, 0, 0, 124); gr.addColorStop(0, 'rgba(50,90,50,0.45)'); gr.addColorStop(1, 'rgba(50,90,50,0)'); g.fillStyle = gr; g.fillRect(-130, -130, 260, 260); return lay(c, 2.6, 0.5, 0, 0.02, 0, 98); })();
  AC.forest = [];                                                  // pop-up forest trees (three rows)
  const RF = A.rng('forest'); [[-3, 0.8, 9], [-7, 0.86, 13], [-12, 0.9, 16]].forEach(([z, s, n], row) => {
    for (let i = 0; i < n; i++) {
      const x = -4.2 + (i + RF() * 0.8) * (11 / n) * (row === 0 ? 0.95 : 1), tx = tc[(i * 3 + row * 2) % 6], sc = s * (0.8 + RF() * 0.4), yb = row === 0 ? -0.12 : row === 1 ? -0.43 : -0.34;
      const m = lay(tx, 2.0, 2.92, x * (1 + (row * 0.05)), yb, z, 96 + (z + 12) / 9 * 2.5 + (i % 3) * 0.01, { px: 0.5, py: 0.015 }); m.userData = Object.assign(m.userData, { x, s: sc, t0: 0.5 + i * (4.2 / n) + RF() * 0.4, row }); AC.forest.push(m);
    }
  });
  AC.sam = []; const sm = paintSamara(R); for (let i = 0; i < 9; i++) AC.sam.push(lay(sm, 0.16, 0.3, 0, 0, 0.1, 112));
  AC.acorn = lay(paintAcorn(R), 0.16, 0.18, 0, 0, 0.12, 114); AC.mound = lay(paintMound(R), 0.36, 0.16, 0, 0, 0.1, 109, { px: 0.5, py: 0 });
  AC.miniSprout = (() => { const c = mk(120, 140), g = c.getContext('2d'); tube(g, [[60, 140], [58, 90], [62, 50]], 1, 12, 8, '#7cc96b', { ink: 6 }); [[62, 52, -0.6], [60, 56, -2.5]].forEach(([x, y, a]) => { const l = paintLeaf(R, P.leaf2, 80, 50); g.save(); g.translate(x, y); g.rotate(a); g.drawImage(l, -4, -25); g.restore(); }); return lay(c, 0.3, 0.35, 0, 0, 0.13, 113, { px: 0.5, py: 0 }); })();
  AC.star = []; const stc = paintStar(R); for (let i = 0; i < 6; i++) AC.star.push(lay(stc, 0.12, 0.12, 0, 0, 0.8, 152));
  const sq = paintSquirrelParts(R), SQ = { g: new T.Group() }; scene.add(SQ.g);
  SQ.tail = lay(sq.tail, 0.36, 0.53, -0.1, 0.13, 0, 110, { px: 0.17, py: 0.04, parent: SQ.g });
  SQ.leg = lay(sq.leg, 0.08, 0.12, 0.02, 0.17, 0, 112, { px: 0.5, py: 0.9, parent: SQ.g }); SQ.leg2 = lay(sq.leg, 0.08, 0.12, -0.12, 0.17, 0, 110, { px: 0.5, py: 0.9, parent: SQ.g });
  SQ.body = lay(sq.body, 0.38, 0.28, 0, 0.17, 0, 111, { px: 0.5, py: 0.5, parent: SQ.g });
  SQ.head = lay(sq.head, 0.26, 0.24, 0.17, 0.34, 0, 113, { px: 0.4, py: 0.3, parent: SQ.g });
  SQ.acorn = lay(AC.acorn.userData.tx.image, 0.12, 0.13, 0.31, 0.3, 0, 114, { parent: SQ.g }); AC.sq = SQ;
  const bd = paintBirdParts(R); AC.birds = [0, 1, 2].map(() => { const B = { g: new T.Group() }; scene.add(B.g); B.body = lay(bd.body, 0.5, 0.32, 0, 0, 0, 80, { parent: B.g }); B.wing = lay(bd.wing, 0.34, 0.26, 0.04, 0.03, 0, 81, { px: 0.88, py: 0.5, parent: B.g }); return B; });
}

// ============================================================ build once
export function khoiTao(api) {
  T = api.THREE; A = api;
  scene = new T.Scene(); cam = new T.PerspectiveCamera(38, api.W / api.H, 0.05, 200); api.renderer.setClearColor(0xfff1cf, 1);
  buildWorld(); buildActors();
  const R = api.rng('paper'), c = mk(1080, 1920), g = c.getContext('2d');              // overlay: paper fibres + warm vignette (drawn over everything)
  for (let i = 0; i < 9000; i++) { g.globalAlpha = 0.04 + R() * 0.06; g.fillStyle = R() < 0.5 ? '#fffdf5' : '#c9b48a'; g.fillRect(R() * 1080, R() * 1920, 1 + R() * 2, 1 + R() * 2); }
  for (let i = 0; i < 260; i++) { const x = R() * 1080, y = R() * 1920, a = R() * 3.14; g.globalAlpha = 0.07; g.strokeStyle = '#a99468'; g.lineWidth = 1; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * 26, y + Math.sin(a) * 26); g.stroke(); }
  const v = g.createRadialGradient(540, 900, 480, 540, 960, 1250); v.addColorStop(0, 'rgba(255,240,200,0)'); v.addColorStop(1, 'rgba(190,150,90,0.26)'); g.globalAlpha = 1; g.fillStyle = v; g.fillRect(0, 0, 1080, 1920);
  W0.paper = c; W0.hopBox = [];
}

// ============================================================ SHOTS (edit these for a new topic)
const ALL = () => [AC.kid.g, AC.seed, AC.soil, AC.wet, AC.root, AC.worm, AC.rainCloud, AC.stem, AC.sunBeams, AC.big, AC.bigShadow, AC.sq.g, AC.acorn, AC.mound, AC.miniSprout];
function hideAll() {
  ALL().forEach(o => o.visible = false); AC.handSeed.visible = false; AC.drops.forEach(o => o.visible = false); AC.cot.forEach(o => o.visible = false); AC.leaves.forEach(o => o.visible = false);
  AC.forest.forEach(o => o.visible = false); AC.sam.forEach(o => o.visible = false); AC.star.forEach(o => o.visible = false); AC.birds.forEach(b => b.g.visible = false);
}
function sparkle(i, x, y, u, size = 1) { const s = AC.star[i]; s.visible = u > 0 && u < 1; s.position.set(x, y, 0.8); s.scale.setScalar(size * Math.sin(u * Math.PI)); s.rotation.z = u * 3; }
function focus(x0, y0, x1, y1, z = 0) { const a = px3(x0, y0, z), b = px3(x1, y1, z); W0.hopBox = [[Math.min(a[0], b[0]), Math.min(a[1], b[1]), Math.max(a[0], b[0]), Math.max(a[1], b[1])]]; }
function bubble(tc, hand, u) {                                    // the magnifier bubble (seed -> forest) joined to the hand by three dots
  const g = A.ctx, cx = 800, cy = 560, r = 215 * A.ease.outBack(A.clamp(u));
  if (r < 6) return; const h = px3(hand[0], hand[1], hand[2]);
  for (let i = 1; i <= 3; i++) { const k = i / 4.2, x = A.lerp(h[0], cx, k), y = A.lerp(h[1], cy, k) + 18 * Math.sin(k * 3), rr0 = 8 + i * 6; g.beginPath(); g.arc(x, y, rr0, 0, 7); g.fillStyle = CREAM; g.fill(); g.lineWidth = 4; g.strokeStyle = INK; g.stroke(); }
  g.save(); g.shadowColor = 'rgba(60,40,80,0.3)'; g.shadowBlur = 22; g.shadowOffsetY = 8; g.beginPath(); g.arc(cx, cy, r, 0, 7); g.fillStyle = '#e8f6ff'; g.fill(); g.restore();
  g.save(); g.beginPath(); g.arc(cx, cy, r - 5, 0, 7); g.clip();
  const gr = g.createLinearGradient(0, cy - r, 0, cy + r); gr.addColorStop(0, '#bfe6f6'); gr.addColorStop(1, '#fff1cf'); g.fillStyle = gr; g.fillRect(cx - r, cy - r, 2 * r, 2 * r);
  const k = A.clamp((tc - A.dur * 0.55) / (A.dur * 0.2)), s = r / 215;                        // 0 = seed, 1 = forest picture
  g.globalAlpha = 1 - k; g.drawImage(AC.seedC, cx - 110 * s, cy - 120 * s, 220 * s, 220 * s);
  g.globalAlpha = k; g.fillStyle = P.hillMid2; g.beginPath(); g.ellipse(cx, cy + 190 * s, 260 * s, 110 * s, 0, 0, 7); g.fill();
  [[-100, 0.8, 2], [-20, 1, 1], [90, 0.9, 3], [-150, 0.55, 4], [150, 0.5, 5]].forEach(([dx, sc, ti]) => { const im = AC.treeTex[ti].width ? AC.treeTex[ti] : null; if (im) g.drawImage(im, cx + dx * s - 80 * sc * s, cy - 190 * sc * s + 100 * s, 160 * sc * s, 233 * sc * s); });
  g.restore(); g.beginPath(); g.arc(cx, cy, r - 2, 0, 7); g.lineWidth = 9; g.strokeStyle = '#d9a441'; g.stroke(); g.lineWidth = 4; g.strokeStyle = INK; g.beginPath(); g.arc(cx, cy, r + 3, 0, 7); g.stroke();
}
function rain(tc, t0, x0, x1, yTop, yEnd, n = 14) {                // raindrops fall from the little cloud and soak into the soil
  AC.drops.forEach((d, i) => {
    const per = 1.1, ph = ((tc - t0 - i * 0.085) % per + per) % per, u = ph / per, on = tc > t0 + i * 0.085;
    d.visible = on; d.position.set(A.lerp(x0, x1, (i * 0.37) % 1), A.lerp(yTop, yEnd, u * u), 0.7); d.scale.set(1, 1 - 0.3 * u, 1); d.material.opacity = A.clamp((1 - u) * 3);
  });
}

const SHOTS = {
  // 1. hook: the kid walks in holding a tiny seed; a bubble shows it big, then turns into a forest
  seed_hook(tc, api) {
    camMove([-0.55, 0.6, 8.6], [0.4, 0.6, 7.7], tc / api.dur);
    const walkT = Math.min(tc, 2.5), x = api.lerp(-1.35, -0.55, api.ease.out(walkT / 2.5)), moving = tc < 2.5;
    const holdUp = 2.5 + 0.12 * Math.sin(tc * 2.2);
    poseKid(x, { walk: moving ? walkT * 5.2 : null, aR: holdUp, aL: moving ? undefined : 0.12, head: -0.06 });
    AC.handSeed.visible = true;
    const hand = new T.Vector3(); AC.kid.seedSpot.getWorldPosition(hand);
    bubble(tc, [hand.x, hand.y, hand.z], (tc - 0.25) / 0.7);
    drawBubbleLabel(tc, api);
    focus(x - 0.5, 0, x + 0.5, 1.9);
  },
  // 2. the seed lands in soil, rain soaks in, the seed swells and a root grows down
  underground(tc, api) {
    camMove([0.0, -0.3, 7.7], [0.15, -0.35, 7.2], tc / api.dur);
    const tDrop = cue('drop', 0.9), tRain = cue('rain', 2.4), tRoot = cue('root', 4.4);
    AC.soil.visible = AC.seed.visible = AC.worm.visible = true;
    const fall = api.ease.in(win(tc, tDrop - 0.8, tDrop + 0.5)), y = api.lerp(1.6, -0.05, fall);
    AC.seed.visible = tc >= 0.15; AC.seed.position.set(0.0, y, 0.6); AC.seed.rotation.z = (1 - fall) * 1.2;
    const swell = api.ease.inOut(win(tc, tRain + 0.4, tRoot)); AC.seed.scale.setScalar(1 + 0.35 * swell + 0.04 * Math.sin(tc * 9) * swell);
    const rootDur = Math.max(1.8, api.dur - tRoot - 0.7), rootP = win(tc, tRoot, tRoot + rootDur);
    if (rootP > 0) { AC.seed.material.map = AC.seed.userData.openTx || (AC.seed.userData.openTx = Object.assign(new T.CanvasTexture(AC.seedOpenC), { colorSpace: T.SRGBColorSpace })); AC.seed.material.needsUpdate = true; }
    else if (AC.seed.userData.openTx) { AC.seed.material.map = AC.seed.userData.tx; AC.seed.material.needsUpdate = true; }
    AC.rainCloud.visible = tc > tRain - 0.5 && tc < tRoot + 0.6; AC.rainCloud.position.set(-0.15 + 0.05 * Math.sin(tc), 1.5, 0.6); AC.rainCloud.material.opacity = api.clamp((tc - tRain + 0.5) / 0.5) * api.clamp((tRoot + 0.6 - tc) / 0.5);
    if (tc > tRain - 0.1 && tc < tRoot + 0.2) rain(tc, tRain, -0.5, 0.25, 1.15, -0.05);
    AC.wet.visible = tc > tRain + 0.3; AC.wet.material.opacity = api.clamp((tc - tRain - 0.3) / 1.2) * 0.9; AC.wet.position.set(0, -0.08, 0.45);
    if (rootP > 0) { AC.root.visible = true; paintRoots(AC.rootG, rootP); AC.root.userData.tx.needsUpdate = true; AC.root.position.set(0, -0.14, 0.5); }
    paintWorm(AC.wormG, tc); AC.worm.userData.tx.needsUpdate = true; AC.worm.position.set(0.55 + 0.05 * Math.sin(tc * 0.8), -1.15, 0.5);
    label(L(0), 0.62, 0.3, 0.6, { pop: win(tc, tDrop + 0.7, tDrop + 1.1), to: [0.05, -0.05, 0.6] });
    label(L(1), -0.55, 0.85, 0.6, { pop: win(tc, tRain + 0.2, tRain + 0.6), rot: 2 });
    label(L(2), -0.55, -0.85, 0.6, { pop: win(tc, tRoot + rootDur * 0.55, tRoot + rootDur * 0.55 + 0.4), to: [-0.12, -0.7, 0.6], rot: 2 });
    sparkle(0, 0.2, -0.1, win(tc, tRoot + rootDur - 0.3, tRoot + rootDur + 0.5), 1.1);
    focus(-0.7, 0.2, 0.7, -1.05, 0.5);
  },
  // 3. the camera rises with the shoot: stem pushes up through the ground, first leaves open toward the sun
  sprout(tc, api) {
    camMove([0.1, -0.2, 7.6], [0.0, 0.85, 7.9], api.ease.inOut(tc / api.dur));
    const tLeaves = cue('leaves', 3.4), tLight = cue('light', 4.2);
    AC.soil.visible = AC.seed.visible = AC.root.visible = AC.stem.visible = true;
    AC.seed.material.map = AC.seed.userData.openTx || (AC.seed.userData.openTx = Object.assign(new T.CanvasTexture(AC.seedOpenC), { colorSpace: T.SRGBColorSpace }));
    AC.seed.position.set(0, -0.05, 0.6); AC.seed.scale.setScalar(1.3); AC.seed.rotation.z = 0;
    paintRoots(AC.rootG, 1); AC.root.userData.tx.needsUpdate = true; AC.root.position.set(0, -0.14, 0.5);
    const grow = api.ease.out(win(tc, 0.3, 3.6)), H = 1.4 * grow, lean = -0.07 * api.ease.inOut(win(tc, tLight, tLight + 1.5));
    AC.stem.position.set(0, -0.05, 0.55); AC.stem.scale.set(1, Math.max(0.01, H / 0.6), 1); AC.stem.rotation.z = lean;
    const top = [Math.sin(-lean) * H, -0.05 + Math.cos(lean) * H];
    const open = api.ease.outBack(win(tc, tLeaves, tLeaves + 1.0)), ang = api.lerp(1.45, 0.3, open), sz = 0.6 + 0.4 * open;
    AC.cot.forEach((m, i) => { m.visible = grow > 0.4; m.position.set(top[0], top[1] - 0.02, 0.58); m.scale.set(i ? -sz : sz, sz, 1); m.rotation.z = i ? -ang : ang; });
    const open2 = api.ease.outBack(win(tc, tLeaves + 1.4, tLeaves + 2.4));
    AC.leaves.forEach((m, i) => { const side = i % 2 ? -1 : 1, h = H * (i < 2 ? 0.5 : 0.72), sg = 0.1 + open2 * 0.9;
      m.visible = open2 > 0.01 && grow > 0.9; m.position.set(-Math.sin(lean) * h, -0.05 + Math.cos(lean) * h, 0.57); m.scale.set(side * sg, sg, 1); m.rotation.z = side * 0.5; });
    AC.sunBeams.visible = tc > tLight - 0.2; AC.sunBeams.material.opacity = api.clamp((tc - tLight + 0.2) / 0.6) * (0.75 + 0.25 * Math.sin(tc * 3));
    const bx = 1.5, by = 4.2, dx = top[0] - bx, dy = top[1] + 0.2 - by; AC.sunBeams.position.set(bx, by, 0.3); AC.sunBeams.scale.set(1, Math.hypot(dx, dy) / 2.6, 1); AC.sunBeams.rotation.z = Math.atan2(dx, -dy);
    label(L(0), 0.95, 0.0, 0.6, { pop: win(tc, 2.1, 2.5), to: [0.0, 0.45, 0.55] });
    label(L(1), -0.8, top[1] + 0.2, 0.6, { pop: win(tc, tLeaves + 0.9, tLeaves + 1.3), to: [top[0] - 0.14, top[1] + 0.05, 0.58], rot: 2 });
    label(L(2), 0.82, 2.65, 0.6, { pop: win(tc, tLight, tLight + 0.4), rot: -3 });
    focus(-0.5, 0.1, 0.5, top[1] + 0.35, 0.57);
  },
  // 4. time-lapse: sapling to big tree beside the kid, year labels, clouds racing
  years_pass(tc, api) {
    camMove([-0.05, 0.75, 8.6], [0.0, 1.1, 8.1], tc / api.dur);
    AC.big.visible = AC.bigShadow.visible = true;
    const g = api.ease.inOut(win(tc, 0.5, api.dur - 1.2)), s = 0.1 + 0.8 * g;
    AC.big.position.set(0.55, 0, 0); AC.big.scale.set(s, s, 1); AC.big.rotation.z = 0.012 * Math.sin(tc * 1.7) * g; AC.bigShadow.position.set(0.55, 0.02, 0); AC.bigShadow.scale.set(0.3 + 0.7 * g, 1, 1);
    poseKid(-0.82, { walk: null, aR: 0.15 + 1.9 * api.ease.inOut(win(tc, 2.2, 3.4)), aL: 0.1, head: 0.2 * api.ease.inOut(win(tc, 1.8, 3)) });
    W0.clouds.forEach((c, i) => { c.position.x += tc * 0.5 * (1 + i * 0.2); });
    label(L(0), 0.55, 0.95, 0.5, { pop: win(tc, 0.2, 0.6) * (1 - win(tc, 2.0, 2.2)), rot: -3 });
    label(L(1), 0.55, 1.9, 0.5, { pop: win(tc, 2.2, 2.6) * (1 - win(tc, 4.0, 4.2)), rot: 2 });
    label(L(2), 0.55, 3.0, 0.5, { pop: win(tc, 4.2, 4.6), rot: -2 });
    focus(-1.3, 0, 1.45, 0.35 + 2.7 * g, 0);
  },
  // 5. the tree scatters winged seeds on the wind; a squirrel buries an acorn and forgets it: a sprout pops out
  seeds_travel(tc, api) {
    camMove([-0.4, 0.8, 8.4], [0.05, 0.8, 8.0], tc / api.dur);
    const tSeeds = cue('seeds', 0.6), tSq = cue('squirrels', 3.0);
    AC.big.visible = AC.bigShadow.visible = true; AC.big.scale.set(0.82, 0.82, 1); AC.big.position.set(-0.55, 0, -0.2); AC.big.rotation.z = 0.01 * Math.sin(tc * 1.5); AC.bigShadow.position.set(-0.55, 0.02, -0.2); AC.bigShadow.scale.set(1, 1, 1);
    const R = api.rng('sam'); AC.sam.forEach((s, i) => {
      const r1 = R(), r2 = R(), t0 = tSeeds - 0.7 + i * 0.3, u = tc - t0; s.visible = u > 0;
      const wind = 0.55 + r2 * 0.5, fallv = 0.5 + r1 * 0.2, ground = 0.04 + r1 * 0.1, x0 = -0.55 + (r1 - 0.5) * 1.3, y0 = 2.25 + r2 * 0.4;
      const y = Math.max(ground, y0 - fallv * u - 0.2 * Math.sin(u * 2)), air = y > ground + 0.001;
      s.position.set(x0 + wind * Math.min(u, (y0 - ground) / fallv) * 0.9 + 0.2 * Math.sin(u * 3), y, 0.1);
      s.scale.set(air ? 0.3 + 0.7 * Math.abs(Math.cos(u * 11 + i)) : 1, air ? 1 : 0.4, 1); s.rotation.z = air ? 0.4 * Math.sin(u * 4) : 1.1 + i * 0.5;
    });
    const wp = win(tc, tSeeds + 0.4, tSeeds + 1.2) * (1 - win(tc, tSeeds + 3.0, tSeeds + 3.6)), g = api.ctx;
    if (wp > 0) { g.save(); g.globalAlpha = wp * 0.75; g.strokeStyle = INK; g.lineWidth = 5; g.lineCap = 'round'; for (let k = 0; k < 3; k++) { const y0 = 420 + k * 90, sh = (tc * 220 + k * 140) % 700; g.beginPath(); g.moveTo(80 + sh, y0); g.bezierCurveTo(200 + sh, y0 - 30, 280 + sh, y0 + 40, 400 + sh, y0 + 4); g.bezierCurveTo(440 + sh, y0 - 10, 470 + sh, y0 + 14, 450 + sh, y0 + 26); g.stroke(); } g.restore(); }
    const SQ = AC.sq, uq = tc - tSq, arrive = 1.4, xq = uq < 0 ? 3.2 : api.lerp(3.0, 0.95, api.ease.out(win(uq, 0, arrive)));
    SQ.g.visible = uq > -0.01 && win(uq, 7, 8) < 1; const hop = uq < arrive ? Math.abs(Math.sin(uq * 9)) * 0.1 : 0, dig = uq > arrive && uq < arrive + 0.9 ? Math.abs(Math.sin((uq - arrive) * 11)) : 0;
    const away = win(uq, arrive + 1.5, arrive + 2.5), xs = xq + away * 2.6;
    SQ.g.position.set(xs, hop, 0.05); SQ.g.scale.set(away > 0 ? 1.5 : -1.5, 1.5, 1); SQ.tail.rotation.z = 0.25 * Math.sin(uq * 6) + 0.2; SQ.head.rotation.z = dig * -0.7; SQ.body.rotation.z = dig * -0.1;
    SQ.leg.rotation.z = uq < arrive ? Math.sin(uq * 9) * 0.7 : 0; SQ.leg2.rotation.z = uq < arrive ? -Math.sin(uq * 9) * 0.7 : 0;
    const placed = uq > arrive + 0.3; SQ.acorn.visible = !placed;
    AC.mound.visible = uq > arrive + 0.7; AC.mound.position.set(0.5, 0.0, 0.1); AC.mound.scale.setScalar(api.ease.outBack(win(uq, arrive + 0.7, arrive + 1.1)));
    AC.acorn.visible = uq > arrive + 0.3 && uq < arrive + 0.7; AC.acorn.position.set(0.5, 0.2 - 0.18 * win(uq, arrive + 0.3, arrive + 0.7), 0.12);
    AC.miniSprout.visible = uq > arrive + 1.7; AC.miniSprout.position.set(0.5, 0.1, 0.13); AC.miniSprout.scale.setScalar(api.ease.outBack(win(uq, arrive + 1.7, arrive + 2.3)));
    sparkle(1, 0.5, 0.5, win(uq, arrive + 1.8, arrive + 2.7), 1.4);
    label(L(0), -0.55, 2.95, 0.5, { pop: win(tc, tSeeds, tSeeds + 0.4), rot: -3 });
    label(L(1), 0.1, 1.5, 0.5, { pop: win(tc, tSeeds + 0.8, tSeeds + 1.2) * (1 - win(tc, tSeeds + 3.0, tSeeds + 3.4)), rot: 2 });
    label(L(2), 1.1, 0.95, 0.5, { pop: win(uq, arrive + 0.3, arrive + 0.7) * (1 - win(uq, arrive + 1.4, arrive + 1.7)), rot: 2 });
    label(L(3), 0.3, 1.0, 0.5, { pop: win(uq, arrive + 1.8, arrive + 2.2), to: [0.5, 0.3, 0.13], rot: -2 });
    focus(-1.3, 0, 0.6, 2.7, 0);
  },
  // 6. wide view: trees pop up row by row until a forest fills the hills; the kid waves; birds fly over
  forest_final(tc, api) {
    camMove([-1.3, 0.95, 9.3], [1.55, 1.05, 8.5], tc / api.dur);
    AC.big.visible = AC.bigShadow.visible = true; AC.big.scale.set(0.95, 0.95, 1); AC.big.position.set(-2.4, 0, 0); AC.bigShadow.position.set(-2.4, 0.02, 0); AC.bigShadow.scale.set(1, 1, 1);
    AC.miniSprout.visible = true; AC.miniSprout.position.set(-1.0, 0.08, 0.13); AC.miniSprout.scale.setScalar(1);
    AC.forest.forEach(m => { const d = m.userData, u = api.ease.outBack(win(tc, d.t0, d.t0 + 0.9)); m.visible = u > 0.01; m.position.x = d.x; m.scale.set(d.s * u, d.s * u, 1); m.rotation.z = 0.012 * Math.sin(tc * 1.3 + d.x); });
    AC.birds.forEach((b, i) => { const u = (tc * 0.16 + i * 0.37) % 1.4; b.g.visible = tc > 1.2; b.g.position.set(-3.5 + u * 8, 3.3 + i * 0.45 + 0.1 * Math.sin(tc * 2 + i), 0); b.g.scale.setScalar(0.8); b.wing.rotation.z = 0.9 * Math.sin(tc * 14 + i * 2); });
    const wave = win(tc, 3.6, 4.2);
    poseKid(1.95, { walk: null, aR: 2.3 + 0.35 * Math.sin(tc * 7) * wave, aL: 0.1, head: 0.05 * Math.sin(tc * 3) }); if (tc < api.dur - 3.2) AC.kid.g.visible = false; else AC.kid.g.scale.multiplyScalar(api.ease.outBack(win(tc, api.dur - 3.2, api.dur - 2.5)) + 1e-3);
    label(L(0), -1.0, 1.05, 0.5, { pop: win(tc, 0.5, 0.9) * (1 - win(tc, 3.4, 3.7)), to: [-1.0, 0.3, 0.13], rot: -3 });
    label(L(1), 0.4, 3.4, 0.5, { pop: win(tc, 4.6, 5.0), rot: 2, size: 52 });
    focus(1.55, 0, 2.35, 1.8, 0);
  },
};
const ORDER = ['seed_hook', 'underground', 'sprout', 'years_pass', 'seeds_travel', 'forest_final'];
function drawBubbleLabel(tc, api) {                                // caption under the bubble: "tiny seed" -> "a whole forest?"
  const k = api.clamp((tc - api.dur * 0.55) / (api.dur * 0.2)), g = api.ctx;
  if (tc < 0.9) return;
  const a = api.clamp((tc - 0.9) / 0.4);
  const draw = (txt, al) => { if (!txt || al <= 0.01) return; g.save(); g.globalAlpha = al * a; g.font = '400 54px ' + api.fontHand; const w = g.measureText(txt).width + 70; g.translate(800, 835); g.rotate(-0.03); g.beginPath(); g.roundRect(-w / 2, -38, w, 76, 16); g.fillStyle = CREAM; g.fill(); g.lineWidth = 5; g.strokeStyle = INK; g.stroke(); g.fillStyle = INK; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 0, 4); g.restore(); };
  draw(L(0), 1 - k); draw(L(1), k);
}

// ============================================================ every frame
export function ve(t, api) {
  A = api; const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  hideAll(); W0.hopBox = [];
  W0.clouds.forEach(c => { c.position.x = c.userData.x0 + t * c.userData.v; }); W0.rays.rotation.z = -t * 0.12;
  f(api.tCanh, api);
  const cx = cam.position.x, cy = cam.position.y;
  W0.fgR.position.set(cx * 0.45 + W0.fgR.userData.base[0], cy + W0.fgR.userData.base[1], 3); W0.fgR.rotation.z = 0.025 * Math.sin(t * 0.9);
  W0.fgL.position.set(cx * 0.45 + W0.fgL.userData.base[0], cy + W0.fgL.userData.base[1] + 0.05, 3); W0.fgL.rotation.z = -0.025 * Math.sin(t * 0.8 + 1);
  W0.fgR.visible = name !== 'underground' && name !== 'seed_hook'; W0.fgL.visible = name !== 'underground';
  api.renderer.render(scene, cam);
  const g = api.ctx;                                                // light shafts + paper fibres on top, then the page-turn cut
  g.save(); g.globalCompositeOperation = 'source-over';
  for (let k = 0; k < 3; k++) { const x0 = 420 + k * 260 + 40 * Math.sin(t * 0.3 + k), gr = g.createLinearGradient(x0, 0, x0 - 420, 1100); gr.addColorStop(0, 'rgba(255,240,170,0.17)'); gr.addColorStop(1, 'rgba(255,240,170,0)'); g.fillStyle = gr; g.beginPath(); g.moveTo(x0, 0); g.lineTo(x0 + 110, 0); g.lineTo(x0 - 330, 1100); g.lineTo(x0 - 520, 1100); g.closePath(); g.fill(); }
  g.drawImage(W0.paper, 0, 0); g.restore();
  pageTurn(api.tCanh);
}

// boxes of the main subject for the checker (cut by the frame edge, subtitle over it)
export function hop(t, api) { return W0.hopBox || []; }
