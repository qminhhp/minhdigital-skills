// shadow-theater: a shadow-puppet show on a bright warm paper screen lit from behind. Characters and props are BLACK cut-out
// silhouettes with jointed limbs (parts turn around pins), lace-like perforations and scalloped edges that let the light through;
// glass and water are translucent coloured film. Pure canvas 2D (no 3D needed).
// Sample topic: "The thirsty crow and the pitcher: how stones raise the water" (6 scenes). Engine: video-styles free mode.
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (bake, punch, lace, part, label, flash cut) and the STAGE (screen, frame, light).
//   - Puppets are baked ONCE as black canvases in bakeParts(); holes are punched with punch()/lace() so light shows through.
//     Draw a puppet with part(g, canvas, pinX, pinY, x, y, angle): the pin is the joint, the angle turns it around the pin.
//   - A shot fills the state `S` (crow pose, pebbles, water, overlays) for time tc; render(S) draws screen -> film -> shadows -> frame.
//   - Words in the picture come from the scene's "labels"; spoken-word cues from "cues" (cue('idea', 1.5)).
//   - The picture must be a function of t only: no random calls, no clock. Use api.rng(seed) while baking.

export const options = { subtitleStyle: 'ink', transition: 'none' };

// ============================================================ SHARED HELPERS (keep)
let A, SH, SG, SCREEN, FRAME;
const INK = '#1c1209', CREAM = '#fff4d2', RED = '#c9472b', WOOD = '#a8602c';
const W = 1080, H = 1920, G = 1240;                           // page, ground line
const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
function smooth(pts, closed) {
  return g => {
    const n = pts.length, m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]; g.beginPath();
    if (closed) { const s = m(pts[n - 1], pts[0]); g.moveTo(s[0], s[1]); for (let i = 0; i < n; i++) { const e = m(pts[i], pts[(i + 1) % n]); g.quadraticCurveTo(pts[i][0], pts[i][1], e[0], e[1]); } g.closePath(); }
    else { g.moveTo(pts[0][0], pts[0][1]); for (let i = 1; i < n - 1; i++) { const e = m(pts[i], pts[i + 1]); g.quadraticCurveTo(pts[i][0], pts[i][1], e[0], e[1]); } g.lineTo(pts[n - 1][0], pts[n - 1][1]); }
  };
}
const polyP = pts => g => { g.beginPath(); pts.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); };
const fillInk = (g, build) => { build(g); g.fillStyle = INK; g.fill(); };
function punch(g, fn) { g.save(); g.globalCompositeOperation = 'destination-out'; g.fillStyle = '#000'; g.strokeStyle = '#000'; fn(g); g.restore(); }
// lace: rows of round holes along the outline (k = 1 on the edge makes a scalloped fringe; k < 1 makes an inner row of holes)
function lace(g, build, cx, cy, rings) {
  rings.forEach(({ k, r, step }) => { g.save(); g.globalCompositeOperation = 'destination-out'; g.translate(cx, cy); g.scale(k, k); g.translate(-cx, -cy); build(g); g.setLineDash([0, step / k]); g.lineCap = 'round'; g.lineWidth = 2 * r / k; g.strokeStyle = '#000'; g.stroke(); g.restore(); });
}
const holes = (g, list) => punch(g, q => list.forEach(([x, y, rx, ry, rot]) => { q.beginPath(); q.ellipse(x, y, rx, ry === undefined ? rx : ry, rot || 0, 0, Math.PI * 2); q.fill(); }));
// draw a baked part turned around its pin (pinX, pinY are in the part's own picture) and placed at (x, y)
function part(g, cv, pinX, pinY, x, y, rot = 0, sx = 1, sy = 1) { g.save(); g.translate(x, y); if (rot) g.rotate(rot); if (sx !== 1 || sy !== 1) g.scale(sx, sy); g.drawImage(cv, -pinX, -pinY); g.restore(); }
const win = (t, a, b) => A.clamp((t - a) / Math.max(1e-4, b - a));
const cue = (name, def) => { const w = A.sc.cues && A.sc.cues[name], t = w ? A.wordTime(w) : null; return (t === null || t === undefined) ? def : t; };
const L = i => (A.sc.labels && A.sc.labels[i]) || '';
const lerp = (a, b, u) => a + (b - a) * u;

// ---- view (camera): a slow zoom about a world point, applied to puppets and film, not to the stage frame
const BS = 1.15;                                                    // base zoom of the whole puppet stage
let VIEW = { s: BS, fx: 540, fy: 1000, sx: 540, sy: 1000 };
const applyView = g => { g.translate(VIEW.sx, VIEW.sy); g.scale(VIEW.s, VIEW.s); g.translate(-VIEW.fx, -VIEW.fy); };
const w2s = (x, y) => [VIEW.sx + (x - VIEW.fx) * VIEW.s, VIEW.sy + (y - VIEW.fy) * VIEW.s];

// label: a paper tag lit from behind (cream, brown line, red ink) with an optional dotted leader to a world point
const LABELS = [];
function label(txt, wx, wy, o = {}) { LABELS.push([txt, wx, wy, o, VIEW]); }                 // queued: drawn after the frame so the screen never covers it
function drawLabel(txt, wx, wy, o, view) {
  VIEW = view; if (!txt) return; const pop = o.pop === undefined ? 1 : o.pop; if (pop <= 0.01) return;
  const g = A.ctx, p = w2s(wx, wy), fs = o.size || 46; g.save(); g.font = '400 ' + fs + 'px ' + A.fontHand;
  const w = g.measureText(txt).width + 64, h = fs + 32, cx = Math.min(W - 70 - w / 2, Math.max(70 + w / 2, p[0])), cy = Math.min(1290, Math.max(240, p[1]));
  if (o.to) { const q = w2s(o.to[0], o.to[1]); g.globalAlpha = Math.min(1, pop * 2); g.setLineDash([2, 12]); g.lineCap = 'round'; g.strokeStyle = '#6b2e12'; g.lineWidth = 6; g.beginPath(); g.moveTo(cx, cy); g.lineTo(q[0], q[1]); g.stroke(); g.setLineDash([]); g.beginPath(); g.arc(q[0], q[1], 9, 0, 7); g.fillStyle = '#6b2e12'; g.fill(); }
  const s = 0.8 + 0.2 * A.ease.outBack(pop); g.globalAlpha = Math.min(1, pop * 2); g.translate(cx, cy); g.rotate((o.rot === undefined ? -2 : o.rot) * Math.PI / 180); g.scale(s, s);
  g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 12); g.shadowColor = 'rgba(90,40,10,0.35)'; g.shadowBlur = 14; g.shadowOffsetY = 6; g.fillStyle = '#fff8e2'; g.fill(); g.shadowColor = 'transparent';
  g.lineWidth = 5; g.strokeStyle = '#7a3a18'; g.stroke(); g.lineWidth = 2; g.strokeStyle = 'rgba(201,71,43,0.6)'; g.beginPath(); g.roundRect(-w / 2 + 8, -h / 2 + 8, w - 16, h - 16, 8); g.stroke();
  g.fillStyle = o.color || '#8a2a12'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 0, 3); g.restore();
}
// scene change: the lamp flares up (bright warm flash), never a dark dip
function flash(tc) {
  const d = 0.3, g = A.ctx; let a = 0;
  if (A.canh > 0 && tc < d) a = 1 - tc / d; if (A.canh < A.dsCanh.length - 1 && A.dur - tc < d) a = Math.max(a, 1 - (A.dur - tc) / d); if (A.canh === A.dsCanh.length - 1 && A.dur - tc < 0.45) a = Math.max(a, 1 - (A.dur - tc) / 0.45);
  if (a > 0.005) { g.save(); g.globalAlpha = 0.9 * A.ease.inOut(a); g.fillStyle = '#fff1c4'; g.fillRect(0, 0, W, H); g.restore(); }
}

// ============================================================ STAGE (baked once): paper screen, frame (valance, posts, table)
function bakeStage(R) {
  const c = mk(W, H), g = c.getContext('2d'); SCREEN = c;
  const gr = g.createRadialGradient(540, 800, 40, 540, 900, 1250); gr.addColorStop(0, '#fff4c4'); gr.addColorStop(0.4, '#ffdc8e'); gr.addColorStop(0.8, '#f9b85c'); gr.addColorStop(1, '#ee9d44'); g.fillStyle = gr; g.fillRect(0, 0, W, H);
  for (let i = 0; i < 60; i++) { g.globalAlpha = 0.05 + R() * 0.05; g.fillStyle = R() < 0.5 ? '#fff9d8' : '#e89a3c'; g.beginPath(); g.ellipse(R() * W, R() * H, 60 + R() * 220, 20 + R() * 80, R() * 3, 0, 7); g.fill(); }
  for (let i = 0; i < 1500; i++) { const x = R() * W, y = R() * H, a = R() * 3.14, l = 12 + R() * 50; g.globalAlpha = 0.07; g.strokeStyle = R() < 0.5 ? '#fff6d0' : '#b9742c'; g.lineWidth = 1 + R(); g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
  g.globalAlpha = 0.1; g.strokeStyle = '#b9742c'; g.lineWidth = 2; [360, 720].forEach(x => { g.beginPath(); g.moveTo(x, 130); g.lineTo(x, 1650); g.stroke(); }); g.globalAlpha = 1;
  const f = mk(W, H), q = f.getContext('2d'); FRAME = f;
  const wood = (x, y, w, h) => { const l = q.createLinearGradient(x, 0, x + w, 0); l.addColorStop(0, '#8a4a20'); l.addColorStop(0.5, '#b87430'); l.addColorStop(1, '#8a4a20'); q.fillStyle = l; q.fillRect(x, y, w, h); q.strokeStyle = 'rgba(70,30,10,0.35)'; q.lineWidth = 2; for (let i = 0; i < 6; i++) { q.beginPath(); q.moveTo(x + 6 + R() * (w - 12), y); q.lineTo(x + 6 + R() * (w - 12), y + h); q.stroke(); } };
  wood(0, 0, 46, 1660); wood(W - 46, 0, 46, 1660);
  q.save(); q.shadowColor = 'rgba(110,50,10,0.45)'; q.shadowBlur = 26; q.shadowOffsetY = 10; q.fillStyle = RED; q.beginPath(); q.moveTo(0, 0); q.lineTo(W, 0); q.lineTo(W, 96); for (let i = 10; i >= 0; i--) { const x0 = i * (W / 10), x1 = (i - 1) * (W / 10); q.arc((x0 + x1) / 2, 96, W / 20, 0, Math.PI, false); } q.closePath(); q.fill(); q.restore();
  q.strokeStyle = '#f4c24e'; q.lineWidth = 7; for (let i = 0; i < 10; i++) { q.beginPath(); q.arc((i + 0.5) * (W / 10), 96, W / 20 - 7, 0.05 * Math.PI, 0.95 * Math.PI); q.stroke(); }
  q.fillStyle = '#f4c24e'; for (let i = 0; i <= 10; i++) { q.beginPath(); q.arc(i * (W / 10), 100, 9, 0, 7); q.fill(); }
  q.fillStyle = 'rgba(255,230,160,0.25)'; q.fillRect(0, 0, W, 34);
  q.save(); q.shadowColor = 'rgba(90,40,10,0.5)'; q.shadowBlur = 22; q.shadowOffsetY = -8; wood(0, 1655, W, 265); q.restore(); q.fillStyle = '#d9a05a'; q.fillRect(0, 1655, W, 10);
  q.strokeStyle = 'rgba(70,30,10,0.3)'; q.lineWidth = 3; [1740, 1820].forEach(y => { q.beginPath(); q.moveTo(0, y); q.lineTo(W, y); q.stroke(); });
}

// ============================================================ PUPPETS (baked once; holes let the light through)
const CV = {};
// interior width of the pitcher (px) at height yy above the water floor; all the water maths below uses it
const PW = [[0, 110], [60, 140], [150, 170], [260, 180], [350, 165], [420, 135], [450, 125]], IH = 450, PCX = 410, CSX = 730, PILE = 870, PR = 40, FLOOR = 40;
function wi(y) { if (y <= 0) return PW[0][1]; for (let i = 1; i < PW.length; i++) if (y <= PW[i][0]) { const u = (y - PW[i - 1][0]) / (PW[i][0] - PW[i - 1][0]); return PW[i - 1][1] + (PW[i][1] - PW[i - 1][1]) * u * u * (3 - 2 * u); } return PW[PW.length - 1][1]; }
const CUM = [0]; for (let y = 0; y <= IH; y++) CUM.push(CUM[y] + wi(y + 0.5));             // CUM[h] = area of the pitcher interior below height h
const PA = Math.PI * PR * PR, V0 = CUM[170];                                              // area of one stone; starting water: 170 px high
function levelFor(v) { let h = 0; while (h < IH && CUM[h + 1] < v) h++; return h + (v - CUM[h]) / Math.max(1e-6, CUM[Math.min(IH, h + 1)] - CUM[h] || 1); }
const SLOTS = []; for (let k = 0; SLOTS.length < 12; k++) { const y = PR + k * PR * 1.74, ww = wi(y) - 6, cnt = Math.max(1, Math.floor(ww / (2 * PR))); for (let i = 0; i < cnt; i++) SLOTS.push([(i - (cnt - 1) / 2) * 2 * PR * 1.02, y]); }

function bakeParts(R) {
  let c, g;
  // ---- crow (faces right). Every part has a pin: body centre, shoulder, tail root, neck root, head pin, hip.
  c = mk(300, 180); g = c.getContext('2d'); const bodyP = smooth([[280, 85], [262, 45], [215, 22], [150, 30], [90, 55], [40, 85], [14, 98], [40, 112], [95, 130], [150, 150], [215, 150], [262, 128]], true);
  fillInk(g, bodyP); lace(g, bodyP, 150, 90, [{ k: 1, r: 5, step: 30 }, { k: 0.8, r: 3.4, step: 22 }, { k: 0.62, r: 3, step: 18 }]); CV.body = c;
  c = mk(260, 170); g = c.getContext('2d'); const wingP = smooth([[240, 38], [225, 12], [160, 20], [90, 50], [30, 100], [6, 150], [60, 140], [100, 152], [140, 136], [175, 126], [215, 96]], true);
  fillInk(g, wingP); lace(g, wingP, 130, 90, [{ k: 1, r: 6, step: 24 }, { k: 0.88, r: 3.6, step: 20 }]);
  holes(g, [70, 112, 154].flatMap((rad, ri) => [0.2, 0.42, 0.64, 0.86].map(d => { const a = Math.PI - d - ri * 0.02; return [232 + Math.cos(a) * rad, 40 + Math.sin(a) * rad, 5, 12, a + Math.PI / 2]; }))); CV.wing = c;
  c = mk(170, 100); g = c.getContext('2d'); const tailP = smooth([[165, 44], [100, 14], [10, 20], [40, 40], [5, 52], [40, 60], [12, 86], [100, 80], [165, 58]], true);
  fillInk(g, tailP); lace(g, tailP, 90, 50, [{ k: 1, r: 4.5, step: 22 }, { k: 0.7, r: 3, step: 16 }]); CV.tail = c;
  c = mk(70, 130); g = c.getContext('2d'); const neckP = smooth([[14, 125], [10, 60], [20, 5], [52, 5], [60, 60], [56, 125]], true);
  fillInk(g, neckP); lace(g, neckP, 35, 65, [{ k: 0.72, r: 3, step: 15 }]); CV.neck = c;
  c = mk(190, 120); g = c.getContext('2d'); g.fillStyle = INK; g.beginPath(); g.ellipse(62, 60, 44, 40, 0, 0, 7); g.fill(); fillInk(g, polyP([[96, 44], [150, 52], [182, 74], [150, 80], [96, 80]]));
  holes(g, [[52, 30, 5, 9, -0.5], [66, 24, 5, 9, 0], [80, 28, 5, 9, 0.5]]); punch(g, q => { q.beginPath(); q.arc(72, 52, 9, 0, 7); q.fill(); }); g.fillStyle = INK; g.beginPath(); g.arc(75, 53, 4, 0, 7); g.fill(); CV.head = c;
  c = mk(100, 125); g = c.getContext('2d'); g.strokeStyle = INK; g.lineCap = 'round'; g.lineJoin = 'round'; g.lineWidth = 11; g.beginPath(); g.moveTo(30, 8); g.lineTo(28, 52); g.lineTo(36, 92); g.stroke();
  g.lineWidth = 8; [[68, 106], [60, 116], [50, 118], [14, 104]].forEach(([x, y]) => { g.beginPath(); g.moveTo(36, 92); g.lineTo(x, y); g.stroke(); }); CV.leg = c;
  // ---- pitcher: black walls with lace bands; the inside is left open (film is drawn behind it)
  c = mk(440, 560); g = c.getContext('2d'); const OX = 220, BY = 540;
  const outerHalf = yy => yy < FLOOR ? 84 + (yy / FLOOR) * (wi(0) / 2 + 26 - 84) : wi(Math.min(IH, yy - FLOOR)) / 2 + 26 + (yy > 470 ? (yy - 470) * 0.7 : 0);
  const outerP = g2 => { g2.beginPath(); for (let y = 0; y <= 490; y += 10) { const x = OX - outerHalf(y); y ? g2.lineTo(x, BY - y) : g2.moveTo(x, BY - y); } for (let y = 490; y >= 0; y -= 10) g2.lineTo(OX + outerHalf(y), BY - y); g2.closePath(); };
  const innerP = g2 => { g2.beginPath(); for (let y = 0; y <= IH + 10; y += 10) { const x = OX - wi(Math.min(IH, y)) / 2; y ? g2.lineTo(x, BY - FLOOR - y) : g2.moveTo(x, BY - FLOOR - y); } for (let y = IH + 10; y >= 0; y -= 10) g2.lineTo(OX + wi(Math.min(IH, y)) / 2, BY - FLOOR - y); g2.closePath(); };
  fillInk(g, outerP); g.strokeStyle = INK; g.lineCap = 'round'; g.lineWidth = 22; g.beginPath(); g.moveTo(OX + outerHalf(430) - 4, BY - 440); g.bezierCurveTo(OX + 175, BY - 470, OX + 205, BY - 300, OX + outerHalf(240) - 4, BY - 240); g.stroke();
  [[110, 138], [300, 318], [440, 456]].forEach(([y0, y1]) => { g.fillStyle = INK; g.beginPath(); g.roundRect(OX - outerHalf(y1) - 9, BY - y1, 2 * outerHalf(y1) + 18, y1 - y0 > 100 ? 22 : 18, 8); g.fill(); });
  lace(g, outerP, OX, BY - 250, [{ k: 1, r: 5, step: 30 }]); lace(g, innerP, OX, BY - FLOOR - 225, [{ k: 1, r: 4, step: 26 }]);
  holes(g, Array.from({ length: 9 }, (_, i) => [OX - 120 + i * 30, BY - 128, 5, 5])); holes(g, Array.from({ length: 9 }, (_, i) => [OX - 120 + i * 30, BY - 309, 4.5, 4.5]));
  punch(g, q => { innerP(q); q.fill(); }); CV.pitcher = c;
  // ---- stones (3 shapes), sun, branch, ground, marks
  CV.stone = [[[8, -2, 18], [34, -12, 20], [38, 8, 16]], [[-14, 6, 16], [6, 14, 20], [34, 2, 12]], [[0, -20, 20], [30, -6, 20], [10, 16, 18]]].map((v, i) => {
    const s = mk(100, 100), q = s.getContext('2d'), pts = [[50 + 38 * Math.cos(0.3 + i), 50 + 36 * Math.sin(0.3 + i)]]; const P = []; for (let k = 0; k < 11; k++) { const a = k / 11 * 6.283, r = 38 + (R() - 0.5) * 7; P.push([50 + Math.cos(a) * r, 50 + Math.sin(a) * r * 0.94]); }
    fillInk(q, smooth(P, true)); holes(q, [[34, 33, 10, 5, -0.7], [62, 66, 3, 3], [70, 54, 2.5, 2.5]]); return s;
  });
  c = mk(400, 400); g = c.getContext('2d'); for (let k = 0; k < 16; k++) { const a = k / 16 * 6.283, a1 = a - 0.12, a2 = a + 0.12; fillInk(g, polyP([[200 + Math.cos(a1) * 96, 200 + Math.sin(a1) * 96], [200 + Math.cos(a) * (k % 2 ? 150 : 190), 200 + Math.sin(a) * (k % 2 ? 150 : 190)], [200 + Math.cos(a2) * 96, 200 + Math.sin(a2) * 96]])); }
  g.fillStyle = INK; g.beginPath(); g.arc(200, 200, 84, 0, 7); g.fill(); punch(g, q => { for (let k = 0; k < 12; k++) { q.beginPath(); q.arc(200 + Math.cos(k / 12 * 6.283) * 60, 200 + Math.sin(k / 12 * 6.283) * 60, 8, 0, 7); q.fill(); } q.lineWidth = 7; q.beginPath(); q.arc(200, 200, 36, 0, 7); q.stroke(); }); CV.sun = c;
  c = mk(440, 460); g = c.getContext('2d'); g.strokeStyle = INK; g.lineCap = 'round'; g.lineWidth = 22; g.beginPath(); g.moveTo(-10, 40); g.quadraticCurveTo(190, 70, 340, 250); g.stroke(); g.lineWidth = 12; g.beginPath(); g.moveTo(150, 82); g.quadraticCurveTo(210, 140, 200, 220); g.stroke();
  [[120, 66, 0.6, 140], [230, 110, 1.3, 150], [310, 200, 1.9, 130], [200, 220, 1.7, 120], [330, 270, 2.2, 110], [70, 54, 0.1, 100]].forEach(([x, y, a, len]) => {
    const w = len * 0.34, ca = Math.cos(a), sa = Math.sin(a), pt = (u, v) => [x + ca * u - sa * v, y + sa * u + ca * v], lf = smooth([pt(0, 0), pt(len * 0.4, -w), pt(len, 0), pt(len * 0.4, w)], true);
    fillInk(g, lf); lace(g, lf, pt(len * 0.5, 0)[0], pt(len * 0.5, 0)[1], [{ k: 1, r: 4, step: 22 }]); punch(g, q => { q.lineWidth = 4; q.lineCap = 'round'; q.beginPath(); q.moveTo(...pt(len * 0.12, 0)); q.lineTo(...pt(len * 0.86, 0)); q.stroke(); [0.3, 0.5, 0.7].forEach(u => { q.beginPath(); q.moveTo(...pt(len * u, 0)); q.lineTo(...pt(len * (u + 0.12), w * 0.6)); q.moveTo(...pt(len * u, 0)); q.lineTo(...pt(len * (u + 0.12), -w * 0.6)); q.stroke(); }); });
  }); CV.branch = c;
  c = mk(W, 130); g = c.getContext('2d'); g.fillStyle = INK; g.beginPath(); g.roundRect(0, 96, W, 26, 8); g.fill(); lace(g, g2 => { g2.beginPath(); g2.rect(0, 96, W, 26); }, 540, 109, [{ k: 1, r: 4, step: 22 }]);
  for (let x = 16; x < W; x += 18 + R() * 22) { const h = 24 + R() * 40; fillInk(g, polyP([[x - 6, 98], [x + (R() - 0.5) * 16, 98 - h], [x + 6, 98]])); }
  [[170, 56], [560, 70], [890, 52]].forEach(([x, h]) => { g.strokeStyle = INK; g.lineWidth = 6; g.beginPath(); g.moveTo(x, 98); g.lineTo(x, 98 - h); g.stroke(); for (let k = 0; k < 5; k++) { const a = k / 5 * 6.283; g.fillStyle = INK; g.beginPath(); g.ellipse(x + Math.cos(a) * 16, 98 - h + Math.sin(a) * 16, 12, 9, a, 0, 7); g.fill(); } punch(g, q => { q.beginPath(); q.arc(x, 98 - h, 6, 0, 7); q.fill(); }); }); CV.ground = c;
  c = mk(170, 250); g = c.getContext('2d'); g.strokeStyle = INK; g.lineWidth = 38; g.lineCap = 'round'; g.beginPath(); g.arc(85, 85, 50, Math.PI * 1.05, Math.PI * 2.35); g.quadraticCurveTo(110, 140, 85, 170); g.stroke(); g.fillStyle = INK; g.beginPath(); g.arc(85, 214, 21, 0, 7); g.fill();
  punch(g, q => { [[40, 70], [60, 36], [100, 36], [130, 70]].forEach(([x, y]) => { q.beginPath(); q.arc(x, y, 5, 0, 7); q.fill(); }); }); CV.qmark = c;
  c = mk(80, 80); g = c.getContext('2d'); fillInk(g, polyP([[40, 2], [50, 30], [78, 40], [50, 50], [40, 78], [30, 50], [2, 40], [30, 30]])); punch(g, q => { q.beginPath(); q.arc(40, 40, 6, 0, 7); q.fill(); }); CV.star = c;
}

// ============================================================ CROW (jointed) and drawing of one frame
const NL = 112, HL = 128, CS = 0.85, STAND = 150 * CS;               // CS = crow size
function aimLocal(p, T) {                                         // neck angle / stretch / head angle so the beak tip reaches T (screen coords) or as near as the neck allows
  const S = p.S || 1, fl = p.flip || 1, c = Math.cos(p.rot || 0), s = Math.sin(p.rot || 0), dx = (T[0] - p.x) / S * fl, dy = (T[1] - p.y) / S;
  const lx = dx * c + dy * s, ly = -dx * s + dy * c, vx = lx - 105, vy = ly + 35, d = Math.hypot(vx, vy) || 1, ux = vx / d, uy = vy / d;
  let px_ = lx - HL * ux, py_ = ly - HL * uy, nx = px_ - 105, ny = py_ + 35, len = Math.hypot(nx, ny);
  const lim = NL * 1.75, lo = NL * 0.5; const L2 = Math.min(lim, Math.max(lo, len)); if (len > 1e-3) { nx *= L2 / len; ny *= L2 / len; } else { nx = 0; ny = -L2; }
  const hp = [105 + nx, -35 + ny], ha = Math.atan2(uy, ux), tip = [hp[0] + HL * Math.cos(ha), hp[1] + HL * Math.sin(ha)];
  return { na: Math.atan2(nx, -ny), ns: L2 / NL, ha, tip, reach: len <= lim };
}
function localToScreen(p, lx, ly) { const S = p.S || 1, fl = p.flip || 1, c = Math.cos(p.rot || 0), s = Math.sin(p.rot || 0); return [p.x + fl * S * (lx * c - ly * s), p.y + S * (lx * s + ly * c)]; }
function drawCrow(g, p) {
  const S = p.S || 1, fl = p.flip || 1; g.save(); g.translate(p.x, p.y); g.scale(fl * S, S); g.rotate(p.rot || 0);
  const tuck = p.tuck || 0, near = p.leg || 0;
  part(g, CV.tail, 160, 50, -118, -6, (p.tail || 0) - 0.05);
  part(g, CV.leg, 30, 8, -19, 48, lerp(-0.1, 1.25, tuck) + near); part(g, CV.leg, 30, 8, 9, 48, lerp(0.07, 1.4, tuck) - near);
  part(g, CV.body, 150, 90, 0, 0);
  g.save(); g.translate(105, -35); g.rotate(p.na || 0); part(g, CV.neck, 35, 120, 0, 0, 0, 1, p.ns || 1);
  g.translate(0, -NL * (p.ns || 1) + 4); g.rotate((p.ha === undefined ? 0 : p.ha) - (p.na || 0)); part(g, CV.head, 45, 80, 0, 0);
  if (p.carry) { const k = (p.carry === true ? 1 : p.carry) / (p.S || 1); g.save(); g.translate(122, 4); g.scale(0.9 * k, 0.9 * k); g.drawImage(CV.stone[0], -50, -50); g.restore(); }
  g.restore();
  part(g, CV.wing, 232, 40, 40, -28, p.wing || 0);
  g.restore();
}

// ============================================================ the stage state of one frame, drawn in four passes
const S = { crow: null, nLand: [], falling: null, bulb: 0, bulbAt: [0, 0], q: 0, qAt: [0, 0], splashes: [], overlay: null, stars: [], ghost: null, band: null, sun: 0, rod: true };
const rootPoseFor = (x, y, extra = {}) => Object.assign({ x, y, S: CS, flip: 1, rot: 0 }, extra);
function nEffAt(t) { return S.nLand.reduce((s, tl) => s + A.ease.inOut((t - tl) / 0.3), 0); }
function water(g, t, n) {
  const h = levelFor(V0 + n * PA), top = G - FLOOR - h, wob = Math.max(0, S.nLand.reduce((s, tl) => s + (t > tl ? Math.exp(-(t - tl) * 3) : 0), 0));
  g.save(); g.beginPath(); for (let y = 0; y <= IH; y += 6) { const x = PCX - wi(y) / 2; y ? g.lineTo(x, G - FLOOR - y) : g.moveTo(x, G - FLOOR - y); } for (let y = IH; y >= 0; y -= 6) g.lineTo(PCX + wi(y) / 2, G - FLOOR - y); g.closePath(); g.clip();
  g.fillStyle = 'rgba(255,226,150,0.3)'; g.fillRect(PCX - 130, G - FLOOR - IH, 260, IH);
  g.fillStyle = 'rgba(255,255,235,0.35)'; g.fillRect(PCX - wi(300) / 2 + 12, G - FLOOR - 420, 10, 380);
  const gr = g.createLinearGradient(0, top, 0, G - FLOOR); gr.addColorStop(0, 'rgba(120,215,232,0.92)'); gr.addColorStop(1, 'rgba(48,160,198,0.92)'); g.fillStyle = gr;
  g.beginPath(); g.moveTo(PCX - 150, G - FLOOR + 4); g.lineTo(PCX - 150, top); for (let x = -150; x <= 150; x += 10) g.lineTo(PCX + x, top + Math.sin(x * 0.07 + t * 5) * (2 + wob * 3.5)); g.lineTo(PCX + 150, G - FLOOR + 4); g.closePath(); g.fill();
  g.strokeStyle = 'rgba(255,255,255,0.8)'; g.lineWidth = 4; g.beginPath(); for (let x = -150; x <= 150; x += 10) { const y = top + Math.sin(x * 0.07 + t * 5) * (2 + wob * 3.5); x === -150 ? g.moveTo(PCX + x, y) : g.lineTo(PCX + x, y); } g.stroke();
  g.strokeStyle = 'rgba(255,255,255,0.3)'; g.lineWidth = 3; for (let k = 0; k < 4; k++) { const yy = top + 22 + k * 36 + Math.sin(t * 2 + k) * 4; if (yy < G - FLOOR - 4) { g.beginPath(); g.moveTo(PCX - 50 + k * 14, yy); g.lineTo(PCX - 14 + k * 14, yy + 10); g.stroke(); } }
  g.restore(); return { h, top };
}
function render(t, n) {
  const g = A.ctx; g.drawImage(SCREEN, 0, 0);
  const fl = 0.1 + 0.025 * Math.sin(t * 7.3) + 0.015 * Math.sin(t * 13.1 + 1), hg = g.createRadialGradient(540, 760, 20, 540, 860, 900); hg.addColorStop(0, 'rgba(255,248,200,' + (fl * 2.2) + ')'); hg.addColorStop(1, 'rgba(255,248,200,0)'); g.fillStyle = hg; g.fillRect(0, 0, W, 1660);
  // film pass: translucent colour (water, glass, halos, bulb glass)
  g.save(); applyView(g);
  const sunG = g.createRadialGradient(900, 360, 20, 900, 360, 260); sunG.addColorStop(0, 'rgba(255,235,140,0.55)'); sunG.addColorStop(1, 'rgba(255,235,140,0)'); g.fillStyle = sunG; g.fillRect(600, 60, 480, 600);
  const wl = water(g, t, n);
  if (S.bulb > 0.01) { const [bx, by] = S.bulbAt, s = A.ease.outBack(S.bulb); g.save(); g.translate(bx, by); g.scale(s, s); const bg = g.createRadialGradient(0, 0, 10, 0, 0, 150); bg.addColorStop(0, 'rgba(255,240,150,0.9)'); bg.addColorStop(1, 'rgba(255,230,120,0)'); g.fillStyle = bg; g.beginPath(); g.arc(0, 0, 150, 0, 7); g.fill(); g.fillStyle = 'rgba(255,214,70,0.95)'; g.beginPath(); g.arc(0, 0, 46, 0, 7); g.fill(); g.restore(); }
  S.splashes.forEach(sp => { const u = sp.u; if (u <= 0 || u >= 1) return; g.fillStyle = 'rgba(120,215,232,' + (0.85 * (1 - u)) + ')'; for (let k = 0; k < 7; k++) { const a = -0.4 - k * 0.38, v = 70 + (k % 3) * 36; g.beginPath(); g.arc(sp.x + Math.cos(a) * v * u, sp.y + Math.sin(a) * v * u + 220 * u * u, 7 * (1 - u * 0.5), 0, 7); g.fill(); } });
  if (S.band) { const b = S.band; g.fillStyle = 'rgba(255,255,255,' + (0.5 * b.a) + ')'; g.fillRect(b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0); g.strokeStyle = 'rgba(201,71,43,' + b.a + ')'; g.lineWidth = 4; g.setLineDash([12, 8]); g.strokeRect(b.x0, b.y0, b.x1 - b.x0, b.y1 - b.y0); g.setLineDash([]); }
  g.restore();
  // shadow pass: everything black, then soft edge + core
  SG.clearRect(0, 0, W, H); SG.save(); applyView(SG);
  SG.save(); SG.translate(900, 360); SG.rotate(t * 0.15); SG.drawImage(CV.sun, -200, -200); SG.restore();
  SG.save(); SG.translate(40, 90); SG.rotate(0.025 * Math.sin(t * 0.9)); SG.drawImage(CV.branch, 0, 0); SG.restore();
  SG.drawImage(CV.ground, 0, G - 98); SG.drawImage(CV.ground, 0, G - 98);
  SG.drawImage(CV.pitcher, PCX - 220, G - 540);
  const placed = S.nLand.filter(tl => t >= tl).length; for (let i = 0; i < placed; i++) { const sl = SLOTS[i]; SG.drawImage(CV.stone[i % 3], PCX + sl[0] - PR, G - FLOOR - sl[1] - PR, PR * 2, PR * 2); }
  [[PILE - 46, G - 38, 0], [PILE + 44, G - 38, 1], [PILE - 2, G - 106, 2], [PILE - 112, G - 34, 1]].forEach(([x, y, k]) => SG.drawImage(CV.stone[k], x - PR, y - PR, PR * 2, PR * 2));
  if (S.falling) SG.drawImage(CV.stone[S.falling.k % 3], S.falling.x - PR, S.falling.y - PR, PR * 2, PR * 2);
  if (S.ghostStone) SG.drawImage(CV.stone[0], S.ghostStone[0] - PR, S.ghostStone[1] - PR, PR * 2, PR * 2);
  if (S.crow) { const p = S.crow; if (S.rod) { SG.strokeStyle = INK; SG.lineWidth = 7; SG.lineCap = 'round'; SG.beginPath(); SG.moveTo(p.x - 4, p.y + 38); SG.lineTo(p.x + 40, 1760); SG.stroke(); } drawCrow(SG, p); }
  if (S.q > 0.01) { const s = A.ease.outBack(S.q); SG.save(); SG.translate(S.qAt[0], S.qAt[1] + Math.sin(t * 5) * 6); SG.scale(s * 0.62, s * 0.62); SG.rotate(0.12 * Math.sin(t * 3)); SG.drawImage(CV.qmark, -85, -125); SG.restore(); }
  if (S.bulb > 0.01) { const [bx, by] = S.bulbAt, s = A.ease.outBack(S.bulb); SG.save(); SG.translate(bx, by); SG.scale(s, s); SG.fillStyle = INK; SG.beginPath(); SG.roundRect(-20, 44, 40, 34, 6); SG.fill(); SG.lineWidth = 6; SG.strokeStyle = INK; SG.lineCap = 'round'; SG.beginPath(); SG.arc(0, 0, 50, 0, 7); SG.stroke();
    for (let k = 0; k < 10; k++) { const a = -1.1 - k * 0.5 + (k > 4 ? 0 : 0); SG.beginPath(); SG.moveTo(Math.cos(a) * 70, Math.sin(a) * 70); SG.lineTo(Math.cos(a) * 100, Math.sin(a) * 100); SG.stroke(); } SG.beginPath(); SG.moveTo(-14, 26); SG.lineTo(-6, 0); SG.lineTo(6, 14); SG.lineTo(14, -10); SG.stroke(); SG.restore(); }
  S.stars.forEach(s => { if (s.u > 0 && s.u < 1) { SG.save(); SG.translate(s.x, s.y); SG.rotate(s.u * 2); SG.scale(Math.sin(s.u * Math.PI) * s.k, Math.sin(s.u * Math.PI) * s.k); SG.drawImage(CV.star, -40, -40); SG.restore(); } });
  SG.restore();
  g.save(); g.filter = 'blur(7px)'; g.globalAlpha = 0.3; g.drawImage(SH, 0, 0); g.filter = 'blur(1.3px)'; g.globalAlpha = 0.96; g.drawImage(SH, 0, 0); g.restore();
  g.save(); applyView(g); if (S.overlay) S.overlay(g, t); g.restore();
  g.drawImage(FRAME, 0, 0);
  LABELS.forEach(a => drawLabel(...a)); LABELS.length = 0;
}

// ============================================================ build once
export function khoiTao(api) {
  A = api; const R = api.rng('theater'); SH = mk(W, H); SG = SH.getContext('2d'); bakeStage(R); bakeParts(R); api.renderer.setClearColor(0xffdc8e, 1);
}

// ============================================================ SHOTS (edit these for a new topic)
const RIM = G - 490;                                                 // y of the pitcher rim
const PERCH = [PCX - 70, RIM - STAND];                                // body centre when the crow stands on the left rim
function pebbleTrip(tc, i, T0, T) {                                  // one swoop: pick at the pile, carry to the mouth, drop, fly back. returns pose + falling pebble
  const u = (tc - T0) / T, pick = [PILE - 118, G - 330], mouth = [PCX - 112, RIM - 170 - 0];
  let x, y, carry = false, ph = 0;
  if (u < 0) return null;
  if (u < 0.2) { x = pick[0]; y = pick[1] + 14 * Math.sin(u / 0.2 * Math.PI); carry = u > 0.1; }
  else if (u < 0.58) { const k = A.ease.inOut((u - 0.2) / 0.38); x = lerp(pick[0], mouth[0], k); y = lerp(pick[1], mouth[1], k) - 90 * Math.sin(k * Math.PI); carry = true; }
  else { const k = A.ease.inOut((u - 0.58) / 0.42); x = lerp(mouth[0], pick[0], k); y = lerp(mouth[1], pick[1], k) - 70 * Math.sin(k * Math.PI); }
  return { x, y, carry, u };
}
const SHOTS = {
  // 1. hook: the crow flies in over the dry field, lands and looks at a pitcher with only a little water
  crow_arrives(tc, api) {
    VIEW = { s: (1 + 0.035 * api.u) * BS, fx: 540, fy: 1000, sx: 540, sy: 1000 };
    const u1 = api.ease.out(Math.min(1, tc / 2.6)), land = tc >= 2.6;
    let x = lerp(-260, CSX, u1), y = lerp(520, G - STAND, Math.pow(u1, 1.4));
    const turn = tc > 3.0, p = rootPoseFor(x, y, { flip: turn ? -1 : 1, rot: land ? 0 : -0.12 * (1 - u1), tuck: land ? 0 : 1 - win(tc, 2.0, 2.6), wing: land ? 0.06 : 0.25 + 0.9 * Math.sin(tc * 15), tail: land ? 0 : 0.1 * Math.sin(tc * 15) });
    if (land) { p.y = G - STAND - Math.max(0, Math.sin((tc - 2.6) * 10)) * 22 * (1 - win(tc, 2.6, 3.0)); const k = api.ease.inOut(win(tc, 3.2, 4.0)); Object.assign(p, { na: lerp(0.15, 0.42, k), ns: 1, ha: lerp(0.1, 0.06, k) }); }
    else { p.na = 0.35; p.ns = 1; p.ha = 0.25; }
    S.crow = p; S.rod = tc > 2.4;
    S.q = win(tc, 4.4, 4.8); S.qAt = [CSX - 130, G - 520];
    label(L(0), CSX + 20, G - 480, { pop: win(tc, 3.0, 3.4), to: [CSX + 6, G - 380], rot: 2 });
    label(L(1), PCX + 10, G - 610, { pop: win(tc, 4.0, 4.4), to: [PCX + 30, G - 215], rot: -3 });
    S.overlay = null; S.n = 0; S.hop = [[x - 190, y - 200, x + 190, y + 150]];
  },
  // 2. the crow perches on the rim and stretches its neck: the water is too far down
  cant_reach(tc, api) {
    VIEW = { s: (1.03 + 0.03 * api.u) * BS, fx: 540, fy: 1000, sx: 540, sy: 1000 };
    const jump = win(tc, 0.6, 1.5), jx = lerp(CSX, PERCH[0], api.ease.inOut(jump)), jy = lerp(G - STAND, PERCH[1], api.ease.inOut(jump)) - 160 * Math.sin(jump * Math.PI);
    const p = rootPoseFor(jx, jy, { flip: jump < 0.02 ? -1 : 1, rot: jump > 0 && jump < 1 ? -0.2 : 0, tuck: jump > 0 && jump < 0.9 ? 1 : 0, wing: jump > 0 && jump < 1 ? 0.2 + 0.9 * Math.sin(tc * 16) : 0.05 });
    const tr = win(tc, 1.9, 2.8), wig = 14 * Math.sin(tc * 9) * win(tc, 2.8, 4.6) * (1 - win(tc, 4.6, 5.0)), surf = G - FLOOR - levelFor(V0);
    const tgt = [PCX + 28, lerp(RIM - 40, surf, api.ease.inOut(tr)) + wig], a = aimLocal(p, tgt);
    if (jump >= 1) { const k = api.ease.inOut(win(tc, 1.7, 2.3)); Object.assign(p, { na: lerp(0.3, a.na, k), ns: lerp(1, a.ns, k), ha: lerp(0.2, a.ha, k) }); } else Object.assign(p, { na: 0.3, ns: 1, ha: 0.2 });
    S.crow = p; S.rod = jump > 0.99;
    const tip = localToScreen(p, a.tip[0], a.tip[1]);
    S.overlay = (g) => { const al = win(tc, 3.0, 3.5); if (al <= 0) return; g.save(); g.globalAlpha = al; g.strokeStyle = RED; g.lineWidth = 6; g.setLineDash([14, 10]); g.beginPath(); g.moveTo(PCX + 28, tip[1] + 14); g.lineTo(PCX + 28, surf - 4); g.stroke(); g.setLineDash([]); [[tip[1] + 14, 1], [surf - 4, -1]].forEach(([yy, d]) => { g.beginPath(); g.moveTo(PCX + 28, yy); g.lineTo(PCX + 16, yy + 18 * d); g.lineTo(PCX + 40, yy + 18 * d); g.closePath(); g.fillStyle = RED; g.fill(); }); g.restore(); };
    label(L(0), PCX + 255, surf + 75, { pop: win(tc, 1.0, 1.4), to: [PCX + 60, surf + 20], rot: 2 });
    label(L(1), PCX + 255, (tip[1] + surf) / 2 - 30, { pop: win(tc, 3.4, 3.8), rot: -3 });
    S.q = win(tc, 4.8, 5.2); S.qAt = [PCX - 200, RIM - 260]; S.n = 0; S.hop = [[p.x - 190, p.y - 150, p.x + 190, tip[1] + 60]];
  },
  // 3. a light bulb pops up: pebbles! the crow walks to the pile and picks one
  idea(tc, api) {
    VIEW = { s: (1.02) * BS, fx: 540, fy: 1000, sx: 540, sy: 1000 };
    const land = win(tc, 0, 1.3), lx = lerp(PERCH[0], CSX + 20, api.ease.inOut(land)), ly = lerp(PERCH[1], G - STAND, api.ease.in(land)) - 120 * Math.sin(land * Math.PI) * (1 - land);
    const tIdea = cue('idea', 1.2), walk = win(tc, tIdea + 1.0, tIdea + 2.0), wx = lerp(lx, PILE - 170, api.ease.inOut(walk));
    const hop = walk > 0 && walk < 1 ? Math.abs(Math.sin(tc * 11)) * 18 : 0;
    const p = rootPoseFor(wx, ly - hop, { flip: 1, rot: land < 1 ? -0.1 * (1 - land) : 0, tuck: land > 0 && land < 0.85 ? 1 : 0, wing: land < 1 ? 0.25 + 0.9 * Math.sin(tc * 15) : 0.05, leg: walk > 0 && walk < 1 ? 0.35 * Math.sin(tc * 11) : 0 });
    const pick = win(tc, tIdea + 2.2, tIdea + 3.1), tgt = [PILE - 40, lerp(G - 230, G - 112, api.ease.inOut(pick < 0.5 ? pick * 2 : 1 - (pick - 0.5) * 2 * 0.3))]; const a = aimLocal(p, pick > 0 ? tgt : [PILE - 150, G - 260]);
    const look = api.ease.inOut(win(tc, 1.2, 1.9)); Object.assign(p, { na: lerp(0.2, a.na, look), ns: lerp(1, a.ns, look), ha: lerp(0.2, a.ha, look), carry: pick > 0.55 });
    S.crow = p; S.rod = land >= 1; S.bulb = win(tc, tIdea, tIdea + 0.45) * (1 - win(tc, tIdea + 2.6, tIdea + 3.0)); S.bulbAt = [CSX + 20, G - 560 + 8 * Math.sin(tc * 4)];
    S.stars = [0, 1, 2, 3].map(i => ({ x: CSX + 20 + Math.cos(i * 1.6) * 140, y: G - 560 + Math.sin(i * 1.6) * 100, k: 0.9, u: win(tc, tIdea + 0.2 + i * 0.12, tIdea + 0.9 + i * 0.12) }));
    label(L(0), CSX + 60, G - 700, { pop: win(tc, tIdea + 0.4, tIdea + 0.8) * (1 - win(tc, tIdea + 2.6, tIdea + 3.0)), rot: -3, size: 52 });
    label(L(1), PILE - 20, G - 300, { pop: win(tc, tIdea + 1.4, tIdea + 1.8), to: [PILE, G - 130], rot: 2 }); S.n = 0; S.hop = [[p.x - 190, p.y - 150, p.x + 190, p.y + 160]];
  },
  // 4. the crow swoops back and forth dropping stones into the pitcher; the water climbs (maths from the pitcher's real width)
  drop_stones(tc, api) {
    VIEW = { s: (1.0 + 0.02 * api.u) * BS, fx: 540, fy: 1000, sx: 540, sy: 1000 };
    const starts = [0.3, 1.3, 2.3, 3.2, 4.0, 4.8, 5.6, 6.4], Ts = [1.0, 1.0, 0.9, 0.8, 0.8, 0.8, 0.8, 0.8]; S.nLand = []; let pose = null, falling = null; S.splashes = []; S.stars = [];
    starts.forEach((t0, i) => {
      const T = Ts[i], tr = t0 + 0.58 * T, tl = tr + 0.32 * T; S.nLand.push(tl);
      const tp = pebbleTrip(tc, i, t0, T); if (tp && tc < t0 + T + 0.5) { if (!pose || tp.u < 1) pose = tp; }
      if (tc >= tr && tc < tl) { const k = (tc - tr) / (tl - tr), sl = SLOTS[i], x0 = PCX - 6, y0 = RIM - 40; falling = { k: i, x: lerp(x0, PCX + sl[0], k), y: lerp(y0, G - FLOOR - sl[1], k * k) }; }
      S.splashes.push({ x: PCX + SLOTS[i][0], y: G - FLOOR - levelFor(V0 + i * PA) - 6, u: (tc - tl) / 0.55 }); S.stars.push({ x: PCX + (i % 2 ? 90 : -90), y: RIM - 30 - (i % 3) * 22, k: 0.7, u: (tc - tl) / 0.5 });
    });
    S.falling = falling;
    let cur = null; starts.forEach((t0, i) => { const T = Ts[i]; if (tc >= t0 && tc < t0 + T) cur = { i, t0, T }; });
    if (!cur) { const last = starts.length - 1; cur = tc < starts[0] ? { i: 0, t0: starts[0], T: Ts[0] } : { i: last, t0: starts[last], T: Ts[last] + 0.01 }; }
    const tp = pebbleTrip(tc < cur.t0 ? cur.t0 : Math.min(tc, cur.t0 + cur.T * 0.999 + (tc > cur.t0 + cur.T ? 0.6 * cur.T : 0)), cur.i, cur.t0, cur.T) || { x: PILE - 118, y: G - 330, carry: false, u: 0 };
    const p = rootPoseFor(tp.x, tp.y, { flip: 1, rot: -0.12, tuck: 1, wing: 0.3 + 0.8 * Math.sin(tc * 12), tail: 0.08 * Math.sin(tc * 12), carry: tp.carry });
    const toPile = tp.u < 0.2 || tp.u > 0.85, tgt = toPile ? [PILE - 52, G - 112] : [PCX, RIM - 30], a = aimLocal(p, tgt);
    Object.assign(p, { na: a.na, ns: a.ns, ha: a.ha }); S.crow = p; S.rod = false;
    const nShown = Math.min(8, S.nLand.filter(tl => tc >= tl).length);
    label(L(0).replace('{n}', nShown), PCX + 230, G - 640, { pop: win(tc, 0.9, 1.3), rot: 2, size: 50 });
    label(L(1), PCX + 255, G - 190, { pop: win(tc, 3.4, 3.8), to: [PCX + 70, G - FLOOR - levelFor(V0 + nEffAt(tc) * PA)], rot: -2 });
    S.hop = [[p.x - 190, p.y - 150, p.x + 190, p.y + 160]];
  },
  // 5. zoom in: one stone, one slab of water. A stone takes up space, so the water must rise by exactly that much room.
  why_rises(tc, api) {
    const z = api.ease.inOut(win(tc, 0, 1.0)); VIEW = { s: lerp(1, 1.32, z) * BS, fx: PCX + 60, fy: G - 330, sx: 540, sy: lerp(1000, 690, z) };
    const tD = cue('space', 1.6); S.nLand = [-9, -9, -9, -9, tD + 0.45]; const n4 = 4, a = PA, hOld = levelFor(V0 + n4 * a), hNew = levelFor(V0 + 5 * a), topOld = G - FLOOR - hOld, topNew = G - FLOOR - hNew;
    S.crow = null; S.falling = null; const k = win(tc, tD, tD + 0.45), sl = SLOTS[4];
    if (tc < tD + 0.45) { const hover = tc < tD ? [PCX - 6, topOld - 150 + 8 * Math.sin(tc * 3)] : null; if (hover) S.ghostStone = hover; else S.falling = { k: 4, x: PCX - 6 + (PCX + sl[0] - (PCX - 6)) * k, y: lerp(topOld - 150, G - FLOOR - sl[1], k * k) }; } else S.ghostStone = null;
    const bandA = win(tc, tD + 0.9, tD + 1.4), wB = wi(hNew) , wm = 2 * PR * Math.sqrt(1) , m = api.ease.inOut(win(tc, tD + 1.6, tD + 3.2));
    S.band = { a: bandA, x0: PCX - wi(hOld + 5) / 2, x1: PCX + wi(hOld + 5) / 2, y0: topNew, y1: topOld };
    S.splashes = [{ x: PCX + sl[0], y: topOld, u: (tc - tD - 0.45) / 0.55 }]; S.stars = [];
    const wb = wi((hOld + hNew) / 2), gw = lerp(2 * PR, wb, m), gh = PA / gw, gx = lerp(PCX + 250, PCX, m), gy = lerp(G - 330, (topOld + topNew) / 2, m);
    S.overlay = (g, t) => { if (t < tD + 1.0) return; const al = win(t, tD + 1.0, tD + 1.5) * (1 - win(t, tD + 4.0, tD + 4.4)); g.save(); g.globalAlpha = al; g.strokeStyle = RED; g.lineWidth = 5; g.setLineDash([10, 8]); g.fillStyle = 'rgba(255,255,255,0.4)'; g.beginPath(); g.roundRect(gx - gw / 2, gy - gh / 2, gw, gh, Math.max(3, Math.min(gw, gh) / 2 * (1 - m * 0.9))); g.fill(); g.stroke(); g.setLineDash([]);
      g.beginPath(); g.moveTo(PCX + 120, topOld - 4); g.lineTo(PCX + 120, topNew + 4); g.stroke(); g.beginPath(); g.moveTo(PCX + 120, topNew - 6); g.lineTo(PCX + 108, topNew + 14); g.lineTo(PCX + 132, topNew + 14); g.closePath(); g.fillStyle = RED; g.fill(); g.restore(); };
    label(L(0), PCX - 150, topOld - 260, { pop: win(tc, 0.5, 0.9) * (1 - win(tc, tD + 0.6, tD + 0.9)), rot: -3, to: [PCX - 6, topOld - 160] });
    label(L(1), PCX + 245, G - 590, { pop: win(tc, tD + 1.5, tD + 1.9), rot: 2, to: [PCX + 120, (topOld + topNew) / 2] });
    label(L(2), PCX + 255, G - 250, { pop: win(tc, tD + 2.2, tD + 2.6) * (1 - win(tc, tD + 3.4, tD + 3.7)), rot: -2 });
    S.n_override = nEffAt(tc); S.hop = [[PCX - 200, G - 560, PCX + 200, G]];
  },
  // 6. the water is high enough: the crow drinks, hops with joy and flies away
  drink_happy(tc, api) {
    VIEW = { s: (1.02 + 0.02 * api.u) * BS, fx: 540, fy: 1000, sx: 540, sy: 1000 };
    S.nLand = [-9, -9, -9, -9, -9, -9, -9, -9]; const fly = win(tc, 0, 1.4), surf = G - FLOOR - levelFor(V0 + 8 * PA);
    const away = win(tc, api.dur - 2.6, api.dur - 0.4), ax = lerp(PERCH[0], 1300, api.ease.in(away)), ay = lerp(PERCH[1], 380, api.ease.in(away));
    let x = lerp(1300, PERCH[0], api.ease.out(fly)), y = lerp(520, PERCH[1], api.ease.out(fly)) - 110 * Math.sin(fly * Math.PI);
    if (fly >= 1) { x = ax; y = ay; } const air = fly < 1 || away > 0;
    const hopJ = win(tc, 4.3, 5.1) * (1 - away); if (hopJ > 0 && hopJ < 1) y -= 40 * Math.sin(hopJ * Math.PI * 2) ;
    const p = rootPoseFor(x, y, { flip: air && fly < 1 ? -1 : 1, rot: air ? (away > 0 ? -0.3 : 0.1) : 0, tuck: air ? 1 : 0, wing: air ? 0.3 + 0.95 * Math.sin(tc * 16) : (hopJ > 0 && hopJ < 1 ? 0.4 + 0.8 * Math.sin(tc * 14) : 0.04) });
    if (fly < 1) p.flip = -1; const dip = Math.sin(tc * 5.5) * 10 * win(tc, 2.0, 4.0) * (1 - win(tc, 4.0, 4.2));
    const a = aimLocal(p, [PCX + 32, surf + 2 + dip]), kk = api.ease.inOut(win(tc, 1.5, 2.2)) * (1 - api.ease.inOut(win(tc, 4.2, 4.8)));
    Object.assign(p, { na: lerp(0.15, a.na, kk), ns: lerp(1, a.ns, kk), ha: lerp(0.15, a.ha, kk) }); if (!air) p.flip = 1;
    S.crow = p; S.rod = fly >= 1 && away === 0;
    S.stars = [0, 1, 2, 3, 4].map(i => ({ x: PERCH[0] + 60 + Math.cos(i * 1.3 + 0.4) * 190, y: PERCH[1] - 120 + Math.sin(i * 1.3) * 150, k: 1, u: win(tc, 4.5 + i * 0.12, 5.3 + i * 0.12) }));
    label(L(0), PCX + 235, surf - 60, { pop: win(tc, 2.6, 3.0) * (1 - win(tc, 4.6, 4.9)), rot: 2, to: [PCX + 40, surf + 8] });
    label(L(1), 560, 520, { pop: win(tc, 5.3, 5.8), rot: -2, size: 50 });
    S.hop = [[p.x - 190, p.y - 150, p.x + 190, p.y + 160]];
  },
};
const ORDER = ['crow_arrives', 'cant_reach', 'idea', 'drop_stones', 'why_rises', 'drink_happy'];

// ============================================================ every frame
export function ve(t, api) {
  A = api; const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  Object.assign(S, { crow: null, nLand: [], falling: null, bulb: 0, q: 0, splashes: [], overlay: null, stars: [], ghostStone: null, band: null, n_override: undefined, hop: [], rod: true });
  f(api.tCanh, api);
  render(api.tCanh, S.n_override !== undefined ? S.n_override : nEffAt(api.tCanh));
  flash(api.tCanh);
}
// boxes of the main subject for the checker (cut by the frame edge, subtitle over it)
export function hop(t, api) {
  return (S.hop || []).map(b => { const a = w2s(b[0], b[1]), c = w2s(b[2], b[3]); return [a[0], a[1], c[0], c[1]]; }).filter(b => (b[0] + b[2]) / 2 > 100 && (b[0] + b[2]) / 2 < 980);
}
