// Máy người que: đọc kịch bản JSON (đã chuẩn hoá bởi render.py), dựng cảnh Three.js, vẽ ĐÚNG khung tại thời điểm t (giây) qua window.veKhung(t).
// Không dùng đồng hồ thật, không requestAnimationFrame: mọi thứ là hàm của t nên render tất định.
import * as THREE from './three.module.js';
import { NguoiQue } from './que.js';
import { taoBoiCanh, ANH_SANG } from './boi-canh.js';

const W = 1080, H = 1920, VH = 1480;          // VH = chiều cao vùng cảnh 3D; phần còn lại (440 px) là dải phụ đề
const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const rad = d => d * Math.PI / 180;

const url = new URL(location.href);
const kbUrl = url.searchParams.get('kb') || 'kb.json';

const cv = document.getElementById('c3d');
const renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
cv.addEventListener('webglcontextlost', () => { window._glLostN = (window._glLostN || 0) + 1; });   // render.py counts these: a frame drawn across a loss is redone
renderer.setPixelRatio(1);
renderer.setSize(W, VH, false);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;

const FOV = 38;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(FOV, W / VH, 0.1, 90);
const hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 1);
scene.add(hemi);
const sun = new THREE.DirectionalLight(0xffffff, 2);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.radius = 5; sun.shadow.blurSamples = 16;
sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
const sc = sun.shadow.camera; sc.left = -6; sc.right = 6; sc.top = 6; sc.bottom = -6; sc.near = 0.5; sc.far = 34;
scene.add(sun); scene.add(sun.target);
// đèn phụ không đổ bóng, màu bù với đèn chính (ấm - lạnh) cho cảnh có chiều sâu
const fill = new THREE.DirectionalLight(0x9ab4ff, 0.5);
scene.add(fill); scene.add(fill.target);

const el = id => document.getElementById(id);
const elLuc = el('luc');
const elHook = el('hook'), elNhan = el('nhan'), elPD = el('phude'), elDai = el('dai'), elTien = el('tien'), elDip = el('dip');

let kb = null, canh = [], tong = 0;
const gradCache = {};
function nenGradient(a, b) {
  const k = a + '_' + b;
  if (gradCache[k]) return gradCache[k];
  const c = document.createElement('canvas'); c.width = 4; c.height = 256;
  const x = c.getContext('2d'); const g = x.createLinearGradient(0, 0, 0, 256);
  g.addColorStop(0, '#' + a.toString(16).padStart(6, '0')); g.addColorStop(1, '#' + b.toString(16).padStart(6, '0'));
  x.fillStyle = g; x.fillRect(0, 0, 4, 256);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; gradCache[k] = t; return t;
}
const toRgb = (hex, k) => `rgb(${Math.round(((hex >> 16) & 255) * k)},${Math.round(((hex >> 8) & 255) * k)},${Math.round((hex & 255) * k)})`;

// ---------------------------------------------------------------- dựng kịch bản
function giaiViTri(v, neo) {
  if (typeof v === 'string') { const p = neo[v]; if (!p) throw new Error('Điểm neo không có: ' + v + ' (có: ' + Object.keys(neo).join(', ') + ')'); return p.slice(); }
  if (v && !Array.isArray(v) && v.neo) { const p = neo[v.neo]; if (!p) throw new Error('Điểm neo không có: ' + v.neo); const d = v.dich || [0, 0, 0]; return [p[0] + d[0], p[1] + d[1], p[2] + d[2]]; }
  return v;
}
async function khoiTao() {
  try { await Promise.all([900, 700, 400].map(w => document.fonts.load(w + ' 40px BeVietnamPro'))); } catch (e) { /* font hệ thống thay thế */ }
  const r = await fetch(kbUrl); kb = await r.json();
  const dan = kb.dan_nhan_vat || {};
  const BIEN_MAC_DINH = kb.ngon_ngu === 'en' ? ['PRODUCE', 'DRINKS', 'SWEETS'] : [undefined, undefined, undefined];
  let t0 = 0;
  kb.canh.forEach((c, i) => {
    const sc2 = { c, t0, t1: t0 + c.thoi_luong, i };
    const al = ANH_SANG[c.anh_sang || 'am_toi'] || ANH_SANG.am_toi;
    sc2.al = al;
    sc2.env = taoBoiCanh(THREE, c.boi_canh, { en: kb.ngon_ngu === 'en', dem: al.dem, vat: c.vat, bang_chu: c.bang_chu, bien_1: c.bien_1 || BIEN_MAC_DINH[0], bien_2: c.bien_2 || BIEN_MAC_DINH[1], bien_3: c.bien_3 || BIEN_MAC_DINH[2] });
    sc2.env.visible = false; scene.add(sc2.env);
    const neo = sc2.env.userData.neo || {};
    sc2.nv = (c.nhan_vat || []).map((n0, k) => {
      const n = Object.assign({ kieu: kb.kieu_nhan_vat }, dan[n0.id] || {}, n0);
      n.vi_tri = giaiViTri(n.vi_tri, neo);
      if (n.di_chuyen) n.di_chuyen = n.di_chuyen.map(d => Object.assign({}, d, { vi_tri: giaiViTri(d.vi_tri, neo) }));
      const q = new NguoiQue(THREE, n, i * 10 + k); q.group.visible = false; scene.add(q.group); return q;
    });
    sc2.band = toRgb(al.nen[1], 0.2);
    sc2.cum = c.cum || [];
    canh.push(sc2); t0 = sc2.t1;
  });
  tong = t0;
  window.tongThoiGian = tong;
  window.san_sang = true;
}

function chonCanh(t) {
  for (let i = 0; i < canh.length; i++) if (t < canh[i].t1) return canh[i];
  return canh[canh.length - 1];
}

function anhSang(sc2, ts, cx, cz) {
  const al = sc2.al;
  scene.background = nenGradient(al.nen[0], al.nen[1]);
  scene.fog = new THREE.Fog(al.mo[0], al.mo[1], al.mo[2]);
  hemi.color.setHex(al.hemi[0]); hemi.groundColor.setHex(al.hemi[1]); hemi.intensity = al.hemi[2];
  sun.color.setHex(al.mat); sun.intensity = al.cuong;
  const c = sc2.c;
  const dk = (c.den_tat !== undefined && ts >= c.den_tat);   // "tắt đèn" giữa cảnh
  if (dk) { hemi.intensity *= 0.55; sun.intensity *= 0.45; }
  sun.target.position.set(cx, 0, cz);
  sun.position.set(cx + al.vi[0], al.vi[1], cz + al.vi[2]);
  sun.target.updateMatrixWorld();
  fill.color.setHex(al.fill === undefined ? 0x9ab4ff : al.fill); fill.intensity = (al.fi === undefined ? 0.45 : al.fi) * (dk ? 0.6 : 1);
  fill.target.position.set(cx, 0.8, cz); fill.position.set(cx - al.vi[0] * 0.9, 2.2 + al.vi[1] * 0.3, cz + 4.5); fill.target.updateMatrixWorld();
  const env = sc2.env.userData;
  env.lua_tat = dk;
  for (const k of env.kinh) { k.emissive.setHex(al.kinh); k.emissiveIntensity = al.dem ? 1.1 : 0.9; }
  if (env.denNgu) { env.denNgu[0].intensity = (c.den_tat !== undefined && dk ? 0.0 : 1.6) * (al.den > 0 ? Math.max(0.35, al.den) : 0.0); env.denNgu[1].emissiveIntensity = (dk ? 0 : 1.6) * (al.den > 0 ? 1 : 0.15); }
  if (env.manHinh) env.manHinh.emissiveIntensity = al.dem ? 1.0 : 0.6;
}

// Camera TỰ KHUNG: nhân vật luôn lấp khung dọc, chân ở ~90% chiều cao vùng cảnh, đầu cách đỉnh ~ nhãn chữ lớn.
// Tham số tuỳ chọn trong "camera": goc (độ, số hoặc [đầu,cuối]), zoom (số hoặc [đầu,cuối]), tam [x,z] (ép tâm), can (mức cận cảnh: 1 = chuẩn, 0.8 = xa hơn), rung.
const lv = (v, u, d) => Array.isArray(v) ? lerp(v[0], v[1], u) : (v === undefined ? d : v);
function cameraTuDong(sc2, ts, cam) {
  let mn = 1e9, mx = -1e9, sz = 0, cao = 1.9;
  for (const n of sc2.nv) { const p = n.viTri(ts).p, e = n.ext || [-0.35, 0.35]; mn = Math.min(mn, p[0] + e[0]); mx = Math.max(mx, p[0] + e[1]); sz += p[2]; cao = Math.max(cao, n.cao || 1.9); }
  if (!sc2.nv.length) { mn = 0.5; mx = 1.5; sz = 0; }
  let cx = (mn + mx) / 2, cz = sc2.nv.length ? sz / sc2.nv.length : 0;
  if (cam.tam) { cx = cam.tam[0]; cz = cam.tam[1]; }
  const u = clamp(ts / sc2.c.thoi_luong, 0, 1), us = cam.tuyen_tinh ? u : sm(u);
  const zoom = lv(cam.zoom, us, 1), goc = rad(lv(cam.goc, us, 0));
  const asp = W / VH, tf = Math.tan(rad(FOV / 2));
  const hBase = 1.72 / (cam.can || 1) / (sc2.nv.some(n => n.kieu !== 'que-trang') ? 1.24 : 1);   // nhân vật đầu to: vào gần hơn một chút
  const hNeed = (mx - mn + 0.6) / (2 * asp);
  let h = Math.max(hBase, hNeed, (cao + 0.15) / 1.0 * 0.5) / zoom;
  h = Math.max(h, doDauToiThieu(sc2));            // chừa chỗ cho chữ lớn: đỉnh đầu (hoặc bàn tay giơ cao) luôn nằm DƯỚI chữ
  const hy = h * 0.80, d = h / tf;
  return { pos: [cx + d * Math.sin(goc), hy, cz + d * Math.cos(goc)], nhin: [cx, hy, cz], cx, cz, fov: FOV };
}
function cameraTay(sc2, ts, cam) {      // chế độ thủ công (khoa/quay) cho ai muốn tự đặt
  let pos, nhin, fov = FOV;
  if (cam.quay) {
    const q = cam.quay, u = sm(ts / sc2.c.thoi_luong), v = q.tuyen_tinh ? ts / sc2.c.thoi_luong : u;
    const g = lerp(q.goc[0], q.goc[1], v) * Math.PI / 180, tam = q.tam;
    const y = Array.isArray(q.y) ? lerp(q.y[0], q.y[1], v) : (q.y !== undefined ? q.y : tam[1] + 1);
    const r = Array.isArray(q.ban_kinh) ? lerp(q.ban_kinh[0], q.ban_kinh[1], v) : q.ban_kinh;
    pos = [tam[0] + r * Math.sin(g), y, tam[2] + r * Math.cos(g)]; nhin = tam.slice(); fov = q.fov || FOV;
  } else {
    const ks = cam.khoa.slice().sort((a, b) => a.t - b.t);
    let a = ks[0], b = ks[0];
    if (ts >= ks[ks.length - 1].t) { a = b = ks[ks.length - 1]; }
    else for (let i = 1; i < ks.length; i++) if (ts < ks[i].t) { a = ks[i - 1]; b = ks[i]; break; }
    const u = a === b ? 0 : sm((ts - a.t) / (b.t - a.t));
    pos = [0, 1, 2].map(i => lerp(a.pos[i], b.pos[i], u)); nhin = [0, 1, 2].map(i => lerp(a.nhin[i], b.nhin[i], u)); fov = lerp(a.fov || FOV, b.fov || FOV, u);
  }
  return { pos, nhin, cx: nhin[0], cz: nhin[2], fov };
}
// Chừa chỗ trống phía trên cho chữ lớn. Camera nhìn ngang tầm 0,8h nên chân nằm ở 90% chiều cao vùng cảnh, điểm cao Y (m) nằm ở (1,8h - Y)/(2h) tính từ đỉnh.
// Muốn điểm cao nhất của nhân vật nằm dưới đáy chữ (phân số fl) thì h >= Y / (1,8 - 2 fl). Y cố định theo cảnh (không nhảy khi tay giơ lên giữa chừng).
// Đáy của chữ lớn (px trên vùng cảnh 1480 px, tính cả viền), 0 nếu cảnh không có chữ lớn.
function dayChuLon(hk) {
  if (!hk || !hk.noi_dung) return 0;
  const ln = String(hk.noi_dung).split('\n'), mx = Math.max(...ln.map(q => q.length));
  const laHook = hk.kieu === 'hook';
  const fs = clamp(960 / (mx * 0.74), 70, laHook ? 150 : 124);
  return (laHook ? 70 : 80) + ln.length * fs * 1.02 + 24;
}
const GIO_CAO = ['gio_tay', 'gio_hai_tay', 'gio_bien', 'nhay'];
function doDauToiThieu(sc2) {
  if (sc2._doDau !== undefined) return sc2._doDau;
  const c = sc2.c, hk = c.chu_lon;
  let r = 0;
  if (hk && hk.noi_dung) {
    const day = dayChuLon(hk);
    const fl = day / VH + 0.02;
    let cap = 2.05, nam = false;
    for (const n of c.nhan_vat || []) for (const a of n.hanh_dong || []) { if (GIO_CAO.includes(a.kieu)) cap = Math.max(cap, 2.45); if (a.kieu === 'nam' || a.kieu === 'nga') nam = true; }
    if (!nam) r = cap / (1.8 - 2 * fl);
  }
  sc2._doDau = r; return r;
}

// Biển chữ trong cảnh (siêu thị): đoạn trục x mà tâm biển được nằm để nguyên vẹn trong khung suốt cảnh (lấy mẫu camera tự động theo thời gian).
function datBienTheoCamera(sc2, ts0) {
  const u = sc2.env.userData;
  if (!u.datBien) return;
  if (!sc2._bien) {
    const cam = sc2.c.camera || {};
    const asp = W / VH, tf = Math.tan(rad(FOV / 2));
    let L = -1e9, R = 1e9, an = false;
    const N = 24;
    for (let k = 0; k <= N; k++) {
      const ts = sc2.c.thoi_luong * k / N;
      sc2.nv.forEach(n => n.capNhat(ts, camera.position, sc2.al.tint, sc2.al.vi[0]));       // để hộp bao (ext, cao) đúng như lúc dựng thật (vd đẩy xe thì rộng hơn)
      const r = (cam.quay || cam.khoa) ? cameraTay(sc2, ts, cam) : cameraTuDong(sc2, ts, cam);
      const dz = r.pos[2] + 2.0;                                               // khoảng cách tới mặt biển (z = -2)
      const lam = dz / Math.max(1e-6, r.pos[2] - r.nhin[2]);
      const xc = r.pos[0] + (r.nhin[0] - r.pos[0]) * lam;                      // giữa khung ở độ sâu của biển
      const hw = tf * asp * dz * (r.fov === FOV ? 1 : Math.tan(rad(r.fov / 2)) / tf);
      L = Math.max(L, xc - hw + 0.55 + 0.15); R = Math.min(R, xc + hw - 0.55 - 0.15);
      // trong lúc chữ lớn đang hiện, biển (cao 3,0 đến 3,42 m) mà nằm sát hoặc dưới đáy chữ thì chữ đè biển: ẩn biển cả cảnh (không nhấp nháy)
      const hk = sc2.c.chu_lon, day = dayChuLon(hk);
      if (day && ts >= (hk.t0 || 0) && ts <= (hk.t1 || sc2.c.thoi_luong)) {
        const hy = r.pos[1], topPx = (0.5 - (3.46 - hy) / (2 * tf * dz)) * VH;
        if (topPx < day + 14) an = true;
      }
    }
    if (L > R) { const m = (L + R) / 2; L = R = m; }
    sc2.nv.forEach(n => n.capNhat(ts0, camera.position, sc2.al.tint, sc2.al.vi[0]));       // trả nhân vật về đúng thời điểm khung đang vẽ
    sc2._bien = [L, R, an];
  }
  u.datBien(sc2._bien[0], sc2._bien[1], sc2._bien[2]);
}

function dungCamera(sc2, ts) {
  const cam = sc2.c.camera || {};
  const r = (cam.quay || cam.khoa) ? cameraTay(sc2, ts, cam) : cameraTuDong(sc2, ts, cam);
  const rung = cam.rung === undefined ? 0.006 : cam.rung;   // rung nhẹ mặc định cho đỡ "máy"
  const p = r.pos.slice(), n = r.nhin.slice();
  if (rung) { p[0] += rung * Math.sin(ts * 2.3); p[1] += rung * Math.sin(ts * 3.1 + 1); n[1] += rung * 0.5 * Math.sin(ts * 2.7 + 2); }
  camera.fov = r.fov; camera.updateProjectionMatrix();
  camera.position.set(p[0], p[1], p[2]);
  camera.lookAt(n[0], n[1], n[2]);
  camera.updateMatrixWorld();
  return r;
}

function chuHien(e, txt, ts, t0, t1) {
  if (!txt || ts < t0 || ts > t1) { e.style.display = 'none'; return; }
  const u = ts - t0, out = clamp((t1 - ts) / 0.15, 0, 1);
  const ngay = t0 <= 0.001;                          // chữ bắt đầu ở giây 0 của cảnh: hiện ĐỦ và rõ ngay từ khung 0,0 (không nảy từ nhỏ/mờ)
  const p = clamp(u / 0.26, 0, 1);
  const s2 = ngay ? 1 : (p < 1 ? (p < 0.7 ? lerp(0.5, 1.12, p / 0.7) : lerp(1.12, 1.0, (p - 0.7) / 0.3)) : 1);
  const ln = txt.split('\n'), mx = Math.max(...ln.map(q => q.length));
  e.style.fontSize = Math.round(clamp(960 / (mx * 0.74), 70, e === elHook ? 150 : 124)) + 'px';
  e.style.display = 'block'; e.textContent = txt;
  e.style.opacity = String(ngay ? out : out * Math.min(1, p * 3));
  e.style.transform = 'scale(' + s2.toFixed(3) + ') rotate(' + (-1.2 * Math.sin(ts * 1.3)).toFixed(2) + 'deg)';
}

function phuDe(sc2, ts) {
  const cs = sc2.cum;
  let cu = null;
  for (let i = 0; i < cs.length; i++) {
    const nx = cs[i + 1] ? cs[i + 1].a : Infinity;
    if ((ts >= cs[i].a - 0.03 || (i === 0 && sc2.i === 0)) && ts < Math.min(nx, cs[i].b + 0.45)) { cu = cs[i]; break; }
  }
  if (!cu) { elPD.style.display = 'none'; return; }
  elPD.style.display = 'flex';
  if (elPD.dataset.s !== cu.s) {
    elPD.dataset.s = cu.s; elPD.innerHTML = '<span>' + cu.s + '</span>'; elPD.style.fontSize = '76px';
    const sp = elPD.firstChild;
    let fs = 76; while (fs > 46 && sp.getBoundingClientRect().height > fs * 1.22 * 2 + 6) { fs -= 4; elPD.style.fontSize = fs + 'px'; }
  }
  const p = clamp((ts - cu.a) / 0.1, 0, 1);
  elPD.firstChild.style.display = 'inline-block';
  elPD.firstChild.style.transform = 'scale(' + (0.92 + 0.08 * (1 - Math.pow(1 - p, 3))).toFixed(3) + ')';
}

// render.py asks this before every capture: a lost WebGL context draws black until it is restored
window.glMat = function () { try { return renderer.getContext().isContextLost(); } catch (e) { return false; } };

window.veKhung = function (t) {
  if (!canh.length) return false;
  t = clamp(t, 0, Math.max(0, tong - 1e-4));
  const sc2 = chonCanh(t), ts = t - sc2.t0, c = sc2.c;
  for (const o of canh) { o.env.visible = o === sc2; o.nv.forEach(n => n.group.visible = o === sc2); }
  sc2.env.userData.update(ts, c);
  let cm = dungCamera(sc2, ts);
  anhSang(sc2, ts, cm.cx, cm.cz);
  sc2.nv.forEach(n => n.capNhat(ts, camera.position, sc2.al.tint, sc2.al.vi[0]));
  datBienTheoCamera(sc2, ts);                    // sau capNhat để có hộp bao thật của nhân vật
  cm = dungCamera(sc2, ts);                       // lần 2: có vị trí/chiều cao nhân vật thật
  anhSang(sc2, ts, cm.cx, cm.cz);
  renderer.render(scene, camera);
  if (elLuc.dataset.s !== String(sc2.i)) { elLuc.dataset.s = String(sc2.i); const a1 = sc2.al.g1 || '255,205,130,.3', a2 = sc2.al.g2 || '90,130,255,.2'; elLuc.style.background = 'radial-gradient(ellipse 80% 70% at 12% 8%,rgba(' + a1 + ') 0%,rgba(' + a1.replace(/,[.\d]+$/, ',0') + ') 70%),radial-gradient(ellipse 90% 70% at 92% 96%,rgba(' + a2 + ') 0%,rgba(' + a2.replace(/,[.\d]+$/, ',0') + ') 72%)'; }
  elDai.style.background = sc2.band;
  elTien.style.width = (100 * t / tong).toFixed(2) + '%';
  // chữ lớn
  const hk = c.chu_lon;
  if (hk && hk.kieu === 'hook') { chuHien(elHook, hk.noi_dung, ts, hk.t0 || 0, hk.t1 || 3); elNhan.style.display = 'none'; }
  else { elHook.style.display = 'none'; if (hk) chuHien(elNhan, hk.noi_dung, ts, hk.t0 || 0, hk.t1 || c.thoi_luong); else elNhan.style.display = 'none'; }
  phuDe(sc2, ts);
  // chuyển cảnh: tối nhanh 0,16 s quanh điểm cắt (vào/ra mỗi bên 0,08 s)
  const cc = kb.chuyen_canh === undefined ? 0.16 : kb.chuyen_canh;
  let dip = 0;
  if (cc > 0) {
    if (sc2.i > 0) dip = Math.max(dip, clamp(1 - ts / (cc / 2), 0, 1));
    if (sc2.i < canh.length - 1) dip = Math.max(dip, clamp(1 - (sc2.t1 - t) / (cc / 2), 0, 1));
  }
  elDip.style.opacity = dip.toFixed(3);
  window._dip = dip;                              // render.py: a dark frame is expected (cut dip) only when this is > 0.5
  return true;
};

khoiTao().catch(e => { window.loi_khung = String(e && e.stack || e); });
