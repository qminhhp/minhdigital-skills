// rubber-hose: 1930s-style "rubber hose" cartoon on canvas 2D. Noodle limbs with no joints, white mitts, pie-cut eyes,
// thick ink lines that boil (re-jitter 15 times a second), everything bounces on a 120 bpm beat, bright pastel colour,
// light film grain + vignette + scratches, a vintage title plate with bouncing letters, iris wipes between scenes.
// Sample topic: "Why does bread rise?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS block (jitter, hose, mitt, shoe, pie eye, mouth, ribbon label, background, grain, iris).
//   - Keep or re-skin the two characters in the WORLD block: loaf() is the host (swap the body path for a kettle, a bulb...),
//     yeast() is a small round helper. Props (bowl, dough, oven, slice) are small functions: copy one for a new prop.
//   - Each scene of kich-ban.json names a "shot"; SHOTS below draws it at scene time tc. Every word shown in the picture
//     comes from the scene's "labels"; "sync" holds the spoken words that trigger a pop-in (so a translation only edits JSON).
//   - The picture must be a function of t only: no random calls, no clock, no timers. Use hs(n) (hash noise) or api.rng(seed).

export const options = { subtitleStyle: 'pop', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
const INK = '#17120f', CREAM = '#fff3cf', RED = '#ef4b30', YEL = '#ffd23f', BLUE = '#58b8e6', MINT = '#7fd8a6', PINK = '#ff9db8';
const TAU = Math.PI * 2, GROUND = 1180;
let A, g, FR = 0, GRAINS = [], VIG = null;

const hs = (n) => { const s = Math.sin(n * 12.9898 + 78.233) * 43758.5453; return s - Math.floor(s); };      // hash noise 0..1
const jit = (seed, amt) => [(hs(seed + FR * 7.13) - 0.5) * 2 * amt, (hs(seed + 99.1 + FR * 3.7) - 0.5) * 2 * amt];  // boiling line wobble
const rr = (x, y, w, h, r) => { g.beginPath(); g.roundRect(x, y, w, h, r); };

// rubber hose: an S-shaped noodle from a to b, thick ink, no joints. Returns the angle of its end (for the mitt).
function hose(a, b, bend, w, seed = 0, col = INK) {
  const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy) || 1, nx = -dy / L, ny = dx / L, j1 = jit(seed, 2.2), j2 = jit(seed + 5, 2.2);
  const c1 = [a[0] + dx * 0.33 + nx * bend + j1[0], a[1] + dy * 0.33 + ny * bend + j1[1]], c2 = [a[0] + dx * 0.66 - nx * bend + j2[0], a[1] + dy * 0.66 - ny * bend + j2[1]];
  g.lineCap = 'round'; g.lineWidth = w; g.strokeStyle = col; g.beginPath(); g.moveTo(a[0], a[1]); g.bezierCurveTo(c1[0], c1[1], c2[0], c2[1], b[0], b[1]); g.stroke();
  return Math.atan2(b[1] - c2[1], b[0] - c2[0]);
}
// white mitt (three finger lines, a thumb, a cuff); pointing = one long index finger
function mitt(p, ang, s = 1, pointing = false) {
  g.save(); g.translate(p[0], p[1]); g.rotate(ang); g.scale(s, s); g.lineWidth = 6; g.strokeStyle = INK; g.fillStyle = '#f8f4ea'; g.lineJoin = 'round'; g.lineCap = 'round';
  if (pointing) { g.beginPath(); g.ellipse(46, -2, 28, 10, 0, 0, TAU); g.fill(); g.stroke(); }
  g.beginPath(); g.ellipse(6, -26, 11, 17, -0.5, 0, TAU); g.fill(); g.stroke();
  g.beginPath(); g.ellipse(14, 0, 30, 26, 0, 0, TAU); g.fill(); g.stroke();
  if (!pointing) { g.lineWidth = 5; for (const k of [-1, 0, 1]) { g.beginPath(); g.moveTo(30, k * 11); g.lineTo(42, k * 11); g.stroke(); } }
  g.lineWidth = 6; g.beginPath(); g.roundRect(-20, -19, 15, 38, 6); g.fill(); g.stroke();
  g.restore();
}
function shoe(p, dir = 1, s = 1, col = RED) {                    // p = the ground point under the ankle
  g.save(); g.translate(p[0], p[1]); g.scale(dir * s, s); g.lineWidth = 7; g.strokeStyle = INK; g.lineJoin = 'round';
  g.fillStyle = '#f8f4ea'; g.beginPath(); g.roundRect(-15, -58, 30, 36, 9); g.fill(); g.stroke();
  g.fillStyle = col; g.beginPath(); g.ellipse(14, -15, 52, 26, 0, 0, TAU); g.fill(); g.stroke();
  g.fillStyle = 'rgba(255,255,255,0.55)'; g.beginPath(); g.ellipse(24, -25, 22, 7, -0.1, 0, TAU); g.fill(); g.restore();
}
function pieEye(x, y, rx, ry, lk, blink) {                         // white eye, black pupil with a pie slice cut out
  g.save(); g.translate(x, y); g.strokeStyle = INK; g.lineCap = 'round';
  if (blink) { g.lineWidth = 7; g.beginPath(); g.arc(0, -rx * 0.3, rx * 0.8, 0.15 * Math.PI, 0.85 * Math.PI); g.stroke(); g.restore(); return; }
  g.lineWidth = 6; g.fillStyle = '#f8f4ea'; g.beginPath(); g.ellipse(0, 0, rx, ry, 0, 0, TAU); g.fill(); g.stroke();
  const px = lk[0] * rx * 0.3, py = lk[1] * ry * 0.3, pr = rx * 0.5;
  g.fillStyle = INK; g.beginPath(); g.arc(px, py, pr, 0, TAU); g.fill();
  g.fillStyle = '#f8f4ea'; g.beginPath(); g.moveTo(px, py); g.arc(px, py, pr * 1.06, -0.95, -0.15); g.closePath(); g.fill(); g.restore();
}
function mouth(x, y, w, open) {                                   // wide cartoon smile; open 0..1 makes it a big happy hole with a tongue
  const d = 26 + 62 * open; g.save(); g.translate(x, y); g.lineWidth = 6; g.strokeStyle = INK; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(-w / 2, 0); g.quadraticCurveTo(0, 12, w / 2, 0); g.bezierCurveTo(w * 0.46, d * 1.25, -w * 0.46, d * 1.25, -w / 2, 0); g.closePath();
  g.fillStyle = '#3a0f10'; g.fill(); g.save(); g.clip(); g.fillStyle = '#ff7f96'; g.beginPath(); g.ellipse(0, d * 0.92, w * 0.26, d * 0.36, 0, 0, TAU); g.fill(); g.restore(); g.stroke(); g.restore();
}
function blobPath(cx, cy, rx, ry, seed, wob = 0.07, n = 16) {     // wobbly closed outline (dough, clouds), smooth through midpoints
  const P = [];
  for (let i = 0; i < n; i++) { const a = i / n * TAU, k = 1 + (hs(seed + i * 3.1) - 0.5) * 2 * wob; P.push([cx + Math.cos(a) * rx * k, cy + Math.sin(a) * ry * k]); }
  g.beginPath(); const m0 = [(P[n - 1][0] + P[0][0]) / 2, (P[n - 1][1] + P[0][1]) / 2]; g.moveTo(m0[0], m0[1]);
  for (let i = 0; i < n; i++) { const q = P[i], r = P[(i + 1) % n]; g.quadraticCurveTo(q[0], q[1], (q[0] + r[0]) / 2, (q[1] + r[1]) / 2); }
  g.closePath();
}
function star(cx, cy, r, rot = 0, n = 5, k = 0.45) { g.beginPath(); for (let i = 0; i < n * 2; i++) { const a = rot - Math.PI / 2 + i * Math.PI / n, rad = i % 2 ? r * k : r; g.lineTo(cx + Math.cos(a) * rad, cy + Math.sin(a) * rad); } g.closePath(); }

// ribbon label: cream banner, ink outline, offset ink shadow, bold lettering that shrinks to fit. pop 0..1 = pop-in.
function ribbon(str, x, y, o = {}) {
  const pop = o.pop === undefined ? 1 : o.pop; if (!str || pop <= 0) return;
  let size = o.size || 56; g.font = '900 ' + size + 'px ' + A.font; let w = g.measureText(str).width + 76; const maxW = o.maxW || 960;
  if (w > maxW) { size = Math.max(40, Math.floor(size * (maxW - 76) / (w - 76))); g.font = '900 ' + size + 'px ' + A.font; w = g.measureText(str).width + 76; }
  const h = size + 48, sc = 0.2 + 0.8 * A.ease.outBack(pop), bob = Math.sin(A.t * 5 + (o.seed || 0)) * 6;
  g.save(); g.translate(x, y + bob); g.rotate((o.rot === undefined ? -2 : o.rot) * Math.PI / 180); g.scale(sc, sc); g.lineJoin = 'round';
  g.fillStyle = INK; rr(-w / 2 + 9, -h / 2 + 11, w, h, 26); g.fill();
  g.fillStyle = o.bg || CREAM; g.strokeStyle = INK; g.lineWidth = 8; rr(-w / 2, -h / 2, w, h, 26); g.fill(); g.stroke();
  g.strokeStyle = o.line || RED; g.lineWidth = 3; rr(-w / 2 + 11, -h / 2 + 11, w - 22, h - 22, 18); g.stroke();
  g.fillStyle = o.color || INK; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(str, 0, 4); g.restore();
}
// vintage title plate: double border, bouncing letters with an ink drop-shadow. lines = ['WHY DOES', 'BREAD RISE?']
function titlePlate(lines, x, y, t, pop) {
  const size = 118, W0 = 960, h = lines.length * size * 1.05 + 90, sc = 0.9 + 0.1 * A.ease.outBack(pop);
  g.save(); g.translate(x, y); g.scale(sc, sc); g.lineJoin = 'round';
  g.fillStyle = INK; rr(-W0 / 2 + 12, -h / 2 + 14, W0, h, 46); g.fill();
  g.fillStyle = CREAM; g.strokeStyle = INK; g.lineWidth = 10; rr(-W0 / 2, -h / 2, W0, h, 46); g.fill(); g.stroke();
  g.strokeStyle = RED; g.lineWidth = 5; rr(-W0 / 2 + 16, -h / 2 + 16, W0 - 32, h - 32, 32); g.stroke();
  for (const [sx, sy] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) { g.fillStyle = YEL; g.lineWidth = 4; g.strokeStyle = INK; star(sx * (W0 / 2 - 44), sy * (h / 2 - 44), 22, 0.3 * Math.sin(t * 2)); g.fill(); g.stroke(); }
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineWidth = 16;
  lines.forEach((ln, li) => {
    let fs = size; g.font = '900 ' + fs + 'px ' + A.font; const tw = g.measureText(ln).width; if (tw > W0 - 120) { fs = Math.floor(fs * (W0 - 120) / tw); g.font = '900 ' + fs + 'px ' + A.font; }
    const chars = Array.from(ln), ws = chars.map(c => g.measureText(c).width), tot = ws.reduce((a, b) => a + b, 0); let cx0 = -tot / 2; const cy = (li - (lines.length - 1) / 2) * size * 1.05;
    chars.forEach((c, i) => {
      const ph = t * 6 - i * 0.55 - li * 1.2, by = -Math.max(0, Math.sin(ph)) * 16, rot = Math.sin(ph * 0.5) * 0.06, px = cx0 + ws[i] / 2;
      g.save(); g.translate(px, cy + by); g.rotate(rot); g.scale(1 + 0.04 * Math.sin(ph), 1 - 0.05 * Math.sin(ph));
      g.fillStyle = INK; g.strokeStyle = INK; g.fillText(c, 7, 9); g.strokeText(c, 0, 0);
      g.fillStyle = li % 2 ? RED : '#e8791f'; g.fillText(c, 0, 0); g.restore(); cx0 += ws[i];
    });
  });
  g.restore();
}
function sunburst(cx, cy, rot, c1, c2, n = 18) {                    // two-tone rays across the whole frame
  g.fillStyle = c1; g.fillRect(0, 0, A.W, A.H); g.fillStyle = c2; const R = 2400;
  for (let i = 0; i < n; i++) { const a0 = rot + i * TAU / n, a1 = a0 + TAU / n / 2; g.beginPath(); g.moveTo(cx, cy); g.lineTo(cx + Math.cos(a0) * R, cy + Math.sin(a0) * R); g.lineTo(cx + Math.cos(a1) * R, cy + Math.sin(a1) * R); g.closePath(); g.fill(); }
}
function floor(c1, c2) {                                            // checker floor, 2 rows, ink line on top
  g.fillStyle = c1; g.fillRect(0, GROUND, A.W, A.H - GROUND); g.fillStyle = c2;
  for (let r = 0; r < 4; r++) for (let c = -1; c < 10; c++) if ((r + c) % 2 === 0) { const y0 = GROUND + 6 + r * 90, x0 = c * 140 - r * 20; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x0 + 140, y0); g.lineTo(x0 + 140 + 20, y0 + 90); g.lineTo(x0 + 20, y0 + 90); g.closePath(); g.fill(); }
  g.strokeStyle = INK; g.lineWidth = 9; g.beginPath(); g.moveTo(0, GROUND + 3); g.lineTo(A.W, GROUND + 3); g.stroke();
}
function makeFilm(api) {                                           // film grain frames + vignette, made once
  for (let k = 0; k < 6; k++) {
    const c = document.createElement('canvas'); c.width = 540; c.height = 960; const q = c.getContext('2d'), R = api.rng('grain' + k);
    for (let i = 0; i < 2600; i++) { const v = R(); q.fillStyle = v < 0.5 ? 'rgba(40,25,10,0.5)' : 'rgba(255,255,255,0.55)'; q.fillRect(R() * 540, R() * 960, 1 + R() * 2, 1 + R() * 2); }
    GRAINS.push(c);
  }
  const v = document.createElement('canvas'); v.width = 270; v.height = 480; const q = v.getContext('2d'), gr = q.createRadialGradient(135, 230, 120, 135, 240, 330);
  gr.addColorStop(0, 'rgba(60,30,0,0)'); gr.addColorStop(1, 'rgba(60,30,0,0.30)'); q.fillStyle = gr; q.fillRect(0, 0, 270, 480); VIG = v;
}
function filmOverlay(t) {                                           // grain, vignette, scratches, dust, tiny flicker (kept light)
  const k = Math.floor(t * 12) % 6; g.save(); g.globalAlpha = 0.16; g.drawImage(GRAINS[k], 0, 0, A.W, A.H); g.globalAlpha = 1; g.drawImage(VIG, 0, 0, A.W, A.H);
  if (hs(FR * 1.7 + 3) > 0.82) { g.strokeStyle = 'rgba(255,255,255,0.35)'; g.lineWidth = 2; const x = hs(FR * 0.37) * A.W; g.beginPath(); g.moveTo(x, 0); g.lineTo(x + 6 * (hs(FR) - 0.5), A.H); g.stroke(); }
  for (let i = 0; i < 4; i++) { const h0 = hs(FR * 5.1 + i * 17); if (h0 > 0.5) { g.fillStyle = 'rgba(30,20,10,0.4)'; g.beginPath(); g.arc(hs(FR * 2.3 + i) * A.W, hs(FR * 4.1 + i * 9) * A.H, 2 + 4 * hs(i + FR), 0, TAU); g.fill(); } }
  g.fillStyle = 'rgba(255,240,200,' + (0.025 * hs(FR * 0.91 + 7)) + ')'; g.fillRect(0, 0, A.W, A.H); g.restore();
}
function iris(r, cx, cy) {                                          // ink circle wipe: r = radius of the open hole (px)
  if (r >= 2300) return; g.save(); g.fillStyle = INK; g.beginPath(); g.rect(0, 0, A.W, A.H); g.moveTo(cx + r, cy); g.arc(cx, cy, Math.max(0, r), 0, TAU, true); g.fill('evenodd'); g.restore();
}

// ============================================================ WORLD: characters and props (edit / re-skin for a new topic)
function bread(w) {                                                  // loaf silhouette, origin = bottom centre, up is negative y; w = width factor
  g.beginPath(); g.moveTo(-110 * w, 0); g.lineTo(110 * w, 0); g.quadraticCurveTo(138 * w, 0, 138 * w, -36);
  g.bezierCurveTo(142 * w, -92, 138 * w, -150, 152 * w, -196); g.bezierCurveTo(178 * w, -216, 162 * w, -262, 112 * w, -286);
  g.bezierCurveTo(60 * w, -312, -60 * w, -312, -112 * w, -286); g.bezierCurveTo(-162 * w, -262, -178 * w, -216, -152 * w, -196);
  g.bezierCurveTo(-138 * w, -150, -142 * w, -92, -138 * w, -36); g.quadraticCurveTo(-138 * w, 0, -110 * w, 0); g.closePath();
}
// The host: a bread loaf. o = {x, y (ground), s, dir, t, amp (dance 0..1), mood, look, open (mouth), armL/armR ([dx,dy] from the shoulder, null = dance), point ('R'|'L'|null)}
function loaf(o) {
  const t = o.t, s = o.s === undefined ? 1 : o.s, amp = o.amp === undefined ? 1 : o.amp, dir = o.dir || 1, beat = (t / 0.5) % 1, hop = Math.sin(Math.PI * beat) * amp, q = t * TAU / 1.0;
  const sy = 1 - 0.07 * amp + 0.13 * hop, sx = 1 + 0.06 * amp - 0.09 * hop, lift = hop * 20, legH = 112, jb = jit(o.seed || 1, 1.2), by = -legH - lift;
  g.save(); g.translate(o.x + jb[0], o.y + jb[1]); g.scale(dir * s, s);
  g.fillStyle = 'rgba(60,30,0,0.16)'; g.beginPath(); g.ellipse(0, 4, 150 - lift * 1.2, 20, 0, 0, TAU); g.fill();
  const kick = [Math.max(0, Math.sin(q)) * 26 * amp, Math.max(0, Math.sin(q + Math.PI)) * 26 * amp];                 // legs (behind the body)
  const feet = [[-72 + 16 * Math.sin(q) * amp, -kick[0] - lift * 0.7], [72 + 16 * Math.sin(q + Math.PI) * amp, -kick[1] - lift * 0.7]];
  feet.forEach((f, i) => { hose([i ? 52 : -52, by + 6], [f[0], f[1] - 50], i ? -40 : 40, 32, 20 + i); shoe([f[0], f[1]], i ? 1 : -1, 1.15); });
  g.save(); g.translate(0, by); g.scale(sx, sy);                                                                        // body
  bread(1); g.fillStyle = '#eba04b'; g.fill(); g.save(); g.clip(); g.fillStyle = '#d98430'; g.fillRect(-200, -62, 400, 80); g.fillStyle = 'rgba(255,240,200,0.5)'; g.beginPath(); g.ellipse(-70, -150, 70, 100, 0.2, 0, TAU); g.fill(); g.restore();
  bread(1); g.lineWidth = 11; g.lineJoin = 'round'; g.strokeStyle = INK; g.stroke();
  for (const k of [-1, 0, 1]) { const x0 = k * 62, a = [x0 - 22, -258], b = [x0 + 22, -296]; g.lineCap = 'round'; g.strokeStyle = INK; g.lineWidth = 26; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); g.strokeStyle = '#fff0c4'; g.lineWidth = 12; g.stroke(); }
  const blink = (t % 3.3) < 0.13, lk = o.look || [0.4, 0];
  pieEye(-48, -190, 32, 40, lk, blink); pieEye(48, -190, 32, 40, lk, blink);
  g.fillStyle = 'rgba(255,90,110,0.45)'; for (const sg of [-1, 1]) { g.beginPath(); g.ellipse(sg * 100, -138, 20, 14, 0, 0, TAU); g.fill(); }
  g.fillStyle = INK; g.beginPath(); g.ellipse(0, -148, 17, 12, 0, 0, TAU); g.fill(); g.fillStyle = '#f8f4ea'; g.beginPath(); g.ellipse(-5, -152, 5, 3, 0, 0, TAU); g.fill();
  const open = o.open !== undefined ? o.open : (o.mood === 'wow' ? 0.9 : o.mood === 'talk' ? 0.3 + 0.3 * Math.sin(t * 13) : 0.15 + 0.1 * hop);
  mouth(0, -118, 118, Math.max(0, open)); g.restore();
  const sh = [[-134 * sx, by - 150 * sy], [134 * sx, by - 150 * sy]];                                                   // arms (in front of the body)
  [0, 1].forEach(i => {
    const side = i ? 1 : -1, tgt = i ? o.armR : o.armL; let hnd;
    if (tgt) hnd = [sh[i][0] + tgt[0] + (o.wave && (i ? o.wave === 'R' : o.wave === 'L') ? Math.sin(t * 9) * 26 : 0), sh[i][1] + tgt[1] + (o.wave && (i ? o.wave === 'R' : o.wave === 'L') ? Math.cos(t * 9) * 8 : 0)];
    else hnd = [sh[i][0] + side * (62 + 16 * Math.cos(q + i * Math.PI)), sh[i][1] - 20 - 70 * Math.max(0, Math.sin(q + i * Math.PI + 0.6)) * amp + 30 * (1 - amp)];
    const ang = hose(sh[i], hnd, side * 42, 28, 40 + i); mitt(hnd, ang, 1.3, o.point === (i ? 'R' : 'L'));
  });
  g.restore();
}
// A small round helper: a yeast cell. o = {x, y (ground), r, t, ph (beat offset), amp, mood, open, armL/armR ([x,y] from the feet), look, flip}
function yeast(o) {
  const t = o.t, r = o.r || 60, amp = o.amp === undefined ? 1 : o.amp, dir = o.dir || 1, beat = ((t + (o.ph || 0)) / 0.5) % 1, hop = Math.sin(Math.PI * beat) * amp, legH = 54, q = (t + (o.ph || 0)) * TAU;
  const lift = hop * 16, cy = -legH - r - lift, sy = 1 - 0.06 * amp + 0.12 * hop, sx = 1 + 0.05 * amp - 0.08 * hop, jb = jit((o.seed || 3) + 11, 1.2);
  g.save(); g.translate(o.x + jb[0], o.y + jb[1]); g.scale(dir, 1); g.fillStyle = 'rgba(60,30,0,0.15)'; g.beginPath(); g.ellipse(0, 3, r * 0.95 - lift * 0.5, r * 0.14, 0, 0, TAU); g.fill();
  [-1, 1].forEach((sg, i) => { const f = [sg * r * 0.52 + 10 * Math.sin(q + i * Math.PI) * amp, -lift * 0.5]; hose([sg * r * 0.32, cy + r * 0.8], [f[0], f[1] - 30], sg * -22, 20, 60 + i); shoe(f, sg, 0.72, '#4ea7e6'); });
  g.save(); g.translate(0, cy); g.scale(sx, sy);
  g.fillStyle = '#f7e7a6'; g.strokeStyle = INK; g.lineWidth = 8; g.lineJoin = 'round';
  g.beginPath(); g.arc(r * 0.78, -r * 0.78, r * 0.36, 0, TAU); g.fill(); g.stroke();                                         // the bud (yeast really grows buds)
  blobPath(0, 0, r, r * 0.97, (o.seed || 3), 0.03); g.fill(); g.stroke();
  g.fillStyle = '#e8d588'; for (const [dx, dy] of [[-0.55, -0.55], [0.5, 0.55], [-0.62, 0.35], [0.1, -0.78]]) { g.beginPath(); g.arc(dx * r, dy * r, r * 0.07, 0, TAU); g.fill(); }
  const blink = ((t + (o.ph || 0) * 3) % 3.7) < 0.12, lk = o.look || [0.3, 0.2];
  pieEye(-r * 0.36, -r * 0.14, r * 0.26, r * 0.32, lk, blink); pieEye(r * 0.36, -r * 0.14, r * 0.26, r * 0.32, lk, blink);
  g.fillStyle = 'rgba(255,90,110,0.45)'; for (const sg of [-1, 1]) { g.beginPath(); g.ellipse(sg * r * 0.7, r * 0.25, r * 0.13, r * 0.09, 0, 0, TAU); g.fill(); }
  const open = o.open !== undefined ? o.open : (o.mood === 'wow' ? 0.55 : 0.15 + 0.1 * hop);
  mouth(0, r * 0.28, r * 0.78, Math.max(0, open) * 0.8); g.restore();
  [-1, 1].forEach((sg, i) => {
    const sho = [sg * r * 0.92, cy], tgt = i ? o.armR : o.armL, hnd = tgt ? [tgt[0], tgt[1]] : [sho[0] + sg * (r * 0.5 + 12 * Math.cos(q + i * Math.PI)), sho[1] - r * 0.1 - 40 * Math.max(0, Math.sin(q + i * Math.PI)) * amp];
    const ang = hose(sho, hnd, sg * 26, 18, 70 + i); mitt(hnd, ang, 0.8);
  });
  g.restore();
}
function sugarCube(x, y, s, rot = 0) {
  g.save(); g.translate(x, y); g.rotate(rot); g.scale(s, s); g.lineWidth = 6; g.strokeStyle = INK; g.lineJoin = 'round';
  g.fillStyle = '#f8f4ea'; g.beginPath(); g.roundRect(-30, -30, 60, 60, 8); g.fill(); g.stroke(); g.fillStyle = '#d6ecff'; g.beginPath(); g.moveTo(10, -30); g.lineTo(30, -30); g.lineTo(30, 30); g.lineTo(10, 30); g.fill();
  g.fillStyle = INK; for (const [dx, dy] of [[-12, -10], [-4, 12], [-16, 14]]) { g.beginPath(); g.arc(dx, dy, 2.5, 0, TAU); g.fill(); } g.restore();
}
function bubble(x, y, r, a = 1) {
  g.save(); g.globalAlpha = a; g.fillStyle = 'rgba(255,255,255,0.78)'; g.strokeStyle = INK; g.lineWidth = 7; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); g.stroke();
  g.strokeStyle = '#f8f4ea'; g.lineWidth = Math.max(4, r * 0.1); g.lineCap = 'round'; g.beginPath(); g.arc(x, y, r * 0.66, Math.PI * 1.05, Math.PI * 1.45); g.stroke(); g.restore();
}
function bowl(x, w, domeFn) {                                         // blue mixing bowl with dots, rim lip; domeFn draws the dough heap behind the front wall
  const top = GROUND - 190, jb = jit(5, 1);
  g.save(); g.translate(x + jb[0], jb[1]); g.lineJoin = 'round'; g.lineWidth = 10; g.strokeStyle = INK;
  if (domeFn) domeFn();
  const body = () => { g.beginPath(); g.moveTo(-w / 2, top); g.bezierCurveTo(-w / 2, GROUND - 40, -w * 0.3, GROUND, 0, GROUND); g.bezierCurveTo(w * 0.3, GROUND, w / 2, GROUND - 40, w / 2, top); g.closePath(); };
  g.fillStyle = BLUE; body(); g.fill();
  g.save(); body(); g.clip(); g.fillStyle = 'rgba(255,255,255,0.75)'; for (let i = 0; i < 12; i++) { g.beginPath(); g.arc(-w * 0.4 + (i % 6) * w * 0.16 + (i > 5 ? w * 0.08 : 0), top + 60 + Math.floor(i / 6) * 60, 11, 0, TAU); g.fill(); } g.fillStyle = 'rgba(0,60,120,0.18)'; g.fillRect(-w, GROUND - 60, 2 * w, 80); g.restore();
  body(); g.stroke(); g.fillStyle = '#8fd3f4'; rr(-w / 2 - 14, top - 16, w + 28, 34, 17); g.fill(); g.stroke(); g.restore();
}
function doughDome(x, topY, w, h, seed) {                           // dough heap above a bowl rim
  g.save(); g.translate(x, 0); g.lineWidth = 10; g.strokeStyle = INK; g.fillStyle = '#fbe8b8'; blobPath(0, topY + h * 0.55, w / 2, h * 0.55, seed, 0.05); g.fill(); g.stroke();
  g.fillStyle = 'rgba(255,255,255,0.55)'; g.beginPath(); g.ellipse(-w * 0.2, topY + h * 0.32, w * 0.12, h * 0.1, -0.3, 0, TAU); g.fill(); g.restore();
}
function sliceShape(cx, top, w, h, inset = 0) {                    // a slice of bread: two soft shoulders on top
  const l = cx - w / 2 + inset, r = cx + w / 2 - inset, b = top + h - inset, t0 = top + inset;
  g.beginPath(); g.moveTo(l + 40, b); g.lineTo(r - 40, b); g.quadraticCurveTo(r, b, r, b - 50); g.lineTo(r, t0 + h * 0.34);
  g.bezierCurveTo(r + 36 - inset, t0 + h * 0.3, r + 10 - inset, t0 - 8, cx + w * 0.22, t0 + 4); g.bezierCurveTo(cx + w * 0.1, t0 - 14, cx - w * 0.1, t0 - 14, cx - w * 0.22, t0 + 4);
  g.bezierCurveTo(l - 10 + inset, t0 - 8, l - 36 + inset, t0 + h * 0.3, l, t0 + h * 0.34); g.lineTo(l, b - 50); g.quadraticCurveTo(l, b, l + 40, b); g.closePath();
}
const bgOf = (name) => ({ hook: ['#ffe27a', '#ffd24d'], mix: ['#c9eed8', '#b2e6c8'], eat: ['#c4e8f8', '#a9dcf3'], grow: ['#ffdcc6', '#ffcaa6'], oven: ['#fff0a8', '#ffe07a'], end: ['#ffd3df', '#ffc0d2'] })[name];

// ============================================================ SHOTS (edit these for a new topic)
// Every shot draws scene time tc. labels = scene.labels (words in the picture); S = scene.sync (spoken words that trigger a pop-in).
const T0 = (api, w, d) => { const v = w ? api.wordTime(w) : null; return v === null || v === undefined ? d : v; };
const SHOTS = {
  // 1. hook: vintage title plate, the host dances under it, question marks bounce around.   labels: [line 1, line 2]
  hook(tc, api, L, S) {
    const c = bgOf('hook'); sunburst(540, 900, tc * 0.08, c[0], c[1]); floor('#ffc94d', '#ffb534');
    [[150, 840, 0, RED], [930, 800, 1.7, BLUE], [880, 1040, 3.1, '#43b66f'], [200, 1060, 4.4, '#e8791f']].forEach(([x, y, ph, col]) => {
      const by = -Math.abs(Math.sin(tc * 3 + ph)) * 30; g.save(); g.translate(x, y + by); g.rotate(Math.sin(tc * 3 + ph) * 0.2); g.font = '900 150px ' + A.font; g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineWidth = 20; g.lineJoin = 'round';
      g.strokeStyle = INK; g.strokeText('?', 0, 0); g.fillStyle = col; g.fillText('?', 0, 0); g.restore();
    });
    const wv = api.ease.inOut((tc - 3.2) / 0.6);
    loaf({ x: 540, y: GROUND, s: 1.25, t: tc, mood: 'talk', look: [0.2, -0.2], armL: tc > 3.2 ? [-70, -90 - 40 * wv] : null, armR: tc > 3.2 ? [70, -90 - 40 * wv] : null, wave: tc > 3.2 ? 'R' : null });
    titlePlate([L[0] || 'WHY DOES', L[1] || 'BREAD RISE?'], 540, 440, tc, tc / 0.35);
  },
  // 2. flour + water + a pinch of yeast in a bowl; three yeast cells hop out.   labels: [flour + water, yeast!]  sync: [flour, yeast]
  mix(tc, api, L, S) {
    const c = bgOf('mix'); sunburst(540, 700, -tc * 0.06, c[0], c[1]); floor('#8fdcb0', '#7acf9f');
    const tY = T0(api, S[1], 2.6), up = api.ease.outBack((tc - tY) / 0.5);
    bowl(690, 520, () => doughDome(0, GROUND - 330, 440, 150, 7));
    for (let i = 0; i < 7; i++) {                                         // flour puffs and water drops falling into the bowl
      const ph = (tc * 0.7 + i * 0.37) % 1, x = 520 + i * 46 + 18 * Math.sin(i), y = 520 + ph * 400;
      if (tc < tY) { g.fillStyle = i % 2 ? '#f8f4ea' : BLUE; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.arc(x, y, 14 + 4 * (i % 3), 0, TAU); g.fill(); g.stroke(); }
    }
    loaf({ x: 230, y: GROUND, s: 0.86, t: tc, mood: 'talk', look: [0.8, 0], point: 'R', armR: [150, -70 + 30 * Math.sin(tc * 3)], armL: [-60, 0], amp: 0.8 });
    [[570, 0, 0], [700, 0.15, 1], [830, 0.3, 2]].forEach(([x, ph, k]) => {
      const u = api.clamp((tc - tY - k * 0.12) / 0.5); if (u <= 0) return;
      yeast({ x, y: GROUND - 295 - (1 - api.ease.outBack(u)) * 180, r: 56, t: tc, ph, seed: 3 + k, mood: 'wow' });
    });
    ribbon(L[0] || 'flour + water', 650, 395, { pop: (tc - T0(api, S[0], 0.8)) / 0.4, rot: -3 });
    ribbon(L[1] || 'yeast!', 700, 600, { pop: (tc - tY) / 0.4, rot: 3, bg: '#fff7a8', seed: 2 });
  },
  // 3. inside the dough: yeast eats sugar cubes and burps gas bubbles.   labels: [panel title, yeast eats sugar, burps gas]  sync: [sugar, gas]
  eat(tc, api, L, S) {
    const c = bgOf('eat'); sunburst(540, 780, tc * 0.05, c[0], c[1]); floor('#9fd3ee', '#8ac5e6');
    g.save(); g.lineWidth = 11; g.strokeStyle = INK; g.fillStyle = '#fff0c4'; rr(70, 380, 940, 810, 70); g.fill(); g.stroke();
    g.fillStyle = 'rgba(255,255,255,0.5)'; for (let i = 0; i < 9; i++) { g.beginPath(); g.arc(150 + (i % 5) * 200 + 40 * (i > 4), 480 + Math.floor(i / 5) * 90, 8, 0, TAU); g.fill(); } g.restore();
    for (let i = 0; i < 5; i++) { const u = (tc * 0.12 + i * 0.2) % 1, x = 160 + i * 175 + 30 * Math.sin(tc + i), y = 440 + u * 480; if (y < 900) sugarCube(x, y, 0.5, tc * 0.5 + i); }      // sugar drifting down through the dough
    const gy = 1150, xs = [250, 540, 830], T = 2.8;
    xs.forEach((x, i) => {
      const t2 = tc - 0.5 - i * 0.9; if (t2 < 0) { yeast({ x, y: gy, r: 66, t: tc, ph: i * 0.2, seed: 3 + i, look: [0, -0.5] }); return; }
      const u = (t2 % T) / T, mx = x, mouthY = gy - 54 - 66 + 66 * 0.28;                    // mouth position (screen)
      let cube = null, open = 0.15;
      if (u < 0.1) cube = [x, gy - 360 + api.ease.out(u / 0.1) * 120, 1];
      else if (u < 0.3) { const k = api.ease.inOut((u - 0.1) / 0.2); cube = [x, api.lerp(gy - 240, mouthY - 20, k), 1 - 0.3 * k]; open = 0.4 + 0.3 * Math.sin(u * 60); }
      else if (u < 0.36) { cube = [x, mouthY - 20, 0.7 * (1 - (u - 0.3) / 0.06)]; open = 0.7; }
      if (u > 0.46 && u < 0.62) open = 1;
      const hands = cube && u < 0.3 ? { armL: [-50, cube[1] - gy + 6], armR: [50, cube[1] - gy + 6] } : {};
      yeast(Object.assign({ x, y: gy, r: 66, t: tc, ph: i * 0.2, seed: 3 + i, open, look: [0, cube ? -0.6 : 0.3] }, hands));
      if (cube && cube[2] > 0.02) sugarCube(cube[0], cube[1], cube[2] * 0.9, 0.2 * Math.sin(tc * 4 + i));
      if (u > 0.5) { const b = (u - 0.5) / 0.5, bx = mx + 22 * Math.sin(b * 7 + i), byy = mouthY - 30 - b * 560, br = 16 + 62 * b; if (byy > 440) bubble(bx, byy, br, 1 - api.clamp((b - 0.9) / 0.1)); }
    });
    ribbon(L[0] || 'inside the dough', 540, 330, { pop: tc / 0.35, rot: -2, bg: '#fff7a8' });
    ribbon(L[1] || 'yeast eats sugar', 540, 660, { pop: (tc - T0(api, S[0], 1.5)) / 0.4, rot: 2, maxW: 860 });
    ribbon(L[2] || 'burps CO2 gas!', 540, 810, { pop: (tc - T0(api, S[1], 3.5)) / 0.4, rot: -2, bg: '#d6f5df', seed: 1, maxW: 860 });
  },
  // 4. stretchy dough traps the gas: bubbles grow, the whole dough heap grows out of the bowl.   labels: [trapped gas bubbles, dough grows!]  sync: [traps, grows]
  grow(tc, api, L, S) {
    const c = bgOf('grow'); sunburst(420, 760, -tc * 0.05, c[0], c[1]); floor('#ffc09a', '#ffb083');
    const gr = 0.35 + 0.65 * api.ease.inOut(tc / (api.dur * 0.85)), dw = 420 + 90 * gr, dh = 150 + 260 * gr, bx = 400;
    bowl(bx, 540, () => {
      const top = GROUND - 190 - dh * 0.8;                                                                                  // dough dome with gas bubbles inside
      g.save(); g.lineWidth = 11; g.strokeStyle = INK; g.fillStyle = '#fbe8b8'; blobPath(0, top + dh * 0.55, dw / 2, dh * 0.55, 7, 0.03, 18); g.fill(); g.stroke(); g.clip();
      for (let i = 0; i < 15; i++) {
        const col = i % 5, row = Math.floor(i / 5), px = (col - 2) * (dw * 0.19) + (hs(i * 3.3) - 0.5) * 30, py = top + dh * (0.25 + row * 0.27) + (hs(i * 5.7) - 0.5) * 20;
        const rb = (16 + 14 * hs(i * 7.7 + 2)) * (0.4 + 0.8 * gr) * (1 + 0.05 * Math.sin(tc * 4 + i));
        g.fillStyle = '#fffaf0'; g.strokeStyle = INK; g.lineWidth = 5; g.beginPath(); g.arc(px, py, rb, 0, TAU); g.fill(); g.stroke();
        g.strokeStyle = '#f8f4ea'; g.lineWidth = 4; g.beginPath(); g.arc(px, py, rb * 0.62, Math.PI * 1.1, Math.PI * 1.5); g.stroke();
      }
      g.restore();
    });
    const topY = GROUND - 190 - dh * 0.8, pu = 1 + 0.08 * Math.sin(tc * 5);                                                  // outward arrows
    [[bx - dw / 2 - 50, GROUND - 330, Math.PI], [bx, topY - 40, -Math.PI / 2]].forEach(([x, y, a]) => {
      g.save(); g.translate(x, y); g.rotate(a); g.scale(pu, pu); g.lineWidth = 8; g.strokeStyle = INK; g.fillStyle = RED; g.lineJoin = 'round';
      g.beginPath(); g.moveTo(-30, -16); g.lineTo(10, -16); g.lineTo(10, -34); g.lineTo(50, 0); g.lineTo(10, 34); g.lineTo(10, 16); g.lineTo(-30, 16); g.closePath(); g.fill(); g.stroke(); g.restore();
    });
    loaf({ x: 900, y: GROUND, s: 0.86, dir: -1, t: tc, mood: 'wow', look: [0.8, -0.2], point: 'R', armR: [150, -100 + 30 * Math.sin(tc * 3)], armL: [-60, -40], amp: 0.9 });
    ribbon(L[0] || 'trapped gas bubbles', 500, 470, { pop: (tc - T0(api, S[0], 1.2)) / 0.4, rot: -2, maxW: 900 });
    ribbon(L[1] || 'dough grows!', 560, 250, { pop: (tc - T0(api, S[1], 4.2)) / 0.4, rot: 2, bg: '#fff7a8', seed: 3 });
  },
  // 5. the oven: gas expands, the crust sets.   labels: [hot oven!, gas expands!, crust sets!]  sync: [hot, expands, crust]
  oven(tc, api, L, S) {
    const c = bgOf('oven'); sunburst(600, 800, tc * 0.05, c[0], c[1]); floor('#ffd36b', '#ffc24a');
    const jb = jit(9, 1.2), gr = 0.55 + 0.45 * api.ease.outBack(tc / (api.dur * 0.8)), gold = api.clamp((tc - api.dur * 0.45) / (api.dur * 0.4));
    g.save(); g.translate(jb[0] - 30, jb[1]);
    [[470, -1], [810, 1]].forEach(([x, sg], i) => { hose([x, 1060], [x, GROUND - 52], sg * 26, 30, 30 + i); shoe([x + sg * 6, GROUND], sg, 1.15); });
    g.translate(0, -40); g.lineJoin = 'round'; g.lineWidth = 11; g.strokeStyle = INK;
    g.fillStyle = '#ff8f70'; rr(340, 430, 600, 700, 54); g.fill(); g.stroke();
    g.fillStyle = '#ffb59d'; rr(372, 660, 536, 430, 36); g.fill(); g.stroke();                                           // door
    g.fillStyle = '#ffeaa0'; rr(414, 706, 452, 330, 34); g.fill(); g.stroke();                                          // window, glowing
    g.save(); rr(414, 706, 452, 330, 34); g.clip();
    const bw = 400 * gr, bh = 250 * gr, bx = 640, byy = 1036; g.lineWidth = 9; g.fillStyle = gold > 0.5 ? '#eba04b' : '#f4d9a0'; g.fillStyle = mixHex('#f4d9a0', '#e9983d', gold);
    blobPath(bx, byy - bh * 0.46, bw / 2, bh * 0.52, 21, 0.02); g.fill(); g.stroke();
    g.strokeStyle = INK; g.lineWidth = 9; g.lineCap = 'round'; for (const k of [-1, 0, 1]) { g.beginPath(); g.moveTo(bx + k * 90 * gr - 16, byy - bh * 0.78); g.lineTo(bx + k * 90 * gr + 18, byy - bh * 0.62); g.stroke(); }
    g.restore();
    g.fillStyle = 'rgba(255,255,255,0.55)'; g.beginPath(); g.moveTo(444, 730); g.lineTo(520, 730); g.lineTo(450, 860); g.closePath(); g.fill();
    g.strokeStyle = INK; g.lineWidth = 11; g.lineCap = 'round'; g.beginPath(); g.moveTo(450, 1066); g.lineTo(830, 1066); g.stroke();                                                    // handle
    for (const [x, col] of [[420, YEL], [500, '#f8f4ea'], [580, RED]]) { g.fillStyle = col; g.lineWidth = 7; g.beginPath(); g.arc(x, 612, 30, 0, TAU); g.fill(); g.stroke(); g.beginPath(); g.moveTo(x, 612); g.lineTo(x + 14 * Math.sin(tc + x), 612 - 18); g.stroke(); }
    const blink = (tc % 3.1) < 0.12; pieEye(742, 535, 34, 42, [0.3, 0.3], blink); pieEye(836, 535, 34, 42, [0.3, 0.3], blink);
    mouth(790, 590, 110, 0.2 + 0.25 * Math.sin(tc * 5)); g.translate(0, 40);
    { const hnd = [990 + 14 * Math.sin(tc * 9), 590 + 8 * Math.cos(tc * 9)], ang = hose([940, 780], hnd, 36, 28, 33); mitt(hnd, ang, 1.2); }
    g.restore();
    for (let i = 0; i < 4; i++) { const ph = (tc * 0.6 + i * 0.25) % 1; g.save(); g.globalAlpha = 1 - ph; g.strokeStyle = INK; g.lineWidth = 8; g.lineCap = 'round'; g.beginPath();
      const x = 450 + i * 120; g.moveTo(x, 410 - ph * 90); g.bezierCurveTo(x - 24, 380 - ph * 90, x + 24, 350 - ph * 90, x, 320 - ph * 90); g.stroke(); g.restore(); }
    // thermometer
    const th = api.ease.out(tc / 3); g.save(); g.lineWidth = 9; g.strokeStyle = INK; g.fillStyle = '#f8f4ea'; rr(160, 640, 56, 420, 28); g.fill(); g.stroke();
    g.fillStyle = RED; g.beginPath(); g.arc(188, 1090, 52, 0, TAU); g.fill(); g.stroke(); g.fillRect(172, 1060 - 340 * th, 32, 340 * th + 20);
    g.fillStyle = 'rgba(255,255,255,0.8)'; g.fillRect(176, 1000 - 340 * th, 8, 100); g.restore();
    ribbon(L[0] || 'hot oven!', 156, 560, { pop: (tc - T0(api, S[0], 0.6)) / 0.4, rot: -5, bg: '#ffd6c8', maxW: 290, size: 46 });
    ribbon(L[1] || 'gas expands!', 600, 262, { pop: (tc - T0(api, S[1], 2.2)) / 0.4, rot: 2, seed: 1 });
    ribbon(L[2] || 'crust sets!', 640, 1262, { pop: (tc - T0(api, S[2], 5.0)) / 0.4, rot: -2, bg: '#fff7a8', seed: 2 });
  },
  // 6. finale: a bread slice full of tiny holes, thanks to yeast.   labels: [THANKS, YEAST!, tiny gas holes]  sync: [yeast, holes]
  end(tc, api, L, S) {
    const c = bgOf('end'); sunburst(560, 760, tc * 0.07, c[0], c[1]); floor('#ffb3c7', '#ffa0b9');
    const sx = 560, top = 470, w = 500, h = 580, jb = jit(13, 1.2), pop = api.ease.outBack(tc / 0.5), sc = 0.8 + 0.2 * pop, bobY = -Math.abs(Math.sin(tc * 6.28)) * 12;
    g.save(); g.fillStyle = '#f8f4ea'; g.strokeStyle = INK; g.lineWidth = 9; g.beginPath(); g.ellipse(sx, 1066, 330, 34, 0, 0, TAU); g.fill(); g.stroke(); g.restore();
    g.save(); g.translate(sx + jb[0], 1050 + jb[1] + bobY); g.scale(sc, sc); g.translate(-sx, -1050); g.lineJoin = 'round';
    sliceShape(sx, top, w, h, 0); g.fillStyle = '#d98a3b'; g.fill(); g.lineWidth = 11; g.strokeStyle = INK; g.stroke();
    sliceShape(sx, top, w, h, 26); g.fillStyle = '#fff0c0'; g.fill(); g.lineWidth = 6; g.stroke(); g.save(); g.clip();
    for (let i = 0; i < 12; i++) { const hx = sx - 200 + hs(i * 4.1) * 400, hy = top + 80 + hs(i * 6.3 + 2) * 440, hr = 12 + 20 * hs(i * 2.9), pls = 1 + 0.12 * Math.sin(tc * 4 + i);
      g.fillStyle = '#e8cf91'; g.strokeStyle = '#b98b46'; g.lineWidth = 4; g.beginPath(); g.ellipse(hx, hy, hr * pls * 1.2, hr * pls, 0.4, 0, TAU); g.fill(); g.stroke(); }
    g.restore(); const blink = (tc % 3.4) < 0.12;
    pieEye(sx - 82, top + 250, 40, 50, [0.2, 0], blink); pieEye(sx + 82, top + 250, 40, 50, [0.2, 0], blink); mouth(sx, top + 340, 160, 0.5 + 0.3 * Math.sin(tc * 5));
    g.fillStyle = 'rgba(255,90,110,0.45)'; for (const sg of [-1, 1]) { g.beginPath(); g.ellipse(sx + sg * 150, top + 320, 26, 18, 0, 0, TAU); g.fill(); } g.restore();
    loaf({ x: 150, y: GROUND, s: 0.7, t: tc, mood: 'talk', look: [0.8, 0], point: 'R', armR: [170, -70], armL: [-30, -100], wave: 'L', amp: 1 });
    yeast({ x: 940, y: GROUND, r: 52, t: tc, ph: 0.1, seed: 5, mood: 'wow', armL: [-80, -170 - 20 * Math.sin(tc * 9)], armR: [80, -90], dir: -1 });
    ribbon(L[0] || 'THANKS, YEAST!', 560, 345, { pop: (tc - T0(api, S[0], 1.5)) / 0.4, rot: -2, bg: '#fff7a8' });
    ribbon(L[1] || 'tiny gas holes', 560, 1140, { pop: (tc - T0(api, S[1], 0.4)) / 0.4, rot: 2, maxW: 560 });
  },
};
const ORDER = ['hook', 'mix', 'eat', 'grow', 'oven', 'end'];
// main-subject boxes in the 1080x1920 frame, for the checker (cut by the edge / covered by the subtitle)
const BOX = { hook: [[300, 640, 780, 1180]], mix: [[40, 700, 420, 1180]], eat: [[120, 780, 960, 1190]], grow: [[130, 560, 1040, 1190]], oven: [[340, 430, 940, 1130]], end: [[320, 450, 820, 1060]] };
function mixHex(a, b, u) { const p = (h) => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)), x = p(a), y = p(b); return '#' + x.map((v, i) => Math.round(v + (y[i] - v) * u).toString(16).padStart(2, '0')).join(''); }

// ============================================================ build once / every frame
export function khoiTao(api) { A = api; g = api.ctx; makeFilm(api); }

export function ve(t, api) {
  A = api; g = api.ctx; FR = Math.floor(t * 15);
  const sc = api.sc, name = sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  const s = Math.min(api.W / 1080, api.H / 1920); g.save(); g.translate((api.W - 1080 * s) / 2, (api.H - 1920 * s) / 2); g.scale(s, s);
  g.save(); const z = 1 + 0.03 * api.ease.inOut(api.tCanh / api.dur); g.translate(540, 900); g.scale(z, z); g.translate(-540, -900);   // slow push-in
  f(api.tCanh, api, sc.labels || [], sc.sync || []);
  g.restore(); filmOverlay(t);
  const n = api.dsCanh.length, tc = api.tCanh, last = api.canh === n - 1;                                                // iris wipes between scenes
  if (api.canh > 0 && tc < 0.4) iris(40 + 2200 * api.ease.inOut(tc / 0.4), 540, 900);
  if (!last && api.dur - tc < 0.4) iris(40 + 2200 * api.ease.inOut((api.dur - tc) / 0.4), 540, 900);
  g.restore();
}

// boxes (px) of the main subject for the checker
export function hop(t, api) { const n = api.sc.shot || ORDER[api.canh % ORDER.length]; return BOX[n] || [[300, 500, 800, 1100]]; }
