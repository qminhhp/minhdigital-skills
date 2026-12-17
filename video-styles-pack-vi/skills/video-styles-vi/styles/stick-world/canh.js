// stick-world: flat ink stick figures walking in a bright, colour-filled 3D world with ink outlines.
// Sample topic: "Why is the sky blue?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep everything in the "SHARED HELPERS" part as it is (materials, outline, sky, Stick figure, camera helper).
//   - Each scene of kich-ban.json names a "shot"; SHOTS below draws it. For a new topic, copy the closest shot,
//     rename it, change positions / props / timings. Text shown in the picture comes from the scene's "labels".
//   - The picture must be a function of t only: no Math.random, Date, timers. Use api.rand(seed) for variety.
//   - Build meshes ONCE in khoiTao(); in ve() only move / show / hide them.

export const options = { subtitleStyle: 'pop', transition: 'dip', transitionColor: '#d9eefc' };

// ============================================================ SHARED HELPERS (keep)
let T, scene, cam, grad, inkMat, skyMat, hemi, sun, root;
const INK = 0x17161c;
const P = {                                                    // palette (STYLE.md "Look")
  skyTop: '#4fa8f0', skyBot: '#bfe6ff', grass: '#7ccf5a', grassDark: '#5fb14a', hill: '#9ad66b', trunk: '#a8693b',
  leaf: '#4fbf5a', leaf2: '#8fd65a', cloud: '#dfe8f2', sun: '#ffd23f', prism: '#bfe9ff', red: '#ff4b3e', orange: '#ff9f1c',
  yellow: '#ffe14d', green: '#4cd964', blue: '#2f7bff', violet: '#8b5cf6', paper: '#fffbef',
  sunsetTop: '#ff8a5b', sunsetBot: '#ffd59a',
};
const RAIN = [P.red, P.orange, P.yellow, P.green, P.blue, P.violet];

function toon(color) { return new T.MeshToonMaterial({ color, gradientMap: grad }); }
function flat(color, extra = {}) { return new T.MeshBasicMaterial(Object.assign({ color, side: T.DoubleSide }, extra)); }
function outline(mesh, s = 1.05) {                             // ink outline: back faces of a slightly bigger copy, drawn black (s: number or [x,y,z])
  const o = new T.Mesh(mesh.geometry, inkMat); if (Array.isArray(s)) o.scale.set(s[0], s[1], s[2]); else o.scale.setScalar(s); o.renderOrder = -1; mesh.add(o); return mesh;
}
function inked(geo, color, s) { return outline(new T.Mesh(geo, toon(color)), s); }
const V = (x, y, z) => new T.Vector3(x, y, z);

// camera: position + look-at, both lerped with an ease (slow, smooth moves only)
function camMove(api, p0, p1, l0, l1, u) {
  const e = api.ease.inOut(u);
  cam.position.set(api.lerp(p0[0], p1[0], e), api.lerp(p0[1], p1[1], e), api.lerp(p0[2], p1[2], e));
  cam.lookAt(api.lerp(l0[0], l1[0], e), api.lerp(l0[1], l1[1], e), api.lerp(l0[2], l1[2], e));
  cam.updateMatrixWorld();
}

// ---- the stick figure: flat ink strokes in one plane that always faces the camera (billboard around Y)
class Stick {
  constructor(opt = {}) {
    this.g = new T.Group(); this.body = new T.Group(); this.g.add(this.body);
    this.r = opt.stroke || 0.03; this.L = { torso: 0.55, up: 0.31, fore: 0.29, thigh: 0.42, shin: 0.42, head: 0.17 };
    const m = flat(INK), cyl = new T.CylinderGeometry(this.r, this.r, 1, 10), ball = new T.SphereGeometry(this.r, 12, 8);
    this.seg = {}; this.jt = [];
    for (const k of ['torso', 'neck', 'uaL', 'faL', 'uaR', 'faR', 'thL', 'shL', 'thR', 'shR']) { const c = new T.Mesh(cyl, m); this.body.add(c); this.seg[k] = c; }
    for (let i = 0; i < 12; i++) { const b = new T.Mesh(ball, m); this.body.add(b); this.jt.push(b); }
    this.head = new T.Group(); this.body.add(this.head);
    const hr = this.L.head;
    const face = new T.Mesh(new T.CircleGeometry(hr, 40), flat(opt.face || P.paper)); face.position.z = 0.004; this.head.add(face);
    const ring = new T.Mesh(new T.RingGeometry(hr, hr + this.r * 1.6, 48), m); ring.position.z = 0.006; this.head.add(ring);
    const eye = new T.CircleGeometry(0.022, 16); this.eyes = [new T.Mesh(eye, m), new T.Mesh(eye, m)];
    this.eyes.forEach(e => { e.position.z = 0.01; this.head.add(e); });
    this.smile = new T.Mesh(new T.RingGeometry(0.055, 0.055 + 0.018, 24, 1, Math.PI * 1.15, Math.PI * 0.7), m); this.smile.position.z = 0.01; this.head.add(this.smile);
    if (opt.hat) { const h = new T.Mesh(new T.CircleGeometry(hr * 1.02, 32, 0, Math.PI), flat(opt.hat)); h.position.set(0, 0.02, 0.008); this.head.add(h); }
    this.shadow = new T.Mesh(new T.CircleGeometry(0.34, 32), new T.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.16, depthWrite: false }));
    this.shadow.rotation.x = -Math.PI / 2; this.shadow.scale.set(1, 0.45, 1); this.g.add(this.shadow);
  }
  _seg(k, a, b) { const c = this.seg[k], dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy) || 1e-4; c.position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0); c.scale.set(1, l, 1); c.rotation.set(0, 0, Math.atan2(-dx, dy)); }
  // p: {x, z, dir (+1 faces screen-right, -1 left), walk (phase, rad) | null, arms: {L:[upper,bend], R:[upper,bend]}, look: [dx,dy], tilt}
  pose(p, camPos) {
    const L = this.L, d2 = (o, len, a) => [o[0] + len * Math.sin(a), o[1] - len * Math.cos(a)];
    let aL = 0.06, aR = -0.06, kL = 0.08, kR = 0.08;
    if (p.walk !== null && p.walk !== undefined) { const s = Math.sin(p.walk); aL = 0.42 * s; aR = -0.42 * s; kL = 0.1 + 0.55 * Math.max(0, Math.sin(p.walk - 1.2)); kR = 0.1 + 0.55 * Math.max(0, Math.sin(p.walk + Math.PI - 1.2)); }
    const hip = [0, 0], kneeL = d2(hip, L.thigh, aL), footL = d2(kneeL, L.shin, aL - kL), kneeR = d2(hip, L.thigh, aR), footR = d2(kneeR, L.shin, aR - kR);
    const tilt = p.tilt || 0, top = [Math.sin(tilt) * L.torso, Math.cos(tilt) * L.torso], neck = [top[0] + Math.sin(tilt) * 0.06, top[1] + Math.cos(tilt) * 0.06], sh = [top[0] * 0.9, top[1] * 0.9];
    const arm = p.arms || {}, A = arm.L || [-0.18, 0.25], B = arm.R || [0.18, 0.25];
    const elL = d2(sh, L.up, A[0]), haL = d2(elL, L.fore, A[0] + A[1]), elR = d2(sh, L.up, B[0]), haR = d2(elR, L.fore, B[0] + B[1]);
    const lift = -Math.min(footL[1], footR[1]);                // lowest foot touches the ground
    this._seg('torso', hip, top); this._seg('neck', top, neck);
    this._seg('uaL', sh, elL); this._seg('faL', elL, haL); this._seg('uaR', sh, elR); this._seg('faR', elR, haR);
    this._seg('thL', hip, kneeL); this._seg('shL', kneeL, footL); this._seg('thR', hip, kneeR); this._seg('shR', kneeR, footR);
    [hip, sh, elL, haL, elR, haR, kneeL, footL, kneeR, footR, neck, neck].forEach((q, i) => this.jt[i].position.set(q[0], q[1], 0));
    const lk = p.look || [0.35, 0];
    this.head.position.set(neck[0] + Math.sin(tilt) * L.head, neck[1] + L.head * 0.98, 0.002);
    this.eyes[0].position.set(lk[0] * 0.09 - 0.045, 0.03 + lk[1] * 0.07, 0.01); this.eyes[1].position.set(lk[0] * 0.09 + 0.045, 0.03 + lk[1] * 0.07, 0.01);
    this.smile.position.set(lk[0] * 0.07, -0.035 + lk[1] * 0.05, 0.01);
    this.body.position.y = lift; this.body.scale.x = p.dir === -1 ? -1 : 1;
    this.g.position.set(p.x, 0, p.z || 0);
    this.g.rotation.y = Math.atan2(camPos.x - p.x, camPos.z - (p.z || 0));    // flat drawing always faces the camera
  }
}
// walking: phase grows with distance (feet do not slide)
const walkPhase = (dist) => dist / 0.62 * Math.PI;

// sky dome with a vertical gradient (colours set per shot)
function makeSky() {
  skyMat = new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, uniforms: { top: { value: new T.Color(P.skyTop) }, bot: { value: new T.Color(P.skyBot) } },
    vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 top; uniform vec3 bot; varying vec3 vP; void main(){ float h = clamp(vP.y * 2.2 + 0.05, 0.0, 1.0); gl_FragColor = vec4(mix(bot, top, h), 1.0);\n#include <colorspace_fragment>\n}',
  });
  const s = new T.Mesh(new T.SphereGeometry(70, 32, 16), skyMat); s.renderOrder = -10; return s;
}
function setSky(api, top, bot) { skyMat.uniforms.top.value.set(top); skyMat.uniforms.bot.value.set(bot); }
function mixHex(a, b, u) { return '#' + new T.Color(a).lerp(new T.Color(b), u).getHexString(); }

// label in the picture: white card, thick ink outline, bold text (projected from a 3D point)
function label(api, txt, p3, opt = {}) {
  if (!txt) return;
  const v = p3.clone().project(cam), x = (v.x * 0.5 + 0.5) * api.W, y = (1 - (v.y * 0.5 + 0.5)) * api.H, g = api.ctx;
  const fs = opt.size || 54; g.font = '800 ' + fs + 'px ' + api.font; const w = g.measureText(txt).width + 44, h = fs + 34;
  const a = opt.alpha === undefined ? 1 : opt.alpha, s = 0.85 + 0.15 * api.ease.outBack(opt.pop === undefined ? 1 : opt.pop);
  const xc = Math.max(w / 2 + 30, Math.min(api.W - w / 2 - 30, x));   // keep the whole card inside the frame (a card near the edge slides in, never cut)
  g.save(); g.globalAlpha = a; g.translate(xc, y); g.scale(s, s); g.rotate((opt.rot || -2) * Math.PI / 180);
  g.lineWidth = 7; g.strokeStyle = '#17161c'; g.fillStyle = opt.bg || '#fffbef';
  g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 18); g.fill(); g.stroke();
  g.fillStyle = opt.color || '#17161c'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 0, 3); g.restore();
}

// ============================================================ WORLD (built once)
const W0 = {};
export function khoiTao(api) {
  T = api.THREE;
  grad = new T.DataTexture(new Uint8Array([95, 175, 255]), 3, 1, T.RedFormat); grad.minFilter = grad.magFilter = T.NearestFilter; grad.needsUpdate = true;
  inkMat = new T.MeshBasicMaterial({ color: INK, side: T.BackSide });
  scene = new T.Scene(); root = new T.Group(); scene.add(root);
  cam = new T.PerspectiveCamera(50, api.W / api.H, 0.05, 200);
  hemi = new T.HemisphereLight(0xffffff, 0x9ccf7a, 1.6); scene.add(hemi);
  sun = new T.DirectionalLight(0xfff4dd, 2.4); sun.position.set(6, 10, 6); scene.add(sun);
  api.renderer.localClippingEnabled = true;
  scene.add(makeSky());
  // ground + hills + trees + clouds + flowers
  const ground = new T.Mesh(new T.CircleGeometry(60, 64), toon(P.grass)); ground.rotation.x = -Math.PI / 2; root.add(ground);
  const R = api.rng('hills');
  for (let i = 0; i < 7; i++) {
    const h = inked(new T.SphereGeometry(1, 32, 16), i % 2 ? P.hill : P.grassDark, 1.012);
    h.position.set(-22 + i * 7.5 + R() * 3, -0.2, -16 - R() * 8); h.scale.set(5 + R() * 3, 2.2 + R() * 1.8, 4); root.add(h);
  }
  const RT = api.rng('trees');
  W0.trees = [];
  for (let i = 0; i < 9; i++) {
    const tr = new T.Group(), side = i % 2 ? 1 : -1;
    const trunk = inked(new T.CylinderGeometry(0.09, 0.13, 1.1, 10), P.trunk, 1.12); trunk.position.y = 0.55; tr.add(trunk);
    const crown = inked(new T.IcosahedronGeometry(0.62, 1), RT() < 0.5 ? P.leaf : P.leaf2, 1.06); crown.position.y = 1.45; crown.scale.set(1, 1.1, 1); tr.add(crown);
    tr.position.set(side * (2.6 + RT() * 5), 0, -3.5 - RT() * 9); const s = 0.9 + RT() * 0.7; tr.scale.setScalar(s); root.add(tr); W0.trees.push(tr);
  }
  W0.clouds = [];
  const RC = api.rng('clouds');
  for (let i = 0; i < 5; i++) {
    const c = new T.Group();
    for (let k = 0; k < 4; k++) { const b = inked(new T.SphereGeometry(0.6 + RC() * 0.4, 20, 12), P.cloud, 1.05); b.position.set(k * 0.75 - 1.1, RC() * 0.35, RC() * 0.3); b.scale.y = 0.75; c.add(b); }
    c.position.set(-12 + i * 6 + RC() * 2, 6 + RC() * 3, -22 - RC() * 6); c.userData.v = 0.15 + RC() * 0.15; c.userData.x0 = c.position.x; root.add(c); W0.clouds.push(c);
  }
  const RF = api.rng('flowers'); const fg = new T.SphereGeometry(0.06, 10, 8);
  for (let i = 0; i < 40; i++) { const f = new T.Mesh(fg, flat(RAIN[i % 6])); f.position.set((RF() - 0.5) * 12, 0.05, -1 - RF() * 8); root.add(f); }
  // the sun (ink outline + rays)
  W0.sun = new T.Group();
  const disc = inked(new T.SphereGeometry(1.3, 32, 16), P.sun, 1.07); disc.material = flat(P.sun); W0.sun.add(disc);
  W0.rays = new T.Group(); for (let k = 0; k < 10; k++) { const r = inked(new T.BoxGeometry(0.18, 0.75, 0.1), P.sun, 1.18); r.material = flat(P.sun); const a = k / 10 * Math.PI * 2; r.position.set(Math.sin(a) * 2.0, Math.cos(a) * 2.0, 0); r.rotation.z = -a; W0.rays.add(r); }
  W0.sun.add(W0.rays); scene.add(W0.sun);
  // people
  W0.ana = new Stick({ face: '#ffffff' }); scene.add(W0.ana.g);
  // props: prism + beams
  const pr = new T.CylinderGeometry(0.32, 0.32, 0.5, 3); W0.prism = inked(pr, P.prism, 1.08); W0.prism.rotation.set(Math.PI / 2, 0, 0); scene.add(W0.prism);
  const beamGeo = new T.CylinderGeometry(0.07, 0.07, 1, 12); beamGeo.translate(0, 0.5, 0);
  W0.white = inked(beamGeo, '#ffffff', [1.6, 1, 1.6]); W0.white.material = flat('#fffbe6'); scene.add(W0.white);
  W0.colors = RAIN.map(c => { const b = inked(beamGeo, c, [1.6, 1, 1.6]); b.material = flat(c); scene.add(b); return b; });
  // air molecules (pairs) + light balls
  W0.mol = []; const RM = api.rng('mol'), mg = new T.SphereGeometry(0.1, 16, 10);
  for (let i = 0; i < 9; i++) { const m = new T.Group(); const col = i % 2 ? '#d7b8ff' : '#ffc6a3'; const a = inked(mg, col, 1.25), b = inked(mg, col, 1.25); a.position.x = -0.09; b.position.x = 0.09; m.add(a, b); m.userData.p = V(-0.15 + RM() * 1.5, 1.05 + RM() * 1.3, -0.4 + RM() * 0.6); m.userData.s = RM() * 9; scene.add(m); W0.mol.push(m); }
  W0.balls = []; const bg = new T.SphereGeometry(0.075, 14, 10);
  for (let i = 0; i < 18; i++) { const c = RAIN[i % 6]; const b = inked(bg, c, 1.3); b.material = flat(c); scene.add(b); W0.balls.push(b); }
  // waves: long red, short blue (tubes, scrolled and clipped)
  W0.clip = [new T.Plane(V(1, 0, 0), -0.25), new T.Plane(V(-1, 0, 0), 2.05)];
  const wave = (lam, amp, len) => { class C extends T.Curve { getPoint(u, o = new T.Vector3()) { const x = u * len; return o.set(x, amp * Math.sin(2 * Math.PI * x / lam), 0); } } return new T.TubeGeometry(new C(), 600, 0.045, 8, false); };
  W0.waveR = new T.Mesh(wave(1.1, 0.24, 4.8), flat(P.red, { clippingPlanes: W0.clip })); W0.waveR.userData.lam = 1.1; scene.add(W0.waveR);
  W0.waveB = new T.Mesh(wave(0.36, 0.18, 4.8), flat(P.blue, { clippingPlanes: W0.clip })); W0.waveB.userData.lam = 0.36; scene.add(W0.waveB);
  W0.board = new T.Group();
  const bd = inked(new T.BoxGeometry(2.05, 2.6, 0.06), '#dcd6c6', [1.025, 1.025, 1.6]); bd.position.y = 2.05; W0.board.add(bd);
  for (const x of [-0.85, 0.85]) { const post = inked(new T.CylinderGeometry(0.05, 0.05, 0.8, 8), P.trunk, [1.5, 1, 1.5]); post.position.set(x, 0.4, -0.02); W0.board.add(post); }
  W0.board.position.set(1.15, 0, -0.35); scene.add(W0.board);
  // arrows of blue light from all over the sky
  W0.arrows = []; const shaft = new T.CylinderGeometry(0.035, 0.035, 0.5, 8), headG = new T.ConeGeometry(0.1, 0.22, 12); headG.translate(0, 0.36, 0);
  for (let i = 0; i < 12; i++) { const a = new T.Group(); a.add(outline(new T.Mesh(shaft, flat(P.blue)), [1.5, 1.02, 1.5]), outline(new T.Mesh(headG, flat(P.blue)), 1.2)); scene.add(a); W0.arrows.push(a); }
}

// ============================================================ SHOTS (edit these for a new topic)
const hideProps = () => { W0.prism.visible = W0.white.visible = false; W0.colors.forEach(b => b.visible = false); W0.mol.forEach(m => m.visible = false); W0.balls.forEach(b => b.visible = false); W0.waveR.visible = W0.waveB.visible = false; W0.board.visible = false; W0.arrows.forEach(a => a.visible = false); };
function beam(m, a, b, u) {                                    // a cylinder from point a toward b, grown to fraction u
  const d = b.clone().sub(a), l = d.length() * Math.max(0.001, u); m.visible = u > 0.001;
  m.position.copy(a); m.scale.set(1, l, 1); m.quaternion.setFromUnitVectors(V(0, 1, 0), d.normalize());
}
const SHOTS = {
  // 1. hook: walk in, stop, point up at the sky (low camera: more sky, figure big)
  walk_look_up(tc, api) {
    const walkT = Math.min(tc, 3.0), x = api.lerp(-1.5, 0.1, api.ease.out(walkT / 3.0)), moving = tc < 3.0;
    const up = api.ease.inOut((tc - 3.2) / 0.8);
    W0.ana.pose({ x, z: 0, dir: 1, walk: moving ? walkPhase(x + 1.5) : null, look: [0.35 * (1 - up), up], tilt: -0.08 * up,
      arms: up > 0 ? { L: [-0.15, 0.2], R: [api.lerp(0.18, 2.1, up), api.lerp(0.25, 0.08, up)] } : null }, cam.position);
    camMove(api, [-0.5, 0.6, 4.7], [0.15, 0.7, 4.2], [-0.5, 1.05, 0], [0.15, 1.15, 0], tc / api.dur);
  },
  // 2. white sunlight splits into all colours through a prism
  sunlight_split(tc, api) {
    const pin = V(0.55, 1.45, 0), top = V(1.5, 5.0, -0.5);
    W0.prism.visible = true; W0.prism.position.copy(pin); W0.prism.rotation.z = 0.12 * Math.sin(tc * 0.6);
    beam(W0.white, top, pin, api.ease.out((tc - 0.3) / 1.0));
    W0.colors.forEach((b, i) => { const a = -0.45 - i * 0.12, end = V(pin.x + 2.4 * Math.cos(a), pin.y + 2.4 * Math.sin(a), 0.05 * i); beam(b, pin, end, api.ease.out((tc - 1.4 - i * 0.08) / 1.2)); });
    const pt = api.ease.inOut((tc - 0.6) / 0.6);
    W0.ana.pose({ x: -0.6, z: 0.2, dir: 1, walk: null, look: [0.6, 0.2], arms: { L: [-0.15, 0.2], R: [api.lerp(0.2, 1.62, pt), api.lerp(0.25, 0.05, pt)] } }, cam.position);
    camMove(api, [0.15, 0.85, 5.9], [0.25, 0.95, 5.5], [0.15, 1.6, 0], [0.25, 1.65, 0], tc / api.dur);
    const s = api.sc.labels || []; label(api, s[0], V(0.3, 3.35, 0), { pop: (tc - 0.8) / 0.4, alpha: api.clamp((tc - 0.8) / 0.2) });
    label(api, s[1], V(1.25, 1.05, 0.3), { pop: (tc - 2.6) / 0.4, alpha: api.clamp((tc - 2.6) / 0.2), bg: '#fff6c9', rot: 4 });
  },
  // 3. light hits tiny air molecules: blue bounces everywhere, the other colours fly straight past
  air_bounce(tc, api) {
    W0.sun.position.set(4.6, 13.5, -24);                        // sun out of this close shot: the molecules read clearly against the sky
    W0.mol.forEach((m) => { m.visible = true; const p = m.userData.p, s = m.userData.s; m.position.set(p.x + 0.06 * Math.sin(tc * 1.3 + s), p.y + 0.05 * Math.cos(tc * 1.1 + s), p.z); m.rotation.z = tc * 0.8 + s; });
    W0.balls.forEach((b, i) => {
      const ci = i % 6, k = Math.floor(i / 6), per = 2.4, u = ((tc + k * 0.8 + ci * 0.13) % per) / per;
      const m = W0.mol[(i * 4) % W0.mol.length].position, y0 = m.y + 0.02;
      const bouncy = ci >= 4;                                   // blue and violet hit a molecule and scatter
      const a = V(3.3, y0 + 0.25, m.z), hit = V(m.x + 0.33, y0, m.z);
      let p;
      if (!bouncy) p = V(3.0 - u * 4.2, 1.0 + 0.3 * ci + 0.18 * k, 0.6);
      else if (u < 0.45) p = a.clone().lerp(hit, u / 0.45);
      else { const ang = api.rand('b' + i) * Math.PI * 1.2 - 0.1; p = hit.clone().add(V(Math.cos(ang), Math.abs(Math.sin(ang)) + 0.2, 0.3 * Math.sin(ang * 3)).multiplyScalar((u - 0.45) * 3.0)); }
      b.visible = tc > 0.2; b.position.copy(p); b.scale.setScalar(api.clamp((p.x + 0.25) / 0.3));
    });
    W0.ana.pose({ x: -0.75, z: 0.2, dir: 1, walk: null, look: [0.5, 0.6], arms: { L: [-0.2, 0.3], R: [0.3, 1.2] } }, cam.position);
    camMove(api, [0.2, 0.75, 6.0], [0.25, 0.85, 5.6], [0.2, 1.4, 0], [0.25, 1.45, 0], tc / api.dur);
  },
  // 4. on a little board: red light has long waves, blue light has short waves
  short_long_waves(tc, api) {
    W0.board.visible = W0.waveR.visible = W0.waveB.visible = true;
    const sp = 0.6, offR = -((tc * sp) % W0.waveR.userData.lam) - 0.6, offB = -((tc * sp) % W0.waveB.userData.lam) - 0.3;
    W0.waveR.position.set(offR, 2.5, -0.25); W0.waveB.position.set(offB, 1.55, -0.25);
    const grow = api.ease.out(tc / 1.2); W0.clip[0].constant = -0.27; W0.clip[1].constant = 0.27 + 1.76 * grow;
    W0.ana.pose({ x: -0.6, z: 0.3, dir: 1, walk: null, look: [0.6, 0.35], arms: { L: [-0.2, 0.3], R: [1.85 + 0.1 * Math.sin(tc * 2), 0.1] } }, cam.position);
    camMove(api, [0.6, 1.0, 6.6], [0.62, 1.05, 6.3], [0.6, 1.75, 0], [0.62, 1.8, 0], tc / api.dur);
    const s = api.sc.labels || [];
    label(api, s[0], V(1.15, 3.05, -0.2), { color: '#d8261b', size: 48, pop: (tc - 0.7) / 0.4, alpha: api.clamp((tc - 0.7) / 0.2) });
    label(api, s[1], V(1.15, 1.05, -0.2), { color: '#1f5fd6', size: 48, pop: (tc - 1.5) / 0.4, alpha: api.clamp((tc - 1.5) / 0.2) });
  },
  // 5. scattered blue reaches your eyes from every part of the sky
  blue_from_everywhere(tc, api) {
    const head = V(0, 1.6, 0.2);
    W0.arrows.forEach((a, i) => {
      const az = (i / 12) * Math.PI * 2 + 0.3, el = 0.55 + 0.35 * api.rand('el' + i), dir = V(Math.cos(az) * Math.cos(el), Math.sin(el), Math.sin(az) * Math.cos(el) * 0.6);
      const start = head.clone().add(dir.clone().multiplyScalar(3.2)), u = ((tc * 0.45 + api.rand('ph' + i)) % 1);
      const end = head.clone().add(dir.clone().multiplyScalar(0.7));
      a.visible = tc > 0.15; a.position.copy(start.clone().lerp(end, u)); a.quaternion.setFromUnitVectors(V(0, 1, 0), end.clone().sub(start).normalize());
      a.scale.setScalar(api.clamp(u / 0.15) * api.clamp((1 - u) / 0.2));
    });
    W0.sun.position.set(4.6, 40.0, -24);                        // sun out of this shot (like shot 3): the blue arrows no longer cross it and its rays no longer touch the head or arms
    W0.ana.pose({ x: 0, z: 0.2, dir: 1, walk: null, look: [0.0, 0.9], tilt: -0.05, arms: { L: [-0.75, 0.3], R: [0.75, 0.3] } }, cam.position);
    // camera aims lower so the whole figure stands higher in the frame: the two-line subtitle (bottom third) no longer covers the legs
    camMove(api, [0, 0.55, 5.4], [0, 0.6, 4.9], [0, 0.85, 0], [0, 0.9, 0], tc / api.dur);
  },
  // 6. sunset: the light crosses more air, reds and oranges win (bright, warm, cheerful)
  sunset_wave(tc, api) {
    setSky(api, P.sunsetTop, P.sunsetBot); hemi.color.set('#fff0dc'); sun.color.set('#ffc890');
    const u = api.ease.inOut(tc / api.dur);
    W0.sun.position.set(api.lerp(2.6, 2.0, u), api.lerp(4.6, 2.9, u), -24); W0.sun.scale.setScalar(1.3);
    const wv = Math.sin(tc * 9) * 0.4;
    W0.ana.pose({ x: -0.35, z: 0.2, dir: 1, walk: null, look: [0.3, 0.2], arms: { L: [-0.15, 0.2], R: [1.9, 0.7 + wv] } }, cam.position);
    camMove(api, [-0.25, 0.6, 4.6], [0.2, 0.7, 5.4], [-0.25, 0.4, 0], [0.3, 0.5, 0], tc / api.dur);   // aims lower: the figure stands higher, the subtitle no longer crosses its legs
  },
};
const ORDER = ['walk_look_up', 'sunlight_split', 'air_bounce', 'short_long_waves', 'blue_from_everywhere', 'sunset_wave'];

// ============================================================ every frame
export function ve(t, api) {
  const sc = api.sc, name = sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  hideProps();
  setSky(api, P.skyTop, P.skyBot); hemi.color.set('#ffffff'); sun.color.set('#fff4dd');
  W0.sun.position.set(3.2, 7.4, -24); W0.sun.scale.setScalar(1); W0.rays.rotation.z = -t * 0.25;
  W0.clouds.forEach(c => { c.position.x = c.userData.x0 + t * c.userData.v; });
  W0.trees.forEach((tr, i) => { tr.rotation.z = 0.025 * Math.sin(t * 1.4 + i); });
  f(api.tCanh, api);
  api.renderer.render(scene, cam);
}

// boxes of the main subject for the checker (cut by the frame edge, subtitle over it)
export function hop(t, api) {
  const b = new T.Box3().setFromObject(W0.ana.body, true); let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) {
    const v = V(x, y, z).project(cam), px = (v.x * 0.5 + 0.5) * api.W, py = (1 - (v.y * 0.5 + 0.5)) * api.H;
    x0 = Math.min(x0, px); x1 = Math.max(x1, px); y0 = Math.min(y0, py); y1 = Math.max(y1, py);
  }
  return [[x0, y0, x1, y1]];
}
