// Bối cảnh 3D low-poly dựng bằng code. 8 bối cảnh: phong_ngu, van_phong, bep, duong_pho, lop_hoc, cong_vien, sieu_thi, dem_ngoai_troi
// + vật thể tự khai báo trong JSON. Toạ độ: x phải, y lên, z về phía camera. Mặt sàn y = 0.
// Mỗi bối cảnh có "điểm neo" (userData.neo): tên -> [x,y,z] để đặt nhân vật ("vi_tri": "giuong").
const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

export const DANH_SACH_BOI_CANH = ['phong_ngu', 'van_phong', 'bep', 'duong_pho', 'lop_hoc', 'cong_vien', 'sieu_thi', 'dem_ngoai_troi'];

export function taoBoiCanh(THREE, loai, opts = {}) {
  const g = new THREE.Group();
  g.userData.update = () => {};
  g.userData.kinh = [];           // vật liệu "ánh sáng ngoài cửa sổ" đổi theo giờ
  g.userData.neo = {};
  const M = (c, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: 0.88, metalness: 0 }, o));
  // hộp, (x,y,z) = tâm đáy
  const bx = (w, h, d, c, x, y, z, o = {}) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), o.mat || M(c, o.m));
    m.position.set(x, y + h / 2, z); if (o.ry) m.rotation.y = o.ry; if (o.rz) m.rotation.z = o.rz;
    m.castShadow = o.cast !== false; m.receiveShadow = o.recv !== false; (o.to || g).add(m); return m;
  };
  const tru = (r, h, c, x, y, z, o = {}) => {
    const m = new THREE.Mesh(new THREE.CylinderGeometry(o.r2 === undefined ? r : o.r2, r, h, o.seg || 10), o.mat || M(c, o.m));
    m.position.set(x, y + h / 2, z); if (o.rx) m.rotation.x = o.rx; if (o.rz) m.rotation.z = o.rz;
    m.castShadow = o.cast !== false; m.receiveShadow = true; (o.to || g).add(m); return m;
  };
  const cau = (r, c, x, y, z, o = {}) => {
    const m = new THREE.Mesh(new THREE.IcosahedronGeometry(r, o.chi || 1), o.mat || M(c, Object.assign({ flatShading: true }, o.m)));
    m.position.set(x, y, z); if (o.sc) m.scale.set(o.sc[0], o.sc[1], o.sc[2]); m.castShadow = o.cast !== false; m.receiveShadow = true; (o.to || g).add(m); return m;
  };
  const non = (r, h, c, x, y, z, o = {}) => {   // hình nón / chóp
    const m = new THREE.Mesh(new THREE.ConeGeometry(r, h, o.seg || 7), o.mat || M(c, Object.assign({ flatShading: true }, o.m)));
    m.position.set(x, y + h / 2, z); if (o.ry) m.rotation.y = o.ry; m.castShadow = o.cast !== false; m.receiveShadow = true; (o.to || g).add(m); return m;
  };
  const sang = (c, k = 1) => M(0x000000, { emissive: c, emissiveIntensity: k });
  const veTex = (w, h, fn) => { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; fn(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
  const van = (c1, c2) => veTex(256, 256, (x, w, h) => { for (let i = 0; i < 8; i++) { x.fillStyle = i % 2 ? c1 : c2; x.fillRect(0, i * 32, w, 32); x.fillStyle = 'rgba(0,0,0,.18)'; x.fillRect(0, i * 32, w, 2); } });
  const gach = (c1, c2) => veTex(256, 256, (x, w, h) => { for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { x.fillStyle = (i + j) % 2 ? c1 : c2; x.fillRect(j * 64, i * 64, 64, 64); } });
  const bang_chu = (txt, bg, fg, w = 512, h = 256, font = 900) => veTex(w, h, (x, W, H) => {
    x.fillStyle = bg; x.fillRect(0, 0, W, H); x.fillStyle = fg; x.textAlign = 'center'; x.textBaseline = 'middle';
    const ln = String(txt).split('\n'); const fs = Math.min(H / ln.length * 0.7, W / (Math.max(...ln.map(s => s.length)) * 0.62));
    let f2 = Math.floor(fs);
    for (; f2 > 12; f2 -= 2) {                       // co chữ cho vừa bề ngang (chữ đậm rộng hơn ước tính) để không bị cắt mép biển/bảng
      x.font = font + ' ' + f2 + 'px "BeVietnamPro",Arial,sans-serif';
      if (Math.max(...ln.map(s => x.measureText(s).width)) <= W * 0.9) break;
    }
    x.font = font + ' ' + f2 + 'px "BeVietnamPro",Arial,sans-serif'; ln.forEach((s, i) => x.fillText(s, W / 2, H * (i + 0.5) / ln.length));
  });
  const sanNha = (w, d, tex, z0 = 0) => {
    const t = tex; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(w / 2.2, d / 2.2);
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, 0.12, d), M(0xffffff, { map: t }));
    m.position.set(0, -0.06, z0); m.receiveShadow = true; g.add(m); return m;
  };
  const neo = (ten, p) => { g.userData.neo[ten] = p; };

  const T = (vi, en) => (opts.en ? en : vi);                // chữ trên biển/áp phích theo ngôn ngữ video
  // ---------------------------------------------------------------- bản 1.1: dụng cụ vẽ chi tiết nhỏ (tranh, áp phích, hoạ tiết tường, đèn)
  const tam = (w, h, tex, x, y, z, o = {}) => {             // tấm phẳng có hình, mặt hướng +z (về phía camera); (x,y,z) = tâm đáy
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), o.sang ? new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }) : M(0xffffff, { map: tex, roughness: 0.75 }));
    m.position.set(x, y + h / 2, z); if (o.ry) m.rotation.y = o.ry; m.receiveShadow = true; (o.to || g).add(m); return m;
  };
  const tranh = (x, y, z, w, h, fn, vien = 0x3b2a22, o = {}) => {   // khung viền + hình vẽ bằng canvas
    bx(w + 0.1, h + 0.1, 0.05, vien, x, y - 0.05, z - 0.03, { cast: false });
    return tam(w, h, veTex(256, Math.max(32, Math.round(256 * h / w)), fn), x, y, z, o);
  };
  const lapDay = (tex, w, h, r1 = 1, r2 = 1) => { tex.wrapS = tex.wrapT = THREE.RepeatWrapping; tex.repeat.set(w / r1, h / r2); return tex; };
  const hoaGach = (c1, line, hi) => veTex(256, 256, (x, w, h) => { x.fillStyle = c1; x.fillRect(0, 0, w, h); x.strokeStyle = line; x.lineWidth = 5; for (let i = 0; i <= 4; i++) { x.beginPath(); x.moveTo(0, i * 64); x.lineTo(w, i * 64); x.stroke(); x.beginPath(); x.moveTo(i * 64, 0); x.lineTo(i * 64, h); x.stroke(); }
    x.fillStyle = hi; for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { x.fillRect(j * 64 + 9, i * 64 + 9, 20, 7); x.fillRect(j * 64 + 9, i * 64 + 9, 7, 20); } });
  const hoaSoc = (c1, c2, n = 8) => veTex(256, 64, (x, w, h) => { x.fillStyle = c1; x.fillRect(0, 0, w, h); x.fillStyle = c2; const s = w / n; for (let i = 0; i < n; i++) x.fillRect(i * s + s * 0.28, 0, s * 0.44, h); });
  const hoaVan = (c1, c2) => veTex(256, 256, (x, w, h) => { x.fillStyle = c1; x.fillRect(0, 0, w, h); x.fillStyle = c2; for (let i = 0; i < 6; i++) { x.fillRect(0, i * 43 + 14, w, 3); } x.fillStyle = 'rgba(0,0,0,.10)'; for (let i = 0; i < 40; i++) { x.fillRect((i * 97) % 256, (i * 53) % 256, 36, 2); } });
  const hoaCham = (c1, c2) => veTex(128, 128, (x, w, h) => { x.fillStyle = c1; x.fillRect(0, 0, w, h); x.fillStyle = c2; for (const [a, b] of [[32, 32], [96, 96]]) { x.beginPath(); x.arc(a, b, 9, 0, 6.3); x.fill(); } for (const [a, b] of [[96, 32], [32, 96]]) { x.beginPath(); x.arc(a, b, 4, 0, 6.3); x.fill(); } });
  // hình vẽ nhỏ cho tranh/áp phích
  const veCanhDong = (x, w, h) => { const gr = x.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#ffb98a'); gr.addColorStop(1, '#ffe9b8'); x.fillStyle = gr; x.fillRect(0, 0, w, h);
    x.fillStyle = '#fff3c4'; x.beginPath(); x.arc(w * 0.72, h * 0.34, h * 0.14, 0, 6.3); x.fill();
    x.fillStyle = '#6e9a6a'; x.beginPath(); x.moveTo(0, h); x.lineTo(0, h * 0.62); x.quadraticCurveTo(w * 0.3, h * 0.38, w * 0.55, h * 0.64); x.quadraticCurveTo(w * 0.8, h * 0.5, w, h * 0.66); x.lineTo(w, h); x.fill();
    x.fillStyle = '#4a7a58'; x.beginPath(); x.moveTo(0, h); x.quadraticCurveTo(w * 0.4, h * 0.7, w, h * 0.88); x.lineTo(w, h); x.fill(); };
  const veTron = (x, w, h) => { x.fillStyle = '#f7efe0'; x.fillRect(0, 0, w, h); [['#e8503a', 0.28, 0.4, 0.2], ['#2f6fb5', 0.64, 0.52, 0.26], ['#f2c14e', 0.5, 0.2, 0.14]].forEach(([c, a, b, r]) => { x.fillStyle = c; x.beginPath(); x.arc(w * a, h * b, h * r, 0, 6.3); x.fill(); }); };
  const veTim = (x, w, h) => { x.fillStyle = '#f4f1e8'; x.fillRect(0, 0, w, h); x.fillStyle = '#d9434f'; x.beginPath(); x.moveTo(w * 0.5, h * 0.55); x.bezierCurveTo(w * 0.1, h * 0.28, w * 0.3, h * 0.0, w * 0.5, h * 0.24); x.bezierCurveTo(w * 0.7, h * 0.0, w * 0.9, h * 0.28, w * 0.5, h * 0.55); x.fill();
    x.strokeStyle = '#2b2f3a'; x.lineWidth = 5; x.beginPath(); x.moveTo(8, h * 0.78); x.lineTo(w * 0.3, h * 0.78); x.lineTo(w * 0.38, h * 0.62); x.lineTo(w * 0.48, h * 0.92); x.lineTo(w * 0.58, h * 0.7); x.lineTo(w - 8, h * 0.78); x.stroke(); };
  const veLich = (x, w, h) => { x.fillStyle = '#fffdf6'; x.fillRect(0, 0, w, h); x.fillStyle = '#d9434f'; x.fillRect(0, 0, w, h * 0.22); x.fillStyle = '#2b2f3a'; for (let i = 0; i < 5; i++) for (let j = 0; j < 7; j++) { x.fillRect(10 + j * ((w - 20) / 7), h * 0.3 + i * (h * 0.13), 14, 8); } x.fillStyle = '#d9434f'; x.beginPath(); x.arc(w * 0.55, h * 0.3 + h * 0.13 * 2 + 4, 14, 0, 6.3); x.stroke(); };
  const veGhiChu = (x, w, h) => { x.fillStyle = '#c9a26b'; x.fillRect(0, 0, w, h); const mc = ['#ffe36e', '#ff9ec4', '#8fe0ff', '#b8f08a']; for (let i = 0; i < 7; i++) { x.save(); x.translate(20 + (i % 4) * (w / 4.2), 14 + Math.floor(i / 4) * (h / 2.2)); x.rotate(((i * 37) % 10 - 5) * 0.02); x.fillStyle = mc[i % 4]; x.fillRect(0, 0, w / 5, h / 2.7); x.fillStyle = 'rgba(0,0,0,.35)'; for (let k = 0; k < 3; k++) x.fillRect(6, 10 + k * 12, w / 5 - 14, 3); x.restore(); } };
  const veChu = (dong, nen, mau, dam = 800) => (x, w, h) => { x.fillStyle = nen; x.fillRect(0, 0, w, h); x.fillStyle = mau; x.textAlign = 'center'; x.textBaseline = 'middle'; const n = dong.length; let fs = Math.min(h / n * 0.62, w / (Math.max(...dong.map(s => s.length)) * 0.6)); x.font = dam + ' ' + Math.floor(fs) + 'px "BeVietnamPro",Arial,sans-serif'; dong.forEach((s, i) => x.fillText(s, w / 2, h * (i + 0.5) / n)); };
  const veChuCai = (x, w, h) => { x.fillStyle = '#fff8e6'; x.fillRect(0, 0, w, h); const mc = ['#e8503a', '#2f6fb5', '#4a9d6a', '#f2a53a']; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = '900 ' + Math.floor(h * 0.36) + 'px "BeVietnamPro",Arial,sans-serif'; 'ABCDEF'.split('').forEach((c, i) => { x.fillStyle = mc[i % 4]; x.fillText(c, w * (0.18 + (i % 3) * 0.32), h * (0.28 + Math.floor(i / 3) * 0.46)); }); };
  const veBanDo = (x, w, h) => { x.fillStyle = '#9fd4f0'; x.fillRect(0, 0, w, h); x.fillStyle = '#7bbf6a'; [[0.22, 0.38, 0.16, 0.2], [0.5, 0.55, 0.2, 0.18], [0.78, 0.35, 0.14, 0.2]].forEach(([a, b, rx, ry]) => { x.beginPath(); x.ellipse(w * a, h * b, w * rx, h * ry, 0.4, 0, 6.3); x.fill(); }); x.strokeStyle = 'rgba(255,255,255,.55)'; x.lineWidth = 2; for (let i = 1; i < 5; i++) { x.beginPath(); x.moveTo(0, h * i / 5); x.lineTo(w, h * i / 5); x.stroke(); } };
  // đèn treo (chao nón phát sáng + dây) và bóng đèn dây
  const denTreo = (x, y, z, c = 0xffc27a, k = 1.6, r = 0.2, dayDai = 1.2) => {
    tru(0.008, dayDai, 0x222222, x, y, z, { seg: 4, cast: false });
    return non(r, r * 0.9, 0, x, y - r * 0.9, z, { mat: sang(c, k), cast: false, seg: 12 });
  };
  const dayDen = (x0, x1, y, z, n, c = 0xffd9a0, sag = 0.18) => {         // dây đèn nhỏ treo cong
    const pts = [];
    for (let i = 0; i < n; i++) { const u = i / (n - 1), px = x0 + (x1 - x0) * u, py = y - sag * 4 * u * (1 - u);
      const m = new THREE.Mesh(new THREE.SphereGeometry(0.05, 8, 6), new THREE.MeshBasicMaterial({ color: c, toneMapped: false })); m.position.set(px, py, z); g.add(m); pts.push(new THREE.Vector3(px, py + 0.04, z)); }
    g.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: 0x2a2a2a })));
  };
  const chau = (x, y, z, s = 1, c = 0xb5651d, la = 0x3f8f4f) => {         // chậu cây
    tru(0.14 * s, 0.22 * s, c, x, y, z, { r2: 0.1 * s, seg: 10 });
    for (let i = 0; i < 5; i++) { const a = i * 1.26; const l = cau(0.1 * s, la, x + 0.09 * s * Math.cos(a), y + (0.32 + 0.06 * (i % 3)) * s, z + 0.09 * s * Math.sin(a), { chi: 0 }); l.scale.set(1, 1.7, 0.6); }
  };
  const gia = (x, y, z, n, w) => {                                        // nhãn giá nhỏ dọc mép kệ
    for (let i = 0; i < n; i++) bx(0.09, 0.05, 0.012, i % 3 ? 0xffffff : 0xf2e04a, x + i * w, y, z, { cast: false });
  };

  // ------------------------------------------------------------ phòng ngủ
  if (loai === 'phong_ngu') {
    sanNha(11, 8, van('#8a5a3a', '#7d5033'), -0.5);
    bx(11, 7, 0.14, 0xe0b48c, 0, 0, -2.6);                          // tường sau
    bx(0.14, 7, 8, 0xd6a87e, -3.6, 0, -0.5);                        // tường trái
    bx(11, 0.16, 0.06, 0x5a3a2a, 0, 0, -2.52);                      // len chân tường
    // cửa sổ + trăng
    bx(1.5, 1.9, 0.08, 0x3b2a22, -1.15, 1.1, -2.5);
    const kinh = M(0x000000, { emissive: 0x9fb6ff, emissiveIntensity: 1.1 }); g.userData.kinh.push(kinh);
    bx(1.3, 1.7, 0.06, 0, -1.15, 1.2, -2.46, { mat: kinh, cast: false });
    bx(0.06, 1.7, 0.08, 0x3b2a22, -1.15, 1.2, -2.44); bx(1.3, 0.06, 0.08, 0x3b2a22, -1.15, 2.0, -2.44);
    // đồng hồ treo tường
    const dh = new THREE.Group(); dh.position.set(0.45, 2.4, -2.5); g.add(dh);
    const mat = new THREE.Mesh(new THREE.CylinderGeometry(0.42, 0.42, 0.06, 24), M(0xfffaf0)); mat.rotation.x = Math.PI / 2; mat.castShadow = true; dh.add(mat);
    const vien = new THREE.Mesh(new THREE.TorusGeometry(0.42, 0.04, 8, 28), M(0x202020)); dh.add(vien);
    const kimG = new THREE.Group(); kimG.position.z = 0.05; dh.add(kimG);
    const kimP = new THREE.Group(); kimP.position.z = 0.06; dh.add(kimP);
    const k1 = new THREE.Mesh(new THREE.BoxGeometry(0.035, 0.22, 0.02), M(0x101010)); k1.position.y = 0.11; kimG.add(k1);
    const k2 = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.33, 0.02), M(0xc0392b)); k2.position.y = 0.165; kimP.add(k2);
    g.userData.update = (ts, canh) => {
      const gio = (canh && canh.gio !== undefined) ? canh.gio : 0;
      const nhanh = (canh && canh.dong_ho_nhanh) ? 1 : 0;
      kimG.rotation.z = -((gio / 12) * Math.PI * 2 + nhanh * ts * 0.6);
      kimP.rotation.z = -(gio * Math.PI * 2 + nhanh * ts * 7);
    };
    // áp phích
    bx(0.7, 0.95, 0.04, 0xf2c14e, 2.3, 1.3, -2.52); bx(0.5, 0.35, 0.05, 0xd1495b, 2.3, 1.75, -2.5); bx(0.5, 0.35, 0.05, 0x2e86ab, 2.3, 1.38, -2.5);
    // giường
    bx(2.7, 0.34, 1.8, 0x5a3a2a, 1.0, 0, -1.0);
    bx(0.14, 1.0, 1.8, 0x5a3a2a, -0.32, 0, -1.0);                  // đầu giường
    bx(2.5, 0.26, 1.7, 0xf0e9de, 1.0, 0.34, -1.0);
    bx(1.5, 0.12, 1.74, 0x3d6fa3, 1.55, 0.58, -1.0);                // chăn
    bx(0.62, 0.16, 0.9, 0xfdfdfd, 0.12, 0.60, -1.0);                // gối
    // tủ đầu giường + đèn ngủ
    bx(0.55, 0.62, 0.55, 0x6b4a36, 2.75, 0, -1.2);
    tru(0.12, 0.05, 0x333333, 2.75, 0.62, -1.2); tru(0.03, 0.34, 0x333333, 2.75, 0.66, -1.2);
    const den = tru(0.2, 0.26, 0, 2.75, 0.98, -1.2, { mat: sang(0xffc27a, 1.6), r2: 0.12, cast: false });
    const pl = new THREE.PointLight(0xffb36a, 1.6, 7, 1.6); pl.position.set(2.6, 1.3, -0.8); g.add(pl); g.userData.denNgu = [pl, den.material];
    // tủ quần áo + thảm
    bx(1.3, 2.7, 0.8, 0x6b4a36, -2.55, 0, -2.1); bx(0.05, 0.6, 0.03, 0xd9b46a, -2.5, 1.2, -1.68); bx(0.05, 0.6, 0.03, 0xd9b46a, -2.8, 1.2, -1.68);
    const tham = tru(1.0, 0.03, 0x8a4a5a, 0.6, 0.0, 0.7, { seg: 24 }); tham.scale.set(1.3, 1, 0.6);
    neo('truoc_giuong', [1.0, 0, 0.35]); neo('canh_giuong', [-0.1, 0, 0.35]); neo('tren_giuong', [1.0, 0.6, -1.0]); neo('cua_so', [-1.2, 0, 0.1]); neo('giua', [0.6, 0, 0.3]);
  }

  // ------------------------------------------------------------ văn phòng / góc học
  if (loai === 'van_phong') {
    sanNha(11, 8, van('#7b5a46', '#6d4e3b'), -0.5);
    bx(11, 7, 0.14, 0xeccf96, 0, 0, -2.6);
    bx(0.14, 7, 8, 0xe2c286, -3.6, 0, -0.5);
    bx(11, 0.16, 0.06, 0x5a3a2a, 0, 0, -2.52);
    // cửa sổ lớn
    bx(1.9, 1.7, 0.08, 0x3b2a22, 2.0, 1.2, -2.5);
    const kinh = M(0x000000, { emissive: 0xffe9b0, emissiveIntensity: 0.9 }); g.userData.kinh.push(kinh);
    bx(1.7, 1.5, 0.06, 0, 2.0, 1.3, -2.46, { mat: kinh, cast: false });
    bx(0.06, 1.5, 0.08, 0x3b2a22, 2.0, 1.3, -2.43);
    // kệ sách
    bx(1.6, 0.06, 0.36, 0x6b4a36, -1.2, 2.0, -2.35);
    const mauS = [0xc0392b, 0x2e86ab, 0xf2c14e, 0x4a7c59, 0x8e5ea2, 0xe67e22];
    for (let i = 0; i < 9; i++) bx(0.12, 0.34 + 0.1 * hash(i + 3), 0.26, mauS[i % 6], -1.85 + i * 0.16, 2.06, -2.35);
    bx(1.6, 0.06, 0.36, 0x6b4a36, -1.2, 2.7, -2.35);
    for (let i = 0; i < 7; i++) bx(0.13, 0.32 + 0.12 * hash(i + 9), 0.26, mauS[(i + 2) % 6], -1.8 + i * 0.18, 2.76, -2.35);
    // bàn
    bx(2.3, 0.07, 0.95, 0x9a6b45, 1.35, 0.72, -0.6);
    for (const sx of [0.35, 2.35]) for (const sz of [-0.2, -1.0]) bx(0.07, 0.72, 0.07, 0x5a3a2a, sx, 0, sz);
    // laptop
    bx(0.62, 0.03, 0.42, 0x888c94, 0.95, 0.79, -0.6);
    const mh = bx(0.62, 0.42, 0.03, 0x888c94, 0.95, 0.80, -0.78); mh.rotation.x = -0.18;
    const mhS = bx(0.56, 0.36, 0.01, 0, 0.95, 0.83, -0.763, { mat: sang(0xbfe3ff, 1.0), cast: false }); mhS.rotation.x = -0.18; g.userData.manHinh = mhS.material;
    // cốc + cây
    tru(0.07, 0.13, 0xffffff, 1.7, 0.79, -0.45); tru(0.09, 0.2, 0xb5651d, 2.15, 0.79, -0.9, { r2: 0.07 });
    cau(0.18, 0x3f8f4f, 2.15, 1.1, -0.9);
    // ghế
    bx(0.52, 0.07, 0.52, 0x2f4f6f, -0.12, 0.38, -0.6);
    bx(0.07, 0.62, 0.5, 0x2f4f6f, -0.4, 0.45, -0.6);
    tru(0.04, 0.38, 0x222222, -0.12, 0, -0.6);
    bx(0.5, 0.04, 0.5, 0x222222, -0.12, 0, -0.6);
    // đèn bàn
    tru(0.09, 0.03, 0x222222, 0.5, 0.79, -0.95); tru(0.02, 0.4, 0x222222, 0.5, 0.82, -0.95);
    const dd = tru(0.15, 0.14, 0, 0.5, 1.2, -0.95, { mat: sang(0xffd08a, 1.4), r2: 0.05, cast: false });
    const pl = new THREE.PointLight(0xffc37a, 1.0, 6, 1.7); pl.position.set(0.6, 1.4, -0.5); g.add(pl); g.userData.denNgu = [pl, dd.material];
    // thảm
    const tham = tru(1.2, 0.03, 0x9b4d4d, 0.3, 0.0, 0.6, { seg: 24 }); tham.scale.set(1.4, 1, 0.9);
    neo('ban_lam_viec', [-0.1, 0, -0.6]); neo('truoc_ban', [0.9, 0, 0.4]); neo('canh_ke_sach', [-1.4, 0, -0.3]); neo('giua', [0.6, 0, 0.4]);
  }

  // ------------------------------------------------------------ bếp
  if (loai === 'bep') {
    sanNha(11, 8, gach('#e6dccb', '#cdbfa8'), -0.5);
    bx(11, 7, 0.14, 0x7fb7ac, 0, 0, -2.6);
    bx(0.14, 7, 8, 0x74aaa0, -3.6, 0, -0.5);
    // tủ bếp dưới + mặt bàn
    bx(3.2, 0.9, 0.78, 0xf1e4cc, 1.5, 0, -2.15);
    bx(3.3, 0.07, 0.86, 0x555a63, 1.5, 0.9, -2.15);
    for (let i = 0; i < 4; i++) bx(0.03, 0.18, 0.02, 0x888888, 0.4 + i * 0.8, 0.6, -1.75);
    // tủ trên
    bx(3.2, 0.8, 0.45, 0xf1e4cc, 1.5, 2.1, -2.35);
    for (let i = 0; i < 5; i++) bx(0.03, 0.74, 0.02, 0xb9a98a, 0.0 + i * 0.64 + 0.32, 2.13, -2.12, { cast: false });
    for (let i = 0; i < 4; i++) bx(0.04, 0.14, 0.03, 0x8a7a5a, 0.62 + i * 0.64, 2.2, -2.1, { cast: false });
    // tủ lạnh
    bx(1.0, 2.1, 0.85, 0xe9edf0, -1.5, 0, -2.1);
    const cua = new THREE.Group(); cua.position.set(-1.0, 0, -1.68); g.add(cua);
    const canhCua = bx(0.96, 1.7, 0.08, 0xdfe5ea, -0.48, 0.2, 0, { to: cua });
    bx(0.05, 0.5, 0.04, 0x555555, -0.12, 0.9, 0.06, { to: cua });
    const trong = bx(0.86, 1.9, 0.02, 0, -1.5, 0.1, -1.69, { mat: sang(0xfff6d8, 0.0), cast: false });
    const plTL = new THREE.PointLight(0xfff0c0, 0, 4, 1.6); plTL.position.set(-1.3, 1.1, -1.2); g.add(plTL);
    // máy cà phê
    bx(0.5, 0.42, 0.4, 0x2b2b2b, 2.85, 0.97, -2.25); bx(0.4, 0.06, 0.34, 0xc0392b, 2.85, 1.39, -2.25);
    // hàng cốc
    const coc = [];
    for (let i = 0; i < 12; i++) { const c = tru(0.075, 0.14, i % 3 ? 0xffffff : 0xf2c14e, 0.45 + i * 0.17, 0.97, -2.0 - 0.0, { r2: 0.06, seg: 10 }); c.visible = false; coc.push(c); }
    g.userData.update = (ts, canh) => {
      const moTL = canh && canh.tu_lanh;
      const goc = moTL ? (1.35 * (0.5 + 0.5 * Math.sin(ts * 5.2 - 1.2 + 1.57))) : 0;
      cua.rotation.y = goc;
      plTL.intensity = moTL ? 2.2 * Math.min(1, goc / 0.5) : 0;
      trong.material.emissiveIntensity = moTL ? 1.2 * Math.min(1, goc / 0.4) : 0;
      const n = (canh && canh.coc) ? Math.min(12, Math.floor(ts * 2.3)) : 0;
      coc.forEach((c, i) => { c.visible = i < n; });
    };
    neo('truoc_tu_lanh', [-0.35, 0, -0.9]); neo('ben_may_ca_phe', [2.4, 0, -1.2]); neo('truoc_ban_bep', [1.2, 0, -0.7]); neo('giua', [0.4, 0, 0.1]);
  }

  // ------------------------------------------------------------ đường phố
  if (loai === 'duong_pho') {
    const duong = bx(24, 0.1, 3.2, 0x3a3a46, 0, -0.1, 2.3);
    for (let i = -6; i < 7; i++) bx(0.9, 0.012, 0.12, 0xe8e0c0, i * 1.9, 0.0, 2.4, { cast: false });
    bx(24, 0.16, 2.2, 0xb9b3a6, 0, -0.04, -0.7);                   // vỉa hè (mặt trên y=0.12)
    bx(24, 0.18, 0.1, 0x8d877b, 0, -0.04, 0.45);
    bx(24, 0.1, 6, 0x4a4036, 0, -0.1, -5.6);
    // toà nhà
    const toa = (x, w, h, d, c, z) => {
      const tex = veTex(128, 256, (x2, W, H) => {
        x2.fillStyle = opts.dem ? '#1c1c28' : '#cdb9a4'; x2.fillRect(0, 0, W, H);     // ban ngày/hoàng hôn: tường sáng, cửa kính xanh; ban đêm: tối, cửa sổ sáng đèn
        if (!opts.dem) { x2.fillStyle = 'rgba(255,255,255,.18)'; for (let r = 0; r < 12; r++) x2.fillRect(0, r * 20 + 2, W, 3); }
        for (let r = 0; r < 12; r++) for (let q = 0; q < 5; q++) {
          const lit = hash(r * 7 + q * 13 + x * 3) > 0.55;
          x2.fillStyle = opts.dem ? (lit ? (hash(r + q * 3 + x) > 0.5 ? '#ffd27a' : '#ffe9b0') : '#2a2f45') : (lit ? '#ffd9a0' : '#5f86b0');
          x2.fillRect(8 + q * 24, 8 + r * 20, 14, 12);
        }
      });
      const mat = M(c, { map: tex, emissiveMap: tex, emissive: 0xffffff, emissiveIntensity: opts.dem ? 0.9 : 0.35 });
      const b = bx(w, h, d, c, x, 0, z, { mat }); mat.map.wrapS = mat.map.wrapT = THREE.RepeatWrapping; mat.map.repeat.set(w / 1.4, h / 5);
      return b;
    };
    const cs = [0x8c6f5b, 0x5b7083, 0x9b8576, 0x6a7f6a, 0x7a5f68];
    for (let i = -6; i < 7; i++) toa(i * 2.3 + (hash(i) - 0.5) * 0.3, 2.0 + hash(i + 5) * 0.5, 4.5 + hash(i + 11) * 4.5, 1.6, cs[(i + 7) % 5], -2.4 - hash(i + 2) * 0.8);
    // cột đèn
    for (let i = -4; i < 5; i++) {
      tru(0.04, 2.6, 0x2a2a2a, i * 3.0, 0.12, -1.55);
      bx(0.5, 0.04, 0.04, 0x2a2a2a, i * 3.0 + 0.2, 2.7, -1.55);
      tru(0.1, 0.1, 0, i * 3.0 + 0.45, 2.62, -1.55, { mat: sang(0xffd08a, 2.0), cast: false });
    }
    // cây
    for (let i = -3; i < 4; i++) { tru(0.07, 0.7, 0x5a3a2a, i * 4.1 + 1.0, 0.12, -1.0); cau(0.42, 0x3f8f4f, i * 4.1 + 1.0, 1.0, -1.0); }
    // trăng/mặt trời
    const sun = new THREE.Mesh(new THREE.SphereGeometry(1.1, 16, 12), new THREE.MeshBasicMaterial({ color: opts.dem ? 0xfff2c8 : 0xffb066, fog: false }));
    sun.position.set(-2.5, 7, -14); g.add(sun);
    neo('via_he', [0, 0.12, -0.3]); neo('long_duong', [0, 0, 2.3]);
  }

  // ------------------------------------------------------------ lớp học
  if (loai === 'lop_hoc') {
    sanNha(14, 8, van('#c79a62', '#bb8f58'), -0.5);
    bx(14, 7, 0.14, 0xe6efd9, 0, 0, -2.6);                        // tường sau
    bx(14, 1.2, 0.18, 0x7fae8e, 0, 0, -2.52);                     // chân tường xanh
    bx(0.14, 7, 8, 0xdde8cf, -4.6, 0, -0.5);
    // bảng đen + khung gỗ + chữ phấn
    bx(4.3, 1.75, 0.1, 0x7a5232, 0, 1.3, -2.5);
    const txtBang = opts.bang_chu || '1 + 1 = ?';
    const bt = bang_chu(txtBang + '\n~ ~ ~', '#2f4d3f', '#f4f1dc', 512, 256, 700);
    bx(4.0, 1.5, 0.05, 0, 0, 1.42, -2.44, { mat: M(0xffffff, { map: bt, roughness: 1 }), cast: false });
    bx(3.8, 0.06, 0.16, 0x7a5232, 0, 1.28, -2.4);                  // máng phấn
    bx(0.14, 0.04, 0.06, 0xfdfdfd, -0.8, 1.34, -2.38); bx(0.1, 0.04, 0.05, 0xf2c14e, -0.5, 1.34, -2.38);
    // đồng hồ + dải chữ cái màu + cờ
    const dh = new THREE.Group(); dh.position.set(3.0, 3.75, -2.5); g.add(dh);
    const mat = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 0.06, 24), M(0xfffaf0)); mat.rotation.x = Math.PI / 2; dh.add(mat);
    const vien = new THREE.Mesh(new THREE.TorusGeometry(0.4, 0.04, 8, 28), M(0x202020)); dh.add(vien);
    const k1 = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.2, 0.02), M(0x101010)); k1.position.set(0, 0.1, 0.05); dh.add(k1);
    const k2 = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.3, 0.02), M(0xc0392b)); k2.position.set(0.1, 0.05, 0.06); k2.rotation.z = -1.1; dh.add(k2);
    const mauA = [0xe8503a, 0xf2c14e, 0x4a9bd1, 0x4a9d6a, 0xb467c8];
    for (let i = 0; i < 12; i++) bx(0.3, 0.3, 0.04, mauA[i % 5], -1.7 + i * 0.31, 3.25, -2.5);
    // cửa sổ hai bên (sáng ngoài trời)
    for (const wx of [-3.0, 3.2]) {
      bx(1.5, 1.7, 0.08, 0x7a5232, wx, 1.05, -2.5);
      const kinh = M(0x000000, { emissive: 0xcfe8ff, emissiveIntensity: 0.9 }); g.userData.kinh.push(kinh);
      bx(1.3, 1.5, 0.06, 0, wx, 1.15, -2.46, { mat: kinh, cast: false });
      bx(0.06, 1.5, 0.08, 0x7a5232, wx, 1.15, -2.43); bx(1.3, 0.06, 0.08, 0x7a5232, wx, 1.85, -2.43);
    }
    // bàn học sinh + ghế (3 bộ phía sau-trái)
    const banHS = (x, z, c) => {
      bx(0.9, 0.05, 0.55, c, x, 0.7, z);
      for (const dx of [-0.4, 0.4]) for (const dz of [-0.22, 0.22]) bx(0.04, 0.7, 0.04, 0x555a63, x + dx, 0, z + dz);
      bx(0.42, 0.05, 0.4, 0xe2894a, x, 0.42, z + 0.62); bx(0.42, 0.4, 0.05, 0xe2894a, x, 0.42, z + 0.82);
      bx(0.04, 0.42, 0.04, 0x555a63, x - 0.16, 0, z + 0.6); bx(0.04, 0.42, 0.04, 0x555a63, x + 0.16, 0, z + 0.6);
    };
    banHS(-3.3, -1.4, 0xd9b27c); banHS(-2.1, -1.4, 0xd9b27c); banHS(-0.9, -1.55, 0xd9b27c);
    banHS(-3.3, -0.5, 0xd9b27c);
    bx(0.3, 0.04, 0.22, 0x4a9bd1, -2.1, 0.75, -1.4); bx(0.22, 0.04, 0.3, 0xe8503a, -0.95, 0.75, -1.55);   // sách trên bàn
    // bàn giáo viên + táo + quả địa cầu
    bx(1.6, 0.07, 0.8, 0x9a6b45, 2.5, 0.78, -1.5);
    bx(1.5, 0.78, 0.7, 0x7d5033, 2.5, 0, -1.55);
    cau(0.1, 0xd93a3a, 2.0, 0.95, -1.5);
    tru(0.05, 0.3, 0x555a63, 3.0, 0.85, -1.55); cau(0.2, 0x4a9bd1, 3.0, 1.3, -1.55, { chi: 2 });
    // tủ sách cuối lớp
    bx(1.2, 2.0, 0.4, 0x8a5a3a, 4.2, 0, -2.3);
    for (let r = 0; r < 4; r++) for (let i = 0; i < 6; i++) bx(0.14, 0.32 + 0.08 * hash(r * 7 + i), 0.28, mauA[(i + r) % 5], 3.72 + i * 0.17, 0.12 + r * 0.46, -2.25);
    neo('bang', [0, 0, -1.6]); neo('ban_giao_vien', [1.4, 0, -0.5]); neo('ban_hoc', [-1.4, 0, -0.2]); neo('giua', [0, 0, 0.2]);
  }

  // ------------------------------------------------------------ công viên (ban ngày)
  if (loai === 'cong_vien') {
    bx(60, 0.2, 40, 0x83c66b, 0, -0.2, -8);                         // cỏ
    bx(60, 0.04, 2.6, 0xe9d8b0, 0, -0.03, 0.2);                     // lối đi
    bx(60, 0.05, 0.2, 0xcfbf98, 0, -0.03, 1.5); bx(60, 0.05, 0.2, 0xcfbf98, 0, -0.03, -1.1);
    // đồi xa
    cau(9, 0x6cb068, -10, -2.5, -22, { sc: [1.6, 0.6, 1], chi: 2 }); cau(8, 0x5ea85f, 6, -2.2, -24, { sc: [1.8, 0.55, 1], chi: 2 });
    cau(7, 0x76ba72, 18, -2.5, -20, { sc: [1.5, 0.5, 1], chi: 2 });
    // cây (thân + 3 tầng tán)
    const cay = (x, z, s, c) => {
      tru(0.12 * s, 1.2 * s, 0x7a5232, x, 0, z, { seg: 7 });
      cau(0.75 * s, c, x, 1.7 * s, z, { chi: 1 }); cau(0.55 * s, c + 0x0a0f0a, x + 0.25 * s, 2.25 * s, z + 0.1, { chi: 1 }); cau(0.5 * s, c - 0x050a05, x - 0.3 * s, 2.0 * s, z - 0.1, { chi: 1 });
    };
    const tan = [0x4a9d4e, 0x5aae52, 0x3f9048, 0x6bb85a];
    [[-4.2, -2.6, 1.5], [-2.4, -3.6, 1.2], [3.6, -3.0, 1.6], [5.4, -2.2, 1.2], [-6.5, -3.5, 1.7], [1.2, -5.5, 1.5], [7.5, -4.5, 1.8], [-1.0, -7.5, 1.9], [4, -8.5, 2]].forEach((a, i) => cay(a[0], a[1], a[2], tan[i % 4]));
    // bụi cây + hoa
    for (let i = 0; i < 9; i++) cau(0.32 + 0.1 * hash(i), 0x3f8f4f, -5 + i * 1.4 + hash(i + 4), 0.26, -1.9 - hash(i + 9) * 0.5, { sc: [1.3, 0.9, 1] });
    const mh = [0xe8503a, 0xf2c14e, 0xe0457b, 0xffffff, 0xb467c8];
    for (let i = 0; i < 38; i++) { const x = -5.5 + hash(i * 3) * 11, z = -1.6 - hash(i * 5 + 1) * 1.0; tru(0.012, 0.22, 0x3f8f4f, x, 0, z, { seg: 4 }); cau(0.05, mh[i % 5], x, 0.26, z, { chi: 0 }); }
    // ghế đá
    bx(1.5, 0.07, 0.42, 0xa0703f, 1.6, 0.45, -1.15); bx(1.5, 0.5, 0.06, 0xa0703f, 1.6, 0.52, -1.38, { rz: 0 });
    for (const dx of [-0.65, 0.65]) { bx(0.07, 0.46, 0.4, 0x3a3f4a, 1.6 + dx, 0, -1.15); bx(0.07, 0.62, 0.06, 0x3a3f4a, 1.6 + dx, 0.45, -1.38); }
    // cột đèn + thùng rác
    tru(0.04, 2.3, 0x2a2a2a, -2.2, 0, -1.5); tru(0.14, 0.2, 0, -2.2, 2.3, -1.5, { mat: sang(0xfff2c0, 1.0), r2: 0.08, cast: false });
    tru(0.17, 0.55, 0x4a8f6a, -3.2, 0, -1.3, { seg: 10 });
    // rào
    for (let i = -8; i < 9; i++) { bx(0.06, 0.8, 0.06, 0xf4f0e6, i * 0.7, 0, -2.2); } bx(12, 0.06, 0.05, 0xf4f0e6, 0, 0.55, -2.2); bx(12, 0.06, 0.05, 0xf4f0e6, 0, 0.25, -2.2);
    // mặt trời + mây
    const sunM = new THREE.Mesh(new THREE.SphereGeometry(1.4, 16, 12), new THREE.MeshBasicMaterial({ color: 0xfff1b8, fog: false })); sunM.position.set(-5, 9, -24); g.add(sunM);
    const may = (x, y, z, s) => { const gr = new THREE.Group(); gr.position.set(x, y, z); g.add(gr); for (const [dx, dy, r] of [[0, 0, 1], [1.0, -0.15, 0.8], [-1.0, -0.2, 0.75], [0.5, 0.35, 0.7]]) { const m = new THREE.Mesh(new THREE.IcosahedronGeometry(r * s, 1), new THREE.MeshBasicMaterial({ color: 0xffffff, fog: false })); m.position.set(dx * s, dy * s, 0); m.scale.y = 0.7; gr.add(m); } return gr; };
    const may1 = may(-3, 6.0, -18, 1.2), may2 = may(4, 7.5, -20, 1.5), may3 = may(10, 5.2, -17, 1.0);
    g.userData.update = (ts) => { may1.position.x = -3 + ts * 0.05; may2.position.x = 4 + ts * 0.035; may3.position.x = 10 + ts * 0.06; };
    neo('ghe', [1.6, 0, -0.5]); neo('loi_di', [0, 0, 0.3]); neo('goc_cay', [-3.8, 0, -1.2]);
  }

  // ------------------------------------------------------------ siêu thị
  if (loai === 'sieu_thi') {
    sanNha(16, 8, gach('#eceae2', '#d2d4d6'), -0.5);
    bx(16, 7, 0.14, 0xf1ece0, 0, 0, -2.6);
    bx(16, 0.35, 0.16, 0xe8503a, 0, 2.35, -2.52);                    // dải đỏ trên tường
    bx(16, 0.1, 0.16, 0xf2c14e, 0, 2.2, -2.52);
    const mauHang = [0xe8503a, 0xf2c14e, 0x4a9bd1, 0x4a9d6a, 0xb467c8, 0xe2894a, 0xf4efe6, 0x2f6fb5];
    // kệ lưng tường: 4 tầng hàng hoá
    const ke = (x, z, w, h = 1.9, mat = 0xdfe2e6) => {
      bx(w, h, 0.06, mat, x, 0, z - 0.2);                           // tấm lưng
      bx(0.06, h, 0.5, mat, x - w / 2, 0, z); bx(0.06, h, 0.5, mat, x + w / 2, 0, z);   // hai thành bên
      bx(w, 0.08, 0.5, 0x9aa0a8, x, 0, z);                         // chân kệ
      for (let r = 0; r < 4; r++) {
        bx(w - 0.06, 0.04, 0.46, 0x9aa0a8, x, 0.25 + r * 0.45, z + 0.0);
        const n = Math.floor(w / 0.2);
        for (let i = 0; i < n; i++) {
          const c = mauHang[Math.floor(hash(x * 3 + r * 17 + i * 5) * 8)], hh = 0.2 + 0.14 * hash(i + r * 9 + x);
          bx(0.15, hh, 0.2, c, x - w / 2 + 0.14 + i * 0.2, 0.29 + r * 0.45, z + 0.06, { m: { roughness: 0.5 } });
        }
      }
    };
    ke(-2.6, -2.3, 3.4); ke(0.9, -2.3, 3.4); ke(4.4, -2.3, 3.4);
    // kệ giữa (dãy hàng) hai bên lối đi
    ke(-3.6, -1.1, 2.4, 1.7); ke(3.6, -1.1, 2.4, 1.7);
    // bảng chỉ lối treo
    // Biển chỉ lối: mỗi biển một nhóm riêng (x = tâm biển). Máy đặt lại vị trí theo vùng camera nhìn thấy suốt cảnh
    // (datBien) nên biển luôn nằm TRỌN trong khung, không bị cắt mép. Biển dư (không đủ chỗ) bị ẩn.
    const dsBien = [];
    const bienTre = (x, txt, c) => {
      const bg = new THREE.Group(); g.add(bg);
      tru(0.012, 0.9, 0x555a63, -0.45, 3.15, -2.0, { seg: 4, to: bg }); tru(0.012, 0.9, 0x555a63, 0.45, 3.15, -2.0, { seg: 4, to: bg });
      const tx = bang_chu(txt, c, '#ffffff', 256, 96, 900);
      bx(1.1, 0.42, 0.05, 0, 0, 3.0, -2.0, { mat: M(0xffffff, { map: tx, roughness: 0.6 }), cast: false, to: bg });
      bg.position.x = x; dsBien.push(bg);
    };
    bienTre(-2.4, opts.bien_1 || 'RAU CỦ', '#3f8f4f'); bienTre(1.2, opts.bien_2 || 'ĐỒ UỐNG', '#2f6fb5'); bienTre(4.2, opts.bien_3 || 'BÁNH KẸO', '#d94f4f');
    g.userData.datBien = (L, R, an) => {      // an = true: ẩn hết biển (chữ lớn sẽ đè lên biển)          // [L, R] = đoạn trục x mà tâm biển được phép nằm để biển còn nguyên trong khung
      const rong = Math.max(0, R - L), cach = 1.45;
      const n = Math.max(1, Math.min(dsBien.length, Math.floor(rong / cach) + 1));
      const tam = (L + R) / 2;
      dsBien.forEach((b, i) => { b.visible = !an && i < n; b.position.x = tam + (i - (n - 1) / 2) * Math.min(cach, rong > 0 ? rong / Math.max(1, n - 1) : cach); });
    };
    // đèn dải trần
    for (const lx of [-3.2, 0.2, 3.6]) bx(1.6, 0.06, 0.2, 0, lx, 3.9, -1.2, { mat: sang(0xfffbe8, 1.4), cast: false });
    // tủ mát bên trái, quầy thu ngân bên phải
    bx(1.2, 1.9, 0.7, 0xd6e4ee, -5.2, 0, -1.9); bx(1.0, 1.7, 0.04, 0, -5.2, 0.1, -1.53, { mat: sang(0xdff3ff, 0.7), cast: false });
    bx(1.8, 0.95, 0.7, 0x4a6fa5, 5.6, 0, -1.0); bx(1.9, 0.06, 0.8, 0x3a3f4a, 5.6, 0.95, -1.0); bx(0.4, 0.3, 0.3, 0x2b2b2b, 6.1, 1.0, -1.0);
    // chậu cây + tháp táo
    for (let r = 0; r < 3; r++) for (let i = 0; i < 3 - r; i++) cau(0.12, 0xd93a3a, 1.9 + i * 0.26 + r * 0.13, 0.12 + r * 0.2 + 0.0, -0.4, { chi: 0 });
    bx(1.0, 0.1, 0.8, 0xa0703f, 2.15, 0, -0.4, { cast: true });
    neo('loi_di', [0, 0, 0.2]); neo('ke_tay_trai', [-1.4, 0, -0.5]); neo('thu_ngan', [3.3, 0, 0.0]);
  }

  // ------------------------------------------------------------ ngoài trời đêm (cắm trại)
  if (loai === 'dem_ngoai_troi') {
    bx(60, 0.2, 40, 0x24463f, 0, -0.2, -8);                          // đất cỏ tối
    const duoi = tru(2.6, 0.04, 0x3a3a34, 0.0, 0.0, -0.4, { seg: 24 }); duoi.receiveShadow = true;   // vòng đất quanh lửa
    // trăng + quầng sáng
    const trang = new THREE.Mesh(new THREE.SphereGeometry(1.5, 20, 14), new THREE.MeshBasicMaterial({ color: 0xfff6d8, fog: false })); trang.position.set(-3.2, 7.8, -22); g.add(trang);
    const quang = new THREE.Mesh(new THREE.CircleGeometry(4.6, 32), new THREE.MeshBasicMaterial({ map: veTex(128, 128, (x, w, h) => { const gr = x.createRadialGradient(64, 64, 0, 64, 64, 64); gr.addColorStop(0, 'rgba(255,246,216,0.55)'); gr.addColorStop(1, 'rgba(255,246,216,0)'); x.fillStyle = gr; x.fillRect(0, 0, w, h); }), transparent: true, depthWrite: false, fog: false }));
    quang.position.set(-3.2, 7.8, -21.9); g.add(quang);
    // sao
    const sp = new Float32Array(260 * 3);
    for (let i = 0; i < 260; i++) { sp[i * 3] = (hash(i) - 0.5) * 46; sp[i * 3 + 1] = 3.5 + hash(i + 77) * 13; sp[i * 3 + 2] = -24; }
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.BufferAttribute(sp, 3));
    const sao = new THREE.Points(sg, new THREE.PointsMaterial({ color: 0xffffff, size: 0.16, fog: false, sizeAttenuation: true })); g.add(sao);
    // núi xa
    cau(12, 0x16253a, -9, -4, -21, { sc: [1.6, 0.75, 1], chi: 2, m: { roughness: 1 } }); cau(10, 0x1a2c44, 8, -4, -22, { sc: [1.8, 0.7, 1], chi: 2, m: { roughness: 1 } });
    // thông
    const thong = (x, z, s) => { tru(0.1 * s, 0.7 * s, 0x4a3426, x, 0, z, { seg: 6 }); for (let i = 0; i < 3; i++) non((1.0 - i * 0.26) * s, 1.0 * s, 0x1f5a45, x, (0.6 + i * 0.7) * s, z, { seg: 7 }); };
    [[-4.8, -2.8, 1.5], [-3.3, -4.4, 1.9], [4.4, -3.2, 1.7], [3.2, -5.2, 2.1], [-6.6, -5.0, 2.2], [6.4, -4.2, 1.8], [0.2, -7.0, 2.4]].forEach(a => thong(a[0], a[1], a[2]));
    // lều
    const leu = non(1.5, 1.6, 0xe2894a, 3.1, 0, -1.9, { seg: 4, ry: Math.PI / 4 }); leu.scale.set(1.0, 1, 0.9);
    bx(0.5, 0.75, 0.05, 0x2a1d18, 3.1, 0.0, -1.35, { cast: false });
    bx(0.38, 0.6, 0.02, 0, 3.1, 0.04, -1.33, { mat: sang(0xffb04a, 0.9), cast: false });
    // lửa trại: củi + lửa + ánh sáng nhấp nháy
    const cui = [[0.0, 0.5], [1.05, -0.5], [2.1, 0.5], [-0.6, -0.2]];
    cui.forEach(([a, b]) => { const m = tru(0.07, 0.9, 0x5a3a24, 0, 0.12, -0.55, { seg: 6 }); m.rotation.order = 'YXZ'; m.rotation.set(Math.PI / 2, a, 0); });
    for (let i = 0; i < 9; i++) { const a = i / 9 * Math.PI * 2; cau(0.17, 0x7b7f86, Math.cos(a) * 0.62, 0.1, -0.55 + Math.sin(a) * 0.62, { chi: 0 }); }
    const lua = [];
    for (let i = 0; i < 4; i++) { const m = new THREE.Mesh(new THREE.IcosahedronGeometry(0.22 - i * 0.03, 0), new THREE.MeshBasicMaterial({ color: [0xff7a1a, 0xffa826, 0xffd24a, 0xfff0a0][i], fog: false })); m.position.set(0, 0.35 + i * 0.12, -0.55); g.add(m); lua.push(m); }
    const plLua = new THREE.PointLight(0xff8a30, 3.0, 9, 1.4); plLua.position.set(0, 0.7, -0.2); g.add(plLua);
    // đom đóm
    const dom = []; for (let i = 0; i < 12; i++) { const m = new THREE.Mesh(new THREE.SphereGeometry(0.035, 6, 6), new THREE.MeshBasicMaterial({ color: 0xe8ff7a, fog: false })); g.add(m); dom.push(m); }
    // khúc gỗ làm ghế
    tru(0.22, 0.55, 0x6b4a36, -0.95, 0, -0.45, { seg: 10 }); tru(0.22, 0.55, 0x6b4a36, 0.95, 0, -0.45, { seg: 10 });
    g.userData.update = (ts) => {
      lua.forEach((m, i) => { const s = 1 + 0.25 * Math.sin(ts * (9 + i * 3) + i * 1.7); m.scale.set(s * 0.9, s * (1.05 + 0.15 * Math.sin(ts * 11 + i)), s * 0.9); m.position.x = 0.04 * Math.sin(ts * 7 + i * 2); });
      plLua.intensity = (g.userData.lua_tat ? 0.0 : 3.0 + 0.7 * Math.sin(ts * 13) + 0.5 * Math.sin(ts * 7.3 + 1));
      dom.forEach((m, i) => { m.position.set(-4 + hash(i) * 8 + 0.4 * Math.sin(ts * 0.8 + i * 3), 0.6 + hash(i + 40) * 1.6 + 0.3 * Math.sin(ts * 1.1 + i), -2.6 + hash(i + 80) * 1.2); m.visible = Math.sin(ts * 2 + i * 5) > -0.3; });
    };
    neo('lua_trai_trai', [-1.0, 0, -0.1]); neo('lua_trai_phai', [1.0, 0, -0.1]); neo('truoc_leu', [2.6, 0, -0.2]); neo('gan_lua', [-0.9, 0, 0.1]);
  }


  // ================================================================ bản 1.1: thêm chi tiết nhỏ cho các bối cảnh hay dùng
  // Mỗi khối chỉ THÊM vật (không đổi điểm neo, không đổi vật cũ): video cũ vẫn dựng như trước, chỉ giàu chi tiết hơn.
  if (loai === 'bep') {
    tam(11, 3.0, lapDay(hoaGach('#e9f1ee', '#9db8b0', 'rgba(255,255,255,.55)'), 11, 3.0, 0.9, 0.9), 0, 0.97, -2.525);                         // ốp gạch men sau bếp (tường cao 3,97 m)
    bx(11, 0.06, 0.07, 0x8a6a4a, 0, 0.9, -2.5, { cast: false });
    // cửa sổ có nắng + rèm
    bx(1.3, 1.5, 0.07, 0x5a3a2a, -2.95, 1.25, -2.5);
    { const kinh = M(0x000000, { emissive: 0xffe3b0, emissiveIntensity: 0.9 }); g.userData.kinh.push(kinh); bx(1.12, 1.32, 0.05, 0, -2.95, 1.34, -2.46, { mat: kinh, cast: false }); }
    bx(0.05, 1.32, 0.07, 0x5a3a2a, -2.95, 1.34, -2.43); bx(1.12, 0.05, 0.07, 0x5a3a2a, -2.95, 1.95, -2.43);
    bx(0.3, 1.7, 0.1, 0xe8a04a, -3.45, 1.0, -2.4); bx(0.3, 1.7, 0.1, 0xe8a04a, -2.45, 1.0, -2.4);
    // bảng phấn thực đơn + giá treo đồ + kệ gia vị
    tranh(1.85, 1.3, -2.49, 0.95, 0.62, veChu(T(['MENU', 'CÀ PHÊ · TRÀ', 'SỮA · BÁNH'], ['MENU', 'COFFEE · TEA', 'MILK · CAKE']), '#2f3d36', '#f4f1dc', 700), 0x7a5232);
    bx(1.15, 0.03, 0.05, 0x3a3a3a, 0.62, 1.95, -2.48, { cast: false });
    for (let i = 0; i < 5; i++) tru(0.006, 0.12, 0x3a3a3a, 0.18 + i * 0.22, 1.83, -2.45, { seg: 4, cast: false });
    tru(0.012, 0.3, 0x9a9aa0, 0.18, 1.55, -2.45, { seg: 6 }); cau(0.06, 0x9a9aa0, 0.18, 1.52, -2.45, { chi: 1 });                                 // muôi
    bx(0.07, 0.24, 0.015, 0xd99a4a, 0.4, 1.6, -2.45); tru(0.1, 0.03, 0x2a2a30, 0.62, 1.58, -2.45, { rx: Math.PI / 2, seg: 14 });                       // xẻng gỗ + chảo
    bx(0.04, 0.2, 0.02, 0x2a2a30, 0.62, 1.7, -2.45, { rz: 0 }); tru(0.012, 0.3, 0x9a9aa0, 0.84, 1.55, -2.45, { seg: 6 }); cau(0.05, 0x9a9aa0, 0.84, 1.52, -2.45, { chi: 1 });
    for (let i = 0; i < 4; i++) tru(0.045, 0.14, [0xe8503a, 0xf2c14e, 0x4a9d6a, 0xf4efe6][i], 0.25 + i * 0.13, 0.97, -2.44, { r2: 0.04, seg: 10 });   // lọ gia vị
    // đồ trên bàn bếp
    tru(0.1, 0.2, 0xd9434f, 1.0, 0.97, -2.28, { r2: 0.08, seg: 14 }); bx(0.2, 0.025, 0.025, 0xd9434f, 1.1, 1.12, -2.28); bx(0.03, 0.12, 0.02, 0x222222, 0.88, 1.0, -2.28);   // ấm đun
    bx(0.3, 0.17, 0.2, 0xc9ced4, 2.35, 0.97, -2.3); bx(0.07, 0.02, 0.12, 0x222222, 2.28, 1.14, -2.3, { cast: false }); bx(0.07, 0.02, 0.12, 0x222222, 2.42, 1.14, -2.3, { cast: false });   // máy nướng bánh
    tru(0.15, 0.1, 0xf1e4cc, 1.45, 0.97, -2.18, { r2: 0.11, seg: 14 }); [[0xe8503a, -0.05], [0xf2c14e, 0.04], [0x6bb85a, 0.0]].forEach(([c, dx], i) => cau(0.05, c, 1.45 + dx, 1.1 + (i === 2 ? 0.04 : 0), -2.18 + (i - 1) * 0.04, { chi: 0 }));
    chau(3.0, 0.97, -2.2, 1.0);
    bx(0.5, 0.025, 0.3, 0xb5865a, 0.55, 0.97, -2.15);                                                                                              // thớt
    // vật nhỏ trên cửa tủ lạnh: ghi chú, nam châm, ảnh
    bx(0.14, 0.14, 0.01, 0xffe36e, -1.35, 1.55, -1.68, { cast: false }); bx(0.14, 0.14, 0.01, 0xff9ec4, -1.15, 1.35, -1.68, { cast: false }); bx(0.2, 0.15, 0.01, 0xffffff, -1.3, 1.1, -1.68, { cast: false });
    cau(0.03, 0xe8503a, -1.2, 1.56, -1.67, { chi: 0 }); cau(0.03, 0x2f6fb5, -1.42, 1.3, -1.67, { chi: 0 });
    // đèn thả ấm + đồng hồ + thảm
    denTreo(0.9, 3.0, -1.6, 0xffc27a, 1.7, 0.2, 1.0); denTreo(2.3, 3.0, -1.6, 0xffc27a, 1.7, 0.2, 1.0);
    const plB = new THREE.PointLight(0xffb46a, 1.5, 7, 1.5); plB.position.set(1.6, 2.7, -1.2); g.add(plB);
    { const dh = new THREE.Group(); dh.position.set(3.35, 3.35, -2.45); g.add(dh);
      const mt = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.05, 24), M(0xfffaf0)); mt.rotation.x = Math.PI / 2; dh.add(mt);
      dh.add(new THREE.Mesh(new THREE.TorusGeometry(0.28, 0.035, 8, 24), M(0x202020)));
      const k1 = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.16, 0.02), M(0x101010)); k1.position.set(0, 0.08, 0.05); dh.add(k1);
      const k2 = new THREE.Mesh(new THREE.BoxGeometry(0.02, 0.22, 0.02), M(0xc0392b)); k2.position.set(0.08, 0.05, 0.06); k2.rotation.z = -1.0; dh.add(k2); }
    const th1 = tru(0.95, 0.025, 0x9c6a58, 1.5, 0.0, -0.4, { seg: 28 }); th1.scale.set(1.25, 1, 0.5);
    bx(0.4, 0.5, 0.4, 0x6b4a36, -0.7, 0, -1.2); tru(0.17, 0.04, 0xe8c9a0, -0.7, 0.5, -1.2, { seg: 12 });                                         // ghế đẩu
  }

  if (loai === 'van_phong') {
    bx(11, 1.0, 0.05, 0xb88a62, 0, 0, -2.52, { cast: false });                                                                                      // ốp gỗ chân tường
    bx(11, 0.06, 0.09, 0x8a5a3a, 0, 1.0, -2.5, { cast: false });
    tam(11, 2.9, lapDay(hoaSoc('#efd9a6', '#e6c98a', 10), 11, 2.9, 1.1, 1.1), 0, 1.06, -2.525);                                                         // giấy dán tường sọc nhạt
    tranh(0.3, 1.55, -2.5, 0.8, 0.52, veCanhDong, 0x5a3a2a);
    tranh(0.3, 2.3, -2.5, 0.52, 0.52, veTim, 0xf4f1e8);
    tranh(2.0, 3.2, -2.5, 0.8, 0.4, veChu(T(['HÔM NAY', 'LÀM GÌ?'], ['TODAY', 'TO DO']), '#2f6fb5', '#ffffff', 900), 0x1f3a5f);
    // cửa sổ có rèm lá sách + nắng
    for (let i = 0; i < 7; i++) bx(1.74, 0.045, 0.05, 0xf4efe6, 2.0, 2.78 - i * 0.075, -2.4, { cast: false });
    bx(1.74, 0.03, 0.05, 0xcfc8b8, 2.0, 2.18, -2.4, { cast: false });
    const plV = new THREE.PointLight(0xbcd8ff, 0.9, 6, 1.6); plV.position.set(2.0, 2.2, -1.4); g.add(plV);
    // đồ trên bàn
    bx(0.5, 0.36, 0.03, 0x2b2f3a, 1.7, 0.8, -0.82); bx(0.46, 0.3, 0.01, 0, 1.7, 0.83, -0.8, { mat: sang(0xaed4ff, 0.8), cast: false }); bx(0.14, 0.04, 0.1, 0x2b2f3a, 1.7, 0.79, -0.82);   // màn hình thứ hai
    tru(0.05, 0.1, 0xd9434f, 1.2, 0.79, -0.3, { r2: 0.045, seg: 10 }); bx(0.02, 0.05, 0.01, 0xd9434f, 1.27, 0.84, -0.3);                              // cốc
    tru(0.05, 0.12, 0x3f7fd0, 2.1, 0.79, -0.4, { seg: 10 }); for (const [dx, c] of [[-0.012, 0xf2c14e], [0.012, 0xd9434f]]) tru(0.006, 0.18, c, 2.1 + dx, 0.88, -0.4, { seg: 4 });   // hộp bút
    bx(0.3, 0.05, 0.22, 0xffffff, 1.0, 0.79, -0.25, { m: { roughness: 0.6 } }); bx(0.3, 0.03, 0.22, 0xf4efe6, 1.02, 0.84, -0.26, { ry: 0.12 });         // xấp giấy
    bx(0.2, 0.06, 0.12, 0x333840, 2.35, 0.79, -0.75); tru(0.04, 0.03, 0x333840, 2.35, 0.85, -0.75, { seg: 8 });                                       // điện thoại bàn
    chau(2.62, 0.0, -0.9, 1.7, 0xc08a58, 0x3f8f4f);                                                                                                   // cây cạnh bàn
    // tủ hồ sơ + thảm chân ghế
    bx(0.6, 1.3, 0.5, 0x8a929c, -2.4, 0, -2.2); for (let i = 0; i < 3; i++) { bx(0.5, 0.35, 0.02, 0xa4acb5, -2.4, 0.07 + i * 0.4, -1.94); bx(0.16, 0.03, 0.03, 0x555a63, -2.4, 0.22 + i * 0.4, -1.92); }
    // đèn bàn rực hơn (ánh ấm) + bảng ghim
    tranh(-0.8, 1.1, -2.49, 0.9, 0.55, veGhiChu, 0x6b4a36);
  }

  if (loai === 'sieu_thi') {
    // nhãn giá dọc các tầng kệ + biển khuyến mãi + gương cầu góc + giỏ
    for (const [kx, kw] of [[-2.6, 3.4], [0.9, 3.4], [4.4, 3.4]]) for (let r = 0; r < 4; r++) gia(kx - kw / 2 + 0.2, 0.27 + r * 0.45, -2.06, Math.floor(kw / 0.34), 0.34);
    for (const kx of [-3.6, 3.6]) for (let r = 0; r < 4; r++) gia(kx - 1.0, 0.27 + r * 0.45, -0.84, 7, 0.32);
    tranh(-0.6, 2.55, -2.47, 1.1, 0.4, veChu(T(['ƯU ĐÃI HÔM NAY'], ['TODAY\'S DEALS']), '#d94f4f', '#fff5c0', 900), 0x7a1f1f);
    tranh(2.9, 2.55, -2.47, 0.8, 0.4, veChu(T(['TƯƠI MỚI'], ['FRESH']), '#3f8f4f', '#ffffff', 900), 0x1f4a2a);
    { const gc = new THREE.Mesh(new THREE.SphereGeometry(0.28, 14, 10, 0, Math.PI * 2, 0, Math.PI / 2), M(0xd6e4f0, { metalness: 0.1, roughness: 0.2, emissive: 0x6f8fb0, emissiveIntensity: 0.5 })); gc.rotation.x = Math.PI / 2; gc.position.set(-1.9, 3.45, -2.1); g.add(gc);
      tru(0.012, 0.6, 0x555a63, -1.9, 3.2, -2.2, { seg: 4, rz: 0.6 }); }
    for (let i = 0; i < 4; i++) bx(0.46, 0.17, 0.3, 0xe8503a, -0.2, i * 0.17, -0.4, { m: { roughness: 0.5 } });                                          // chồng giỏ đỏ
    bx(0.5, 0.05, 0.34, 0x9aa0a8, -0.2, 0.68, -0.4); tru(0.01, 0.4, 0x9aa0a8, -0.2, 0.7, -0.4, { seg: 4 });
    // sạp trái cây: thùng + quả
    bx(1.0, 0.3, 0.6, 0xa0703f, 2.9, 0, -0.5); bx(0.9, 0.04, 0.5, 0xc89868, 2.9, 0.3, -0.5);
    for (let i = 0; i < 12; i++) cau(0.07, [0xff8a2a, 0xf2c14e, 0x6bb85a][i % 3], 2.55 + (i % 6) * 0.14, 0.4 + (i > 5 ? 0.1 : 0), -0.55 + (i > 5 ? 0.08 : -0.08), { chi: 0 });
    tranh(2.3, 0.7, -0.15, 0.5, 0.24, veChu(T(['CAM · XOÀI'], ['ORANGES · MANGO']), '#ffffff', '#d94f4f', 900), 0x5a3a2a);
    // biển số lối đi treo trần
    for (const [bx0, n] of [[-2.0, '1'], [1.9, '2']]) { bx(0.04, 0.4, 0.04, 0x555a63, bx0, 3.5, -1.5, { cast: false }); tam(0.34, 0.34, veTex(64, 64, veChu([n], '#2f6fb5', '#ffffff', 900)), bx0 - 0.17, 3.15, -1.47); }
    // vạch vàng chỉ lối trên sàn
    bx(16, 0.012, 0.1, 0xf2c14e, 0, 0, -0.1, { cast: false }); bx(16, 0.012, 0.1, 0xf2c14e, 0, 0, 1.6, { cast: false });
    // ánh sáng lạnh từ tủ mát + ánh ấm từ khu bánh
    const plS1 = new THREE.PointLight(0xc8e6ff, 0.9, 6, 1.7); plS1.position.set(-2.8, 1.8, 0); g.add(plS1);
    const plS2 = new THREE.PointLight(0xffc27a, 0.9, 6, 1.7); plS2.position.set(2.6, 1.8, 0.3); g.add(plS2);
  }

  if (loai === 'phong_ngu') {
    tam(11, 4.4, lapDay(hoaSoc('#f0d3b0', '#e8c29a', 10), 11, 4.4, 1.1, 1.1), 0, 0.16, -2.525);                                                         // giấy dán tường sọc
    // rèm cửa sổ (hai bên) + bệ cửa sổ
    bx(0.35, 2.1, 0.12, 0xb8587a, -1.95, 0.95, -2.38); bx(0.35, 2.1, 0.12, 0xb8587a, -0.35, 0.95, -2.38); bx(1.9, 0.06, 0.18, 0xe8d9c4, -1.15, 0.98, -2.4);
    // dây đèn nhỏ, tranh, kệ sách nhỏ, thú bông
    dayDen(-0.6, 3.0, 3.25, -2.44, 14, 0xffd9a0, 0.4);
    tranh(1.4, 1.6, -2.49, 0.7, 0.5, veCanhDong, 0xf4f1e8); tranh(2.55, 2.55, -2.49, 0.45, 0.45, veTron, 0x222222);
    bx(1.0, 0.05, 0.25, 0x6b4a36, 0.2, 2.7, -2.38); for (let i = 0; i < 5; i++) bx(0.1, 0.22 + 0.04 * (i % 3), 0.18, [0xe8503a, 0x2f6fb5, 0xf2c14e, 0x4a9d6a, 0xb467c8][i], -0.15 + i * 0.13, 2.75, -2.38);
    cau(0.2, 0xe0a070, 2.05, 0.8, -1.7, { chi: 1 }); cau(0.12, 0xe0a070, 2.05, 1.04, -1.6, { chi: 1 }); cau(0.05, 0xe0a070, 1.94, 1.12, -1.58, { chi: 0 }); cau(0.05, 0xe0a070, 2.16, 1.12, -1.58, { chi: 0 });   // gấu bông
    bx(0.5, 0.18, 0.5, 0xf2c14e, 1.9, 0.6, -1.2, { rz: 0 }); bx(0.5, 0.14, 0.5, 0xd9434f, 1.35, 0.6, -0.6, { ry: 0.5 });                                  // gối màu
    bx(0.24, 0.07, 0.1, 0x6b8ec9, -0.9, 0, 0.9); bx(0.24, 0.07, 0.1, 0x6b8ec9, -0.62, 0, 0.9);                                                        // dép
    chau(-3.1, 0.0, -2.0, 1.8, 0xc08a58, 0x3f8f4f);
    const plN = new THREE.PointLight(0xffc27a, 0.8, 6, 1.6); plN.position.set(0.8, 3.0, -1.6); g.add(plN);
  }

  if (loai === 'lop_hoc') {
    tam(14, 1.5, lapDay(hoaCham('#e6efd9', '#d6e3c4'), 14, 1.5, 0.8, 0.8), 0, 3.3, -2.525);                                                              // phần tường trên có hoạ tiết
    tranh(-3.2, 2.2, -2.49, 0.7, 0.9, veChuCai, 0x7a5232); tranh(3.6, 1.9, -2.49, 0.9, 0.7, veBanDo, 0x7a5232);
    tranh(2.0, 2.65, -2.49, 0.6, 0.45, veGhiChu, 0x7a5232);
    tranh(-1.7, 2.75, -2.49, 1.4, 0.42, veChu(T(['LỚP HỌC VUI'], ['FUN CLASS']), '#f2c14e', '#7a3b12', 900), 0x7a5232);
    for (let i = 0; i < 7; i++) { const m = new THREE.Mesh(new THREE.ConeGeometry(0.1, 0.01, 5), new THREE.MeshBasicMaterial({ color: [0xffd84a, 0xff9ec4, 0x8fe0ff][i % 3] })); m.rotation.x = Math.PI / 2; m.position.set(-1.0 + i * 0.5, 3.1 + 0.1 * Math.sin(i * 2), -2.44); g.add(m); }
    for (const cx of [-3.0, 3.2]) { bx(0.3, 1.8, 0.1, 0xe8503a, cx - 0.9, 0.0 + 0.2, -2.38); bx(0.3, 1.8, 0.1, 0xe8503a, cx + 0.9, 0.2, -2.38); }   // rèm đỏ hai bên cửa sổ
    // balô treo cạnh cửa + ống bút trên bàn giáo viên + cây
    bx(0.32, 0.4, 0.14, 0x2f6fb5, 4.0, 1.1, -2.4); bx(0.22, 0.16, 0.06, 0xf2c14e, 4.0, 1.2, -2.3);
    tru(0.06, 0.12, 0xd9434f, 2.9, 0.85, -1.3, { seg: 10 }); for (const [dx, c] of [[-0.015, 0xf2c14e], [0.015, 0x2f6fb5]]) tru(0.006, 0.2, c, 2.9 + dx, 0.95, -1.3, { seg: 4 });
    chau(3.9, 0.0, -1.2, 1.9, 0xc9684a, 0x3f8f4f);
    const plL = new THREE.PointLight(0xfff0cc, 0.9, 7, 1.6); plL.position.set(0.5, 3.2, -0.8); g.add(plL);
  }

  if (loai === 'cong_vien') {
    tranh(-1.15, 1.7, -2.12, 0.9, 0.5, veChu(T(['CÔNG VIÊN', 'XANH'], ['GREEN', 'PARK']), '#3f7f5a', '#fff6d8', 900), 0x5a3a2a);                                              // biển công viên
    tru(0.03, 1.7, 0x5a3a2a, -1.6, 0, -2.12, { seg: 6 }); tru(0.03, 1.7, 0x5a3a2a, -0.7, 0, -2.12, { seg: 6 });
    bx(1.4, 0.03, 1.0, 0xd9434f, 0.4, 0.0, 0.9, { cast: false }); bx(1.4, 0.032, 0.14, 0xf4efe6, 0.4, 0.0, 0.9, { cast: false }); bx(0.14, 0.033, 1.0, 0xf4efe6, 0.4, 0.0, 0.9, { cast: false });   // khăn trải cỏ
    for (let i = 0; i < 26; i++) { const x = -4.5 + hash(i * 7) * 9, z = 1.7 + hash(i * 3 + 2) * 0.9; tru(0.012, 0.18, 0x3f8f4f, x, 0, z, { seg: 4 }); cau(0.045, [0xe8503a, 0xf2c14e, 0xe0457b, 0xffffff, 0xb467c8][i % 5], x, 0.2, z, { chi: 0 }); }
    for (let i = 0; i < 18; i++) cau(0.07, 0xb9b4a6, -3.6 + i * 0.45, 0.03, 1.55, { chi: 0, sc: [1.4, 0.6, 1] });
    tru(0.05, 2.0, 0x2a2a2a, 3.9, 0, -1.7); tru(0.2, 0.18, 0, 3.9, 2.0, -1.7, { mat: sang(0xfff2c0, 1.2), r2: 0.1, cast: false });
    for (const [bxp, c] of [[-4.4, 0xe8503a], [-4.2, 0xf2c14e], [-4.0, 0x2f6fb5]]) { cau(0.18, c, bxp, 2.5, -1.4, { chi: 1 }); tru(0.004, 1.3, 0x555555, bxp, 1.2, -1.4, { seg: 3, cast: false }); }   // bóng bay
    for (let i = 0; i < 5; i++) { const m = new THREE.Mesh(new THREE.PlaneGeometry(0.12, 0.08), new THREE.MeshBasicMaterial({ color: [0xff9ec4, 0xffd84a, 0xffffff][i % 3], side: THREE.DoubleSide })); m.position.set(-2.4 + i * 1.3, 1.4 + 0.3 * Math.sin(i * 2.3), -1.4); m.rotation.z = i; g.add(m); }
  }

  if (loai === 'duong_pho') {
    tranh(-1.4, 1.5, -1.95, 0.9, 0.36, veChu(T(['TIỆM BÁNH'], ['BAKERY']), '#d9434f', '#fff5c0', 900), 0x222222);
    tranh(1.6, 1.5, -1.95, 0.9, 0.36, veChu(T(['CÀ PHÊ'], ['COFFEE']), '#2f6fb5', '#ffffff', 900), 0x222222);
    bx(0.5, 0.5, 0.5, 0x4a8f6a, 3.4, 0.12, -0.3);
  }


  // ---- bản 1.1: tối góc tiếp giáp sàn-tường (giả đổ bóng môi trường) + chùm nắng qua cửa sổ, giúp cảnh có chiều sâu
  const goiAO = (z0, rong, cao, x0, x1) => {
    const tx = veTex(8, 64, (x, w, h) => { const gr = x.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(10,4,16,0)'); gr.addColorStop(1, 'rgba(10,4,16,.5)'); x.fillStyle = gr; x.fillRect(0, 0, w, h); });
    const mat = () => new THREE.MeshBasicMaterial({ map: tx, transparent: true, depthWrite: false, toneMapped: false, fog: false });
    const san = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, rong), mat()); san.rotation.x = -Math.PI / 2; san.position.set((x0 + x1) / 2, 0.012, z0 + rong / 2); san.rotation.z = Math.PI; g.add(san);
    const tg = new THREE.Mesh(new THREE.PlaneGeometry(x1 - x0, cao), mat()); tg.position.set((x0 + x1) / 2, cao / 2, z0 + 0.02); tg.rotation.z = Math.PI; g.add(tg);
  };
  const chum = (a, b, c, d, op = 0.22, mau = '255,236,190') => {   // 4 điểm (trên-trái, trên-phải, dưới-phải, dưới-trái): dải sáng mờ cộng thêm
    const tx = veTex(8, 64, (x, w, h) => { const gr = x.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, 'rgba(' + mau + ',.9)'); gr.addColorStop(1, 'rgba(' + mau + ',0)'); x.fillStyle = gr; x.fillRect(0, 0, w, h); });
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([...a, ...b, ...c, ...d]), 3));
    geo.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 1, 1, 1, 1, 0, 0, 0]), 2)); geo.setIndex([0, 1, 2, 0, 2, 3]);
    const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: tx, transparent: true, opacity: op, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, toneMapped: false, fog: false })); g.add(m); return m;
  };
  if (['bep', 'van_phong', 'phong_ngu', 'lop_hoc', 'sieu_thi'].includes(loai)) goiAO(-2.53, 1.6, 0.9, -6, 6);
  if (loai === 'van_phong') chum([1.15, 2.85, -2.4], [2.85, 2.85, -2.4], [1.9, 0.02, 0.4], [0.2, 0.02, 0.4], 0.20);
  if (loai === 'phong_ngu') chum([-1.75, 2.0, -2.4], [-0.55, 2.0, -2.4], [0.5, 0.02, 0.5], [-0.9, 0.02, 0.5], 0.16, '255,200,150');
  if (loai === 'lop_hoc') { chum([2.5, 2.0, -2.4], [3.9, 2.0, -2.4], [3.0, 0.02, 0.6], [1.7, 0.02, 0.6], 0.16); chum([-3.7, 2.0, -2.4], [-2.3, 2.0, -2.4], [-1.9, 0.02, 0.6], [-3.3, 0.02, 0.6], 0.16); }

  // ------------------------------------------------------------ vật thể tự khai báo trong JSON
  for (const v of (opts.vat || [])) {
    const c = typeof v.mau === 'string' ? parseInt(v.mau.replace('#', ''), 16) : (v.mau || 0xcccccc);
    const p = v.vi_tri || [0, 0, 0], s = v.co || [0.5, 0.5, 0.5];
    if (v.loai === 'cau') cau(s[0], c, p[0], p[1] + s[0], p[2]);
    else if (v.loai === 'tru') tru(s[0], s[1], c, p[0], p[1], p[2]);
    else if (v.loai === 'non') non(s[0], s[1], c, p[0], p[1], p[2]);
    else bx(s[0], s[1], s[2], c, p[0], p[1], p[2]);
  }
  return g;
}

// ---------------------------------------------------------------- ánh sáng theo kiểu
export const ANH_SANG = {
  am_toi:  { nen: [0x2b1d33, 0x56384a], mat: 0xffc890, cuong: 2.3, vi: [3, 6, 5], hemi: [0xb3a0d8, 0x7a5a50, 1.45], mo: [0x2b1d33, 9, 26], tint: [0.98, 0.95, 0.95], kinh: 0x8fa8ff, den: 1.0, dem: true, fill: 0x7f9bff, fi: 0.35, g1: '255,170,100,.30', g2: '70,90,220,.30' },
  ngay:    { nen: [0xf6d8a6, 0xf9ecd0], mat: 0xffe6b8, cuong: 2.7, vi: [-2.5, 7, 5], hemi: [0xfff3e0, 0xb59470, 1.1], mo: [0xf6dcae, 14, 34], tint: [1, 0.98, 0.95], kinh: 0xfff0b8, den: 0.15, dem: false, fill: 0x9fc0ff, fi: 0.55, g1: '255,205,130,.36', g2: '90,130,255,.20' },
  hoang_hon: { nen: [0xff9a55, 0xffd29a], mat: 0xff9c4a, cuong: 2.3, vi: [-5, 3.2, 4], hemi: [0xffcfa0, 0x6a4a5a, 0.9], mo: [0xffb97a, 10, 30], tint: [1, 0.93, 0.86], kinh: 0xffc27a, den: 0.6, dem: false, fill: 0x8ea8ff, fi: 0.5, g1: '255,150,70,.38', g2: '90,100,230,.24' },
  binh_minh: { nen: [0xffc78a, 0xfff0cf], mat: 0xffd9a0, cuong: 2.4, vi: [3, 5, 5], hemi: [0xfff0dd, 0xc9a07a, 1.1], mo: [0xffd8a8, 12, 32], tint: [1, 0.97, 0.92], kinh: 0xffe2a0, den: 0.1, dem: false, fill: 0x9fc0ff, fi: 0.5, g1: '255,200,120,.34', g2: '110,150,255,.18' },
  dem_xanh: { nen: [0x0b1330, 0x1e2d5a], mat: 0x9ab0ff, cuong: 1.5, vi: [-3, 6, 4], hemi: [0x7488cc, 0x3a3050, 1.0], mo: [0x0b1330, 8, 24], tint: [0.84, 0.88, 1.0], kinh: 0x7f9bff, den: 0.3, dem: true, fill: 0xffa860, fi: 0.25, g1: '255,170,90,.30', g2: '50,80,220,.34' },
  troi_xanh: { nen: [0x6ec3ff, 0xd8f1ff], mat: 0xfff4d6, cuong: 2.7, vi: [-3, 8, 5], hemi: [0xdff1ff, 0x8fbf70, 1.15], mo: [0xcdeaff, 18, 50], tint: [1, 1, 1], kinh: 0xfff0b8, den: 0.0, dem: false, fill: 0xb0ccff, fi: 0.4, g1: '255,230,160,.30', g2: '80,140,255,.22' },
  dem_trang: { nen: [0x050a1f, 0x1b2b58], mat: 0x9fb4ff, cuong: 1.1, vi: [-3, 7, 5], hemi: [0x5f70b0, 0x2a3040, 0.95], mo: [0x0a1230, 14, 40], tint: [0.9, 0.93, 1.0], kinh: 0x7f9bff, den: 0.3, dem: true, fill: 0xffa860, fi: 0.25, g1: '255,170,90,.26', g2: '50,80,230,.36' },
  sieu_thi:  { nen: [0xf0ede4, 0xfffaf0], mat: 0xfffbea, cuong: 2.2, vi: [0, 7, 5], hemi: [0xffffff, 0xcfc8b8, 1.35], mo: [0xf4f0e6, 16, 40], tint: [1, 1, 1], kinh: 0xfff0b8, den: 0.0, dem: false, fill: 0xbfd8ff, fi: 0.4, g1: '255,236,190,.26', g2: '120,170,255,.20' },
};
