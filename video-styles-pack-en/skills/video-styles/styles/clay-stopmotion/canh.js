// clay-stopmotion: a plasticine world shot frame by frame. Lumpy round clay objects with fingerprints, soft daylight studio,
// motion that changes only 12 times a second (held 2-3 frames) with a hand-nudged wobble, a wooden desk and a painted cardboard backdrop.
// Sample topic: "Why does popcorn pop?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (fingerprint bump texture, lumpy clay meshes, step clock, put() wobble, plaque labels, camera, hop).
//   - Replace the OBJECTS part (kernel, pot, bowl, popcorn, buddy "Pip") with your own clay props, and edit the SHOTS table.
//   - Each scene of kich-ban.json names a "shot"; every word in the picture comes from the scene's "labels" so a translation only edits JSON.
//   - The picture must be a function of t only: no Math.random, Date, timers. Build meshes once in khoiTao(); in ve() only pose them with put().

export const options = { subtitleStyle: 'pop', transition: 'dip', transitionColor: '#fff1d6' };

// ============================================================ SHARED HELPERS (keep)
let T, scene, cam, A = null, BUMP = null, TEX = null;
let S = 0, TS = 0, UID = 0;                                      // stop-motion step index (12 per second) and the stepped scene time
const C = {                                                      // palette (STYLE.md "Look")
  wood: '#d9a463', wall: '#bfe6f5', red: '#ec4b3c', yellow: '#ffc61f', hull: '#e9a21b', cream: '#fff0cf', blue: '#3f8be0', green: '#58bd57',
  teal: '#2fb5aa', orange: '#f58a2b', pink: '#ff8fa3', white: '#fbf7ee', skin: '#ffb78a', brown: '#6b3a1c', ink: '#4a2a14',
};
const V = (x, y, z) => new T.Vector3(x, y, z);
const clamp01 = (x) => Math.min(1, Math.max(0, x));

function makeNoise(api, seed) {                                  // smooth deterministic 3D noise in [-1, 1]: a few sines in random directions
  const r = api.rng('noise' + seed), ds = [];
  for (let k = 0; k < 5; k++) { let x = r() * 2 - 1, y = r() * 2 - 1, z = r() * 2 - 1; const l = Math.hypot(x, y, z) || 1, f = 1.6 + r() * 2.4; ds.push([x / l * f, y / l * f, z / l * f, r() * 6.283]); }
  return (x, y, z) => { let s = 0; for (const d of ds) s += Math.sin(d[0] * x + d[1] * y + d[2] * z + d[3]); return s / 5 * 1.6; };
}
// lumpy clay: push every vertex along its normal by smooth noise, tint it a little (marbling), and average normals on seams
function lump(api, g, amp, seed, tint = 0.07) {
  const pos = g.attributes.position, nor = g.attributes.normal, n = pos.count, nz = makeNoise(api, seed), nz2 = makeNoise(api, seed + 'c'), keys = [], col = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i); keys.push(Math.round(x * 400) + ',' + Math.round(y * 400) + ',' + Math.round(z * 400));
    const d = nz(x * 2, y * 2, z * 2) * amp; pos.setXYZ(i, x + nor.getX(i) * d, y + nor.getY(i) * d, z + nor.getZ(i) * d);
    const b = 1 + tint * nz2(x * 2.6, y * 2.6, z * 2.6); col[i * 3] = col[i * 3 + 1] = col[i * 3 + 2] = b;
  }
  g.computeVertexNormals();
  const nn = g.attributes.normal, acc = new Map();
  for (let i = 0; i < n; i++) { const a = acc.get(keys[i]) || [0, 0, 0]; a[0] += nn.getX(i); a[1] += nn.getY(i); a[2] += nn.getZ(i); acc.set(keys[i], a); }
  for (let i = 0; i < n; i++) { const a = acc.get(keys[i]), l = Math.hypot(a[0], a[1], a[2]) || 1; nn.setXYZ(i, a[0] / l, a[1] / l, a[2] / l); }
  g.setAttribute('color', new T.BufferAttribute(col, 3)); return g;
}
// fingerprint / thumb-dent bump texture (made once on a canvas, seeded)
function makeBump(api) {
  const c = document.createElement('canvas'); c.width = c.height = 512; const g = c.getContext('2d'), r = api.rng('bump');
  g.fillStyle = '#808080'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 2600; i++) { const x = r() * 512, y = r() * 512, l = 5 + r() * 16, a = r() * 6.283; g.strokeStyle = r() < 0.5 ? 'rgba(40,40,40,0.20)' : 'rgba(220,220,220,0.20)'; g.lineWidth = 1 + r() * 2; g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke(); }
  for (let k = 0; k < 16; k++) {                                  // fingerprint ridges: concentric wobbly ellipses
    const cx = r() * 512, cy = r() * 512, sx = 0.7 + r() * 0.6, rot = r() * 3.14;
    for (let rad = 6; rad < 70; rad += 5.5) { g.strokeStyle = (rad / 5.5 | 0) % 2 ? 'rgba(60,60,60,0.38)' : 'rgba(210,210,210,0.30)'; g.lineWidth = 2.2; g.beginPath(); g.ellipse(cx, cy, rad * sx, rad, rot, 0.3, 6.0); g.stroke(); }
  }
  for (let k = 0; k < 26; k++) { const x = r() * 512, y = r() * 512, rad = 18 + r() * 34, gr = g.createRadialGradient(x, y, 0, x, y, rad); gr.addColorStop(0, 'rgba(50,50,50,0.55)'); gr.addColorStop(0.7, 'rgba(120,120,120,0.18)'); gr.addColorStop(1, 'rgba(128,128,128,0)'); g.fillStyle = gr; g.fillRect(x - rad, y - rad, rad * 2, rad * 2); }
  const t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = 4; return t;
}
const MC = {};
function cm(hex, o = {}) {                                       // clay material (cached)
  const key = hex + JSON.stringify(o); if (MC[key]) return MC[key];
  return MC[key] = new T.MeshStandardMaterial(Object.assign({ color: hex, roughness: 0.82, metalness: 0, bumpMap: BUMP, bumpScale: 3.2, vertexColors: true }, o));
}
function reg(o) { o.userData.id = ++UID; o.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } }); return o; }
function blob(r, hex, seed, sx = 1, sy = 1, sz = 1, o = {}) {    // a lumpy clay ball (optionally squashed)
  const g = lump(A, new T.SphereGeometry(r, 40, 28), r * (o.amp || 0.07), seed, o.tint === undefined ? 0.07 : o.tint), m = new T.Mesh(g, cm(hex, o.mat)); m.scale.set(sx, sy, sz); return m;
}
function sausage(len, r, hex, seed) {                            // clay rod along +y (centre at the origin)
  const m = new T.Mesh(lump(A, new T.CapsuleGeometry(r, len, 8, 16), r * 0.12, seed), cm(hex)); return m;
}
const gset = (o, x, y, z) => { o.position.set(x, y, z); return o; };
// step clock: every picture is drawn for the held time TS (12 steps a second) and each moving thing is nudged a little at every step (hand wobble)
function stepClock(api) { S = Math.floor(api.tCanh * 12 + 1e-6); TS = S / 12; }
function put(o, x, y, z, rx = 0, ry = 0, rz = 0, s = 1, j = 1) {
  const R = A.rng('j' + o.userData.id + ':' + A.canh + ':' + S), k = (R() - 0.5) * 2 * 0.012 * j;
  const sc = Array.isArray(s) ? s : [s, s, s];
  o.position.set(x + (R() - 0.5) * 0.02 * j, y + (R() - 0.5) * 0.012 * j, z + (R() - 0.5) * 0.02 * j);
  o.rotation.set(rx + (R() - 0.5) * 0.045 * j, ry + (R() - 0.5) * 0.045 * j, rz + (R() - 0.5) * 0.045 * j);
  o.scale.set(sc[0] * (1 + (R() - 0.5) * 0.035 * j + k), sc[1] * (1 + (R() - 0.5) * 0.035 * j - k), sc[2] * (1 + (R() - 0.5) * 0.035 * j));
  o.visible = true; return o;
}
const hide = (...os) => os.forEach(o => { if (o) o.visible = false; });
const px = (p3) => { const v = p3.clone().project(cam); return [(v.x * 0.5 + 0.5) * A.W, (1 - (v.y * 0.5 + 0.5)) * A.H]; };
// camera: positions are held per step too (a tripod nudged between photos)
function camAt(p0, p1, l0, l1, dur) {
  const e = A.ease.inOut(clamp01(TS / Math.max(0.1, dur || A.dur))), L = (a, b) => A.lerp(a, b, e), R = A.rng('cam' + A.canh + ':' + S);
  cam.position.set(L(p0[0], p1[0]) + (R() - 0.5) * 0.012, L(p0[1], p1[1]) + (R() - 0.5) * 0.012, L(p0[2], p1[2]));
  cam.lookAt(L(l0[0], l1[0]), L(l0[1], l1[1]), L(l0[2], l1[2])); cam.updateMatrixWorld();
}
// clay name plaque with a leader line to a 3D point; u = 0..1 pop-in progress (0 = hidden)
function plaque(txt, p3, dx, dy, u, col = C.yellow, fy) {
  if (!txt || u <= 0) return;
  const [x, y] = px(p3), g = A.ctx, R = A.rng('pl' + txt + ':' + S), fs = 54; g.font = '900 ' + fs + 'px ' + A.font;
  const w = g.measureText(txt).width + 78, h = fs + 44; let bx = x + dx, by = y + dy; bx = A.clamp(bx, 30 + w / 2, A.W - 30 - w / 2); by = fy !== undefined ? fy : A.clamp(by, 340, 1240);
  const e = A.ease.outBack(clamp01(u)), s = 0.5 + 0.5 * e;
  g.save(); g.globalAlpha = clamp01(u * 4); g.lineCap = 'round';
  g.strokeStyle = C.ink; g.lineWidth = 9; g.beginPath(); g.moveTo(x, y); g.lineTo(bx + (x - bx) * (1 - clamp01(u * 1.5)) * 0.3, by); g.stroke();
  g.fillStyle = col; g.strokeStyle = C.ink; g.lineWidth = 7; g.beginPath(); g.arc(x, y, 15, 0, 6.283); g.fill(); g.stroke();
  g.translate(bx + (R() - 0.5) * 5, by + (R() - 0.5) * 5); g.rotate((R() - 0.5) * 0.03); g.scale(s, s);
  g.shadowColor = 'rgba(70,40,10,0.30)'; g.shadowBlur = 16; g.shadowOffsetY = 9;
  const j = () => (R() - 0.5) * 7; g.fillStyle = '#fff3d6'; g.strokeStyle = C.ink; g.lineWidth = 8; g.lineJoin = 'round';
  g.beginPath(); g.moveTo(-w / 2 + 26 + j(), -h / 2 + j()); g.lineTo(w / 2 - 26 + j(), -h / 2 + j()); g.quadraticCurveTo(w / 2 + j(), -h / 2, w / 2 + j(), -h / 2 + 26);
  g.lineTo(w / 2 + j(), h / 2 - 26); g.quadraticCurveTo(w / 2, h / 2, w / 2 - 26 + j(), h / 2 + j()); g.lineTo(-w / 2 + 26 + j(), h / 2 + j());
  g.quadraticCurveTo(-w / 2, h / 2, -w / 2 + j(), h / 2 - 26); g.lineTo(-w / 2 + j(), -h / 2 + 26); g.quadraticCurveTo(-w / 2, -h / 2, -w / 2 + 26 + j(), -h / 2 + j()); g.closePath(); g.fill(); g.shadowColor = 'transparent'; g.stroke();
  g.fillStyle = col; g.beginPath(); g.arc(-w / 2 + 30, 0, 12, 0, 6.283); g.fill();
  g.fillStyle = C.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 14, 4); g.restore();
}
function haloTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64); return new T.CanvasTexture(c);
}

// ============================================================ OBJECTS: the clay props of "Why does popcorn pop?" (replace for a new topic)
const K = {};
const PROFILE = [[0.001, -1.0], [0.16, -0.94], [0.38, -0.66], [0.56, -0.26], [0.64, 0.2], [0.6, 0.6], [0.44, 0.86], [0.2, 0.98], [0.001, 1.01]];
function kernelProfile() { const sp = new T.SplineCurve(PROFILE.map(p => new T.Vector2(p[0], p[1]))); return sp.getPoints(40); }
function makeKernel() {                                          // closed yellow kernel (lathe, flattened front to back)
  const g = new T.LatheGeometry(kernelProfile().map(p => new T.Vector2(Math.max(0.001, p.x), p.y)), 40); g.scale(1, 1, 0.78);
  const m = new T.Mesh(lump(A, g, 0.035, 'kernel', 0.05), cm(C.yellow, { roughness: 0.6 })); return m;
}
function outlineShape(sc) {                                      // side silhouette of the kernel (cut face)
  const pts = kernelProfile(), s = new T.Shape(); pts.forEach((p, i) => i ? s.lineTo(p.x * sc, p.y * sc) : s.moveTo(0.0, p.y * sc));
  for (let i = pts.length - 2; i >= 0; i--) s.lineTo(-pts[i].x * sc, pts[i].y * sc); s.closePath(); return s;
}
const DROPS = [[-0.2, 0.42], [0.16, 0.56], [0.27, 0.14], [-0.3, 0.06], [0.0, -0.14], [0.2, -0.42], [-0.16, -0.46], [-0.04, 0.2], [0.3, 0.46], [-0.3, 0.55]];
function makeCut() {                                             // kernel cut in half: back half + flat clay cut face with hull ring, starch and water drops
  const grp = new T.Group(), kg = new T.LatheGeometry(kernelProfile().map(p => new T.Vector2(Math.max(0.001, p.x), p.y)), 40); kg.scale(1, 1, 0.78); lump(A, kg, 0.03, 'kernel', 0.05);
  K.planeB = new T.Plane(V(0, 0, -1), 0); K.planeF = new T.Plane(V(0, 0, 1), 0);
  K.halfB = new T.Mesh(kg, cm(C.yellow, { roughness: 0.6, clippingPlanes: [K.planeB] })); K.halfB.material.side = T.DoubleSide;
  grp.add(K.halfB);
  const ex = (sc, depth, col, z, seed) => { const g = new T.ExtrudeGeometry(outlineShape(sc), { depth, bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.025, bevelSegments: 3, curveSegments: 10 }); g.translate(0, 0, -depth); lump(A, g, 0.012, seed, 0.05); const m = new T.Mesh(g, cm(col)); m.position.z = z; return m; };
  K.capHull = ex(1.005, 0.08, C.hull, 0.005, 'hullcap'); K.capStarch = ex(0.8, 0.08, C.cream, 0.035, 'starch'); grp.add(K.capHull, K.capStarch);
  K.drops = DROPS.map((d, i) => { const b = blob(0.085, C.blue, 'drop' + i, 1, 1, 0.8, { amp: 0.05 }); b.material = b.material.clone(); b.userData.base = [d[0], d[1], 0.13]; grp.add(b); return b; });   // own material: the colour changes blue -> white
  K.crack = []; const cp = [[-0.12, 0.98], [0.04, 0.86], [-0.08, 0.72], [0.06, 0.6], [-0.04, 0.46]];
  for (let i = 0; i < cp.length - 1; i++) { const a = cp[i], b = cp[i + 1], l = Math.hypot(b[0] - a[0], b[1] - a[1]), m = sausage(l, 0.045, '#3d2208', 'crack' + i); m.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.1); m.rotation.z = Math.atan2(b[1] - a[1], b[0] - a[0]) - Math.PI / 2; m.visible = false; grp.add(m); K.crack.push(m); }
  return grp;
}
function makePiece(seed) {                                       // one popped corn: a cluster of white lumps with a pale yellow nub
  const g = new T.Group(), R = A.rng('piece' + seed); g.add(blob(0.27, C.white, 'pc0' + seed));
  for (let i = 0; i < 5; i++) { const a = i / 5 * 6.283 + R(), e = R() * 1.2 - 0.3, r = 0.15 + R() * 0.07; g.add(gset(blob(r, i % 4 === 3 ? '#fff0b8' : C.white, 'pc' + i + seed), Math.cos(a) * 0.24, Math.sin(e) * 0.2, Math.sin(a) * 0.24)); }
  g.add(gset(blob(0.085, C.yellow, 'nub' + seed, 1, 0.8, 1), 0.0, -0.22, 0.05)); return reg(g);
}
function makeStar() {                                            // spiky POP burst, flat clay, faces the camera
  const s = new T.Shape(), n = 9; for (let i = 0; i < n * 2; i++) { const a = i / (n * 2) * 6.283, r = i % 2 ? 0.55 : 1.0; i ? s.lineTo(Math.cos(a) * r, Math.sin(a) * r) : s.moveTo(r, 0); } s.closePath();
  const g = new T.ExtrudeGeometry(s, { depth: 0.12, bevelEnabled: true, bevelThickness: 0.06, bevelSize: 0.06, bevelSegments: 3 }); lump(A, g, 0.02, 'star', 0.05);
  return reg(new T.Mesh(g, cm('#ffdc3a', { emissive: '#ffb300', emissiveIntensity: 0.25 })));
}
function makePip() {                                             // the clay buddy: round body, round head, painted-on face, sausage arms
  const g = new T.Group(); K.pip = {};
  g.add(gset(blob(0.66, C.blue, 'pipbody', 1, 1.12, 0.95), 0, 0.78, 0));
  g.add(gset(blob(0.74, C.skin, 'piphead'), 0, 1.95, 0));
  [-1, 1].forEach(s => {
    g.add(gset(blob(0.2, C.white, 'eye' + s, 1, 1.15, 0.7), s * 0.28, 2.05, 0.62)); K['pupil' + s] = gset(blob(0.095, '#2a1608', 'pup' + s, 1, 1.1, 0.7, { tint: 0 }), s * 0.28, 2.04, 0.74); g.add(K['pupil' + s]);
    g.add(gset(blob(0.12, C.pink, 'cheek' + s, 1, 0.75, 0.5), s * 0.48, 1.82, 0.55));
    const arm = new T.Group(); arm.position.set(s * 0.66, 1.2, 0); const sa = sausage(0.5, 0.15, C.skin, 'arm' + s); sa.position.y = -0.3; arm.add(sa); g.add(arm); K['arm' + s] = arm;
    g.add(gset(blob(0.24, C.orange, 'foot' + s, 1.2, 0.6, 1.5), s * 0.34, 0.12, 0.12));
  });
  [-0.2, 0, 0.22].forEach((x, i) => g.add(gset(blob(0.13, C.brown, 'hair' + i, 1, 1.3, 1), x, 2.68 - Math.abs(x) * 0.25, 0)));
  K.smile = new T.Mesh(lump(A, new T.TorusGeometry(0.2, 0.05, 8, 20, Math.PI), 0.008, 'smile', 0), cm('#8a2a1a')); K.smile.rotation.z = Math.PI; K.smile.position.set(0, 1.9, 0.7); g.add(K.smile);
  K.oMouth = gset(blob(0.13, '#7a1f12', 'omouth', 1, 1.3, 0.5, { tint: 0 }), 0, 1.78, 0.68); g.add(K.oMouth);
  return reg(g);
}
function pipFace(surprised) { K.smile.visible = !surprised; K.oMouth.visible = surprised; K.pupil1.scale.setScalar(surprised ? 0.7 : 1); K.pupil1.scale.y *= 1.1; K['pupil-1'].scale.setScalar(surprised ? 0.7 : 1); K['pupil-1'].scale.y *= 1.1; }
function makePot() {                                             // shallow teal pan with a clay lip and handle
  const pr = [[0.001, 0], [0.9, 0], [1.0, 0.1], [1.0, 0.5], [1.09, 0.55], [1.04, 0.62], [0.92, 0.58], [0.88, 0.5], [0.88, 0.16], [0.001, 0.14]];
  const m = new T.Mesh(lump(A, new T.LatheGeometry(pr.map(p => new T.Vector2(p[0], p[1])), 40), 0.02, 'pot'), cm(C.teal)); m.material = m.material.clone(); m.material.side = T.DoubleSide;
  const g = new T.Group(); g.add(m); g.add(gset(blob(0.2, C.brown, 'handle', 1.7, 0.5, 0.7), 1.18, 0.45, 0)); return reg(g);
}
function makeBowl() {
  const pr = [[0.001, 0], [0.6, 0], [1.0, 0.25], [1.25, 0.75], [1.32, 0.82], [1.26, 0.88], [1.18, 0.82], [0.95, 0.38], [0.001, 0.2]];
  const m = new T.Mesh(lump(A, new T.LatheGeometry(pr.map(p => new T.Vector2(p[0], p[1])), 40), 0.02, 'bowl'), cm(C.red)); m.material = m.material.clone(); m.material.side = T.DoubleSide; return reg(m);
}
function makeFlame(i) { const g = new T.Group(); g.add(gset(blob(0.26, i % 2 ? C.yellow : C.orange, 'fl' + i, 1, 1.8, 0.8), 0, 0.3, 0)); g.add(gset(blob(0.14, '#fff1a0', 'flin' + i, 1, 1.6, 0.7), 0, 0.2, 0.12)); return reg(g); }
function makeGauge() {
  const g = new T.Group(), face = new T.Mesh(lump(A, new T.CylinderGeometry(0.55, 0.55, 0.12, 40), 0.008, 'gface'), cm(C.cream)); face.rotation.x = Math.PI / 2; g.add(face);
  const rim = new T.Mesh(new T.TorusGeometry(0.55, 0.07, 10, 40), cm(C.red)); rim.position.z = 0.02; g.add(rim);
  [[130, C.green], [50, C.yellow], [-30, C.red]].forEach((a, i) => { const t = new T.Mesh(new T.TorusGeometry(0.38, 0.055, 8, 24, 80 * Math.PI / 180), cm(a[1])); t.rotation.z = a[0] * Math.PI / 180; t.position.z = 0.09; g.add(t); });
  K.needle = new T.Group(); const nd = sausage(0.36, 0.035, '#2b1608', 'needle'); nd.rotation.z = -Math.PI / 2; nd.position.x = 0.18; K.needle.add(nd); K.needle.position.z = 0.16; g.add(K.needle); g.add(gset(blob(0.075, '#2b1608', 'hub', 1, 1, 0.8), 0, 0, 0.16));
  return reg(g);
}
function makeArrow() { const g = new T.Group(), sh = sausage(0.36, 0.06, C.orange, 'ash'), hd = new T.Mesh(lump(A, new T.ConeGeometry(0.13, 0.26, 12), 0.01, 'ahd', 0), cm(C.red)); sh.position.y = 0.0; hd.position.y = 0.3; g.add(sh, hd); return reg(g); }
function makeThermo() {
  const g = new T.Group(); g.add(gset(sausage(1.6, 0.15, C.white, 'tube'), 0, 0.95, 0)); g.add(gset(blob(0.26, C.red, 'bulb'), 0, 0.2, 0.0));
  K.mercury = sausage(1.4, 0.07, C.red, 'merc'); K.mercury.position.set(0, 0.3, 0.1); g.add(K.mercury); return reg(g);
}
const FLY = {};                                                  // popcorn flights set per scene: see popAt()
// a kernel rattles, then pops: the kernel is swapped for a popcorn piece that grows with a bounce and flies in an arc to its landing spot
function popAt(kern, piece, star, tPop, from, land, o = {}) {
  const sk = o.k || 0.5, sp = o.p || 1;                          // kernel scale, popcorn scale
  if (TS < tPop) {
    const a = A.clamp((TS - (tPop - 1.5)) / 1.5), R = A.rng('h' + S + kern.userData.id);
    put(kern, from[0] + (R() - 0.5) * 0.14 * a, from[1] + (S % 2 === 0 ? 0.22 * a * R() : 0), from[2], (R() - 0.5) * 0.5 * a, 0.3, (o.rz || 0.15) + (R() - 0.5) * 0.9 * a, sk, 1 + 3 * a); hide(piece, star); return;
  }
  hide(kern); const u = TS - tPop, T1 = o.fly || 0.9, uu = Math.min(u, T1);
  const grow = u < 0.4 ? A.ease.outBack(u / 0.4) : 1, g = 9, lx = land[0], lz = land[2], vy = (land[1] - from[1] + 0.5 * g * T1 * T1) / T1;
  const x = A.lerp(from[0], lx, uu / T1), z = A.lerp(from[2], lz, uu / T1), y = from[1] + vy * uu - 0.5 * g * uu * uu;
  put(piece, x, y, z, u * 3 * (o.spin || 1), u * 2, 0, sp * (0.15 + 0.85 * grow), u < T1 ? 1.5 : 0.6);
  if (star) { if (u < 0.55) put(star, from[0], from[1] + 0.2, from[2] + 0.4, 0, 0, u * 1.2, (o.star || 0.6) * (0.3 + A.ease.outBack(u / 0.25)), 1.5); else hide(star); }
}

// ============================================================ WORLD (built once)
let table, wall, hemi, key;
export async function khoiTao(api) {
  T = api.THREE; A = api; UID = 0;
  scene = new T.Scene(); cam = new T.PerspectiveCamera(40, api.W / api.H, 0.05, 100);
  api.renderer.shadowMap.enabled = true; api.renderer.shadowMap.type = T.PCFSoftShadowMap; api.renderer.localClippingEnabled = true;
  api.renderer.toneMapping = T.NeutralToneMapping; api.renderer.toneMappingExposure = 1.0;
  BUMP = makeBump(api);
  hemi = new T.HemisphereLight(0xffffff, 0xf3d9b0, 1.35); scene.add(hemi);
  key = new T.DirectionalLight(0xfff3dc, 2.3); key.position.set(3.5, 7, 5.5); key.castShadow = true; key.shadow.mapSize.set(2048, 2048);
  const sc = key.shadow.camera; sc.left = sc.bottom = -6; sc.right = sc.top = 6; sc.near = 1; sc.far = 22; key.shadow.radius = 7; key.shadow.bias = -0.0006; scene.add(key);
  const fill = new T.DirectionalLight(0xdff0ff, 0.7); fill.position.set(-5, 3, 4); scene.add(fill);
  const pm = new T.PMREMGenerator(api.renderer), env = new T.Scene();                // a soft studio reflection so the clay is not flat
  env.add(new T.Mesh(new T.SphereGeometry(10, 32, 16), new T.MeshBasicMaterial({ color: '#f4ead8', side: T.BackSide })));
  const bx = (x, y, z, w, h, c) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: c, side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m); };
  bx(0, 6, 3, 8, 4, '#ffffff'); bx(-6, 2, 1, 3, 5, '#fff0d0'); bx(5, 1.5, -4, 3, 4, '#e4f2ff'); scene.environment = pm.fromScene(env, 0.04).texture; pm.dispose(); scene.environmentIntensity = 0.45;
  // wooden desk and painted cardboard backdrop
  const wc = document.createElement('canvas'); wc.width = wc.height = 1024; const g = wc.getContext('2d'), r = api.rng('wood');
  for (let p = 0; p < 6; p++) { const y0 = p * 171, b = r() * 18 - 9; g.fillStyle = 'rgb(' + (222 + b | 0) + ',' + (170 + b | 0) + ',' + (104 + b | 0) + ')'; g.fillRect(0, y0, 1024, 171); g.fillStyle = 'rgba(110,60,20,0.35)'; g.fillRect(0, y0, 1024, 5);
    for (let k = 0; k < 40; k++) { const y = y0 + 8 + r() * 155; g.strokeStyle = 'rgba(120,70,25,' + (0.05 + r() * 0.10) + ')'; g.lineWidth = 1 + r() * 2; g.beginPath(); g.moveTo(0, y); for (let x = 0; x <= 1024; x += 64) g.lineTo(x, y + Math.sin(x * 0.012 + k) * 3); g.stroke(); }
    if (p % 2 === 0) { const kx = 100 + r() * 800, ky = y0 + 60 + r() * 50; g.strokeStyle = 'rgba(100,55,20,0.45)'; g.lineWidth = 3; for (let q = 1; q < 4; q++) { g.beginPath(); g.ellipse(kx, ky, q * 9, q * 5, 0, 0, 6.283); g.stroke(); } } }
  const wt = new T.CanvasTexture(wc); wt.wrapS = wt.wrapT = T.RepeatWrapping; wt.colorSpace = T.SRGBColorSpace; wt.repeat.set(1.6, 1.2); wt.anisotropy = 8;
  table = new T.Mesh(new T.PlaneGeometry(26, 26), new T.MeshStandardMaterial({ map: wt, roughness: 0.75, color: '#ffffff' })); table.rotation.x = -Math.PI / 2; table.receiveShadow = true; scene.add(table);
  const cc = document.createElement('canvas'); cc.width = 512; cc.height = 512; const h = cc.getContext('2d'), r2 = api.rng('card'); h.fillStyle = '#ffffff'; h.fillRect(0, 0, 512, 512);
  for (let x = 0; x < 512; x += 8) { h.fillStyle = 'rgba(0,0,0,' + (0.03 + 0.02 * ((x / 8) % 2)) + ')'; h.fillRect(x, 0, 4, 512); }
  for (let i = 0; i < 4000; i++) { h.fillStyle = 'rgba(255,255,255,' + r2() * 0.09 + ')'; h.fillRect(r2() * 512, r2() * 512, 2, 2); }
  const ct = new T.CanvasTexture(cc); ct.colorSpace = T.SRGBColorSpace;
  wall = new T.Mesh(new T.PlaneGeometry(40, 18), new T.MeshStandardMaterial({ map: ct, color: C.wall, roughness: 1 })); wall.position.set(0, 8.2, -6.5); wall.receiveShadow = true; scene.add(wall);
  // props
  K.pot = makePot(); K.pip = makePip(); K.bowl = makeBowl(); K.star = [0, 1, 2, 3].map(() => makeStar()); K.gauge = makeGauge(); K.thermo = makeThermo(); K.cut = makeCut(); reg(K.cut);
  K.kern = [0, 1, 2, 3, 4, 5, 6].map(() => reg(makeKernel())); K.pieces = [...Array(30).keys()].map(i => makePiece(i % 6));
  K.flames = [0, 1, 2, 3, 4].map(makeFlame); K.arrows = [...Array(8).keys()].map(makeArrow);
  K.front = new T.Mesh(K.halfB.geometry, cm(C.yellow, { roughness: 0.6, clippingPlanes: [K.planeF] })); K.front.material.side = T.DoubleSide; reg(K.front);
  K.flakes = [0, 1, 2].map(i => reg(blob(0.07, C.hull, 'flake' + i, 1.5, 0.5, 1)));
  [table, wall, K.pot, K.pip, K.bowl, K.gauge, K.thermo, K.cut, K.front, ...K.star, ...K.kern, ...K.pieces, ...K.flames, ...K.arrows, ...K.flakes].forEach(o => scene.add(o));
  scene.traverse(o => { if (o.isMesh && o.material && o.material.clippingPlanes) o.material.clipShadows = true; });
  K.mound = [];                                                  // popcorn heap in the bowl (fixed hand-placed positions)
  for (let i = 0; i < 16; i++) { const a = i * 2.4, rr = 0.15 + 0.62 * Math.sqrt((i % 8 + 0.5) / 8.5), ly = i < 8 ? 0.82 : 1.15; K.mound.push([Math.cos(a) * rr * (i < 8 ? 1.0 : 0.6), ly + (i % 3) * 0.05, Math.sin(a) * rr * (i < 8 ? 1.0 : 0.6)]); }
}

// ============================================================ SHOTS (edit these for a new topic)
const SUBJ = [];                                                 // main subject objects of the current shot (for hop())
function setPlane(plane, obj, nz) { obj.updateMatrixWorld(true); const n = V(0, 0, nz).transformDirection(obj.matrixWorld), p = V(0, 0, 0).applyMatrix4(obj.matrixWorld); plane.setFromNormalAndCoplanarPoint(n, p); }
function look(c) { hemi.color.set(0xffffff); wall.material.color.set(c); }
const lw = (o, x, y, z) => o.localToWorld(V(x, y, z));
const cutPose = (x, y, yaw, sc = 1) => { put(K.cut, x, y, 0, 0, yaw, 0, sc, 0.7); K.cut.visible = true; setPlane(K.planeB, K.cut, -1); };
function dropsState(p) {                                         // p 0..1: blue drops -> white steam puffs that swell
  const k = A.ease.inOut(clamp01((p - 0.1) / 0.6)), big = 1 + 1.9 * A.ease.inOut(clamp01((p - 0.3) / 0.7));
  K.drops.forEach((d, i) => { const b = d.userData.base; put(d, b[0], b[1], b[2], 0, 0, 0, big * (0.9 + 0.2 * ((i * 7) % 5) / 5), 1.2); d.visible = true; d.material.color.set(C.blue).lerp(new T.Color('#f7fbff'), k); });
}
const SHOTS = {
  // 1. hook: a pan of corn kernels, buddy Pip watching; kernels pop one after another
  hook_pot(api) {
    look('#bfe6f5'); hide(K.cut, K.front, K.gauge, K.thermo, K.bowl, ...K.flames, ...K.arrows, ...K.flakes);
    put(K.pot, 0, 0, 0.8, 0, 0, 0, 0.9, 0.3); put(K.pip, 0, 0, -1.25, 0, 0, 0, 1, 0.5);
    const tp = [1.4, 2.7, 3.9, 5.0];
    K.kern.slice(0, 4).forEach((k, i) => { const x = [-0.42, 0.4, -0.05, 0.12][i], z = [0.7, 0.8, 1.2, 0.5][i];
      if (i < 4) popAt(k, K.pieces[i], K.star[i], tp[i], [x, 0.55, z + 0.1], [[-0.7, 0.34, 2.0], [0.7, 0.34, 2.1], [0.0, 0.34, 2.9], [1.2, 0.34, -0.45]][i], { k: 0.3, p: 0.8, star: 0.28, spin: 1 + i * 0.4, rz: 0.4 * (i - 1.5) }); });
    K.pieces.slice(4).forEach(p => hide(p)); K.kern.slice(4).forEach(p => hide(p));
    const surprised = tp.some(t => TS > t && TS < t + 0.7); pipFace(surprised);
    const hop = surprised ? 0.12 : 0, wave = TS > tp[0];
    K.arm1.rotation.z = wave ? -2.3 + 0.5 * Math.sin(TS * 14) : -0.2; K.arm1.rotation.x = 0; K['arm-1'].rotation.z = wave ? 2.3 - 0.5 * Math.sin(TS * 14 + 1) : 0.2;
    K.pip.position.y += hop; SUBJ.length = 0; SUBJ.push(K.pip, K.pot);
    camAt([0, 2.7, 8.2], [0, 2.35, 7.2], [0, 1.0, 0], [0, 1.1, 0.2]);
  },
  // 2. cut the kernel open: the front half lifts away, the clay cut face shows shell, starch and water drops
  cut_open(api) {
    look('#ffd9b8'); hide(K.pot, K.pip, K.bowl, K.gauge, K.thermo, ...K.star, ...K.kern, ...K.pieces, ...K.flames, ...K.arrows, ...K.flakes);
    const lift = A.ease.inOut(clamp01((TS - 0.9) / 1.0)), yaw = 0.0;
    cutPose(0, 1.15, yaw, 1.05); K.capStarch.visible = K.capHull.visible = true; K.halfB.visible = true;
    put(K.front, lift * 0.4, 1.15 + lift * 4.0, lift * 1.5, lift * -0.6, yaw, lift * 0.5, 1.05, 0.7); setPlane(K.planeF, K.front, 1); K.front.visible = lift < 0.98;
    K.drops.forEach((d, i) => { const b = d.userData.base; put(d, b[0], b[1], b[2], 0, 0, 0, 1 + 0.12 * Math.sin(i * 2 + TS * 6), 1); d.material.color.set(C.blue); });
    K.crack.forEach(c => c.visible = false);
    SUBJ.length = 0; SUBJ.push(K.cut);
    camAt([0, 2.2, 7.4], [0, 1.9, 6.4], [0, 0.95, 0], [0, 1.0, 0]);
    const s = api.sc.labels || [], g = K.cut;
    plaque(s[0], lw(g, -0.52, -0.05, 0.1), -250, -430, (TS - 2.0) / 0.4, '#ffb21e');
    plaque(s[1], lw(g, 0.2, 0.2, 0.12), 330, -520, (TS - 3.0) / 0.4, '#fff0cf');
    plaque(s[2], lw(g, 0.27, 0.14, 0.2), 330, 360, (TS - 4.0) / 0.4, C.blue);
  },
  // 3. heat: clay flames flicker under the kernel, a thermometer climbs to 180 degrees and the drops swell into white steam
  heat_up(api) {
    look('#ffcfa0'); hide(K.pot, K.pip, K.bowl, K.gauge, K.front, ...K.star, ...K.kern, ...K.pieces, ...K.arrows, ...K.flakes);
    const p = A.clamp(TS / Math.max(2, api.dur - 0.8));
    cutPose(0, 1.55, 0, 1.0); K.crack.forEach(c => c.visible = false); dropsState(p);
    K.flames.forEach((f, i) => { const R = A.rng('fl' + i + ':' + S), x = (i - 2) * 0.34, h = 0.8 + R() * 0.7; put(f, x, 0.0, 0.5 - Math.abs(i - 2) * 0.1, (R() - 0.5) * 0.3, 0, (R() - 0.5) * 0.5, [0.9, h, 0.9], 0.2); });
    put(K.thermo, 1.25, 0.05, 0.4, 0, 0, 0, 1.0, 0.4); K.mercury.scale.y = 0.1 + 0.9 * A.ease.inOut(clamp01(TS / Math.max(2, api.dur - 1.2))); K.mercury.position.y = 0.3 + 0.7 * K.mercury.scale.y;
    SUBJ.length = 0; SUBJ.push(K.cut);
    camAt([0.1, 2.4, 8.4], [0.1, 2.1, 7.6], [0.05, 1.05, 0], [0.05, 1.1, 0]);
    const s = api.sc.labels || [];
    plaque(s[0], lw(K.thermo, 0, 1.6, 0.1), -330, -360, (TS - 0.8) / 0.4, C.red);
    plaque(s[1], lw(K.cut, 0.2, 0.15, 0.2), 120, 560, (TS - 2.4) / 0.4, C.blue);
  },
  // 4. pressure: the steam pushes out (clay arrows pulse), the dial needle swings to red, a crack zigzags across the shell
  pressure(api) {
    look('#ffc7b8'); hide(K.pot, K.pip, K.bowl, K.thermo, K.front, ...K.star, ...K.kern, ...K.pieces, ...K.flames, ...K.flakes);
    const p = A.clamp(TS / Math.max(2, api.dur - 0.5)), shake = 0.01 + 0.05 * p * p;
    cutPose(-0.45, 1.55, 0, 1.0 + 0.07 * p); K.cut.position.x += (A.rng('sh' + S)() - 0.5) * shake * 2; dropsState(1);
    const nc = Math.floor(clamp01((p - 0.62) / 0.3) * K.crack.length + 0.0001); K.crack.forEach((c, i) => c.visible = i < nc);
    put(K.gauge, 1.0, 2.75, 0.3, 0, 0, 0, 0.95, 0.3); K.needle.rotation.z = (210 - 240 * A.ease.inOut(p)) * Math.PI / 180;
    K.arrows.forEach((a, i) => { const th = i / 8 * 6.283 + 0.4, pulse = 0.2 * (S % 3) / 2, rx = 0.82, ry = 1.18; put(a, -0.45 + Math.cos(th) * (rx + 0.1 + pulse), 1.55 + Math.sin(th) * (ry + 0.1 + pulse), 0.3, 0, 0, th - Math.PI / 2, [0.8 + 0.5 * p, 0.8 + 0.6 * p, 0.8], 0.3); a.visible = p > 0.1; });
    SUBJ.length = 0; SUBJ.push(K.cut);
    camAt([0.05, 2.5, 8.8], [0.05, 2.35, 8.0], [0.05, 1.2, 0], [0.05, 1.3, 0]);
    const s = api.sc.labels || [];
    plaque(s[0], lw(K.cut, -0.6, 0.9, 0.3), -150, -330, (TS - 1.2) / 0.4, C.orange);
    plaque(s[1], lw(K.gauge, 0, -0.5, 0.2), -190, 520, (TS - 3.0) / 0.4, C.red);
  },
  // 5. pop: the kernel rattles on a hot pan, cracks, then POP: a spiky star, a growing white clay puff that flips into the air, more kernels follow
  pop(api) {
    look('#c8ecf7'); hide(K.pip, K.bowl, K.gauge, K.thermo, K.cut, K.front, ...K.arrows);
    const tp = A.clamp(api.wordTime(api.sc.pop_word || 'pop') || api.dur * 0.45, 1.5, api.dur - 2.2); put(K.pot, 0, 0.55, 0.2, 0, 0, 0, 1.15, 0.2);
    K.flames.forEach((f, i) => { const R = A.rng('fl' + i + ':' + S), x = (i - 2) * 0.5; put(f, x, 0.0, 0.5, (R() - 0.5) * 0.3, 0, (R() - 0.5) * 0.5, [0.9, 0.7 + R() * 0.5, 0.9], 0.2); });
    const kk = [[0, 0, 0, tp, [0.1, 1.05, 0.3], [0.6, 0.36, 2.0]], [1, 0, 0, tp + 0.9, [-0.55, 1.05, 0.05], [-0.65, 0.34, 2.2]], [2, 0, 0, tp + 1.5, [0.5, 1.05, 0.4], [0.0, 0.34, 2.95]]];
    kk.forEach(([i, y, , t, from, land]) => popAt(K.kern[i], K.pieces[10 + i], K.star[i], t, from, land, { k: i === 0 ? 0.42 : 0.3, p: i === 0 ? 0.95 : 0.78, star: i === 0 ? 0.5 : 0.3, fly: i === 0 ? 1.1 : 0.8, spin: 1.2 }));
    K.kern.slice(3).forEach(k => hide(k)); K.pieces.forEach((p, i) => { if (i < 10 || i > 12) hide(p); });
    K.flakes.forEach((f, i) => { const u = TS - tp; if (u < 0 || u > 1.1) { hide(f); return; } const a = i * 2.1 + 0.5; put(f, 0.1 + Math.cos(a) * u * 1.6, 0.5 + u * 2.4 - 4.5 * u * u * 1.2, 0.3 + Math.sin(a) * u * 0.9, u * 7, u * 5, 0, 1.3, 1); });
    const crackP = clamp01((TS - (tp - 0.8)) / 0.8); SUBJ.length = 0; SUBJ.push(TS < tp ? K.kern[0] : K.pieces[10]);
    camAt([0, 2.4, 7.8], [0, 2.2, 7.0], [0, 0.8, 0.5], [0, 0.95, 0.5]);
    const s = api.sc.labels || [];
    plaque(s[0], V(0.1, 1.2, 0.5), -170, -250, (TS - tp) / 0.3, '#ffdc3a');
    plaque(s[1], lw(K.pieces[10], 0, 0.1, 0.1), 150, -420, (TS - tp - 2.2) / 0.4, C.white);
  },
  // 6. payoff: Pip holds up a bowl heaped with popcorn, pieces keep hopping out
  bowl_end(api) {
    look('#cfeaa8'); hide(K.pot, K.gauge, K.thermo, K.cut, K.front, ...K.star, ...K.kern, ...K.arrows, ...K.flames, ...K.flakes);
    put(K.bowl, 0, 0, 1.1, 0, 0, 0, 0.85, 0.3); put(K.pip, 0, 0, -1.4, 0, 0, 0, 1.25, 0.5); pipFace(false);
    const cheer = Math.sin(TS * 9); K.arm1.rotation.z = -2.5 + 0.35 * cheer; K['arm-1'].rotation.z = 2.5 - 0.35 * cheer; K.arm1.rotation.x = K['arm-1'].rotation.x = 0;
    K.pieces.forEach((p, i) => {
      if (i < 16) { const m = K.mound[i]; put(p, m[0] * 0.85, m[1] * 0.82 + 0.02 * (i % 2), 1.1 + m[2] * 0.85, 0.4 * i, 0.9 * i, 0.3 * i, 0.85 - (i > 7 ? 0.05 : 0), 0.4); }
      else if (i < 22) { const k = i - 16, per = 1.5, u = ((TS - 0.4 - k * 0.55) % per + per) % per, on = TS > 0.4 + k * 0.55; if (!on || u > 1.0) { hide(p); return; }
        const ang = k * 1.15 + 0.4, d = 1.6 + (k % 3) * 0.35; put(p, Math.cos(ang) * d * u, 1.1 + 2.8 * u - 4.4 * u * u * 1.1 + 0.2, 1.1 + Math.sin(ang) * d * u * 0.5, u * 6, u * 4, 0, 0.75, 1.2); }
      else hide(p);
    });
    SUBJ.length = 0; SUBJ.push(K.bowl, K.pip);
    camAt([0, 3.0, 9.4], [0, 2.7, 8.4], [0, 1.15, 0], [0, 1.3, 0.1]);
    const s = api.sc.labels || [];
    plaque(s[0], V(-1.1, 0.8, 1.6), -60, -900, (TS - 0.6) / 0.4, C.blue, 385);
    plaque(s[1], V(0.9, 1.0, 1.6), 40, 900, (TS - 2.6) / 0.4, C.red, 1215);
  },
};
const ORDER = ['hook_pot', 'cut_open', 'heat_up', 'pressure', 'pop', 'bowl_end'];

// ============================================================ every frame
export function ve(t, api) {
  A = api; stepClock(api);
  const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  BUMP.offset.set(A.rng('bo' + S)(), A.rng('bq' + S)());          // the fingerprints "boil" a little at every step, like real clay under hands
  f(api);
  api.renderer.render(scene, cam);
}
// boxes (px) of the main subject, for the checker
export function hop(t, api) {
  const out = [], b = new T.Box3(), v = V(0, 0, 0);
  SUBJ.forEach(o => { if (!o.visible) return; b.setFromObject(o); if (b.isEmpty()) return; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
    for (let i = 0; i < 8; i++) { v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z); const p = px(v); x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
    out.push([x0, y0, x1, y1]); });
  return out;
}
