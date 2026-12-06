# -*- coding: utf-8 -*-
"""So sánh hai bản hợp đồng .docx (bản mình gửi và bản khách sửa), kể cả bảng.

  python scripts/so_sanh.py --goc ban-minh-gui.docx --khach ban-khach-sua.docx --ra ket-qua

Tạo trong thư mục --ra:
  so-sanh.json            danh sách từng chỗ khác nhau (thêm / bớt / đổi) để AI đọc và soát rủi ro
  bao-cao-so-sanh.docx    báo cáo cho người đọc (chữ đỏ gạch = bỏ, chữ xanh gạch chân = thêm)
  bao-cao-so-sanh.md      cùng nội dung dạng chữ thường
Không sửa hai file gốc. Chạy hoàn toàn trên máy, không gửi dữ liệu đi đâu.
"""
import argparse
import difflib
import json
import os
import re
import sys
import unicodedata
import zipfile

import _chung  # noqa: F401
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Emu, Pt, RGBColor

NGUONG_GIONG = 0.6  # hai đoạn giống nhau từ mức này trở lên thì coi là "đổi", thấp hơn là "bớt + thêm"
TIEU_DE_RE = re.compile(r"^\s*(ĐIỀU|Điều|CHƯƠNG|Chương|PHỤ LỤC|Phụ lục|MỤC|Mục)\s+[\dIVXLC]+\b.*|^\s*\d+(\.\d+){0,2}[.)]\s+\S.{0,100}$")


def loi(msg):
    print("LỖI: " + msg)
    sys.exit(2)


def chuan(s):
    s = unicodedata.normalize("NFC", s or "")
    s = s.replace(" ", " ").replace("\t", " ")
    return re.sub(r"\s+", " ", s).strip()


# ------------------------------------------------------------------ đọc file
def chu_cua(el):
    out = []
    for n in el.iter():
        if n.tag == qn("w:t"):
            out.append(n.text or "")
        elif n.tag == qn("w:tab"):
            out.append(" ")
        elif n.tag in (qn("w:br"), qn("w:cr")):
            out.append(" ")
    return "".join(out)


def doc_hop_dong(path):
    """Trả về (khoi, thong_tin). khoi: list dict {kieu: 'p'|'t', text/rows, ngu_canh}."""
    if not os.path.exists(path):
        loi(f"Không thấy file {path}")
    if not path.lower().endswith(".docx"):
        loi(f"{path}: chỉ nhận file .docx (file .doc cũ hãy mở bằng Word và Lưu thành .docx trước)")
    try:
        doc = Document(path)
    except Exception as e:  # noqa: BLE001
        loi(f"Không mở được {path}: {e}")
    body = doc.element.body
    khoi = []
    ngu_canh = "Phần đầu hợp đồng"
    dem_bang = 0
    dem_so = {}
    for ch in body.iterchildren():
        if ch.tag == qn("w:p"):
            t = chuan(chu_cua(ch))
            if not t:
                continue
            style = ""
            ps = ch.find(qn("w:pPr"))
            if ps is not None and ps.find(qn("w:pStyle")) is not None:
                style = ps.find(qn("w:pStyle")).get(qn("w:val")) or ""
            la_tieu_de = style.lower().startswith(("heading", "tiêu", "title")) or bool(TIEU_DE_RE.match(t) and len(t) < 110)
            numpr = ch.find(".//" + qn("w:numPr"))
            nhan_so = ""
            if numpr is not None and numpr.find(qn("w:numId")) is not None:
                key = (numpr.find(qn("w:numId")).get(qn("w:val")),
                       numpr.find(qn("w:ilvl")).get(qn("w:val")) if numpr.find(qn("w:ilvl")) is not None else "0")
                dem_so[key] = dem_so.get(key, 0) + 1
                nhan_so = f"(mục tự đánh số thứ {dem_so[key]})"
            if la_tieu_de:
                ngu_canh = t[:90]
            khoi.append({"kieu": "p", "text": t, "ngu_canh": ngu_canh, "nhan_so": nhan_so})
        elif ch.tag == qn("w:tbl"):
            dem_bang += 1
            rows = []
            for tr in ch.findall(qn("w:tr")):
                rows.append([chuan(chu_cua(tc)) for tc in tr.findall(qn("w:tc"))])
            if any(any(c for c in r) for r in rows):
                khoi.append({"kieu": "t", "rows": rows, "ngu_canh": ngu_canh, "bang_so": dem_bang})
    # theo dõi thay đổi và chú thích trong file
    ins = dele = comments = 0
    ghi_chu_khach = []
    try:
        with zipfile.ZipFile(path) as z:
            x = z.read("word/document.xml").decode("utf-8", "ignore")
            ins = len(re.findall(r"<w:ins\b", x))
            dele = len(re.findall(r"<w:del\b", x))
            if "word/comments.xml" in z.namelist():
                cx = z.read("word/comments.xml").decode("utf-8", "ignore")
                for m in re.finditer(r"<w:comment\b[^>]*>(.*?)</w:comment>", cx, flags=re.S):
                    t = chuan(re.sub(r"<[^>]+>", " ", m.group(1)))
                    if t:
                        ghi_chu_khach.append(t)
                comments = len(ghi_chu_khach)
    except Exception:
        pass
    return khoi, {"theo_doi_chen": ins, "theo_doi_xoa": dele, "so_chu_thich": comments, "chu_thich": ghi_chu_khach}


# ------------------------------------------------------------------ so sánh
def khoa_khoi(b):
    if b["kieu"] == "p":
        return "P|" + b["text"]
    return "T|" + " ¦ ".join(" | ".join(r) for r in b["rows"])


def giong(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def ghep_thay_the(A, B):
    """A, B: list khối trong một đoạn 'replace'. Ghép theo thứ tự theo độ giống bằng quy hoạch động."""
    n, m = len(A), len(B)
    sim = [[0.0] * m for _ in range(n)]
    for i in range(n):
        for j in range(m):
            if A[i]["kieu"] != B[j]["kieu"]:
                continue
            ta = A[i]["text"] if A[i]["kieu"] == "p" else khoa_khoi(A[i])
            tb = B[j]["text"] if B[j]["kieu"] == "p" else khoa_khoi(B[j])
            sim[i][j] = giong(ta, tb)
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            best = max(dp[i - 1][j], dp[i][j - 1])
            if sim[i - 1][j - 1] >= NGUONG_GIONG:
                best = max(best, dp[i - 1][j - 1] + sim[i - 1][j - 1])
            dp[i][j] = best
    i, j = n, m
    cap = []
    while i > 0 and j > 0:
        if sim[i - 1][j - 1] >= NGUONG_GIONG and abs(dp[i][j] - (dp[i - 1][j - 1] + sim[i - 1][j - 1])) < 1e-9:
            cap.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    cap.reverse()
    return cap


def tach_tu(s):
    return re.findall(r"\s+|\d+(?:[.,]\d+)*|\w+|[^\w\s]", s)


def diff_chu(a, b):
    """Trả về list (loai, text) với loai in 'giu','bo','them'. Gộp các đoạn giống nhau quá ngắn xen giữa chỗ đổi cho dễ đọc."""
    ta, tb = tach_tu(a), tach_tu(b)
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    seg = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            seg.append(["giu", "".join(ta[i1:i2]), "".join(ta[i1:i2])])
        else:
            seg.append(["doi", "".join(ta[i1:i2]), "".join(tb[j1:j2])])
    # đoạn giống ngắn (tối đa 2 từ) nằm giữa hai chỗ đổi thì coi như đổi luôn
    for k in range(1, len(seg) - 1):
        if seg[k][0] == "giu" and seg[k - 1][0] == "doi" and seg[k + 1][0] == "doi" and len(re.findall(r"\w+", seg[k][1])) <= 2:
            seg[k][0] = "doi"
    gop = []
    for s_ in seg:
        if gop and gop[-1][0] == s_[0] == "doi":
            gop[-1][1] += s_[1]
            gop[-1][2] += s_[2]
        elif gop and gop[-1][0] == s_[0] == "giu":
            gop[-1][1] += s_[1]
            gop[-1][2] += s_[2]
        else:
            gop.append(list(s_))
    out = []
    for loai, x, y in gop:
        if loai == "giu":
            out.append(("giu", x))
        else:
            if x:
                out.append(("bo", x))
            if y:
                out.append(("them", y))
    return out


SO_RE = re.compile(r"\d[\d.,]*\s*(?:%|đồng|đ|VNĐ|VND|triệu|tỷ|ngày|tháng|năm|lần|bài|lượt|tuần)?", re.I)


def so_khac(a, b):
    na = [chuan(x) for x in SO_RE.findall(a)]
    nb = [chuan(x) for x in SO_RE.findall(b)]
    bo = [x for x in na if x not in nb]
    them = [x for x in nb if x not in na]
    return bo, them


def vi_tri_khoi(b):
    if b["kieu"] == "t":
        return b["ngu_canh"]
    return b["ngu_canh"] + (" " + b["nhan_so"] if b.get("nhan_so") else "")


def so_sanh_bang(ba, bb, items, ctx):
    """So hai bảng đã ghép với nhau: báo từng hàng thêm/bớt và từng ô đổi."""
    ra, rb = ba["rows"], bb["rows"]
    ka = [" | ".join(r) for r in ra]
    kb = [" | ".join(r) for r in rb]
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    tenb = f"Bảng {bb['bang_so']}"
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        # ghép hàng theo độ giống
        sa = [{"kieu": "p", "text": ka[i]} for i in range(i1, i2)]
        sb = [{"kieu": "p", "text": kb[j]} for j in range(j1, j2)]
        cap = ghep_thay_the(sa, sb) if sa and sb else []
        da = {i: j for i, j in cap}
        used_b = set(j for _, j in cap)
        order = []
        for i in range(len(sa)):
            order.append(("a", i))
        for k in range(len(sb)):
            order.append(("b", k))
        # xuất theo thứ tự: bớt/đổi theo i, rồi thêm
        for i in range(len(sa)):
            hang_a = ra[i1 + i]
            if i in da:
                j = da[i]
                hang_b = rb[j1 + j]
                for c in range(max(len(hang_a), len(hang_b))):
                    va = hang_a[c] if c < len(hang_a) else ""
                    vb = hang_b[c] if c < len(hang_b) else ""
                    if va != vb:
                        tieu = ra[0][c] if ra and c < len(ra[0]) else f"cột {c + 1}"
                        bo, them = so_khac(va, vb)
                        items.append({"loai": "doi", "kieu": "bang", "vi_tri": f"{ctx} - {tenb}, hàng {i1 + i + 1}, cột '{tieu}'",
                                      "ban_goc": va, "ban_khach": vb, "so_bo": bo, "so_them": them,
                                      "chi_tiet": diff_chu(va, vb)})
            else:
                items.append({"loai": "bot", "kieu": "bang", "vi_tri": f"{ctx} - {tenb}, hàng {i1 + i + 1} (bị bỏ ở bản khách)",
                              "ban_goc": " | ".join(hang_a), "ban_khach": "", "so_bo": SO_RE.findall(" | ".join(hang_a)), "so_them": [],
                              "chi_tiet": []})
        for k in range(len(sb)):
            if k not in used_b:
                hang_b = rb[j1 + k]
                items.append({"loai": "them", "kieu": "bang", "vi_tri": f"{ctx} - {tenb}, hàng mới số {j1 + k + 1} (khách thêm)",
                              "ban_goc": "", "ban_khach": " | ".join(hang_b), "so_bo": [], "so_them": SO_RE.findall(" | ".join(hang_b)),
                              "chi_tiet": []})


def so_sanh_hai_file(goc, khach):
    A, ia = doc_hop_dong(goc)
    B, ib = doc_hop_dong(khach)
    ka = [khoa_khoi(b) for b in A]
    kb = [khoa_khoi(b) for b in B]
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    items = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        SA, SB = A[i1:i2], B[j1:j2]
        cap = ghep_thay_the(SA, SB) if SA and SB else []
        da = {i: j for i, j in cap}
        used_b = set(j for _, j in cap)
        # duyệt theo thứ tự xuất hiện: mỗi khối A theo i, khối B chưa ghép chèn đúng chỗ trước cặp kế tiếp
        pos_b = 0
        for i in range(len(SA)):
            if i in da:
                j = da[i]
                while pos_b < j:
                    if pos_b not in used_b:
                        _them(SB[pos_b], items)
                    pos_b += 1
                _doi(SA[i], SB[j], items)
                pos_b = j + 1
            else:
                _bot(SA[i], items)
        while pos_b < len(SB):
            if pos_b not in used_b:
                _them(SB[pos_b], items)
            pos_b += 1
    for k, it in enumerate(items, start=1):
        it["id"] = k
    return items, ia, ib, len(A), len(B)


def _bot(b, items):
    if b["kieu"] == "p":
        items.append({"loai": "bot", "kieu": "doan", "vi_tri": vi_tri_khoi(b), "ban_goc": b["text"], "ban_khach": "",
                      "so_bo": [chuan(x) for x in SO_RE.findall(b["text"])], "so_them": [], "chi_tiet": []})
    else:
        items.append({"loai": "bot", "kieu": "bang", "vi_tri": f"{b['ngu_canh']} - Bảng {b['bang_so']} (bản gốc) bị bỏ cả bảng",
                      "ban_goc": " ¦ ".join(" | ".join(r) for r in b["rows"]), "ban_khach": "", "so_bo": [], "so_them": [], "chi_tiet": []})


def _them(b, items):
    if b["kieu"] == "p":
        items.append({"loai": "them", "kieu": "doan", "vi_tri": vi_tri_khoi(b), "ban_goc": "", "ban_khach": b["text"],
                      "so_bo": [], "so_them": [chuan(x) for x in SO_RE.findall(b["text"])], "chi_tiet": []})
    else:
        items.append({"loai": "them", "kieu": "bang", "vi_tri": f"{b['ngu_canh']} - Bảng {b['bang_so']} (bản khách) là bảng mới",
                      "ban_goc": "", "ban_khach": " ¦ ".join(" | ".join(r) for r in b["rows"]), "so_bo": [], "so_them": [], "chi_tiet": []})


def _doi(a, b, items):
    if a["kieu"] == "p":
        bo, them = so_khac(a["text"], b["text"])
        items.append({"loai": "doi", "kieu": "doan", "vi_tri": vi_tri_khoi(b), "ban_goc": a["text"], "ban_khach": b["text"],
                      "so_bo": bo, "so_them": them, "chi_tiet": diff_chu(a["text"], b["text"])})
    else:
        so_sanh_bang(a, b, items, b["ngu_canh"])


# ------------------------------------------------------------------ báo cáo
def md_chi_tiet(ct):
    s = ""
    for loai, t in ct:
        if loai == "giu":
            s += t
        elif loai == "bo":
            s += f"[-{t.strip()}-]" + (" " if t.endswith(" ") else "")
        else:
            s += f"{{+{t.strip()}+}}" + (" " if t.endswith(" ") else "")
    return s


TEN_LOAI = {"them": "THÊM", "bot": "BỚT", "doi": "ĐỔI"}


def viet_md(items, ia, ib, a, b, path):
    dem = {k: sum(1 for i in items if i["loai"] == k) for k in ("them", "bot", "doi")}
    L = ["# Báo cáo so sánh hai bản hợp đồng", "",
         f"Bản gốc (mình gửi): {os.path.basename(a)}", f"Bản khách sửa: {os.path.basename(b)}", "",
         f"Tổng số chỗ khác nhau: {len(items)}",
         f"- Thêm: {dem['them']}", f"- Bớt: {dem['bot']}", f"- Đổi: {dem['doi']}", ""]
    if ib["theo_doi_chen"] or ib["theo_doi_xoa"]:
        L += [f"Lưu ý: bản khách có theo dõi thay đổi của Word ({ib['theo_doi_chen']} chỗ chèn, {ib['theo_doi_xoa']} chỗ xóa). "
              "So sánh dùng nội dung sau khi chấp nhận hết các thay đổi đó.", ""]
    if ib["so_chu_thich"]:
        L += ["Bản khách có chú thích (comment) của người sửa, cần đọc kỹ:"] + [f"- {c}" for c in ib["chu_thich"]] + [""]
    L += ["Chú giải: [-chữ bị bỏ-]  {+chữ thêm vào+}", "",
          "Đây là so sánh tự động bằng chương trình. Không phải tư vấn pháp lý.", "", "## Chi tiết từng chỗ", ""]
    for it in items:
        L.append(f"### {it['id']}. {TEN_LOAI[it['loai']]} - {it['vi_tri']}")
        if it["loai"] == "doi":
            L.append("Đổi: " + md_chi_tiet(it["chi_tiet"]))
        elif it["loai"] == "bot":
            L.append("Bản gốc có, bản khách bỏ: " + it["ban_goc"])
        else:
            L.append("Bản khách thêm: " + it["ban_khach"])
        if it["so_bo"] or it["so_them"]:
            L.append(f"Số liệu thay đổi: bỏ {it['so_bo'] or '-'}; thêm {it['so_them'] or '-'}")
        L.append("")
    open(path, "w", encoding="utf-8").write("\n".join(L))


def font_run(r, size=10, bold=None, italic=None, mau=None, gach=None, gach_chan=None):
    r.font.name = "Times New Roman"
    rpr = r._element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), "Times New Roman")
    r.font.size = Pt(size)
    if bold is not None:
        r.font.bold = bold
    if italic is not None:
        r.font.italic = italic
    if mau:
        r.font.color.rgb = mau
    if gach:
        r.font.strike = True
    if gach_chan:
        r.font.underline = True


def viet_docx(items, ia, ib, a, b, path):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.8)
    sec.top_margin = sec.bottom_margin = Cm(2)
    n = doc.styles["Normal"]
    n.font.name = "Times New Roman"
    n.font.size = Pt(11)
    n.element.get_or_add_rPr()
    n.paragraph_format.space_after = Pt(4)
    for ten in ("Heading 1", "Heading 2"):
        st = doc.styles[ten]
        st.font.name = "Times New Roman"
        st.font.color.rgb = RGBColor(0, 0, 0)
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        for k in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(k), "Times New Roman")
        for k in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(k)) is not None:
                del rf.attrib[qn(k)]
    doc.add_heading("Báo cáo so sánh hai bản hợp đồng", level=1)
    dem = {k: sum(1 for i in items if i["loai"] == k) for k in ("them", "bot", "doi")}
    p = doc.add_paragraph()
    font_run(p.add_run(f"Bản gốc (mình gửi): {os.path.basename(a)}\nBản khách sửa: {os.path.basename(b)}"), 11)
    p = doc.add_paragraph()
    font_run(p.add_run(f"Tổng số chỗ khác nhau: {len(items)}"), 11, True)
    font_run(p.add_run(f"  (thêm {dem['them']}, bớt {dem['bot']}, đổi {dem['doi']})"), 11)
    if ib["theo_doi_chen"] or ib["theo_doi_xoa"]:
        p = doc.add_paragraph()
        font_run(p.add_run(f"Lưu ý: bản khách có theo dõi thay đổi của Word ({ib['theo_doi_chen']} chỗ chèn, {ib['theo_doi_xoa']} chỗ xóa); "
                           "so sánh dùng nội dung sau khi chấp nhận hết."), 11, italic=True)
    if ib["so_chu_thich"]:
        p = doc.add_paragraph()
        font_run(p.add_run("Chú thích của người sửa: " + " / ".join(ib["chu_thich"])), 11, italic=True)
    p = doc.add_paragraph()
    font_run(p.add_run("Chú giải: "), 10, True)
    font_run(p.add_run("chữ bị bỏ"), 10, mau=RGBColor(0xC0, 0, 0), gach=True)
    font_run(p.add_run("   "), 10)
    font_run(p.add_run("chữ thêm vào"), 10, mau=RGBColor(0, 0x80, 0), gach_chan=True)
    p = doc.add_paragraph()
    font_run(p.add_run("Đây là so sánh tự động bằng chương trình, không phải tư vấn pháp lý. Việc lớn nên hỏi luật sư."), 10, italic=True)
    tong = int(Cm(17.4) / 635)
    rong = [int(tong * x) for x in (0.07, 0.19, 0.09, 0.325, 0.325)]
    rong[-1] = tong - sum(rong[:-1])
    tb = doc.add_table(rows=1 + len(items), cols=5)
    tb.alignment = WD_TABLE_ALIGNMENT.LEFT
    tb.autofit = False
    tblpr = tb._tbl.tblPr
    bd = OxmlElement("w:tblBorders")
    for t in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + t)
        e.set(qn("w:val"), "single")
        e.set(qn("w:sz"), "4")
        e.set(qn("w:space"), "0")
        e.set(qn("w:color"), "808080")
        bd.append(e)
    tblpr.append(bd)
    w = OxmlElement("w:tblW")
    w.set(qn("w:w"), str(sum(rong)))
    w.set(qn("w:type"), "dxa")
    for e in tblpr.findall(qn("w:tblW")):
        tblpr.remove(e)
    tblpr.append(w)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    tblpr.append(lay)
    for gc, d in zip(tb._tbl.tblGrid.findall(qn("w:gridCol")), rong):
        gc.set(qn("w:w"), str(d))
    for row in tb.rows:
        for c, d in zip(row.cells, rong):
            c.width = Emu(d * 635)
    for j, h in enumerate(["Số", "Vị trí", "Loại", "Bản gốc (mình gửi)", "Bản khách sửa"]):
        c = tb.rows[0].cells[j]
        font_run(c.paragraphs[0].add_run(h), 10, True)
        c.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        tcpr = c._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:fill"), "D9D9D9")
        tcpr.append(shd)
    trpr = tb.rows[0]._tr.get_or_add_trPr()
    trpr.append(OxmlElement("w:tblHeader"))
    for i, it in enumerate(items, start=1):
        row = tb.rows[i]
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        cells = row.cells
        font_run(cells[0].paragraphs[0].add_run(str(it["id"])), 10)
        font_run(cells[1].paragraphs[0].add_run(it["vi_tri"]), 9)
        font_run(cells[2].paragraphs[0].add_run(TEN_LOAI[it["loai"]]), 10, True)
        if it["loai"] == "doi":
            pa, pb = cells[3].paragraphs[0], cells[4].paragraphs[0]
            for loai, t in it["chi_tiet"]:
                if loai == "giu":
                    font_run(pa.add_run(t), 10)
                    font_run(pb.add_run(t), 10)
                elif loai == "bo":
                    font_run(pa.add_run(t), 10, mau=RGBColor(0xC0, 0, 0), gach=True)
                else:
                    font_run(pb.add_run(t), 10, mau=RGBColor(0, 0x80, 0), gach_chan=True)
        elif it["loai"] == "bot":
            font_run(cells[3].paragraphs[0].add_run(it["ban_goc"]), 10, mau=RGBColor(0xC0, 0, 0), gach=True)
            font_run(cells[4].paragraphs[0].add_run("(bỏ)"), 10, italic=True)
        else:
            font_run(cells[3].paragraphs[0].add_run("(không có)"), 10, italic=True)
            font_run(cells[4].paragraphs[0].add_run(it["ban_khach"]), 10, mau=RGBColor(0, 0x80, 0), gach_chan=True)
    if not items:
        doc.add_paragraph("Hai bản giống hệt nhau về chữ và bảng.")
    # số trang chân trang
    f = sec.footer.paragraphs[0]
    f.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for typ, txt in (("begin", None), ("instr", " PAGE "), ("end", None)):
        r = f.add_run()
        if typ == "instr":
            it_ = OxmlElement("w:instrText")
            it_.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
            it_.text = txt
            r._r.append(it_)
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), typ)
            r._r.append(fc)
    doc.core_properties.author = ""
    doc.save(path)


def main():
    ap = argparse.ArgumentParser(description="So sánh hai bản hợp đồng .docx")
    ap.add_argument("--goc", required=True, help="bản mình gửi")
    ap.add_argument("--khach", required=True, help="bản khách sửa")
    ap.add_argument("--ra", default="ket-qua")
    a = ap.parse_args()
    items, ia, ib, na, nb = so_sanh_hai_file(a.goc, a.khach)
    os.makedirs(a.ra, exist_ok=True)
    out = {"goc": os.path.basename(a.goc), "khach": os.path.basename(a.khach), "so_khoi_goc": na, "so_khoi_khach": nb,
           "tong": len(items), "them": sum(1 for i in items if i["loai"] == "them"),
           "bot": sum(1 for i in items if i["loai"] == "bot"), "doi": sum(1 for i in items if i["loai"] == "doi"),
           "theo_doi_thay_doi_trong_ban_khach": ib["theo_doi_chen"] + ib["theo_doi_xoa"],
           "chu_thich_trong_ban_khach": ib["chu_thich"], "items": items}
    with open(os.path.join(a.ra, "so-sanh.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    viet_md(items, ia, ib, a.goc, a.khach, os.path.join(a.ra, "bao-cao-so-sanh.md"))
    viet_docx(items, ia, ib, a.goc, a.khach, os.path.join(a.ra, "bao-cao-so-sanh.docx"))
    print(f"Tổng số chỗ khác nhau: {len(items)} (thêm {out['them']}, bớt {out['bot']}, đổi {out['doi']})")
    if ib["theo_doi_chen"] or ib["theo_doi_xoa"]:
        print(f"Lưu ý: bản khách có theo dõi thay đổi ({ib['theo_doi_chen']} chèn, {ib['theo_doi_xoa']} xóa).")
    if ib["so_chu_thich"]:
        print(f"Lưu ý: bản khách có {ib['so_chu_thich']} chú thích (comment), xem trong báo cáo.")
    print("FILE RA:", os.path.join(a.ra, "so-sanh.json"), "|", os.path.join(a.ra, "bao-cao-so-sanh.docx"), "|",
          os.path.join(a.ra, "bao-cao-so-sanh.md"))


if __name__ == "__main__":
    main()
