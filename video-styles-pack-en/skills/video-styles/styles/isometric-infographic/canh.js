// isometric-infographic: a clean 3D diagram seen from an isometric (orthographic) camera. Pastel blocks on a light floor, soft shadows,
// pipes whose flow glows, numbered labels and dimension arrows, parts that grow up out of the ground or lift apart to show layers.
// Sample topic: "How does a water tower give your tap its pressure?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (pastel materials, box/cylinder makers, grow(), pipe() with the glowing flow shader, iso camera,
//     tag()/dim()/num() overlays). Replace the WORLD part (floor, tower, houses, pipes) with your own objects.
//   - Each scene of kich-ban.json names a "shot"; SHOTS sets the state S of the world (how much of each part is grown, where the
//     camera looks) and draws the labels. Every word shown in the picture comes from the scene's "labels" (JSON).
//   - Timing: api.wordTime('word') starts a move on that spoken word; fractions of api.dur otherwise.
//   - The picture must be a function of t only: no Math.random, Date, timers. Build meshes once in khoiTao(), only move them in ve().

export const options = { subtitleStyle: 'label', transition: 'dip', transitionColor: '#f3f8fd' };

// ============================================================ SHARED HELPERS (keep)
let T, scene, cam, sun;
const C = {                                                     // palette (STYLE.md "Look"): pastel blocks, light floor, one glow colour
  bgTop: '#f1f6fc', bgBot: '#d9e5f5', floor: '#dfe8f4', floorSide: '#c9d7ea', grid: 0xc3d3e8,
  mint: '#9fe3cf', lilac: '#bdb7f4', peach: '#ffc7b0', butter: '#ffe6a0', rose: '#ffc3d3', sky: '#b9dcff', leaf: '#bfe8c8', white: '#f6fafe', steel: '#cdd9ea',
  water: '#6cc7ff', glow: '#27c8ff', pipe: '#d3deee', ink: '#23405e', coral: '#ff8573', teal: '#14a8c4',
};
const V = (x, y, z) => new T.Vector3(x, y, z);
const PIPES = [];                                               // every pipe piece: the frame loop feeds them time + reveal
const std = (col, o = {}) => new T.MeshStandardMaterial(Object.assign({ color: col, roughness: 0.82, metalness: 0 }, o));
function mk(geo, mat, parent, x = 0, y = 0, z = 0, shadow = true) { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = shadow; m.receiveShadow = true; if (parent) parent.add(m); return m; }
const boxAt = (parent, w, h, d, col, x, y, z) => mk(new T.BoxGeometry(w, h, d), std(col), parent, x, y + h / 2, z);       // base of the box sits at y
const cylAt = (parent, r, h, col, x, y, z, seg = 40) => mk(new T.CylinderGeometry(r, r, h, seg), std(col), parent, x, y + h / 2, z);
function grow(g, k, y0 = 0, base = 0) {                        // pop a part up out of its base: k 0 -> 1 with a small overshoot (y0 = height of that base, base = group's rest y)
  const e = Math.max(0, k); g.visible = e > 0.002; const s = e < 1 ? 0.62 + 0.38 * Math.min(1, e) : 1, sy = Math.max(0.001, k >= 1 ? 1 : popY(e));
  g.scale.set(s, sy, s); g.position.y = base + y0 * (1 - sy);
}
const popY = e => { e = Math.min(1, e); const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(e - 1, 3) + c1 * Math.pow(e - 1, 2); };

// pipe with glowing flow: straight pieces (cylinders) + round joints, one shader. s = distance along the pipe, pulses run with t.
function pipeMat(s0, L, r, o = {}) {
  const m = new T.ShaderMaterial({
    transparent: !!o.shell, depthWrite: !o.shell, side: T.FrontSide,
    uniforms: { s0: { value: s0 }, L: { value: L }, t: { value: 0 }, reveal: { value: 1e9 }, amp: { value: 1 }, base: { value: new T.Color(o.base || C.pipe) }, glow: { value: new T.Color(o.glow || C.glow) }, speed: { value: o.speed || 1.6 }, freq: { value: o.freq || 0.5 }, shell: { value: o.shell ? 1 : 0 } },
    vertexShader: 'uniform float s0; uniform float L; varying float vS; varying vec3 vN; varying vec3 vNv; void main(){ vS = s0 + uv.y * L; vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(mat3(modelMatrix) * normal); vNv = normalize(normalMatrix * normal); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform float t; uniform float reveal; uniform float amp; uniform vec3 base; uniform vec3 glow; uniform float speed; uniform float freq; uniform float shell; varying float vS; varying vec3 vN; varying vec3 vNv; void main(){ if (vS > reveal) discard;' +
      ' float ph = vS * freq - t * speed; float pulse = pow(0.5 + 0.5 * sin(ph * 6.2831853), 3.0); vec3 n = normalize(vN);' +
      ' float lam = 0.8 + 0.2 * dot(n, normalize(vec3(0.35, 0.9, 0.7)));' +
      ' float edge = pow(1.0 - abs(normalize(vNv).z), 2.0);' +
      ' if (shell > 0.5) { float a = pulse * amp * 0.42 * (1.0 - edge * 0.85); if (a < 0.01) discard; gl_FragColor = vec4(glow, a); }' +
      ' else { vec3 col = base * lam; col = mix(col, glow, clamp(0.16 + amp * pulse * 0.84, 0.0, 1.0)); col = mix(col, vec3(1.0), edge * 0.18); gl_FragColor = vec4(col, 1.0); }' +
      '\n#include <colorspace_fragment>\n}',
  });
  PIPES.push(m); return m;
}
function pipe(parent, pts, r, o = {}) {                         // pts: [[x,y,z], ...]; returns { total, end, set(reveal01, amp) }
  const g = new T.Group(); parent.add(g); const start = o.s0 || 0; let s = start; const mats = [];
  for (let i = 0; i < pts.length; i++) {
    const a = V(...pts[i]);
    const j = mk(new T.SphereGeometry(r * 1.02, 14, 10), pipeMat(s, 0, r, o), g, a.x, a.y, a.z, false); mats.push(j.material);
    if (o.shellR) { const q = mk(new T.SphereGeometry(r * o.shellR, 12, 8), pipeMat(s, 0, r, Object.assign({}, o, { shell: 1 })), g, a.x, a.y, a.z, false); q.material.depthWrite = false; mats.push(q.material); }
    if (i === pts.length - 1) break;
    const b = V(...pts[i + 1]), L = a.distanceTo(b), d = b.clone().sub(a).normalize();
    const geo = new T.CylinderGeometry(r, r, L, 16, 1, true); geo.translate(0, L / 2, 0);
    const c = mk(geo, pipeMat(s, L, r, o), g, a.x, a.y, a.z, true); c.quaternion.setFromUnitVectors(V(0, 1, 0), d); mats.push(c.material);
    if (o.shellR) { const g2 = new T.CylinderGeometry(r * o.shellR, r * o.shellR, L, 16, 1, true); g2.translate(0, L / 2, 0); const q = mk(g2, pipeMat(s, L, r, Object.assign({}, o, { shell: 1 })), g, a.x, a.y, a.z, false); q.quaternion.setFromUnitVectors(V(0, 1, 0), d); q.renderOrder = 3; mats.push(q.material); }
    s += L;
  }
  const P = { g, total: s - start, start, end: s, mats, set(k, amp = 1) { g.visible = k > 0.001; mats.forEach(m => { m.uniforms.reveal.value = start + P.total * k + (k >= 1 ? 1e9 : 0); m.uniforms.amp.value = amp; }); } };
  return P;
}
function isoCam(api, tx, ty, tz, H) {                           // orthographic camera, true-isometric-ish direction; H = world units visible vertically
  const hh = H / 2, hw = hh * api.W / api.H; cam.left = -hw; cam.right = hw; cam.top = hh; cam.bottom = -hh; cam.updateProjectionMatrix();
  cam.position.set(tx + 26, ty + 24.5, tz + 26); cam.lookAt(tx, ty, tz); cam.updateMatrixWorld();
}
function camMove(api, a, b, u) { const e = api.ease.inOut(u); isoCam(api, api.lerp(a[0], b[0], e), api.lerp(a[1], b[1], e), api.lerp(a[2], b[2], e), api.lerp(a[3], b[3], e)); }
const px = (api, v) => { const p = v.clone().project(cam); return [(p.x * 0.5 + 0.5) * api.W, (1 - (p.y * 0.5 + 0.5)) * api.H]; };
function box3px(api, obj) { const b = new T.Box3().setFromObject(obj), xs = [], ys = []; [b.min.x, b.max.x].forEach(x => [b.min.y, b.max.y].forEach(y => [b.min.z, b.max.z].forEach(z => { const p = px(api, V(x, y, z)); xs.push(p[0]); ys.push(p[1]); }))); return [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)]; }

// ---- 2D overlays (labels): white card, soft shadow, coloured dot; all text 40 px or bigger on the 1080 x 1920 frame
function card(api, txt, x, y, u, o = {}) {                      // card centred at x, y
  if (!txt || u <= 0) return; const g = api.ctx, fs = o.fs || 42, col = o.col || C.coral;
  g.save(); g.font = '800 ' + fs + 'px ' + api.font; const w = g.measureText(txt).width + (o.dot === false ? 52 : 92), h = fs + 40;
  const s = 0.82 + 0.18 * api.ease.outBack(api.clamp(u)); x = api.clamp(x, 30 + w / 2, api.W - 30 - w / 2); g.globalAlpha = api.clamp(u * 3); g.translate(x, y); g.scale(s, s);
  g.shadowColor = 'rgba(40,70,110,0.22)'; g.shadowBlur = 24; g.shadowOffsetY = 9; g.fillStyle = '#f6fafe'; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, h / 2); g.fill(); g.shadowColor = 'transparent';
  if (o.dot !== false) { g.fillStyle = col; g.beginPath(); g.arc(-w / 2 + 40, 0, 15, 0, Math.PI * 2); g.fill(); }
  g.fillStyle = C.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, o.dot === false ? 0 : 18, 3); g.restore();
}
function tag(api, txt, p3, dx, dy, u, o = {}) {                 // dot on the 3D point, leader line, card at an offset in pixels
  if (!txt || u <= 0) return; const [x, y] = px(api, p3), g = api.ctx, e = api.ease.out(api.clamp(u)), bx = x + dx, by = y + dy;
  g.save(); g.globalAlpha = api.clamp(u * 3); g.strokeStyle = o.col || C.coral; g.lineWidth = 6; g.lineCap = 'round'; g.beginPath(); g.moveTo(x, y); g.lineTo(x + dx * e, y + dy * e); g.stroke();
  g.fillStyle = '#f6fafe'; g.beginPath(); g.arc(x, y, 15, 0, Math.PI * 2); g.fill(); g.fillStyle = o.col || C.coral; g.beginPath(); g.arc(x, y, 9, 0, Math.PI * 2); g.fill(); g.restore();
  if (u > 0.3) card(api, txt, bx, by, (u - 0.3) / 0.7, o);
}
function dim(api, a3, b3, txt, u, o = {}) {                     // dimension arrow with arrowheads at both ends and a card in the middle
  if (u <= 0) return; const A = px(api, a3), B = px(api, b3), g = api.ctx, e = api.ease.out(api.clamp(u)), col = o.col || C.teal;
  const mx = (A[0] + B[0]) / 2, my = (A[1] + B[1]) / 2, ex = mx + (B[0] - mx) * e, ey = my + (B[1] - my) * e, sx = mx + (A[0] - mx) * e, sy = my + (A[1] - my) * e;
  g.save(); g.strokeStyle = col; g.fillStyle = col; g.lineWidth = 7; g.lineCap = 'round'; g.beginPath(); g.moveTo(sx, sy); g.lineTo(ex, ey); g.stroke();
  const head = (x, y, ang) => { g.beginPath(); g.moveTo(x, y); g.lineTo(x - 30 * Math.cos(ang - 0.45), y - 30 * Math.sin(ang - 0.45)); g.lineTo(x - 30 * Math.cos(ang + 0.45), y - 30 * Math.sin(ang + 0.45)); g.closePath(); g.fill(); };
  const ang = Math.atan2(B[1] - A[1], B[0] - A[0]); head(ex, ey, ang); head(sx, sy, ang + Math.PI); g.restore();
  if (txt && u > 0.4) card(api, txt, mx + (o.dx || 0), my + (o.dy || 0), (u - 0.4) / 0.6, { col, dot: o.dot });
}
function bigArrow(api, x, y, u, len = 150) {                    // chunky down arrow (tip at x, y)
  const g = api.ctx; g.save(); g.globalAlpha = api.clamp(u * 2); g.fillStyle = C.coral; g.strokeStyle = '#f6fafe'; g.lineWidth = 10; g.lineJoin = 'round'; g.beginPath();
  g.moveTo(x, y); g.lineTo(x - 70, y - 70); g.lineTo(x - 26, y - 70); g.lineTo(x - 26, y - len); g.lineTo(x + 26, y - len); g.lineTo(x + 26, y - 70); g.lineTo(x + 70, y - 70); g.closePath(); g.stroke(); g.fill(); g.restore();
}
function chart(api, title, bars, x, y, u) {                    // mini bar-chart card: bars grow, title on top
  const g = api.ctx, w = 400, h = 330, s = 0.85 + 0.15 * api.ease.outBack(api.clamp(u)); g.save(); g.globalAlpha = api.clamp(u * 3); g.translate(x + w / 2, y + h / 2); g.scale(s, s); g.translate(-w / 2, -h / 2);
  g.shadowColor = 'rgba(40,70,110,0.22)'; g.shadowBlur = 24; g.shadowOffsetY = 9; g.fillStyle = '#f6fafe'; g.beginPath(); g.roundRect(0, 0, w, h, 36); g.fill(); g.shadowColor = 'transparent';
  g.font = '800 44px ' + api.font; g.fillStyle = C.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(title, w / 2, 56);
  bars.forEach((v, i) => { const bh = 190 * v * api.ease.out(api.clamp(u * 1.4 - i * 0.12)); g.fillStyle = [C.sky, C.mint, C.lilac][i % 3]; g.beginPath(); g.roundRect(48 + i * 108, 290 - bh, 84, bh, 14); g.fill(); });
  g.fillStyle = C.steel; g.fillRect(36, 292, w - 72, 6); g.restore();
}
function numPop(api, txt, x, y, u, col = C.coral) {             // big number that pops in (counter)
  if (u <= 0) return; txt = String(txt).replace(/ /g, '\u2002'); const g = api.ctx, s = 0.6 + 0.4 * api.ease.outBack(api.clamp(u)); g.save(); g.globalAlpha = api.clamp(u * 4); g.translate(x, y); g.scale(s, s);
  g.font = '900 104px ' + api.font; const tw = g.measureText(txt).width; if (tw > 940) g.scale(940 / tw, 940 / tw); g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; g.letterSpacing = '2px'; g.wordSpacing = '16px'; g.lineWidth = 12; g.strokeStyle = '#f6fafe'; g.strokeText(txt, 0, 0); g.fillStyle = col; g.fillText(txt, 0, 0); g.restore();
}

// ============================================================ WORLD: town with a water tower (replace for a new topic)
const W0 = {};                                                  // named parts
const TX = -2.4, TZ = -2.4, TANKY = 4.3, HOUSEX = [0.1, 1.7, 3.3], HZ = 0;   // tower centre, tank bottom, house positions (x), houses z
const wp = (x, y, z) => V(x, y, z);

function makeFloor(root, api) {
  const cv = document.createElement('canvas'); cv.width = 16; cv.height = 256; const q = cv.getContext('2d'); const gr = q.createLinearGradient(0, 0, 0, 256); gr.addColorStop(0, C.bgTop); gr.addColorStop(1, C.bgBot); q.fillStyle = gr; q.fillRect(0, 0, 16, 256);
  const tex = new T.CanvasTexture(cv); tex.colorSpace = T.SRGBColorSpace; scene.background = tex;
  W0.floor = new T.Group(); root.add(W0.floor);
  mk(new T.BoxGeometry(8, 0.5, 8), std(C.floor, { roughness: 0.95 }), W0.floor, 0, -0.25, 0, false);
  const grid = new T.GridHelper(8, 8, C.grid, C.grid); grid.position.y = 0.003; grid.material.transparent = true; grid.material.opacity = 0.8; W0.floor.add(grid);
  const edge = mk(new T.BoxGeometry(8.0, 0.12, 8.0), std(C.floorSide), W0.floor, 0, -0.56, 0, false);
  const lawn = mk(new T.BoxGeometry(3.4, 0.05, 3.4), std(C.leaf, { roughness: 1 }), W0.floor, TX, 0.02, TZ, false);        // lawn under the tower
}
function makeTower(root) {
  const g = W0.tower = new T.Group(); g.position.set(TX, 0, TZ); root.add(g);
  W0.plinth = new T.Group(); g.add(W0.plinth); boxAt(W0.plinth, 3.0, 0.3, 3.0, C.steel, 0, 0, 0);
  W0.legs = new T.Group(); g.add(W0.legs);
  [[-0.85, -0.85], [0.85, -0.85], [-0.85, 0.85], [0.85, 0.85]].forEach(([x, z]) => boxAt(W0.legs, 0.24, TANKY - 0.3, 0.24, C.lilac, x, 0.3, z));
  [1.7, 3.0].forEach(y => { boxAt(W0.legs, 1.94, 0.12, 0.12, C.lilac, 0, y, -0.85); boxAt(W0.legs, 1.94, 0.12, 0.12, C.lilac, 0, y, 0.85); boxAt(W0.legs, 0.12, 0.12, 1.94, C.lilac, -0.85, y, 0); boxAt(W0.legs, 0.12, 0.12, 1.94, C.lilac, 0.85, y, 0); });
  W0.tank = new T.Group(); g.add(W0.tank);                                         // tank group: base at TANKY (moves up when the layers lift apart)
  const shell = mk(new T.CylinderGeometry(1.4, 1.4, 1.8, 48, 1, true), std('#d3f6ec', { transparent: true, opacity: 0.42, side: T.DoubleSide, depthWrite: false, emissive: '#bff0e2', emissiveIntensity: 0.25 }), W0.tank, 0, TANKY + 0.9, 0, false); shell.renderOrder = 4;
  W0.bottom = mk(new T.CylinderGeometry(1.4, 1.4, 0.16, 48), std(C.mint), W0.tank, 0, TANKY + 0.08, 0);
  W0.water = mk(new T.CylinderGeometry(1.32, 1.32, 1.6, 48), std(C.water, { transparent: true, opacity: 0.9, roughness: 0.25, emissive: '#35a9ee', emissiveIntensity: 0.45 }), W0.tank, 0, TANKY + 0.9, 0, false); W0.water.renderOrder = 3;
  W0.roof = new T.Group(); W0.tank.add(W0.roof); mk(new T.ConeGeometry(1.62, 0.95, 48), std(C.peach), W0.roof, 0, TANKY + 1.8 + 0.475, 0); mk(new T.SphereGeometry(0.16, 16, 12), std(C.coral), W0.roof, 0, TANKY + 2.8, 0);
  const rim = mk(new T.TorusGeometry(1.4, 0.05, 8, 48), std(C.white), W0.tank, 0, TANKY + 1.8, 0, false); rim.rotation.x = Math.PI / 2;
}
function makeHouse(root, x, z, col, roofCol) {
  const g = new T.Group(); g.position.set(x, 0, z); root.add(g);
  boxAt(g, 1.2, 0.95, 1.2, col, 0, 0, 0);
  const roof = mk(new T.ConeGeometry(1.0, 0.7, 4), std(roofCol), g, 0, 0.95 + 0.35, 0); roof.rotation.y = Math.PI / 4;
  boxAt(g, 0.3, 0.5, 0.05, C.white, -0.3, 0.0, 0.6); boxAt(g, 0.28, 0.28, 0.05, C.sky, 0.28, 0.45, 0.6); boxAt(g, 0.22, 0.4, 0.22, C.white, -0.35, 1.2, -0.2);
  return g;
}
function makeWorld(api) {
  const root = new T.Group(); scene.add(root); W0.root = root; makeFloor(root, api); makeTower(root);
  W0.houses = [makeHouse(root, HOUSEX[0], HZ, C.butter, C.coral), makeHouse(root, HOUSEX[1], HZ, C.rose, C.lilac), makeHouse(root, HOUSEX[2], HZ, C.sky, C.peach)];
  W0.pump = new T.Group(); W0.pump.position.set(-3.3, 0, 1.2); root.add(W0.pump);                  // pump house with a spinning wheel on its front (+z) face
  boxAt(W0.pump, 1.0, 0.8, 1.0, C.lilac, 0, 0, 0); boxAt(W0.pump, 1.1, 0.12, 1.1, C.peach, 0, 0.8, 0);
  mk(new T.CylinderGeometry(0.3, 0.3, 0.06, 32), std(C.white), W0.pump, 0, 0.42, 0.52, false).rotation.x = Math.PI / 2;
  W0.wheel = new T.Group(); W0.wheel.position.set(0, 0.42, 0.57); W0.pump.add(W0.wheel); for (let k = 0; k < 6; k++) { const b = boxAt(W0.wheel, 0.07, 0.24, 0.05, C.teal, 0, 0, 0); b.position.set(0, 0, 0); b.geometry.translate(0, 0.12, 0); b.rotation.z = k / 6 * Math.PI * 2; b.position.y = 0; }
  const trunkPts = [[TX, TANKY, TZ], [TX, 0.18, TZ], [TX, 0.18, 1.5], [3.9, 0.18, 1.5]];           // down pipe from the tank, then along the street
  W0.trunk = pipe(root, trunkPts, 0.13, { shellR: 2.1 });
  const sJ = i => { const x = HOUSEX[i]; return (TANKY - 0.18) + (1.5 + 2.4) + (x + 2.4); };           // distance along the trunk where branch i leaves it
  W0.branches = HOUSEX.map((x, i) => pipe(root, [[x, 0.18, 1.5], [x, 0.18, 0.95], [x, 0.7, 0.95], [x, 0.7, 0.62]], 0.09, { s0: sJ(i), shellR: 2.2 }));
  W0.riser = pipe(root, [[-3.3, 0.35, 0.7], [-3.3, 0.35, -0.7], [-3.3, 4.9, -0.7], [-3.3, 4.9, -1.4]], 0.11, { shellR: 2.1, speed: 2.2 });
  W0.taps = HOUSEX.map((x, i) => {                                                                  // faucet head + falling stream (a short pipe going down)
    const g = new T.Group(); root.add(g); mk(new T.CylinderGeometry(0.07, 0.07, 0.34, 12), std(C.steel), g, x + 0.15, 0.7, 0.95, false).rotation.z = Math.PI / 2; mk(new T.CylinderGeometry(0.07, 0.07, 0.14, 12), std(C.steel), g, x + 0.32, 0.62, 0.95, false);
    const st = pipe(root, [[x + 0.32, 0.56, 0.95], [x + 0.32, 0.03, 0.95]], 0.045, { base: C.water, speed: 2.8, freq: 1.4 }); const ring = mk(new T.TorusGeometry(0.2, 0.025, 8, 28), std(C.water, { transparent: true, opacity: 0.7 }), root, x + 0.32, 0.04, 0.95, false); ring.rotation.x = Math.PI / 2;
    return { g, st, ring };
  });
  W0.bands = [0, 1, 2].map(i => { const h = (TANKY - 0.3) / 3, g = new T.Group(); g.position.set(TX + 1.6, 0.3 + i * h, TZ); g.userData.y0 = 0.3 + i * h; root.add(g); const col = [C.rose, C.butter, C.mint][i]; mk(new T.BoxGeometry(0.62, h - 0.06, 0.62), std(col, { transparent: true, opacity: 0.95 }), g, 0, h / 2, 0); return g; });
  const gauge = W0.gauge = new T.Group(); gauge.position.set(-1.0, 0, 1.5); root.add(gauge); boxAt(gauge, 0.12, 0.5, 0.12, C.steel, 0, 0, 0);
  const face = mk(new T.CylinderGeometry(0.34, 0.34, 0.1, 32), std(C.white), gauge, 0, 0.78, 0); face.rotation.x = Math.PI / 2; face.rotation.z = 0; W0.needle = new T.Group(); W0.needle.position.set(0, 0.78, 0.07); gauge.add(W0.needle); boxAt(W0.needle, 0.04, 0.26, 0.03, C.coral, 0, 0, 0);
}
const PARTS = () => [W0.floor, W0.plinth, W0.legs, W0.tank, ...W0.houses, W0.pump, ...W0.bands, W0.gauge];

// ============================================================ SHOTS (edit these for a new topic)
// S = what is grown / flowing this frame; every shot starts from a copy of DEFAULT and overrides what it needs
const DEFAULT = { floor: 1, plinth: 1, legs: 1, tank: 1, houses: [1, 1, 1], pump: 1, trunk: 1, branches: [1, 1, 1], riser: 1, flow: 0.8, taps: [0, 0, 0], water: 0.9, riserSpeed: 2.2, lift: 0, bands: [0, 0, 0], gauge: 0, wheel: 0, needle: 0, ring: 0 };
function applyState(S, api) {
  const t = api.t;
  grow(W0.floor, S.floor); grow(W0.plinth, S.plinth); grow(W0.legs, S.legs); grow(W0.tank, S.tank, TANKY, S.lift);
  W0.houses.forEach((h, i) => grow(h, S.houses[i])); grow(W0.pump, S.pump); W0.bands.forEach((b, i) => grow(b, S.bands[i], 0, b.userData.y0)); grow(W0.gauge, S.gauge);
  const lvl = Math.max(0.02, S.water); W0.water.scale.y = lvl; W0.water.position.y = TANKY + 0.08 + 0.8 * lvl;
  PIPES.forEach(m => { m.uniforms.t.value = t; });
  W0.trunk.set(S.trunk, S.flow); W0.riser.set(S.riser, S.flow); W0.riser.mats.forEach(m => { m.uniforms.speed.value = S.riserSpeed; }); W0.branches.forEach((b, i) => b.set(S.branches[i], S.flow));
  W0.taps.forEach((p, i) => { const k = S.taps[i]; p.g.visible = S.branches[i] > 0.9; p.st.set(k, k > 0 ? 1 : 0); p.ring.visible = k > 0.2; const rr = 0.6 + 0.5 * ((t * 1.5 + i * 0.3) % 1); p.ring.scale.set(rr, rr, rr); p.ring.material.opacity = k > 0.2 ? 0.7 * (1 - ((t * 1.5 + i * 0.3) % 1)) : 0; });
  W0.wheel.rotation.z = -S.wheel; W0.needle.rotation.z = -S.needle * 1.2 + 0.6;
}
const ST = (o) => Object.assign({}, DEFAULT, o);
const wt = (api, key, fb) => api.wordTime((api.sc.sync && api.sc.sync[key]) || key) ?? fb;                  // second (in the scene) of a spoken word; the scene's "sync" JSON maps a key to that language's word
const prog = (api, key, fb, d = 0.6) => api.clamp((api.tCanh - wt(api, key, fb) + 0.1) / d);   // 0 -> 1 starting on a spoken word
const SHOTS = {
  // 1. hook: the town grows up block by block, pipes fill, taps open. labels: [title line 1, title line 2]
  town_rise(tc, api) {
    const L = api.sc.labels || [], k = (a, d = 0.55) => api.clamp((tc - a) / d);
    const S = ST({ floor: k(0, 0.5), plinth: k(0.35), legs: k(0.5, 0.7), tank: k(0.85, 0.6), houses: [k(1.1), k(1.3), k(1.5)], pump: k(1.7), trunk: k(2.0, 1.2), branches: [k(2.7, 0.5), k(2.85, 0.5), k(3.0, 0.5)], riser: k(2.2, 0.9), flow: k(2.6, 0.5), taps: [k(3.4, 0.4), k(3.55, 0.4), k(3.7, 0.4)], water: 0.15 + 0.75 * k(1.4, 1.2), wheel: tc * 4, needle: 0 });
    camMove(api, [0.2, 3.0, 0.0, 21.0], [0.2, 3.1, 0.0, 19.5], tc / api.dur); applyState(S, api);
    const u = api.clamp(tc / 0.5), out = api.clamp((tc - 3.8) / 0.4);
    if (out < 1) { numPop(api, L[0] || 'WATER TOWER', api.W / 2, 240 - 70 * out, u * (1 - out), C.teal); numPop(api, L[1] || 'TAP PRESSURE?', api.W / 2, 370 - 70 * out, api.clamp((tc - 0.25) / 0.5) * (1 - out), C.coral); }
    HB = [box3px(api, W0.tower)];
  },
  // 2. the tank lifts up on its legs to show how high it sits. labels: [tank, legs, height]
  tank_up(tc, api) {
    const L = api.sc.labels || [], lift = api.ease.inOut(prog(api, 'high', 0.8, 1.0)) * 1.0, kt = prog(api, 'tank', 2.4, 0.5), kl = prog(api, 'legs', 4.2, 0.5);
    const S = ST({ lift, flow: 0.5, riser: 0, water: 0.9, wheel: tc * 3 }); camMove(api, [TX + 0.3, 3.3, TZ + 0.2, 13.5], [TX + 0.5, 3.6, TZ + 0.3, 11.6], tc / api.dur); applyState(S, api);
    const foot = wp(TX - 1.5, 0.3, TZ + 1.5), head = wp(TX - 1.5, TANKY + lift, TZ + 1.5);
    dim(api, foot, head, L[2] || 'HEIGHT', api.ease.out(prog(api, 'high', 0.9, 0.8)), { dx: 0, dy: 0, dot: false });
    tag(api, L[0] || 'TANK', wp(TX + 0.6, TANKY + lift + 1.0, TZ + 0.9), 250, -190, kt, { col: C.teal });
    tag(api, L[1] || 'TALL LEGS', wp(TX + 0.85, 2.2, TZ + 0.85), 250, 150, kl, { col: C.coral });
    HB = [box3px(api, W0.tower)];
  },
  // 3. three stacked bands = three bars; the gauge needle climbs. labels: [rule, 1 bar, 2 bar, 3 bar]
  pressure_stack(tc, api) {
    const L = api.sc.labels || [], b = [prog(api, 'ten', 1.0, 0.5), prog(api, 'one', 2.6, 0.5), prog(api, 'pressure', 4.2, 0.5)];
    const S = ST({ bands: b, gauge: prog(api, 'one', 2.6, 0.5), needle: prog(api, 'one', 2.6, 1.4) * 0.95, flow: 1.0, water: 0.9, riser: 0 }); camMove(api, [TX + 0.3, 3.3, TZ + 1.0, 13.6], [TX + 0.5, 3.1, TZ + 1.2, 12.2], tc / api.dur); applyState(S, api);
    const hband = (TANKY - 0.3) / 3;
    [1, 2, 3].forEach((n, i) => tag(api, L[n] || n + ' BAR', wp(TX + 1.6, 0.3 + (i + 0.5) * hband, TZ + 0.31), 215, 0, b[i] > 0.4 ? (b[i] - 0.4) / 0.6 : 0, { col: i === 0 ? C.coral : C.teal }));
    dim(api, wp(TX - 1.5, 0.3, TZ + 1.5), wp(TX - 1.5, TANKY, TZ + 1.5), '30 m', api.ease.out(prog(api, 'ten', 1.0, 0.8)), { dx: 0, dy: 0, dot: false });
    numPop(api, L[0] || '10 m = 1 BAR', api.W / 2, 250, prog(api, 'ten', 1.0, 0.5), C.coral);
    HB = [box3px(api, W0.tower)];
  },
  // 4. pressure runs through the street pipes to every house; houses pop one by one. labels: [pipes, every house]
  pipes_to_houses(tc, api) {
    const L = api.sc.labels || [], kp = prog(api, 'pipes', 1.8, 0.6), kh = prog(api, 'house', 3.8, 0.6);
    const S = ST({ flow: 1.0, water: 0.85 }), hw = wt(api, 'house', 3.8), pulse = [0, 1, 2].map(i => api.ease.pulse(api.clamp((tc - hw - i * 0.25) / 0.7)));
    camMove(api, [-0.6, 1.2, 0.6, 15.5], [1.2, 0.8, 0.9, 12.5], tc / api.dur); applyState(S, api);
    W0.houses.forEach((h, i) => { h.scale.y = 1 + 0.12 * pulse[i]; h.position.y = 0.12 * pulse[i]; });
    tag(api, L[0] || 'PIPES', wp(0.0, 0.18, 1.5), -230, 150, kp, { col: C.teal });
    tag(api, L[1] || 'EVERY HOUSE', wp(HOUSEX[1], 2.0, HZ), -60, -230, kh, { col: C.coral });
    HB = [box3px(api, W0.houses[1])];
  },
  // 5. a pump lifts water up the riser, the water level in the tank climbs. labels: [pump, refill, low use]
  pump_refill(tc, api) {
    const L = api.sc.labels || [], kp = prog(api, 'pumps', 1.8, 0.5), kr = prog(api, 'refill', 5.0, 0.5), lv = 0.35 + 0.55 * api.ease.inOut(api.clamp((tc - 1.8) / (api.dur - 2.6)));
    const S = ST({ wheel: tc * 7, water: lv, flow: 1.0, riser: 1, riserSpeed: 2.6, taps: [0, 0, 0] }); camMove(api, [-2.2, 2.7, -0.6, 17.0], [-2.7, 3.0, -0.9, 15.0], tc / api.dur); applyState(S, api);
    tag(api, L[0] || 'PUMP', wp(-3.3, 0.9, 1.2), 200, 120, kp, { col: C.coral });
    tag(api, L[1] || 'REFILL', wp(TX, TANKY + 0.2 + 0.8 * lv, TZ), 250, -230, kr, { col: C.teal });
    const ku = prog(api, 'less', 0.8, 0.5); if (ku > 0) chart(api, L[2] || 'LOW USE', [0.55, 0.22, 0.3], 60, 330, ku);
    HB = [box3px(api, W0.tower), box3px(api, W0.pump)];
  },
  // 6. a tap opens: gravity pushes the water out; the camera then pulls back to the whole town. labels: [gravity, tap]
  tap_open(tc, api) {
    const L = api.sc.labels || [], ko = prog(api, 'tap', 1.0, 0.5), kg = prog(api, 'gravity', 2.2, 0.5), back = api.clamp((tc - (api.dur - 2.6)) / 2.0);
    const S = ST({ taps: [back, ko, back], flow: 1.0, water: 0.85, wheel: 0 }); camMove(api, [HOUSEX[1] + 0.2, 0.8, 1.0, 7.6], [0.4, 2.2, 0.3, 20.0], api.ease.inOut(back)); applyState(S, api);
    tag(api, L[1] || 'TAP', wp(HOUSEX[1] + 0.2, 0.7, 0.95), -250, -200, ko * (1 - back), { col: C.teal });
    const gq = api.clamp(kg * (1 - back)); if (gq > 0) { const [x, y] = px(api, wp(HOUSEX[1] + 0.32, 0.3, 0.95)); bigArrow(api, x + 170, y - 200 + Math.sin(tc * 5) * 8, gq); card(api, L[0] || 'GRAVITY', x + 170, y - 380, gq, { col: C.coral }); }
    HB = [back < 0.5 ? box3px(api, W0.taps[1].g) : box3px(api, W0.tower)];
  },
};
let HB = [];
const ORDER = ['town_rise', 'tank_up', 'pressure_stack', 'pipes_to_houses', 'pump_refill', 'tap_open'];

// ============================================================ lifecycle
export async function khoiTao(api) {
  T = api.THREE; const r = api.renderer; r.shadowMap.enabled = true; r.shadowMap.type = T.PCFSoftShadowMap; r.setClearColor(0xf1f6fc, 1);
  scene = new T.Scene(); cam = new T.OrthographicCamera(-6, 6, 10, -10, 0.1, 140);
  scene.add(new T.HemisphereLight(0xffffff, 0xdce6f6, 1.7));
  sun = new T.DirectionalLight(0xfff4e6, 1.5); sun.position.set(4, 14, 9); sun.target.position.set(0, 0, 0); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, { left: -9, right: 9, top: 9, bottom: -9, near: 1, far: 40 }); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.02; scene.add(sun, sun.target);
  makeWorld(api);
}
export function ve(t, api) {
  const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  HB = []; W0.houses.forEach(h => { h.scale.set(1, 1, 1); h.position.y = 0; });
  f(api.tCanh, api); api.renderer.render(scene, cam);
}
export function hop(t, api) { return HB; }
