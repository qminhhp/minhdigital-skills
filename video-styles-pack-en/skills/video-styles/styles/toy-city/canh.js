// toy-city: a miniature toy town seen from high up with a tilt-shift look (blurred top and bottom, sharp band in the middle),
// pastel daylight, little cars driving along lanes, round trees, painted road arrows and tidy infrastructure labels.
// Sample topic: "How does a roundabout keep traffic moving?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (tilt-shift pass, rounded blocks, merged buildings/trees, toy cars, camera, pins).
//   - The TRAFFIC block (between the SIM markers) is a tiny deterministic simulation made once in khoiTao: every car is a function of t.
//     Change the spawn lists to choreograph who meets whom; run the sim check (see STYLE.md) so no two cars ever overlap.
//   - Replace the DISTRICT (roads, roundabout, signals) with your own infrastructure; edit the SHOTS table.
//   - Every word shown in the picture comes from the scene's "labels", so a translation only edits JSON.
//   - The picture must be a function of t only: no Math.random, Date, timers. Build meshes once in khoiTao().

export const options = { subtitleStyle: 'label', transition: 'dip', transitionColor: '#f4f8ff' };

// ============================================================ TRAFFIC (pure maths, no THREE): lanes, roundabout, signals, car-following
// <SIM>
const DEG = Math.PI / 180, LANE = 1.0, RR = 5.0, CL = 1.9, CW = 0.95, LEGU = 32;      // lane offset, ring radius, car length/width, gate distance
const ALPHA = [0, 90, 180, 270];                                                        // leg directions: 0 East, 1 North, 2 West, 3 South (counter-clockwise)
const XR = [0, -70];                                                                    // centre of the signal crossroads district
const SIG_PERIOD = 14;
function sigGreen(leg, t) { const m = (((t - 1) % SIG_PERIOD) + SIG_PERIOD) % SIG_PERIOD; return (leg % 2 === 1) ? m < 6 : (m >= 7 && m < 13); }
function legPt(a, u, lat) { const al = ALPHA[a] * DEG; return [Math.cos(al) * u - Math.sin(al) * lat, Math.sin(al) * u + Math.cos(al) * lat]; }
function bezier(p0, p1, p2, p3, n) { const o = []; for (let i = 1; i <= n; i++) { const u = i / n, w = 1 - u; o.push([w * w * w * p0[0] + 3 * w * w * u * p1[0] + 3 * w * u * u * p2[0] + u * u * u * p3[0], w * w * w * p0[1] + 3 * w * w * u * p1[1] + 3 * w * u * u * p2[1] + u * u * u * p3[1]]); } return o; }
function mkPath(kind, a, b) {                                                           // kind 'rb' = through the roundabout (leg a -> leg b), 'x' = straight through the crossroads
  let pts = [], P = { kind, a, b };
  if (kind === 'x') { pts = [legPt(a, LEGU, LANE), legPt(b, LEGU, -LANE)]; P.sHold = LEGU - 5.45; }
  else {
    const al = ALPHA[a] * DEG, tin = (ALPHA[a] + 28), tout = (ALPHA[b] - 28); let phi = tout; while (phi <= tin + 20) phi += 360;
    pts.push(legPt(a, LEGU, LANE), legPt(a, 9, LANE));
    const rp = (d) => [RR * Math.cos(d * DEG), RR * Math.sin(d * DEG)], tg = (d) => [-Math.sin(d * DEG), Math.cos(d * DEG)];
    const r0 = rp(tin), t0 = tg(tin), e0 = legPt(a, 9, LANE), e1 = legPt(a, 9 - 2.4, LANE);
    pts.push(...bezier(e0, e1, [r0[0] - t0[0] * 1.8, r0[1] - t0[1] * 1.8], r0, 14)); const nA = pts.length - 1;
    for (let d = tin + 2; d < phi - 1; d += 2) pts.push(rp(d)); const r1 = rp(phi), t1 = tg(phi), x0 = legPt(b, 9, -LANE); pts.push(r1); const nR = pts.length - 1;
    pts.push(...bezier(r1, [r1[0] + t1[0] * 1.8, r1[1] + t1[1] * 1.8], legPt(b, 9 - 2.4, -LANE), x0, 14)); const nX = pts.length - 1; pts.push(legPt(b, LEGU, -LANE));
    P.tin = tin; P.phi = phi; P.idx = { nA, nR, nX };
  }
  P.pts = pts; P.cum = [0]; for (let i = 1; i < pts.length; i++) P.cum.push(P.cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); P.len = P.cum[P.cum.length - 1];
  if (kind === 'rb') { const c = P.cum, I = P.idx; P.sA = c[I.nA - 14 > 0 ? I.nA - 14 : 0]; P.sR0 = c[I.nA]; P.sR1 = c[I.nR]; P.sX = c[I.nX]; P.sHold = P.sA - 1.0; }
  return P;
}
function rawAt(P, s) {
  s = Math.min(P.len, Math.max(0, s)); let lo = 0, hi = P.cum.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (P.cum[m] <= s) lo = m; else hi = m; }
  const u = (s - P.cum[lo]) / Math.max(1e-9, P.cum[hi] - P.cum[lo]); return [P.pts[lo][0] + (P.pts[hi][0] - P.pts[lo][0]) * u, P.pts[lo][1] + (P.pts[hi][1] - P.pts[lo][1]) * u];
}
function pathAt(P, s) { const a = rawAt(P, s - 0.35), b = rawAt(P, s + 0.35), c = rawAt(P, s); return [c[0], c[1], Math.atan2(b[1] - a[1], b[0] - a[0])]; }
function ringAng(c) {                                                                   // where a roundabout car counts as being: committed at its merge point, on the ring, or null
  const P = c.P; if (P.kind !== 'rb') return null;
  if (c.s > P.sHold && c.s < P.sR0) return [P.tin, P.phi - P.tin];
  if (c.s >= P.sR0 && c.s <= P.sR1) { const th = P.tin + (c.s - P.sR0) / RR / DEG; return [th, P.phi - th]; } return null;
}
function ringBlocked(c) {                                                               // may car c (waiting at its yield line) enter the ring now?
  const tin = c.P.tin;
  for (const d of c.sim.cars) { if (d === c) continue; const r = ringAng(d); if (!r) continue; const del = ((tin - r[0]) % 360 + 360) % 360;
    if ((del <= 92 && del <= r[1] + 10) || del >= 350) return true; }
  return false;
}
// run the whole timeline once: spawns = [{t, kind, a, b, col}], returns frames at 30 Hz: [[id, x, y, h, col, kind], ...] from t0
function simulate(spawns, t0, t1, sigT0) {
  const dt = 1 / 30, sim = { cars: [] }, pend = spawns.slice().sort((p, q) => p.t - q.t), rec = [], waits = []; let nid = 1; const PC = {};
  for (let k = 0; ; k++) {
    const t = t0 + k * dt; if (t > t1) break;
    for (let i = 0; i < pend.length;) { const sp = pend[i]; if (sp.t > t) break;
      if (sim.cars.some(c => c.P.kind === sp.kind && c.P.a === sp.a && c.s < 5.2)) { i++; continue; }
      const key = sp.kind + sp.a + sp.b, P = PC[key] || (PC[key] = mkPath(sp.kind, sp.a, sp.b)); sim.cars.push({ id: nid++, P, s: 0, v: 4.2, col: sp.col, sim, wait: 0, t0: t, tag: sp.tag || '' }); pend.splice(i, 1); }
    sim.cars.forEach(c => { const p = pathAt(c.P, c.s); c.x = p[0]; c.y = p[1]; c.h = p[2]; });
    sim.cars.forEach(c => {
      const P = c.P; let vt = 5.0, blocked = false;
      if (P.kind === 'rb') { if (c.s >= P.sA && c.s <= P.sX) vt = 3.4; if (c.s < P.sHold + 0.01 && ringBlocked(c)) { blocked = true; vt = Math.min(vt, Math.sqrt(2 * 6 * Math.max(0, P.sHold - c.s))); } }
      else { const xs = P.sHold; if (c.s < xs + 0.25 && !sigGreen(P.a, t - sigT0 + 1)) { blocked = true; vt = Math.min(vt, Math.sqrt(2 * 6 * Math.max(0, xs - c.s))); } }
      const ch = Math.cos(c.h), sh = Math.sin(c.h);
      for (const d of sim.cars) { if (d === c || d.P.kind !== P.kind) continue; const rx = d.x - c.x, ry = d.y - c.y, dx = rx * ch + ry * sh, dy = -rx * sh + ry * ch;
        if (dx > 0 && Math.abs(dy) < 1.3 && Math.cos(c.h - d.h) > 0.3) vt = Math.min(vt, Math.max(0, dx - CL - 0.55) * 2.4); }
      c.v += Math.max(-9 * dt, Math.min(4 * dt, vt - c.v)); if (c.v < 0.02) c.v = 0; c.s += c.v * dt; if (blocked && c.v < 0.3) c.wait += dt;
    });
    for (let i = sim.cars.length - 1; i >= 0; i--) { const c = sim.cars[i]; if (c.s >= c.P.len) { if (c.wait > 0.5) waits.push({ id: c.id, t0: c.t0, wait: c.wait, a: c.P.a, tag: c.tag, kind: c.P.kind }); sim.cars.splice(i, 1); } }
    rec.push(sim.cars.map(c => { const p = pathAt(c.P, c.s); return [c.id, p[0] + (c.P.kind === 'x' ? XR[0] : 0), p[1] + (c.P.kind === 'x' ? XR[1] : 0), p[2], c.col, c.P.kind]; }));
  }
  return { rec, waits, t0, dt };
}
// ---- traffic plan: who drives where and when (scene-relative times, so the English and Vietnamese cuts both frame the right cars)
function planTraffic(sc, rngf, seed, cols) {
  const t0 = (i) => (sc[i] ? sc[i].t0 : 0), end = (sc.length ? sc[sc.length - 1].t1 : 40) + 1, R = rngf('traffic' + seed), sp = [];
  const turn = (a, r) => (a + (r < 0.4 ? 2 : r < 0.6 ? 1 : 3)) % 4;                         // straight 40%, right (first exit) 20%, left (third exit, longest way round) 40%
  let ci = 0; const col = () => cols[(ci++) % cols.length];
  const y0 = t0(1) - 6, y1 = t0(1) + 9;                                                       // scene 2 is choreographed: no random roundabout cars while it plays
  for (let a = 0; a < 4; a++) for (let t = -9 + a * 1.3 + R() * 2; t < end; t += 6.0 + R() * 4.0) { const b = turn(a, R()); if (t > y0 && t < y1) continue; sp.push({ t, kind: 'rb', a, b, col: col() }); }
  for (let a = 0; a < 4; a++) for (let t = -9 + a * 0.7 + R() * 2; t < end; t += 3.0 + R() * 1.8) sp.push({ t, kind: 'x', a, b: (a + 2) % 4, col: col() });
  // scene 2: car B (from the west) circles past the south entry; car A (from the south) must wait for it, then slips in
  const s2 = t0(1);
  sp.push({ t: s2 - 1.2, kind: 'rb', a: 2, b: 0, col: cols[0], tag: 'B' }, { t: s2 - 0.6, kind: 'rb', a: 3, b: 1, col: cols[1], tag: 'A' }, { t: s2 + 2.4, kind: 'rb', a: 1, b: 3, col: cols[2], tag: 'C' }, { t: s2 + 4.6, kind: 'rb', a: 3, b: 0, col: cols[3], tag: 'D' });
  return sp;
}
function overlapFrames(rec, m) {                                                            // oriented-box (SAT) overlap between any two cars of the same district, with a safety margin m
  const cor = (c) => { const ch = Math.cos(c[3]), sh = Math.sin(c[3]), L = CL / 2 + m, W = CW / 2 + m; return [[L, W], [L, -W], [-L, -W], [-L, W]].map(q => [c[1] + q[0] * ch - q[1] * sh, c[2] + q[0] * sh + q[1] * ch]); };
  const sep = (A, B) => { for (const P of [A, B]) for (let i = 0; i < 4; i++) { const p = P[i], q = P[(i + 1) % 4], nx = -(q[1] - p[1]), ny = q[0] - p[0]; let a0 = 1e9, a1 = -1e9, b0 = 1e9, b1 = -1e9;
    for (const r of A) { const d = r[0] * nx + r[1] * ny; a0 = Math.min(a0, d); a1 = Math.max(a1, d); } for (const r of B) { const d = r[0] * nx + r[1] * ny; b0 = Math.min(b0, d); b1 = Math.max(b1, d); } if (a1 < b0 || b1 < a0) return true; } return false; };
  let n = 0; for (const fr of rec) { let bad = false; const cs = fr.map(cor); for (let i = 0; i < fr.length && !bad; i++) for (let j = i + 1; j < fr.length; j++) if (fr[i][5] === fr[j][5] && !sep(cs[i], cs[j])) { bad = true; break; } if (bad) n++; } return n;
}
function emptyRing(res, sc) {                                                               // fraction of frames per scene with no roundabout car near the ring
  return sc.map(d => { let n = 0, e = 0; res.rec.forEach((fr, k) => { const t = res.t0 + k * res.dt; if (t >= d.t0 && t < d.t1) { n++; if (!fr.some(c => c[5] === 'rb' && Math.hypot(c[1], c[2]) < 8)) e++; } }); return n ? e / n : 0; });
}
function pickTraffic(sc, rngf, cols) {                                                      // first plan with no overlaps (0.15 margin) and a busy-enough ring in every scene
  const end = (sc.length ? sc[sc.length - 1].t1 : 40) + 0.5; let last = null;
  for (const seed of 'abcdefghijklmnopqrstuvwxyz') { const res = simulate(planTraffic(sc, rngf, seed, cols), -9, end, 0); last = { res, seed };
    if (overlapFrames(res.rec, 0.15) === 0 && Math.max(...emptyRing(res, sc)) < 0.2) return last; }
  return last;
}
// </SIM>

// ============================================================ SHARED HELPERS (keep)
let T, scene, cam, A = null, RT, qScene, qCam, qMat, sunL, hemi;
const C = {                                                      // palette (STYLE.md "Look")
  grass: '#bfe7a4', grass2: '#a9dc92', road: '#c5cbd9', walk: '#f6ecda', water: '#93d4f2', white: '#e8ecf3', dash: '#fff3b0', ink: '#243a5c',
  roofs: ['#ff9a8a', '#ffc861', '#7fd6c2', '#9bb8ff', '#c9a6f2'], walls: ['#ffe3d6', '#dff1ff', '#fff4c2', '#e2f6d8', '#f1e1ff', '#ffe9f0'],
  cars: ['#ff8a7a', '#6ec1ff', '#ffd35a', '#7fdcb0', '#b79bff', '#e6eaf2', '#ff9ec7'], tree: ['#8fd48a', '#a6e09a', '#7cc984', '#b5e8a0'],
};
const V = (x, y, z) => new T.Vector3(x, y, z);
const MAT = {};
const mat = (hex, o = {}) => { const k = hex + JSON.stringify(o); return MAT[k] || (MAT[k] = new T.MeshStandardMaterial(Object.assign({ color: hex, roughness: 0.78, metalness: 0 }, o))); };
const wp = (x, y, h = 0) => V(x, h, -y);                          // map (X, Y) to world (x, y up, z): north = -z, so the map reads like a plan with north up
function shadowAll(o) { o.traverse(m => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } }); return o; }
const GEO = {};
function rbox(w, h, d, r = 0.3) {                                // rounded toy block, base on y=0, centred in x/z (cached)
  const k = [w, h, d, r].join(','); if (GEO[k]) return GEO[k];
  const s = new T.Shape(), x = -w / 2, y = -d / 2; r = Math.min(r, w / 2 - 0.01, d / 2 - 0.01);
  s.moveTo(x + r, y); s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r); s.lineTo(x + w, y + d - r); s.quadraticCurveTo(x + w, y + d, x + w - r, y + d); s.lineTo(x + r, y + d); s.quadraticCurveTo(x, y + d, x, y + d - r); s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  const g = new T.ExtrudeGeometry(s, { depth: h, bevelEnabled: false, curveSegments: 6 }); g.rotateX(-Math.PI / 2); return GEO[k] = g;
}
function flat(w, d, hex, y, x = 0, z = 0, ry = 0, o = {}) {      // a flat painted slab on the ground (roads, markings)
  const m = new T.Mesh(new T.PlaneGeometry(w, d), mat(hex, o)); m.rotation.x = -Math.PI / 2; m.rotation.z = ry; m.position.set(x, y, z); m.receiveShadow = true; return m;
}
function mergeGeos(list) {                                       // list of {g, hex, m: Matrix4} -> one mesh with vertex colours
  const P = [], N = [], U = [], Cc = []; const col = new T.Color();
  list.forEach(it => { const g = it.g.index ? it.g.toNonIndexed() : it.g.clone(); g.applyMatrix4(it.m); const p = g.attributes.position, n = g.attributes.normal, u = g.attributes.uv; col.set(it.hex);
    for (let i = 0; i < p.count; i++) { P.push(p.getX(i), p.getY(i), p.getZ(i)); N.push(n.getX(i), n.getY(i), n.getZ(i)); const uv = u ? [u.getX(i) * (it.us || 1), u.getY(i) * (it.vs || 1)] : [0, 0]; U.push(uv[0], uv[1]); Cc.push(col.r, col.g, col.b); } });
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setAttribute('color', new T.Float32BufferAttribute(Cc, 3)); return g;
}
function camOrbit(tx, ty, dist, elev, az, lift = 0) {            // look at the map point (tx, ty) from distance dist, elevation and azimuth in degrees
  const e = elev * DEG, a = az * DEG, tgt = wp(tx, ty, lift);
  cam.position.set(tgt.x + dist * Math.sin(a) * Math.cos(e), tgt.y + dist * Math.sin(e), tgt.z + dist * Math.cos(a) * Math.cos(e)); cam.lookAt(tgt); cam.updateMatrixWorld();
  sunL.position.set(tgt.x - 18, tgt.y + 40, tgt.z + 22); sunL.target.position.copy(tgt); sunL.target.updateMatrixWorld();
}
const px = (p3) => { const v = p3.clone().project(cam); return [(v.x * 0.5 + 0.5) * A.W, (1 - (v.y * 0.5 + 0.5)) * A.H]; };
// information pin: a clean white card with a colour bar, an arrow to a point of the map (u = 0..1 pop-in)
function pin(txt, p3, dx, dy, u, col = '#ff7a59') {
  if (!txt || u <= 0) return;
  const [x, y] = px(p3), g = A.ctx, fs = 46; g.font = '800 ' + fs + 'px ' + A.font;
  const w = g.measureText(txt).width + 70, h = fs + 38; let bx = x + dx, by = y + dy; bx = A.clamp(bx, 30 + w / 2, A.W - 30 - w / 2); by = A.clamp(by, 340, 1255);
  const e = A.ease.outBack(A.clamp(u)), s = 0.6 + 0.4 * e, ang = Math.atan2(y - by, x - bx), pulse = 1 + 0.18 * Math.sin(A.t * 7);
  g.save(); g.globalAlpha = A.clamp(u * 4); g.lineCap = 'round'; g.lineJoin = 'round';
  g.strokeStyle = col; g.lineWidth = 7; g.beginPath(); g.moveTo(bx, by); g.lineTo(x - Math.cos(ang) * 22, y - Math.sin(ang) * 22); g.stroke();
  g.fillStyle = col; g.beginPath(); g.moveTo(x - Math.cos(ang) * 6, y - Math.sin(ang) * 6); g.lineTo(x - Math.cos(ang - 0.5) * 30, y - Math.sin(ang - 0.5) * 30); g.lineTo(x - Math.cos(ang + 0.5) * 30, y - Math.sin(ang + 0.5) * 30); g.closePath(); g.fill();
  g.strokeStyle = col; g.lineWidth = 5; g.globalAlpha *= 0.8; g.beginPath(); g.arc(x, y, 30 * pulse, 0, 6.283); g.stroke(); g.globalAlpha = A.clamp(u * 4);
  g.translate(bx, by); g.scale(s, s); g.shadowColor = 'rgba(36,58,92,0.30)'; g.shadowBlur = 18; g.shadowOffsetY = 8;
  g.fillStyle = '#f0f4f9'; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 20); g.fill(); g.shadowColor = 'transparent';
  g.fillStyle = col; g.beginPath(); g.roundRect(-w / 2 + 10, -h / 2 + 10, 12, h - 20, 6); g.fill();
  g.fillStyle = C.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 10, 3); g.restore();
}

// ============================================================ DISTRICTS, CARS, SIGNALS (replace for a new topic)
const K = { cars: [], lamps: [], dots: [] };
function carModel() {                                            // one toy car (forward = local +z)
  const g = new T.Group(), body = new T.MeshStandardMaterial({ color: '#ff8a7a', roughness: 0.55 });
  const b = new T.Mesh(rbox(0.95, 0.42, 1.9, 0.3), body); b.position.y = 0.2; g.add(b);
  const c = new T.Mesh(rbox(0.8, 0.36, 0.95, 0.26), mat('#e6f4ff', { roughness: 0.35 })); c.position.set(0, 0.6, -0.1); g.add(c);
  const wg = new T.CylinderGeometry(0.21, 0.21, 0.16, 14); wg.rotateZ(Math.PI / 2);
  [[-0.5, 0.62], [0.5, 0.62], [-0.5, -0.62], [0.5, -0.62]].forEach(p => { const w = new T.Mesh(wg, mat('#4a5062')); w.position.set(p[0], 0.21, p[1]); g.add(w); });
  [-0.28, 0.28].forEach(x => { const l = new T.Mesh(new T.BoxGeometry(0.2, 0.12, 0.06), mat('#fff2a0', { emissive: '#ffe680', emissiveIntensity: 0.5 })); l.position.set(x, 0.3, 0.95); g.add(l); });
  g.userData.body = body; return shadowAll(g);
}
function buildDistrict(cx, cy, kind, grp) {                      // roads, markings, signs/signals around the map point (cx, cy); kind 'rb' roundabout or 'x' crossroads
  const asphalt = C.road;
  for (const al of [0, 90]) { const len = 2 * (LEGU + 4), r = al * DEG;                      // two long roads with a pale pavement
    const w = flat(len, 6.6, C.walk, 0.02, 0, 0, 0); const rd = flat(len, 4, asphalt, 0.045, 0, 0, 0); const gp = new T.Group(); gp.add(w, rd); gp.rotation.y = r; gp.position.set(cx, 0, -cy); grp.add(gp); }
  if (kind === 'rb') {
    const ring = new T.Mesh(new T.RingGeometry(3.2, 6.9, 64), mat(C.walk)); ring.rotation.x = -Math.PI / 2; ring.position.set(cx, 0.03, -cy); ring.receiveShadow = true; grp.add(ring);
    const rd = new T.Mesh(new T.RingGeometry(3.5, 6.5, 64), mat(asphalt)); rd.rotation.x = -Math.PI / 2; rd.position.set(cx, 0.05, -cy); rd.receiveShadow = true; grp.add(rd);
    const isl = new T.Mesh(new T.CylinderGeometry(3.3, 3.45, 0.4, 40), mat('#b6e59c')); isl.position.set(cx, 0.2, -cy); grp.add(isl); shadowAll(isl);
    const kerb = new T.Mesh(new T.TorusGeometry(3.4, 0.12, 8, 48), mat(C.walk)); kerb.rotation.x = Math.PI / 2; kerb.position.set(cx, 0.42, -cy); grp.add(kerb);
    const trunk = new T.Mesh(new T.CylinderGeometry(0.2, 0.28, 1.6, 10), mat('#b98b66')); trunk.position.set(cx, 1.2, -cy); const crown = new T.Mesh(new T.IcosahedronGeometry(1.5, 2), mat('#ffb3c6')); crown.position.set(cx, 2.8, -cy); const crown2 = new T.Mesh(new T.IcosahedronGeometry(1.0, 2), mat('#ffc9d6')); crown2.position.set(cx + 0.6, 3.5, -cy + 0.3); grp.add(trunk, crown, crown2); shadowAll(trunk); shadowAll(crown); shadowAll(crown2);
    ALPHA.forEach((al, a) => { const aR = al * DEG, e = [Math.cos(aR), Math.sin(aR)], n = [-Math.sin(aR), Math.cos(aR)], ry = Math.atan2(e[0], -e[1]);   // y rotation that makes local +z look along +e (toward the approaching driver)
      const P = (u, lat) => [cx + e[0] * u + n[0] * lat, cy + e[1] * u + n[1] * lat];
      for (let k = 0; k < 7; k++) { const p = P(13.2 + k * 0.62, 0), z = flat(0.34, 4, C.white, 0.06, p[0], -p[1], al * DEG); grp.add(z); }               // zebra crossing
      for (let k = 0; k < 4; k++) { const p = P(9.5, LANE - 0.75 + k * 0.5), tri = new T.Mesh(new T.ShapeGeometry((() => { const s = new T.Shape(); s.moveTo(-0.22, 0); s.lineTo(0.22, 0); s.lineTo(0, 0.5); s.closePath(); return s; })()), mat(C.white)); tri.rotation.x = -Math.PI / 2; tri.rotation.z = Math.atan2(e[1], e[0]) - Math.PI / 2 + Math.PI; tri.position.set(p[0], 0.065, -p[1]); grp.add(tri); } // shark-tooth give-way marks
      for (let k = 0; k < 9; k++) { const p = P(11 + k * 2.2, 0); grp.add(flat(1.0, 0.14, C.dash, 0.06, p[0], -p[1], al * DEG)); }                                // dashed centre line
      const sp = P(10.4, 2.75), sign = new T.Group(); sign.position.set(sp[0], 0, -sp[1]); sign.rotation.y = ry;
      const pole = new T.Mesh(new T.CylinderGeometry(0.07, 0.07, 1.9, 8), mat('#c9d0dc')); pole.position.y = 0.95; sign.add(pole);
      const tri = (r, hex, z) => { const s = new T.Shape(); for (let i = 0; i < 3; i++) { const q = i / 3 * 6.283 + Math.PI / 2 + Math.PI; i ? s.lineTo(Math.cos(q) * r, Math.sin(q) * r) : s.moveTo(Math.cos(q) * r, Math.sin(q) * r); } s.closePath(); const m = new T.Mesh(new T.ShapeGeometry(s), mat(hex, { side: T.DoubleSide })); m.position.set(0, 2.15, z); return m; };
      sign.add(tri(0.62, '#ff5a4d', 0.0), tri(0.4, '#eef1f6', 0.01)); grp.add(shadowAll(sign)); K['sign' + a] = sign;
    });
    K.arrows = new T.Group(); [45, 135, 225, 315].forEach(d => { const s = new T.Shape(); s.moveTo(-0.9, -0.3); s.lineTo(0.1, -0.3); s.lineTo(0.1, -0.7); s.lineTo(1.0, 0); s.lineTo(0.1, 0.7); s.lineTo(0.1, 0.3); s.lineTo(-0.9, 0.3); s.closePath();
      const m = new T.Mesh(new T.ShapeGeometry(s), mat('#ffd23f', { emissive: '#ffb300', emissiveIntensity: 0.15 })); m.rotation.x = -Math.PI / 2; m.rotation.z = (d + 90) * DEG; m.position.set(cx + RR * Math.cos(d * DEG), 0.07, -(cy + RR * Math.sin(d * DEG))); K.arrows.add(m); }); grp.add(K.arrows);
  } else {                                                                   // signal crossroads
    ALPHA.forEach((al, a) => { const aR = al * DEG, e = [Math.cos(aR), Math.sin(aR)], n = [-Math.sin(aR), Math.cos(aR)], P = (u, lat) => [cx + e[0] * u + n[0] * lat, cy + e[1] * u + n[1] * lat], ry = Math.atan2(e[0], -e[1]);
      for (let k = 0; k < 7; k++) { const p = P(3.0, -1.8 + k * 0.6); grp.add(flat(0.34, 1.2, C.white, 0.06, p[0], -p[1], al * DEG + Math.PI / 2)); }
      const sl = P(4.5, LANE), line = flat(0.28, 1.9, C.white, 0.06, sl[0], -sl[1], al * DEG); grp.add(line);
      for (let k = 0; k < 8; k++) { const p = P(6 + k * 2.6, 0); grp.add(flat(1.0, 0.14, C.dash, 0.06, p[0], -p[1], al * DEG)); }
      const sp = P(4.6, 2.7), post = new T.Group(); post.position.set(sp[0], 0, -sp[1]); post.rotation.y = ry;
      const pole = new T.Mesh(new T.CylinderGeometry(0.09, 0.09, 2.2, 8), mat('#8f98ab')); pole.position.y = 1.1; post.add(pole);
      const head = new T.Mesh(rbox(0.6, 1.3, 0.5, 0.12), mat('#4a5266')); head.position.y = 1.9; post.add(head);
      const red = new T.Mesh(new T.SphereGeometry(0.2, 12, 8), new T.MeshBasicMaterial({ color: '#ff3b3b' })), grn = new T.Mesh(new T.SphereGeometry(0.2, 12, 8), new T.MeshBasicMaterial({ color: '#3dff7a' }));
      red.position.set(0, 2.35, 0.27); grn.position.set(0, 1.85, 0.27); post.add(red, grn); grp.add(shadowAll(post)); K.lamps.push({ a, red, grn });
    });
  }
  const gates = ALPHA.map((al, a) => { const aR = al * DEG, e = [Math.cos(aR), Math.sin(aR)], g = new T.Group(); g.position.set(cx + e[0] * (LEGU + 0.5), 0, -(cy + e[1] * (LEGU + 0.5)));
    g.rotation.y = Math.atan2(e[0], -e[1]); const wall = mat('#ffe3d6'), roof = mat(C.roofs[a % 5]);                  // gatehouse: two pillars and a lintel with a roof; cars vanish under it
    [-1, 1].forEach(s => { const p = new T.Mesh(rbox(2.4, 2.5, 6, 0.4), wall); p.position.set(s * 3.5, 0, 0); g.add(p); });
    const lin = new T.Mesh(rbox(9.4, 1.0, 6, 0.4), wall); lin.position.y = 2.0; g.add(lin); const rf = new T.Mesh(rbox(10.2, 0.5, 6.8, 0.5), roof); rf.position.y = 3.0; g.add(rf);
    const rp = new T.Mesh(new T.ConeGeometry(3.4, 1.5, 4), roof); rp.rotation.y = Math.PI / 4; rp.position.y = 3.75; rp.scale.set(1.5, 1, 1); g.add(rp); return g; });
  gates.forEach(g => grp.add(shadowAll(g)));
}
function buildCity(api, grp) {                                   // pastel blocks with windows, round trees, river: merged into a few meshes
  const R = api.rng('city'), wl = [], rl = [], tl = [], cl = [], I = new T.Matrix4();
  const blocked = (x, y, m) => { for (const d of [[0, 0], XR]) { const lx = x - d[0], ly = y - d[1]; if (Math.abs(lx) < 5.2 + m && Math.abs(ly) < LEGU + 8) return true; if (Math.abs(ly) < 5.2 + m && Math.abs(lx) < LEGU + 8) return true; if (Math.hypot(lx, ly) < 9.5 + m) return true; } return (x > 12.5 - m && x < 21.5 + m && y > -37 && y < 37); };
  const wc = document.createElement('canvas'); wc.width = wc.height = 128; const g = wc.getContext('2d'); g.fillStyle = '#ffffff'; g.fillRect(0, 0, 128, 128); g.fillStyle = '#9cc4e8';
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) { g.beginPath(); g.roundRect(14 + i * 38, 16 + j * 38, 24, 26, 5); g.fill(); }
  const wt = new T.CanvasTexture(wc); wt.colorSpace = T.SRGBColorSpace; wt.wrapS = wt.wrapT = T.RepeatWrapping; wt.anisotropy = 4;
  const tree = (x, y, sc) => { I.makeTranslation(x, 0.45, -y); tl.push({ g: new T.CylinderGeometry(0.16, 0.2, 0.9, 6), hex: '#b98b66', m: I.clone() }); I.makeTranslation(x, 1.55 * sc + 0.1, -y); cl.push({ g: new T.IcosahedronGeometry(1.0 * sc, 1), hex: C.tree[(R() * 4) | 0], m: I.clone() }); };
  const COLS = [-33.5, -25, -16.5, -8.8, 8.8, 17.2, 26, 34], ROWS = [-34, -26, -17.5, -9, 9, 17.5, 26, 34], patches = [];
  for (const d of [[0, 0], XR]) for (const gx of COLS) for (const gy of ROWS) {
    const x = d[0] + gx, y = d[1] + gy, w = 3.6 + R() * 1.4, dd = 3.6 + R() * 1.4;
    if (blocked(x, y, Math.max(w, dd) * 0.5)) { if (!blocked(x, y, 0.5)) tree(x, y, 0.8 + R() * 0.5); continue; }
    if (R() < 0.2) { patches.push([x, y]); for (let k = 0; k < 3; k++) tree(x + (R() - 0.5) * 4.2, y + (R() - 0.5) * 4.2, 0.7 + R() * 0.5); continue; }       // a little park
    const h = 2 + R() * 4.4, wallHex = C.walls[(R() * 6) | 0], roofHex = C.roofs[(R() * 5) | 0];
    I.makeTranslation(x, h / 2, -y); wl.push({ g: new T.BoxGeometry(w, h, dd), hex: wallHex, m: I.clone(), us: w / 3.6, vs: h / 3.4 });
    I.makeTranslation(x, h + 0.2, -y); rl.push({ g: new T.BoxGeometry(w + 0.5, 0.4, dd + 0.5), hex: roofHex, m: I.clone() });
    if (R() < 0.5) { I.makeRotationY(Math.PI / 4).setPosition(x, h + 0.4 + 0.65, -y); rl.push({ g: new T.ConeGeometry(Math.min(w, dd) * 0.78, 1.3, 4), hex: roofHex, m: I.clone() }); }
    for (const sx of [-1, 1]) if (R() < 0.7) tree(x + sx * (w / 2 + 1.5), y + (R() - 0.5) * 3, 0.55 + R() * 0.3);
  }
  patches.forEach(p => { const m = flat(5.4, 5.4, '#a5dc8a', 0.012, p[0], -p[1]); grp.add(m); });
  const walls = new T.Mesh(mergeGeos(wl), new T.MeshStandardMaterial({ map: wt, vertexColors: true, roughness: 0.85 }));
  grp.add(shadowAll(walls), shadowAll(new T.Mesh(mergeGeos(rl), mat('#ffffff', { vertexColors: true }))), shadowAll(new T.Mesh(mergeGeos(tl), mat('#ffffff', { vertexColors: true }))), shadowAll(new T.Mesh(mergeGeos(cl), mat('#ffffff', { vertexColors: true, roughness: 0.9 }))));
  // river with a bridge on the east road of the roundabout
  const rc = document.createElement('canvas'); rc.width = 64; rc.height = 256; const q = rc.getContext('2d'); q.fillStyle = C.water; q.fillRect(0, 0, 64, 256); q.strokeStyle = 'rgba(255,255,255,0.55)'; q.lineWidth = 4; q.lineCap = 'round';
  for (let i = 0; i < 9; i++) { const x = 6 + R() * 52, y = i * 28 + R() * 14; q.beginPath(); q.moveTo(x, y); q.lineTo(x + 3, y + 14); q.stroke(); }
  K.riverTex = new T.CanvasTexture(rc); K.riverTex.wrapS = K.riverTex.wrapT = T.RepeatWrapping; K.riverTex.repeat.set(1, 8); K.riverTex.colorSpace = T.SRGBColorSpace;
  const river = new T.Mesh(new T.PlaneGeometry(8, 74), new T.MeshStandardMaterial({ map: K.riverTex, roughness: 0.4 })); river.rotation.x = -Math.PI / 2; river.position.set(17, 0.035, 0); river.receiveShadow = true; grp.add(river);
  const deck = new T.Mesh(rbox(9.4, 0.35, 6.4, 0.2), mat(C.walk)); deck.position.set(17, 0.02, 0); grp.add(shadowAll(deck)); grp.add(flat(9.4, 4, C.road, 0.4, 17, 0));
  [-1, 1].forEach(s => { const rail = new T.Mesh(rbox(9.4, 0.5, 0.28, 0.1), mat('#fff7e8')); rail.position.set(17, 0.37, s * 2.85); grp.add(shadowAll(rail)); });
}

// ---- traffic: the plan lives in the SIM block above; here we only pick a plan that passes the self-check
function buildTraffic(api) { const pk = pickTraffic(api.dsCanh, api.rng, C.cars); K.sim = pk.res; K.seed = pk.seed; }
function carsAt(t) { const S = K.sim, k = Math.max(0, Math.min(S.rec.length - 1, Math.round((t - S.t0) / S.dt))); return S.rec[k]; }
function drawCars(t) {
  const list = carsAt(t); const pool = K.cars; let n = 0;
  for (const c of list) { if (n >= pool.length) break; const m = pool[n++]; m.visible = true; m.position.set(c[1], 0.05, -c[2]); m.rotation.y = Math.atan2(Math.cos(c[3]), -Math.sin(c[3])); m.userData.body.color.set(c[4]); }
  for (; n < pool.length; n++) pool[n].visible = false;
}
function lampState(t) { K.lamps.forEach(l => { const g = sigGreen(l.a, t + 1 - 0 + 0) ? 1 : 0; l.grn.material.color.set(g ? '#3dff7a' : '#2a5a3a'); l.red.material.color.set(g ? '#6a2a2a' : '#ff3b3b'); }); }

// ============================================================ WORLD (built once)
export async function khoiTao(api) {
  T = api.THREE; A = api;
  scene = new T.Scene(); scene.background = new T.Color('#d9ecff'); cam = new T.PerspectiveCamera(20, api.W / api.H, 1, 400);
  api.renderer.shadowMap.enabled = true; api.renderer.shadowMap.type = T.PCFSoftShadowMap; api.renderer.toneMapping = T.NeutralToneMapping; api.renderer.toneMappingExposure = 0.9;
  hemi = new T.HemisphereLight(0xffffff, 0xd8e8c8, 1.55); scene.add(hemi);
  sunL = new T.DirectionalLight(0xfff4e0, 1.6); sunL.castShadow = true; sunL.shadow.mapSize.set(2048, 2048); const sc = sunL.shadow.camera; sc.left = sc.bottom = -26; sc.right = sc.top = 26; sc.near = 5; sc.far = 120; sunL.shadow.radius = 4; sunL.shadow.bias = -0.0008; scene.add(sunL, sunL.target);
  const gc = document.createElement('canvas'); gc.width = gc.height = 512; const g = gc.getContext('2d'), r = api.rng('grass'); g.fillStyle = '#ffffff'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 140; i++) { g.fillStyle = 'rgba(120,200,110,' + (0.05 + r() * 0.07) + ')'; g.beginPath(); g.ellipse(r() * 512, r() * 512, 20 + r() * 50, 12 + r() * 30, r() * 3, 0, 6.283); g.fill(); }
  const gt = new T.CanvasTexture(gc); gt.wrapS = gt.wrapT = T.RepeatWrapping; gt.repeat.set(10, 10); gt.colorSpace = T.SRGBColorSpace;
  const ground = new T.Mesh(new T.PlaneGeometry(320, 320), new T.MeshStandardMaterial({ map: gt, color: C.grass, roughness: 1 })); ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
  const world = new T.Group(); scene.add(world); buildDistrict(0, 0, 'rb', world); buildDistrict(XR[0], XR[1], 'x', world); buildCity(api, world);
  for (let i = 0; i < 56; i++) { const c = carModel(); c.visible = false; scene.add(c); K.cars.push(c); }
  buildTraffic(api);
  K.dots = [];                                                    // conflict-point markers
  const dm = (hex) => new T.MeshStandardMaterial({ color: hex, emissive: hex, emissiveIntensity: 0.5, roughness: 0.4 });
  const mk = (x, y, hex) => { const m = new T.Mesh(new T.SphereGeometry(0.26, 16, 12), dm(hex)); m.position.set(x, 0.55, -y); m.visible = false; scene.add(m); return m; };
  K.dotsX = []; K.dotsR = [];
  for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) K.dotsX.push(mk(XR[0] + (i - 1.5) * 0.9, XR[1] + (j - 1.5) * 0.9, '#ff4d4d'));          // 16 crossing points
  for (let a = 0; a < 4; a++) { const e = (u, l) => legPt(a, u, l); [[3.4, -0.9, '#ff9a3c'], [4.6, -1.1, '#ff9a3c'], [3.4, 0.9, '#ffd23f'], [4.6, 1.1, '#ffd23f']].forEach(d => { const p = e(d[0] + 0.8, d[1]); K.dotsX.push(mk(XR[0] + p[0], XR[1] + p[1], d[2])); }); }   // 8 merging + 8 splitting (2 per arm each)
  for (let a = 0; a < 4; a++) { for (const k of [28, -28]) { const d = (ALPHA[a] + k) * DEG; K.dotsR.push(mk(RR * Math.cos(d), RR * Math.sin(d), k > 0 ? '#ff9a3c' : '#ffd23f')); } }  // 4 merges + 4 splits
  // tilt-shift pass: scene -> render target -> blurred toward the top and bottom of the picture
  RT = new T.WebGLRenderTarget(api.W, api.H, { samples: 4, type: T.HalfFloatType }); qScene = new T.Scene(); qCam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  qMat = new T.ShaderMaterial({ uniforms: { tex: { value: RT.texture }, res: { value: new T.Vector2(api.W, api.H) }, focusY: { value: 0.52 }, band: { value: 0.17 }, maxR: { value: 20 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'uniform sampler2D tex; uniform vec2 res; uniform float focusY; uniform float band; uniform float maxR; varying vec2 vUv;\n' +
      'float hh(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }\n' +
      'void main(){ float d = abs(vUv.y - focusY); float k = smoothstep(band, band + 0.32, d); float R = maxR * k; vec3 acc = texture2D(tex, vUv).rgb; float ws = 1.0;\n' +
      ' if (R > 0.5) { float rot = hh(gl_FragCoord.xy) * 6.2831; for (int i = 0; i < 40; i++) { float fi = float(i) + 0.5; float rr = sqrt(fi / 40.0) * R; float a = fi * 2.39996 + rot; acc += texture2D(tex, vUv + vec2(cos(a), sin(a)) * rr / res).rgb; ws += 1.0; } }\n' +
      ' vec3 c = acc / ws; float l = dot(c, vec3(0.299, 0.587, 0.114)); c = mix(vec3(l), c, 1.16); gl_FragColor = vec4(c, 1.0);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}', depthTest: false, depthWrite: false });
  qScene.add(new T.Mesh(new T.PlaneGeometry(2, 2), qMat));
}

// ============================================================ SHOTS (edit these for a new topic)
const SUBJ = [];                                                  // map points [x, y] of the shot's focus (for hop())
const lerpA = (a, b, u) => a + (b - a) * u;
function ringPt(deg, r = RR) { return wp(r * Math.cos(deg * DEG), r * Math.sin(deg * DEG), 0.3); }
function lightDip(tc, c, w = 0.3) { const a = Math.max(0, 1 - Math.abs(tc - c) / w); if (a > 0) { const g = A.ctx; g.save(); g.globalAlpha = a; g.fillStyle = '#e9eff8'; g.fillRect(0, 0, A.W, A.H); g.restore(); } }   // soft light dip hides the jump between two districts
function dotsOff() { [...K.dotsX, ...K.dotsR].forEach(d => d.visible = false); K.arrows.visible = false; }
function dotsPulse(list, t0, t1, tc) { list.forEach((d, i) => { const on = tc >= t0 + (t1 - t0) * i / list.length; d.visible = on; const u = Math.max(0, tc - (t0 + (t1 - t0) * i / list.length)); d.scale.setScalar((0.7 + 0.3 * Math.sin(u * 8 + i)) * A.ease.outBack(Math.min(1, u / 0.3))); }); }
const SHOTS = {
  // 1. hook: the whole toy town, cars buzzing round and round the little circle
  hook_town(api) {
    const u = api.u; dotsOff(); camOrbit(0, 1, lerpA(132, 112, u), lerpA(50, 55, u), lerpA(-14, 4, u)); SUBJ.length = 0; SUBJ.push([0, 0]);
    qMat.uniforms.focusY.value = 0.5;
  },
  // 2. give way: a car waits at the yield line while cars inside pass, then slips in
  yield(api) {
    const u = api.u; dotsOff(); K.arrows.visible = true; camOrbit(1.5 - 0.5 * u, -2.5, lerpA(92, 76, u), lerpA(54, 58, u), lerpA(-10, 6, u)); SUBJ.length = 0; SUBJ.push([1.5, -3]);
    qMat.uniforms.focusY.value = 0.5; const s = api.sc.labels || [], tc = api.tCanh;
    pin(s[0], wp(1.0, -10.6, 0.8), -240, -520, (tc - 1.0) / 0.4, '#ff5a4d');
    pin(s[1], ringPt(-35), 290, 330, (tc - 2.6) / 0.4, '#3da5ff');
  },
  // 3. compare: crossroads (32 conflict points) -> sweep -> roundabout (8)
  compare(api) {
    const tc = api.tCanh, sw1 = api.dur * 0.46 + 0.35, k = tc >= sw1 ? 1 : 0, s = api.sc.labels || [];        // one light dip, cut at its peak
    camOrbit(0, lerpA(XR[1], 0, k), lerpA(80, 84, Math.sin(k * 3.1416)) + 8 * Math.sin(k * 3.1416), 56, -6 + 12 * k);
    dotsOff(); K.arrows.visible = k > 0.5; SUBJ.length = 0; SUBJ.push([0, lerpA(XR[1], 0, k)]);
    if (k < 0.5) { dotsPulse(K.dotsX, 1.0, Math.max(1.5, sw1 - 0.6), tc); pin(s[0], wp(XR[0] + 0.6, XR[1] + 0.8, 0.8), -150, -520, (tc - 1.2) / 0.4, '#ff4d4d'); }
    else { dotsPulse(K.dotsR, sw1 + 0.3, sw1 + 2.4, tc); pin(s[1], ringPt(-30, 3.6), 260, -470, (tc - sw1 - 1.0) / 0.4, '#ff9a3c'); }
    qMat.uniforms.focusY.value = 0.5; lightDip(tc, sw1);
  },
  // 4. curve: a slow orbit around the ring, arrows show the one-way flow
  curve(api) {
    const u = api.u; dotsOff(); K.arrows.visible = true; camOrbit(0, 0, lerpA(78, 64, u), lerpA(46, 40, u), lerpA(-30, 30, u)); SUBJ.length = 0; SUBJ.push([0, 0]);
    qMat.uniforms.focusY.value = 0.5; const s = api.sc.labels || [], tc = api.tCanh;
    pin(s[0], ringPt(160), -220, -500, (tc - 0.8) / 0.4, '#3da5ff'); pin(s[1], ringPt(10), 210, -400, (tc - 2.8) / 0.4, '#4cc38a');
  },
  // 5. flow: the red-light crossroads waits, then the roundabout just flows
  flow(api) {
    const tc = api.tCanh, sw1 = api.dur * 0.46 + 0.35, k = tc >= sw1 ? 1 : 0, s = api.sc.labels || [];
    camOrbit(0, lerpA(XR[1] - 1, 1, k), 84 + 8 * Math.sin(k * 3.1416), 52, 8 - 14 * k); dotsOff(); K.arrows.visible = k > 0.5; SUBJ.length = 0; SUBJ.push([0, lerpA(XR[1], 0, k)]);
    if (k < 0.5) pin(s[0], wp(XR[0] + 1.0, XR[1] + 7, 1.2), 170, 420, (tc - 1.0) / 0.4, '#ff4d4d'); else pin(s[1], ringPt(300), 220, 470, (tc - sw1 - 0.8) / 0.4, '#4cc38a');
    qMat.uniforms.focusY.value = 0.5; lightDip(tc, sw1);
  },
  // 6. payoff: pull back to the whole town, three tags
  wide_end(api) {
    const u = api.u; dotsOff(); K.arrows.visible = true; camOrbit(0, 0, lerpA(90, 122, u), lerpA(54, 50, u), lerpA(8, -10, u)); SUBJ.length = 0; SUBJ.push([0, 0]);
    qMat.uniforms.focusY.value = 0.5; const s = api.sc.labels || [], tc = api.tCanh;
    pin(s[0], wp(1, -11.5, 0.8), -200, 420, (tc - 0.8) / 0.4, '#ff5a4d'); pin(s[1], ringPt(135), -240, -480, (tc - 2.0) / 0.4, '#3da5ff'); pin(s[2], wp(11, 0.2, 0.8), 160, -330, (tc - 3.2) / 0.4, '#4cc38a');
  },
};
const ORDER = ['hook_town', 'yield', 'compare', 'curve', 'flow', 'wide_end'];

// ============================================================ every frame
export function ve(t, api) {
  A = api; const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  f(api); drawCars(t); lampState(t); K.riverTex.offset.y = -t * 0.06;
  api.renderer.setRenderTarget(RT); api.renderer.render(scene, cam); api.renderer.setRenderTarget(null); api.renderer.render(qScene, qCam);
}
// box (px) around the focus of the shot, for the checker
export function hop(t, api) {
  const out = []; SUBJ.forEach(p => { const c = px(wp(p[0], p[1], 0.5)); out.push([c[0] - 220, c[1] - 220, c[0] + 220, c[1] + 220]); }); return out;
}
