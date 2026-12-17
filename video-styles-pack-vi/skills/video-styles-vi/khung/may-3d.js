// Máy dựng 3D tất định: đọc kịch bản JSON (đã chuẩn hoá bởi render.py), dựng cảnh Three.js, vẽ ĐÚNG khung ở thời điểm t (giây) qua window.veKhung(t).
// Không đồng hồ thật, không requestAnimationFrame: mọi thứ là hàm của t => cùng đầu vào, cùng khung ra.
import * as THREE from './three.module.js';
import { NhanVat3D } from './nhan-vat.js';
import { taoPhongKhach } from './phong-khach.js';
import { taoTuSpec } from './tu-spec.js';
import { taoBoiCanh, ANH_SANG } from './boi-canh.js';
import { PHONG_CACH, chuanTen, apDungVatLieu, taoNhieu, HauKy } from './phong-cach.js';

const KIEU_CAMERA = ['theo', 'day_vao', 'lui_ra', 'quy_dao', 'lia', 'can_mat', 'co_dinh', 'khoa', 'spec'];
const BOI_CANH_MOI = ['phong_khach'];
const ANH_SANG_3D = { ngay: 'ngay', hoang_hon: 'hoang_hon', dem: 'dem_xanh' };       // 3 bộ chính; các bộ cũ của người que vẫn dùng được

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const rad = d => d * Math.PI / 180;

const url = new URL(location.href);
const kbUrl = url.searchParams.get('kb') || 'kb.json';
let kb = null, canh = [], tong = 0, W = 1080, H = 1920, NGANG = false;
let renderer, hau, nhieu, camera, scene, hemi, sun, fill, keyc;
const FONT = "BeVietnamPro, 'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif";

// ---------------------------------------------------------------- khung chữ (lớp 2D chồng lên cảnh 3D)
let ov, cx;
const SUB_DOC = { size: 66, lh: 82, maxW: 820, cy: 1455, safe: { x0: 90, x1: 990, y0: 1310, y1: 1600 } };
const SUB_NGANG = { size: 60, lh: 76, maxW: 1500, cy: 890, safe: { x0: 150, x1: 1770, y0: 740, y1: 1020 } };
let SUB = SUB_DOC;
function tachChu(html) {
  const out = []; let n = false, dinh = false;
  html.split(/(<\/?b>)/).forEach(p => {
    if (p === '<b>') { n = true; dinh = false; } else if (p === '</b>') { n = false; dinh = true; } else {
      const t = p.replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&nbsp;/g, ' ');
      const toks = t.split(/\s+/).filter(Boolean);
      if (dinh && toks.length && !/^\s/.test(t) && out.length) out[out.length - 1].w += toks.shift();
      toks.forEach(w => out.push({ w, n }));
      if (t.trim() !== '') dinh = false;
    }
  });
  return out;
}
function boDong(words, font, maxW) {
  cx.font = font; const sp = cx.measureText(' ').width; const lines = []; let cur = [], cw = 0;
  words.forEach(o => { const w = cx.measureText(o.w).width; if (cur.length && cw + sp + w > maxW) { lines.push({ ws: cur, w: cw }); cur = []; cw = 0; } cw += (cur.length ? sp : 0) + w; cur.push(Object.assign({ mw: w }, o)); });
  if (cur.length) lines.push({ ws: cur, w: cw });
  return { lines, sp };
}
function rr(x, y, w, h, r) { cx.beginPath(); cx.moveTo(x + r, y); cx.arcTo(x + w, y, x + w, y + h, r); cx.arcTo(x + w, y + h, x, y + h, r); cx.arcTo(x, y + h, x, y, r); cx.arcTo(x, y, x + w, y, r); cx.closePath(); }
function layoutSub(html) {
  const font = '800 ' + SUB.size + 'px ' + FONT;
  const ws = tachChu(html); cx.font = font;
  const tg = ws.reduce((a, o) => a + cx.measureText(o.w + ' ').width, 0), dai = Math.max.apply(null, ws.map(o => cx.measureText(o.w).width));
  const nl = Math.max(1, Math.ceil(tg / SUB.maxW));
  const L = boDong(ws, font, Math.max(dai, Math.min(SUB.maxW, tg / nl * 1.12)));
  const wmax = Math.max.apply(null, L.lines.map(l => l.w));
  const bw = wmax + 64, bh = L.lines.length * SUB.lh + 36;
  return { font, L, bw, bh, x: (W - bw) / 2, y: SUB.cy - bh / 2 };
}
function veSub(html, age) {
  const f = layoutSub(html), a = clamp(age / 0.09), sc = 0.93 + 0.07 * sm(age / 0.14);
  cx.save(); cx.globalAlpha = a; cx.translate(W / 2, SUB.cy); cx.scale(sc, sc); cx.translate(-W / 2, -SUB.cy);
  rr(f.x, f.y, f.bw, f.bh, 34); cx.fillStyle = 'rgba(18,14,34,0.50)'; cx.fill();
  cx.font = f.font; cx.textBaseline = 'middle'; cx.lineJoin = 'round';
  f.L.lines.forEach((l, li) => { let x = (W - l.w) / 2; const y = f.y + 18 + SUB.lh * (li + 0.5) + 2; l.ws.forEach(o => { cx.lineWidth = 11; cx.strokeStyle = 'rgba(20,12,30,0.92)'; cx.strokeText(o.w, x, y); cx.fillStyle = o.n ? '#ffd84a' : '#ffffff'; cx.fillText(o.w, x, y); x += o.mw + f.L.sp; }); });
  cx.restore();
}
window.kiemChu = function () {                       // cụm phụ đề nào lọt ra ngoài vùng an toàn
  const bad = [];
  kb.canh.forEach((sc, i) => (sc.cum || []).forEach((c, k) => {
    const f = layoutSub(c.s), s = SUB.safe, sl = f.L.lines.length;
    if (f.x < s.x0 || f.x + f.bw > s.x1 || f.y < s.y0 || f.y + f.bh > s.y1 || sl > 3) bad.push({ canh: i + 1, cum: k + 1, x: Math.round(f.x), y: Math.round(f.y), w: Math.round(f.bw), h: Math.round(f.bh), dong: sl });
  }));
  return bad;
};
function veChuLon(hk, ts) {                           // chữ lớn đầu cảnh (hook / nhãn): vàng, viền mực dày, nảy vào
  if (!hk || !hk.noi_dung) return;
  const t0 = hk.t0 || 0, t1 = hk.t1 || 3; if (ts < t0 || ts > t1) return;
  const u = ts - t0, out = clamp((t1 - ts) / 0.15, 0, 1), ngay = t0 <= 0.001, p = clamp(u / 0.26, 0, 1);
  const s2 = ngay ? 1 : (p < 0.7 ? lerp(0.5, 1.12, p / 0.7) : lerp(1.12, 1.0, (p - 0.7) / 0.3));
  const ln = String(hk.noi_dung).split('\n'), mx = Math.max(...ln.map(q => q.length));
  const fs = Math.round(clamp((W - 140) / (mx * 0.74), 60, NGANG ? 130 : 138));
  cx.save(); cx.globalAlpha = ngay ? out : out * Math.min(1, p * 3);
  const cyy = NGANG ? 120 : 190; cx.translate(W / 2, cyy); cx.scale(s2, s2); cx.rotate(rad(-1.0 * Math.sin(ts * 1.3)));
  cx.font = '900 ' + fs + 'px ' + FONT; cx.textAlign = 'center'; cx.textBaseline = 'middle'; cx.lineJoin = 'round';
  ln.forEach((s, i) => { const y = (i - (ln.length - 1) / 2) * fs * 1.04; cx.lineWidth = 16; cx.strokeStyle = '#17101f'; cx.strokeText(s.toUpperCase(), 0, y); cx.fillStyle = hk.mau || '#ffe14a'; cx.fillText(s.toUpperCase(), 0, y); });
  cx.restore();
}

// ---------------------------------------------------------------- khởi tạo
function giaiViTri(v, neo) {
  if (typeof v === 'string') { const p = neo[v]; if (!p) throw new Error('Điểm neo không có: ' + v + ' (có: ' + Object.keys(neo).join(', ') + ')'); return p.slice(); }
  if (v && !Array.isArray(v) && v.neo) { const p = neo[v.neo]; if (!p) throw new Error('Điểm neo không có: ' + v.neo); const d = v.dich || [0, 0, 0]; return [p[0] + d[0], p[1] + d[1], p[2] + d[2]]; }
  return v || [0, 0, 0];
}
async function khoiTao() {
  const r = await fetch(kbUrl); kb = await r.json();
  NGANG = !!kb.ngang; W = NGANG ? 1920 : 1080; H = NGANG ? 1080 : 1920; SUB = NGANG ? SUB_NGANG : SUB_DOC;
  const cv = document.getElementById('c3d'); cv.width = W; cv.height = H; cv.style.width = W + 'px'; cv.style.height = H + 'px';
  ov = document.getElementById('ov'); ov.width = W; ov.height = H; ov.style.width = W + 'px'; ov.style.height = H + 'px'; cx = ov.getContext('2d');
  document.getElementById('kho').style.width = W + 'px'; document.getElementById('kho').style.height = H + 'px';
  try { await Promise.all([900, 800, 700, 400].map(w => document.fonts.load(w + ' 40px BeVietnamPro'))); } catch (e) { /* font thay thế */ }
  renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  cv.addEventListener('webglcontextlost', () => { window._glLostN = (window._glLostN || 0) + 1; });   // render.py counts these: a frame drawn across a loss is redone
  renderer.setPixelRatio(1); renderer.setSize(W, H, false);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.NeutralToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.setClearColor(0x000000, 1); renderer.autoClear = true;
  nhieu = taoNhieu(THREE, 256);
  hau = new HauKy(THREE, renderer, W, H, nhieu);
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(56, W / H, 0.05, 90);
  hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 1); scene.add(hemi);
  sun = new THREE.DirectionalLight(0xffffff, 2); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 5; sun.shadow.blurSamples = 16; sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02;
  const sc0 = sun.shadow.camera; sc0.left = -7; sc0.right = 7; sc0.top = 7; sc0.bottom = -7; sc0.near = 0.5; sc0.far = 42; scene.add(sun); scene.add(sun.target);
  fill = new THREE.DirectionalLight(0x9ab4ff, 0.5); scene.add(fill); scene.add(fill.target);
  keyc = new THREE.DirectionalLight(0xfff0e0, 0.9); scene.add(keyc); scene.add(keyc.target);
  const dan = kb.dan_nhan_vat || {};
  let t0 = 0;
  kb.canh.forEach((c, i) => {
    const ten = chuanTen(c.phong_cach || kb.phong_cach) || 'low_poly';
    const pc = PHONG_CACH[ten];
    const sc2 = { c, t0, t1: t0 + c.thoi_luong, i, ten, pc };
    const alKey = ANH_SANG_3D[c.anh_sang || ''] || c.anh_sang || (c.boi_canh === 'phong_khach' ? 'hoang_hon' : 'am_toi');
    sc2.al = ANH_SANG[alKey] || ANH_SANG.hoang_hon;
    const sty = { poly: pc.poly };
    if (c.boi_canh === 'phong_khach' && c.spec && c.spec.nodes) sc2.env = taoTuSpec(THREE, sty, c.spec, {});
    else if (c.boi_canh === 'phong_khach') sc2.env = taoPhongKhach(THREE, sty, { en: kb.ngon_ngu === 'en' });
    else sc2.env = taoBoiCanh(THREE, c.boi_canh, { en: kb.ngon_ngu === 'en', dem: sc2.al.dem, vat: c.vat, bang_chu: c.bang_chu, bien_1: c.bien_1, bien_2: c.bien_2, bien_3: c.bien_3 });
    sc2.env.visible = false; scene.add(sc2.env);
    const neo = sc2.env.userData.neo || {};
    sc2.nv = (c.nhan_vat || []).map((n0, k) => {
      const n = Object.assign({ loai: 'robot' }, dan[n0.id] || {}, n0, { thoi_luong: c.thoi_luong });
      n.vi_tri = giaiViTri(n.vi_tri, neo);
      if (n.hanh_dong) n.hanh_dong = n.hanh_dong.map(a => (a.den && typeof a.den === 'string') ? Object.assign({}, a, { den: giaiViTri(a.den, neo) }) : a);
      const q = new NhanVat3D(THREE, n, sty, i * 10 + k + 1); q.group.visible = false; scene.add(q.group); return q;
    });
    // ánh sáng trước khi đổi vật liệu (vật liệu cửa sổ phát sáng đổi màu theo bộ sáng)
    for (const k of sc2.env.userData.kinh || []) { k.emissive.setHex(sc2.al.kinh); k.emissiveIntensity = sc2.al.dem ? 1.1 : 0.9; }
    apDungVatLieu(THREE, sc2.env, ten, nhieu);
    sc2.nv.forEach(n => apDungVatLieu(THREE, n.group, ten, nhieu));
    if (ten === 'giay_cat') sc2.nv.forEach(n => {                 // nhân vật giấy cắt: các khớp được ghim bằng đinh bấm vàng
      const rr = 0.03 * n.cao / 0.98;
      for (const g of [n.tayP, n.tayT, n.khuyuP, n.khuyuT, n.chanP, n.chanT, n.goiP, n.goiT]) {
        const pin = new THREE.Mesh(new THREE.CylinderGeometry(rr, rr, rr * 0.5, 14), new THREE.MeshBasicMaterial({ color: 0xe0a830 }));
        pin.rotation.x = Math.PI / 2; pin.position.set(0, 0, 0.06 * n.cao / 0.98); g.add(pin);
      }
    });
    sc2.cum = c.cum || [];
    sc2.cam = taoCamera(sc2);
    canh.push(sc2); t0 = sc2.t1;
  });
  tong = t0; window.tongThoiGian = tong; window.san_sang = true;
}

// ---------------------------------------------------------------- camera: các kiểu 'theo' (bám, trễ như người cầm máy), day_vao, lui_ra, quy_dao, lia, can_mat, co_dinh, khoa/spec (khung khoá, nội suy mượt)
const V3 = (a) => new THREE.Vector3(a[0], a[1], a[2]);
function taoCamera(sc2) {
  const c = sc2.c, cam = c.camera || {}, kieu = KIEU_CAMERA.includes(cam.kieu) ? cam.kieu : 'theo';
  const dur = c.thoi_luong, cao = sc2.nv.length ? Math.max(...sc2.nv.map(n => n.cao)) : 1.0;
  const fov = cam.fov || 56;
  const fps = 30, N = Math.ceil(dur * fps) + 2;
  const out = { kieu, fov, tab: null, khoa: null };
  const nvVT = (t) => {                    // tâm nhóm nhân vật (hoặc nhân vật đầu)
    if (!sc2.nv.length) return [0, 0, 0];
    const p = sc2.nv.map(n => n.viTri(t).p); return [p.reduce((a, q) => a + q[0], 0) / p.length, 0, p.reduce((a, q) => a + q[2], 0) / p.length];
  };
  if (kieu === 'khoa' || kieu === 'spec') {
    let ks = cam.khoa || (c.spec && c.spec.camera) || [];
    if (!ks.length) throw new Error('camera "' + kieu + '" cần danh sách khoá "khoa" (hoặc canh.spec.camera)');
    out.khoa = ks.slice().sort((a, b) => a.t - b.t);
    out.fov = out.khoa[0].fov || fov;
    return out;
  }
  const dc = (v, d) => v === undefined ? d : v;
  const k = cao / 0.98;                                       // tỉ lệ theo chiều cao nhân vật (robot 0,98 m là chuẩn)
  const d0 = Array.isArray(cam.khoang_cach) ? cam.khoang_cach[0] : dc(cam.khoang_cach, 2.4 * k), d1 = Array.isArray(cam.khoang_cach) ? cam.khoang_cach[1] : (cam.day_vao !== undefined ? d0 - cam.day_vao * k : (kieu === 'day_vao' ? d0 * 0.7 : kieu === 'lui_ra' ? d0 * 1.0 : (kieu === 'theo' ? d0 - 0.45 * k : d0)));
  const dStart = kieu === 'lui_ra' ? (d0 * 0.7) : d0, dEnd = kieu === 'lui_ra' ? d0 : d1;
  const cy0 = dc(cam.cao_may, 0.99 * cao), ty0 = dc(cam.nhin_cao, 0.95 * cao);
  const lead = dc(cam.dan_truoc, 0.55 * k), leadAim = dc(cam.dan_nhin, 0.25 * k), off = dc(cam.lech, 0.10 * k);
  const tab = new Array(N);
  let csx = null, asx = null;
  for (let f = 0; f < N; f++) {
    const t = Math.min(dur, f / fps), u = clamp(t / dur, 0, 1);
    const tgt = cam.tam ? cam.tam : nvVT(t);
    const eps = 0.05, p1 = nvVT(Math.max(0, t - eps)), p2 = nvVT(t + eps);
    const spd = Math.hypot(p2[0] - p1[0], p2[2] - p1[2]) / (2 * eps);
    const walk = clamp(spd / (0.25 * k), 0, 1);
    const d = lerp(dStart, dEnd, sm(u));
    let pos, nhin;
    if (kieu === 'theo') {
      const cT = tgt[0] + lead * walk + off, aT = tgt[0] + leadAim * walk;
      if (csx === null) { csx = cT - lead * 0.0; asx = aT; }
      csx += (cT - csx) * 0.05; asx += (aT - asx) * 0.10;
      pos = [csx + 0.012 * Math.sin(t * 1.2), lerp(cy0, cy0 - 0.06 * k, sm(u)) + 0.008 * Math.sin(t * 0.9 + 1), tgt[2] + d];
      nhin = [asx, lerp(ty0, ty0 - 0.05 * k, sm(u)), tgt[2]];
    } else if (kieu === 'quy_dao') {
      const g = rad(lerp(dc(cam.goc ? cam.goc[0] : undefined, -35), dc(cam.goc ? cam.goc[1] : undefined, 35), sm(u)));
      pos = [tgt[0] + d * Math.sin(g), cy0, tgt[2] + d * Math.cos(g)]; nhin = [tgt[0], ty0, tgt[2]];
    } else if (kieu === 'lia') {
      const a = dc(cam.tu, -1.5), b = dc(cam.den, 1.5); const x = lerp(a, b, sm(u));
      pos = [x, cy0, tgt[2] + d]; nhin = [x + lerp(-0.3, 0.3, sm(u)), ty0, tgt[2]];
    } else if (kieu === 'can_mat') {
      const hy = 0.86 * cao; const dd = lerp(dc(cam.khoang_cach ? d0 : undefined, 1.1 * k), 0.78 * k, sm(u));
      pos = [tgt[0] + 0.02, hy + 0.03 * k, tgt[2] + dd]; nhin = [tgt[0], hy, tgt[2]];
    } else if (kieu === 'co_dinh') {
      pos = cam.pos ? cam.pos.slice() : [tgt[0], cy0, tgt[2] + d0]; nhin = cam.nhin ? cam.nhin.slice() : [tgt[0], ty0, tgt[2]];
    } else {                                                    // day_vao / lui_ra: tâm cố định
      pos = [tgt[0] + 0.05, cy0, tgt[2] + d]; nhin = [tgt[0], ty0, tgt[2]];
    }
    tab[f] = { pos, nhin };
  }
  out.tab = tab; return out;
}
function camTai(sc2, ts) {
  const cm = sc2.cam;
  if (cm.khoa) {
    const ks = cm.khoa; let a = ks[0], b = ks[0];
    if (ts >= ks[ks.length - 1].t) a = b = ks[ks.length - 1]; else for (let i = 1; i < ks.length; i++) if (ts < ks[i].t) { a = ks[i - 1]; b = ks[i]; break; }
    const u = a === b ? 0 : (ts - a.t) / (b.t - a.t), s = u;     // tuyến tính giữa các khoá dày (0,5 s); đủ mượt ở 30 khung/giây
    // nội suy Catmull-Rom nhẹ để bỏ gãy ở khoá
    const i1 = ks.indexOf(a), i0 = Math.max(0, i1 - 1), i2 = Math.min(ks.length - 1, i1 + 1), i3 = Math.min(ks.length - 1, i1 + 2);
    const cr = (p0, p1, p2, p3, t) => 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t);
    const L = key => [0, 1, 2].map(j => a === b ? ks[i1][key][j] : cr(ks[i0][key][j], ks[i1][key][j], ks[i2][key][j], ks[i3][key][j], s));
    return { pos: L('pos'), nhin: L('nhin'), fov: lerp(a.fov || cm.fov, b.fov || cm.fov, s) };
  }
  const f = clamp(ts * 30, 0, cm.tab.length - 1), i = Math.floor(f), j = Math.min(cm.tab.length - 1, i + 1), u = f - i;
  const A = cm.tab[i], B = cm.tab[j];
  return { pos: [0, 1, 2].map(k => lerp(A.pos[k], B.pos[k], u)), nhin: [0, 1, 2].map(k => lerp(A.nhin[k], B.nhin[k], u)), fov: cm.fov };
}

// ---------------------------------------------------------------- ánh sáng
function anhSang(sc2, ts, cx2, cz2) {
  const al = sc2.al, pc = sc2.pc, c = sc2.c, phong = c.boi_canh === 'phong_khach';
  const bg = al.nen; const cvx = document.createElement('canvas'); void cvx;
  scene.background = new THREE.Color(bg[1]);
  scene.fog = phong ? null : new THREE.Fog(al.mo[0], al.mo[1], al.mo[2]);
  hemi.color.setHex(al.hemi[0]); hemi.groundColor.setHex(al.hemi[1]); hemi.intensity = al.hemi[2] * pc.hemi * (phong ? 2.0 : 1);
  if (phong) { hemi.color.setHex(0xfff1de); hemi.groundColor.setHex(0xc79a78); }
  sun.color.setHex(al.mat); sun.intensity = al.cuong * pc.sun * (phong ? 1.5 : 1);
  if (phong) {                                         // nắng hoàng hôn xuyên cửa sổ (tường sau ở z = -3,3), chiếu vào phòng
    sun.target.position.set(0.2, 0, 0.4); sun.position.set(0.2 + 6.0, 8.2, 0.4 - 20.0);
  } else { sun.target.position.set(cx2, 0, cz2); sun.position.set(cx2 + al.vi[0], al.vi[1], cz2 + al.vi[2]); }
  sun.target.updateMatrixWorld();
  fill.color.setHex(al.fill === undefined ? 0x9ab4ff : al.fill); fill.intensity = (al.fi === undefined ? 0.45 : al.fi) * pc.fill * (phong ? 0.9 : 1);
  fill.target.position.set(cx2, 0.8, cz2); fill.position.set(cx2 - al.vi[0] * 0.9, 2.2 + al.vi[1] * 0.3, cz2 + 4.5); fill.target.updateMatrixWorld();
  // đèn chính bám theo camera (như Blender): sáng mặt nhân vật từ phía trước, không đổ bóng
  keyc.position.set(camera.position.x + 1.2, camera.position.y + 2.2, camera.position.z + 1.0); keyc.target.position.set(cx2, 0.7, cz2); keyc.target.updateMatrixWorld();
  keyc.intensity = phong ? 1.6 : 0.45; keyc.color.setHex(0xfff0e0);
  const env = sc2.env.userData;
  if (env.denNgu) { env.denNgu[0].intensity = (phong ? 2.4 : 1.6) * (1 + 0.015 * Math.sin(ts * 3.1)); }
}

// ---------------------------------------------------------------- vẽ khung
function chonCanh(t) { for (let i = 0; i < canh.length; i++) if (t < canh[i].t1) return canh[i]; return canh[canh.length - 1]; }
// render.py asks this before every capture: a lost WebGL context draws black until it is restored
window.glMat = function () { try { return renderer.getContext().isContextLost(); } catch (e) { return false; } };
window.veKhung = function (t) {
  if (!canh.length) return false;
  t = clamp(t, 0, Math.max(0, tong - 1e-4));
  const sc2 = chonCanh(t), ts = t - sc2.t0, c = sc2.c, pc = sc2.pc;
  for (const o of canh) { o.env.visible = o === sc2; o.nv.forEach(n => n.group.visible = o === sc2); }
  sc2.env.userData.update(ts, c);
  // đất sét / giấy / tay vẽ: chuyển động từng bước (12 khung/giây) cho nhân vật
  const tq = pc.fps ? Math.floor(ts * pc.fps + 1e-6) / pc.fps : ts, stepN = pc.fps ? Math.floor(ts * pc.fps + 1e-6) : Math.floor(ts * 30);
  const cm = camTai(sc2, ts);
  const dn = c.camera && c.camera.dat_nv;                   // đưa nhân vật đầu tiên lên ty_le (0,6-0,8) chiều cao khung từ giây "tu" đến "den" (ảnh cận), cả dọc lẫn ngang
  if (dn && sc2.nv.length) {
    const u0 = clamp((ts - dn.tu) / Math.max(0.01, dn.den - dn.tu), 0, 1), w = u0 * u0 * (3 - 2 * u0);
    if (w > 0) {
      const n0 = sc2.nv[0], p = n0.viTri(ts).p, ch = n0.cao, cen = [p[0], p[1] + 0.5 * ch, p[2]];
      let dx = cm.pos[0] - cen[0], dy = (cm.pos[1] - cen[1]) * 0.5, dz = cm.pos[2] - cen[2]; const dl = Math.hypot(dx, dy, dz) || 1; dx /= dl; dy /= dl; dz /= dl;
      const th = Math.tan(cm.fov * Math.PI / 360), dist = ch / (2 * th * (dn.ty_le || 0.68)), Hw = 2 * dist * th, vy = dn.vi_tri_y === undefined ? 0.46 : dn.vi_tri_y;
      const np = [cen[0] + dx * dist, cen[1] + dy * dist, cen[2] + dz * dist], na = [cen[0], cen[1] - (0.5 - vy) * Hw, cen[2]];
      cm.pos = cm.pos.map((v, i) => lerp(v, np[i], w)); cm.nhin = cm.nhin.map((v, i) => lerp(v, na[i], w));
    }
  }
  camera.fov = cm.fov; camera.updateProjectionMatrix();
  camera.position.set(cm.pos[0], cm.pos[1], cm.pos[2]); camera.lookAt(cm.nhin[0], cm.nhin[1], cm.nhin[2]); camera.updateMatrixWorld();
  const ten = sc2.ten;
  sc2.nv.forEach((n, k) => {
    n.capNhat(tq, camera.position);
    if (ten === 'dat_set') {                            // "sôi" nhẹ giữa các bước như đất sét quay từng khung (tất định theo bước)
      const h1 = Math.sin(stepN * 12.9898 + k * 78.233) * 43758.5453; const r1 = (h1 - Math.floor(h1)) - 0.5, h2 = Math.sin(stepN * 4.1414 + k * 9.17) * 24634.6345; const r2 = (h2 - Math.floor(h2)) - 0.5;
      if (n.s0 === undefined) n.s0 = n.root.scale.x;          // co dãn tính từ cỡ gốc (không cộng dồn qua các khung: kết quả không phụ thuộc thứ tự vẽ)
      n.root.rotation.y += r1 * 0.04; n.body.rotation.z += r2 * 0.03; const kk = n.s0 * (1 + r1 * 0.012); n.root.scale.set(kk * 1.1, kk, kk * 1.1);   // đất sét: mập hơn một chút
    }
  });
  anhSang(sc2, ts, cm.nhin[0], cm.nhin[2]);
  renderer.toneMappingExposure = (sc2.c.do_sang !== undefined ? sc2.c.do_sang : 1.0) * (ten === 'giay_cat' ? 1.0 : 1.0);
  const luc = new THREE.Vector3().subVectors(sun.position, sun.target.position).normalize();
  let dof = null; const cd = c.camera && c.camera.dof;      // độ sâu trường ảnh (tuỳ chọn): nét ở đầu nhân vật đầu tiên
  if (cd && sc2.nv.length) {
    const f = 0.018 / Math.tan(camera.fov * Math.PI / 360), N = cd.fstop || 2.8;
    dof = { k: 0.5 * f * f / (N * 0.036) * H, focus: camera.position.distanceTo(sc2.nv[0].tamDau()), f };
  }
  hau.ve(scene, camera, ten, stepN, luc, dof);
  // lớp chữ
  cx.clearRect(0, 0, W, H);
  veChuLon(c.chu_lon, ts);
  const cs = sc2.cum;
  for (let k = cs.length - 1; k >= 0; k--) {
    const q = cs[k];
    if (ts >= q.a - 0.04) { const nx = cs[k + 1], het = nx ? Math.min(nx.a - 0.02, q.b + 0.5) : q.b + 0.3; if (ts <= het) veSub(q.s, ts - (q.a - 0.04)); break; }
  }
  // chuyển cảnh: tối nhanh 0,16 s quanh điểm cắt
  const cc = kb.chuyen_canh === undefined ? 0.16 : kb.chuyen_canh; let dip = 0;
  if (cc > 0) { if (sc2.i > 0) dip = Math.max(dip, clamp(1 - ts / (cc / 2), 0, 1)); if (sc2.i < canh.length - 1) dip = Math.max(dip, clamp(1 - (sc2.t1 - t) / (cc / 2), 0, 1)); }
  window._dip = dip;
  if (dip > 0.002) { cx.save(); cx.globalAlpha = dip; cx.fillStyle = '#000'; cx.fillRect(0, 0, W, H); cx.restore(); }
  return true;
};

// khung chữ nhật (px) của phụ đề đang hiện ở giây ts trong cảnh sc2 (cùng luật chọn cụm với veKhung), hoặc null
window.hopPhuDe = function (sc2, ts) {
  const cs = sc2.cum || [];
  for (let k = cs.length - 1; k >= 0; k--) {
    const q = cs[k];
    if (ts >= q.a - 0.04) { const nx = cs[k + 1], het = nx ? Math.min(nx.a - 0.02, q.b + 0.5) : q.b + 0.3; if (ts <= het) { const f = layoutSub(q.s); return [f.x, f.y, f.x + f.bw, f.y + f.bh]; } return null; }
  }
  return null;
};
// thông tin để máy soát: mặt hướng máy (cosin), hộp đầu trên màn hình (px), nhân vật cao bao nhiêu phần khung
window.thongTin = function (t) {
  window.veKhung(t);
  const sc2 = chonCanh(clamp(t, 0, tong - 1e-4)); const out = { mat: [], hop_dau: [], hop_nv: [], hop_phude: window.hopPhuDe(sc2, t - sc2.t0), khung: [W, H], cao_nv: [], dip: window._dip || 0 };
  sc2.nv.forEach(n => {
    out.mat.push(n.matHuongMay(camera.position));
    const hp = n.tamDau(), v = hp.clone().project(camera);
    const r = 0.3 * n.cao / 0.98, up = hp.clone().add(new THREE.Vector3(0, r, 0)).project(camera), rt = hp.clone().add(new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0).multiplyScalar(r)).project(camera);
    const px = (p) => [(p.x * 0.5 + 0.5) * W, (1 - (p.y * 0.5 + 0.5)) * H];
    const c0 = px(v), cu = px(up), cr = px(rt), rr2 = Math.max(Math.abs(c0[1] - cu[1]), Math.abs(cr[0] - c0[0]));
    out.hop_dau.push([c0[0] - rr2, c0[1] - rr2, c0[0] + rr2, c0[1] + rr2]);
    const foot = new THREE.Vector3(n.tr.p[0], 0, n.tr.p[2]).project(camera), top = new THREE.Vector3(n.tr.p[0], n.cao, n.tr.p[2]).project(camera);
    out.cao_nv.push(Math.abs((top.y - foot.y) / 2));
    // hộp bao cả người trên màn hình (px, có thể vượt ra ngoài khung; setFromObject(.., true) lấy theo từng đỉnh nên hộp chặt): để soát nhân vật bị cắt mép và phụ đề đè lên thân
    const bx = new THREE.Box3().setFromObject(n.group, true); let X0 = 1e9, Y0 = 1e9, X1 = -1e9, Y1 = -1e9;
    let sau = false;      // góc hộp nằm sau/sát mặt phẳng máy (máy dí sát nhân vật): phép chiếu hết nghĩa, coi như nhân vật trùm kín khung
    for (const a of [bx.min.x, bx.max.x]) for (const b of [bx.min.y, bx.max.y]) for (const c of [bx.min.z, bx.max.z]) { const wv = new THREE.Vector3(a, b, c); if (wv.clone().applyMatrix4(camera.matrixWorldInverse).z > -camera.near * 2) sau = true; const q = px(wv.project(camera)); X0 = Math.min(X0, q[0]); X1 = Math.max(X1, q[0]); Y0 = Math.min(Y0, q[1]); Y1 = Math.max(Y1, q[1]); }
    if (sau) { X0 = W / 2 - 1e4; X1 = W / 2 + 1e4; Y0 = H / 2 - 1e4; Y1 = H / 2 + 1e4; }
    out.hop_nv.push([X0, Y0, X1, Y1]);
    // hộp chặt của đầu (px, theo từng đỉnh): hop_dau phình rộng gấp đôi nên không dùng để đo phụ đề đè mặt
    const bh = new THREE.Box3().setFromObject(n.head, true); let H0 = 1e9, G0 = 1e9, H1 = -1e9, G1 = -1e9;
    for (const a of [bh.min.x, bh.max.x]) for (const b of [bh.min.y, bh.max.y]) for (const c of [bh.min.z, bh.max.z]) { const q = px(new THREE.Vector3(a, b, c).project(camera)); H0 = Math.min(H0, q[0]); H1 = Math.max(H1, q[0]); G0 = Math.min(G0, q[1]); G1 = Math.max(G1, q[1]); }
    (out.hop_dau_chat = out.hop_dau_chat || []).push([H0, G0, H1, G1]);
  });
  return out;
};
window.viTriNv = (t) => { const sc2 = chonCanh(clamp(t, 0, tong - 1e-4)); const tl = t - sc2.t0; return sc2.nv.map(n => { const v = n.viTri(tl); return { p: v.p, yaw: v.yaw }; }); };
window.thongKe = () => { const i = renderer.info; return { tam_giac: i.render.triangles, goi_ve: i.render.calls, hinh: i.memory.geometries, ket_cau: i.memory.textures }; };
window.gl_ten = () => { const g = renderer.getContext(); const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : '?'; };

khoiTao().catch(e => { window.loi_khung = String(e && e.stack || e); });
