#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Đo LCP, CLS, TTFB của một danh sách trang trên giả lập điện thoại 4G chậm bằng Chrome thật.

CHỈ ĐỌC: chỉ mở trang công khai như khách (GET). Mỗi lần chỉ một trang, nghỉ giữa các lần tải.

Cấu hình đo (cố định, gần mức "mobile slow 4G" của Lighthouse):
  - Chrome thật qua Playwright (channel="chrome"), chạy ẩn, mỗi lần tải mở một ngữ cảnh mới (không bộ nhớ đệm, không lưu phiên đăng nhập).
  - Màn hình 390x844, có cảm ứng, user-agent Chrome Android.
  - Mạng giới hạn qua giao thức DevTools của Chrome: 1,6 Mbps xuống, 750 Kbps lên, trễ 150 ms.
  - CPU chậm gấp 4 lần.
  - Mỗi URL tải nhiều lần (mặc định 3), lấy TRUNG VỊ từng chỉ số.
Ngưỡng Google: LCP tốt <=2500 ms, cần cải thiện <=4000; CLS tốt <=0,1, cần cải thiện <=0,25; TTFB tốt <=800, cần cải thiện <=1800.

Dùng:
    python do_toc_do.py https://example.com/ https://example.com/trang-khac/
    python do_toc_do.py --danh-sach urls.txt --lan 3 --ra ket-qua
"""
import argparse
import csv
import datetime
import json
import statistics
import sys
for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
    try:
        _luong.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
import time
from pathlib import Path

UA = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) "
      "Chrome/130.0.0.0 Mobile Safari/537.36")
NET = {"offline": False, "latency": 150,
       "downloadThroughput": int(1.6 * 1024 * 1024 / 8), "uploadThroughput": int(750 * 1024 / 8)}
CPU_RATE = 4
CHO_SAU_LOAD_MS = 3000
NGHI_GIUA_LAN_S = 2
NGUONG = {"lcp": (2500, 4000), "cls": (0.1, 0.25), "ttfb": (800, 1800)}

JS_THEO_DOI = r"""
(() => {
  const m = window.__m = {lcp: 0, lcpEl: '', lcpUrl: '', cls: 0, ses: 0, first: 0, last: 0};
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) { m.lcp = e.startTime; m.lcpEl = e.element ? e.element.tagName : ''; m.lcpUrl = e.url || ''; } })
        .observe({type: 'largest-contentful-paint', buffered: true}); } catch (x) {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) {
          if (e.hadRecentInput) continue;
          if (m.ses && e.startTime - m.last < 1000 && e.startTime - m.first < 5000) { m.ses += e.value; } else { m.ses = e.value; m.first = e.startTime; }
          m.last = e.startTime; if (m.ses > m.cls) m.cls = m.ses; } })
        .observe({type: 'layout-shift', buffered: true}); } catch (x) {}
})();
"""


def danh_gia(chi_so, v):
    if v is None:
        return ""
    t = NGUONG[chi_so]
    return "tot" if v <= t[0] else "can_cai_thien" if v <= t[1] else "kem"


def do_mot_lan(browser, url, cho_sau_ms):
    """Một lần tải lạnh. Trả dict số đo hoặc {'loi': ...}."""
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True,
                              has_touch=True, user_agent=UA, service_workers="block")
    try:
        ctx.add_init_script(JS_THEO_DOI)
        pg = ctx.new_page()
        phien_dt = ctx.new_cdp_session(pg)
        phien_dt.send("Network.enable")
        phien_dt.send("Network.setCacheDisabled", {"cacheDisabled": True})
        phien_dt.send("Network.emulateNetworkConditions", NET)
        phien_dt.send("Emulation.setCPUThrottlingRate", {"rate": CPU_RATE})
        byte_tong = [0]
        phien_dt.on("Network.loadingFinished",
               lambda e: byte_tong.__setitem__(0, byte_tong[0] + int(e.get("encodedDataLength", 0))))
        resp = pg.goto(url, wait_until="load", timeout=120000)
        pg.wait_for_timeout(cho_sau_ms)
        m = pg.evaluate("""() => { const n = performance.getEntriesByType('navigation')[0]; const m = window.__m || {};
            return {ttfb: n ? n.responseStart : null, lcp: m.lcp, cls: m.cls, lcpEl: m.lcpEl, lcpUrl: m.lcpUrl, tieude: document.title}; }""")
        if any(k in (m.get("tieude") or "").lower() for k in ("just a moment", "attention required", "xác minh")):
            return {"loi": "trang_hien_xac_minh_bot"}
        return {"status": resp.status if resp else None,
                "ttfb": round(m["ttfb"], 1) if m["ttfb"] is not None else None,
                "lcp": round(m["lcp"], 1) if m["lcp"] else None,
                "cls": round(m["cls"] or 0, 4),
                "lcp_el": m.get("lcpEl") or "", "lcp_url": (m.get("lcpUrl") or "")[-90:],
                "kb": round(byte_tong[0] / 1024)}
    except Exception as ex:  # một lần hỏng không làm hỏng cả lô
        return {"loi": str(ex)[:120]}
    finally:
        ctx.close()


def trung_vi(vals):
    v = [x for x in vals if x is not None]
    return round(statistics.median(v), 4) if v else None


def doc_danh_sach(args):
    urls = list(args.url)
    if args.danh_sach:
        for dong in Path(args.danh_sach).read_text(encoding="utf-8-sig").splitlines():
            dong = dong.strip()
            if dong and not dong.startswith("#"):
                urls.append(dong)
    sach, da = [], set()
    for u in urls:
        if not u.startswith(("http://", "https://")):
            sys.exit(f"URL phải bắt đầu bằng http:// hoặc https://: {u}")
        if u not in da:
            da.add(u)
            sach.append(u)
    if not sach:
        sys.exit("Chưa có URL nào. Truyền URL trực tiếp hoặc dùng --danh-sach urls.txt")
    return sach


def mo_chrome(pw, kenh):
    if kenh == "chromium":
        return pw.chromium.launch(headless=True)
    try:
        return pw.chromium.launch(channel="chrome", headless=True)
    except Exception as ex:
        print(f"Không mở được Chrome cài trên máy ({str(ex)[:80]}). "
              f"Chuyển sang Chromium của Playwright (cài bằng: python -m playwright install chromium).", file=sys.stderr)
        return pw.chromium.launch(headless=True)


def main():
    ap = argparse.ArgumentParser(description="Đo LCP/CLS/TTFB trên giả lập điện thoại 4G chậm")
    ap.add_argument("url", nargs="*", help="các URL cần đo")
    ap.add_argument("--danh-sach", help="tệp văn bản, mỗi dòng một URL (dòng bắt đầu bằng # là chú thích)")
    ap.add_argument("--lan", type=int, default=3, help="số lần tải mỗi URL (mặc định 3, lấy trung vị)")
    ap.add_argument("--toi-da", type=int, default=50, help="số URL tối đa mỗi lần chạy (mặc định 50)")
    ap.add_argument("--ra", default="ket-qua-toc-do", help="thư mục ghi kết quả")
    ap.add_argument("--kenh", choices=["chrome", "chromium"], default="chrome", help="chrome = Chrome cài trên máy (mặc định)")
    ap.add_argument("--cho-sau-load", type=int, default=CHO_SAU_LOAD_MS, help="chờ thêm sau sự kiện load, mili giây")
    a = ap.parse_args()

    ds = doc_danh_sach(a)[:a.toi_da]
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    print(f"{len(ds)} URL, mỗi URL {a.lan} lần", flush=True)

    from playwright.sync_api import sync_playwright
    t0 = time.time()
    ket_qua = []
    with sync_playwright() as pw:
        browser = mo_chrome(pw, a.kenh)
        try:
            for i, url in enumerate(ds, 1):
                lan = []
                for _ in range(a.lan):
                    lan.append(do_mot_lan(browser, url, a.cho_sau_load))
                    time.sleep(NGHI_GIUA_LAN_S)
                ok = [x for x in lan if "loi" not in x]
                rec = {"url": url, "so_lan_ok": len(ok),
                       "lcp_ms": trung_vi([x["lcp"] for x in ok]), "cls": trung_vi([x["cls"] for x in ok]),
                       "ttfb_ms": trung_vi([x["ttfb"] for x in ok]), "kb_tai": trung_vi([x["kb"] for x in ok]),
                       "phan_tu_lcp": (ok[-1]["lcp_el"] + " " + ok[-1]["lcp_url"]).strip() if ok else "",
                       "loi": sorted({x["loi"] for x in lan if "loi" in x})}
                rec["lcp_xep"] = danh_gia("lcp", rec["lcp_ms"])
                rec["cls_xep"] = danh_gia("cls", rec["cls"])
                rec["ttfb_xep"] = danh_gia("ttfb", rec["ttfb_ms"])
                ket_qua.append(rec)
                print(f"[{i}/{len(ds)}] LCP {rec['lcp_ms']} ms ({rec['lcp_xep'] or '-'}) | CLS {rec['cls']} | "
                      f"TTFB {rec['ttfb_ms']} ms | {rec['so_lan_ok']}/{a.lan} lần OK | {url[:60]}"
                      + (f" | LỖI {rec['loi']}" if rec["loi"] else ""), flush=True)
        finally:
            browser.close()

    hom = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    f_csv = ra / f"toc-do-{hom}.csv"
    with open(f_csv, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["url", "LCP_ms", "LCP_xep", "CLS", "CLS_xep", "TTFB_ms", "TTFB_xep", "KB_tai", "so_lan_ok", "phan_tu_LCP", "loi"])
        for r in ket_qua:
            w.writerow([r["url"], r["lcp_ms"], r["lcp_xep"], r["cls"], r["cls_xep"], r["ttfb_ms"], r["ttfb_xep"],
                        r["kb_tai"], r["so_lan_ok"], r["phan_tu_lcp"], ";".join(r["loi"])])
    f_json = ra / f"toc-do-{hom}.json"
    f_json.write_text(json.dumps({"ngay_do": hom, "lan_moi_url": a.lan, "giay_chay": round(time.time() - t0),
                                  "urls": ket_qua}, ensure_ascii=False, indent=1), encoding="utf-8")
    do_duoc = [r for r in ket_qua if r["so_lan_ok"]]
    print(f"\nĐo được {len(do_duoc)}/{len(ket_qua)} URL trong {round(time.time() - t0)} giây.")
    if do_duoc:
        print(f"Trung vị LCP {trung_vi([r['lcp_ms'] for r in do_duoc])} ms, CLS {trung_vi([r['cls'] for r in do_duoc])}, "
              f"TTFB {trung_vi([r['ttfb_ms'] for r in do_duoc])} ms")
    print("Ghi", f_csv)
    return 0 if do_duoc else 1


if __name__ == "__main__":
    sys.exit(main())
