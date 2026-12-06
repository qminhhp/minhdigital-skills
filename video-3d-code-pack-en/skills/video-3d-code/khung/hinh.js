// Dụng cụ dựng hình dùng chung: hộp bo góc, cầu, trụ, vật liệu. Mọi thứ dựng bằng MeshStandardMaterial; lớp phong cách (phong-cach.js) đổi sang vật liệu của phong cách sau.
// Shared geometry helpers. Everything is built with MeshStandardMaterial; the style layer (phong-cach.js) swaps materials afterwards.

// Hộp bo góc: m = số mảnh trên mỗi góc (1 = vát cạnh kiểu low-poly, 3-4 = tròn mượt).
export function hopTron(THREE, w, h, d, r, m) {
  r = Math.min(r, w / 2 - 1e-4, h / 2 - 1e-4, d / 2 - 1e-4);
  if (r <= 0.0005 || m < 1) return new THREE.BoxGeometry(w, h, d);
  const S = 2 * m + 1;
  const g = new THREE.BoxGeometry(w, h, d, S, S, S);
  const tab = a => { const t = []; for (let k = 0; k <= m; k++) t.push(-a + r * k / m); for (let k = 0; k <= m; k++) t.push(a - r + r * k / m); return t; };
  const tx = tab(w / 2), ty = tab(h / 2), tz = tab(d / 2);
  const P = g.attributes.position, N = g.attributes.normal;
  const iw = w / 2 - r, ih = h / 2 - r, id = d / 2 - r;
  const cl = (v, a) => Math.max(-a, Math.min(a, v));
  for (let i = 0; i < P.count; i++) {
    const x = tx[Math.round((P.getX(i) / w + 0.5) * S)], y = ty[Math.round((P.getY(i) / h + 0.5) * S)], z = tz[Math.round((P.getZ(i) / d + 0.5) * S)];
    const ix = cl(x, iw), iy = cl(y, ih), iz = cl(z, id);
    let dx = x - ix, dy = y - iy, dz = z - iz;
    const L = Math.hypot(dx, dy, dz) || 1;
    dx /= L; dy /= L; dz /= L;
    P.setXYZ(i, ix + dx * r, iy + dy * r, iz + dz * r);
    N.setXYZ(i, dx, dy, dz);
  }
  return g;
}

export function taoDungCu(THREE, sty) {
  // sty: {poly:boolean} poly = true -> ít mảnh, tô phẳng; false -> mịn
  const poly = !!(sty && sty.poly);
  const mat = (c, o = {}) => new THREE.MeshStandardMaterial(Object.assign({ color: c, roughness: 0.8, metalness: 0, flatShading: poly }, o));
  const dat = (m, parent, pos, rot, shadow = true) => { if (pos) m.position.set(pos[0], pos[1], pos[2]); if (rot) m.rotation.set(rot[0], rot[1], rot[2]); m.castShadow = shadow; m.receiveShadow = true; if (parent) parent.add(m); return m; };
  return {
    poly, mat,
    // hộp: kích thước w,h,d, bán kính bo r
    hop(w, h, d, c, r = 0.03, parent = null, pos = null, o = {}) { return dat(new THREE.Mesh(hopTron(THREE, w, h, d, r, poly ? 1 : 4), o.mat || mat(c, o.m)), parent, pos, o.rot, o.bong !== false); },
    cau(rx, c, parent = null, pos = null, o = {}) {
      const g = poly ? new THREE.IcosahedronGeometry(1, o.chi === undefined ? 1 : o.chi) : new THREE.SphereGeometry(1, 28, 18);
      const m = new THREE.Mesh(g, o.mat || mat(c, o.m)); const s = o.sc || [1, 1, 1]; m.scale.set(rx * s[0], rx * s[1], rx * s[2]);
      return dat(m, parent, pos, o.rot, o.bong !== false);
    },
    tru(r, h, c, parent = null, pos = null, o = {}) {
      const m = new THREE.Mesh(new THREE.CylinderGeometry(o.r2 === undefined ? r : o.r2, r, h, poly ? (o.seg || 8) : (o.seg || 28)), o.mat || mat(c, o.m));
      return dat(m, parent, pos, o.rot, o.bong !== false);
    },
    non(r, h, c, parent = null, pos = null, o = {}) {
      const m = new THREE.Mesh(new THREE.ConeGeometry(r, h, poly ? (o.seg || 7) : (o.seg || 28)), o.mat || mat(c, o.m));
      return dat(m, parent, pos, o.rot, o.bong !== false);
    },
    // cung tròn (miệng cười): vòng xuyến một phần
    cung(R, tube, arc, c, parent = null, pos = null, o = {}) {
      const m = new THREE.Mesh(new THREE.TorusGeometry(R, tube, 8, poly ? 8 : 20, arc), o.mat || mat(c, o.m));
      return dat(m, parent, pos, o.rot, false);
    },
    sang(c, k = 1) { return mat(0x000000, { emissive: c, emissiveIntensity: k, flatShading: false }); },
  };
}
