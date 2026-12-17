// xray-cutaway: a mechanical object in a bright studio; the shell turns to see-through x-ray glass, brass gears mesh and turn,
// glowing cyan energy flows through the parts, callout labels name each step, the action slows down 4x then 16x.
// Sample topic: "What is inside a wind-up toy car?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (studio, x-ray material, gear maker, meshing maths, callouts, badge, energy dots).
//   - Replace the OBJECT part (makeCar) with your object: an outer shell (shape + extrude) and the inner parts.
//     Gears that touch MUST use mesh() so their teeth interleave (never pass through each other).
//   - Each scene of kich-ban.json names a "shot"; SHOTS below draws it. Text in the picture comes from the scene's "labels".
//   - The picture must be a function of t only: no Math.random, Date, timers. Build meshes once in khoiTao().

export const options = { subtitleStyle: 'label', transition: 'dip', transitionColor: '#e8f0fa' };

// ============================================================ SHARED HELPERS (keep)
let T, scene, cam, sky, sunL, root;
const C = {                                                     // palette (STYLE.md "Look")
  bgTop: '#eef4fa', bgBot: '#d5e1ee', floor: '#e3eaf2', table: '#cdd8e4', tableRim: '#b7c5d4', grid: 0xaebfd1,
  shell: '#e0352a', glass: '#2b8fe6', brass: '#e3b04b', brassDark: '#c99a3c', steel: '#b4c0cc', tire: '#2c313b', energy: '#16c6ff',
  ink: '#14283c', teal: '#0b8796', window: '#9fd6ff', light: '#ffe08a',
};
const V = (x, y, z) => new T.Vector3(x, y, z);

function makeStudio() {
  const m = new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, uniforms: { top: { value: new T.Color(C.bgTop) }, bot: { value: new T.Color(C.bgBot) } },
    vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 top; uniform vec3 bot; varying vec3 vP; void main(){ float h = clamp(vP.y * 1.8 + 0.35, 0.0, 1.0); gl_FragColor = vec4(mix(bot, top, h), 1.0);\n#include <colorspace_fragment>\n}',
  });
  sky = new T.Mesh(new T.SphereGeometry(40, 32, 16), m); scene.add(sky);
  const floor = new T.Mesh(new T.CircleGeometry(30, 64), new T.MeshStandardMaterial({ color: C.floor, roughness: 0.9 })); floor.rotation.x = -Math.PI / 2; floor.receiveShadow = true; scene.add(floor);
  const grid = new T.GridHelper(30, 60, C.grid, C.grid); grid.position.y = 0.002; grid.material.transparent = true; grid.material.opacity = 0.45; scene.add(grid);
}
// x-ray glass: transparent in the middle, glowing blue at the grazing edges (fresnel)
function xrayMat() {
  return new T.ShaderMaterial({
    transparent: true, depthWrite: false, side: T.DoubleSide, uniforms: { col: { value: new T.Color(C.glass) }, op: { value: 1 } },
    vertexShader: '#include <clipping_planes_pars_vertex>\nvarying vec3 vN; varying vec3 vV; void main(){ vec4 mvPosition = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mvPosition.xyz); gl_Position = projectionMatrix * mvPosition;\n#include <clipping_planes_vertex>\n}',
    fragmentShader: '#include <clipping_planes_pars_fragment>\nuniform vec3 col; uniform float op; varying vec3 vN; varying vec3 vV; void main(){\n#include <clipping_planes_fragment>\n float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.4); gl_FragColor = vec4(col, (0.05 + 0.55 * f) * op);\n#include <colorspace_fragment>\n}',
    clipping: true,
  });
}
// gear: N teeth, module m (pitch radius = m*N/2), thickness th. Tooth k is centred on angle 2*pi*k/N.
function gearGeo(N, m, th, holes = 0) {
  const r = m * N / 2, ra = r + m, rr = r - 1.25 * m, p = 2 * Math.PI / N, s = new T.Shape();
  const pt = (rad, a) => [rad * Math.cos(a), rad * Math.sin(a)];
  for (let k = 0; k < N; k++) {
    const a0 = k * p, q = [pt(rr, a0 - 0.28 * p), pt(ra, a0 - 0.15 * p), pt(ra, a0 + 0.15 * p), pt(rr, a0 + 0.28 * p), pt(rr, a0 + 0.5 * p)];
    q.forEach((v, j) => (k === 0 && j === 0) ? s.moveTo(v[0], v[1]) : s.lineTo(v[0], v[1]));
  }
  s.closePath();
  const hole = new T.Path(); hole.absarc(0, 0, Math.max(0.018, r * 0.12), 0, Math.PI * 2, true); s.holes.push(hole);
  for (let k = 0; k < holes; k++) { const a = k / holes * Math.PI * 2, h = new T.Path(); h.absarc(Math.cos(a) * r * 0.55, Math.sin(a) * r * 0.55, r * 0.2, 0, Math.PI * 2, true); s.holes.push(h); }
  const g = new T.ExtrudeGeometry(s, { depth: th, bevelEnabled: true, bevelThickness: 0.004, bevelSize: 0.003, bevelSegments: 1, curveSegments: 10 });
  g.translate(0, 0, -th / 2); return g;
}
// meshing: angle of gear 2 so its gaps meet the teeth of gear 1. phi = direction (rad) from centre 1 to centre 2.
const mesh = (th1, N1, N2, phi) => phi + Math.PI - Math.PI / N2 - (N1 / N2) * (th1 - phi);

// callout: dot on the 3D point, leader line, white card with a teal bar (px offsets dx, dy from the dot)
function callout(api, txt, p3, dx, dy, u = 1) {
  if (!txt || u <= 0) return;
  const v = p3.clone().project(cam), x = (v.x * 0.5 + 0.5) * api.W, y = (1 - (v.y * 0.5 + 0.5)) * api.H, g = api.ctx;
  const fs = 46; g.font = '800 ' + fs + 'px ' + api.font; const w = g.measureText(txt).width + 56, h = fs + 34;
  let bx = x + dx, by = y + dy; bx = api.clamp(bx, 40 + w / 2, api.W - 40 - w / 2); by = api.clamp(by, 330, api.H - 640);
  const e = api.ease.out(u), ex = x + (bx - x) * e, ey = y + (by - y) * e;
  g.save(); g.globalAlpha = api.clamp(u * 3);
  g.strokeStyle = C.teal; g.lineWidth = 5; g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.stroke();
  g.fillStyle = '#f4f9fc'; g.beginPath(); g.arc(x, y, 12, 0, Math.PI * 2); g.fill(); g.fillStyle = C.teal; g.beginPath(); g.arc(x, y, 7, 0, Math.PI * 2); g.fill();
  if (u > 0.35) {
    const s = 0.8 + 0.2 * api.ease.outBack(api.clamp((u - 0.35) / 0.65)); g.translate(bx, by); g.scale(s, s);
    g.shadowColor = 'rgba(20,40,60,0.25)'; g.shadowBlur = 18; g.shadowOffsetY = 6;
    g.fillStyle = '#f3f8fb'; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, 14); g.fill(); g.shadowColor = 'transparent';
    g.fillStyle = C.teal; g.fillRect(-w / 2, -h / 2 + 12, 9, h - 24);
    g.fillStyle = C.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 6, 3);
  }
  g.restore();
}
// badge in the top-left corner (slow motion, step number...)
function badge(api, txt, u = 1, col = '#14283c') {
  if (!txt || u <= 0) return;
  const g = api.ctx, fs = 52; g.font = '900 ' + fs + 'px ' + api.font; const w = g.measureText(txt).width + 70, h = fs + 36;
  const x = 60 + w / 2, y = api.safe.top.y0 + 110, s = 0.7 + 0.3 * api.ease.outBack(api.clamp(u));
  g.save(); g.globalAlpha = api.clamp(u * 2); g.translate(x, y); g.scale(s, s);
  g.fillStyle = col; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, h / 2); g.fill();
  g.fillStyle = '#ffd84a'; g.beginPath(); g.arc(-w / 2 + 34, 0, 10, 0, Math.PI * 2); g.fill();
  g.fillStyle = '#f4f9fc'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 14, 3); g.restore();
}
function camAt(api, p0, p1, l0, l1, u) {
  const e = api.ease.inOut(u);
  cam.position.set(api.lerp(p0[0], p1[0], e), api.lerp(p0[1], p1[1], e), api.lerp(p0[2], p1[2], e));
  cam.lookAt(api.lerp(l0[0], l1[0], e), api.lerp(l0[1], l1[1], e), api.lerp(l0[2], l1[2], e)); cam.updateMatrixWorld();
}

// ============================================================ OBJECT: wind-up toy car (replace for a new topic)
const K = {};                                                    // parts
const M = 0.016;                                                 // gear module (tooth size)
const A = [-0.75, 0.28];                                         // rear axle (x, y) in car space
const N1 = 40, N2 = 12, N3 = 24, N4 = 10;                        // spring gear -> pinion | big gear on the same axle -> axle pinion
const TH = 25 * Math.PI / 180, AL = 25 * Math.PI / 180;
const G3C = [A[0] + (N3 + N4) * M / 2 * Math.cos(TH), A[1] + (N3 + N4) * M / 2 * Math.sin(TH)];
const G1C = [G3C[0] + (N1 + N2) * M / 2 * Math.cos(AL), G3C[1] + (N1 + N2) * M / 2 * Math.sin(AL)];
const PHI12 = AL + Math.PI, PHI34 = TH + Math.PI;                // directions from gear 1 to 2 and from gear 3 to 4

function makeCar(api) {
  const car = new T.Group();
  // shell: side profile extruded across the width (no wheel arches: the wheels sit outside the body)
  const s = new T.Shape();
  s.moveTo(-1.1, 0.14); s.lineTo(1.1, 0.14); s.quadraticCurveTo(1.2, 0.14, 1.2, 0.24); s.lineTo(1.2, 0.52); s.quadraticCurveTo(1.2, 0.64, 1.08, 0.65);
  s.lineTo(0.55, 0.68); s.lineTo(0.3, 0.98); s.lineTo(-0.42, 0.98); s.lineTo(-0.62, 0.68); s.lineTo(-1.08, 0.66); s.quadraticCurveTo(-1.2, 0.64, -1.2, 0.54);
  s.lineTo(-1.2, 0.24); s.quadraticCurveTo(-1.2, 0.14, -1.1, 0.14);
  const sg = new T.ExtrudeGeometry(s, { depth: 0.9, bevelEnabled: true, bevelThickness: 0.05, bevelSize: 0.05, bevelSegments: 4, curveSegments: 12 }); sg.translate(0, 0, -0.45);
  K.shellMat = new T.MeshPhysicalMaterial({ color: C.shell, roughness: 0.4, clearcoat: 0.6, clearcoatRoughness: 0.25, envMapIntensity: 0.35, transparent: true, clipping: true });
  K.shell = new T.Mesh(sg, K.shellMat); K.shell.castShadow = true; car.add(K.shell);
  K.xray = new T.Mesh(sg, xrayMat()); K.xray.renderOrder = 5; car.add(K.xray);
  const wsh = new T.Shape(); wsh.moveTo(0.22, 0.72); wsh.lineTo(0.05, 0.92); wsh.lineTo(-0.36, 0.92); wsh.lineTo(-0.5, 0.72); wsh.closePath();
  K.winMat = new T.MeshStandardMaterial({ color: C.window, roughness: 0.2, transparent: true });
  K.wins = [0.506, -0.506].map(z => { const w = new T.Mesh(new T.ShapeGeometry(wsh), K.winMat); w.position.z = z; if (z < 0) w.rotation.y = Math.PI, w.position.x = 0, w.scale.x = -1; car.add(w); return w; });
  K.lampMat = new T.MeshStandardMaterial({ color: C.light, emissive: C.light, emissiveIntensity: 0.4, transparent: true });
  K.lamps = [0.3, -0.3].map(z => { const l = new T.Mesh(new T.SphereGeometry(0.07, 16, 10), K.lampMat); l.position.set(1.24, 0.46, z); l.scale.x = 0.4; car.add(l); return l; });
  // wheels (outside the body)
  const tireF = new T.MeshStandardMaterial({ color: C.tire, roughness: 0.8 }), hubF = new T.MeshStandardMaterial({ color: C.brass, metalness: 0.4, roughness: 0.4 });
  K.tireN = new T.MeshStandardMaterial({ color: C.tire, roughness: 0.8, transparent: true }); K.hubN = new T.MeshStandardMaterial({ color: C.brass, metalness: 0.4, roughness: 0.4, transparent: true });
  const wg = new T.CylinderGeometry(0.28, 0.28, 0.12, 36); wg.rotateX(Math.PI / 2);
  const hg = new T.CylinderGeometry(0.12, 0.12, 0.13, 20); hg.rotateX(Math.PI / 2);
  const spoke = new T.BoxGeometry(0.42, 0.05, 0.135);
  K.wheels = [];
  for (const [x, z] of [[A[0], 0.62], [A[0], -0.62], [0.75, 0.62], [0.75, -0.62]]) {
    const tire = z > 0 ? K.tireN : tireF, hub = z > 0 ? K.hubN : hubF;
    const w = new T.Group(); w.add(new T.Mesh(wg, tire)); w.add(new T.Mesh(hg, hub)); const sp = new T.Mesh(spoke, hub); w.add(sp); const sp2 = sp.clone(); sp2.rotation.z = Math.PI / 2; w.add(sp2);
    w.position.set(x, 0.28, z); w.children.forEach(c => c.castShadow = true); car.add(w); K.wheels.push(w);
  }
  const axle = (x) => { const a = new T.Mesh(new T.CylinderGeometry(0.022, 0.022, 1.26, 12), new T.MeshStandardMaterial({ color: C.steel, metalness: 0.6, roughness: 0.35 })); a.rotation.x = Math.PI / 2; a.position.set(x, 0.28, 0); car.add(a); return a; };
  K.axleR = axle(A[0]); K.axleF = axle(0.75);
  // gears: 1 (with the spring) and 2 in the front plane z=+0.06; 3 (same axle as 2) and 4 (on the rear axle) in the back plane z=-0.06
  const brass = new T.MeshStandardMaterial({ color: C.brass, metalness: 0.85, roughness: 0.32 }), brass2 = new T.MeshStandardMaterial({ color: '#c3ccd6', metalness: 0.9, roughness: 0.28 });          // small gears: steel, so they read apart from the brass ones
  K.g1 = new T.Mesh(gearGeo(N1, M, 0.04, 6), brass); K.g1.position.set(G1C[0], G1C[1], 0.06);
  K.g2 = new T.Mesh(gearGeo(N2, M, 0.04), brass2); K.g2.position.set(G3C[0], G3C[1], 0.06);
  K.g3 = new T.Mesh(gearGeo(N3, M, 0.04, 5), brass); K.g3.position.set(G3C[0], G3C[1], -0.06);
  K.g4 = new T.Mesh(gearGeo(N4, M, 0.04), brass2); K.g4.position.set(A[0], A[1], -0.06);
  K.gears = [K.g1, K.g2, K.g3, K.g4]; K.gears.forEach(g => { car.add(g); });
  const shaft = (c, z0, z1) => { const a = new T.Mesh(new T.CylinderGeometry(0.018, 0.018, z1 - z0, 10), new T.MeshStandardMaterial({ color: C.steel, metalness: 0.6, roughness: 0.35 })); a.rotation.x = Math.PI / 2; a.position.set(c[0], c[1], (z0 + z1) / 2); car.add(a); };
  shaft(G3C, -0.1, 0.1); shaft(G1C, 0.0, 0.62);
  // mainspring: flat spiral; morph from loose (0) to tightly wound (1)
  const spiral = (r0, r1, turns) => { class S extends T.Curve { getPoint(u, o = new T.Vector3()) { const a = u * turns * Math.PI * 2, r = r0 + (r1 - r0) * u; return o.set(r * Math.cos(a), r * Math.sin(a), 0); } } return new S(); };
  const loose = new T.TubeGeometry(spiral(0.05, 0.29, 5), 700, 0.015, 6, false), tight = new T.TubeGeometry(spiral(0.04, 0.16, 7.5), 700, 0.015, 6, false);
  loose.morphAttributes.position = [tight.attributes.position]; loose.morphAttributes.normal = [tight.attributes.normal];
  K.springMat = new T.MeshStandardMaterial({ color: C.steel, metalness: 0.5, roughness: 0.3, emissive: C.energy, emissiveIntensity: 0 });
  K.spring = new T.Mesh(loose, K.springMat); K.spring.position.set(G1C[0], G1C[1], 0.2); K.spring.morphTargetInfluences = [0]; car.add(K.spring);
  // winding key on the side (outside the shell)
  K.key = new T.Group(); const kb = new T.MeshStandardMaterial({ color: '#c9d2dc', metalness: 0.9, roughness: 0.25 });
  const ks = new T.Shape(); ks.moveTo(-0.1, -0.025); ks.lineTo(0.1, -0.025); ks.absarc(0.1, 0, 0.025, -Math.PI / 2, Math.PI / 2, false); ks.lineTo(-0.1, 0.025); ks.absarc(-0.1, 0, 0.025, Math.PI / 2, Math.PI * 1.5, false);
  const bar = new T.Mesh(new T.ExtrudeGeometry(ks, { depth: 0.02, bevelEnabled: true, bevelThickness: 0.006, bevelSize: 0.006, bevelSegments: 2 }), kb); bar.position.z = -0.01; K.key.add(bar);
  const hubK = new T.Mesh(new T.CylinderGeometry(0.03, 0.03, 0.05, 20), kb); hubK.rotation.x = Math.PI / 2; hubK.position.z = -0.02; K.key.add(hubK);
  K.key.position.set(G1C[0], G1C[1], 0.64); car.add(K.key);
  // energy dots flow: spring -> gear 1 -> gear 2/3 -> gear 4 -> axle -> wheel
  K.path = new T.CatmullRomCurve3([V(G1C[0], G1C[1] + 0.05, 0.3), V(G1C[0] - 0.2, G1C[1] - 0.12, 0.3), V(G3C[0] + 0.1, G3C[1] + 0.02, 0.3), V(G3C[0], G3C[1], 0.3), V(G3C[0] - 0.12, G3C[1] - 0.1, 0.3), V(A[0], A[1], 0.3), V(A[0], A[1], 0.72)]);
  K.dots = []; const dg = new T.SphereGeometry(0.03, 12, 8), haloTex = haloTexture();
  for (let i = 0; i < 16; i++) {
    const d = new T.Mesh(dg, new T.MeshBasicMaterial({ color: C.energy, transparent: true }));
    const h = new T.Sprite(new T.SpriteMaterial({ map: haloTex, color: C.energy, transparent: true, depthWrite: false })); h.scale.setScalar(0.16); d.add(h); d.renderOrder = 8; h.renderOrder = 8;
    car.add(d); K.dots.push(d);
  }
  return car;
}
function haloTexture() {                                          // soft round glow made on a small canvas (deterministic)
  const c = document.createElement('canvas'); c.width = c.height = 64; const g = c.getContext('2d'), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(0.35, 'rgba(255,255,255,0.55)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; return t;
}
// state of the mechanism from the spring angle th1 (rad): every other angle follows from the gear maths
function setGears(th1) {
  const th2 = mesh(th1, N1, N2, PHI12), th4 = mesh(th2, N3, N4, PHI34);
  K.g1.rotation.z = th1; K.g2.rotation.z = th2; K.g3.rotation.z = th2; K.g4.rotation.z = th4;
  K.spring.rotation.z = th1; K.wheels.forEach(w => { w.rotation.z = th4; }); K.axleR.rotation.y = th4;
  return th4;
}
function xrayMix(u, clipX = null) {                               // 0 = solid red shell, 1 = x-ray glass. clipX: scan line (car space x)
  K.shellMat.opacity = 1 - u; K.shellMat.transparent = u > 0.001 || clipX !== null; K.shell.visible = u < 0.999 || clipX !== null;
  K.xray.material.uniforms.op.value = clipX !== null ? 1 : u; K.xray.visible = u > 0.001 || clipX !== null;
  K.winMat.opacity = 1 - u; K.lampMat.opacity = 1 - u;
  K.tireN.opacity = K.hubN.opacity = 1 - 0.78 * u; K.tireN.depthWrite = K.hubN.depthWrite = u < 0.5;
  K.shellMat.depthWrite = u < 0.5;
}
function dotsFlow(tc, api, amount, speed = 0.35) {
  K.dots.forEach((d, i) => {
    const u = (tc * speed + i / K.dots.length) % 1; d.visible = amount > 0.01;
    d.position.copy(K.path.getPointAt(u)); const f = api.clamp(u / 0.08) * api.clamp((1 - u) / 0.08) * amount;
    d.material.opacity = f; d.children[0].material.opacity = 0.8 * f; d.scale.setScalar(0.6 + 0.6 * f);
  });
}

// ============================================================ WORLD (built once)
let car, table;
export function khoiTao(api) {
  T = api.THREE;
  scene = new T.Scene(); cam = new T.PerspectiveCamera(42, api.W / api.H, 0.05, 100);
  api.renderer.shadowMap.enabled = true; api.renderer.shadowMap.type = T.PCFSoftShadowMap; api.renderer.localClippingEnabled = true;
  api.renderer.toneMapping = T.NeutralToneMapping; api.renderer.toneMappingExposure = 1.0;
  scene.add(new T.HemisphereLight(0xffffff, 0xc9d4e0, 1.1));
  sunL = new T.DirectionalLight(0xffffff, 2.2); sunL.position.set(3, 6, 4); sunL.castShadow = true; sunL.shadow.mapSize.set(2048, 2048);
  const sc = sunL.shadow.camera; sc.left = sc.bottom = -3; sc.right = sc.top = 3; sc.near = 1; sc.far = 15; sunL.shadow.radius = 6; sunL.shadow.bias = -0.0005; scene.add(sunL);
  const rim = new T.DirectionalLight(0xdfefff, 1.1); rim.position.set(-4, 3, -3); scene.add(rim);
  makeStudio();
  const pm = new T.PMREMGenerator(api.renderer), env = new T.Scene();
  env.add(new T.Mesh(new T.SphereGeometry(10, 32, 16), new T.MeshBasicMaterial({ color: '#cfd9e4', side: T.BackSide })));
  const box = (x, y, z, w, h, c) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: c, side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m); };
  box(0, 6, 3, 7, 3, '#ffffff'); box(-6, 2, 1, 3, 5, '#fff1d8'); box(5, 1.5, -4, 3, 4, '#dcecff'); box(0, -5, 0, 8, 8, '#8e9aa8');
  scene.environment = pm.fromScene(env, 0.03).texture; pm.dispose();
  table = new T.Group();
  const top = new T.Mesh(new T.CylinderGeometry(1.75, 1.8, 0.06, 64), new T.MeshStandardMaterial({ color: C.table, roughness: 0.6 })); top.position.y = 0.03; top.receiveShadow = true; table.add(top);
  const ring = new T.Mesh(new T.TorusGeometry(1.77, 0.025, 8, 96), new T.MeshStandardMaterial({ color: C.tableRim, roughness: 0.5 })); ring.rotation.x = Math.PI / 2; ring.position.y = 0.06; table.add(ring);
  scene.add(table);
  car = makeCar(api); car.scale.setScalar(0.86); car.position.y = 0.06; scene.add(car);
  K.scan = new T.Mesh(new T.PlaneGeometry(1, 1.4), new T.MeshBasicMaterial({ color: C.energy, transparent: true, opacity: 0.35, side: T.DoubleSide, depthWrite: false }));
  K.scan.rotation.y = Math.PI / 2; K.scan.renderOrder = 9; car.add(K.scan);
  K.clip = new T.Plane(V(1, 0, 0), 0); K.clipX = new T.Plane(V(-1, 0, 0), 0);
  K.shellMat.clippingPlanes = [K.clip]; K.winMat.clippingPlanes = [K.clip]; K.lampMat.clippingPlanes = [K.clip]; K.xray.material.clippingPlanes = [K.clipX];
}

// ============================================================ SHOTS (edit these for a new topic)
const W1 = 0.9;                                                   // spring gear speed when running (rad/s, negative = clockwise)
function carPose(yaw, d = 0, y = 0.06) { car.rotation.y = yaw; car.position.set(Math.cos(yaw) * d, y, -Math.sin(yaw) * d); car.updateMatrixWorld(true); }
function wp(x, y, z) { return car.localToWorld(V(x, y, z)); }
function scanAt(x) {                                              // world clip planes from a scan position in car space
  const n = V(1, 0, 0).applyQuaternion(car.quaternion), p = wp(x, 0, 0);
  K.clip.normal.copy(n).negate(); K.clip.constant = n.dot(p); K.clipX.normal.copy(n); K.clipX.constant = -n.dot(p);   // solid behind the line, glass where it has passed
}
function noClip() { K.clip.normal.set(0, 1, 0); K.clip.constant = 100; K.clipX.normal.set(0, 1, 0); K.clipX.constant = 100; }
const SHOTS = {
  // 1. hook: the shiny toy car turns on a studio turntable
  turntable(tc, api) {
    const yaw = 0.55 + tc * 0.32; carPose(yaw); table.rotation.y = yaw; xrayMix(0); setGears(0);
    camAt(api, [0, 1.7, 6.0], [0, 1.55, 5.6], [0, 0.45, 0], [0, 0.45, 0], tc / api.dur);
  },
  // 2. switch on the x-ray: a scan line sweeps across, the shell turns to glass
  xray_scan(tc, api) {
    const yaw = 0.62; carPose(yaw); table.rotation.y = yaw; setGears(-0.2 * tc);
    const u = api.ease.inOut((tc - 0.5) / 2.2), sx = api.lerp(1.45, -1.45, u);
    if (u <= 0) { xrayMix(0); noClip(); K.scan.visible = false; }
    else if (u >= 1) { xrayMix(1); noClip(); K.scan.visible = false; }
    else { xrayMix(0, sx); scanAt(sx); K.scan.visible = true; K.scan.position.set(sx, 0.56, 0); K.winMat.opacity = K.lampMat.opacity = 1; }
    K.springMat.emissiveIntensity = 0.15;
    camAt(api, [0, 1.6, 6.5], [0.05, 1.4, 6.0], [0, 0.55, 0], [0.05, 0.55, 0], tc / api.dur);
    const s = api.sc.labels || [];
    callout(api, s[0], wp(G1C[0], G1C[1] + 0.05, 0.2), -60, -330, (tc - 3.0) / 0.5);
    callout(api, s[1], wp(G3C[0], G3C[1], 0.06), 40, 330, (tc - 3.6) / 0.5);
  },
  // 3. turning the key winds the flat spring tight: energy builds up (cyan glow)
  wind_spring(tc, api) {
    carPose(0); table.rotation.y = 0; xrayMix(1); noClip(); K.scan.visible = false;
    const w = api.ease.inOut((tc - 0.4) / Math.max(1, api.dur - 1.2));
    K.spring.morphTargetInfluences[0] = w; K.springMat.emissiveIntensity = 0.1 + 1.6 * w;
    K.key.rotation.z = w * Math.PI * 6; setGears(0);
    const c = wp(G1C[0], G1C[1], 0.2);
    camAt(api, [c.x + 0.05, c.y + 0.05, 2.5], [c.x, c.y, 2.05], [c.x, c.y - 0.1, 0], [c.x, c.y - 0.1, 0], tc / api.dur);
    const s = api.sc.labels || []; callout(api, s[0], wp(G1C[0] + 0.12, G1C[1] + 0.12, 0.2), 120, -420, (tc - 1.0) / 0.5);
  },
  // 4. let go: the spring unwinds, the big gear drives the small ones, energy flows to the wheels
  gear_train(tc, api) {
    carPose(0); table.rotation.y = 0; xrayMix(1); noClip(); K.scan.visible = false;
    const w = 1 - 0.6 * api.ease.inOut(tc / api.dur); K.spring.morphTargetInfluences[0] = w; K.springMat.emissiveIntensity = 0.1 + 1.6 * w;
    setGears(-W1 * tc); K.key.rotation.z = -W1 * tc; dotsFlow(tc, api, api.clamp(tc / 0.6));
    const c = wp(-0.4, 0.5, 0);
    camAt(api, [c.x + 0.1, c.y + 0.1, 3.3], [c.x, c.y + 0.05, 2.9], [c.x, c.y, 0], [c.x, c.y, 0], tc / api.dur);
    const s = api.sc.labels || [];
    callout(api, s[0], wp(G1C[0] + 0.15, G1C[1] + 0.2, 0.08), 80, -380, (tc - 0.8) / 0.5);
    callout(api, s[1], wp(A[0], A[1] + 0.05, -0.06), 40, 420, (tc - 2.2) / 0.5);
  },
  // 5. slow motion 4x then 16x on the teeth where gear 1 meets gear 2
  slow_motion(tc, api) {
    carPose(0); table.rotation.y = 0; xrayMix(1); noClip(); K.scan.visible = false;
    const t1 = 1.0, t2 = 2.6, f = 2.2;                           // speed x1, then x1/4 after t1, x1/16 after t2 (angle is the integral: no jump)
    const run = tc < t1 ? tc : tc < t2 ? t1 + (tc - t1) / 4 : t1 + (t2 - t1) / 4 + (tc - t2) / 16;
    setGears(-W1 * f * run); K.spring.morphTargetInfluences[0] = 0.55; K.springMat.emissiveIntensity = 0.25;
    const cp = [G1C[0] + (N1 * M / 2) * Math.cos(PHI12), G1C[1] + (N1 * M / 2) * Math.sin(PHI12)], c = wp(cp[0], cp[1], 0.06);
    camAt(api, [c.x - 0.02, c.y + 0.03, 1.75], [c.x, c.y + 0.02, 1.35], [c.x - 0.06, c.y, 0], [c.x - 0.04, c.y, 0], tc / api.dur);
    const s = api.sc.labels || [];
    badge(api, tc < t2 ? s[0] : s[1], (tc - t1 + 0.1) / 0.3);
    callout(api, s[2], wp(G3C[0] - 0.05, G3C[1] + 0.08, 0.08), -40, 360, (tc - 3.0) / 0.5);
  },
  // 6. shell back on, the wheels spin and the car zooms off the turntable
  wheels_go(tc, api) {
    const back = api.ease.inOut(tc / 0.9); xrayMix(1 - back); noClip(); K.scan.visible = false; K.springMat.emissiveIntensity = 0.3 * (1 - back);
    const go = Math.max(0, tc - 1.6), dist = 2.6 * Math.pow(go / Math.max(0.5, api.dur - 1.6), 2);   // accelerates from rest, reaches the frame edge at the end
    carPose(0.28, Math.min(dist, 6), 0); table.visible = false;              // on the studio floor for the drive-off
    const spin = -dist / 0.28 - 2.5 * Math.max(0, tc - 0.9) * api.clamp((tc - 0.9) / 0.7);
    K.wheels.forEach(wh => wh.rotation.z = spin); K.g1.rotation.z = spin / 8;
    camAt(api, [0.2, 1.5, 6.4], [0.6, 1.4, 6.2], [0.2, 0.5, 0], [0.7, 0.5, 0], tc / api.dur);
    if (go > 0) {                                                // speed lines behind the car
      const g = api.ctx, b = wp(-1.25, 0.5, 0.0).project(cam), x = (b.x * 0.5 + 0.5) * api.W, y = (1 - (b.y * 0.5 + 0.5)) * api.H, a = api.clamp(go / 0.4);
      g.save(); g.globalAlpha = 0.7 * a; g.strokeStyle = C.teal; g.lineCap = 'round'; g.lineWidth = 9;
      for (let k = 0; k < 4; k++) { const yy = y - 90 + k * 60, L = 90 + 50 * Math.sin(go * 8 + k * 1.7); g.beginPath(); g.moveTo(x - 30, yy); g.lineTo(x - 30 - L, yy); g.stroke(); }
      g.restore();
    }
    const s = api.sc.labels || []; badge(api, s[0], (tc - 2.6) / 0.35, C.teal);
  },
};
const ORDER = ['turntable', 'xray_scan', 'wind_spring', 'gear_train', 'slow_motion', 'wheels_go'];

// ============================================================ every frame
export function ve(t, api) {
  const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  table.visible = true; K.dots.forEach(d => d.visible = false); K.spring.morphTargetInfluences[0] = 0; K.key.rotation.z = 0; K.springMat.emissiveIntensity = 0;
  noClip(); K.scan.visible = false;
  f(api.tCanh, api);
  api.renderer.render(scene, cam);
}
