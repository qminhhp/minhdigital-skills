// Phong cách = một bộ vật liệu + ánh sáng + hậu kỳ, đổi bằng MỘT trường "phong_cach" trong JSON.
// Style = materials + lights + post-processing, switched by ONE field "phong_cach" in the JSON.
// Dùng chung một đường hậu kỳ (vẽ màu -> vẽ pháp tuyến + độ sâu -> ghép bằng shader). Mọi thứ tất định: nhiễu lấy từ ảnh nhiễu sinh sẵn, "sôi nét" theo bước thời gian.
export const DS_PHONG_CACH = ['low_poly', 'toon', 'dat_set', 'giay_cat', 'tay_ve'];
export const PHONG_CACH = {
  low_poly: { poly: true, mode: 0, hemi: 1.0, sun: 1.0, fill: 1.0, fps: 0 },
  toon:     { poly: false, mode: 1, hemi: 0.82, sun: 1.35, fill: 0.7, fps: 0 },
  dat_set:  { poly: false, mode: 2, hemi: 1.2, sun: 0.85, fill: 1.0, fps: 12 },
  giay_cat: { poly: false, mode: 3, hemi: 1.0, sun: 1.0, fill: 1.0, fps: 12 },
  tay_ve:   { poly: false, mode: 4, hemi: 1.12, sun: 0.9, fill: 0.9, fps: 12 },
};
export const ALIAS_PHONG_CACH = { lowpoly: 'low_poly', 'low-poly': 'low_poly', hoat_hinh: 'toon', cartoon: 'toon', clay: 'dat_set', datset: 'dat_set', paper: 'giay_cat', papercut: 'giay_cat', paper_cut: 'giay_cat', giaycat: 'giay_cat', hand_drawn: 'tay_ve', tayve: 'tay_ve', sketch: 'tay_ve' };
export const chuanTen = t => { t = String(t || 'low_poly').toLowerCase().replace(/\s+/g, '_'); return PHONG_CACH[t] ? t : (ALIAS_PHONG_CACH[t] || null); };

const sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };

// ---------------------------------------------------------------- ảnh nhiễu sinh sẵn (tất định)
export function taoNhieu(THREE, n = 256) {
  const data = new Uint8Array(n * n * 4);
  let s = 123456789;
  const rnd = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s / 4294967296; };
  // nhiễu giá trị mịn nhiều tầng cho kênh R, G; nhiễu trắng cho B, A
  const base = []; for (let k = 0; k < 3; k++) { const m = 16 << k; const a = new Float32Array(m * m); for (let i = 0; i < a.length; i++) a[i] = rnd(); base.push([m, a]); }
  const samp = (m, a, u, v) => { const x = u * m, y = v * m, x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0; const g = (i, j) => a[((j % m + m) % m) * m + ((i % m + m) % m)]; const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy); return (g(x0, y0) * (1 - sx) + g(x0 + 1, y0) * sx) * (1 - sy) + (g(x0, y0 + 1) * (1 - sx) + g(x0 + 1, y0 + 1) * sx) * sy; };
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const u = i / n, v = j / n; let r = 0, gg = 0, w = 0.5;
    for (let k = 0; k < 3; k++) { r += w * samp(base[k][0], base[k][1], u, v); gg += w * samp(base[k][0], base[k][1], (u + 0.37) % 1, (v + 0.61) % 1); w *= 0.5; }
    const o = (j * n + i) * 4; data[o] = Math.min(255, r / 0.875 * 255); data[o + 1] = Math.min(255, gg / 0.875 * 255); data[o + 2] = rnd() * 255; data[o + 3] = rnd() * 255;
  }
  const t = new THREE.DataTexture(data, n, n, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}

// ---------------------------------------------------------------- đổi vật liệu theo phong cách
export function apDungVatLieu(THREE, goc, ten, nhieu, bac) {
  const pc = PHONG_CACH[ten];
  const grad = (n) => { const d = new Uint8Array(n); for (let i = 0; i < n; i++) d[i] = Math.round(255 * (0.5 + 0.5 * i / (n - 1))); const t = new THREE.DataTexture(d, n, 1, THREE.RedFormat); t.minFilter = t.magFilter = THREE.NearestFilter; t.needsUpdate = true; return t; };
  const g4 = grad(4), g3 = grad(3);
  const cache = new Map();
  const nhamBump = nhieu;
  goc.traverse(o => {
    if (!o.isMesh || !o.material || Array.isArray(o.material)) return;
    const m0 = o.material; if (o.userData.pc === ten) return;
    if (!m0.isMeshStandardMaterial) return;                              // vật liệu phát sáng thuần (MeshBasic) giữ nguyên
    if (!o.userData.m0) o.userData.m0 = m0;
    const key = m0.uuid + ten;
    let nm = cache.get(key);
    if (!nm) {
      const c = m0.color.clone(), em = m0.emissive.clone();
      const phat = m0.emissiveIntensity > 0 && (em.r + em.g + em.b) > 0.01;
      if (ten === 'toon' || ten === 'tay_ve') {
        nm = new THREE.MeshToonMaterial({ color: c, map: m0.map || null, gradientMap: ten === 'toon' ? g4 : g3, emissive: em, emissiveIntensity: m0.emissiveIntensity, side: m0.side, transparent: m0.transparent, opacity: m0.opacity });
        if (ten === 'tay_ve') { nm.color.lerp(new THREE.Color(0xfff0dc), 0.14); }
      } else if (ten === 'dat_set') {
        nm = new THREE.MeshStandardMaterial({ color: c, map: m0.map || null, roughness: 1, metalness: 0, emissive: em, emissiveIntensity: m0.emissiveIntensity * 0.8, side: m0.side, bumpMap: nhamBump, bumpScale: 1.6 });
        const hsl = {}; nm.color.getHSL(hsl); nm.color.setHSL(hsl.h, hsl.s * 0.82, Math.min(0.9, hsl.l * 1.04));
        if (nm.bumpMap) { nm.bumpMap = nhamBump; }
      } else if (ten === 'giay_cat') {
        const dung = phat ? c.clone().add(em.clone().multiplyScalar(Math.min(1.6, m0.emissiveIntensity * 1.3))) : c;
        nm = new THREE.MeshBasicMaterial({ color: dung, map: m0.map || null, side: m0.side, transparent: m0.transparent, opacity: m0.opacity });

      } else { nm = m0; }
      cache.set(key, nm);
    }
    o.material = nm; o.userData.pc = ten;
    if (ten === 'giay_cat') { o.castShadow = false; o.receiveShadow = false; }
  });
}

// ---------------------------------------------------------------- hậu kỳ
const VS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;
const FS = `
precision highp float;
uniform sampler2D tColor; uniform sampler2D tNormal; uniform sampler2D tNoise; uniform highp sampler2D tDepth;
uniform vec3 uLight; uniform vec2 uRes; uniform float uMode; uniform float uStep; uniform float uNear; uniform float uFar; uniform float uLine; uniform float uVig; uniform vec3 uInk; uniform float uDofK; uniform float uFocus; uniform float uFoc;
varying vec2 vUv;
float lin(float d){ float z = d * 2.0 - 1.0; return (2.0 * uNear * uFar) / (uFar + uNear - z * (uFar - uNear)); }
float lumi(vec3 c){ return dot(c, vec3(0.2126, 0.7152, 0.0722)); }
vec4 nz(vec2 uv){ return texture2D(tNoise, uv); }
float edgeAt(vec2 uv, float w, float sens){
  vec2 px = w / uRes;
  float zc = lin(texture2D(tDepth, uv).r);
  vec3 nc = texture2D(tNormal, uv).xyz * 2.0 - 1.0;
  float e = 0.0;
  vec2 o[4]; o[0] = vec2(px.x, 0.0); o[1] = vec2(-px.x, 0.0); o[2] = vec2(0.0, px.y); o[3] = vec2(0.0, -px.y);
  for (int i = 0; i < 4; i++) {
    float zs = lin(texture2D(tDepth, uv + o[i]).r);
    e += smoothstep(0.035, 0.14, abs(zs - zc) / max(zc, 0.2)) * sens;
    vec3 ns = texture2D(tNormal, uv + o[i]).xyz * 2.0 - 1.0;
    e += smoothstep(0.35, 0.8, 1.0 - dot(nc, ns)) * sens;
  }
  return clamp(e * 0.5, 0.0, 1.0);
}
float objD(vec2 u){ return texture2D(tNormal, u).a * 24.0; }          // khoảng cách từ camera tới GỐC vật (chỉ ở bước giấy cắt)
vec3 satur(vec3 c, float s){ return mix(vec3(lumi(c)), c, s); }
vec3 posterG(vec3 c, float n){ vec3 g = pow(max(c, 0.0), vec3(1.0 / 2.2)); g = floor(g * n + 0.5) / n; return pow(g, vec3(2.2)); }
void main(){
  vec2 uv = vUv; vec2 px = 1.0 / uRes;
  float SC = uRes.x > uRes.y ? uRes.y / 1080.0 : uRes.y / 1920.0;     // 1 khi khung 1080 px cạnh ngắn
  vec4 col = texture2D(tColor, uv);
  vec3 c = col.rgb;
  float dofE = 1.0;                                      // độ nét của nét viền (1 = nét, 0 = nhoè hẳn)
  if (uDofK > 0.0) {                                     // độ sâu trường ảnh: vòng nhoè theo khoảng cách tới điểm nét (quang học: f^2 |d - zf| / (N zf (d - f)))
    float dd = lin(texture2D(tDepth, uv).r);
    float coc = min(uDofK * abs(dd - uFocus) / (uFocus * max(dd - uFoc, 0.05)), 18.0 * SC);
    dofE = 1.0 - smoothstep(0.6, 5.0, coc);
    if (coc > 0.6) {
      vec3 acc = col.rgb; float wsum = 1.0;
      for (int i = 0; i < 20; i++) {
        float fi = float(i) + 0.5; float rr = sqrt(fi / 20.0) * coc; float aa = fi * 2.39996;
        vec2 o = vec2(cos(aa), sin(aa)) * rr * px;
        float ds = lin(texture2D(tDepth, uv + o).r);
        float wgt = (ds > dd - 0.15 || abs(ds - uFocus) > abs(dd - uFocus)) ? 1.0 : 0.15;   // không để vật nét rỉ màu sang nền nhoè
        acc += texture2D(tColor, uv + o).rgb * wgt; wsum += wgt;
      }
      c = acc / wsum;
    }
  }
  float mode = uMode;
  if (mode < 0.5) {                                      // low-poly: mặt phẳng sắc, màu đậm, tương phản mặt-mặt
    c = satur(c, 1.22); c = pow(max(c, 0.0), vec3(1.07)) * 1.04;
  } else if (mode > 0.5 && mode < 1.5) {                // toon: tô phẳng 3 dải sáng, màu bão hoà, viền ĐEN dày
    float L = lumi(c); vec3 hue = clamp(c / max(L, 0.002), 0.0, 3.5);
    float Ls = sqrt(L); float Lq = (floor(Ls * 3.0) + 0.5) / 3.0; Lq = clamp(Lq * 1.06, 0.0, 1.0);
    c = hue * (Lq * Lq); c = satur(c, 1.3);
    float e = edgeAt(uv, uLine * 1.5, 1.25) * dofE;
    c = mix(c, uInk, e * 0.99);
  } else if (mode > 1.5 && mode < 2.5) {                // đất sét: mập, mềm, hơi nhoè, mép rung, vân tay, tán xạ ấm
    vec2 wv = (nz(uv * 4.0 + uStep * 0.37).rg - 0.5) * 9.0 * px * SC;          // mép lồi lõm, đổi mỗi bước 12 khung/giây
    vec2 b1 = 1.6 * px * SC;
    c = (texture2D(tColor, uv + wv).rgb * 2.0 + texture2D(tColor, uv + wv + vec2(b1.x, 0.0)).rgb + texture2D(tColor, uv + wv - vec2(b1.x, 0.0)).rgb + texture2D(tColor, uv + wv + vec2(0.0, b1.y)).rgb + texture2D(tColor, uv + wv - vec2(0.0, b1.y)).rgb) / 6.0;
    float zc = lin(texture2D(tDepth, uv + wv).r); float ao = 0.0;
    for (int i = 0; i < 12; i++) {
      float a = float(i) * 0.5236 * 2.0 + 0.4; float r = (7.0 + 6.0 * mod(float(i), 3.0)) * SC;
      vec2 o = vec2(cos(a), sin(a)) * r * px; float zs = lin(texture2D(tDepth, uv + wv + o).r);
      float dz = zc - zs; ao += smoothstep(0.02, 0.25, dz) * (1.0 - smoothstep(0.25, 0.9, dz));
    }
    ao = clamp(ao / 12.0 * 2.4, 0.0, 1.0);
    float L = lumi(c);
    c = satur(c, 0.78); c = pow(max(c, 0.0), vec3(0.9));
    c += vec3(0.07, 0.035, 0.012) * (1.0 - clamp(L * 1.4, 0.0, 1.0));            // bóng ấm (tán xạ dưới bề mặt)
    c *= (1.0 - 0.55 * ao) * vec3(1.0, 0.96, 0.92);
    vec3 nrm = texture2D(tNormal, uv + wv).xyz * 2.0 - 1.0; float live = step(0.02, length(nrm));
    float rim = pow(1.0 - clamp(nrm.z, 0.0, 1.0), 2.0) * live; c += vec3(1.0, 0.82, 0.62) * rim * 0.20;
    float e = edgeAt(uv + wv, uLine * 1.1, 0.8) * dofE; c = mix(c, c * vec3(0.52, 0.40, 0.34), e * 0.7);
    float bl = nz(uv * 6.0 + 0.2).r; float bl2 = nz(uv * 21.0 + 0.6).g;
    float ang = 0.7 + 3.0 * nz(uv * 2.0).r; float ridge = sin((uv.x * cos(ang) * uRes.x + uv.y * sin(ang) * uRes.y) / (3.2 * SC) + 7.0 * bl);
    c *= 0.88 + 0.24 * bl + 0.03 * (bl2 - 0.5) + 0.018 * ridge;                  // đốm lồi lõm + vân tay
  } else if (mode > 2.5 && mode < 3.5) {                // giấy cắt: tầng 2.5D, mép răng cưa, bóng đổ lệch RÕ, mép giấy trắng, vân giấy
    float S2 = SC;
    vec2 jw = (nz(uv * 70.0 + 0.13).rg - 0.5) * 3.4 * px * S2;                    // mép cắt kéo thợ, lởm chởm
    float dC = objD(uv + jw);
    vec2 Ld = normalize(vec2(-0.55, 0.83));
    float sh = 0.0;
    for (int k = 1; k <= 8; k++) {
      float fk = float(k);
      float dS = objD(uv + jw + Ld * fk * 12.0 * S2 * px);
      sh = max(sh, smoothstep(0.10, 0.5, dC - dS) * (1.0 - (fk - 1.0) * 0.06));
    }
    float hi = max(smoothstep(0.10, 0.5, objD(uv + jw - Ld * 2.0 * S2 * px) - dC), 0.8 * smoothstep(0.10, 0.5, objD(uv + jw - Ld * 4.2 * S2 * px) - dC));
    c = posterG(c, 6.0); float chrom = max(c.r, max(c.g, c.b)) - min(c.r, min(c.g, c.b)); c = satur(c, 1.0 + 0.45 * smoothstep(0.08, 0.35, chrom));
    float ct = 0.0;
    for (int q = 0; q < 4; q++) { vec2 o = vec2(q == 0 ? 1.0 : (q == 1 ? -1.0 : 0.0), q == 2 ? 1.0 : (q == 3 ? -1.0 : 0.0)) * 1.6 * S2 * px; ct = max(ct, smoothstep(0.12, 0.5, abs(dC - objD(uv + jw + o)))); }
    c = mix(c, c * vec3(0.30, 0.24, 0.23), sh * 0.95);
    c *= 1.0 - 0.38 * ct;                                                        // đường cắt mảnh quanh mỗi tờ
    c = mix(c, vec3(1.0, 0.95, 0.85), hi * 0.9);                                  // mép dày của tờ giấy
    c = mix(c, vec3(0.93, 0.86, 0.78), clamp((dC - 5.5) / 14.0, 0.0, 0.18));      // tầng xa nhạt hơn
    vec4 n1 = nz(uv * 9.0); vec4 n2 = nz(uv * vec2(2.0, 38.0) + 0.3); vec4 n3 = nz(uv * 130.0);
    c *= 0.88 + 0.16 * n1.r + 0.06 * (n2.g - 0.5) + 0.07 * (n3.b - 0.5);          // sợi giấy
    c = c * 0.95 + 0.03;
  } else if (mode > 3.5) {                               // tay vẽ: giấy kem, bảng màu hạn chế, nét chì run đứt quãng, gạch bóng (hatching) thay cho gradient
    vec2 off = (nz(uv * 5.0 + 0.21 + uStep * 0.131).rg - 0.5) * 8.0 * px * SC;
    vec3 fill = pow(max(texture2D(tColor, uv + off).rgb, 0.0), vec3(0.8));    // nâng sáng: giấy trắng lộ ra
    fill = satur(fill, 1.45); fill = mix(fill, posterG(fill, 5.0), 0.5);          // vài tông màu, giữ sắc: như vài cục màu nước
    float blot = nz(uv * 3.0 + 0.5).r; float blot2 = nz(uv * 11.0 + 0.7).g;
    fill *= 0.80 + 0.32 * blot + 0.10 * (blot2 - 0.5);                          // màu loang
    fill = mix(fill, vec3(1.0, 0.97, 0.9), smoothstep(0.55, 0.95, lumi(fill)) * 0.7);   // chỗ sáng để lộ giấy
    c = fill;
    vec2 wob = (nz(uv * 7.0 + uStep * 0.173).rg - 0.5) * 8.0 * px * SC;
    float e1 = edgeAt(uv + wob, uLine * 3.2, 1.5);
    vec2 wob2 = (nz(uv * 9.0 + 0.31 + uStep * 0.291).gr - 0.5) * 7.0 * px * SC;
    float e2 = edgeAt(uv + wob2 + vec2(3.0, -2.5) * px * SC, uLine * 2.4, 1.5);
    float press = 0.8 + 0.5 * nz(uv * 16.0 + uStep * 0.1).b;
    float gap = step(0.14, nz(uv * 26.0 + uStep * 0.07).b);                        // nét chì đứt quãng
    float ink = clamp(max(e1, e2 * 0.9) * press * 1.25, 0.0, 1.0) * mix(0.8, 1.0, gap);
    vec3 nrm = texture2D(tNormal, uv).xyz * 2.0 - 1.0;
    float shade = dot(normalize(nrm), normalize(uLight)) * 0.5 + 0.5;
    float live = step(0.02, length(nrm));
    vec2 pp = uv * uRes / SC;
    float h1 = step(0.60, fract((pp.x + pp.y) / 9.0 + (nz(uv * 4.0).r - 0.5) * 2.4));
    float h2 = step(0.60, fract((pp.x - pp.y) / 9.0 + 0.3 + (nz(uv * 5.0 + 0.4).r - 0.5) * 1.6));
    float dk = max(smoothstep(0.66, 0.40, shade) * live, smoothstep(0.55, 0.28, lumi(c)));
    float dk2 = max(smoothstep(0.40, 0.18, shade) * live, smoothstep(0.34, 0.14, lumi(c)));
    float hatch = clamp(dk * h1 * 0.95 + dk2 * h2 * 0.85, 0.0, 1.0);
    c = mix(c, uInk, hatch * 0.72);
    vec4 pap = nz(uv * 13.0); vec4 pap2 = nz(uv * vec2(3.0, 40.0)); vec4 pap3 = nz(uv * 110.0);
    c = mix(c, c * vec3(1.0, 0.95, 0.86), 0.45);
    c *= 0.90 + 0.12 * pap.b + 0.05 * (pap2.g - 0.5) + 0.07 * (pap3.b - 0.5);     // vân giấy vẽ
    c = mix(c, uInk, ink * 0.9);
  }
  // tối góc nhẹ + hạt phim rất nhỏ (tất định theo bước)
  vec2 q = uv - 0.5; float v = 1.0 - uVig * smoothstep(0.35, 0.95, length(q * vec2(1.0, 0.85)));
  c *= v;
  gl_FragColor = vec4(max(c, 0.0), 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

export class HauKy {
  constructor(THREE, renderer, W, H, nhieu) {
    this.THREE = THREE; this.r = renderer; this.W = W; this.H = H;
    const T = THREE;
    this.rtC = new T.WebGLRenderTarget(W, H, { type: T.HalfFloatType, samples: 4, depthBuffer: true, minFilter: T.LinearFilter, magFilter: T.LinearFilter });
    this.dep = new T.DepthTexture(W, H); this.dep.type = T.UnsignedIntType;
    this.rtN = new T.WebGLRenderTarget(W, H, { type: T.UnsignedByteType, depthBuffer: true, depthTexture: this.dep, minFilter: T.NearestFilter, magFilter: T.NearestFilter });
    this.nmat = new T.MeshNormalMaterial();
    this.nmatFlat = new T.MeshNormalMaterial({ flatShading: true });
    // giấy cắt: pháp tuyến ở RGB, khoảng cách camera -> GỐC vật ở kênh A (mỗi vật là một tờ giấy, các khớp là các tờ ghim chồng lên nhau)
    this.nmatPaper = new T.ShaderMaterial({ vertexShader: 'varying vec3 vN; varying float vD; void main(){ vN = normalize(normalMatrix * normal); vD = distance(cameraPosition, modelMatrix[3].xyz); gl_Position = projectionMatrix * viewMatrix * modelMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec3 vN; varying float vD; void main(){ gl_FragColor = vec4(normalize(vN) * 0.5 + 0.5, clamp(vD / 24.0, 0.0, 1.0)); }' });
    this.mat = new T.ShaderMaterial({ vertexShader: VS, fragmentShader: FS, depthTest: false, depthWrite: false, uniforms: {
      tColor: { value: this.rtC.texture }, tNormal: { value: this.rtN.texture }, tDepth: { value: this.dep }, tNoise: { value: nhieu }, uRes: { value: new T.Vector2(W, H) },
      uLight: { value: new T.Vector3(0.3, 0.8, 0.5) }, uMode: { value: 0 }, uStep: { value: 0 }, uNear: { value: 0.1 }, uFar: { value: 90 }, uLine: { value: 1.6 }, uVig: { value: 0.22 }, uDofK: { value: 0 }, uFocus: { value: 1 }, uFoc: { value: 0.03 }, uInk: { value: new T.Color(0x1d1424) } } });
    const geo = new T.BufferGeometry(); geo.setAttribute('position', new T.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); geo.setAttribute('uv', new T.BufferAttribute(new Float32Array([0, 0, 2, 0, 0, 2]), 2));
    this.quad = new T.Mesh(geo, this.mat); this.quad.frustumCulled = false;
    this.qs = new T.Scene(); this.qs.add(this.quad); this.qc = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  }
  ve(scene, camera, ten, step, luc, dof) {
    const pc = PHONG_CACH[ten], r = this.r;
    const u = this.mat.uniforms;
    if (luc) u.uLight.value.copy(luc).transformDirection(camera.matrixWorldInverse);
    u.uMode.value = pc.mode; u.uStep.value = step; u.uNear.value = camera.near; u.uFar.value = camera.far;
    u.uLine.value = (ten === 'tay_ve' ? 2.3 : ten === 'toon' ? 2.4 : 1.9) * (this.W > this.H ? this.H / 1080 : this.H / 1920);
    u.uVig.value = ten === 'giay_cat' ? 0.12 : 0.22;
    u.uInk.value.set(ten === 'tay_ve' ? 0x2b2230 : ten === 'toon' ? 0x07050a : 0x1d1424);
    u.uDofK.value = dof ? dof.k : 0; if (dof) { u.uFocus.value = dof.focus; u.uFoc.value = dof.f; }
    const needN = pc.mode >= 1 || !!dof;
    r.setRenderTarget(this.rtC); r.clear(); r.render(scene, camera);
    if (needN) {
      const old = scene.overrideMaterial, bg = scene.background, fog = scene.fog;
      scene.overrideMaterial = ten === 'giay_cat' ? this.nmatPaper : (pc.poly ? this.nmatFlat : this.nmat); scene.background = null; scene.fog = null;
      const vis = [];
      scene.traverse(o => { if (o.isMesh && o.material && o.material.isMeshBasicMaterial && o.material.toneMapped === false) { vis.push([o, o.visible]); o.visible = (ten !== 'giay_cat' || o.userData.xa) ? false : o.visible; } });
      r.setRenderTarget(this.rtN); r.setClearColor(0x808080, 1); r.clear(); r.render(scene, camera);
      for (const [o, v] of vis) o.visible = v;
      scene.overrideMaterial = old; scene.background = bg; scene.fog = fog;
    }
    r.setRenderTarget(null); r.render(this.qs, this.qc);
  }
}
