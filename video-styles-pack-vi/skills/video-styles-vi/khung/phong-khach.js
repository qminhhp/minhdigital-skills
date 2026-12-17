// Bối cảnh chuẩn "phòng khách hoàng hôn" dựng theo đặc tả cảnh (đơn vị mét, trục Y lên, camera mặc định ở +Z nhìn về -Z, tường sau ở z = -3,3).
// Cùng bố cục với cảnh Blender thử (test-blender/script/dung_v2.py): đổi trục (x, y_blender, z_blender) -> (x, z_blender, -y_blender).
// Trả về nhóm có userData { neo, kinh, update, denNgu, spec } giống các bối cảnh người que (boi-canh.js).
import { taoDungCu } from './hinh.js';

const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

export function taoPhongKhach(THREE, sty, opts = {}) {
  const g = new THREE.Group();
  const d = taoDungCu(THREE, sty);
  const poly = d.poly;
  g.userData = { update: () => {}, kinh: [], neo: {}, denNgu: null, spec: [] };
  const ve = (w, h, fn) => { const cv = document.createElement('canvas'); cv.width = w; cv.height = h; fn(cv.getContext('2d'), w, h); const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
  // hộp theo toạ độ Blender: kích thước (dx,dy,dz), tâm (x,y,z)
  const B = (name, dim, loc, c, bevel = 0.01, o = {}) => {
    const m = d.hop(dim[0], dim[2], dim[1], c, bevel, g, [loc[0], loc[2], -loc[1]], o);
    m.name = name; g.userData.spec.push({ ten: name, loai: 'hop', kich_thuoc: [dim[0], dim[2], dim[1]], vi_tri: [loc[0], loc[2], -loc[1]], mau: '#' + (typeof c === 'number' ? c.toString(16).padStart(6, '0') : '') });
    return m;
  };
  const Cyl = (name, r, h, loc, c, o = {}) => { const m = d.tru(r, h, c, g, [loc[0], loc[2], -loc[1]], o); m.name = name; return m; };

  // ---- màu (lấy từ ảnh cảnh Blender thử)
  const WALL = 0xe0a47c, WAIN = 0xc98763, TRIM = 0xf3e6d0, CEIL = 0xf4dcc0, SOFA = 0x2a8a8a, SOFA2 = 0x35a0a0, DARK = 0x2c2a33, WOOD = 0x8a5230, WOOD_L = 0xd7a870;
  const RUG1 = 0xdd4f2d, RUG2 = 0xf0e0c0, CURT = 0xd9482a, TEAL = 0x2a9d9a, OR = 0xf08a28, PK = 0xf2a0b2, CR = 0xf6e6c8, YEL = 0xf5c542, POT = 0xc4572e, LEAF1 = 0x3a9a55, LEAF2 = 0x2c7a45;

  // ---- sàn gỗ (ván ngang có đường vân)
  const sanTex = ve(512, 512, (x, w, h) => {
    x.fillStyle = '#c98a5a'; x.fillRect(0, 0, w, h);
    const hang = 8; for (let i = 0; i < hang; i++) {
      x.fillStyle = ['#cf9460', '#c4875a', '#d09a68', '#bf8052'][i % 4]; x.fillRect(0, i * (h / hang), w, h / hang);
      x.fillStyle = 'rgba(70,40,22,.8)'; x.fillRect(0, i * (h / hang), w, 3);
      const off = hash(i * 7.3) * 380; x.fillRect(off, i * (h / hang), 3, h / hang);
      for (let k = 0; k < 6; k++) { x.fillStyle = 'rgba(80,45,25,.12)'; x.fillRect(hash(i * 11 + k) * w, i * (h / hang) + 8 + hash(i + k * 5) * 40, 60 + hash(k + i) * 120, 2); }
    }
  });
  sanTex.wrapS = sanTex.wrapT = THREE.RepeatWrapping; sanTex.repeat.set(5, 4);
  const sanM = d.mat(0xffffff, { map: sanTex, roughness: 0.55 });
  const san = d.hop(16, 0.2, 13, 0xffffff, 0, g, [0, -0.1, 2.5], { mat: sanM, bong: false }); san.receiveShadow = true; g.userData.san = san;

  // ---- tường, cửa sổ (lỗ x 1,25..2,55, cao 0,9..2,5)
  const WY = 3.3;
  B('WallL', [8.25, 0.2, 3.2], [-2.875, WY, 1.6], WALL, 0);
  B('WallR', [4.45, 0.2, 3.2], [4.775, WY, 1.6], WALL, 0);
  B('WallBelow', [1.3, 0.2, 0.9], [1.9, WY, 0.45], WALL, 0);
  B('WallAbove', [1.3, 0.2, 0.7], [1.9, WY, 2.85], WALL, 0);
  B('SideWallL', [0.2, 13, 3.2], [-7.1, -2.5, 1.6], WALL, 0);
  B('SideWallR', [0.2, 13, 3.2], [7.1, -2.5, 1.6], WALL, 0);
  B('Ceiling', [15, 11.4, 0.2], [0, -2.3, 3.3], CEIL, 0, { m: { emissive: 0xf4dcc0, emissiveIntensity: 0.45 } });
  B('Wainscot', [14, 0.04, 0.9], [0, 3.18, 0.45], WAIN, 0.01);
  B('Rail', [14, 0.06, 0.045], [0, 3.17, 0.92], TRIM, 0.01);
  B('Skirting', [14, 0.05, 0.10], [0, 3.165, 0.05], TRIM, 0.01);
  B('Crown', [14, 0.10, 0.12], [0, 3.15, 3.14], TRIM, 0.01);
  B('WinTop', [1.42, 0.14, 0.07], [1.9, 3.28, 2.535], TRIM, 0.01);
  B('WinL', [0.07, 0.14, 1.6], [1.215, 3.28, 1.7], TRIM, 0.01);
  B('WinR', [0.07, 0.14, 1.6], [2.585, 3.28, 1.7], TRIM, 0.01);
  B('WinMullionV', [0.045, 0.1, 1.6], [1.9, 3.28, 1.7], TRIM, 0.008);
  B('WinMullionH', [1.3, 0.1, 0.045], [1.9, 3.28, 1.7], TRIM, 0.008);
  B('Sill', [1.55, 0.26, 0.05], [1.9, 3.12, 0.925], TRIM, 0.015);
  Cyl('CurtainRod', 0.016, 2.7, [1.9, 3.05, 2.78], DARK, { rot: [0, 0, Math.PI / 2] });
  B('CurtainL', [0.38, 0.1, 2.6], [1.03, 3.05, 1.45], CURT, 0.04);
  B('CurtainR', [0.38, 0.1, 2.6], [2.77, 3.05, 1.45], CURT, 0.04);
  // bầu trời hoàng hôn ngoài cửa sổ: tấm phát sáng (không bị ánh sáng trong phòng làm tối) + mặt trời + dãy nhà tím
  const troiTex = ve(512, 512, (x, w, h) => {
    const gr = x.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#ff9a4d'); gr.addColorStop(0.55, '#ffc079'); gr.addColorStop(1, '#ffe0a8'); x.fillStyle = gr; x.fillRect(0, 0, w, h);
    x.fillStyle = '#fff6df'; x.beginPath(); x.arc(w * 0.62, h * 0.42, w * 0.17, 0, 7); x.fill();
    x.fillStyle = '#8a4f9a'; for (let i = 0; i < 9; i++) { const bw = 40 + hash(i) * 50, bh = 50 + hash(i + 9) * 120; x.fillRect(i * 58 - 10, h - bh, bw, bh); }
  });
  const troi = new THREE.Mesh(new THREE.PlaneGeometry(1.5, 1.7), new THREE.MeshBasicMaterial({ map: troiTex, toneMapped: false }));
  troi.position.set(1.9, 1.7, -WY - 0.25); g.add(troi); g.userData.troi = troi;

  // ---- tranh trên sofa
  B('FrameOuter', [0.9, 0.04, 0.65], [-1.0, 3.175, 1.9], WOOD, 0.015);
  B('FrameInner', [0.78, 0.045, 0.53], [-1.0, 3.17, 1.9], CR, 0.005);
  Cyl('ArtSun', 0.11, 0.01, [-0.85, 3.145, 2.02], OR, { rot: [Math.PI / 2, 0, 0] });
  d.cau(1, TEAL, g, [-1.0, 1.77, -3.145], { sc: [0.34, 0.12, 0.012] });

  // ---- thảm: 3 lớp lùi về sau để robot đi trên sàn gỗ
  const RUGY = 1.3;
  B('Rug1', [4.6, 2.8, 0.02], [-0.4, RUGY, 0.01], RUG1, 0.008);
  B('Rug2', [4.3, 2.5, 0.024], [-0.4, RUGY, 0.012], RUG2, 0.006);
  B('Rug3', [4.0, 2.2, 0.028], [-0.4, RUGY, 0.014], RUG1, 0.006);

  // ---- sofa
  const sofa = (x0 = -1.0, y0 = 2.55) => {
    B('SofaBase', [2.4, 0.95, 0.30], [x0, y0, 0.30], SOFA, 0.06);
    B('SofaBack', [2.4, 0.28, 0.65], [x0, y0 + 0.34, 0.55], SOFA, 0.08);
    for (const s of [-1, 1]) {
      B('SofaArm', [0.26, 0.95, 0.55], [x0 + s * 1.07, y0, 0.425], SOFA, 0.08);
      B('SeatCushion', [0.98, 0.70, 0.18], [x0 + s * 0.5, y0 - 0.08, 0.54], SOFA2, 0.06);
      const bk = B('BackCushion', [0.92, 0.2, 0.5], [x0 + s * 0.5, y0 + 0.13, 0.86], SOFA2, 0.07); bk.rotation.x = 0.18;
      for (const t of [-1, 1]) Cyl('SofaLeg', 0.035, 0.15, [x0 + s * 1.1, y0 + t * 0.4, 0.075], DARK);
    }
    const p1 = B('PillowOr', [0.36, 0.12, 0.36], [x0 - 0.82, y0 - 0.05, 0.8], OR, 0.05); p1.rotation.set(0.3, 0, 0.35);
    const p2 = B('PillowPk', [0.34, 0.12, 0.34], [x0 + 0.85, y0 - 0.05, 0.78], PK, 0.05); p2.rotation.set(0.3, 0, -0.3);
  };
  sofa();

  // ---- bàn trà + đồ vật
  B('TableTop', [1.1, 0.6, 0.05], [-1.0, 1.35, 0.40], WOOD_L, 0.02);
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) Cyl('TableLeg', 0.025, 0.38, [-1.0 + sx * 0.5, 1.35 + sy * 0.25, 0.19], WOOD);
  const bk1 = B('Book1', [0.30, 0.22, 0.035], [-1.2, 1.4, 0.4425], TEAL, 0.01); bk1.rotation.y = -0.2;
  const bk2 = B('Book2', [0.27, 0.20, 0.03], [-1.2, 1.4, 0.4775], 0xf08a28, 0.01); bk2.rotation.y = 0.15;
  const bk3 = B('Book3', [0.24, 0.18, 0.03], [-1.2, 1.4, 0.5075], CR, 0.01); bk3.rotation.y = -0.3;
  Cyl('Mug', 0.04, 0.09, [-0.72, 1.3, 0.47], 0xfaf6ee);
  Cyl('Vase', 0.04, 0.12, [-0.95, 1.25, 0.485], TEAL);
  Cyl('Stem', 0.004, 0.14, [-0.95, 1.25, 0.60], LEAF1, { seg: 5 });
  d.cau(0.03, PK, g, [-0.95, 0.675, -1.25]);
  // ---- đồ chơi trên sàn
  const b1 = B('Block1', [0.14, 0.14, 0.14], [-1.9, -0.45, 0.07], YEL, 0.015); b1.rotation.y = -0.2;
  const b2 = B('Block2', [0.14, 0.14, 0.14], [-1.72, -0.40, 0.07], TEAL, 0.015); b2.rotation.y = -0.5;
  const b3 = B('Block3', [0.12, 0.12, 0.12], [-1.82, -0.43, 0.20], PK, 0.015); b3.rotation.y = -0.3;
  d.cau(0.11, 0xdd3a2a, g, [1.25, 0.11, 0.5]);

  // ---- cây
  const cay = (name, x, y, sc, n) => {
    const pot = d.non(0.2 * sc, 0.32 * sc, POT, g, [x, 0.16 * sc, -y], { r2: 0.15 * sc }); void pot;
    for (let i = 0; i < n; i++) {
      const ang = 2 * Math.PI * i / n + (hash(i + sc) - 0.5) * 0.4, tilt = 0.25 + hash(i * 3 + sc) * 0.45, L = (0.2 + hash(i * 5 + sc) * 0.1) * sc * 1.6;
      const lf = d.cau(1, i % 2 ? LEAF1 : LEAF2, g, [x + Math.sin(ang) * Math.sin(tilt) * L * 0.95, 0.3 * sc + Math.cos(tilt) * L * 0.95, -y - Math.cos(ang) * Math.sin(tilt) * L * 0.95], { sc: [0.07 * sc, L, 0.014 * sc] });
      lf.rotation.set(0, ang, 0); lf.rotateX(tilt); lf.rotateOnAxis(new THREE.Vector3(0, 1, 0), 0);
    }
  };
  cay('PlantA', 1.6, 1.95, 1.15, 10); cay('PlantB', -3.2, 2.7, 1.5, 12);

  // ---- đèn sàn
  const LX = 0.55, LY = 2.6;
  Cyl('LampBase', 0.17, 0.03, [LX, LY, 0.015], 0x555055);
  Cyl('LampPole', 0.014, 1.4, [LX, LY, 0.73], 0x555055, { seg: 6 });
  const shade = d.non(0.22, 0.30, 0xf8e2b0, g, [LX, 1.5, -LY], { r2: 0.15, m: { emissive: 0xffb050, emissiveIntensity: 0.55, side: THREE.DoubleSide }, bong: false });
  g.userData.denMu = shade;
  const pl = new THREE.PointLight(0xffae5c, 2.2, 6, 1.6); pl.position.set(LX, 1.38, -LY + 0.15); g.add(pl); g.userData.denNgu = [pl, shade.material];

  // ---- kệ sách
  const SX = -4.5, SY = 3.04;
  B('ShelfBack', [1.4, 0.02, 2.0], [SX, 3.19, 1.0], WOOD, 0.004);
  B('ShelfSideL', [0.03, 0.32, 2.0], [SX - 0.685, SY, 1.0], WOOD, 0.006);
  B('ShelfSideR', [0.03, 0.32, 2.0], [SX + 0.685, SY, 1.0], WOOD, 0.006);
  const rf = [0.03, 0.48, 0.93, 1.38, 1.83];
  for (const zs of rf) B('Shelf', [1.4, 0.32, 0.03], [SX, SY, zs + 0.015], WOOD, 0.006);
  const BOOKS = [0xd9482a, 0x2a9d9a, 0xf5c542, 0x3b4b9a, 0xe8e0cf, 0x7a3a8a, 0x4a9a4a, 0xf08a28];
  let bi = 0;
  for (const zs of rf.slice(0, -1)) {
    let x = SX - 0.65;
    while (x < SX + 0.62) {
      bi++;
      if (hash(bi) < 0.08) { x += 0.08 + hash(bi + 1) * 0.12; continue; }
      const w = 0.035 + hash(bi + 2) * 0.035, h = 0.24 + hash(bi + 3) * 0.12;
      if (x + w > SX + 0.66) break;
      const bk = B('Book', [w, 0.22, h], [x + w / 2, 3.02, zs + 0.03 + h / 2], BOOKS[Math.floor(hash(bi + 4) * BOOKS.length)], 0.004); bk.rotation.z = (hash(bi + 5) - 0.5) * 0.06;
      x += w + 0.004;
    }
  }
  d.cau(0.07, OR, g, [SX + 0.4, rf[3] + 0.1, -3.0]);

  // ---- neo vị trí
  const N = g.userData.neo;
  N.giua = [0, 0, 0]; N.truoc_sofa = [-1.0, 0, -1.2]; N.canh_cua_so = [1.9, 0, -2.4]; N.canh_ke_sach = [-4.5, 0, -2.2]; N.ben_trai = [-3.3, 0, 0]; N.ben_phai = [2.6, 0, 0];
  g.userData.cam_mac_dinh = { pos: [-3.0, 0.97, 2.4], nhin: [-3.05, 0.93, 0] };
  // update: không có gì động trong cảnh tĩnh này (ánh sáng đèn nhấp nháy rất nhẹ cho đỡ chết)
  g.userData.update = (ts) => { pl.intensity = 2.2 * (1 + 0.015 * Math.sin(ts * 3.1)); };
  return g;
}
