// FREE MODE frame engine (video-styles). Reads the scenario normalised by render.py (/kb.json), imports the user's scene file
// (canh.js, served from the project folder under /canh/), and for every frame calls  export function ve(t, api)  of that file.
// Then it draws the machine subtitles on the top layer (same code as may-3d.js) and the cut dip.
// DETERMINISTIC: no clock, no requestAnimationFrame. Every frame is a function of t only. Inside import/khoiTao/ve, Math.random is a seeded
// generator and Date.now/performance.now return the frame time, so even a slip gives the same picture for the same t.
// Che do tu do: doc kich ban, nap canh.js cua nguoi dung, moi khung goi ve(t, api), roi ve phu de len lop tren cung.
import * as THREE from './three.module.js';

const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const sm = x => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const lerp = (a, b, t) => a + (b - a) * t;
const rad = d => d * Math.PI / 180;

const url = new URL(location.href);
const kbUrl = url.searchParams.get('kb') || '/kb.json';
const canhUrl = url.searchParams.get('canh') || '/canh/canh.js';
const FONT = "BeVietnamPro, 'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif";
const FONT_HAND = "PatrickHand, 'Patrick Hand', " + FONT;
let kb = null, W = 1080, H = 1920, NGANG = false, renderer = null, ctx = null, ov = null, cx = null, mod = null, opt = {};
let canh = [], dsCanh = [], tong = 0, api = null;

// ---------------------------------------------------------------- deterministic helpers given to canh.js
function hash32(s) {                                       // number or string -> uint32
  let h = 2166136261 >>> 0; const str = String(s);
  for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
  h ^= h >>> 13; h = Math.imul(h, 0x5bd1e995) >>> 0; h ^= h >>> 15; return h >>> 0;
}
function rng(seed) {                                        // mulberry32: same seed, same sequence
  let a = hash32(seed) || 1;
  return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const rand = (seed) => rng(seed)();                         // one number in [0,1) for this seed
const ease = {
  lin: x => clamp(x), inOut: sm, smooth: sm,
  in: x => { x = clamp(x); return x * x * x; },
  out: x => { x = 1 - clamp(x); return 1 - x * x * x; },
  inOutCubic: x => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; },
  outBack: x => { x = clamp(x); const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); },
  outElastic: x => { x = clamp(x); if (x === 0 || x === 1) return x; return Math.pow(2, -10 * x) * Math.sin((x * 10 - 0.75) * (2 * Math.PI) / 3) + 1; },
  pulse: (x, w = 0.5) => { x = clamp(x); return x < w ? sm(x / w) : 1 - sm((x - w) / (1 - w)); },
};
const _rand0 = Math.random, _now0 = Date.now, _perf0 = performance.now.bind(performance);
function khoaDongHo(t) {                                    // inside canh.js code: seeded random, frozen clock
  const g = rng('frame:' + Math.round(t * 1000));
  Math.random = g; Date.now = () => Math.round(t * 1000); performance.now = () => t * 1000;
}
function moDongHo() { Math.random = _rand0; Date.now = _now0; performance.now = _perf0; }

// error text the AI can act on: message + the canh.js line/column
function fmtLoi(e, where) {
  const msg = (e && e.message) ? e.message : String(e);
  const st = String((e && e.stack) || '');
  const lines = st.split('\n').filter(l => /\/canh\//.test(l)).slice(0, 4)
    .map(l => l.replace(/.*\/canh\/([^?:\s)]+)(?:\?[^:]*)?:(\d+):(\d+).*/, (m, f, a, b) => '  at ' + f + ' line ' + a + ', column ' + b));
  return 'canh.js ' + where + ': ' + msg + (lines.length ? '\n' + lines.join('\n') : '') + '\n(Fix that line in your scene file and run the same command again. / Sua dong do trong canh.js roi chay lai.)';
}

// ---------------------------------------------------------------- subtitles (code of may-3d.js, plus 3 more looks)
const SUB_DOC = { size: 66, lh: 82, maxW: 820, cy: 1455, safe: { x0: 90, x1: 990, y0: 1310, y1: 1600 } };
const SUB_NGANG = { size: 60, lh: 76, maxW: 1500, cy: 890, safe: { x0: 150, x1: 1770, y0: 740, y1: 1020 } };
let SUB = SUB_DOC;
const KIEU_PHU_DE = ['classic', 'pop', 'ink', 'label'];
function kieuPhuDe() { const k = opt.subtitleStyle || 'classic'; return KIEU_PHU_DE.includes(k) ? k : 'classic'; }
function coChu(k) {                                          // font + size + line height per look
  if (k === 'pop') return { font: '900 ' + Math.round(SUB.size * 1.1) + 'px ' + FONT, lh: Math.round(SUB.lh * 1.08), maxW: SUB.maxW + 16 };
  if (k === 'ink') return { font: '400 ' + Math.round(SUB.size * 1.22) + 'px ' + FONT_HAND, lh: Math.round(SUB.lh * 1.04), maxW: SUB.maxW };
  return { font: '800 ' + SUB.size + 'px ' + FONT, lh: SUB.lh, maxW: SUB.maxW };
}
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
function boDong(words, font, maxW, spx = 1) {
  cx.font = font; const sp = cx.measureText(' ').width * spx; const lines = []; let cur = [], cw = 0;
  words.forEach(o => { const w = cx.measureText(o.w).width; if (cur.length && cw + sp + w > maxW) { lines.push({ ws: cur, w: cw }); cur = []; cw = 0; } cw += (cur.length ? sp : 0) + w; cur.push(Object.assign({ mw: w }, o)); });
  if (cur.length) lines.push({ ws: cur, w: cw });
  return { lines, sp };
}
function rr(g, x, y, w, h, r) { g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath(); }
function layoutSub(html) {
  const k = kieuPhuDe(), cc = coChu(k), font = cc.font;
  const ws = tachChu(html); cx.font = font;
  const tg = ws.reduce((a, o) => a + cx.measureText(o.w + ' ').width, 0), dai = Math.max.apply(null, ws.map(o => cx.measureText(o.w).width));
  const nl = Math.max(1, Math.ceil(tg / cc.maxW));
  const spx = k === 'pop' ? 2.0 : 1;
  let L = boDong(ws, font, Math.max(dai, Math.min(cc.maxW, tg / nl * 1.12)), spx);
  if (L.lines.length > nl) { const L2 = boDong(ws, font, Math.max(dai, cc.maxW), spx); if (L2.lines.length < L.lines.length) L = L2; }
  const wmax = Math.max.apply(null, L.lines.map(l => l.w));
  const bw = wmax + 64, bh = L.lines.length * cc.lh + 36;
  return { font, lh: cc.lh, L, bw, bh, x: (W - bw) / 2, y: SUB.cy - bh / 2, k };
}
function veSub(q, age, ts) {
  const f = layoutSub(q.s), a = clamp(age / 0.09), sc = 0.93 + 0.07 * sm(age / 0.14);
  cx.save(); cx.globalAlpha = a; cx.translate(W / 2, SUB.cy); cx.scale(sc, sc); cx.translate(-W / 2, -SUB.cy);
  if (f.k === 'classic') { rr(cx, f.x, f.y, f.bw, f.bh, 34); cx.fillStyle = 'rgba(18,14,34,0.50)'; cx.fill(); }
  else if (f.k === 'ink') { rr(cx, f.x, f.y, f.bw, f.bh, 18); cx.fillStyle = 'rgba(255,252,240,0.93)'; cx.fill(); cx.lineWidth = 4; cx.strokeStyle = 'rgba(40,52,90,0.55)'; cx.stroke(); }
  else if (f.k === 'label') { rr(cx, f.x, f.y, f.bw, f.bh, 14); cx.fillStyle = 'rgba(242,247,251,0.94)'; cx.fill(); cx.fillStyle = '#16a3b4'; cx.fillRect(f.x, f.y + 14, 10, f.bh - 28); }
  cx.font = f.font; cx.textBaseline = 'middle'; cx.lineJoin = 'round';
  // 'pop': words appear one by one (time shared by letters inside the phrase), the word being said is yellow and a bit bigger
  const all = []; f.L.lines.forEach(l => l.ws.forEach(o => all.push(o)));
  const nch = all.reduce((s, o) => s + o.w.length + 1, 0); let acc = 0; const ta = all.map(o => { const v = q.a + (q.b - q.a) * acc / Math.max(1, nch); acc += o.w.length + 1; return v; });
  let idx = 0;
  f.L.lines.forEach((l, li) => {
    let x = (W - l.w) / 2; const y = f.y + 18 + f.lh * (li + 0.5) + 2;
    l.ws.forEach(o => {
      const k = idx++;
      if (f.k === 'pop') {
        const t0 = ta[k] - 0.02; if (ts < t0) { x += o.mw + f.L.sp; return; }
        const t1 = k + 1 < ta.length ? ta[k + 1] : q.b + 0.3, cur = ts < t1, u = clamp((ts - t0) / 0.12);
        const s2 = cur ? 1 + 0.08 * ease.outBack(u) : 1;
        cx.save(); cx.translate(x + o.mw / 2, y); cx.scale(s2, s2); cx.translate(-(x + o.mw / 2), -y);
        cx.lineWidth = 16; cx.strokeStyle = 'rgba(16,10,24,0.95)'; cx.strokeText(o.w, x, y);
        cx.fillStyle = cur || o.n ? '#ffd84a' : '#ffffff'; cx.fillText(o.w, x, y); cx.restore();
      } else if (f.k === 'ink') {
        cx.fillStyle = o.n ? '#d4382c' : '#1f2d57'; cx.fillText(o.w, x, y);
      } else if (f.k === 'label') {
        cx.fillStyle = o.n ? '#0b8796' : '#14283c'; cx.fillText(o.w, x, y);
      } else {
        cx.lineWidth = 11; cx.strokeStyle = 'rgba(20,12,30,0.92)'; cx.strokeText(o.w, x, y); cx.fillStyle = o.n ? '#ffd84a' : '#ffffff'; cx.fillText(o.w, x, y);
      }
      x += o.mw + f.L.sp;
    });
  });
  cx.restore();
}
function cumDangHien(sc, ts) {                               // the phrase on screen at second ts of the scene (same rule as may-3d.js)
  const cs = sc.cum || [];
  for (let k = cs.length - 1; k >= 0; k--) {
    const q = cs[k];
    if (ts >= q.a - 0.04) { const nx = cs[k + 1], het = nx ? Math.min(nx.a - 0.02, q.b + 0.5) : q.b + 0.3; return ts <= het ? q : null; }
  }
  return null;
}
function phuDeBat(sc) { return opt.subtitles !== false && sc.c.subtitles !== false && sc.c.phu_de_may !== false; }
window.kiemChu = function () {
  const bad = [];
  canh.forEach((sc, i) => { if (!phuDeBat(sc)) return; (sc.cum || []).forEach((c, k) => {
    const f = layoutSub(c.s), s = SUB.safe, sl = f.L.lines.length;
    if (f.x < s.x0 || f.x + f.bw > s.x1 || f.y < s.y0 || f.y + f.bh > s.y1 || sl > 3) bad.push({ canh: i + 1, cum: k + 1, x: Math.round(f.x), y: Math.round(f.y), w: Math.round(f.bw), h: Math.round(f.bh), dong: sl });
  }); });
  return bad;
};
window.hopPhuDe = function (sc, ts) {
  if (!phuDeBat(sc)) return null;
  const q = cumDangHien(sc, ts); if (!q) return null; const f = layoutSub(q.s); return [f.x, f.y, f.x + f.bw, f.y + f.bh];
};
function veChuLon(hk, ts) {                                  // big hook text at the top (same as may-3d.js)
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

// ---------------------------------------------------------------- start
const boTag = s => String(s || '').replace(/<[^>]+>/g, '').replace(/&nbsp;/g, ' ').replace(/&amp;/g, '&');
const chuanTu = s => String(s || '').toLowerCase().normalize('NFC').replace(/[^\p{L}\p{N}]+/gu, '');
async function khoiTao() {
  const r = await fetch(kbUrl); kb = await r.json();
  NGANG = !!kb.ngang; W = NGANG ? 1920 : 1080; H = NGANG ? 1080 : 1920; SUB = NGANG ? SUB_NGANG : SUB_DOC;
  for (const id of ['c3d', 'c2d', 'ov']) { const c = document.getElementById(id); c.width = W; c.height = H; c.style.width = W + 'px'; c.style.height = H + 'px'; }
  document.getElementById('kho').style.width = W + 'px'; document.getElementById('kho').style.height = H + 'px';
  ctx = document.getElementById('c2d').getContext('2d'); ov = document.getElementById('ov'); cx = ov.getContext('2d');
  try { await Promise.all([900, 800, 700, 400].map(w => document.fonts.load(w + ' 40px BeVietnamPro')).concat([document.fonts.load('400 40px PatrickHand')])); } catch (e) { /* fallback font */ }
  const cv = document.getElementById('c3d');
  renderer = new THREE.WebGLRenderer({ canvas: cv, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' });
  cv.addEventListener('webglcontextlost', () => { window._glLostN = (window._glLostN || 0) + 1; });
  renderer.setPixelRatio(1); renderer.setSize(W, H, false); renderer.setClearColor(0x000000, 1);
  // scenes + word times
  let t0 = 0;
  kb.canh.forEach((c, i) => {
    const sc = { c, i, t0, t1: t0 + c.thoi_luong, cum: c.cum || [] };
    canh.push(sc);
    const cum = sc.cum.map(q => ({ text: boTag(q.s), html: q.s, a: q.a, b: q.b }));
    const words = [];
    cum.forEach(q => { const ws = q.text.split(/\s+/).filter(Boolean); const n = ws.reduce((s, w) => s + w.length + 1, 0); let acc = 0;
      ws.forEach(w => { const a = q.a + (q.b - q.a) * acc / Math.max(1, n); acc += w.length + 1; words.push({ w, key: chuanTu(w), a, b: q.a + (q.b - q.a) * acc / Math.max(1, n) }); }); });
    const base = Object.assign({}, c); delete base.cum; delete base._tho;
    dsCanh.push(Object.assign(base, c._tho || {}, { i, t0, t1: sc.t1, dur: c.thoi_luong, say: c.cau || '', subtitle: c.phu_de || c.cau || '', big_text: c.chu_lon || null, cum, words }));
    t0 = sc.t1;
  });
  tong = t0; window.tongThoiGian = tong; window.dsCanh = dsCanh;
  // the user's scene file
  khoaDongHo(0);
  try { mod = await import(canhUrl); } catch (e) {
    moDongHo();
    if (e && e.name === 'SyntaxError') {                       // a parse error has no line in its stack: load it once as a module <script> to get the line
      const d = await dongLoiCuPhap(canhUrl);
      if (d) throw new Error('canh.js import: SyntaxError: ' + d.msg + '\n  at ' + d.file + ' line ' + d.line + ', column ' + d.col + '\n(Fix that line in your scene file and run the same command again. / Sua dong do trong canh.js roi chay lai.)');
    }
    throw new Error(fmtLoi(e, 'import'));
  }
  moDongHo();
  if (typeof mod.ve !== 'function') throw new Error('canh.js must export a function ve(t, api). / canh.js phai co: export function ve(t, api) { ... }');
  opt = Object.assign({}, mod.options || {}, kb.tu_do || kb.free_mode || {});
  if (opt.subtitleStyle && !KIEU_PHU_DE.includes(opt.subtitleStyle)) throw new Error('options.subtitleStyle "' + opt.subtitleStyle + '" unknown. Available: ' + KIEU_PHU_DE.join(', '));
  api = taoApi(0);
  if (typeof mod.khoiTao === 'function') {
    khoaDongHo(0);
    try { await mod.khoiTao(api); } catch (e) { moDongHo(); throw new Error(fmtLoi(e, 'khoiTao')); }
    moDongHo();
  }
  window.san_sang = true;
}
function dongLoiCuPhap(src) {                                // loading path only (never while drawing)
  return new Promise(res => {
    let xong = false; const ket = v => { if (!xong) { xong = true; window.removeEventListener('error', h); res(v); } };
    const h = ev => { if (/\/canh\//.test(String(ev.filename || ''))) ket({ msg: ev.message, file: String(ev.filename).replace(/.*\/canh\//, '').replace(/\?.*/, ''), line: ev.lineno, col: ev.colno }); };
    window.addEventListener('error', h);
    const s = document.createElement('script'); s.type = 'module'; s.src = src + (src.includes('?') ? '&' : '?') + 'syntax=1';
    s.onload = () => ket(null); s.onerror = () => ket(null); document.head.appendChild(s);
    setTimeout(() => ket(null), 4000);
  });
}
function wordTime(word, i) {                                 // first second (inside scene i) where a word starting like `word` is said, or null
  const sc = dsCanh[i === undefined ? api.canh : i]; if (!sc) return null; const k = chuanTu(word);
  const w = sc.words.find(x => x.key.startsWith(k)); return w ? w.a : null;
}
function taoApi(t) {
  const sc = canh[chonCanh(t)] || canh[0];
  const a = {
    THREE, renderer, ctx, W, H, ngang: NGANG, landscape: NGANG, lang: kb.ngon_ngu || 'en', tong, total: tong,
    t, canh: sc.i, scene: sc.i, tCanh: t - sc.t0, sceneTime: t - sc.t0, dur: sc.c.thoi_luong, u: clamp((t - sc.t0) / sc.c.thoi_luong),
    dsCanh, scenes: dsCanh, sc: dsCanh[sc.i], rand, rng, ease, clamp, lerp, mix: lerp, sm, rad, font: FONT, fontHand: FONT_HAND,
    safe: { subtitle: SUB.safe, top: NGANG ? { y0: 40, y1: 220 } : { y0: 120, y1: 300 } }, subBox: null, wordTime,
  };
  return a;
}
function chonCanh(t) { for (let i = 0; i < canh.length; i++) if (t < canh[i].t1) return i; return canh.length - 1; }

// ---------------------------------------------------------------- one frame
window.glMat = function () { try { return renderer.getContext().isContextLost(); } catch (e) { return false; } };
function lumaHex(c) { const m = /^#?([0-9a-f]{6})$/i.exec(c || ''); if (!m) return 0; const n = parseInt(m[1], 16); return 0.299 * (n >> 16) + 0.587 * ((n >> 8) & 255) + 0.114 * (n & 255); }
window.veKhung = function (t) {
  if (!canh.length) return false;
  t = clamp(t, 0, Math.max(0, tong - 1e-4));
  const i = chonCanh(t), sc = canh[i], ts = t - sc.t0;
  const a = taoApi(t); a.subBox = window.hopPhuDe(sc, ts); api = a;
  renderer.setRenderTarget(null); renderer.clear();          // nothing from an earlier frame can show through
  ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.clearRect(0, 0, W, H); ctx.save();
  khoaDongHo(t);
  try { mod.ve(t, a); }
  catch (e) { window.loi_khung = fmtLoi(e, 've(t=' + t.toFixed(3) + ', scene ' + (i + 1) + ')'); throw new Error(window.loi_khung); }
  finally { moDongHo(); ctx.restore(); }
  cx.setTransform(1, 0, 0, 1, 0, 0); cx.clearRect(0, 0, W, H);
  veChuLon(sc.c.chu_lon, ts);
  if (phuDeBat(sc)) { const q = cumDangHien(sc, ts); if (q) veSub(q, ts - (q.a - 0.04), ts); }
  // cut: quick dip (black, or options.transitionColor; default 0.16 s) unless options.transition is 'none'
  const cc = opt.transition === 'none' ? 0 : (kb.chuyen_canh === undefined ? 0.16 : kb.chuyen_canh); let dip = 0;
  if (cc > 0) { if (i > 0) dip = Math.max(dip, clamp(1 - ts / (cc / 2), 0, 1)); if (i < canh.length - 1) dip = Math.max(dip, clamp(1 - (sc.t1 - t) / (cc / 2), 0, 1)); }
  window._dip = dip; window._dipSang = lumaHex(opt.transitionColor) > 150;
  if (dip > 0.002) { cx.save(); cx.globalAlpha = dip; cx.fillStyle = opt.transitionColor || '#000'; cx.fillRect(0, 0, W, H); cx.restore(); }   // options.transitionColor (17/12/2026): light styles dip to a light colour, not black
  return true;
};
// what render.py's checker reads. Free mode has no block characters: no face check. If canh.js exports hop(t, api) returning
// boxes [[x0,y0,x1,y1], ...] (px) of the main subjects, the checker also flags subjects cut by the frame edge and subtitles over them.
window.thongTin = function (t) {
  window.veKhung(t);
  const i = chonCanh(clamp(t, 0, tong - 1e-4)), sc = canh[i];
  let hop = [];
  if (typeof mod.hop === 'function') { khoaDongHo(t); try { hop = mod.hop(t, api) || []; } catch (e) { hop = []; } finally { moDongHo(); } }
  return { mat: [], hop_dau: [], hop_nv: hop, hop_phude: window.hopPhuDe(sc, t - sc.t0), khung: [W, H], cao_nv: [], dip: window._dip || 0, tu_do: true };
};
window.thongKe = () => { const i = renderer.info; return { tam_giac: i.render.triangles, goi_ve: i.render.calls, hinh: i.memory.geometries, ket_cau: i.memory.textures, tu_do: true }; };
window.gl_ten = () => { const g = renderer.getContext(); const e = g.getExtension('WEBGL_debug_renderer_info'); return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : '?'; };

khoiTao().catch(e => { window.loi_khung = String((e && e.message) || e) + (e && e.stack && !/canh\.js/.test(String(e.message)) ? '\n' + String(e.stack).split('\n').slice(0, 4).join('\n') : ''); });
