// Dựng bối cảnh TỪ ĐẶC TẢ CẢNH (scene-spec.json): cây nút (box, cyl, cone, sph, empty) + vật liệu theo tên, đơn vị mét, trục Y lên (Three.js), xoay bằng quaternion [x,y,z,w].
// Đây là cách skill đọc đúng cùng cảnh với bản Blender: cùng vật thể, cùng vị trí, cùng màu. Nhân vật robot trong đặc tả (cây nút Robot...) bị bỏ qua: skill dùng robot riêng (nhan-vat.js) để robot làm được mọi hành động.
// Scene-spec loader: node tree + materials by name, metres, Y up, quaternion [x,y,z,w]. The robot subtree is skipped (the skill's own rig is used).
import { taoDungCu, hopTron } from './hinh.js';

export function taoSanGo(THREE) {
  const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };
  const cv = document.createElement('canvas'); cv.width = 512; cv.height = 512; const x = cv.getContext('2d'), w = 512, h = 512;
  x.fillStyle = '#c98a5a'; x.fillRect(0, 0, w, h);
  const hang = 8;
  for (let i = 0; i < hang; i++) {
    x.fillStyle = ['#cf9460', '#c4875a', '#d09a68', '#bf8052'][i % 4]; x.fillRect(0, i * (h / hang), w, h / hang);
    x.fillStyle = 'rgba(70,40,22,.8)'; x.fillRect(0, i * (h / hang), w, 3);
    const off = hash(i * 7.3) * 380; x.fillRect(off, i * (h / hang), 3, h / hang);
    for (let k = 0; k < 6; k++) { x.fillStyle = 'rgba(80,45,25,.12)'; x.fillRect(hash(i * 11 + k) * w, i * (h / hang) + 8 + hash(i + k * 5) * 40, 60 + hash(k + i) * 120, 2); }
  }
  const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(5, 4); return t;
}

export function taoTuSpec(THREE, sty, spec, opts = {}) {
  const g = new THREE.Group(), d = taoDungCu(THREE, sty), poly = d.poly;
  g.userData = { update: () => {}, kinh: [], neo: { giua: [0, 0, 0], ben_trai: [-3.3, 0, 0], ben_phai: [2.6, 0, 0], truoc_sofa: [-1.0, 0, -1.2], canh_cua_so: [1.9, 0, -2.4], canh_ke_sach: [-4.5, 0, -2.2] }, denNgu: null, tu_spec: true };
  const hex = h => parseInt(String(h).replace('#', ''), 16);
  const mats = {};
  const doBasic = new Set(['SunDisc', 'Skyline']);
  for (const [ten, m] of Object.entries(spec.materials || {})) {
    if (doBasic.has(ten)) { mats[ten] = new THREE.MeshBasicMaterial({ color: hex(m.emission || m.color), toneMapped: false, fog: false }); continue; }
    const o = { roughness: m.roughness === undefined ? 0.8 : m.roughness, metalness: m.metallic || 0 };
    if (m.procedural === 'floor_wood') { o.map = taoSanGo(THREE); mats[ten] = d.mat(0xffffff, o); continue; }
    if (ten === 'Ceil') { o.emissive = hex(m.color); o.emissiveIntensity = 0.5; }     // trần nhà ở xa đèn: tự sáng nhẹ để không tối bệt
    if (m.emission) { o.emissive = hex(m.emission); o.emissiveIntensity = Math.min(1.1, 0.25 + 0.2 * (m.emission_strength || 1)); }
    mats[ten] = d.mat(hex(m.color), o);
    if (ten === 'LampShade') mats[ten].side = THREE.DoubleSide;
  }
  const nodes = spec.nodes || [];
  const byName = {}; nodes.forEach(n => { byName[n.name] = n; });
  const laRobot = n => { let p = n; for (let i = 0; i < 12 && p; i++) { if (p.name === 'Robot') return true; p = p.parent ? byName[p.parent] : null; } return false; };
  const obj = {};
  for (const n of nodes) {
    if (laRobot(n)) continue;
    const dm = n.dims; let m = null;
    if (n.kind === 'empty') m = new THREE.Group();
    else {
      const mat = mats[n.material] || d.mat(0xcccccc);
      let geo;
      if (n.kind === 'box') geo = hopTron(THREE, dm[0], dm[1], dm[2], n.bevel || 0, poly ? 1 : (n.bevel ? 4 : 0));
      else if (n.kind === 'cyl') geo = new THREE.CylinderGeometry(dm.radius, dm.radius, dm.height, poly ? 8 : (dm.segments || 28));
      else if (n.kind === 'cone') geo = new THREE.CylinderGeometry(dm.radius_top === undefined ? 0 : dm.radius_top, dm.radius, dm.height, poly ? 8 : (dm.segments || 28));
      else if (n.kind === 'sph') { geo = poly ? new THREE.IcosahedronGeometry(1, 1) : new THREE.SphereGeometry(1, 24, 16); }
      else continue;
      m = new THREE.Mesh(geo, mat);
      if (n.kind === 'sph') m.scale.set(dm.radii[0], dm.radii[1], dm.radii[2]);
      m.castShadow = n.cast_shadow !== false && !(mat.isMeshBasicMaterial); m.receiveShadow = !(mat.isMeshBasicMaterial);
      if (n.visible_camera === false) m.visible = false;
    }
    m.name = n.name; m.position.set(n.pos[0], n.pos[1], n.pos[2]); if (n.quat) m.quaternion.set(n.quat[0], n.quat[1], n.quat[2], n.quat[3]);
    obj[n.name] = m;
    if (n.name === 'LampShade') g.userData.denMu = m;
  }
  for (const n of nodes) { const m = obj[n.name]; if (!m) continue; (n.parent && obj[n.parent] ? obj[n.parent] : g).add(m); }
  // bầu trời hoàng hôn (vòm theo độ cao): 0 #FFD27A, 0.45 #FF8F4A, 1 #B0629A
  const cv = document.createElement('canvas'); cv.width = 4; cv.height = 256; const x = cv.getContext('2d');
  const gr = x.createLinearGradient(0, 256, 0, 0); gr.addColorStop(0, '#FFD27A'); gr.addColorStop(0.45, '#FF8F4A'); gr.addColorStop(1, '#B0629A'); x.fillStyle = gr; x.fillRect(0, 0, 4, 256);
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace;
  const dome = new THREE.Mesh(new THREE.SphereGeometry(120, 24, 16, 0, Math.PI * 2, 0, Math.PI / 2 + 0.3), new THREE.MeshBasicMaterial({ map: tex, side: THREE.BackSide, toneMapped: false, depthWrite: false, fog: false }));
  dome.renderOrder = -10; dome.userData.xa = true; g.add(dome);
  // đèn sàn (điểm sáng ấm)
  const lamp = (spec.lights || []).find(l => l.name === 'LampLight');
  if (lamp) { const pl = new THREE.PointLight(hex('#' + [lamp.color[0], lamp.color[1], lamp.color[2]].map(v => Math.round(v * 255).toString(16).padStart(2, '0')).join('')), 2.4, 6, 1.6); pl.position.set(lamp.pos[0], lamp.pos[1], lamp.pos[2] + 0.15); g.add(pl); g.userData.denNgu = [pl, mats.LampShade]; }
  const so = spec.scenes && spec.scenes['CB-1'];
  g.userData.camera_mac_dinh = spec.camera;
  void so;
  return g;
}
