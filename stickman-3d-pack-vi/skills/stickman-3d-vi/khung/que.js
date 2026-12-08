// Người que 2D (vẽ bằng canvas, đặt trong cảnh 3D như một tấm bảng luôn quay về camera).
// Tư thế là HÀM CỦA THỜI GIAN (tất định, không Math.random/Date) nên render bao nhiêu lần cũng ra y hệt.
// Góc tính bằng độ: 0 = rủ thẳng xuống; dương = hướng về phía người que đang quay mặt tới.
// Mỗi tay/chân có 2 đốt: a = góc đốt trên (vai/hông), e|k = góc gập thêm của đốt dưới (khuỷu/đầu gối).
export const CW = 640, CH = 768, HIP = [320, 430];
export const PX = 2;                       // độ phân giải canvas = 2x (nét hơn khi nhân vật to trên khung dọc)
export const SAN = 676;                    // hàng pixel của "mặt đất" trong canvas (chân chạm hàng này)
export const K = 0.00328;                  // mét thế giới cho mỗi pixel canvas (người cao ~1,8 m)
const R_QUE = { torso: 170, neck: 12, head: 55, upper: 105, fore: 105, thigh: 130, shin: 130, vai: 12, hoff: 63, sh: 0, hw: 0 };   // kiểu cũ "que-trang"
// kiểu mới (mặc định "dau-to"): đầu tròn to (đường kính ~1,6 lần bề ngang thân), thân là khối áo màu, tay chân que đen mảnh
const R_DAU = { torso: 150, neck: 0, head: 104, upper: 80, fore: 76, thigh: 78, shin: 104, vai: 40, hoff: 88, sh: 52, hw: 24 };
const R = R_QUE;

const clamp = (x, a, b) => Math.min(b, Math.max(a, x));
const sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const rad = d => d * Math.PI / 180;
const S = Math.sin, C = Math.cos, PI2 = Math.PI * 2;
const hash = n => { const s = Math.sin(n * 127.1 + 311.7) * 43758.5453; return s - Math.floor(s); };

const KEYS = ['rot', 'lean', 'head', 'aL', 'eL', 'aR', 'eR', 'tL', 'kL', 'tR', 'kR', 'dy', 'dx', 'up', 'mom'];
// tư thế mặc định: tay buông hơi gập khuỷu (eL/eR ~ 24°), chân thẳng
const P = o => Object.assign({ rot: 0, lean: 0, head: 0, aL: 6, eL: 24, aR: -6, eR: 26, tL: 0, kL: 0, tR: 0, kR: 0, dy: 0, dx: 0, up: 0, mom: 0 }, o);

// độ dài một sải bước (m) để chân không trượt
export const SAI = { di: 1.5, chay: 2.5, day_xe: 1.5, di_cham: 1.2 };

// ---------------------------------------------------------------- các hành động
export const HANH_DONG = {
  dung(t) {
    const b = S(t * 2.2);
    return P({ lean: 2 + b * 1.2, aL: 7 + b * 2, eL: 26, aR: -7 - b * 2, eR: 30, tL: 9, tR: -7, head: b * 1.5 });
  },
  di(t, ph) {
    const s = S(ph * PI2), c = C(ph * PI2);
    return P({ lean: 4, tL: 27 * s, tR: -27 * s, kL: 6 + 38 * Math.max(0, c), kR: 6 + 38 * Math.max(0, -c),
      aL: -26 * s, eL: 32 + 14 * Math.max(0, s), aR: 26 * s, eR: 32 + 14 * Math.max(0, -s), head: 1, up: 4 * Math.abs(c) });
  },
  chay(t, ph) {
    const s = S(ph * PI2), c = C(ph * PI2);
    return P({ lean: 16, head: -6, tL: 58 * s, tR: -58 * s, kL: 24 + 78 * Math.max(0, c), kR: 24 + 78 * Math.max(0, -c),
      aL: -52 * s + 10, eL: 92, aR: 52 * s + 10, eR: 92, up: 26 * Math.abs(S(ph * PI2 + 0.6)) });
  },
  day_xe(t, ph) {         // đẩy xe: hai tay đưa ra trước nắm tay đẩy
    const s = S(ph * PI2), c = C(ph * PI2);
    return P({ lean: 9, head: 2, tL: 24 * s, tR: -24 * s, kL: 6 + 30 * Math.max(0, c), kR: 6 + 30 * Math.max(0, -c),
      aL: 58, eL: 28, aR: 54, eR: 30, up: 3 * Math.abs(c) });
  },
  gio_tay(t) {            // vẫy tay chào
    return P({ aR: 138, eR: 30 + 22 * S(t * 10), aL: 6, eL: 24, tL: 2, tR: -2, head: 4 * S(t * 3), mom: 0.5 * Math.abs(S(t * 6)) });
  },
  gio_hai_tay(t) {        // hai tay giơ cao, nhún nhảy (ăn mừng)
    const j = Math.abs(S(t * 5));
    return P({ lean: -4, aL: 150 + 6 * S(t * 7), eL: 22, aR: 158 + 6 * S(t * 7 + 1), eR: 22, tL: 6, tR: -6, kL: 10, kR: 10, head: -6, up: 36 * j });
  },
  ngoi_go(t) {            // ngồi gõ máy
    const g = S(t * 15), g2 = S(t * 15 + 1.7);
    return P({ lean: 4, head: 8, aL: 42, eL: 60 + 9 * g, aR: 46, eR: 55 + 9 * g2, tL: 88, kL: 88, tR: 92, kR: 92 });
  },
  ngoi(t) {               // ngồi yên, tay đặt lên đùi, đầu hơi lắc
    const b = S(t * 1.7);
    return P({ lean: 3 + b, head: 2 + 3 * b, aL: 28, eL: 70, aR: 24, eR: 66, tL: 88, kL: 88, tR: 92, kR: 92 });
  },
  ngoi_noi(t) {           // ngồi và nói chuyện, tay khoa lên
    return P({ lean: 3, head: 3 * S(t * 2.6), aL: 30 + 14 * S(t * 3), eL: 60 + 26 * S(t * 4.1), aR: 20, eR: 70, tL: 88, kL: 88, tR: 92, kR: 92, mom: Math.abs(S(t * 9)) });
  },
  uong(t) {               // uống (tay trái cầm cốc đưa lên miệng)
    const p = (t % 3.2), k = sm(p / 0.55) * (1 - sm((p - 2.2) / 0.55));
    return P({ lean: 2 - 4 * k, head: -14 * k + 3, aL: lerp(8, 78, k), eL: lerp(24, 112, k), aR: -8, eR: 26, tL: 2, tR: -3 });
  },
  an(t) {                 // ăn: tay đưa lên miệng nhịp nhanh hơn
    const p = (t % 1.7), k = sm(p / 0.35) * (1 - sm((p - 0.95) / 0.35));
    return P({ lean: 2 - 3 * k, head: -8 * k + 3, aL: lerp(10, 70, k), eL: lerp(24, 116, k), aR: -8, eR: 26, mom: k > 0.8 ? 0.6 : 0 });
  },
  mo_tu_lanh(t) {         // tay với ra trước (mở tủ lạnh, nhìn vào trong)
    const k = 0.5 + 0.5 * S(t * 5.2 - 1.2);
    return P({ lean: 7 * k, head: 8, aL: lerp(30, 76, k), eL: 28, aR: -10, eR: 28, tL: 4, tR: -4 });
  },
  doc_sach(t) {           // đọc sách, đầu lắc lư
    return P({ rot: 2.5 * S(t * 1.6), lean: 4, head: 16 + 7 * S(t * 2.4), aL: 52, eL: 58, aR: 56, eR: 52, tL: 3 + 4 * S(t * 1.6), tR: -3, kL: 4, kR: 4 });
  },
  dien_thoai(t) {         // cúi xuống xem điện thoại
    return P({ lean: 5, head: 20 + 4 * S(t * 1.3), aL: 48, eL: 92, aR: -6, eR: 28, tL: 4, tR: -4 });
  },
  lo_mo(t) {              // lảo đảo buồn ngủ, đầu gục, đầu gối khuỵu
    const sw = S(t * 1.3), nod = S(t * 2.1);
    return P({ rot: 5 * sw, lean: 6 + 3 * nod, head: 24 + 22 * nod, aL: 4 + 4 * sw, eL: 26, aR: -4, eR: 26, tL: 10 + 8 * (0.5 + 0.5 * nod), kL: 16 + 16 * (0.5 + 0.5 * nod), tR: -4, kR: 10 + 12 * (0.5 + 0.5 * nod) });
  },
  gat_gu(t) {             // gật gù rồi giật mình ngẩng lên
    const per = 2.4, p = (t % per) / per;
    const dn = p < 0.78 ? sm(p / 0.78) : 1 - sm((p - 0.78) / 0.06) * 1.25;
    return P({ rot: 3 * dn, lean: 4 + 14 * dn, head: 6 + 40 * dn, aL: 4, eL: 24, aR: -4, eR: 24, tL: 6 * dn, kL: 10 * dn, tR: -2, kR: 6 * dn });
  },
  nga(t) {                // ngã ngửa: tay quơ, rồi nằm
    const a = sm(t / 0.35), f = sm((t - 0.3) / 0.62), l = clamp((t - 0.92) * 14, 0, 40);
    return P({ rot: -90 * f, lean: lerp(0, -10, a) * (1 - f), head: 0, aL: lerp(8, 150, a) * (1 - f) + 10 * f, eL: 30, aR: lerp(-8, 170, a) * (1 - f) - 8 * f, eR: 30,
      tL: 4 + 10 * a * (1 - f), kL: 8 * (1 - f), tR: -4, kR: 6 * (1 - f), up: 14 * Math.max(0, S(l)) * Math.exp(-Math.max(0, t - 0.92) * 5) });
  },
  nam(t) {                // nằm ngửa thở
    const b = S(t * 1.8);
    return P({ rot: -90, lean: 0, head: 0, aL: 10 + 2 * b, eL: 10, aR: -8, eR: 10, tL: 3, tR: -5, dy: 0, up: 1.2 * b });
  },
  khuyu(t) {              // suy sụp một chỗ
    return P({ lean: 12, head: 30, aL: 6, eL: 24, aR: -6, eR: 24, tL: 20, kL: 36, tR: -8, kR: 22 });
  },
  // ---- hai nhân vật tương tác
  noi(t) {                // đứng nói chuyện, tay khoa khuỷu cong
    return P({ lean: 2 + 1.5 * S(t * 2.2), head: 3 * S(t * 2.6), aR: 34 + 22 * S(t * 3.1), eR: 62 + 32 * S(t * 4.3 + 1), aL: 14 + 10 * S(t * 2.3 + 2), eL: 44 + 16 * S(t * 3.3),
      tL: 8, tR: -6, mom: Math.abs(S(t * 9.5)) });
  },
  lang_nghe(t) {          // đứng nghe, một tay đặt lên cằm, đầu nghiêng gật nhẹ
    return P({ lean: 2, head: 8 + 5 * S(t * 1.7), aL: 40, eL: 125, aR: -8, eR: 40, tL: 6, tR: -5 });
  },
  chi(t) {                // chỉ tay ra trước
    const k = sm(t / 0.3);
    return P({ lean: 5 * k, head: -2, aR: lerp(-6, 80, k), eR: lerp(26, 6, k) + 3 * S(t * 7), aL: 6, eL: 28, tL: 8, tR: -6, mom: 0.4 * Math.abs(S(t * 8)) });
  },
  bat_tay(t) {            // bắt tay: tay đưa ngang, cẳng tay rung nhẹ
    return P({ lean: 5, aR: 76, eR: 12 + 10 * S(t * 11), aL: 6, eL: 28, tL: 8, tR: -6 });
  },
  dua_vat(t) {            // hai tay đưa vật ra trước
    const k = sm(t / 0.4);
    return P({ lean: 4 * k, aL: lerp(6, 72, k), eL: lerp(24, 18, k), aR: lerp(-6, 66, k), eR: lerp(26, 22, k), tL: 6, tR: -5 });
  },
  cuoi(t) {               // cười lớn, rung người, tay ôm bụng
    return P({ lean: 6 + 2 * S(t * 14), head: -14 + 6 * S(t * 14), aL: 28, eL: 100, aR: -4, eR: 40, tL: 6, tR: -4, kL: 8, kR: 6, up: 6 * Math.abs(S(t * 14)), mom: 0.85 });
  },
  nhay(t) {               // nhảy tại chỗ, tay vung lên
    const per = 0.86, p = (t % per) / per, h = S(p * Math.PI), air = h > 0.05;
    return P({ lean: -2, aL: lerp(20, 140, h), eL: 20, aR: lerp(-20, 150, h), eR: 20, tL: 14 * h, kL: 40 * h, tR: -12 * h, kR: 36 * h, up: 70 * h, head: -4 * h, mom: air ? 0.6 : 0 });
  },
  gat_dau(t) {            // gật đầu đồng ý
    return P({ lean: 2, head: 5 + 13 * S(t * 6), aL: 7, eL: 26, aR: -7, eR: 30, tL: 8, tR: -6 });
  },
  lac_dau(t) {            // lắc đầu / từ chối: người lắc nhẹ, hai tay xua
    return P({ rot: 2.5 * S(t * 8), lean: 0, head: 3 * S(t * 8), aR: 40, eR: 60 + 10 * S(t * 8), aL: 8, eL: 28, tL: 8, tR: -6 });
  },
  giat_minh(t) {          // giật mình: ngả ra sau, hai tay giơ, nhảy lên
    const k = Math.exp(-t * 2.6), j = S(clamp(t / 0.35, 0, 1) * Math.PI);
    return P({ lean: -16 * clamp(t * 12, 0, 1) * (0.4 + 0.6 * k), head: -6, aL: 120 * clamp(t * 10, 0, 1), eL: 30, aR: 130 * clamp(t * 10, 0, 1), eR: 30, tL: 10, kL: 12 * j, tR: -8, kR: 10 * j, up: 34 * j, mom: 0.8 * k });
  },
  chong_nanh(t) {         // tay chống nạnh, ngẩng đầu tự tin
    return P({ lean: -2, head: -4, aL: 38, eL: 118, aR: -38, eR: 118, tL: 10, tR: -9 });
  },
  gio_bien(t) {           // giơ cao tấm biển bằng hai tay
    return P({ lean: -2, aL: 150, eL: 18, aR: 156, eR: 18, tL: 6, tR: -6, head: -4 });
  },
};
export const DANH_SACH_HANH_DONG = Object.keys(HANH_DONG);

// ---------------------------------------------------------------- tính tư thế (trộn mượt với hành động trước)
export function tuThe(hd, t, phaseFn) {
  let i = 0;
  for (let k = 0; k < hd.length; k++) if (t >= hd[k].t) i = k;
  const cur = hd[i];
  const tl = (t - cur.t) * (cur.toc_do || 1);
  const f = HANH_DONG[cur.kieu] || HANH_DONG.dung;
  const pose = f(tl, phaseFn(t, cur));
  if (i > 0) {
    const w = sm((t - cur.t) / 0.28);
    if (w < 1) {
      const pr = hd[i - 1];
      const pf = HANH_DONG[pr.kieu] || HANH_DONG.dung;
      const p0 = pf((t - pr.t) * (pr.toc_do || 1), phaseFn(t, pr));
      for (const k of KEYS) pose[k] = lerp(p0[k], pose[k], w);
    }
  }
  return { pose, cur };
}

// ---------------------------------------------------------------- hình học
function rot2(p, c, a) {
  const x = p[0] - c[0], y = p[1] - c[1], ca = C(a), sa = S(a);
  return [c[0] + x * ca - y * sa, c[1] + x * sa + y * ca];
}
function dirDown(a) { return [S(rad(a)), C(rad(a))]; }
function dirUp(a) { return [S(rad(a)), -C(rad(a))]; }
function add(p, d, l) { return [p[0] + d[0] * l, p[1] + d[1] * l]; }

export function khungXuong(po, RR = R_QUE) {
  const hip = [HIP[0] + po.dx, HIP[1] + po.dy];
  const ut = dirUp(po.lean);
  const pp = [C(rad(po.lean)), S(rad(po.lean))];            // hướng ngang của thân (về phía mặt)
  const neck = add(hip, ut, RR.torso);
  const vai0 = add(hip, ut, RR.torso - RR.vai);
  const hd = add(neck, dirUp(po.lean + po.head), RR.hoff);
  const arm = (a, e, sd) => { const v = add(vai0, pp, sd * RR.sh); const el = add(v, dirDown(a), RR.upper); return [v, el, add(el, dirDown(a + e), RR.fore)]; };
  const leg = (t, k, sd) => { const h0 = add(hip, pp, sd * RR.hw); const kn = add(h0, dirDown(t), RR.thigh); return [h0, kn, add(kn, dirDown(t - k), RR.shin)]; };
  const j = { hip, neck, head: hd, armL: arm(po.aL, po.eL, 1), armR: arm(po.aR, po.eR, -1), legL: leg(po.tL, po.kL, 1), legR: leg(po.tR, po.kR, -1) };
  const tong = rad(po.rot);
  const xoay = p => rot2(p, hip, tong);
  for (const k of ['neck', 'head']) j[k] = xoay(j[k]);
  for (const k of ['armL', 'armR', 'legL', 'legR']) j[k] = j[k].map(xoay);
  j.angHead = po.lean + po.head + po.rot;
  return j;
}

function diemThap(j, RR = R_QUE) {   // điểm thấp nhất (y lớn nhất) để tự đặt chạm đất
  let m = -1e9;
  for (const k of ['legL', 'legR']) for (const p of j[k]) m = Math.max(m, p[1]);
  for (const k of ['armL', 'armR']) m = Math.max(m, j[k][2][1]);
  m = Math.max(m, j.head[1] + RR.head, j.neck[1], j.hip ? j.hip[1] : -1e9);
  return m;
}

// ---------------------------------------------------------------- vẽ
const DEN = '#101010', TRANG = '#fbfbf6';
const MAU_PK = { non: '#d94f4f', no: '#e0457b', ca_vat: '#2e6fd6', toc: '#3a2a22', kinh: '#101010', mu_len: '#2e8f6a' };
function chuoi(ctx, pts, rong) {
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
  for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
  ctx.strokeStyle = DEN; ctx.lineWidth = rong + 16; ctx.stroke();
  ctx.strokeStyle = TRANG; ctx.lineWidth = rong; ctx.stroke();
}
function ban_tay(ctx, p, r = 13) {   // bàn tay tròn nhỏ ở cuối cẳng tay
  ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, PI2); ctx.fillStyle = TRANG; ctx.fill();
  ctx.lineWidth = 7; ctx.strokeStyle = DEN; ctx.stroke();
}
function matNguoi(ctx, bc, t, seed, mom) {
  const ep = (x, y, r) => { ctx.beginPath(); ctx.arc(x, y, r, 0, PI2); ctx.fill(); };
  ctx.fillStyle = DEN; ctx.strokeStyle = DEN; ctx.lineCap = 'round'; ctx.lineWidth = 6;
  const ex = [22 - 14, 22 + 14], ey = -6;
  const blink = (t / 3.1 + hash(seed)) % 1 < 0.035;
  const nham = () => { for (const x of ex) { ctx.beginPath(); ctx.arc(x, ey - 2, 9, 0.15 * Math.PI, 0.85 * Math.PI); ctx.stroke(); } };
  const vong = (r, d) => { for (const x of ex) { ctx.fillStyle = '#fff'; ctx.beginPath(); ctx.arc(x, ey, r, 0, PI2); ctx.fill(); ctx.lineWidth = 5; ctx.stroke(); ctx.fillStyle = DEN; ep(x + 3, ey + 1, d); } };
  const mieng = (r) => { // miệng nói: mở theo mom (0..1)
    ctx.fillStyle = DEN; ctx.beginPath(); ctx.ellipse(26, 27, 6 + 5 * r, 2.5 + 11 * r, 0, 0, PI2); ctx.fill();
  };
  const long_may = (goc) => { ctx.lineWidth = 6; for (const [i, x] of ex.entries()) { ctx.beginPath(); ctx.moveTo(x - 9, ey - 16 - goc * (i ? -1 : 1)); ctx.lineTo(x + 9, ey - 16 + goc * (i ? -1 : 1)); ctx.stroke(); } };
  const noi = mom > 0.05;
  switch (bc) {
    case 'mo_to':   vong(13, 4.5); ctx.beginPath(); ctx.arc(24, 26, 8 + 3 * mom, 0, PI2); ctx.lineWidth = 5; ctx.stroke(); break;
    case 'hoang':   vong(14, 3.2); ctx.beginPath(); ctx.ellipse(24, 28, 9, 12, 0, 0, PI2); ctx.fillStyle = DEN; ctx.fill(); break;
    case 'met':     for (const x of ex) { ep(x, ey + 3, 6); ctx.fillStyle = TRANG; ctx.fillRect(x - 9, ey - 6, 18, 8); ctx.fillStyle = DEN; ctx.fillRect(x - 10, ey + 1, 20, 4); }
                    ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(14, 27); ctx.quadraticCurveTo(24, 21, 34, 27); ctx.stroke(); break;
    case 'nham':    nham(); ctx.beginPath(); ctx.arc(24, 24, 5, 0, PI2); ctx.lineWidth = 4; ctx.stroke(); break;
    case 'vui':     if (blink) nham(); else { for (const x of ex) ep(x, ey, 6); }
                    if (noi) { ctx.fillStyle = DEN; ctx.beginPath(); ctx.arc(24, 22, 10 + 6 * mom, 0.05 * Math.PI, 0.95 * Math.PI); ctx.closePath(); ctx.fill(); }
                    else { ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(24, 14, 15, 0.15 * Math.PI, 0.85 * Math.PI); ctx.stroke(); } break;
    case 'cuoi':    nham();     // cười tít mắt, miệng chữ D
                    ctx.fillStyle = DEN; ctx.beginPath(); ctx.arc(24, 20, 14, 0, Math.PI); ctx.closePath(); ctx.fill();
                    ctx.fillStyle = '#e0457b'; ctx.beginPath(); ctx.arc(24, 33, 6, Math.PI, PI2); ctx.fill(); break;
    case 'gian':    for (const x of ex) ep(x, ey + 2, 6); long_may(8);
                    if (noi) mieng(mom * 0.8); else { ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(24, 36, 11, 1.2 * Math.PI, 1.8 * Math.PI); ctx.stroke(); } break;
    case 'buon':    for (const x of ex) ep(x, ey + 2, 6); long_may(-8);
                    ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(24, 38, 11, 1.2 * Math.PI, 1.8 * Math.PI); ctx.stroke();
                    ctx.fillStyle = '#7fc4ff'; ctx.beginPath(); ctx.ellipse(34, 12, 3.5, 6, 0, 0, PI2); ctx.fill(); break;
    default:        if (blink) nham(); else { for (const x of ex) ep(x, ey, 6.5); }   // ngơ ngác
                    if (noi) mieng(mom); else { ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(24, 27, 4, 0, PI2); ctx.stroke(); }
  }
}
// phụ kiện vẽ trong hệ toạ độ đầu (mặt hướng về +x). sau=true: phần nằm phía sau đầu
function phuKien(ctx, pk, sau) {
  for (const o of pk) {
    const kieu = typeof o === 'string' ? o : o.kieu, mau = (typeof o === 'object' && o.mau) || MAU_PK[kieu] || '#d94f4f';
    ctx.lineJoin = 'round'; ctx.lineCap = 'round';
    if (kieu === 'toc' && sau) {   // tóc dài buộc đuôi: hai dải ở phía sau đầu
      ctx.fillStyle = mau; ctx.strokeStyle = DEN; ctx.lineWidth = 7;
      ctx.beginPath(); ctx.moveTo(-6, -48); ctx.quadraticCurveTo(-78, -30, -70, 40); ctx.quadraticCurveTo(-52, 74, -38, 56); ctx.quadraticCurveTo(-44, 18, -2, -4); ctx.closePath(); ctx.fill(); ctx.stroke();
    }
    if (!sau) {
      if (kieu === 'non') {
        ctx.fillStyle = mau; ctx.strokeStyle = DEN; ctx.lineWidth = 7;
        ctx.beginPath(); ctx.arc(2, -8, 54, Math.PI * 1.03, Math.PI * 1.97); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(30, -50); ctx.quadraticCurveTo(78, -46, 86, -30); ctx.lineTo(48, -28); ctx.closePath(); ctx.fill(); ctx.stroke();
      } else if (kieu === 'mu_len') {
        ctx.fillStyle = mau; ctx.strokeStyle = DEN; ctx.lineWidth = 7;
        ctx.beginPath(); ctx.arc(0, -6, 56, Math.PI * 1.02, Math.PI * 1.98); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.arc(0, -66, 12, 0, PI2); ctx.fillStyle = '#fbfbf6'; ctx.fill(); ctx.stroke();
      } else if (kieu === 'kinh') {
        ctx.strokeStyle = DEN; ctx.lineWidth = 6; ctx.fillStyle = 'rgba(190,225,255,.35)';
        for (const x of [8, 36]) { ctx.beginPath(); ctx.arc(x, -6, 14, 0, PI2); ctx.fill(); ctx.stroke(); }
        ctx.beginPath(); ctx.moveTo(22, -6); ctx.lineTo(22, -6); ctx.moveTo(-6, -8); ctx.lineTo(-40, -14); ctx.stroke();
      } else if (kieu === 'no') {
        ctx.fillStyle = mau; ctx.strokeStyle = DEN; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(-16, -52); ctx.lineTo(-44, -72); ctx.lineTo(-44, -36); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(-16, -52); ctx.lineTo(12, -72); ctx.lineTo(12, -36); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.arc(-16, -52, 8, 0, PI2); ctx.fill(); ctx.stroke();
      }
    }
  }
}
function caVat(ctx, neck, ang, mau) {
  ctx.save(); ctx.translate(neck[0], neck[1]); ctx.rotate(rad(ang));
  ctx.fillStyle = mau; ctx.strokeStyle = DEN; ctx.lineWidth = 6; ctx.lineJoin = 'round';
  ctx.beginPath(); ctx.moveTo(-9, 14); ctx.lineTo(9, 14); ctx.lineTo(0, 24); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.beginPath(); ctx.moveTo(0, 24); ctx.lineTo(-11, 64); ctx.lineTo(0, 78); ctx.lineTo(11, 64); ctx.closePath(); ctx.fill(); ctx.stroke();
  ctx.restore();
}
function vat(ctx, loai, tay, tay2, t) {
  const [x, y] = tay;
  ctx.lineJoin = 'round'; ctx.lineCap = 'round';
  if (loai === 'coc') {
    ctx.fillStyle = '#fff'; ctx.strokeStyle = DEN; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(x - 20, y - 40); ctx.lineTo(x - 16, y + 12); ctx.lineTo(x + 16, y + 12); ctx.lineTo(x + 20, y - 40); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#7a4a2a'; ctx.fillRect(x - 17, y - 36, 34, 12);
    ctx.beginPath(); ctx.arc(x + 24, y - 14, 12, -1.2, 1.2); ctx.stroke();
  } else if (loai === 'sach') {
    ctx.fillStyle = '#d94f4f'; ctx.strokeStyle = DEN; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.rect(x - 8, y - 46, 70, 54); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#fff7e0'; ctx.fillRect(x - 2, y - 40, 58, 42);
    ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(x + 27, y - 40); ctx.lineTo(x + 27, y + 2); ctx.stroke();
  } else if (loai === 'dien_thoai') {
    ctx.fillStyle = '#2b2f3a'; ctx.strokeStyle = DEN; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.roundRect(x - 2, y - 44, 34, 58, 6); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#9fd8ff'; ctx.fillRect(x + 3, y - 38, 24, 44);
  } else if (loai === 'tui') {      // túi xách
    ctx.fillStyle = '#e0457b'; ctx.strokeStyle = DEN; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(x - 24, y + 4); ctx.lineTo(x + 28, y + 4); ctx.lineTo(x + 34, y + 54); ctx.lineTo(x - 30, y + 54); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(x + 2, y + 4, 18, Math.PI, PI2); ctx.stroke();
  } else if (loai === 'gio') {      // giỏ mua hàng
    ctx.fillStyle = '#e8503a'; ctx.strokeStyle = DEN; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(x - 36, y + 6); ctx.lineTo(x + 40, y + 6); ctx.lineTo(x + 30, y + 58); ctx.lineTo(x - 26, y + 58); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.arc(x + 2, y + 6, 36, Math.PI, PI2); ctx.stroke();
    ctx.fillStyle = '#f2c14e'; ctx.beginPath(); ctx.arc(x - 8, y + 2, 12, 0, PI2); ctx.fill(); ctx.stroke();
  } else if (loai === 'xe') {       // xe đẩy siêu thị (tay nắm ở phía sau, xe phía trước)
    const [x2, y2] = tay2 || tay;
    const bx = Math.max(x, x2), by = Math.max(y, y2);
    ctx.strokeStyle = DEN; ctx.lineWidth = 7; ctx.fillStyle = 'rgba(210,225,235,.85)';
    ctx.beginPath(); ctx.moveTo(bx - 4, by - 4); ctx.lineTo(bx + 120, by - 4); ctx.lineTo(bx + 98, by + 66); ctx.lineTo(bx + 18, by + 66); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#e8503a'; ctx.fillRect(bx + 6, by - 24, 30, 24); ctx.strokeRect(bx + 6, by - 24, 30, 24);
    ctx.fillStyle = '#f2c14e'; ctx.beginPath(); ctx.arc(bx + 66, by - 14, 15, 0, PI2); ctx.fill(); ctx.stroke();
    for (const wx of [bx + 28, bx + 92]) { ctx.fillStyle = '#333'; ctx.beginPath(); ctx.arc(wx, by + 82, 12, 0, PI2); ctx.fill(); ctx.stroke(); }
  } else if (loai === 'bong') {
    ctx.fillStyle = '#f2f2f2'; ctx.strokeStyle = DEN; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.arc(x + 14, y - 8, 30, 0, PI2); ctx.fill(); ctx.stroke();
    ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(x + 14, y - 8, 14, 0, PI2); ctx.stroke();
  } else if (loai === 'tao') {
    ctx.fillStyle = '#d93a3a'; ctx.strokeStyle = DEN; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.arc(x + 4, y - 6, 20, 0, PI2); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = '#4a7c59'; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(x + 4, y - 26); ctx.lineTo(x + 10, y - 38); ctx.stroke();
  } else if (loai === 'bien') {     // tấm biển giơ cao bằng hai tay
    const [x2, y2] = tay2 || tay; const mx = (x + x2) / 2, my = Math.min(y, y2);
    ctx.fillStyle = '#f2c14e'; ctx.strokeStyle = DEN; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.rect(mx - 70, my - 130, 140, 100); ctx.fill(); ctx.stroke();
    ctx.fillStyle = DEN; ctx.font = '900 64px "BeVietnamPro",Arial,sans-serif'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText('!?', mx, my - 80);
  }
}
function bieuTuong(ctx, loai, t, bx, by) {
  if (!loai) return;
  const bob = S(t * 4) * 5;
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  ctx.font = '900 64px "BeVietnamPro","Helvetica Neue",Arial,sans-serif';
  ctx.lineJoin = 'round'; ctx.strokeStyle = DEN; ctx.lineWidth = 12;
  ctx.strokeText(loai, bx, by + bob); ctx.fillStyle = loai.indexOf('Z') >= 0 ? '#9fd0ff' : '#ffd84a'; ctx.fillText(loai, bx, by + bob);
}

// ================================================================ KIỂU MỚI "dau-to" (bản 1.1)
// Đầu tròn TO viền mực dày, mặt biểu cảm rõ (mắt, lông mày, miệng), thân là khối áo màu có chi tiết nhỏ, tay chân que đen, phụ kiện tuỳ chọn.
// Phong cách chung (đầu tròn viền đậm, áo màu, tay chân que) là kiểu phổ biến; không vẽ lại nhân vật hay logo của kênh nào.
const DEN2 = '#0d0d10', DA = '#fdfdfb';
const DS_AO = ['#d94f4f', '#f2b134', '#7e57c2', '#3f7fd0', '#4aa56a', '#ee8a3a', '#d6578f', '#2fa7a0'];
const MAU_PK2 = { mu_luoi_trai: '#3f7fd0', non: '#d94f4f', mu_beret: '#3a5a8c', mu_len: '#2e8f6a', toc: '#5b3a29', toc_ngan: '#6b4a30', toc_bup: '#7a4a2e', no: '#e0457b', but_chi: '#f2c14e', kinh: '#0d0d10', ca_vat: '#2e6fd6' };
const toi = (hex, k) => { const h = String(hex).replace('#', ''); const n = parseInt(h.length === 3 ? h.split('').map(c => c + c).join('') : h, 16); const f = v => Math.max(0, Math.min(255, Math.round(v * k))); return 'rgb(' + f((n >> 16) & 255) + ',' + f((n >> 8) & 255) + ',' + f(n & 255) + ')'; };

function duongCong(ctx, pts, rong) {          // 3 điểm (gốc, khuỷu/gối, đầu mút): đường que đen cong mềm qua khuỷu
  const m = (a, b) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  ctx.lineCap = 'round'; ctx.lineJoin = 'round'; ctx.strokeStyle = DEN2; ctx.lineWidth = rong;
  const a = m(pts[0], pts[1]), b = m(pts[1], pts[2]);
  ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]); ctx.lineTo(a[0], a[1]); ctx.quadraticCurveTo(pts[1][0], pts[1][1], b[0], b[1]); ctx.lineTo(pts[2][0], pts[2][1]); ctx.stroke();
}
function banChan(ctx, p, rot, dai = 30) {      // bàn chân: nét ngắn đen hướng về phía mặt
  const a = rad(rot);
  ctx.lineCap = 'round'; ctx.strokeStyle = DEN2; ctx.lineWidth = 14;
  ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(p[0] + dai * C(a), p[1] + dai * S(a)); ctx.stroke();
}
function tayDen(ctx, p, r = 12.5) { ctx.beginPath(); ctx.arc(p[0], p[1], r, 0, PI2); ctx.fillStyle = DEN2; ctx.fill(); }

// khối áo: hệ toạ độ gốc ở hông, trục lên = -y, rộng ~124 px, cao = H (hông tới cổ)
function ao(ctx, H, mau, ct, ten, cavat, lat) {
  const th = ctx;
  th.save();
  th.beginPath();
  th.moveTo(-36, -H);
  th.bezierCurveTo(-66, -H * 0.86, -72, -H * 0.28, -54, 8);
  th.bezierCurveTo(-42, 34, 42, 34, 54, 8);
  th.bezierCurveTo(72, -H * 0.28, 66, -H * 0.86, 36, -H);
  th.quadraticCurveTo(0, -H - 14, -36, -H);
  th.closePath();
  th.fillStyle = mau; th.fill();
  th.save(); th.clip();                                          // đổ khối: tối phía dưới/phải, sáng nhẹ phía trên/trái
  const g = th.createLinearGradient(-60, -H, 60, 20);
  g.addColorStop(0, 'rgba(255,255,255,.20)'); g.addColorStop(0.45, 'rgba(255,255,255,0)'); g.addColorStop(1, 'rgba(0,0,0,.30)');
  th.fillStyle = g; th.fillRect(-90, -H - 20, 180, H + 70);
  th.strokeStyle = 'rgba(0,0,0,.13)'; th.lineWidth = 3;           // vài nếp vải
  th.beginPath(); th.moveTo(-26, -H * 0.42); th.quadraticCurveTo(-10, -H * 0.36, -22, -H * 0.2); th.moveTo(24, -H * 0.5); th.quadraticCurveTo(34, -H * 0.4, 28, -H * 0.24); th.stroke();
  if (ct.includes('soc')) { th.fillStyle = 'rgba(255,255,255,.55)'; for (const yy of [0.22, 0.4, 0.58]) th.fillRect(-90, -H * yy - 8, 180, 12); }
  th.restore();
  th.lineJoin = 'round'; th.lineWidth = 9; th.strokeStyle = DEN2; th.stroke();
  th.lineJoin = 'round'; th.lineCap = 'round';
  const dau = -H + 22;
  if (ct.includes('co')) {                                      // cổ áo polo + hai khuy
    th.fillStyle = toi(mau, 1.22); th.strokeStyle = DEN2; th.lineWidth = 5;
    th.beginPath(); th.moveTo(-6, dau - 6); th.lineTo(-40, dau - 4); th.lineTo(-22, dau + 30); th.closePath(); th.fill(); th.stroke();
    th.beginPath(); th.moveTo(6, dau - 6); th.lineTo(40, dau - 4); th.lineTo(22, dau + 30); th.closePath(); th.fill(); th.stroke();
    th.fillStyle = '#fff'; for (const yy of [dau + 22, dau + 44]) { th.beginPath(); th.arc(0, yy, 5, 0, PI2); th.fill(); th.lineWidth = 3; th.stroke(); }
  }
  if (cavat) {                                                  // cà vạt
    th.fillStyle = cavat; th.strokeStyle = DEN2; th.lineWidth = 5;
    th.beginPath(); th.moveTo(-10, dau - 2); th.lineTo(10, dau - 2); th.lineTo(4, dau + 12); th.lineTo(-4, dau + 12); th.closePath(); th.fill(); th.stroke();
    th.beginPath(); th.moveTo(-4, dau + 12); th.lineTo(4, dau + 12); th.lineTo(13, dau + 66); th.lineTo(0, dau + 82); th.lineTo(-13, dau + 66); th.closePath(); th.fill(); th.stroke();
  }
  if (ct.includes('logo')) {                                    // huy hiệu tròn ở ngực (hình sao, không phải logo thật của ai)
    const lx = 26, ly = dau + 56;
    th.fillStyle = '#f2c14e'; th.strokeStyle = DEN2; th.lineWidth = 5; th.beginPath(); th.arc(lx, ly, 17, 0, PI2); th.fill(); th.stroke();
    th.fillStyle = '#fff6d8'; th.beginPath();
    for (let i = 0; i < 10; i++) { const r2 = i % 2 ? 4.5 : 10.5, a = -Math.PI / 2 + i * Math.PI / 5; th.lineTo(lx + r2 * C(a), ly + r2 * S(a)); }
    th.closePath(); th.fill();
  }
  if (ct.includes('tui')) {                                     // túi ngực / túi bụng
    th.strokeStyle = 'rgba(0,0,0,.55)'; th.lineWidth = 4; th.fillStyle = 'rgba(0,0,0,.10)';
    th.beginPath(); th.rect(-34, -H * 0.36, 40, 34); th.fill(); th.stroke();
  }
  if (ct.includes('the_ten')) {                                 // thẻ tên nhỏ
    const tw = 62, tx = -4, ty = dau + 70;
    th.save(); th.translate(tx, ty); if (lat) th.scale(-1, 1); th.rotate(-0.07);
    th.fillStyle = '#fffdf0'; th.strokeStyle = DEN2; th.lineWidth = 4; th.beginPath(); th.roundRect(-tw / 2, -13, tw, 26, 4); th.fill(); th.stroke();
    th.fillStyle = DEN2; th.font = '900 17px "BeVietnamPro",Arial,sans-serif'; th.textAlign = 'center'; th.textBaseline = 'middle';
    th.fillText(String(ten || '').slice(0, 7).toUpperCase(), 0, 2);
    th.restore();
  }
  th.restore();
}

// mặt: gốc ở tâm đầu, +x là hướng mặt nhìn; đầu bán kính 92
function matMoi(ctx, bc, t, seed, mom) {
  const FX = 14, EX = [FX - 33, FX + 35], EY = -2, MX = FX + 8, MY = 42;
  ctx.lineCap = 'round'; ctx.lineJoin = 'round';
  const blink = (t / 3.3 + hash(seed)) % 1 < 0.032;
  const noi = mom > 0.05;
  const dot = (x, y, rx = 8, ry = 11) => { ctx.fillStyle = DEN2; ctx.beginPath(); ctx.ellipse(x + 2, y, rx, ry, 0, 0, PI2); ctx.fill(); };
  const lid = (x, y, w = 17, hh = 12) => {                       // mắt nửa nhắm: nửa đĩa đen dưới vạch mi
    ctx.fillStyle = DEN2; ctx.beginPath(); ctx.ellipse(x + 2, y + 4, w - 3, hh, 0, 0, Math.PI); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = DEN2; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(x - w, y + 3); ctx.lineTo(x + w, y + 3); ctx.stroke();
  };
  const wide = (x, y, r = 19, p = 6) => {                        // mắt trợn: tròng trắng viền đen + đồng tử nhỏ
    ctx.fillStyle = '#fff'; ctx.strokeStyle = DEN2; ctx.lineWidth = 6; ctx.beginPath(); ctx.arc(x, y, r, 0, PI2); ctx.fill(); ctx.stroke();
    ctx.fillStyle = DEN2; ctx.beginPath(); ctx.arc(x + 4, y + 1, p, 0, PI2); ctx.fill();
  };
  const vom = (x, y, r = 14, up = true) => { ctx.strokeStyle = DEN2; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(x, y, r, up ? 1.12 * Math.PI : 0.12 * Math.PI, up ? 1.88 * Math.PI : 0.88 * Math.PI); ctx.stroke(); };
  const may = (x, dy1, dy2, w = 17, y = EY - 30) => { ctx.strokeStyle = DEN2; ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(x - w, y + dy1); ctx.lineTo(x + w, y + dy2); ctx.stroke(); };
  const chiMieng = (len = 12, dy = 0) => { ctx.strokeStyle = DEN2; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(MX - len, MY + dy); ctx.lineTo(MX + len, MY + dy); ctx.stroke(); };
  const moNoi = (r) => { ctx.fillStyle = DEN2; ctx.beginPath(); ctx.ellipse(MX, MY + 2, 13 + 8 * r, 4 + 17 * r, 0, 0, PI2); ctx.fill();
    if (r > 0.3) { ctx.fillStyle = '#e0526a'; ctx.beginPath(); ctx.ellipse(MX, MY + 2 + 12 * r, 8 + 4 * r, 4 + 5 * r, 0, 0, Math.PI); ctx.fill(); } };
  const mat2 = (f) => { if (blink) { for (const x of EX) { ctx.strokeStyle = DEN2; ctx.lineWidth = 8; ctx.beginPath(); ctx.moveTo(x - 12, EY + 6); ctx.lineTo(x + 14, EY + 6); ctx.stroke(); } } else for (const x of EX) f(x); };
  switch (bc) {
    case 'mo_to':
      for (const x of EX) wide(x, EY, 21, 7); may(EX[0], -4, 4, 17, EY - 40); may(EX[1], -4, 4, 17, EY - 40);
      ctx.fillStyle = DEN2; ctx.beginPath(); ctx.ellipse(MX, MY + 8, 13 + 5 * mom, 17 + 7 * mom, 0, 0, PI2); ctx.fill(); break;
    case 'hoang':
      for (const x of EX) wide(x, EY, 22, 4.2);
      ctx.strokeStyle = DEN2; ctx.lineWidth = 9;
      ctx.beginPath(); ctx.moveTo(EX[0] - 18, EY - 40); ctx.lineTo(EX[0] + 16, EY - 52); ctx.moveTo(EX[1] - 16, EY - 52); ctx.lineTo(EX[1] + 18, EY - 40); ctx.stroke();
      ctx.fillStyle = DEN2; ctx.beginPath(); ctx.ellipse(MX, MY + 10, 18, 22, 0, 0, PI2); ctx.fill();
      ctx.fillStyle = '#fff'; ctx.fillRect(MX - 12, MY - 10, 24, 8);
      ctx.fillStyle = '#7fc4ff'; ctx.strokeStyle = DEN2; ctx.lineWidth = 4; ctx.beginPath(); ctx.ellipse(FX + 78, -42, 7, 12, 0.35, 0, PI2); ctx.fill(); ctx.stroke(); break;
    case 'met':
      for (const x of EX) { lid(x, EY, 17, 9); ctx.strokeStyle = 'rgba(60,40,90,.45)'; ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(x + 2, EY + 22, 15, 0.15 * Math.PI, 0.85 * Math.PI); ctx.stroke(); }
      may(EX[0], 2, -3, 17, EY - 28); may(EX[1], 0, -3, 17, EY - 28);
      if (noi) moNoi(mom * 0.7); else { ctx.strokeStyle = DEN2; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(MX - 14, MY + 6); ctx.quadraticCurveTo(MX, MY - 4, MX + 14, MY + 6); ctx.stroke(); } break;
    case 'nham':
      for (const x of EX) vom(x + 2, EY - 6, 14, false); may(EX[0], 3, 0, 16, EY - 32); may(EX[1], 0, 3, 16, EY - 32);
      if (noi) moNoi(mom * 0.6); else { ctx.fillStyle = DEN2; ctx.beginPath(); ctx.ellipse(MX, MY + 4, 7, 6, 0, 0, PI2); ctx.fill(); } break;
    case 'vui':
      mat2(x => dot(x, EY, 8, 11)); may(EX[0], -6, -9, 17, EY - 32); may(EX[1], -9, -6, 17, EY - 32);
      if (noi) moNoi(Math.max(0.35, mom)); else { ctx.strokeStyle = DEN2; ctx.lineWidth = 8; ctx.beginPath(); ctx.arc(MX, MY - 14, 26, 0.18 * Math.PI, 0.82 * Math.PI); ctx.stroke(); } break;
    case 'cuoi':
      for (const x of EX) vom(x + 2, EY + 8, 15, true); may(EX[0], -4, -8, 17, EY - 34); may(EX[1], -8, -4, 17, EY - 34);
      ctx.fillStyle = DEN2; ctx.beginPath(); ctx.moveTo(MX - 34, MY - 12); ctx.quadraticCurveTo(MX, MY - 6, MX + 34, MY - 12); ctx.quadraticCurveTo(MX + 30, MY + 40, MX, MY + 40); ctx.quadraticCurveTo(MX - 30, MY + 40, MX - 34, MY - 12); ctx.fill();
      ctx.fillStyle = '#e0526a'; ctx.beginPath(); ctx.ellipse(MX, MY + 32, 17, 9, 0, 0, Math.PI); ctx.fill(); break;
    case 'gian':
      for (const x of EX) dot(x, EY + 4, 7.5, 9);
      ctx.strokeStyle = DEN2; ctx.lineWidth = 10; ctx.beginPath(); ctx.moveTo(EX[0] - 18, EY - 36); ctx.lineTo(EX[0] + 16, EY - 20); ctx.moveTo(EX[1] - 16, EY - 20); ctx.lineTo(EX[1] + 20, EY - 36); ctx.stroke();
      if (noi) moNoi(mom * 0.8); else { ctx.fillStyle = '#fff'; ctx.strokeStyle = DEN2; ctx.lineWidth = 6; ctx.beginPath(); ctx.roundRect(MX - 24, MY - 8, 48, 26, 7); ctx.fill(); ctx.stroke();
        ctx.lineWidth = 3.5; ctx.beginPath(); for (const dx of [-12, 0, 12]) { ctx.moveTo(MX + dx, MY - 8); ctx.lineTo(MX + dx, MY + 18); } ctx.moveTo(MX - 24, MY + 5); ctx.lineTo(MX + 24, MY + 5); ctx.stroke(); } break;
    case 'buon':
      for (const x of EX) dot(x, EY + 4, 7.5, 10);
      ctx.strokeStyle = DEN2; ctx.lineWidth = 9; ctx.beginPath(); ctx.moveTo(EX[0] - 18, EY - 20); ctx.lineTo(EX[0] + 16, EY - 34); ctx.moveTo(EX[1] - 16, EY - 34); ctx.lineTo(EX[1] + 18, EY - 20); ctx.stroke();
      if (noi) moNoi(mom * 0.7); else { ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(MX - 18, MY + 12); ctx.quadraticCurveTo(MX, MY - 6, MX + 18, MY + 12); ctx.stroke(); }
      ctx.fillStyle = '#7fc4ff'; ctx.strokeStyle = DEN2; ctx.lineWidth = 4; ctx.beginPath(); ctx.ellipse(EX[1] + 6, EY + 30, 6, 11, 0, 0, PI2); ctx.fill(); ctx.stroke(); break;
    case 'cuoi_deu':                                                   // cười đểu: mắt nửa nhắm, một mày nhướn, miệng nhếch có răng
      for (const x of EX) lid(x, EY, 18, 10);
      may(EX[0], 4, -2, 18, EY - 30); may(EX[1], -12, -22, 18, EY - 30);
      ctx.fillStyle = DEN2; ctx.beginPath(); ctx.moveTo(MX - 26, MY + 8); ctx.quadraticCurveTo(MX + 4, MY + 30, MX + 40, MY - 6); ctx.quadraticCurveTo(MX + 6, MY + 12, MX - 26, MY + 8); ctx.fill();
      ctx.strokeStyle = '#fff'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(MX - 10, MY + 14); ctx.lineTo(MX + 28, MY + 6); ctx.stroke();
      ctx.strokeStyle = DEN2; ctx.lineWidth = 5; ctx.beginPath(); ctx.arc(MX + 44, MY - 6, 9, 1.3 * Math.PI, 0.35 * Math.PI); ctx.stroke();
      if (noi) moNoi(mom * 0.7); break;
    case 'lanh':                                                       // mặt lạnh: mắt nửa nhắm, mày phẳng, miệng thẳng
      for (const x of EX) lid(x, EY, 17, 11); may(EX[0], 0, 4, 17, EY - 28); may(EX[1], 4, 0, 17, EY - 28);
      if (noi) moNoi(mom * 0.8); else chiMieng(14, 8); break;
    default:                                                           // 'ngo': ngơ ngác
      mat2(x => dot(x, EY, 8, 11)); may(EX[0], -4, 2, 17, EY - 32); may(EX[1], 2, -4, 17, EY - 32);
      if (noi) moNoi(mom); else chiMieng(10, 4);
  }
}

// phụ kiện cho kiểu mới: hệ toạ độ đầu (mặt về +x, bán kính 92). sau = phần nằm phía sau đầu
function phuKienMoi(ctx, pk, sau) {
  const EX = [-19, 49], EY = -2;
  const nap = (mau, w = 9) => { ctx.fillStyle = mau; ctx.strokeStyle = DEN2; ctx.lineWidth = w; ctx.lineJoin = 'round'; ctx.lineCap = 'round'; };
  for (const o of pk) {
    const kieu = typeof o === 'string' ? o : o.kieu, mau = (typeof o === 'object' && o.mau) || MAU_PK2[kieu] || '#d94f4f';
    if (sau) {
      if (kieu === 'toc') {                                         // tóc dài buộc đuôi ngựa: đuôi buông phía sau
        nap(mau, 8); ctx.beginPath(); ctx.moveTo(-70, -66); ctx.quadraticCurveTo(-158, -44, -128, 52); ctx.quadraticCurveTo(-112, 104, -86, 78); ctx.quadraticCurveTo(-108, 6, -58, -30); ctx.closePath(); ctx.fill(); ctx.stroke();
      } else if (kieu === 'toc_bup') {                              // búi tóc trên đỉnh, hơi lệch ra sau
        nap(mau, 8); ctx.beginPath(); ctx.arc(-44, -112, 30, 0, PI2); ctx.fill(); ctx.stroke();
        ctx.strokeStyle = 'rgba(0,0,0,.35)'; ctx.lineWidth = 3; ctx.beginPath(); ctx.arc(-44, -112, 17, 3.6, 5.6); ctx.stroke();
      }
      continue;
    }
    if (kieu === 'toc' || kieu === 'toc_bup' || kieu === 'toc_ngan') {   // phần tóc phủ đỉnh đầu + mái
      nap(mau, 9);
      ctx.beginPath(); ctx.moveTo(-96, -14); ctx.arc(0, -4, 99, Math.PI, 2 * Math.PI);
      ctx.bezierCurveTo(88, -36, 62, -58, 30, -52); ctx.bezierCurveTo(10, -66, -26, -62, -50, -48); ctx.bezierCurveTo(-70, -44, -88, -34, -96, -14); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.strokeStyle = 'rgba(0,0,0,.28)'; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(-60, -86); ctx.quadraticCurveTo(-30, -70, -40, -56); ctx.moveTo(10, -98); ctx.quadraticCurveTo(26, -78, 8, -62); ctx.moveTo(60, -78); ctx.quadraticCurveTo(66, -64, 52, -56); ctx.stroke();
      if (kieu === 'toc') { nap('#f2c14e', 4); ctx.beginPath(); ctx.ellipse(-80, -40, 8, 14, 0.4, 0, PI2); ctx.fill(); ctx.stroke(); }
    } else if (kieu === 'mu_luoi_trai' || kieu === 'non') {         // mũ lưỡi trai
      nap(mau, 9);
      ctx.beginPath(); ctx.arc(0, -6, 101, 1.075 * Math.PI, 1.925 * Math.PI); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.save(); ctx.clip(); ctx.fillStyle = 'rgba(255,255,255,.18)'; ctx.fillRect(-110, -120, 90, 120); ctx.restore();
      ctx.strokeStyle = 'rgba(0,0,0,.35)'; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(4, -104); ctx.quadraticCurveTo(46, -80, 50, -34); ctx.moveTo(-50, -92); ctx.quadraticCurveTo(-14, -82, -6, -36); ctx.stroke();
      nap(toi(mau, 0.78), 9); ctx.beginPath(); ctx.moveTo(34, -34); ctx.quadraticCurveTo(112, -62, 142, -30); ctx.quadraticCurveTo(100, -10, 30, -22); ctx.closePath(); ctx.fill(); ctx.stroke();
      nap('#fff', 4); ctx.fillStyle = 'rgba(255,255,255,.9)'; ctx.beginPath(); ctx.arc(0, -108, 7, 0, PI2); ctx.fill(); ctx.stroke();
    } else if (kieu === 'mu_beret') {                               // mũ nồi dẹt có huy hiệu
      nap(mau, 9); ctx.beginPath(); ctx.ellipse(-2, -64, 104, 40, 0.06, 0, PI2); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.roundRect(-8, -112, 16, 16, 5); ctx.fill(); ctx.stroke();
      nap('#f2c14e', 5); ctx.beginPath(); ctx.arc(-38, -60, 17, 0, PI2); ctx.fill(); ctx.stroke();
    } else if (kieu === 'mu_len') {                                 // mũ len có bông
      nap(mau, 9); ctx.beginPath(); ctx.arc(0, -6, 100, 1.04 * Math.PI, 1.96 * Math.PI); ctx.closePath(); ctx.fill(); ctx.stroke();
      nap(toi(mau, 0.78), 8); ctx.beginPath(); ctx.roundRect(-98, -52, 196, 30, 12); ctx.fill(); ctx.stroke();
      nap('#fbfbf6', 7); ctx.beginPath(); ctx.arc(0, -114, 17, 0, PI2); ctx.fill(); ctx.stroke();
    } else if (kieu === 'kinh') {                                   // kính tròn gọng đen
      ctx.strokeStyle = DEN2; ctx.lineWidth = 7; ctx.fillStyle = 'rgba(200,230,255,.38)';
      for (const x of EX) { ctx.beginPath(); ctx.arc(x + 2, EY, 26, 0, PI2); ctx.fill(); ctx.stroke(); }
      ctx.beginPath(); ctx.moveTo(EX[0] + 28, EY - 2); ctx.quadraticCurveTo((EX[0] + EX[1]) / 2 + 2, EY - 12, EX[1] - 24, EY - 2); ctx.moveTo(EX[0] - 24, EY - 4); ctx.lineTo(-92, EY - 10); ctx.stroke();
      ctx.strokeStyle = 'rgba(255,255,255,.8)'; ctx.lineWidth = 4; ctx.beginPath(); ctx.arc(EX[0] + 2, EY, 17, 3.7, 4.5); ctx.arc(EX[1] + 2, EY, 17, 3.7, 4.5); ctx.stroke();
    } else if (kieu === 'but_chi') {                                // bút chì giắt tai (cài ở mép sau đầu)
      ctx.save(); ctx.translate(-70, -34); ctx.rotate(-0.95);
      ctx.lineJoin = 'round'; ctx.lineWidth = 6; ctx.strokeStyle = DEN2;
      ctx.fillStyle = mau; ctx.beginPath(); ctx.rect(-5.5, -92, 11, 82); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#f08a9a'; ctx.beginPath(); ctx.rect(-5.5, -106, 11, 14); ctx.fill(); ctx.stroke();
      ctx.fillStyle = '#e8c9a0'; ctx.beginPath(); ctx.moveTo(-5.5, -10); ctx.lineTo(5.5, -10); ctx.lineTo(0, 6); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.restore();
    } else if (kieu === 'no') {                                     // nơ trên đầu
      nap(mau, 7);
      ctx.beginPath(); ctx.moveTo(-26, -94); ctx.lineTo(-70, -122); ctx.lineTo(-70, -66); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-26, -94); ctx.lineTo(18, -122); ctx.lineTo(18, -66); ctx.closePath(); ctx.fill(); ctx.stroke();
      ctx.beginPath(); ctx.arc(-26, -94, 11, 0, PI2); ctx.fill(); ctx.stroke();
    }
  }
}

export class NguoiQue {
  constructor(THREE, cfg, seed) {
    this.cfg = cfg; this.seed = seed;
    this.pk = cfg.phu_kien || [];
    this.kieu = cfg.kieu === 'que-trang' ? 'que-trang' : 'dau-to';
    this.RR = this.kieu === 'que-trang' ? R_QUE : R_DAU;
    { // áo: "ao": "#d94f4f" hoặc {"mau":"#..","chi_tiet":["co","logo","the_ten","tui","soc"],"ten":"NAM"}; không khai thì tự chọn theo thứ tự nhân vật
      let hid = 0; for (const ch of String(cfg.id || seed)) hid = (hid * 31 + ch.charCodeAt(0)) >>> 0;
      const a0 = cfg.ao, ob = (a0 && typeof a0 === 'object') ? a0 : {};
      this.ao = { mau: (typeof a0 === 'string' ? a0 : ob.mau) || DS_AO[hid % DS_AO.length], ct: ob.chi_tiet || (typeof a0 === 'string' ? ['logo'] : (hid % 2 ? ['the_ten'] : ['co', 'logo'])), ten: ob.ten || cfg.id || '' };
    }
    this.cv = document.createElement('canvas'); this.cv.width = CW * PX; this.cv.height = CH * PX;
    this.ctx = this.cv.getContext('2d');
    this.tex = new THREE.CanvasTexture(this.cv);
    this.tex.colorSpace = THREE.SRGBColorSpace; this.tex.anisotropy = 8;
    const geo = new THREE.PlaneGeometry(CW * K, CH * K);
    this.mat = new THREE.MeshBasicMaterial({ map: this.tex, transparent: true, alphaTest: 0.04, toneMapped: false, side: THREE.DoubleSide });
    this.mesh = new THREE.Mesh(geo, this.mat);
    this.mesh.castShadow = true;
    this.mesh.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: this.tex, alphaTest: 0.5 });
    this.bong = new THREE.Mesh(new THREE.CircleGeometry(0.5, 24), new THREE.MeshBasicMaterial({ color: 0x000000, transparent: true, opacity: 0.30, depthWrite: false, toneMapped: false }));
    this.bong.rotation.x = -Math.PI / 2;
    // bóng đổ của người lên sàn: chính hình người nằm dẹt, đen mờ, kéo về phía sau và lệch sang bên theo hướng đèn
    this.bongSan = new THREE.Group();
    { const m2 = new THREE.Mesh(new THREE.PlaneGeometry(CW * K, CH * K), new THREE.MeshBasicMaterial({ map: this.tex, color: 0x000000, transparent: true, opacity: 0.30, depthWrite: false, toneMapped: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, alphaTest: 0.04 }));
      m2.position.set(0, (SAN - CH / 2) * K, 0); this.bongSan.add(m2); this.bongSanMat = m2.material; }
    this.bongSan.rotation.order = 'YXZ'; this.bongSan.rotation.x = -Math.PI / 2 + 0.12; this.bongSan.scale.set(1, 0.62, 1);
    this.group = new THREE.Group(); this.group.add(this.mesh); this.group.add(this.bong); this.group.add(this.bongSan);
    this.hd = (cfg.hanh_dong && cfg.hanh_dong.length ? cfg.hanh_dong : [{ t: 0, kieu: 'dung' }]).slice().sort((a, b) => a.t - b.t);
    this.dd = (cfg.di_chuyen && cfg.di_chuyen.length ? cfg.di_chuyen : [{ t: 0, vi_tri: cfg.vi_tri || [0, 0, 0] }]).slice().sort((a, b) => a.t - b.t);
    this.dd[0].s = 0;
    for (let i = 1; i < this.dd.length; i++) {
      const a = this.dd[i - 1].vi_tri, b = this.dd[i].vi_tri;
      this.dd[i].s = this.dd[i - 1].s + Math.hypot(b[0] - a[0], b[2] - a[2]);
    }
  }
  viTri(t) {
    const d = this.dd;
    if (t <= d[0].t) return { p: d[0].vi_tri.slice(), s: 0, v: 0, dx: d.length > 1 ? Math.sign(d[1].vi_tri[0] - d[0].vi_tri[0]) : 0 };
    for (let i = 1; i < d.length; i++) {
      if (t <= d[i].t) {
        const u = (t - d[i - 1].t) / Math.max(1e-6, d[i].t - d[i - 1].t);
        const e = d[i].muot === false ? u : sm(u);
        const a = d[i - 1].vi_tri, b = d[i].vi_tri;
        const dist = Math.hypot(b[0] - a[0], b[2] - a[2]);
        return { p: [lerp(a[0], b[0], e), lerp(a[1], b[1], e), lerp(a[2], b[2], e)], s: d[i - 1].s + dist * e, v: dist / Math.max(1e-6, d[i].t - d[i - 1].t), dx: Math.sign(b[0] - a[0]) };
      }
    }
    const l = d[d.length - 1];
    return { p: l.vi_tri.slice(), s: l.s, v: 0, dx: 0 };
  }
  // hướng nhìn tại thời điểm t: có "huong" theo mốc hành động thì dùng, không thì cố định theo cfg.huong
  huongTai(t) {
    let h = this.cfg.huong < 0 ? -1 : 1;
    for (const a of this.hd) if (a.huong !== undefined && t >= a.t) h = a.huong < 0 ? -1 : 1;
    return h;
  }
  capNhat(t, camPos, tint, sunX = 1) {
    const cfg = this.cfg, vt = this.viTri(t);
    const dir = this.huongTai(t);
    const phase = (tt, h) => {
      const sl = h.toc_do || 1, sai = SAI[h.kieu];
      if (!sai) return 0;
      const v = this.viTri(tt);
      return (v.s / sai) * (h.theo_duong === false ? 0 : 1) + (v.v < 0.05 ? tt * (h.kieu === 'chay' ? 1.7 : 0.9) * sl : 0);
    };
    const { pose, cur } = tuThe(this.hd, t, phase);
    const bc = cur.bieu_cam || 'ngo';
    const vc = cur.vat_cam !== undefined ? cur.vat_cam : null;
    const bt = cur.bieu_tuong !== undefined ? cur.bieu_tuong : null;
    const RR = this.RR, moi = this.kieu !== 'que-trang';
    const dxNam = moi ? 70 * clamp(Math.abs(pose.rot) / 90, 0, 1) : 0;   // nằm thì dời hông sang phải trong canvas (đầu to, canvas khỏi cắt), rồi bù lại ở vị trí tấm
    pose.dx += dxNam;
    const j0 = khungXuong(pose, RR);
    const dyAuto = SAN - diemThap(j0, RR);
    pose.dy += dyAuto; pose.dy -= pose.up || 0;
    const j = khungXuong(pose, RR);
    const ctx = this.ctx;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, CW * PX, CH * PX);
    ctx.setTransform(PX, 0, 0, PX, 0, 0);
    ctx.save();
    if (dir < 0) { ctx.translate(CW, 0); ctx.scale(-1, 1); }
    if (moi) {
      const rotT = pose.lean + pose.rot;
      ctx.save(); ctx.translate(j.head[0], j.head[1]); ctx.rotate(rad(j.angHead)); ctx.scale(1.12, 1.12); phuKienMoi(ctx, this.pk, true); ctx.restore();
      duongCong(ctx, j.armR, 12); tayDen(ctx, j.armR[2]);
      duongCong(ctx, j.legR, 13); banChan(ctx, j.legR[2], pose.rot);
      duongCong(ctx, j.legL, 13); banChan(ctx, j.legL[2], pose.rot);
      { const cvO = this.pk.find(o => (typeof o === 'string' ? o : o.kieu) === 'ca_vat');
        ctx.save(); ctx.translate(j.hip[0], j.hip[1]); ctx.rotate(rad(rotT));
        ao(ctx, RR.torso, this.ao.mau, this.ao.ct, this.ao.ten, cvO ? ((typeof cvO === 'object' && cvO.mau) || MAU_PK2.ca_vat) : null, dir < 0);
        ctx.restore(); }
      ctx.save();
      ctx.translate(j.head[0], j.head[1]); ctx.rotate(rad(j.angHead));
      ctx.beginPath(); ctx.arc(0, 0, RR.head, 0, PI2); ctx.fillStyle = DA; ctx.fill();
      ctx.save(); ctx.clip(); ctx.fillStyle = 'rgba(80,80,130,.15)'; ctx.beginPath(); ctx.arc(0, 0, RR.head + 2, 0, PI2); ctx.arc(-15, -13, RR.head + 2, 0, PI2, true); ctx.fill('evenodd'); ctx.restore();
      ctx.beginPath(); ctx.arc(0, 0, RR.head, 0, PI2); ctx.lineWidth = 11; ctx.strokeStyle = DEN2; ctx.stroke();   // 1.3.1: dựng lại đường đầu, trước đây viền vẽ theo đường bóng mặt nên ra 2 vòng
      ctx.save(); ctx.scale(1.12, 1.12); matMoi(ctx, bc, t, this.seed, pose.mom || 0); phuKienMoi(ctx, this.pk, false); ctx.restore();
      ctx.restore();
      duongCong(ctx, j.armL, 12);
      if (vc) { const hx2 = j.armL[2]; ctx.save(); ctx.translate(hx2[0], hx2[1]); ctx.scale(1.3, 1.3); ctx.translate(-hx2[0], -hx2[1]); vat(ctx, vc, j.armL[2], j.armR[2], t); ctx.restore(); }
      tayDen(ctx, j.armL[2]);
    } else {
    const W = 20;
    // phía sau: tóc dài, chân/tay xa
    ctx.save(); ctx.translate(j.head[0], j.head[1]); ctx.rotate(rad(j.angHead)); phuKien(ctx, this.pk, true); ctx.restore();
    chuoi(ctx, j.legR, W); chuoi(ctx, j.armR, W - 3); ban_tay(ctx, j.armR[2], 12);
    chuoi(ctx, [j.hip.slice(), j.neck], W + 1);
    const cv = this.pk.find(o => (typeof o === 'string' ? o : o.kieu) === 'ca_vat');
    if (cv) caVat(ctx, j.neck, pose.lean + pose.rot, (typeof cv === 'object' && cv.mau) || MAU_PK.ca_vat);
    // đầu
    ctx.save();
    ctx.translate(j.head[0], j.head[1]); ctx.rotate(rad(j.angHead));
    ctx.beginPath(); ctx.arc(0, 0, R.head, 0, PI2); ctx.fillStyle = TRANG; ctx.fill();
    ctx.lineWidth = 9; ctx.strokeStyle = DEN; ctx.stroke();
    matNguoi(ctx, bc, t, this.seed, pose.mom || 0);
    phuKien(ctx, this.pk, false);
    ctx.restore();
    chuoi(ctx, j.legL, W); chuoi(ctx, j.armL, W - 3);
    if (vc) vat(ctx, vc, j.armL[2], j.armR[2], t);
    ban_tay(ctx, j.armL[2], 12);
    }
    ctx.restore();
    ctx.setTransform(PX, 0, 0, PX, 0, 0);
    { const hx = dir < 0 ? CW - j.head[0] : j.head[0]; bieuTuong(ctx, bt, t, clamp(hx + (moi ? 100 : 56) * dir, 60, CW - 60), clamp(j.head[1] - (moi ? RR.head + 44 : 92), 50, CH - 60)); }
    this.tex.needsUpdate = true;
    const g = this.group;
    this.mesh.position.set(-dir * dxNam * K, (SAN - CH / 2) * K, 0);
    g.position.set(vt.p[0], vt.p[1], vt.p[2]);
    g.rotation.y = Math.atan2(camPos.x - vt.p[0], camPos.z - vt.p[2]);
    this.mat.color.setRGB(tint[0], tint[1], tint[2]);
    this.bong.position.set(0, 0.012, 0);
    const lying = Math.abs(pose.rot) > 45;
    this.bong.scale.set(lying ? 1.9 : 0.8, lying ? 0.5 : 0.28, 1);
    this.bong.material.opacity = (lying ? 0.18 : 0.30) * (1 - Math.min(0.6, (pose.up || 0) / 60));
    // bóng đổ hình người lên sàn (chỉ kiểu mới): kéo ra sau, lệch sang bên ngược phía đèn; nhân vật nằm thì thấp hơn
    this.bongSan.visible = moi && !lying;
    if (moi) {
      this.bongSan.position.y = 0.025;
      this.bongSan.rotation.y = (sunX >= 0 ? 1 : -1) * 0.95 - g.rotation.y;
      this.bongSanMat.opacity = 0.30 * (1 - Math.min(0.7, (pose.up || 0) / 50));
    }
    // để camera tự khung: thông tin hộp bao nhân vật
    this.cao = lying ? 0.7 : (1.85 + Math.max(0, ((j.armL[2][1] < j.head[1] - 40) || (j.armR[2][1] < j.head[1] - 40)) ? 0.45 : 0));
    this.nang = (pose.up || 0) * K;
    this.ext = lying ? (moi ? (dir > 0 ? [-1.4, 1.15] : [-1.15, 1.4]) : (dir > 0 ? [-0.85, 0.95] : [-0.95, 0.85])) : (vc === 'xe' ? (dir > 0 ? [-0.35, 1.2] : [-1.2, 0.35]) : [-0.35, 0.35]);   // bề ngang chiếm chỗ (m) quanh vị trí, để camera khung đủ
  }
}
