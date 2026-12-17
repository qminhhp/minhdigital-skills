// blocky-world: a bright daytime world built from cubes (voxel look), boxy characters with painted faces, soft shadows,
// a flying game-style camera and chunky UI signs. Sample topic: "Why do we build houses with triangle roofs?" (6 scenes).
// Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (textures, blocks, kid rig, clouds, camera flight, signs, chip).
//   - Replace the SET PIECES (houses, frames, trusses, desert) with props for your topic; keep the terrain and trees.
//   - Each scene of kich-ban.json names a "shot"; SHOTS below draws it. Every word shown in the picture comes from the scene's
//     "labels" / "chip" fields, so a translation only edits the JSON.
//   - The picture must be a function of t only: no Math.random, Date, timers. Build meshes once in khoiTao().

export const options = { subtitleStyle: 'pop', transition: 'dip' };

// ============================================================ SHARED HELPERS (keep)
let T, scene, cam, sunL, sky, sunBox, root;
const C = {
  skyTop: '#4aa8f2', skyBot: '#d4f0ff', grass: '#6cc24a', dirt: '#9a6a3a', sand: '#f1dc8c', stone: '#aab3bc', wood: '#b27b43',
  plank: '#dba867', leaf: '#46a83a', leaf2: '#63c24d', roof: '#e5533d', roofDk: '#b93a2b', wall: '#f2e2bf', glass: '#9ee0ff',
  water: '#38a6f0', sun: '#ffd84a', ink: '#1a2a4a', skin: '#f4c28f', yellow: '#ffcf33', teal: '#14a39a', orange: '#ff8a2a',
};
const V = (x, y, z) => new T.Vector3(x, y, z);
let sunPos = null;
const SUBJ = [];                                                  // main subject objects of the current shot (for hop())
const boxGeo = () => (boxGeo.g || (boxGeo.g = new T.BoxGeometry(1, 1, 1)));
function mat(color, o = {}) { if (o.map === undefined) delete o.map; return new T.MeshStandardMaterial(Object.assign({ color, roughness: 0.92, metalness: 0 }, o)); }
// 16x16 pixel texture: base colour with seeded speckle; kind adds a pattern. Close-ups stay blocky (NearestFilter), far away is mip-mapped.
function pix(api, base, vary, seed, kind = 'noise', size = 16) {
  const c = document.createElement('canvas'); c.width = c.height = size; const g = c.getContext('2d'), r = api.rng(seed);
  const col = new T.Color(base);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) {
    let k = (r() - 0.5) * 2 * vary, b = col.clone();
    if (kind === 'roof') { const row = Math.floor(x / 4); k += (row % 2 ? -0.06 : 0.05); if (x % 4 === 3) k -= 0.16; }
    if (kind === 'plank') { if (y % 4 === 3) k -= 0.12; if ((x + Math.floor(y / 4) * 5) % 11 === 0) k -= 0.08; }
    if (kind === 'brick') { if (y % 4 === 3) k -= 0.14; if ((x + (Math.floor(y / 4) % 2) * 4) % 8 === 7) k -= 0.14; }
    b.offsetHSL(0, 0, k * 0.5);
    g.fillStyle = '#' + b.getHexString(); g.fillRect(x, y, 1, 1);
  }
  if (kind === 'grassSide') { for (let x = 0; x < size; x++) { const h = 3 + Math.floor(r() * 3); const gc = new T.Color(C.grass).offsetHSL(0, 0, (r() - 0.5) * 0.08); g.fillStyle = '#' + gc.getHexString(); g.fillRect(x, 0, 1, h); } }
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.magFilter = T.NearestFilter; t.minFilter = T.LinearMipmapLinearFilter; t.anisotropy = 4; return t;
}
function blk(w, h, d, m, cast = true) { const b = new T.Mesh(boxGeo(), m); b.scale.set(w, h, d); b.castShadow = cast; b.receiveShadow = true; return b; }
function put(parent, mesh, x, y, z) { mesh.position.set(x, y, z); parent.add(mesh); return mesh; }
function px(api, p3) { const v = p3.clone().project(cam); return [(v.x * 0.5 + 0.5) * api.W, (1 - (v.y * 0.5 + 0.5)) * api.H, v.z]; }

// --- boxy character: head cube with a painted face, box body, arms and legs swing from pivots
function faceTex(api) {
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d');
  g.fillStyle = C.skin; g.fillRect(0, 0, 64, 64);
  g.fillStyle = '#ff9a8a'; g.globalAlpha = 0.55; g.fillRect(7, 40, 11, 8); g.fillRect(46, 40, 11, 8); g.globalAlpha = 1;   // cheeks
  g.fillStyle = C.ink; g.fillRect(15, 26, 10, 14); g.fillRect(39, 26, 10, 14);                                          // eyes
  g.fillStyle = '#fff'; g.fillRect(17, 28, 4, 4); g.fillRect(41, 28, 4, 4);                                             // shine
  g.fillStyle = '#7a2a2a'; g.fillRect(20, 49, 24, 4); g.fillRect(17, 46, 4, 4); g.fillRect(43, 46, 4, 4);             // smile
  g.fillStyle = '#fff'; g.fillRect(22, 49, 20, 2);                                                                      // teeth
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.magFilter = T.NearestFilter; t.minFilter = T.LinearFilter; return t;
}
function makeKid(api, shirt, hair, pants, hat) {
  const k = { g: new T.Group(), body: new T.Group() };
  const skin = mat(C.skin), sh = mat(shirt), pa = mat(pants), ha = mat(hair), shoe = mat('#5a3a22'), hm = mat(hat, { roughness: 0.5 });
  const faceMat = new T.MeshStandardMaterial({ map: faceTex(api), roughness: 0.9 });
  const headMats = [skin, skin, skin, skin, faceMat, skin];
  k.g.add(k.body);
  put(k.body, blk(0.5, 0.55, 0.3, sh), 0, 0.775, 0);                                   // torso (chunky head, small body: cute proportions)
  put(k.body, blk(0.52, 0.08, 0.32, mat('#f4f4f0')), 0, 0.52, 0);                      // belt / shirt hem
  k.head = new T.Group(); k.head.position.set(0, 1.05, 0); k.body.add(k.head);
  put(k.head, blk(0.6, 0.6, 0.6, headMats), 0, 0.3, 0);
  put(k.head, blk(0.64, 0.3, 0.07, ha), 0, 0.4, -0.285); put(k.head, blk(0.06, 0.22, 0.6, ha), 0.315, 0.47, 0); put(k.head, blk(0.06, 0.22, 0.6, ha), -0.315, 0.47, 0);
  put(k.head, blk(0.68, 0.17, 0.68, hm), 0, 0.64, 0); put(k.head, blk(0.68, 0.05, 0.26, hm), 0, 0.58, 0.4); put(k.head, blk(0.14, 0.09, 0.5, hm), 0, 0.745, 0);   // hard hat: dome, brim, ridge
  const limb = (x, y, parts) => { const p = new T.Group(); p.position.set(x, y, 0); k.body.add(p); parts.forEach(q => p.add(q)); return p; };
  const arm = (x) => limb(x, 0.99, [blk(0.18, 0.28, 0.18, sh), blk(0.15, 0.27, 0.15, skin)]);
  k.armL = arm(0.34); k.armR = arm(-0.34);
  for (const a of [k.armL, k.armR]) { a.children[0].position.y = -0.14; a.children[1].position.y = -0.415; }
  const leg = (x) => limb(x, 0.5, [blk(0.21, 0.38, 0.21, pa), blk(0.23, 0.12, 0.3, shoe)]);
  k.legL = leg(0.13); k.legR = leg(-0.13);
  for (const l of [k.legL, k.legR]) { l.children[0].position.y = -0.19; l.children[1].position.set(0, -0.44, 0.03); }
  return k;
}
// pose: x,z,y position; yaw (0 faces +z); walk = phase (rad) or null; lf/ls/rf/rs = forward / sideways-out angle of the left / right arm (rad)
function pose(k, o) {
  const p = Object.assign({ x: 0, y: 0, z: 0, yaw: 0, walk: null, lf: 0, ls: 0.08, rf: 0, rs: 0.08, hy: 0, hx: 0, jump: 0, sc: 1 }, o);
  let legF = 0, bob = 0;
  if (p.walk !== null) { legF = Math.sin(p.walk) * 0.7; bob = Math.abs(Math.sin(p.walk)) * 0.05; if (o.lf === undefined) p.lf = -legF * 0.7; if (o.rf === undefined) p.rf = legF * 0.7; }
  k.g.visible = true; k.g.position.set(p.x, p.y + p.jump, p.z); k.g.rotation.y = p.yaw; k.g.scale.setScalar(p.sc); k.body.position.y = bob;
  k.legL.rotation.x = -legF; k.legR.rotation.x = legF;
  k.armL.rotation.set(-p.lf, 0, p.ls); k.armR.rotation.set(-p.rf, 0, -p.rs);
  k.head.rotation.set(-p.hx, p.hy, 0);
}
const park = (k) => { k.g.visible = false; };

// --- clouds (blocks), voxel glyphs, camera flight, UI signs
function makeCloud(api, seed, big = 1) {
  const g = new T.Group(), r = api.rng(seed), m = mat('#ffffff', { roughness: 1 });
  const n = 6;
  for (let i = 0; i < n; i++) {
    const w = (1.1 + r() * 1.1) * big, d = (1.0 + r() * 0.9) * big, h = (0.5 + r() * 0.3) * big;
    put(g, blk(w, h, d, m, true), (i - n / 2) * 0.8 * big + (r() - 0.5) * 0.4, (r() - 0.5) * 0.25 + (i % 2 ? 0.25 : 0), (r() - 0.5) * 0.9);
  }
  return g;
}
function voxelGlyph(rows, size, m) {
  const g = new T.Group();
  rows.forEach((row, j) => [...row].forEach((c, i) => { if (c === '#') put(g, blk(size * 0.95, size * 0.95, size * 0.95, m), (i - (row.length - 1) / 2) * size, ((rows.length - 1) / 2 - j) * size, 0); }));
  return g;
}
function flight(api, keys, u) {                                    // smooth game-style flight through [pos, look] keys
  const uu = api.clamp(u), e = 0.5 * uu + 0.5 * api.ease.inOut(uu);
  const cp = new T.CatmullRomCurve3(keys.map(k => V(...k[0])), false, 'centripetal'), cl = new T.CatmullRomCurve3(keys.map(k => V(...k[1])), false, 'centripetal');
  const s = e;                                                     // same parameter for both curves keeps the look-at in step with the position
  cam.position.copy(cp.getPoint(s)); cam.lookAt(cl.getPoint(s)); cam.updateMatrixWorld();
}
function roundRect(g, x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); }
// chunky sign: white card, thick ink outline, hard drop shadow, pointer tail to a 3D point; (dx, dy) = card offset in px
function sign(api, txt, p3, dx, dy, u = 1, col = C.yellow) {
  if (!txt || u <= 0) return;
  const [x, y] = px(api, p3), g = api.ctx; let fs = 50;
  g.font = '900 ' + fs + 'px ' + api.font; while (g.measureText(txt).width + 64 > api.W - 70 && fs > 30) { fs -= 2; g.font = '900 ' + fs + 'px ' + api.font; }
  const w = g.measureText(txt).width + 64, h = fs + 40;
  const bx = api.clamp(x + dx, 40 + w / 2, api.W - 40 - w / 2), by = api.clamp(y + dy, 320, api.H - 640);
  const s = 0.7 + 0.3 * api.ease.outBack(api.clamp((u - 0.2) / 0.8));
  g.save(); g.globalAlpha = api.clamp(u * 4); g.lineJoin = 'round'; g.lineWidth = 8; g.strokeStyle = C.ink;
  const up = y < by, baseY = up ? by - h / 2 + 6 : by + h / 2 - 6;   // tail from the card edge to the anchor
  g.fillStyle = '#f6f3ea'; g.beginPath(); g.moveTo(bx - 20, baseY); g.lineTo(bx + 20, baseY); g.lineTo(x, y); g.closePath(); g.fill(); g.stroke();
  g.translate(bx, by); g.scale(s, s);
  g.fillStyle = C.ink; roundRect(g, -w / 2 + 7, -h / 2 + 9, w, h, 18); g.fill();
  g.fillStyle = '#f6f3ea'; roundRect(g, -w / 2, -h / 2, w, h, 18); g.fill(); g.stroke();
  g.fillStyle = col; g.beginPath(); g.roundRect(-w / 2 + 10, -h / 2 + 8, w - 20, 9, 5); g.fill();
  g.fillStyle = C.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 0, 8);
  g.restore();
  g.save(); g.fillStyle = C.ink; g.beginPath(); g.arc(x, y, 11, 0, Math.PI * 2); g.fill(); g.fillStyle = col; g.beginPath(); g.arc(x, y, 6, 0, Math.PI * 2); g.fill(); g.restore();
}
// quest chip at the top-left: yellow pill "REASON 1 - RAIN"
function chip(api, txt, u = 1) {
  if (!txt || u <= 0) return;
  const g = api.ctx, fs = 44; g.font = '900 ' + fs + 'px ' + api.font; const w = g.measureText(txt).width + 76, h = fs + 34;
  const x = 46 + w / 2, y = api.safe.top.y0 + 150, s = 0.75 + 0.25 * api.ease.outBack(api.clamp(u));
  g.save(); g.globalAlpha = api.clamp(u * 3); g.translate(x, y); g.scale(s, s); g.lineJoin = 'round'; g.lineWidth = 8; g.strokeStyle = C.ink;
  g.fillStyle = C.ink; roundRect(g, -w / 2 + 6, -h / 2 + 7, w, h, h / 2); g.fill();
  g.fillStyle = C.yellow; roundRect(g, -w / 2, -h / 2, w, h, h / 2); g.fill(); g.stroke();
  g.fillStyle = C.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 0, 3); g.restore();
}
const cn = (api, i, word, fb) => cue(api, ((api.sc.cue || [])[i]) || word, fb);          // i-th cue word of the scene (field "cue" in the JSON, so each language names its own words)
const cue = (api, word, fallback) => { const w = api.wordTime(word); return w === null || w === undefined ? fallback : w; };
const sm01 = (api, x) => api.ease.inOut(api.clamp(x));

// ============================================================ WORLD PIECES
// --- house: walls + door + windows, and either a pitched roof (two tiled slabs, gable triangle, optional trusses) or a flat roof with a rim
const TH = 36 * Math.PI / 180, TAN = Math.tan(TH), SL = 0.14;       // roof angle, slab thickness
function makeHouse(api, o) {
  const w = o.w || 3.0, d = o.d || 3.2, wh = o.wh || 2.4, hw = w / 2, ov = 0.3, h = { o, w, d, wh, hw, ov, g: new T.Group() };
  const wallM = mat('#fff', { map: o.wallTex }), roofM = mat('#fff', { map: o.roofTex }), woodM = mat('#fff', { map: o.plankTex }), glassM = mat(C.glass, { roughness: 0.2, emissive: '#6fc4ee', emissiveIntensity: 0.25 });
  put(h.g, blk(w, wh, d, wallM), 0, wh / 2, 0);
  put(h.g, blk(0.8, 1.7, 0.08, woodM), 0, 0.85, d / 2 + 0.04); put(h.g, blk(0.1, 0.1, 0.1, mat('#ffd23f')), 0.25, 0.85, d / 2 + 0.11);
  for (const sx of [-1, 1]) { put(h.g, blk(0.74, 0.74, 0.07, woodM), sx * 0.98, 1.5, d / 2 + 0.035); put(h.g, blk(0.56, 0.56, 0.09, glassM), sx * 0.98, 1.5, d / 2 + 0.05); put(h.g, blk(0.06, 0.56, 0.1, woodM), sx * 0.98, 1.5, d / 2 + 0.055); }
  if (o.roof === 'pitch') {
    const rise = hw * TAN, L = (hw + ov) / Math.cos(TH), len = d + 0.5;
    h.rise = rise; h.ridgeY = wh + rise;
    h.gable = new T.Group(); h.g.add(h.gable);
    const tri = new T.Shape(); tri.moveTo(-hw, 0); tri.lineTo(hw, 0); tri.lineTo(0, rise); tri.closePath();
    const gtex = o.wallTex.clone(); gtex.wrapS = gtex.wrapT = T.RepeatWrapping; gtex.repeat.set(1 / w, 1 / w); gtex.needsUpdate = true;
    const gm = new T.Mesh(new T.ExtrudeGeometry(tri, { depth: d, bevelEnabled: false }), mat('#fff', { map: gtex })); gm.position.set(0, wh, -d / 2); gm.castShadow = gm.receiveShadow = true; h.gable.add(gm);
    put(h.gable, blk(0.5, 0.5, 0.06, glassM), 0, wh + rise * 0.36, d / 2 + 0.02); put(h.gable, blk(0.62, 0.62, 0.05, woodM), 0, wh + rise * 0.36, d / 2 + 0.005);
    h.slabs = new T.Group(); h.g.add(h.slabs);
    h.slab = [-1, 1].map(s => {
      const m = blk(L, SL, len, roofM), mid = (hw + ov) / 2, yl = wh + rise - mid * TAN;      // centre of the line from the ridge to the eave
      m.rotation.z = -s * TH;                                                                  // slab lies ON that line, raised by half its thickness along the normal
      m.userData.base = V(s * mid + s * Math.sin(TH) * SL / 2, yl + Math.cos(TH) * SL / 2, 0); m.position.copy(m.userData.base); h.slabs.add(m); return m;
    });
    const cap = blk(0.26, 0.26, len, mat(C.roofDk)); cap.rotation.z = Math.PI / 4; cap.userData.base = V(0, wh + rise + SL * 0.7, 0); cap.position.copy(cap.userData.base); h.slabs.add(cap); h.cap = cap;
    // trusses (wooden triangles): front one sits on the front wall, then middle, then back
    h.truss = new T.Group(); h.g.add(h.truss); h.truss.visible = false; h.trussZ = [d / 2 - 0.1, 0, -d / 2 + 0.1];
    const bt = 0.2, bd = 0.16, tw = mat('#fff', { map: o.plankTex });
    for (const z of h.trussZ) {
      for (const s of [-1, 1]) {
        const raf = blk(hw / Math.cos(TH) + 0.04, bt, bd, tw); raf.rotation.z = -s * TH;
        const mx = s * hw / 2, my = wh + rise / 2 - (bt / 2) / Math.cos(TH) * 1.0; raf.position.set(mx, my - 0.0, z); h.truss.add(raf);
      }
      put(h.truss, blk(w, bt, bd, tw), 0, wh + bt / 2, z); put(h.truss, blk(bt, rise - 0.1, bd, tw), 0, wh + rise / 2, z);
    }
    for (const yy of [0.25, 0.62]) for (const s of [-1, 1]) { const pl = blk(0.14, 0.14, d, tw); pl.rotation.z = -s * TH; put(h.truss, pl, s * hw * (1 - yy) + s * Math.sin(TH) * 0.07, wh + rise * yy + Math.cos(TH) * 0.07, 0); }   // purlins lie on the rafters
  } else {
    h.ridgeY = wh + 0.16; h.rim = 0.28; h.poolTop = 0.24;
    put(h.g, blk(w + 0.3, 0.16, d + 0.3, mat('#fff', { map: o.flatTex })), 0, wh + 0.08, 0);
    const rm = mat(o.rimCol || '#c9cfd6');
    put(h.g, blk(w + 0.3, h.rim, 0.12, rm), 0, wh + 0.16 + h.rim / 2, (d + 0.3) / 2 - 0.06); put(h.g, blk(w + 0.3, h.rim, 0.12, rm), 0, wh + 0.16 + h.rim / 2, -(d + 0.3) / 2 + 0.06);
    put(h.g, blk(0.12, h.rim, d + 0.06, rm), (w + 0.3) / 2 - 0.06, wh + 0.16 + h.rim / 2, 0); put(h.g, blk(0.12, h.rim, d + 0.06, rm), -(w + 0.3) / 2 + 0.06, wh + 0.16 + h.rim / 2, 0);
    h.pool = blk(w + 0.3 - 0.24, 1, d + 0.3 - 0.24, new T.MeshStandardMaterial({ color: C.water, roughness: 0.15, transparent: true, opacity: 0.88, depthWrite: false }), false);
    h.pool.position.set(0, wh + 0.16, 0); h.g.add(h.pool); h.pool.visible = false;
  }
  return h;
}
function roofSurfaceY(h, x) {                                         // top of the pitched roof at x (house space)
  const ax = Math.abs(x); return h.wh + h.rise - ax * TAN + SL / Math.cos(TH);
}
function resetHouse(h) {
  if (h.slabs) { h.slabs.children.forEach(m => m.position.copy(m.userData.base)); h.slabs.visible = true; h.gable.visible = true; h.truss.visible = false; }
  if (h.pool) { h.pool.visible = false; }
}

// --- rain: drops fall from a cloud over a house; on a pitched roof they slide to the eaves, on a flat roof they feed the pool
const NDROP = 70;
function makeDrops(api, seed) {
  const r = api.rng(seed), d = [];
  for (let i = 0; i < NDROP; i++) d.push({ ox: (r() - 0.5) * 3.2, oz: (r() - 0.5) * 3.0, ph: r(), v: 5 + r() * 1.5 });
  const m = new T.InstancedMesh(boxGeo(), mat(C.water, { roughness: 0.2, emissive: '#2a7ac0', emissiveIntensity: 0.25 }), NDROP);
  m.frustumCulled = false; m.castShadow = false; scene.add(m); return { m, d };
}
const DUM = () => (DUM.o || (DUM.o = new T.Object3D()));
function rainOn(api, R, h, tc, t0, amount, cloudY) {
  const dm = DUM(), cyc = 3.2;
  for (let i = 0; i < NDROP; i++) {
    const p = R.d[i]; let on = amount * NDROP > i && tc > t0;
    let x = 0, y = -10, z = 0, sc = 0.0, sx = 0.08, sy = 0.24;
    if (on) {
      const tau = (((tc - t0) + p.ph * cyc) % cyc);
      const flat = h.o.roof !== 'pitch', top = flat ? h.wh + 0.16 + (h.pool.scale.y > 0.01 ? h.pool.scale.y : 0) : roofSurfaceY(h, p.ox);
      const tf = (cloudY - top) / p.v;
      x = h.g.position.x + p.ox; z = h.g.position.z + p.oz; y = cloudY - tau * p.v;
      if (tau < tf) { sc = 1; }
      else if (flat) { sc = 0; }
      else {
        const sgn = p.ox >= 0 ? 1 : -1, vs = 2.1, ax = Math.abs(p.ox) + (tau - tf) * vs, edge = h.hw + h.ov;
        if (ax < edge) { x = h.g.position.x + sgn * ax; y = h.g.position.y + roofSurfaceY(h, ax) + 0.04; sc = 1; sx = 0.14; sy = 0.1; }
        else { const tt = tau - tf - (edge - Math.abs(p.ox)) / vs, yy = h.g.position.y + roofSurfaceY(h, edge) - tt * 4.5; x = h.g.position.x + sgn * edge; y = yy; sc = yy > 0.05 ? 1 : 0; sx = 0.08; sy = 0.2; }
      }
    }
    dm.position.set(x, y, z); dm.scale.set(sx * sc, sy * sc, sx * sc); dm.updateMatrix(); R.m.setMatrixAt(i, dm.matrix);
  }
  R.m.instanceMatrix.needsUpdate = true;
}
function hideDrops(R) { const dm = DUM(); dm.position.set(0, -20, 0); dm.scale.set(0, 0, 0); dm.updateMatrix(); for (let i = 0; i < NDROP; i++) R.m.setMatrixAt(i, dm.matrix); R.m.instanceMatrix.needsUpdate = true; }

// --- sway frames (rectangle wobbles into a parallelogram; the diagonal makes two triangles that cannot)
function makeFrame(api, diag, woodM) {
  const f = { g: new T.Group(), diag }, FW = 1.5, FH = 1.5, b = 0.2, dp = 0.16, y0 = 0.12 + b;
  f.FW = FW; f.FH = FH; f.b = b; f.y0 = y0;
  put(f.g, blk(FW + 0.6, 0.12, 0.7, mat(C.stone)), 0, 0.06, 0);
  put(f.g, blk(FW + b, b, dp, woodM), 0, 0.12 + b / 2, 0);
  f.postL = new T.Group(); f.postR = new T.Group(); f.postL.position.set(-FW / 2, y0, 0); f.postR.position.set(FW / 2, y0, 0);
  put(f.postL, blk(b, FH, dp, woodM), 0, FH / 2, 0); put(f.postR, blk(b, FH, dp, woodM), 0, FH / 2, 0); f.g.add(f.postL, f.postR);
  f.top = blk(FW + b, b, dp, woodM); f.g.add(f.top);
  const peg = mat('#6d4a2a'); f.pegs = [0, 1, 2, 3].map(() => { const p = blk(0.27, 0.27, 0.2, peg); f.g.add(p); return p; });
  if (diag) {
    const len = Math.hypot(FW, FH + b), a = Math.atan2(FH + b, FW);
    f.dg = blk(len, b * 0.8, dp, woodM); f.dg.rotation.z = a; f.dg.position.set(0, y0 + FH / 2, dp); f.g.add(f.dg);
    const tr = (pts, col) => { const sh = new T.Shape(); sh.moveTo(...pts[0]); sh.lineTo(...pts[1]); sh.lineTo(...pts[2]); sh.closePath(); const m = new T.Mesh(new T.ShapeGeometry(sh), new T.MeshBasicMaterial({ color: col, transparent: true, opacity: 0, side: T.DoubleSide, depthWrite: false })); m.position.z = 0.0; f.g.add(m); return m; };
    const x0 = -FW / 2 + b / 2 + 0.01, x1 = FW / 2 - b / 2 - 0.01, ya = y0 + 0.01, yb = y0 + FH - 0.01;      // the opening between the beams
    f.tris = [tr([[x0, ya], [x1, ya], [x1, yb]], '#ffd23f'), tr([[x0, ya], [x1, yb], [x0, yb]], '#43c8ff')];
  }
  return f;
}
function swayFrame(f, gam) {                                           // gam = lean angle of the posts (rad)
  const s = Math.sin(gam), c = Math.cos(gam); f.postL.rotation.z = -gam; f.postR.rotation.z = -gam;
  const ty = f.y0 + f.FH * c + f.b / 2; f.top.position.set(f.FH * s, ty, 0);
  const px_ = [[-f.FW / 2, f.y0 - f.b / 2], [f.FW / 2, f.y0 - f.b / 2], [-f.FW / 2 + f.FH * s, ty], [f.FW / 2 + f.FH * s, ty]];
  f.pegs.forEach((p, i) => p.position.set(px_[i][0], px_[i][1] + 0.0, 0.0));
}

// --- trees (log + leaf cubes), cactus, path, rainbow, sun
function makeTree(api, x, z, hgt, r) {
  const g = new T.Group(), trunk = mat('#8a5a30', { map: pix(api, '#8a5a30', 0.2, 'log', 'plank') }), l1 = mat(C.leaf), l2 = mat(C.leaf2);
  put(g, blk(0.38, hgt, 0.38, trunk), 0, hgt / 2, 0);
  put(g, blk(1.9, 1.1, 1.9, l1), 0, hgt + 0.3, 0); put(g, blk(1.3, 0.9, 1.3, l2), 0, hgt + 1.15, 0); put(g, blk(0.7, 0.5, 0.7, l1), 0, hgt + 1.75, 0);
  g.position.set(x, 0, z); g.rotation.y = r; return g;
}
function makeCactus(api, x, z, hgt) {
  const g = new T.Group(), m = mat('#3f9e4a', { map: pix(api, '#3f9e4a', 0.1, 'cac') });
  put(g, blk(0.5, hgt, 0.5, m), 0, hgt / 2, 0); put(g, blk(0.9, 0.3, 0.3, m), 0.55, hgt * 0.55, 0); put(g, blk(0.3, 0.7, 0.3, m), 0.9, hgt * 0.55 + 0.25, 0);
  g.position.set(x, 0, z); return g;
}

// ============================================================ WORLD (built once)
const K = {};
function hgtAt(x, z) {                                                // flat stage, low hills only far behind (z < -10) so the camera never meets a block
  const dz = -z - 10; if (dz <= 0) return 0;
  const n = (Math.sin(x * 0.55 + 1) + Math.sin(z * 0.8 + x * 0.3) + 2) * 0.25;
  return Math.min(3, Math.floor(dz * 0.55 * (0.55 + n)));
}
export function khoiTao(api) {
  T = api.THREE;
  scene = new T.Scene(); cam = new T.PerspectiveCamera(42, api.W / api.H, 0.05, 400);
  scene.fog = new T.Fog(C.skyBot, 30, 95);
  api.renderer.shadowMap.enabled = true; api.renderer.shadowMap.type = T.PCFSoftShadowMap;
  api.renderer.toneMapping = T.NeutralToneMapping; api.renderer.toneMappingExposure = 1.02;
  scene.add(new T.HemisphereLight(0xdff2ff, 0xb8c8a0, 1.2));
  sunL = new T.DirectionalLight(0xfff4dc, 2.3); sunL.castShadow = true; sunL.shadow.mapSize.set(2048, 2048);
  const sc = sunL.shadow.camera; sc.left = sc.bottom = -8; sc.right = sc.top = 8; sc.near = 1; sc.far = 50; sunL.shadow.radius = 5; sunL.shadow.bias = -0.0006; sunL.shadow.normalBias = 0.03;
  scene.add(sunL, sunL.target);
  // sky dome (follows the camera) + blocky sun
  const sm = new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, uniforms: { top: { value: new T.Color(C.skyTop) }, bot: { value: new T.Color(C.skyBot) } },
    vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 top; uniform vec3 bot; varying vec3 vP; void main(){ float h = clamp(vP.y * 1.5 + 0.1, 0.0, 1.0); gl_FragColor = vec4(mix(bot, top, pow(h, 0.7)), 1.0);\n#include <colorspace_fragment>\n}' });
  sky = new T.Mesh(new T.SphereGeometry(300, 24, 12), sm); sky.renderOrder = -10; scene.add(sky);
  sunBox = new T.Group(); const sm2 = new T.MeshBasicMaterial({ color: C.sun, fog: false });
  const core = new T.Mesh(boxGeo(), sm2); core.scale.set(7, 7, 1); sunBox.add(core);
  for (let i = 0; i < 8; i++) { const r = new T.Mesh(boxGeo(), sm2); const a = i * Math.PI / 4; r.scale.set(1.6, 3.4, 0.6); r.position.set(Math.sin(a) * 7.2, Math.cos(a) * 7.2, 0); r.rotation.z = -a; sunBox.add(r); }
  scene.add(sunBox);
  // terrain: instanced cubes (grass top, dirt below, sand in the dry patch), plus a far plane that fades into the fog
  const tG = pix(api, C.grass, 0.14, 'gtop'), tS = pix(api, C.grass, 0.1, 'gside', 'grassSide'), tD = pix(api, C.dirt, 0.14, 'dirt'), tSa = pix(api, C.sand, 0.07, 'sand');
  const mG = [mat('#fff', { map: tS }), mat('#fff', { map: tS }), mat('#fff', { map: tG }), mat('#fff', { map: tD }), mat('#fff', { map: tS }), mat('#fff', { map: tS })];
  const mD = mat('#fff', { map: tD }), mSa = mat('#fff', { map: tSa });
  const cells = { grass: [], dirt: [], sand: [] };
  for (let ix = -16; ix <= 40; ix++) for (let iz = -22; iz <= 24; iz++) {
    const sand = ix >= 16, hh = hgtAt(ix, iz);
    for (let k = 0; k <= hh; k++) { if (sand) cells.sand.push([ix, k - 0.5, iz]); else if (k === hh) cells.grass.push([ix, k - 0.5, iz]); else cells.dirt.push([ix, k - 0.5, iz]); }
  }
  const mk = (list, m) => { const im = new T.InstancedMesh(boxGeo(), m, Math.max(1, list.length)), dm = DUM(), r = api.rng('tint' + list.length); const c = new T.Color();
    list.forEach((p, i) => { dm.position.set(p[0], p[1], p[2]); dm.scale.set(1, 1, 1); dm.updateMatrix(); im.setMatrixAt(i, dm.matrix); const v = 0.94 + r() * 0.1; im.setColorAt(i, c.setRGB(v, v, v)); });
    im.receiveShadow = true; im.castShadow = false; im.frustumCulled = false; scene.add(im); return im; };
  mk(cells.grass, mG); mk(cells.dirt, mD); mk(cells.sand, mSa);
  const far = new T.Mesh(new T.PlaneGeometry(900, 900), mat('#6cbb48')); far.rotation.x = -Math.PI / 2; far.position.y = -0.03; far.receiveShadow = true; scene.add(far);
  // textures shared by houses
  const wallTex = pix(api, '#f2e2bf', 0.05, 'wall', 'brick'), roofTex = pix(api, C.roof, 0.05, 'roof', 'roof'), plankTex = pix(api, C.plank, 0.07, 'plank', 'plank'), flatTex = pix(api, '#c9cfd6', 0.06, 'flat');
  const roofTex2 = pix(api, '#3d86e0', 0.05, 'roof2', 'roof'), roofTex3 = pix(api, '#43b05a', 0.05, 'roof3', 'roof'), roofTex4 = pix(api, '#8e5bd6', 0.05, 'roof4', 'roof');
  const wallTex2 = pix(api, '#f3d9a8', 0.05, 'wall2', 'brick'), wallDesert = pix(api, '#fff1d6', 0.04, 'wallD', 'brick');
  K.P = makeHouse(api, { roof: 'pitch', wallTex, roofTex, plankTex });
  K.F = makeHouse(api, { roof: 'flat', wallTex: wallTex2, flatTex, plankTex }); K.F.g.position.set(-5.2, 0, 0);
  K.D = makeHouse(api, { roof: 'flat', wallTex: wallDesert, flatTex: pix(api, '#d98a52', 0.06, 'flatD'), plankTex, rimCol: '#d98a52' }); K.D.g.position.set(24, 0, 0);
  K.V = [[-8.6, -8, roofTex2, wallTex], [8.4, -7.5, roofTex3, wallTex2], [-2.2, -12.5, roofTex4, wallTex], [13.5, -9.5, roofTex, wallTex2]].map(([x, z, rt, wt]) => { const h = makeHouse(api, { roof: 'pitch', wallTex: wt, roofTex: rt, plankTex }); h.g.position.set(x, 0, z); h.g.rotation.y = x < 0 ? 0.15 : -0.15; return h; });
  [K.P, K.F, K.D].concat(K.V).forEach(h => scene.add(h.g));
  // path to the door, trees, cacti
  const pathM = mat('#e9d9a5', { map: pix(api, '#e9d9a5', 0.07, 'path') });
  for (const [x, z, w, d] of [[0, 4.6, 1.2, 6], [-5.2, 4.6, 1.2, 6]]) { const p = blk(w, 0.04, d, pathM, false); p.position.set(x, 0.021, z); scene.add(p); }
  const rt = api.rng('trees'), stage = [[0, 0, 3.2], [-5.2, 0, 3.2], [24, 0, 4], [8.4, -7.5, 3], [-8.6, -8, 3], [-2.2, -12.5, 3], [13.5, -9.5, 3], [8.4, 0, 5], [0, 5, 2]];
  let placed = 0, tries = 0;
  while (placed < 26 && tries < 400) {
    tries++; const x = -15 + rt() * 31, z = -20 + rt() * 36; if (x > 14.5) continue;
    if (stage.some(s => Math.hypot(x - s[0], z - s[1]) < s[2] + 1.6)) continue;
    if (z > 3.5) continue;                                                       // keep the camera lane (z > 3.5) clear of trees
    const tr = makeTree(api, x, z, 1.1 + rt() * 0.9, rt() * 3); tr.position.y = hgtAt(Math.round(x), Math.round(z)); scene.add(tr); placed++;
  }
  [[19, 3.5, 1.5], [21.3, 2.4, 1.9], [27.8, 1.6, 1.6], [28.5, -3, 1.3], [32, 6, 1.4], [33, -6, 1.6], [18, -6.5, 1.1], [26.8, 5.6, 1.2]].forEach(([x, z, h]) => scene.add(makeCactus(api, x, z, h)));
  // clouds, rain, voxel glyphs, frames, rainbow
  K.clouds = [makeCloud(api, 'c1', 1.1), makeCloud(api, 'c2', 1.1), makeCloud(api, 'c3', 1.4), makeCloud(api, 'c4', 1.2)]; K.clouds.forEach(c => scene.add(c));
  K.rainP = makeDrops(api, 'rainP'); K.rainF = makeDrops(api, 'rainF');
  K.q = voxelGlyph(['.###.', '#...#', '....#', '...#.', '..#..', '.....', '..#..'], 0.26, mat('#ffcf33', { emissive: '#ff9a00', emissiveIntensity: 0.25 })); K.q.position.set(0, 5.6, 0); scene.add(K.q);
  K.arrow = voxelGlyph(['..###..', '..###..', '..###..', '#######', '.#####.', '..###..', '...#...'], 0.11, mat('#ff4b3e', { emissive: '#c01810', emissiveIntensity: 0.25 })); scene.add(K.arrow);
  K.heart = voxelGlyph(['.##.##.', '#######', '#######', '.#####.', '..###..', '...#...'], 0.34, mat('#ff4b6e', { emissive: '#d01040', emissiveIntensity: 0.25 })); scene.add(K.heart);
  K.frames = new T.Group(); const fw = mat('#fff', { map: plankTex });
  K.fA = makeFrame(api, false, fw); K.fA.g.position.set(7.2, 0, 0); K.fB = makeFrame(api, true, fw); K.fB.g.position.set(9.6, 0, 0);
  K.frames.add(K.fA.g, K.fB.g); scene.add(K.frames);
  K.wind = []; { const wm = mat('#ffffff', { emissive: '#ffffff', emissiveIntensity: 0.4, transparent: true, opacity: 0.8 }), r = api.rng('wind'); for (let i = 0; i < 9; i++) { const m = blk(1.3, 0.07, 0.07, wm, false); m.userData = { y: 0.4 + r() * 2.1, z: 1.0 + r() * 1.0, ph: r(), sp: 6 + r() * 3 }; scene.add(m); K.wind.push(m); } }
  K.rainbow = new T.Group(); ['#ff4b3e', '#ff9f1c', '#ffe14d', '#4cd964', '#2f9bff', '#8b5cf6'].forEach((col, i) => { const rm = new T.MeshBasicMaterial({ color: col, fog: false }), R = 30 - i * 0.9; for (let k = 0; k <= 36; k++) { const a = Math.PI * k / 36; const b = new T.Mesh(boxGeo(), rm); b.scale.set(1.15, 1.15, 0.8); b.position.set(Math.cos(a) * R, Math.sin(a) * R, 0); b.rotation.z = a; K.rainbow.add(b); } });
  K.rainbow.position.set(2, -1, -62); scene.add(K.rainbow);
  K.flow = []; { const fm = mat('#ffb12a', { emissive: '#ff8a00', emissiveIntensity: 0.5 }); for (let i = 0; i < 24; i++) { const m = blk(0.16, 0.16, 0.16, fm, false); scene.add(m); K.flow.push(m); } }
  K.kid1 = makeKid(api, '#ff5a6e', '#7a4a22', '#2e3f78', '#ffcf33'); K.kid2 = makeKid(api, '#3fa5ff', '#2b2b36', '#4a4a5e', '#ff7a2a');
  scene.add(K.kid1.g, K.kid2.g);
}

// ============================================================ SHOTS (edit these for a new topic)
const REL = (api) => api.sc.labels || [];
function subj(...o) { o.forEach(x => SUBJ.push(x)); }
function focus(x, z) { sunL.target.position.set(x, 0, z); sunL.position.set(x - 6, 11, z + 7); sunL.target.updateMatrixWorld(); }
const yawTo = (x, z) => Math.atan2(cam.position.x - x, cam.position.z - z);        // the character looks at the camera
function reset(api) {
  sunPos = null; SUBJ.length = 0; [K.kid1, K.kid2].forEach(park); [K.P, K.F, K.D].concat(K.V).forEach(resetHouse);
  [[-10, 11, -14], [9, 12, -18], [-1, 13, -26], [22, 12, -16]].forEach((p, i) => { K.clouds[i].position.set(p[0] + 0.25 * api.t, p[1], p[2]); K.clouds[i].visible = true; });
  hideDrops(K.rainP); hideDrops(K.rainF); K.q.visible = false; K.arrow.visible = false; K.heart.visible = false; K.frames.visible = false; K.wind.forEach(w => w.visible = false); K.rainbow.visible = false;
  K.flow.forEach(m => m.visible = false);
}
const SHOTS = {
  // 1. hook: a game-style fly-in to the red-roof house, a golden voxel "?" floats above the triangle, the kid waves
  hook_flyin(tc, api) {
    focus(0.5, 3);
    flight(api, [[[3.0, 1.3, 11.8], [0.2, 1.4, 0]], [[2.0, 1.35, 11.2], [0.2, 1.55, 0]], [[1.0, 1.5, 10.6], [0.3, 1.8, 0]]], tc / api.dur);
    pose(K.kid1, { x: 1.5, z: 2.4, yaw: yawTo(1.5, 2.4), ls: 2.7 + 0.35 * Math.sin(tc * 7), hy: 0.1 });
    K.q.visible = true; K.q.position.set(1.5, 2.75 + 0.08 * Math.sin(tc * 2.2), 2.4); K.q.scale.setScalar(0.8); K.q.rotation.y = 0.35 * Math.sin(tc * 0.9);
    subj(K.kid1.g);
  },
  // 2. rain test: a flat roof (pool grows) then a pitched roof (water slides off); the camera pans between them
  rain_test(tc, api) {
    const L = REL(api), tp = cn(api, 0, 'nowhere', 2.4), tsl = cn(api, 1, 'sloped', 5.4), ts = cn(api, 2, 'slide', tsl + 1.0), pan = sm01(api, (tc - (tsl - 1.2)) / 2.4);
    const cx = api.lerp(-5.2, 0, pan); focus(cx, 3);
    const k = sm01(api, tc / 1.0);
    K.clouds[0].position.set(-5.2 - 4 * (1 - k), 7.4, 0.2); K.clouds[1].position.set(0 - 4 * (1 - k), 7.4, 0.2);
    const ph = 0.24 * api.clamp((tc - 1.0) / 4.5); K.F.pool.visible = ph > 0.02; K.F.pool.scale.y = Math.max(0.001, ph); K.F.pool.position.y = K.F.wh + 0.16 + ph / 2;
    rainOn(api, K.rainF, K.F, tc, 0.6, 1, 7.0); rainOn(api, K.rainP, K.P, tc, 0.6, 1, 7.0);
    cam.position.set(cx + 0.4, 4.7, 10.4); cam.lookAt(cx, 2.9, 0); cam.updateMatrixWorld();
    sign(api, L[0], K.F.g.localToWorld(V(0.6, K.F.wh + 0.3, 1.0)), 0, -330, Math.min((tc - tp) / 0.5, (tsl - 1.2 - tc) / 0.3));
    sign(api, L[1], K.P.g.localToWorld(V(1.7, K.P.wh - 0.1, 1.0)), 0, -420, (tc - ts) / 0.5, '#43c8ff');
  },
  // 3. strength: wind pushes two frames; the rectangle leans over, the one with a diagonal (two triangles) stays firm
  wind_frames(tc, api) {
    const L = REL(api), tg = cn(api, 0, 'triang', cn(api, 1, 'slanted', 4.8));
    K.frames.visible = true; focus(8.4, 2);
    const gust = (x) => { const m = Math.max(0, Math.sin(x * 2 * Math.PI / 2.6)); return m * m; };
    const g = gust(tc - 0.5) * api.clamp((tc - 0.4) / 0.6);
    swayFrame(K.fA, 0.42 * g); swayFrame(K.fB, 0.012 * g);
    K.fB.tris.forEach((m, i) => { m.material.opacity = 0.55 * api.clamp((tc - tg - i * 0.5) / 0.5); });
    K.wind.forEach((w) => { const u = w.userData, p = ((tc * u.sp * 0.25 + u.ph * 10) % 10) / 10; w.visible = g > 0.05; w.position.set(5.2 + p * 8, u.y, u.z); w.scale.x = 1.3 * api.clamp(g * 1.6); });
    cam.position.set(8.4 + 0.5 * Math.sin(tc * 0.4), 2.3, 11.4); cam.lookAt(8.4, 1.25, 0); cam.updateMatrixWorld();
    const top = (f, gg) => f.g.localToWorld(V(f.FH * Math.sin(gg), f.y0 + f.FH + 0.3, 0.1));
    sign(api, L[0], top(K.fA, 0.42 * g), -10, -360, (tc - 2.2) / 0.5, '#ff7a45'); sign(api, L[1], top(K.fB, 0.012 * g), 10, -170, (tc - tg - 1.0) / 0.5, '#43c8ff');
    subj(K.fA.g, K.fB.g);
  },
  // 4. weight: the roof frame (wooden triangles = trusses) spreads the load down into the walls
  truss_flow(tc, api) {
    const L = REL(api), P = K.P, tw = cn(api, 0, 'weight', 2.0), hw = P.hw, bt = 0.2;
    focus(0, 1.5); P.slabs.visible = false; P.gable.visible = false; P.truss.visible = true;
    flight(api, [[[4.2, 5.2, 11.6], [0.0, 3.0, 0.8]], [[1.4, 4.9, 11.0], [0.0, 2.9, 0.8]], [[-2.4, 4.2, 10.4], [0.0, 2.6, 0.8]]], tc / api.dur);
    const a = api.clamp((tc - 0.4) / 0.5); K.arrow.visible = a > 0; K.arrow.position.set(0, P.ridgeY + 0.95 + 0.12 * Math.sin(tc * 3.2), P.trussZ[0] + 0.1); K.arrow.scale.setScalar(0.4 + 0.6 * api.ease.outBack(a)); 
    const flow = api.clamp((tc - tw) / 0.5), seg1 = hw / Math.cos(TH), seg2 = P.wh - 0.25, zc = P.d / 2 + 0.09;
    K.flow.forEach((m, i) => {
      const side = i % 2 ? 1 : -1, s = (((tc * 0.45 + (i >> 1) / 12) % 1)) * (seg1 + seg2); let x, y;
      if (s < seg1) { const q = s / seg1; x = side * hw * q; y = P.wh + P.rise * (1 - q) - bt / 2 / Math.cos(TH); }
      else { const q = (s - seg1) / seg2; x = side * (hw - 0.12); y = P.wh - q * seg2; }
      m.visible = flow > 0; m.position.set(x, y, zc); m.scale.setScalar(0.14 * Math.max(0.001, flow));
    });
    sign(api, L[0], P.g.localToWorld(V(-hw * 0.5, P.wh + P.rise * 0.5 - 0.12, P.trussZ[0] + 0.1)), -140, -300, (tc - 1.0) / 0.5);
    sign(api, L[1], P.g.localToWorld(V(hw - 0.12, 1.1, P.d / 2 + 0.2)), -30, 330, (tc - tw - 1.0) / 0.5, '#43c8ff');
  },
  // 5. climate: start at the rainy green land (steep roof), fly to a sunny dry land (flat roof is fine)
  climate_flight(tc, api) {
    const L = REL(api), tr = cn(api, 0, 'steep', 1.8), td = cn(api, 1, 'dry', 4.4);
    const fl = sm01(api, (tc - (tr + 0.9)) / Math.max(1.5, td - tr - 1.0));
    focus(api.lerp(0, 24, fl), 3); sunPos = V(30, 17, -60);
    flight(api, [[[1.4, 3.6, 10.2], [0.4, 2.7, 0]], [[13.5, 4.6, 10.8], [12, 2.5, 0]], [[24.0, 2.0, 10.6], [24.0, 1.6, 0]]], fl);
    K.clouds[2].position.set(0.2, 7.4, 0.3); rainOn(api, K.rainP, K.P, tc, 0.2, 0.8, 7.0);
    pose(K.kid2, { x: 22.9, z: 2.2, yaw: yawTo(22.9, 2.2), ls: 2.6 + 0.3 * Math.sin(tc * 7), hy: 0.1 });
    sign(api, L[0], K.P.g.localToWorld(V(1.4, K.P.wh + 0.9, 0.8)), 0, -380, Math.min((tc - tr) / 0.5, (tr + 3.0 - tc) / 0.3, (0.18 - fl) / 0.08), '#43c8ff');
    sign(api, L[1], K.D.g.localToWorld(V(0, K.D.wh + 0.4, 0.5)), 0, 230, (tc - td) / 0.5, '#ff9f1c');
    subj(K.kid2.g);
  },
  // 6. payoff: two friends jump for joy, the camera pulls back over the village, a voxel heart and a rainbow
  village_payoff(tc, api) {
    const L = REL(api), u = api.clamp(tc / api.dur);
    focus(0, 2); K.rainbow.visible = true; K.heart.visible = true;
    flight(api, [[[2.8, 1.6, 11.6], [0.0, 1.2, 2.6]], [[1.0, 3.8, 13.5], [0.0, 2.4, 0.0]], [[-1.0, 8.0, 19.0], [0.0, 1.2, 0.6]]], u);
    const j = (ph) => Math.max(0, Math.sin(tc * 5.2 + ph)) * 0.35;
    pose(K.kid1, { x: -0.7, z: 2.8, yaw: yawTo(-0.7, 2.8), ls: 2.7, rs: 2.7, jump: j(0), hy: 0.1 }); pose(K.kid2, { x: 0.8, z: 2.8, yaw: yawTo(0.8, 2.8), ls: 2.7, rs: 2.7, jump: j(1.2), hy: -0.1 });
    K.heart.position.set(0, K.P.ridgeY + 1.35 + 0.1 * Math.sin(tc * 2.4), 0.3); K.heart.scale.setScalar(0.12 + 0.68 * api.ease.outBack(api.clamp((tc - 0.6) / 0.6)));
    sign(api, L[0], K.P.g.localToWorld(V(0, K.P.ridgeY + 0.3, 0.5)), 0, -250, (tc - cn(api, 0, 'not', api.dur - 2.4)) / 0.5, '#ff4b6e');
    subj(K.kid1.g, K.kid2.g);
  },
};
const ORDER = ['hook_flyin', 'rain_test', 'wind_frames', 'truss_flow', 'climate_flight', 'village_payoff'];

// ============================================================ every frame
export function ve(t, api) {
  const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  reset(api); f(api.tCanh, api);
  sky.position.copy(cam.position); if (sunPos) { sunBox.position.copy(sunPos); sunBox.scale.setScalar(0.8); } else { sunBox.position.copy(cam.position).addScaledVector(V(-0.3, 0.52, -0.8).normalize(), 220); sunBox.scale.setScalar(4.2); } sunBox.lookAt(cam.position);
  if (api.sc.chip) chip(api, api.sc.chip, api.tCanh / 0.4);
  api.renderer.render(scene, cam);
}
// boxes (px) of the main subjects of the shot, for the checker (cut by the frame edge / covered by a subtitle)
export function hop(t, api) {
  const out = [];
  for (const o of SUBJ) {
    const b = new T.Box3().setFromObject(o); if (b.isEmpty()) continue;
    let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, ok = true;
    for (let i = 0; i < 8; i++) { const p = V(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).project(cam); if (p.z > 1) { ok = false; break; } const x = (p.x * 0.5 + 0.5) * api.W, y = (1 - (p.y * 0.5 + 0.5)) * api.H; x0 = Math.min(x0, x); x1 = Math.max(x1, x); y0 = Math.min(y0, y); y1 = Math.max(y1, y); }
    if (ok) out.push([x0, y0, x1, y1]);
  }
  return out;
}
