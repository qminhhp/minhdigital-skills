// glossy-satisfying: shiny PBR objects in a bright studio with a soft mirror floor, macro close-ups, slow-motion, slim tags.
// No x-ray: the "inside" is shown with a clean slice (a cut face in flat cream) and with parts that slide into place.
// Sample topic: "What happens inside a pencil sharpener?" (6 scenes). Engine: video-styles free mode (render.py --scene-code canh.js).
//
// HOW TO ADAPT (read STYLE.md "How to adapt canh.js"):
//   - Keep the SHARED HELPERS (studio + mirror floor, gloss/metal/cut materials, sliceable lathe body, tags, badge, camera).
//   - Replace the OBJECT part (sharpener, blade, screw, pencil, curl, crumbs) with your object. Everything lives in `rig`.
//   - Each scene of kich-ban.json names a "shot"; SHOTS below draws it. Words in the picture come from the scene's "labels".
//   - The picture must be a function of t only: no Math.random, Date, timers. Build meshes once in khoiTao().

export const options = { subtitleStyle: 'classic', transition: 'dip' };

// ============================================================ SHARED HELPERS (keep)
let T, scene, cam, hero, rig, sunL, sky, floor, shadowPlane;
const C = {
  bgTop: '#d6eaff', bgBot: '#f6f1fb', floor: '#f6f1fb', body: '#10c4b0', ped: '#ffffff', paint: '#ffcf2e', eraser: '#ff8fa6', wood: '#f2cd96',
  graphite: '#4a4f5c', steel: '#cfd7e0', ink: '#26324d', accent: '#ff5d8f', cut: '#fff3d6', ribbon: '#f6d7a2',
};
const V = (x, y, z) => new T.Vector3(x, y, z);
function gloss(color, o = {}) { return new T.MeshPhysicalMaterial(Object.assign({ color, roughness: 0.14, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.05, envMapIntensity: 1.25 }, o)); }
function metal(color, o = {}) { return new T.MeshStandardMaterial(Object.assign({ color, metalness: 1, roughness: 0.2, envMapIntensity: 1.5 }, o)); }
// sliceable glossy material: clipped by a world plane; faces seen from inside (the cut) are painted flat cream, like a product cross-section
function cutMat(color, plane, o = {}) {
  const m = gloss(color, Object.assign({ side: T.DoubleSide, clippingPlanes: [plane], clipShadows: true }, o));
  m.onBeforeCompile = (sh) => {
    sh.uniforms.cutColor = { value: new T.Color(C.cut).convertLinearToSRGB() };
    sh.fragmentShader = sh.fragmentShader.replace('void main() {', 'uniform vec3 cutColor;\nvoid main() {').replace('#include <dithering_fragment>', '#include <dithering_fragment>\n if (!gl_FrontFacing) gl_FragColor = vec4(cutColor, 1.0);');
  };
  return m;
}
function makeStudio(api) {
  const m = new T.ShaderMaterial({
    side: T.BackSide, depthWrite: false, uniforms: { top: { value: new T.Color(C.bgTop) }, bot: { value: new T.Color(C.bgBot) } },
    vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 top; uniform vec3 bot; varying vec3 vP; void main(){ float h = clamp(vP.y * 2.2 + 0.25, 0.0, 1.0); gl_FragColor = vec4(mix(bot, top, h), 1.0);\n#include <colorspace_fragment>\n}',
  });
  sky = new T.Mesh(new T.SphereGeometry(60, 32, 16), m); scene.add(sky);
  // mirror floor: the hero is drawn flipped under it first (see renderStudio), this sheet then covers it with 78-98 % of the floor colour
  floor = new T.Mesh(new T.CircleGeometry(60, 64), new T.ShaderMaterial({
    transparent: true, depthWrite: false, uniforms: { col: { value: new T.Color(C.floor) } },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }',
    fragmentShader: 'uniform vec3 col; varying vec3 vW; void main(){ float d = length(vW.xz); float a = mix(0.80, 0.985, smoothstep(2.5, 9.0, d)); gl_FragColor = vec4(col, a);\n#include <colorspace_fragment>\n}',
  }));
  floor.rotation.x = -Math.PI / 2; floor.renderOrder = 2; scene.add(floor);
  shadowPlane = new T.Mesh(new T.PlaneGeometry(40, 40), new T.ShadowMaterial({ opacity: 0.2 })); shadowPlane.rotation.x = -Math.PI / 2; shadowPlane.position.y = 0.002; shadowPlane.receiveShadow = true; shadowPlane.renderOrder = 3; scene.add(shadowPlane);
}
function makeEnv(api) {                                           // soft-box reflections for the glossy look (made once)
  const pm = new T.PMREMGenerator(api.renderer), env = new T.Scene();
  env.add(new T.Mesh(new T.SphereGeometry(10, 32, 16), new T.MeshBasicMaterial({ color: '#dfe7f2', side: T.BackSide })));
  const box = (x, y, z, w, h, r, g, b) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ side: T.DoubleSide })); m.material.color.setRGB(r, g, b); m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m); };
  box(0, 7, 2, 8, 4, 3.2, 3.2, 3.2); box(-6, 3, 3, 2.2, 6, 2.6, 2.6, 2.6); box(6, 2, 2, 2.4, 5, 2.6, 2.3, 1.9); box(0, 3, -7, 9, 3, 1.5, 1.8, 2.2);
  box(5, -1, 6, 3, 2, 1.6, 0.9, 1.3); box(-5, -1, -5, 3, 2, 0.9, 1.6, 1.4); box(0, -5, 0, 10, 10, 0.75, 0.78, 0.85);
  scene.environment = pm.fromScene(env, 0.02).texture; pm.dispose();
}
// two passes: (1) the hero flipped under the floor + background, (2) the upright hero and the floor sheet on top
function renderStudio(api) {
  const r = api.renderer, sy = sunL.position.y;
  floor.visible = false; shadowPlane.visible = false; sky.visible = true; hero.scale.y = -1; hero.updateMatrixWorld(true); sunL.position.y = -sy;
  r.render(scene, cam);
  hero.scale.y = 1; hero.updateMatrixWorld(true); sunL.position.y = sy; floor.visible = true; shadowPlane.visible = true; sky.visible = false;
  r.autoClear = false; r.clearDepth(); r.render(scene, cam); r.autoClear = true;
}
function camAt(api, p0, p1, l0, l1, u) {
  const e = api.ease.inOut(api.clamp(u));
  cam.position.set(api.lerp(p0[0], p1[0], e), api.lerp(p0[1], p1[1], e), api.lerp(p0[2], p1[2], e));
  cam.lookAt(api.lerp(l0[0], l1[0], e), api.lerp(l0[1], l1[1], e), api.lerp(l0[2], l1[2], e)); cam.updateMatrixWorld();
}
function px(api, p3) { const v = p3.clone().project(cam); return [(v.x * 0.5 + 0.5) * api.W, (1 - (v.y * 0.5 + 0.5)) * api.H]; }
// slim tag: dot on the 3D point, thin leader line, small frosted pill (px offsets dx, dy from the dot)
function tag(api, txt, p3, dx, dy, u = 1) {
  if (!txt || u <= 0) return;
  const [x, y] = px(api, p3), g = api.ctx; let fs = 40; g.font = '700 ' + fs + 'px ' + api.font;
  while (g.measureText(txt).width + 52 > api.W - 80 && fs > 30) { fs -= 2; g.font = '700 ' + fs + 'px ' + api.font; }
  const w = g.measureText(txt).width + 52, h = fs + 26;
  const bx = api.clamp(x + dx, 40 + w / 2, api.W - 40 - w / 2), by = api.clamp(y + dy, 400, api.H - 640);
  const e = api.ease.out(api.clamp(u * 1.4)), ex = x + (bx - x) * e, ey = y + (by - y) * e;
  g.save(); g.globalAlpha = api.clamp(u * 3); g.lineCap = 'round';
  g.strokeStyle = 'rgba(38,50,77,0.85)'; g.lineWidth = 3; g.beginPath(); g.moveTo(x, y); g.lineTo(ex, ey); g.stroke();
  g.fillStyle = '#fff'; g.beginPath(); g.arc(x, y, 10, 0, Math.PI * 2); g.fill(); g.strokeStyle = C.ink; g.lineWidth = 3; g.stroke();
  if (u > 0.3) {
    const s = 0.85 + 0.15 * api.ease.outBack(api.clamp((u - 0.3) / 0.7)); g.translate(bx, by); g.scale(s, s);
    g.shadowColor = 'rgba(38,50,77,0.22)'; g.shadowBlur = 16; g.shadowOffsetY = 5;
    g.fillStyle = 'rgba(255,255,255,0.9)'; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, h / 2); g.fill(); g.shadowColor = 'transparent';
    g.strokeStyle = 'rgba(38,50,77,0.18)'; g.lineWidth = 2; g.stroke();
    g.fillStyle = C.accent; g.beginPath(); g.arc(-w / 2 + 24, 0, 6, 0, Math.PI * 2); g.fill();
    g.fillStyle = C.ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 10, 2);
  }
  g.restore();
}
function badge(api, txt, u = 1) {                                  // top-left pill: "SLOW-MO 4x"
  if (!txt || u <= 0) return;
  const g = api.ctx, fs = 46; g.font = '800 ' + fs + 'px ' + api.font; const w = g.measureText(txt).width + 80, h = fs + 34;
  const x = 50 + w / 2, y = api.safe.top.y0 + 150, s = 0.75 + 0.25 * api.ease.outBack(api.clamp(u));
  g.save(); g.globalAlpha = api.clamp(u * 3); g.translate(x, y); g.scale(s, s);
  const gr = g.createLinearGradient(-w / 2, 0, w / 2, 0); gr.addColorStop(0, '#ff5d8f'); gr.addColorStop(1, '#ff9f5d');
  g.shadowColor = 'rgba(255,93,143,0.45)'; g.shadowBlur = 20; g.shadowOffsetY = 6; g.fillStyle = gr; g.beginPath(); g.roundRect(-w / 2, -h / 2, w, h, h / 2); g.fill(); g.shadowColor = 'transparent';
  g.fillStyle = '#fff'; g.beginPath(); g.arc(-w / 2 + 34, 0, 9, 0, Math.PI * 2); g.fill();
  g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(txt, 16, 3); g.restore();
}
const cn = (api, i, word, fb) => cue(api, ((api.sc.cue || [])[i]) || word, fb);        // i-th cue word of the scene (field "cue" in the JSON, so each language names its own words)
const cue = (api, word, fb) => { const w = api.wordTime(word); return w === null || w === undefined ? fb : w; };
const sm01 = (api, x) => api.ease.inOut(api.clamp(x));

// ============================================================ OBJECT: pencil sharpener (replace for a new topic)
const R0 = 0.34, LB = 1.95, RO = 0.62, XB = 2.3;                  // bore radius at the mouth, bore length, outer radius, body length
const RP = 0.25, RG = 0.04, LP = 3.4, GAP = 0.55, GAM = 0.15;     // pencil radius, graphite radius, pencil length, slot half-angle, blade lean
const X0 = -1.15, AX = 0.8;                                       // rig position: body spans x -1.15..1.15, axis at height 0.8
const Rb = (x) => R0 * (1 - x / LB);                              // bore radius at depth x
const xAt = (r) => LB * (1 - r / R0);                             // depth where the bore radius is r
const XSTOP = xAt(RP / 0.985);                                    // a blunt pencil stops here
const K = {};
const profile = () => {                                           // (radius, axial) of the solid body, from the bore apex round to the back
  const P = [[0, LB], [R0 * (1 - 0.026 / LB), 0.026], [R0 + 0.002, 0], [0.46, 0], [0.575, 0.012], [0.612, 0.05], [0.62, 0.09], [0.62, 1.08], [0.632, 1.11], [0.636, 1.15], [0.632, 1.19], [0.62, 1.22], [0.62, LB]];
  for (let k = 1; k <= 10; k++) { const a = k / 10 * Math.PI / 2; P.push([RO * Math.cos(a), LB + 0.35 * Math.sin(a)]); }
  return P;
};
function capGeo(P, phi, outSign) {                                // flat face of the slot wall at angle phi, normal pointing out of the material
  const contour = P.map(p => new T.Vector2(p[0], p[1])), tri = T.ShapeUtils.triangulateShape(contour, []), pos = [], idx = [];
  P.forEach(p => pos.push(p[1], -p[0] * Math.sin(phi), p[0] * Math.cos(phi))); tri.forEach(f => idx.push(f[0], f[1], f[2]));
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
  const want = V(0, -Math.cos(phi), -Math.sin(phi)).multiplyScalar(outSign), n = new T.Vector3().fromBufferAttribute(g.attributes.normal, 0);
  if (n.dot(want) < 0) { for (let i = 0; i < idx.length; i += 3) { const t = idx[i + 1]; idx[i + 1] = idx[i + 2]; idx[i + 2] = t; } g.setIndex(idx); g.computeVertexNormals(); }
  return g;
}
function makeBodyHalf(P, mat) {                                   // the slotted barrel: a lathe sector plus two caps, all in rig space (axis = x)
  const g = new T.Group(), ph0 = 1.5 * Math.PI + GAP, ph1 = 3.5 * Math.PI - GAP;
  const lg = new T.LatheGeometry(P.map(p => new T.Vector2(p[0], p[1])), 96, ph0, ph1 - ph0); lg.rotateZ(-Math.PI / 2);
  g.add(new T.Mesh(lg, mat)); g.add(new T.Mesh(capGeo(P, ph0, -1), mat)); g.add(new T.Mesh(capGeo(P, ph1, +1), mat));
  g.children.forEach(m => { m.castShadow = true; m.receiveShadow = true; }); return g;
}
const cg = Math.cos(GAP), sg = Math.sin(GAP);
const Eg = (x) => V(x, 0.99 * Rb(x) * cg, -0.99 * Rb(x) * sg);    // blade edge line (on the bore, at the far slot edge)
function bladeFrame() {
  const gv = V(1, -0.99 * R0 / LB * cg, 0.99 * R0 / LB * sg).normalize();
  let dd = V(0, Math.cos(GAM), Math.sin(GAM)); dd.sub(gv.clone().multiplyScalar(dd.dot(gv))).normalize();
  let nn = new T.Vector3().crossVectors(gv, dd); if (nn.z < 0) nn.negate(); return { gv, dd, nn };
}
// pencil: eraser + ferrule (static) and a body whose profile is recomputed each frame so the tip really gets cut to the bore's cone
const PM = { seg: 40, nCyl: 6, nCone: 54 };
function makePencil(api) {
  K.pen = new T.Group(); K.penT = new T.Group(); K.pen.add(K.penT); K.pen.rotation.z = -Math.PI / 2;      // local +y = rig +x (tip first)
  const eras = [[0, 0], [0.15, 0.004], [0.215, 0.03], [0.245, 0.075], [0.25, 0.12], [0.25, 0.32]], ferr = [[0.25, 0.3], [0.262, 0.305], [0.262, 0.36], [0.255, 0.37], [0.255, 0.40], [0.262, 0.41], [0.262, 0.46], [0.255, 0.47], [0.255, 0.5], [0.262, 0.51], [0.262, 0.64], [0.25, 0.68]];
  const e = new T.Mesh(new T.LatheGeometry(eras.map(p => new T.Vector2(p[0], p[1])), 40), gloss(C.eraser, { roughness: 0.45, clearcoat: 0.3 })), f = new T.Mesh(new T.LatheGeometry(ferr.map(p => new T.Vector2(p[0], p[1])), 40), metal('#d9dee6', { roughness: 0.16 }));
  e.castShadow = f.castShadow = true; K.penT.add(e, f);
  const M = PM.nCyl + PM.nCone + 3, dummy = []; for (let j = 0; j < M; j++) dummy.push(new T.Vector2(0.2, j * 0.1));
  const g = new T.LatheGeometry(dummy, PM.seg); g.setAttribute('color', new T.BufferAttribute(new Float32Array(g.attributes.position.count * 3), 3));
  const c = document.createElement('canvas'); c.width = 256; c.height = 512; const cx = c.getContext('2d'); cx.fillStyle = '#fff'; cx.fillRect(0, 0, 256, 512);
  cx.fillStyle = 'rgba(120,80,0,0.28)'; for (let k = 0; k < 6; k++) cx.fillRect(k * 256 / 6 - 2, 0, 4, 512);
  cx.save(); cx.translate(128, 330); cx.rotate(-Math.PI / 2); cx.fillStyle = '#3a2a10'; cx.font = '800 54px sans-serif'; cx.textAlign = 'center'; cx.fillText('HB  •  2', 0, 18); cx.restore();
  const tex = new T.CanvasTexture(c); tex.colorSpace = T.SRGBColorSpace; tex.wrapS = T.RepeatWrapping; tex.anisotropy = 4;
  K.penBody = new T.Mesh(g, gloss('#ffffff', { vertexColors: true, map: tex, roughness: 0.22, clearcoat: 0.8 })); K.penBody.castShadow = true; K.penBody.frustumCulled = false; K.penT.add(K.penBody); K.penM = M;
  K.cPaint = new T.Color(C.paint); K.cWood = new T.Color(C.wood); K.cGr = new T.Color(C.graphite);
  K.pen.castShadow = true; return K.pen;
}
function pencilState(xTip, Rtip, twist, xShape = xTip) {                         // pose the pencil (tip at rig x = xTip) and rebuild the body profile for tip radius Rtip
  const M = K.penM, g = K.penBody.geometry, pos = g.attributes.position, nor = g.attributes.normal, uv = g.attributes.uv, col = g.attributes.color, ys = [], rr = [];
  const yc = LP - 1.8;
  for (let k = 0; k < PM.nCyl; k++) ys.push(0.68 + (yc - 0.68) * k / PM.nCyl);
  for (let k = 0; k < PM.nCone; k++) ys.push(yc + (LP - yc) * k / (PM.nCone - 1));
  ys.forEach(y => { const x = xShape - (LP - y); rr.push(Math.max(Rtip, Math.min(RP, 0.985 * Rb(x)))); });
  const n = ys.length, Rr = [], Yy = [], Nr = [], Ny = [], Ck = [];
  for (let j = 0; j < n; j++) {
    const a = Math.max(0, j - 1), b = Math.min(n - 1, j + 1), tr = rr[b] - rr[a], ty = ys[b] - ys[a], L = Math.hypot(tr, ty) || 1;
    Rr.push(rr[j]); Yy.push(ys[j]); Nr.push(ty / L); Ny.push(-tr / L); Ck.push(rr[j] >= RP - 0.001 ? K.cPaint : (rr[j] > 0.075 ? K.cWood : K.cGr));
  }
  const rt = rr[n - 1];
  Rr.push(rt, rt * 0.5, 0); Yy.push(LP, LP, LP); Nr.push(0, 0, 0); Ny.push(1, 1, 1); Ck.push(K.cWood, K.cWood, K.cGr);
  for (let i = 0; i <= PM.seg; i++) {
    const ph = i / PM.seg * Math.PI * 2, s = Math.sin(ph), c = Math.cos(ph);
    for (let j = 0; j < M; j++) {
      const k = i * M + j; pos.setXYZ(k, Rr[j] * s, Yy[j], Rr[j] * c); nor.setXYZ(k, Nr[j] * s, Ny[j], Nr[j] * c); uv.setXY(k, i / PM.seg, Yy[j] / LP); col.setXYZ(k, Ck[j].r, Ck[j].g, Ck[j].b);
    }
  }
  pos.needsUpdate = nor.needsUpdate = uv.needsUpdate = col.needsUpdate = true;
  K.pen.position.set(xTip - LP, 0, 0); K.penT.rotation.y = twist;
}
const rtipOf = (p) => api2.lerp(RP, RG, p);                         // tip radius for progress p (0 blunt .. 1 sharp)
let api2 = null;
const xTipOf = (p) => xAt(rtipOf(p) / 0.985);
// the shaving: a flat strip as wide as the cut cone, peeling along the blade then curling toward the camera (checked not to touch the body)
const RB = { nx: 8, ns: 150, Lmax: 2.6, k0: 0.5, k1: 1.0 };
function makeRibbon() {
  const g = new T.BufferGeometry(), N = (RB.nx + 1) * (RB.ns + 1), idx = [];
  g.setAttribute('position', new T.BufferAttribute(new Float32Array(N * 3), 3));
  for (let k = 0; k < RB.nx; k++) for (let i = 0; i < RB.ns; i++) { const a = k * (RB.ns + 1) + i, b = a + 1, c = a + RB.ns + 1, d = c + 1; idx.push(a, b, c, b, d, c); }
  g.setIndex(idx); const ds = RB.Lmax / RB.ns; K.ra = [0]; K.rb = [0]; let a = 0, b = 0;
  for (let i = 0; i < RB.ns; i++) { const s = i * ds, th = RB.k0 * s + 0.5 * RB.k1 * s * s; a += Math.cos(th) * ds; b += Math.sin(th) * ds; K.ra.push(a); K.rb.push(b); }
  K.ribbon = new T.Mesh(g, gloss(C.ribbon, { side: T.DoubleSide, roughness: 0.4, clearcoat: 0.3 })); K.ribbon.castShadow = true; K.ribbon.frustumCulled = false; return K.ribbon;
}
function ribbonState(xTip, Lr) {                                  // wedge-shaped strip: as wide as the cut cone at the blade, narrowing along its length like a real shaving
  const w = xTip - XSTOP, ok = w > 0.02 && Lr > 0.05; K.ribbon.visible = ok; if (!ok) return;
  const pos = K.ribbon.geometry.attributes.position, ds = RB.Lmax / RB.ns, F = K.frame;
  for (let i = 0; i <= RB.ns; i++) {
    const s = Math.min(i * ds, Lr, RB.Lmax), q = s / ds, i0 = Math.min(RB.ns - 1, Math.floor(q)), f = q - i0, a = K.ra[i0] + (K.ra[i0 + 1] - K.ra[i0]) * f, b = K.rb[i0] + (K.rb[i0 + 1] - K.rb[i0]) * f;
    const fr = 0.78 * (1 - 0.8 * s / RB.Lmax);
    for (let k = 0; k <= RB.nx; k++) {
      const e = Eg(xTip - w * fr * (1 - k / RB.nx));
      pos.setXYZ(k * (RB.ns + 1) + i, e.x + F.nn.x * (0.006 + b) + F.dd.x * a, e.y + F.nn.y * (0.006 + b) + F.dd.y * a, e.z + F.nn.z * (0.006 + b) + F.dd.z * a);
    }
  }
  pos.needsUpdate = true; K.ribbon.geometry.computeVertexNormals();
}
// crumbs: wood chips and graphite specks tossed out of the slot, one bounce on the floor, then they rest (deterministic: a function of time since spawn)
const NCR = 44, GRAV = 5.0;
function crumbPos(c, tau) {
  const x0 = X0 + c.x, y0 = AX + 0.7, z0 = c.z, g = GRAV;
  const t1 = (c.vy + Math.sqrt(c.vy * c.vy + 2 * g * (y0 - c.rad))) / g;
  if (tau <= t1) return [x0 + c.vx * tau, y0 + c.vy * tau - 0.5 * g * tau * tau, z0 + c.vz * tau];
  const x1 = x0 + c.vx * t1, z1 = z0 + c.vz * t1, v2 = (g * t1 - c.vy) * c.bnc, t2 = 2 * v2 / g, u = Math.min(tau - t1, t2);
  return [x1 + c.vx * 0.5 * u, c.rad + v2 * u - 0.5 * g * u * u, z1 + c.vz * 0.4 * u];
}
function crumbsState(run, t0, rate) {
  const dm = K.dm;
  for (let i = 0; i < NCR; i++) {
    const c = K.cr[i], tau = run - t0 - i / rate;
    if (tau < 0) { dm.position.set(0, -9, 0); dm.scale.set(0, 0, 0); } else { const p = crumbPos(c, tau); dm.position.set(p[0], p[1], p[2]); dm.scale.setScalar(c.rad); }
    dm.updateMatrix(); K.crumbs.setMatrixAt(i, dm.matrix);
  }
  K.crumbs.instanceMatrix.needsUpdate = true;
}

// ============================================================ WORLD (built once)
export function khoiTao(api) {
  T = api.THREE; api2 = api;
  scene = new T.Scene(); cam = new T.PerspectiveCamera(40, api.W / api.H, 0.05, 200);
  api.renderer.shadowMap.enabled = true; api.renderer.shadowMap.type = T.PCFSoftShadowMap; api.renderer.localClippingEnabled = true;
  api.renderer.toneMapping = T.NeutralToneMapping; api.renderer.toneMappingExposure = 1.0;
  scene.add(new T.HemisphereLight(0xffffff, 0xdfe6f2, 0.95));
  sunL = new T.DirectionalLight(0xffffff, 2.3); sunL.position.set(-3, 7, 4.5); sunL.castShadow = true; sunL.shadow.mapSize.set(2048, 2048);
  const sc = sunL.shadow.camera; sc.left = sc.bottom = -4.5; sc.right = sc.top = 4.5; sc.near = 1; sc.far = 20; sunL.shadow.radius = 6; sunL.shadow.bias = -0.0004; scene.add(sunL, sunL.target);
  const rim = new T.DirectionalLight(0xdfeeff, 1.1); rim.position.set(4, 3, -4); scene.add(rim);
  makeEnv(api); makeStudio(api);
  hero = new T.Group(); scene.add(hero);
  K.pA = new T.Plane(V(0, 0, -1), 10); K.pB = new T.Plane(V(0, 0, 1), 10);   // far half keeps z <= c, near half keeps z >= c
  // pedestal: a glossy white block the barrel rests on (touching along one line)
  const ps = new T.Shape(), pw = 1.0, pd = 0.45, pr = 0.16; ps.moveTo(-pw + pr, -pd); ps.lineTo(pw - pr, -pd); ps.quadraticCurveTo(pw, -pd, pw, -pd + pr); ps.lineTo(pw, pd - pr); ps.quadraticCurveTo(pw, pd, pw - pr, pd); ps.lineTo(-pw + pr, pd); ps.quadraticCurveTo(-pw, pd, -pw, pd - pr); ps.lineTo(-pw, -pd + pr); ps.quadraticCurveTo(-pw, -pd, -pw + pr, -pd);
  const pg = new T.ExtrudeGeometry(ps, { depth: 0.14, bevelEnabled: true, bevelThickness: 0.02, bevelSize: 0.02, bevelSegments: 3, curveSegments: 10 }); pg.rotateX(-Math.PI / 2);
  K.ped = new T.Mesh(pg, gloss(C.ped, { roughness: 0.18 })); K.ped.position.set(0, 0.0, 0); K.ped.castShadow = K.ped.receiveShadow = true; hero.add(K.ped);
  rig = new T.Group(); rig.position.set(X0, AX, 0); hero.add(rig);
  const P = profile(); K.P = P;
  K.far = makeBodyHalf(P, cutMat(C.body, K.pA)); K.near = makeBodyHalf(P, cutMat(C.body, K.pB)); rig.add(K.far, K.near);
  // blade (steel plate on the far slot edge) and its screw
  K.frame = bladeFrame(); const F = K.frame, th = 0.025, bl = 1.3, bw = 0.34, xm = 1.1;
  K.blade = new T.Group(); const bm = new T.Mesh(new T.BoxGeometry(bl, bw, th), metal(C.steel, { roughness: 0.14 })); bm.castShadow = true;
  bm.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(F.gv, F.dd, F.nn)); bm.position.copy(Eg(xm)).addScaledVector(F.dd, bw / 2).addScaledVector(F.nn, -th / 2); K.blade.add(bm); rig.add(K.blade);
  // screw on the near-top of the barrel (seen from the camera). Two copies: A (clipped by the far-half plane, lives in the rig) and B (clipped by the near-half plane, rides with the near half)
  const phiS = 1.5 * Math.PI + GAP + 0.35, uS = V(0, -Math.sin(phiS), Math.cos(phiS)); K.uS = uS;
  const mkScrew = (plane) => { const g = new T.Group(), hm = metal('#e3e8ee', { roughness: 0.18, clippingPlanes: [plane], clipShadows: true }), gm = metal('#6b7482', { roughness: 0.4, clippingPlanes: [plane], clipShadows: true });
    const sh = new T.Mesh(new T.CylinderGeometry(0.075, 0.075, 0.04, 28), hm), sl = new T.Mesh(new T.BoxGeometry(0.12, 0.012, 0.02), gm); sl.position.y = 0.02; sh.castShadow = true; g.add(sh, sl);
    g.quaternion.setFromUnitVectors(V(0, 1, 0), uS); g.position.set(0.95, 0, 0).addScaledVector(uS, RO + 0.018); g.userData.q = g.quaternion.clone(); g.userData.p = g.position.clone(); return g; };
  K.screw = mkScrew(K.pA); K.screwRoot = new T.Group(); rig.add(K.screwRoot); K.screwRoot.add(K.screw);
  K.screwB = mkScrew(K.pB); K.near.add(K.screwB);
  rig.add(makePencil(api)); rig.add(makeRibbon());
  K.cr = Array.from({ length: NCR }, (_, i) => { const r = api.rng('crumb' + i); return { x: 0.55 + r() * 1.0, z: (r() - 0.5) * 0.2, vx: (r() - 0.5) * 0.5, vy: 0.3 + r() * 0.8, vz: 1.3 + r() * 0.9, rad: 0.014 + r() * 0.014, bnc: 0.3 + r() * 0.15 }; });
  K.crumbs = new T.InstancedMesh(new T.SphereGeometry(1, 8, 6), new T.MeshStandardMaterial({ color: '#ffffff', roughness: 0.6 }), NCR); K.crumbs.frustumCulled = false; K.crumbs.castShadow = true;
  K.dm = new T.Object3D(); K.cr.forEach((c, i) => K.crumbs.setColorAt(i, new T.Color(i % 4 === 0 ? C.graphite : C.wood))); hero.add(K.crumbs);
}

// ============================================================ SHOTS (edit these for a new topic)
const REL = (api) => api.sc.labels || [];
function resetAll() {
  K.pA.constant = 10; K.pB.constant = 10; K.near.visible = false; K.near.position.set(0, 0, 0);
  K.blade.position.set(0, 0, 0); K.blade.rotation.set(0, 0, 0); K.far.position.set(0, 0, 0); K.far.rotation.set(0, 0, 0); K.near.rotation.set(0, 0, 0);
  K.screwRoot.position.set(0, 0, 0); K.screwRoot.rotation.set(0, 0, 0); K.screw.quaternion.copy(K.screw.userData.q); K.screw.position.copy(K.screw.userData.p);
  K.ribbon.visible = false; K.pen.visible = false; rig.position.set(X0, AX, 0); crumbsState(-1, 0, 1);
}
function twistOf(run) { return -run * 6.0; }
const SUBJ = [];
const SHOTS = {
  // 1. hook: the glossy sharpener turns a pencil; one thin curl of wood peels out of the slot
  hook_peel(tc, api) {
    const p = api.lerp(0.18, 0.6, sm01(api, tc / api.dur));
    K.pen.visible = true; pencilState(xTipOf(p), rtipOf(p), twistOf(tc));
    ribbonState(xTipOf(p), RB.Lmax * api.ease.out(api.clamp((p - 0.15) / 0.5))); crumbsState(tc, 0.8, 5);
    camAt(api, [-4.5, 2.3, 4.0], [-3.7, 2.0, 4.9], [0.2, 1.15, 0], [0.3, 1.2, 0], tc / api.dur);
    SUBJ.push(K.far);
  },
  // 2. the three parts slide into place (body drops, blade glides in, screw spins down)
  parts_assemble(tc, api) {
    const L = REL(api), tcn = cn(api, 0, 'cone', 1.2), tb = cn(api, 1, 'steel', 3.0), ts = cn(api, 2, 'tiny', 4.6);
    const e0 = api.ease.outBack(api.clamp((tc - 0.2) / 1.2)), eb = api.ease.outBack(api.clamp((tc - (tb - 1.0)) / 1.1)), es = api.ease.outBack(api.clamp((tc - (ts - 0.9)) / 1.0));
    K.far.position.set(0, 1.5 * (1 - e0), 0);
    K.blade.position.set(-0.3 * (1 - eb), (1.15 + 0.06 * Math.sin(tc * 2.4)) * (1 - eb), 0.8 * (1 - eb)); K.blade.rotation.set((0.9 + 0.25 * Math.sin(tc * 1.7)) * (1 - eb), 0, 0.4 * (1 - eb));
    K.screwRoot.position.set(0, (1.4 + 0.05 * Math.sin(tc * 2.1)) * (1 - es), 0); K.screw.quaternion.copy(K.screw.userData.q).multiply(new T.Quaternion().setFromAxisAngle(V(0, 1, 0), (-12 + 1.8 * tc) * (1 - es)));
    const az = api.lerp(0.55, -0.35, sm01(api, tc / api.dur));
    cam.position.set(Math.sin(az) * 6.4, 2.4, Math.cos(az) * 6.4); cam.lookAt(0, 0.95, 0); cam.updateMatrixWorld();
    const W3 = (v) => v.clone().add(rig.position);
    tag(api, L[0], W3(V(0.15, -0.05, 0.0)), -170, -430, (tc - tcn) / 0.5);
    tag(api, L[1], W3(Eg(1.2).add(K.frame.dd.clone().multiplyScalar(0.2)).add(K.blade.position)), 90, -470, (tc - tb) / 0.5);
    tag(api, L[2], W3(K.screw.userData.p.clone().add(K.screwRoot.position)), 110, -320, (tc - ts) / 0.5);
    SUBJ.push(K.far);
  },
  // 3. the near half of the body slides away: a clean slice shows the cone-shaped hole
  slice_open(tc, api) {
    const L = REL(api), t0 = cn(api, 0, 'slice', 0.4), e = sm01(api, (tc - t0) / 1.6), tw = cn(api, 1, 'wide', 3.0), tn = cn(api, 2, 'narrow', 4.6);
    K.near.visible = tc < t0 + 1.7; const dz = 1.6 * e, dy = 2.4 * e * e;
    K.pA.constant = 0; K.pB.constant = -dz; K.pB.normal.set(0, 0, 1); K.near.position.set(0, dy, dz);
    camAt(api, [1.2, 2.6, 6.6], [-0.1, 2.1, 5.7], [0.0, 1.0, 0], [0.0, 1.05, 0], tc / api.dur);
    tag(api, L[0], V(X0 + 0.04, AX + 0.12, -0.02), -150, -330, (tc - tw) / 0.5);
    tag(api, L[1], V(X0 + 1.75, AX + 0.03, -0.02), -40, -380, (tc - tn) / 0.5);
    SUBJ.push(K.far);
  },
  // 4. in the cut-away view the pencil slides in until the cone holds it, with the angled blade waiting on its side
  pencil_in(tc, api) {
    const L = REL(api), ta = cn(api, 0, 'angled', 4.2);
    K.pA.constant = 0; K.near.visible = false;
    const approach = sm01(api, tc / 2.6), x = api.lerp(-2.4, XSTOP, approach), run = Math.max(0, tc - 2.6), p = 0.02 * api.clamp(run / 1.5);
    K.pen.visible = true; pencilState(tc < 2.6 ? x : xTipOf(p), tc < 2.6 ? RP : rtipOf(p), twistOf(Math.max(0, tc - 1.5)));
    camAt(api, [-4.0, 2.1, 4.8], [-2.6, 1.9, 5.4], [-0.5, 1.0, 0], [-0.1, 1.1, 0], tc / api.dur);
    tag(api, L[0], V(X0 + 1.2, AX + Eg(1.2).y + 0.18, Eg(1.2).z + 0.02), -40, -420, (tc - ta) / 0.5);
    // (macro / pencil shot: framing checked by eye, no subject box for the checker)
  },
  // 5. slow motion on the cut: the blade peels the wood, the curl grows, grains fly (4x then 16x slower)
  slow_peel(tc, api) {
    const L = REL(api), t1 = 1.2, t2 = 3.6, run = tc < t1 ? tc : tc < t2 ? t1 + (tc - t1) / 4 : t1 + (t2 - t1) / 4 + (tc - t2) / 16;
    K.pA.constant = 0; K.near.visible = false;
    const p = api.lerp(0.45, 0.85, api.clamp(run / 2.2));
    K.pen.visible = true; pencilState(xTipOf(p), rtipOf(p), twistOf(run * 1.6));
    ribbonState(xTipOf(p), RB.Lmax * api.ease.out(api.clamp((p - 0.1) / 0.8))); crumbsState(run * 1.3, -0.4, 5);
    camAt(api, [-2.2, 2.1, 3.5], [-1.1, 1.9, 3.9], [-0.05, 1.2, 0], [-0.1, 1.2, 0], tc / api.dur);
    badge(api, tc < t2 ? L[0] : L[1], (tc - t1 + 0.1) / 0.3);
    tag(api, L[2], V(X0 + 1.0, AX + 0.95, 0.5), 130, -300, (tc - 4.4) / 0.5);
    // (macro / pencil shot: framing checked by eye, no subject box for the checker)
  },
  // 6. payoff: the body closes, the pencil slides out razor sharp, grains rest on the floor
  sharp_payoff(tc, api) {
    const L = REL(api), tg = cn(api, 0, 'graphite', 3.6), cl = sm01(api, tc / 1.2);
    const dz = 1.6 * (1 - cl), dy = 2.4 * (1 - cl) * (1 - cl);
    if (cl < 0.999) { K.near.visible = true; K.pA.constant = 0; K.pB.constant = -dz; K.near.position.set(0, dy, dz); } else { K.pA.constant = 10; K.near.visible = false; }
    const out = sm01(api, (tc - 1.2) / 1.6), x = api.lerp(xTipOf(1), -0.95, out), tw = twistOf(tc * 0.7);
    K.pen.visible = true; pencilState(x, rtipOf(1), tw, xTipOf(1)); ribbonState(xTipOf(1), RB.Lmax * 0.95); crumbsState(99, 0, 5);
    camAt(api, [-2.6, 1.7, 5.0], [-2.0, 1.2, 3.1], [-1.9, 1.0, 0], [-1.85, 0.9, 0], tc / api.dur);
    tag(api, L[0], V(X0 + x, AX, 0.1), 40, -420, (tc - tg) / 0.5);
    // (macro / pencil shot: framing checked by eye, no subject box for the checker)
  },
};
const ORDER = ['hook_peel', 'parts_assemble', 'slice_open', 'pencil_in', 'slow_peel', 'sharp_payoff'];

// ============================================================ every frame
export function ve(t, api) {
  const name = api.sc.shot || ORDER[api.canh % ORDER.length], f = SHOTS[name];
  if (!f) throw new Error('unknown shot "' + name + '". Shots in this file: ' + Object.keys(SHOTS).join(', '));
  hero.updateMatrixWorld(true); SUBJ.length = 0; resetAll(); f(api.tCanh, api);
  sunL.target.position.set(0, 0.5, 0); sunL.target.updateMatrixWorld();
  renderStudio(api);
}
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
