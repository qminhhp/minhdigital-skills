// Nhân vật 3D bằng khối cơ bản, có khớp cổ - vai - khuỷu - hông (- gối). 3 loại: robot, nguoi_khoi, thu_tron.
// Mọi tư thế là HÀM CỦA THỜI GIAN t (giây trong cảnh): không đồng hồ thật, không trạng thái cũ => dựng tất định.
// Quy ước: nhân vật nhìn về +Z (về phía camera mặc định), +X là bên phải màn hình, Y lên. yaw = 0: nhìn camera, +90°: nhìn sang phải màn hình.
import { taoDungCu } from './hinh.js';

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const rad = d => d * Math.PI / 180;
const ss = (t, a, b) => sm((t - a) / (b - a));

export const LOAI_NHAN_VAT = ['robot', 'nguoi_khoi', 'thu_tron'];
export const HANH_DONG = ['dung', 'di', 'chay', 'quay', 'nhin_may', 'xoay_dau', 'vay_tay', 'chi', 'gat_dau', 'lac_dau', 'nhay', 'ngoi', 'nga', 'cuoi', 'gio_hai_tay', 'chao'];
export const BIEU_CAM = ['vui', 'cuoi', 'ngo', 'mo_to', 'hoang', 'buon', 'gian', 'nham', 'met', 'cuoi_deu'];
const HUONG = { may: 0, phai: 90, trai: -90, xa: 180, sau: 180 };

// bảng biểu cảm: mắt (o|arc|line|half), cỡ mắt, miệng (smile|frown|o|flat|big|smirk), lông mày nghiêng (độ, + = giận)
const BC = {
  vui: { m: 'o', es: 1, mi: 'smile', lm: 0 }, cuoi: { m: 'arc', es: 1, mi: 'big', lm: 0 }, ngo: { m: 'o', es: 1, mi: 'flat', lm: 0 },
  mo_to: { m: 'o', es: 1.35, mi: 'o', lm: -10 }, hoang: { m: 'o', es: 1.45, mi: 'o', lm: -18 }, buon: { m: 'o', es: 0.9, mi: 'frown', lm: -14 },
  gian: { m: 'o', es: 0.9, mi: 'frown', lm: 22 }, nham: { m: 'line', es: 1, mi: 'smile', lm: 0 }, met: { m: 'half', es: 1, mi: 'flat', lm: -6 },
  cuoi_deu: { m: 'half', es: 1, mi: 'smirk', lm: 8 },
};

const KIEU = {
  robot: { cao: 0.98, hip: 0.24, buoc: 0.55, toc: 0.9 },
  nguoi_khoi: { cao: 1.78, hip: 0.86, buoc: 1.15, toc: 1.25 },
  thu_tron: { cao: 1.05, hip: 0.22, buoc: 0.5, toc: 0.8 },
};

export class NhanVat3D {
  constructor(THREE, cfg, sty, seed = 0) {
    this.THREE = THREE; this.cfg = cfg; this.sty = sty; this.seed = seed;
    this.loai = KIEU[cfg.loai] ? cfg.loai : 'robot';
    this.k = KIEU[this.loai];
    this.cao = this.k.cao * (cfg.ti_le || 1);
    this.ext = [-0.35 * (cfg.ti_le || 1) * (this.loai === 'nguoi_khoi' ? 1.0 : 1), 0.35 * (cfg.ti_le || 1)];
    this.group = new THREE.Group();
    this.root = new THREE.Group(); this.group.add(this.root);
    this.root.scale.setScalar(cfg.ti_le || 1);
    this.dc = taoDungCu(THREE, sty);
    this._dung();
    this._keHoach();
    this._tmp = new THREE.Vector3(); this._tmp2 = new THREE.Vector3();
  }

  // ------------------------------------------------------------ dựng thân
  _dung() {
    const T = this.THREE, d = this.dc, cfg = this.cfg, L = this.loai, hip = this.k.hip;
    const col = (v, def) => (v === undefined ? def : (typeof v === 'string' ? parseInt(v.replace('#', ''), 16) : v));
    const body = this.body = new T.Group(); body.position.y = hip; this.root.add(body);
    const head = this.head = new T.Group(); body.add(head);
    this.tayP = new T.Group(); this.tayT = new T.Group(); this.chanP = new T.Group(); this.chanT = new T.Group();
    this.khuyuP = new T.Group(); this.khuyuT = new T.Group(); this.goiP = new T.Group(); this.goiT = new T.Group();
    body.add(this.tayP, this.tayT); body.add(this.chanP, this.chanT);
    this.tayP.add(this.khuyuP); this.tayT.add(this.khuyuT); this.chanP.add(this.goiP); this.chanT.add(this.goiT);
    this.khuyuP.userData.cd = this.khuyuT.userData.cd = false;
    let faceZ, faceY, faceW, eyeCol, eyeEmis = false, ex, er, my, mr;
    if (L === 'robot') {
      const trang = col(cfg.mau, 0xf6f3ec), xam = col(cfg.mau_xam, 0x3c4658), cam = col(cfg.mau_phu, 0xff8a3d), tay = 0xff7a1f;
      d.hop(0.36, 0.34, 0.30, trang, 0.08, body, [0, 0.15, 0]);
      d.tru(0.05, 0.08, xam, body, [0, 0.33, 0]);
      d.tru(0.05, 0.012, 0xffd84a, body, [0, 0.17, 0.152], { rot: [Math.PI / 2, 0, 0], m: { emissive: 0xffc830, emissiveIntensity: 0.6 }, bong: false });
      head.position.y = 0.32;
      d.hop(0.58, 0.40, 0.46, trang, 0.11, head, [0, 0.22, 0]);
      d.hop(0.36, 0.17, 0.02, 0x14171e, 0.04, head, [0, 0.235, 0.232], { m: { roughness: 0.3 }, bong: false });
      for (const s of [-1, 1]) d.tru(0.075, 0.05, cam, head, [s * 0.31, 0.22, 0], { rot: [0, 0, Math.PI / 2] });
      const ant = d.tru(0.011, 0.11, xam, head, [0, 0.50, 0]); d.cau(0.034, 0xffd84a, head, [0, 0.58, 0], { m: { emissive: 0xffc830, emissiveIntensity: 0.5 } });
      this.anten = ant;
      for (const [grp, x] of [[this.tayP, 0.215], [this.tayT, -0.215]]) {
        grp.position.set(x, 0.26, 0);
        d.cau(0.05, trang, grp, [0, 0, 0]);
        d.tru(0.036, 0.17, trang, grp, [0, -0.085, 0]);
      }
      for (const [k, x] of [[this.khuyuP, 0], [this.khuyuT, 0]]) { k.position.set(0, -0.17, 0); d.cau(0.042, xam, k, [0, 0, 0]); d.tru(0.033, 0.17, trang, k, [0, -0.085, 0]); d.cau(0.06, tay, k, [0, -0.19, 0]); }
      for (const [g, x] of [[this.chanP, 0.09], [this.chanT, -0.09]]) { g.position.set(x, 0, 0); d.tru(0.042, 0.17, xam, g, [0, -0.085, 0]); d.hop(0.115, 0.07, 0.17, cam, 0.03, g, [0, -0.205, 0.025]); }
      faceZ = 0.246; faceY = 0.235; eyeCol = 0xa6f0ff; eyeEmis = true; ex = 0.08; er = 0.036; my = -0.05; mr = 0.052;
    } else if (L === 'nguoi_khoi') {
      const ao = col(cfg.mau, 0x3d8fd6), quan = col(cfg.mau_phu, 0x3b3f58), da = col(cfg.mau_da, 0xf0c29a), toc = col(cfg.mau_toc, 0x4a3022);
      d.hop(0.40, 0.18, 0.23, quan, 0.05, body, [0, 0.0, 0]);
      d.hop(0.42, 0.56, 0.24, ao, 0.08, body, [0, 0.31, 0]);
      d.tru(0.06, 0.08, da, body, [0, 0.62, 0]);
      head.position.y = 0.64;
      d.hop(0.30, 0.31, 0.29, da, 0.09, head, [0, 0.18, 0]);
      d.hop(0.32, 0.12, 0.31, toc, 0.05, head, [0, 0.32, -0.01]);
      d.hop(0.32, 0.20, 0.10, toc, 0.04, head, [0, 0.22, -0.15]);
      for (const [grp, x] of [[this.tayP, 0.28], [this.tayT, -0.28]]) {
        grp.position.set(x, 0.55, 0);
        d.cau(0.065, ao, grp, [0, 0, 0]);
        d.tru(0.055, 0.30, ao, grp, [0, -0.15, 0]);
      }
      for (const k of [this.khuyuP, this.khuyuT]) { k.position.set(0, -0.30, 0); d.cau(0.05, da, k, [0, 0, 0]); d.tru(0.047, 0.28, da, k, [0, -0.14, 0]); d.cau(0.06, da, k, [0, -0.30, 0]); }
      for (const [g, x, gg] of [[this.chanP, 0.11, this.goiP], [this.chanT, -0.11, this.goiT]]) {
        g.position.set(x, -0.03, 0); d.tru(0.075, 0.42, quan, g, [0, -0.21, 0]);
        gg.position.set(0, -0.42, 0); d.cau(0.07, quan, gg, [0, 0, 0]); d.tru(0.065, 0.41, quan, gg, [0, -0.205, 0]);
        d.hop(0.13, 0.08, 0.26, 0x2a2a33, 0.03, gg, [0, -0.45, 0.05]);
      }
      this.coGoi = true;
      faceZ = 0.15; faceY = 0.19; eyeCol = 0x241f2b; ex = 0.075; er = 0.026; my = -0.065; mr = 0.04;
    } else {
      const long = col(cfg.mau, 0xc98a52), sang = col(cfg.mau_phu, 0xf1d5ae), tai = col(cfg.mau_tai, 0xe9a9a0);
      d.cau(0.34, long, body, [0, 0.19, 0], { sc: [1, 1.0, 0.88] });
      d.cau(0.2, sang, body, [0, 0.16, 0.2], { sc: [1, 1.05, 0.55] });
      d.cau(0.095, long, body, [0, 0.08, -0.31]);
      head.position.y = 0.36;
      d.cau(0.29, long, head, [0, 0.18, 0], { sc: [1.06, 0.95, 0.95] });
      for (const s of [-1, 1]) { d.cau(0.1, long, head, [s * 0.2, 0.42, -0.02]); d.cau(0.055, tai, head, [s * 0.2, 0.42, 0.045], { bong: false }); }
      d.cau(0.12, sang, head, [0, 0.1, 0.22], { sc: [1.1, 0.85, 0.8] });
      d.cau(0.038, 0x2b2230, head, [0, 0.15, 0.315], { bong: false });
      for (const [grp, x] of [[this.tayP, 0.31], [this.tayT, -0.31]]) { grp.position.set(x, 0.27, 0); d.cau(0.085, long, grp, [0, 0, 0]); d.tru(0.075, 0.2, long, grp, [0, -0.1, 0]); d.cau(0.085, sang, grp, [0, -0.22, 0]); }
      for (const [g, x] of [[this.chanP, 0.15], [this.chanT, -0.15]]) { g.position.set(x, 0, 0); d.tru(0.095, 0.2, long, g, [0, -0.1, 0]); d.cau(0.11, sang, g, [0, -0.2, 0.03], { sc: [1, 0.55, 1.35] }); }
      faceZ = 0.275; faceY = 0.205; eyeCol = 0x241f2b; ex = 0.1; er = 0.032; my = -0.02; mr = 0.045;
    }
    this._cap = { cx: 0 };
    // ---- mặt: các bộ phận 3D (mắt tròn, mắt cung ^, mắt gạch, miệng) bật/tắt theo biểu cảm
    const fg = this.mat = new T.Group(); head.add(fg); fg.position.set(0, faceY, faceZ);
    const emi = eyeEmis ? { emissive: eyeCol, emissiveIntensity: 0.85 } : {};
    const mE = () => d.mat(eyeCol, Object.assign({ roughness: 0.4 }, emi));
    this.mp = { o: [], arc: [], line: [], half: [] };
    for (const s of [-1, 1]) {
      this.mp.o.push(d.cau(er, eyeCol, fg, [s * ex, 0.025, 0], { mat: mE(), sc: [1, 1.05, 0.35], bong: false }));
      this.mp.arc.push(d.cung(er * 1.15, er * 0.38, Math.PI, eyeCol, fg, [s * ex, 0.0, 0], { mat: mE() }));
      this.mp.line.push(d.hop(er * 2.2, er * 0.45, 0.008, eyeCol, 0.002, fg, [s * ex, 0.02, 0], { mat: mE(), bong: false }));
      this.mp.half.push(d.cau(er, eyeCol, fg, [s * ex, 0.012, 0], { mat: mE(), sc: [1, 0.5, 0.35], bong: false }));
    }
    const mM = () => d.mat(eyeEmis ? eyeCol : 0x3a1f26, Object.assign({ roughness: 0.4 }, eyeEmis ? { emissive: eyeCol, emissiveIntensity: 0.85 } : {}));
    this.mi = {
      smile: d.cung(mr, mr * 0.17, Math.PI, 0, fg, [0, my + mr * 0.5, 0], { mat: mM(), rot: [0, 0, Math.PI] }),
      frown: d.cung(mr * 0.8, mr * 0.17, Math.PI, 0, fg, [0, my - mr * 0.3, 0], { mat: mM() }),
      o: d.cau(mr * 0.5, 0, fg, [0, my, 0], { mat: mM(), sc: [0.9, 1.15, 0.35], bong: false }),
      flat: d.hop(mr * 1.3, mr * 0.2, 0.008, 0, 0.003, fg, [0, my, 0], { mat: mM(), bong: false }),
      big: this._nuaDia(mr * 1.0, mM(), fg, [0, my + mr * 0.45, 0]),
      smirk: d.cung(mr * 0.9, mr * 0.17, Math.PI * 0.75, 0, fg, [mr * 0.12, my + mr * 0.4, 0], { mat: mM(), rot: [0, 0, Math.PI * 1.1] }),
    };
    // lông mày
    this.lm = [];
    for (const s of [-1, 1]) { const b = d.hop(er * 2.6, er * 0.45, 0.01, 0x2a2128, 0.003, fg, [s * ex, 0.025 + er * 2.0, 0], { bong: false }); b.userData.s = s; b.visible = false; this.lm.push(b); }
    if (L === 'robot') for (const s of [-1, 1]) d.cau(0.03, 0xff8fa8, fg, [s * 0.135, -0.062, -0.002], { sc: [1, 0.62, 0.3], m: { emissive: 0xff8fa8, emissiveIntensity: 0.25 }, bong: false });
    else for (const s of [-1, 1]) d.cau(er * 1.35, 0xf19d9a, fg, [s * (ex + er * 2.0), -0.05, -0.012], { sc: [1, 0.65, 0.3], bong: false });
    this.er = er; this.my = my; this.mr = mr;
    this._bieuCam('vui');
    this.tayP.userData.rest = this.tayT.userData.rest = 0.1;
  }

  _nuaDia(r, mat, parent, pos) {            // miệng cười toe: nửa hình tròn đặc, mặt cong xuống
    const T = this.THREE, m = new T.Mesh(new T.CircleGeometry(r, 18, Math.PI, Math.PI), mat); mat.side = T.DoubleSide; m.position.set(pos[0], pos[1], pos[2]); parent.add(m); return m;
  }

  _bieuCam(ten) {
    if (this._bc === ten) return; this._bc = ten;
    const b = BC[ten] || BC.vui;
    for (const k of Object.keys(this.mp)) this.mp[k].forEach(m => { m.visible = (k === b.m); });
    for (const m of this.mp.o) m.scale.set(this.er * b.es, this.er * b.es * 1.05, this.er * 0.35);
    for (const k of Object.keys(this.mi)) this.mi[k].visible = (k === b.mi);
    for (const m of this.lm) { m.visible = Math.abs(b.lm) > 0.1; m.rotation.z = rad(b.lm) * m.userData.s; }
  }

  // ------------------------------------------------------------ kế hoạch chuyển động (tính một lần từ danh sách hành động)
  _keHoach() {
    const c = this.cfg, tong = c.thoi_luong || 1e9;
    const p0 = c.vi_tri || [0, 0, 0];
    let st = { x: p0[0], z: p0[2] === undefined ? 0 : p0[2], yaw: this._yaw(c.huong, 0) };
    this.y0 = p0[1] || 0;
    const ds = (c.hanh_dong && c.hanh_dong.length ? c.hanh_dong : [{ t: 0, kieu: 'dung' }]).slice().sort((a, b) => a.t - b.t);
    if (ds[0].t > 0) ds.unshift({ t: 0, kieu: 'dung' });
    const seg = []; let bc = c.bieu_cam || 'vui';
    ds.forEach((a, i) => {
      const t0 = a.t, nx = ds[i + 1] ? ds[i + 1].t : tong;
      const t1 = Math.min(nx, a.thoi_luong ? t0 + a.thoi_luong : nx);
      if (a.bieu_cam) bc = a.bieu_cam;
      const s = { a, kieu: a.kieu, t0, t1, bc, x0: st.x, z0: st.z, yaw0: st.yaw, x1: st.x, z1: st.z, yaw1: st.yaw, dai: 0 };
      if (a.kieu === 'di' || a.kieu === 'chay') {
        const den = a.den || (a.huong !== undefined && a.khoang ? null : null);
        let dx = 0, dz = 0;
        if (a.den) { dx = a.den[0] - st.x; dz = (a.den.length > 2 ? a.den[2] : a.den[1]) - st.z; if (a.den.length === 2) dz = a.den[1] - st.z; }
        else { const v = (a.kieu === 'chay' ? 1.9 : 1) * this.k.toc * 0.55; const yy = this._yaw(a.huong, st.yaw); dx = Math.sin(rad(yy)) * v * (t1 - t0); dz = Math.cos(rad(yy)) * v * (t1 - t0); }
        s.x1 = st.x + dx; s.z1 = st.z + dz; s.dai = Math.hypot(dx, dz);
        if (s.dai > 1e-4) s.yaw1 = (a.huong !== undefined && a.den) ? this._yaw(a.huong, st.yaw) : Math.atan2(dx, dz) * 180 / Math.PI;
        s.quay_ngan = true;
      } else if (a.huong !== undefined || a.kieu === 'nhin_may' || a.kieu === 'quay') {
        s.yaw1 = this._yaw(a.kieu === 'nhin_may' && a.huong === undefined ? 'may' : a.huong, st.yaw, st.yaw);
        s.quay_ngan = a.kieu !== 'quay';
      }
      // quay theo đường ngắn nhất
      let dy = ((s.yaw1 - s.yaw0 + 540) % 360) - 180; s.yaw1 = s.yaw0 + dy;
      seg.push(s); st = { x: s.x1, z: s.z1, yaw: s.yaw1 };
      if (t1 < nx - 1e-6) { const g = { a: { kieu: 'dung' }, kieu: 'dung', t0: t1, t1: nx, bc, x0: st.x, z0: st.z, yaw0: st.yaw, x1: st.x, z1: st.z, yaw1: st.yaw, dai: 0 }; seg.push(g); }
    });
    this.seg = seg;
  }
  _yaw(h, mac, base) {
    if (h === undefined || h === null) return mac === undefined ? 0 : mac;
    if (typeof h === 'number') return h;
    if (h in HUONG) return HUONG[h];
    return mac === undefined ? 0 : mac;
  }
  _tim(t) { const s = this.seg; for (let i = 0; i < s.length; i++) if (t < s[i].t1 || i === s.length - 1) return s[i]; return s[s.length - 1]; }

  // vị trí gốc và hướng ở thời điểm t
  viTri(t) {
    const s = this._tim(t), dur = Math.max(1e-6, s.t1 - s.t0), u = clamp((t - s.t0) / dur, 0, 1);
    let x = s.x0, z = s.z0, yaw = s.yaw0, dist = 0;
    if (s.dai > 0) { const e = sm(u); x = lerp(s.x0, s.x1, e); z = lerp(s.z0, s.z1, e); dist = s.dai * e; }
    if (s.yaw1 !== s.yaw0) { const tq = s.quay_ngan ? Math.min(0.35, dur * 0.5) : dur; yaw = lerp(s.yaw0, s.yaw1, sm((t - s.t0) / tq)); }
    return { p: [x, this.y0, z], yaw, dist, s, u, dur };
  }

  // ------------------------------------------------------------ đặt tư thế tại thời điểm t
  capNhat(t, camPos) {
    const THREE = this.THREE, k = this.k, L = this.loai;
    const v = this.viTri(t), s = v.s, kieu = s.kieu, tl = t - s.t0, dur = v.dur, u = v.u;
    // khôi phục tư thế gốc
    const P = { rootY: 0, bodyY: 0, bodyX: 0, bodyZ: 0, bodyRX: 0, bodyRY: 0, hx: 0, hy: 0, hz: 0, tpx: 0, tpz: 0, ttx: 0, ttz: 0, kp: 0, kt: 0, cpx: 0, ctx: 0, gp: 0, gt: 0, sq: 1, rootRX: 0, kz: 0, kzt: 0 };
    const tho = Math.sin(t * 1.9 + this.seed);
    P.bodyY = 0.006 * tho; P.hx = 0.02 * Math.sin(t * 1.3 + this.seed * 2);
    P.tpz = rad(6) + 0.03 * tho; P.ttz = -rad(6) - 0.03 * tho;
    // đi / chạy
    if (kieu === 'di' || kieu === 'chay') {
      const spd = s.dai / dur, amp = clamp(spd * (kieu === 'chay' ? 1.0 : 1.0) / (L === 'nguoi_khoi' ? 0.9 : 0.35 * (k.toc / 0.9)), 0, 1.25) * Math.sin(Math.PI * Math.min(1, 0.15 + u * 1.0)) ** 0.3;
      const ph = 2 * Math.PI * v.dist / k.buoc, sn = Math.sin(ph);
      const A = (kieu === 'chay' ? 0.9 : 0.55) * amp;
      P.cpx = A * sn; P.ctx = -A * sn;
      P.tpx = -0.6 * amp * sn * (kieu === 'chay' ? 1.3 : 1); P.ttx = 0.6 * amp * sn * (kieu === 'chay' ? 1.3 : 1);
      P.kp = (L === 'nguoi_khoi' ? 0.55 : 0.4) * amp * Math.max(0, -Math.cos(ph)) * (this.coGoi ? 1 : 0.2);
      P.kt = (L === 'nguoi_khoi' ? 0.55 : 0.4) * amp * Math.max(0, Math.cos(ph)) * (this.coGoi ? 1 : 0.2);
      P.gp = 0.5 * amp * (sn > 0 ? 0 : 0) ; P.bodyY = 0.035 * (kieu === 'chay' ? 1.6 : 1) * Math.abs(sn) * amp * (L === 'nguoi_khoi' ? 1.6 : 1);
      P.bodyRX = 0.06 * amp * (kieu === 'chay' ? 2 : 1); P.bodyRY = 0.05 * sn * amp; P.kz = 0.1;
      P.hx += 0.04 * Math.sin(ph * 2) * amp;
      P.kzt = 0;
    }
    // các hành động có thân trên
    const E = (a, b) => ss(tl, a, b);
    const mover = (x, ax, bx, sx) => x; void mover;
    switch (kieu) {
      case 'xoay_dau': {            // nhìn trái - phải - về giữa (độ lớn tham số goc, mặc định 43 độ)
        const g = rad(s.a.goc || 43), T = dur;
        const look = -g * ss(tl, 0, 0.18 * T) + 2 * g * ss(tl, 0.22 * T, 0.58 * T) - g * ss(tl, 0.64 * T, 0.9 * T);
        P.hy = look; P.hz = -0.12 * look * 0.6; P.hx += -0.06 * Math.abs(look);
        break;
      }
      case 'vay_tay': {
        const nang = E(0, 0.45) * (1 - ss(tl, dur - 0.4, dur)), wv = Math.sin(2 * Math.PI * (tl - 0.3) / 0.47) * ss(tl, 0.25, 0.55) * (1 - ss(tl, dur - 0.5, dur - 0.1));
        P.tpz = lerp(P.tpz, 1.6, nang); P.kz = lerp(P.kz, 1.25, nang) + 0.45 * wv * nang; P.hz = 0.07 * Math.sin(2 * Math.PI * (tl - 0.3) / 0.94) * ss(tl, 0.25, 0.55); P.hx -= 0.05 * nang;
        P.bodyY += 0.02 * Math.abs(wv) * (L === 'nguoi_khoi' ? 0.5 : 1);
        P.vayP = true;
        break;
      }
      case 'chi': {
        const nang = E(0, 0.4) * (1 - ss(tl, dur - 0.35, dur));
        const h = s.a.huong_chi || 'phai';
        if (h === 'phai') { P.tpz = lerp(P.tpz, 1.5, nang); P.hy = 0.5 * nang; }
        else if (h === 'trai') { P.ttz = lerp(P.ttz, -1.5, nang); P.hy = -0.5 * nang; }
        else if (h === 'tren') { P.tpz = lerp(P.tpz, 2.8, nang); P.hx -= 0.25 * nang; }
        else { P.tpx = lerp(P.tpx, -1.45, nang); P.tpz = lerp(P.tpz, 0.1, nang); }
        break;
      }
      case 'gat_dau': { const n = s.a.lan || 2; P.hx += 0.4 * Math.sin(Math.PI * 2 * n * (tl / dur)) * Math.sin(Math.PI * Math.min(1, tl / dur)) ** 0.5; break; }
      case 'lac_dau': { const n = s.a.lan || 2; P.hy = 0.5 * Math.sin(Math.PI * 2 * n * (tl / dur)) * Math.sin(Math.PI * Math.min(1, tl / dur)) ** 0.5; break; }
      case 'nhay': {
        const T = Math.min(dur, s.a.thoi_luong || 0.8), uu = clamp(tl / T, 0, 1), H = s.a.cao || 0.38 * (L === 'nguoi_khoi' ? 1.3 : 1);
        const pre = ss(tl, 0, 0.12) * (1 - ss(tl, 0.12, 0.2)), air = uu > 0.15 ? (uu - 0.15) / 0.8 : 0;
        P.rootY = air > 0 && air < 1 ? 4 * H * air * (1 - air) : 0;
        const land = air >= 1 ? Math.sin(clamp((uu - 0.95) / 0.12, 0, 1) * Math.PI) : 0;
        P.sq = 1 - 0.14 * pre - 0.1 * land + (air > 0 && air < 1 ? 0.06 : 0);
        P.tpz = lerp(P.tpz, 2.6, ss(uu, 0.15, 0.3) * (1 - ss(uu, 0.8, 0.95))); P.ttz = lerp(P.ttz, -2.6, ss(uu, 0.15, 0.3) * (1 - ss(uu, 0.8, 0.95)));
        P.cpx = -0.3 * (air > 0 && air < 1 ? 1 : 0); P.ctx = -P.cpx; P.kp = P.kt = (L === 'nguoi_khoi' ? 0.7 : 0.2) * (air > 0 && air < 1 ? 1 : 0);
        P.bieu = 'cuoi';
        break;
      }
      case 'ngoi': {
        const dn = E(0, 0.55) * (1 - (s.a.dung_day ? ss(tl, dur - 0.5, dur) : 0));
        const dh = L === 'nguoi_khoi' ? 0.42 : (L === 'robot' ? 0.12 : 0.1);
        P.bodyY -= dh * dn; P.cpx = lerp(P.cpx, -1.35, dn); P.ctx = lerp(P.ctx, -1.35, dn);
        P.kp = P.kt = (this.coGoi ? 1.3 : 0) * dn; P.tpx = lerp(P.tpx, -0.35, dn); P.ttx = lerp(P.ttx, -0.35, dn); P.bodyZ -= 0.0;
        break;
      }
      case 'nga': {
        const dn = E(0, 0.7), bounce = Math.sin(clamp((tl - 0.55) / 0.5, 0, 1) * Math.PI) * 0.05;
        P.rootRX = -(Math.PI / 2) * dn; P.rootY = 0.1 * dn + bounce; P.tpz = lerp(P.tpz, 1.2, dn); P.ttz = lerp(P.ttz, -1.2, dn); P.tpx = 0.5 * Math.sin(tl * 9) * (1 - dn); P.ttx = -P.tpx;
        P.bieu = 'mo_to';
        break;
      }
      case 'cuoi': { const w = Math.sin(tl * 22); P.bodyY += 0.025 * Math.abs(w); P.hx -= 0.18; P.sq = 1 + 0.015 * w; P.bieu = 'cuoi'; P.tpz = rad(20); P.ttz = -rad(20); break; }
      case 'gio_hai_tay': { const n = E(0, 0.4); P.tpz = lerp(P.tpz, 2.7, n) + 0.12 * Math.sin(tl * 12) * n; P.ttz = lerp(P.ttz, -2.7, n) - 0.12 * Math.sin(tl * 12) * n; P.bodyY += 0.03 * Math.abs(Math.sin(tl * 6)) * n; P.bieu = 'cuoi'; break; }
      case 'chao': { const n = Math.sin(Math.PI * clamp(tl / dur, 0, 1)); P.bodyRX += 0.7 * n; P.hx += 0.2 * n; break; }
      default: break;
    }
    // đầu nhìn về máy (hành động có "dau_nhin_may": true): mặt luôn thấy được khi thân quay chéo
    if (camPos && (s.a.dau_nhin_may || this.cfg.dau_nhin_may)) {
      let rel = Math.atan2(camPos.x - v.p[0], camPos.z - v.p[2]) - rad(v.yaw); rel = Math.atan2(Math.sin(rel), Math.cos(rel));
      const w = ss(tl, 0, 0.5);
      P.hy += clamp(rel, -1.15, 1.15) * 0.92 * w; P.hx -= 0.04 * w;
    }
    // áp dụng
    const T = THREE, r = this.root, b = this.body;
    const vt = v;
    r.position.set(vt.p[0], vt.p[1] + P.rootY, vt.p[2]);
    r.rotation.set(P.rootRX, rad(vt.yaw), 0, 'YXZ');
    b.position.y = k.hip + P.bodyY; b.rotation.set(P.bodyRX, P.bodyRY, 0); b.scale.set(1 / Math.sqrt(P.sq), P.sq, 1 / Math.sqrt(P.sq));
    this.head.rotation.set(P.hx, P.hy, P.hz);
    this.tayP.rotation.set(P.tpx, 0, P.tpz); this.tayT.rotation.set(P.ttx, 0, P.ttz);
    const ek = (kieu === 'vay_tay') ? P.kz : P.kz;
    const kp = this.loai === 'nguoi_khoi' || this.loai === 'robot' ? 1 : 0;
    this.khuyuP.rotation.set(kieu === 'chay' || kieu === 'di' ? -0.55 : (kieu === 'vay_tay' ? 0 : -0.2 * kp), 0, kieu === 'vay_tay' ? ek : 0);
    this.khuyuT.rotation.set(kieu === 'chay' || kieu === 'di' ? -0.55 : -0.2 * kp, 0, 0);
    if (!kp) { this.khuyuP.rotation.set(0, 0, 0); this.khuyuT.rotation.set(0, 0, 0); }
    this.chanP.rotation.set(-P.cpx, 0, 0); this.chanT.rotation.set(-P.ctx, 0, 0);
    this.goiP.rotation.set(this.coGoi ? P.kp : 0, 0, 0); this.goiT.rotation.set(this.coGoi ? P.kt : 0, 0, 0);
    if (this.anten) this.anten.rotation.set(0.14 * Math.sin(t * 5 + 1) * (kieu === 'di' ? 1 : 0.25), 0, 0.05 * Math.sin(t * 2.1 + this.seed));
    // biểu cảm + chớp mắt (tất định theo t)
    let bc = P.bieu || s.bc;
    const chop = this._chop(t);
    if (chop && (BC[bc] || BC.vui).m === 'o') bc = 'nham';
    this._bieuCam(bc);
    this.tr = vt;
  }
  _chop(t) {                      // chớp ~ mỗi 3,3 s, kéo dài 0,16 s, lệch theo hạt giống
    const T = 3.3, o = (this.seed * 0.73) % T, m = ((t + o) % T);
    return m < 0.16;
  }
  // cosin giữa hướng mặt và hướng tới camera (1 = nhìn thẳng máy)
  matHuongMay(camPos) {
    const T = this.THREE; this.head.updateWorldMatrix(true, false);
    const f = this._tmp.set(0, 0, 1).transformDirection(this.head.matrixWorld);
    const hp = this._tmp2.setFromMatrixPosition(this.head.matrixWorld);
    const toCam = new T.Vector3(camPos.x - hp.x, camPos.y - hp.y, camPos.z - hp.z).normalize();
    return f.dot(toCam);
  }
  tamDau() { this.head.updateWorldMatrix(true, false); return new this.THREE.Vector3().setFromMatrixPosition(this.head.matrixWorld); }
}
