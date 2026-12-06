# -*- coding: utf-8 -*-
"""So ba bản hợp đồng: bản mình gửi, bản khách sửa lần 1, bản khách sửa lần 2. Theo từng đoạn, theo từng Điều,
thấy thay đổi qua từng vòng, kể cả chỗ khách sửa rồi sửa lại (trả về như bản gốc, bỏ rồi khôi phục, thêm rồi bỏ).

  python scripts/so_sanh_3_ban.py --v0 ban-minh-gui.docx --v1 khach-sua-lan-1.docx --v2 khach-sua-lan-2.docx --ra ket-qua

Mỗi bản có thể là .docx, .pdf có lớp chữ, hoặc .txt (kể cả bản chép từ ảnh quét đã qua kiem_ban_chep.py).
Ra: so-sanh-3-ban.json, so-sanh-3-ban.md (và so-sanh-3-ban.docx nếu thêm --word).
Không sửa ba tệp gốc, chạy hoàn toàn trên máy.
Mã thoát: 0 xong, 2 sai đầu vào, 3 một bản là ảnh hoặc PDF ảnh quét (chưa có chữ).
"""
import sys
sys.dont_write_bytecode = True

import argparse
import difflib
import re
from pathlib import Path

import _mo_rong_chung as C
import doc_tep as D
import so_sanh as CB  # dùng lại hàm so chữ và tách số

NGUONG = CB.NGUONG_GIONG        # hai đoạn giống từ mức này thì coi là cùng một đoạn đã sửa
NGUONG_KHOI_PHUC = 0.80           # bản lần 2 giống một đoạn bị bỏ ở lần 1 từ mức này thì coi là khôi phục
GAN_NHU = 0.985                   # giống từ mức này coi như trả về y nguyên (khác vài dấu cách, dấu câu)
RE_DAU_MUC = re.compile(r"^\s*(\d+(?:\.\d+)*[.)]|[a-zđ][.)])\s")

NHAN = {
    "giu": "Không đổi",
    "doi-lan-1": "Khách sửa lần 1, lần 2 giữ nguyên",
    "doi-lan-2": "Lần 1 giữ, khách sửa ở lần 2",
    "sua-roi-tra-ve": "Khách sửa lần 1 rồi sửa lại về như bản gốc",
    "sua-hai-lan": "Sửa cả hai lần, lần 2 khác cả bản gốc lẫn lần 1",
    "bo-lan-1": "Khách bỏ ở lần 1, lần 2 không khôi phục",
    "bo-lan-2": "Lần 1 còn, khách bỏ ở lần 2",
    "bo-roi-khoi-phuc": "Khách bỏ ở lần 1 rồi khôi phục lại như bản gốc",
    "bo-roi-viet-lai": "Khách bỏ ở lần 1, lần 2 viết lại khác bản gốc",
    "them-lan-1": "Khách thêm ở lần 1, lần 2 giữ nguyên",
    "them-lan-1-sua": "Khách thêm ở lần 1, sửa tiếp ở lần 2",
    "them-roi-bo": "Khách thêm ở lần 1 rồi bỏ ở lần 2",
    "them-lan-2": "Khách thêm mới ở lần 2",
    "doi-so-dieu": "Chỉ đổi số điều, nội dung không đổi",
}
NHAN_HAI_BAN = {
    "giu": "Giống nhau",
    "doi-lan-1": "Khác nhau",
    "bo-lan-1": "Chỉ có ở bản 1",
    "them-lan-1": "Chỉ có ở bản 2",
    "doi-so-dieu": "Chỉ khác số điều, nội dung giống",
}
NHAN_HIEN = dict(NHAN)   # nhãn đang dùng: ba bản hoặc hai bản
QUA_LAI = {"sua-roi-tra-ve", "bo-roi-khoi-phuc", "bo-roi-viet-lai", "them-roi-bo", "sua-hai-lan"}


def loi(msg, ma=2):
    print("LỖI: " + msg)
    sys.exit(ma)


def ty_le(a, b):
    """Độ giống theo từ (nhanh, đủ cho việc ghép đoạn). Việc phân loại 'y nguyên hay không' dùng so chữ chi tiết ở hàm giong."""
    return difflib.SequenceMatcher(None, a.split(), b.split(), autojunk=False).ratio()


def ty_le_chu(a, b):
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def so_dieu(ctx):
    m = re.match(r"^\s*(?:ĐIỀU|Điều)\s+(\d+)", ctx or "")
    return m.group(1) if m else None


def dau_muc(t):
    m = RE_DAU_MUC.match(t)
    return m.group(1) if m else ""


# ---------------------------------------------------------------- ghép đoạn hai bản
def ghep(SA, SB, ep_1_1=False):
    """Ghép đúng thứ tự các đoạn trong một cụm 'thay thế' theo độ giống. Cùng số mục (4.1.) hoặc cụm 1-1 thì dễ ghép hơn."""
    n, m = len(SA), len(SB)
    sim = [[0.0] * m for _ in range(n)]
    tu_a = [set(x["text"].lower().split()) for x in SA]
    tu_b = [set(x["text"].lower().split()) for x in SB]
    for i in range(n):
        for j in range(m):
            ma, mb = dau_muc(SA[i]["text"]), dau_muc(SB[j]["text"])
            if ma and ma == mb:
                s = ty_le(SA[i]["text"], SB[j]["text"])
                cung_dieu = so_dieu(SA[i].get("ngu_canh")) is not None and so_dieu(SA[i].get("ngu_canh")) == so_dieu(SB[j].get("ngu_canh"))
                sim[i][j] = max(s, 0.7) if (s >= 0.1 or cung_dieu) else s   # cùng số mục, cùng Điều: gần như chắc là cùng một đoạn
            elif n == 1 and m == 1:
                s = ty_le(SA[i]["text"], SB[j]["text"])
                sim[i][j] = max(s, 0.65) if (s >= 0.25 or ep_1_1) else s   # ep_1_1: trong cùng một điều, 1 đoạn thay bằng 1 đoạn là cùng một đoạn đã viết lại
            elif jaccard(tu_a[i], tu_b[j]) >= 0.3:   # hai đoạn gần như không chung từ nào thì khỏi so kỹ
                sim[i][j] = ty_le(SA[i]["text"], SB[j]["text"])
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            best = max(dp[i - 1][j], dp[i][j - 1])
            if sim[i - 1][j - 1] >= NGUONG:
                best = max(best, dp[i - 1][j - 1] + sim[i - 1][j - 1])
            dp[i][j] = best
    i, j, cap = n, m, []
    while i > 0 and j > 0:
        if sim[i - 1][j - 1] >= NGUONG and abs(dp[i][j] - (dp[i - 1][j - 1] + sim[i - 1][j - 1])) < 1e-9:
            cap.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    cap.reverse()
    return cap


def canh(A, B, ep_1_1=False):
    """Trả dict chỉ số đoạn bản A -> chỉ số đoạn bản B cho các đoạn cùng một đoạn (giữ nguyên hoặc đã sửa)."""
    ka = [x["text"] for x in A]
    kb = [x["text"] for x in B]
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    cap = {}
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                cap[i1 + k] = j1 + k
        elif op == "replace":
            for i, j in ghep(A[i1:i2], B[j1:j2], ep_1_1):
                cap[i1 + i] = j1 + j
    return cap


# ---------------------------------------------------------------- dựng dòng đời của từng đoạn
def dung_hang(V, ep_1_1=False):
    """V = [khoi0, khoi1, khoi2]. Trả list hàng theo thứ tự tài liệu; mỗi hàng: t[3], ngu_canh[3], chi_so[3]."""
    m01 = canh(V[0], V[1], ep_1_1)
    m12 = canh(V[1], V[2], ep_1_1)
    hang = []
    h_cua = [dict(), dict(), dict()]   # chi_so khối -> hàng, theo từng bản

    def moi(v, i):
        h = {"t": [None, None, None], "ngu_canh": [None, None, None], "chi_so": [None, None, None]}
        h["t"][v] = V[v][i]["text"]
        h["ngu_canh"][v] = V[v][i]["ngu_canh"]
        h["chi_so"][v] = i
        hang.append(h)
        h_cua[v][i] = h
        return h

    def gan(h, v, i):
        h["t"][v] = V[v][i]["text"]
        h["ngu_canh"][v] = V[v][i]["ngu_canh"]
        h["chi_so"][v] = i
        h_cua[v][i] = h

    for i in range(len(V[0])):
        moi(0, i)
    nguoc01 = {j: i for i, j in m01.items()}
    for j in range(len(V[1])):
        if j in nguoc01:
            gan(h_cua[0][nguoc01[j]], 1, j)
        else:
            moi(1, j)
    nguoc12 = {j: i for i, j in m12.items()}
    chi_v2 = []
    for j in range(len(V[2])):
        if j in nguoc12:
            gan(h_cua[1][nguoc12[j]], 2, j)
        else:
            chi_v2.append(j)
    # khôi phục: đoạn chỉ có ở lần 2 giống một đoạn của bản gốc đã bị bỏ ở lần 1
    bi_bo = [h for h in hang if h["t"][0] is not None and h["t"][1] is None]
    ghep_kp = []
    for j in chi_v2:
        tot, ten = 0.0, None
        for h in bi_bo:
            if h["t"][2] is not None:
                continue
            s = ty_le(h["t"][0], V[2][j]["text"])
            if s > tot:
                tot, ten = s, h
        if ten is not None and tot >= NGUONG_KHOI_PHUC:
            ten["t"][2] = V[2][j]["text"]
            ten["ngu_canh"][2] = V[2][j]["ngu_canh"]
            ten["chi_so"][2] = j
            h_cua[2][j] = ten
            ghep_kp.append(j)
    for j in chi_v2:
        if j not in ghep_kp:
            moi(2, j)

    # thứ tự: theo bản gốc, rồi đoạn mới của lần 1 chèn sau đoạn đứng trước nó, rồi đoạn mới của lần 2
    thu_tu = [h_cua[0][i] for i in range(len(V[0]))]
    for v in (1, 2):
        truoc = None
        for j in range(len(V[v])):
            h = h_cua[v][j]
            if h in thu_tu:
                truoc = h
                continue
            if truoc is None:
                thu_tu.insert(0, h)
            else:
                thu_tu.insert(thu_tu.index(truoc) + 1, h)
            truoc = h
    return thu_tu


def giong(a, b):
    """'giu' nếu y nguyên, 'gan' nếu khác rất ít (dấu cách, dấu câu), '' nếu khác."""
    if a is None or b is None:
        return ""
    if a == b:
        return "giu"
    # khác rất ít chữ VÀ không khác con số nào (đổi 05 thành 10 là đổi thật, không được coi là giống)
    if ty_le_chu(a.lower(), b.lower()) >= GAN_NHU and re.findall(r"\d+(?:[.,]\d+)*", a) == re.findall(r"\d+(?:[.,]\d+)*", b):
        return "gan"
    return ""


def phan_loai(h, bo_ma=False):
    t0, t1, t2 = h["t"]
    if bo_ma:   # dòng tiêu đề điều: bỏ "Điều N." đứng đầu để đổi số điều không bị coi là đổi chữ
        t0, t1, t2 = [RE_MA_DAU.sub("", t) if t is not None else None for t in (t0, t1, t2)]
    c0, c1, c2 = t0 is not None, t1 is not None, t2 is not None
    if c0 and c1 and c2:
        e01, e12, e02 = giong(t0, t1), giong(t1, t2), giong(t0, t2)
        if e01 and e12:
            return "giu"
        if not e01 and e12:
            return "doi-lan-1"
        if e01 and not e12:
            return "doi-lan-2"
        return "sua-roi-tra-ve" if e02 else "sua-hai-lan"
    if c0 and c1 and not c2:
        return "bo-lan-2"
    if c0 and not c1 and not c2:
        return "bo-lan-1"
    if c0 and not c1 and c2:
        return "bo-roi-khoi-phuc" if giong(t0, t2) else "bo-roi-viet-lai"
    if not c0 and c1 and c2:
        return "them-lan-1" if giong(t1, t2) else "them-lan-1-sua"
    if not c0 and c1 and not c2:
        return "them-roi-bo"
    return "them-lan-2"


RE_MA_DAU = re.compile(r"^\s*(?:(?:ĐIỀU|Điều)\s+\d+[.:]?\s*|\d+(?:\.\d+)*[.)]\s+)")


def so_cua(t):
    """Các con số, tỷ lệ, thời hạn trong đoạn (bỏ số thứ tự đầu đoạn như 4.1. hay Điều 5)."""
    if not t:
        return []
    return [CB.chuan(x) for x in CB.SO_RE.findall(RE_MA_DAU.sub("", t))]


# ---------------------------------------------------------------- ghép theo số điều
RE_DIEU_TD = re.compile(r"^\s*(?:ĐIỀU|Điều|ĐIÊU)\s+([\dIVXLC]+)\b")
RE_KET = re.compile(r"^\s*((hợp đồng|văn bản)\s+(này\s+)?(được\s+)?(lập|làm)\s+(thành|\w+\s+bản)|đại diện\b|người đại diện\b|ký tên\b)", re.I)
NGUONG_NHOM = 0.5       # hai điều khác số giống nhau từ mức này thì coi là cùng một điều (đổi số điều)
NGUONG_NHOM_LE = 0.6    # ghép nốt các điều còn lẻ, kể cả lệch thứ tự


def tach_nhom(khoi):
    """Chia các đoạn của một bản thành nhóm theo Điều: mỗi nhóm là tiêu đề Điều + các đoạn của điều đó.
    Phần trước Điều 1 là nhóm 'dau'; chữ ký và câu 'hợp đồng lập thành ... bản' cuối bản tách thành nhóm 'ket'
    (để chúng không dính vào điều cuối, vì điều cuối mỗi bản có thể khác nhau)."""
    nhom, dem_so = [], {}
    cur = {"key": ("dau",), "so": None, "tieu_de": None, "doan": []}
    nhom.append(cur)
    for b in khoi:
        t = b["text"]
        m = RE_DIEU_TD.match(t) if b.get("la_tieu_de") else None
        if m:
            so = m.group(1).upper()
            dem_so[so] = dem_so.get(so, 0) + 1
            cur = {"key": ("dieu", so, dem_so[so]), "so": so, "tieu_de": b, "doan": []}
            nhom.append(cur)
        elif b.get("la_tieu_de") and D.RE_PHU_LUC.match(t):
            cur = {"key": ("khac", re.sub(r"\s+", " ", t.strip().lower())), "so": None, "tieu_de": b, "doan": []}
            nhom.append(cur)
        else:
            cur["doan"].append(b)
    nhom = [g for g in nhom if g["tieu_de"] is not None or g["doan"]]
    # tách phần cuối (chữ ký) khỏi điều cuối trước phụ lục hoặc hết bản
    ra = []
    for k, g in enumerate(nhom):
        ra.append(g)
        cuoi = k + 1 == len(nhom) or nhom[k + 1]["key"][0] == "khac"
        if cuoi and g["key"][0] == "dieu":
            for i, b in enumerate(g["doan"]):
                if i >= 1 and RE_KET.match(b["text"]):
                    ra.append({"key": ("ket", k), "so": None, "tieu_de": None, "doan": g["doan"][i:]})
                    g["doan"] = g["doan"][:i]
                    break
    for g in ra:
        if g["key"][0] == "ket":
            g["key"] = ("ket",)
        td = RE_MA_DAU.sub("", g["tieu_de"]["text"]) if g["tieu_de"] else ""
        g["van"] = " ".join([td] + [b["text"] for b in g["doan"]]).strip()
        g["tu"] = set(g["van"].lower().split())
    return ra


def sim_nhom(a, b):
    cung = a["key"] == b["key"]
    s = ty_le(a["van"], b["van"]) if jaccard(a["tu"], b["tu"]) >= 0.2 else 0.0
    if cung:
        return max(s, NGUONG_NHOM)
    return s if s >= NGUONG_NHOM else 0.0


def ghep_nhom(GA, GB):
    """Ghép các điều của hai bản: giữ đúng thứ tự, ưu tiên cùng số điều, nhưng nếu khách chèn điều làm lệch số
    thì ghép theo nội dung. Trả list (i, j)."""
    n, m = len(GA), len(GB)
    sim = [[sim_nhom(GA[i], GB[j]) for j in range(m)] for i in range(n)]
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            best = max(dp[i - 1][j], dp[i][j - 1])
            if sim[i - 1][j - 1] > 0:
                best = max(best, dp[i - 1][j - 1] + sim[i - 1][j - 1])
            dp[i][j] = best
    i, j, cap = n, m, []
    while i > 0 and j > 0:
        if sim[i - 1][j - 1] > 0 and abs(dp[i][j] - (dp[i - 1][j - 1] + sim[i - 1][j - 1])) < 1e-9:
            cap.append((i - 1, j - 1))
            i -= 1
            j -= 1
        elif dp[i - 1][j] >= dp[i][j - 1]:
            i -= 1
        else:
            j -= 1
    cap.reverse()
    # điều còn lẻ ở hai bên (điều bị dời chỗ): ghép theo nội dung, không cần đúng thứ tự
    da, db = {x for x, _ in cap}, {y for _, y in cap}
    ung = sorted(((sim_nhom(GA[x], GB[y]), x, y) for x in range(n) if x not in da for y in range(m) if y not in db), reverse=True)
    for s, x, y in ung:
        if s >= NGUONG_NHOM_LE and x not in da and y not in db:
            cap.append((x, y))
            da.add(x)
            db.add(y)
    return cap


def dung_muc_theo_dieu(G):
    """G = [nhóm bản gốc, nhóm lần 1, nhóm lần 2]. Trả list mục theo thứ tự tài liệu; mỗi mục: g[3] nhóm hoặc None."""
    muc, cua = [], [dict(), dict(), dict()]

    def moi(v, i):
        u = {"g": [None, None, None]}
        u["g"][v] = G[v][i]
        muc.append(u)
        cua[v][i] = u

    for i in range(len(G[0])):
        moi(0, i)
    n01 = {j: i for i, j in ghep_nhom(G[0], G[1])}
    for j in range(len(G[1])):
        if j in n01:
            cua[0][n01[j]]["g"][1] = G[1][j]
            cua[1][j] = cua[0][n01[j]]
        else:
            moi(1, j)
    n12 = {j: i for i, j in ghep_nhom(G[1], G[2])}
    con_lai = []
    for j in range(len(G[2])):
        if j in n12:
            cua[1][n12[j]]["g"][2] = G[2][j]
            cua[2][j] = cua[1][n12[j]]
        else:
            con_lai.append(j)
    # điều bị bỏ ở lần 1 rồi xuất hiện lại ở lần 2: vẫn là một điều
    bi_bo = [u for u in muc if u["g"][0] is not None and u["g"][1] is None and u["g"][2] is None]
    for j in con_lai:
        tot, ten = 0.0, None
        for u in bi_bo:
            if u["g"][2] is not None:
                continue
            s = sim_nhom(u["g"][0], G[2][j])
            if s > tot:
                tot, ten = s, u
        if ten is not None and tot > 0:
            ten["g"][2] = G[2][j]
            cua[2][j] = ten
        else:
            moi(2, j)
    thu_tu = [cua[0][i] for i in range(len(G[0]))]
    for v in (1, 2):
        truoc = None
        for j in range(len(G[v])):
            u = cua[v][j]
            if u in thu_tu:
                truoc = u
                continue
            if truoc is None:
                thu_tu.insert(0, u)
            else:
                thu_tu.insert(thu_tu.index(truoc) + 1, u)
            truoc = u
    return thu_tu


def _bo_ma(t):
    return RE_MA_DAU.sub("", t) if t is not None else None


def phan_loai_muc(rows):
    """Phân loại cả một điều: mỗi bản 'có điều này' hay không, và các bản có giống nhau (mọi đoạn của điều) hay không."""
    K = ("ban_goc", "lan_1", "lan_2")
    co = [any(r[K[v]] is not None for r in rows) for v in range(3)]

    def cung(a, b):
        for r in rows:
            x, y = r[K[a]], r[K[b]]
            if r.get("la_tieu_de"):
                x, y = _bo_ma(x), _bo_ma(y)
            if (x is None) != (y is None):
                return False
            if x is not None and not giong(x, y):
                return False
        return True

    c0, c1, c2 = co
    if c0 and c1 and c2:
        e01, e12, e02 = cung(0, 1), cung(1, 2), cung(0, 2)
        if e01 and e12:
            return "giu"
        if not e01 and e12:
            return "doi-lan-1"
        if e01 and not e12:
            return "doi-lan-2"
        return "sua-roi-tra-ve" if e02 else "sua-hai-lan"
    if c0 and c1:
        return "bo-lan-2"
    if c0 and not c1 and not c2:
        return "bo-lan-1"
    if c0 and c2:
        return "bo-roi-khoi-phuc" if cung(0, 2) else "bo-roi-viet-lai"
    if c1 and c2:
        return "them-lan-1" if cung(1, 2) else "them-lan-1-sua"
    if c1:
        return "them-roi-bo"
    return "them-lan-2"


def nhan_muc(u):
    """Tên hiển thị của điều: tiêu đề của bản mới nhất có điều này."""
    for v in (2, 1, 0):
        g = u["g"][v]
        if g is not None:
            if g["tieu_de"] is not None:
                return g["tieu_de"]["text"][:90]
            return "Phần đầu hợp đồng" if g["key"][0] == "dau" else "Phần cuối hợp đồng (chữ ký, số bản)"
    return ""


def chi_tiet_hang(h, V, mau):
    nhan_hien = NHAN_HIEN
    la_bang = any(h["chi_so"][v] is not None and V[v][h["chi_so"][v]].get("la_bang") for v in (0, 1, 2))
    t0, t1, t2 = h["t"]
    return {"mau": mau, "nhan": nhan_hien[mau], "thay_doi": mau != "giu", "qua_lai": mau in QUA_LAI,
            "ban_goc": t0, "lan_1": t1, "lan_2": t2,
            "so": {"ban_goc": so_cua(t0), "lan_1": so_cua(t1), "lan_2": so_cua(t2)},
            "chi_tiet_goc_lan_1": CB.diff_chu(t0, t1) if t0 and t1 and t0 != t1 else [],
            "chi_tiet_lan_1_lan_2": CB.diff_chu(t1, t2) if t1 and t2 and t1 != t2 else [],
            "la_bang": la_bang}


def so_gop(rows, k):
    out = []
    for r in rows:
        out += r["so"][k]
    return out


def gan_nhan_dieu(muc, theo_dieu, so_ban):
    """Mỗi mục có: nhan_ngan (cột đầu của bảng cho người đọc, là SỐ ĐIỀU THẬT như 'Điều 3'), tieu_de_ngan, và khoa (khóa trong mục dieu
    của danh-gia.json: số điều ở bản mới nhất có điều đó, hoặc dau-hop-dong, cuoi-hop-dong, hoặc số thứ tự khi hợp đồng không đánh số điều).
    Số thứ tự nội bộ `id` vẫn giữ trong json nhưng không in ra bảng cho người."""
    dung = set()
    for m in muc:
        sd = [x for x in m["so_dieu"][:so_ban] if x is not None]
        if theo_dieu and sd:
            moi = sd[-1]
            m["nhan_ngan"] = f"Điều {moi}"
            if m["doi_so_dieu"]:
                m["nhan_ngan"] += " (đổi số: " + " → ".join(x if x else "-" for x in m["so_dieu"][:so_ban]) + ")"
            m["tieu_de_ngan"] = RE_MA_DAU.sub("", m["dieu"]).strip()
            khoa = moi
        elif theo_dieu:
            m["nhan_ngan"] = m["dieu"]
            m["tieu_de_ngan"] = ""
            if m["dieu"].startswith("Phần đầu"):
                khoa = "dau-hop-dong"
            elif m["dieu"].startswith("Phần cuối"):
                khoa = "cuoi-hop-dong"
            else:
                khoa = "phu-luc-" + re.sub(r"[^a-z0-9]+", "-", C.bo_dau(m["dieu"]).lower()).strip("-")[:30]
        else:
            m["nhan_ngan"] = f"Đoạn {m['id']}" if m["id"] is not None else "Đoạn"
            m["tieu_de_ngan"] = m["dieu"]
            khoa = str(m["id"]) if m["id"] is not None else "doan-" + str(m["ma"])
        while khoa in dung:
            khoa += "b"
        dung.add(khoa)
        m["khoa"] = khoa


def tao_ket_qua(V, ten, infos, so_ban=3):
    """Có đánh số điều ở cả ba bản thì ghép theo điều (mỗi điều là một mục); không thì ghép theo đoạn như trước."""
    global NHAN_HIEN
    NHAN_HIEN = dict(NHAN) if so_ban == 3 else dict(NHAN, **NHAN_HAI_BAN)
    G = [tach_nhom(v) for v in V]
    theo_dieu = all(sum(1 for g in gv if g["key"][0] == "dieu") >= 2 for gv in G)
    rows, muc_ds = [], []
    if theo_dieu:
        for ma, u in enumerate(dung_muc_theo_dieu(G)):
            lop = [None, None, None]
            Vb = [[], [], []]
            tdb = [None, None, None]
            for v in (0, 1, 2):
                g = u["g"][v]
                if g is None:
                    continue
                tdb[v] = g["tieu_de"]["text"] if g["tieu_de"] is not None else None
                for b in g["doan"]:
                    c = dict(b)
                    c["ngu_canh"] = "Điều 0"
                    Vb[v].append(c)
                lop[v] = g
            hs = []
            if any(t is not None for t in tdb):
                hd = {"t": tdb, "chi_so": [None, None, None], "ngu_canh": [None] * 3, "la_tieu_de": True}
                hs.append(hd)
            hs += dung_hang(Vb, ep_1_1=True)
            cr = []
            for h in hs:
                if h.get("la_tieu_de"):
                    r = chi_tiet_hang(h, Vb, phan_loai(h, bo_ma=True))
                    r["la_tieu_de"] = True
                else:
                    r = chi_tiet_hang(h, Vb, phan_loai(h))
                    r["la_tieu_de"] = False
                cr.append(r)
            mau = phan_loai_muc(cr)
            so_d = [g["so"] if g is not None else None for g in lop]
            doi_so = len({x for x in so_d if x is not None}) > 1
            if mau == "giu" and doi_so:
                mau = "doi-so-dieu"
            for r in cr:
                r["muc_ma"] = ma
            rows += cr
            muc_ds.append({"ma": ma, "so_dieu": so_d, "doi_so_dieu": doi_so, "dieu": nhan_muc(u), "mau": mau, "rows": cr})
    else:
        for ma, h in enumerate(dung_hang(V)):
            r = chi_tiet_hang(h, V, phan_loai(h))
            r["la_tieu_de"] = False
            r["muc_ma"] = ma
            ctx = next((h["ngu_canh"][v] for v in (2, 1, 0) if h["ngu_canh"][v]), "")
            rows.append(r)
            muc_ds.append({"ma": ma, "so_dieu": [so_dieu(c) for c in h["ngu_canh"]], "doi_so_dieu": False, "dieu": ctx,
                           "mau": r["mau"], "rows": [r]})
    for k, r in enumerate(rows, start=1):
        r["id"] = k
    for mc in muc_ds:
        for r in mc["rows"]:
            r["dieu"] = mc["dieu"]
    muc, stt = [], 0
    for mc in muc_ds:
        rs = mc["rows"]
        thay = mc["mau"] != "giu"
        if thay:
            stt += 1
        join = lambda k: "\n".join(r[k] for r in rs if r[k] is not None) or None
        muc.append({"ma": mc["ma"], "id": stt if thay else None, "dieu": mc["dieu"], "so_dieu": mc["so_dieu"],
                    "doi_so_dieu": mc["doi_so_dieu"], "mau": mc["mau"], "nhan": NHAN_HIEN[mc["mau"]], "thay_doi": thay,
                    "qua_lai": mc["mau"] in QUA_LAI, "so_doan": len(rs), "so_doan_doi": sum(1 for r in rs if r["thay_doi"]),
                    "ban_goc": join("ban_goc"), "lan_1": join("lan_1"), "lan_2": join("lan_2"),
                    "so": {"ban_goc": so_gop(rs, "ban_goc"), "lan_1": so_gop(rs, "lan_1"), "lan_2": so_gop(rs, "lan_2")},
                    "hang": [r["id"] for r in rs]})
    if so_ban == 2:   # hai bản: bản 2 được nhân đôi để dùng chung bộ ghép, bỏ phần "lần 2" khỏi kết quả
        for r in rows:
            r["lan_2"], r["so"]["lan_2"], r["chi_tiet_lan_1_lan_2"] = None, [], []
        for m in muc:
            m["lan_2"], m["so"]["lan_2"] = None, []
            m["so_dieu"] = m["so_dieu"][:2] + [None]
        ten = list(ten[:2]) + [None]
    gan_nhan_dieu(muc, theo_dieu, so_ban)
    dem, dem_doan = {}, {}
    for m in muc:
        dem[m["mau"]] = dem.get(m["mau"], 0) + 1
    for r in rows:
        dem_doan[r["mau"]] = dem_doan.get(r["mau"], 0) + 1
    la_dieu = [m for m in muc if any(x is not None for x in m["so_dieu"])]
    n_ban = so_ban
    kq = {
        "phien_ban": ten,
        "so_ban": so_ban,
        "che_do": "dieu" if theo_dieu else "doan",
        "don_vi": "điều" if theo_dieu else "đoạn",
        "so_doan": [len(V[0]), len(V[1]), len(V[2]) if so_ban == 3 else None],
        "so_dieu": [sum(1 for g in gv if g["key"][0] == "dieu") for gv in G][:n_ban] + ([None] if so_ban == 2 else []),
        "tong_muc": len(muc),
        "tong_thay_doi": sum(1 for m in muc if m["thay_doi"]),
        "tong_qua_lai": sum(1 for m in muc if m["qua_lai"]),
        "dem_mau": dem,
        "tong_hang": len(rows),
        "tong_doan_thay_doi": sum(1 for r in rows if r["thay_doi"]),
        "tong_doan_qua_lai": sum(1 for r in rows if r["qua_lai"]),
        "dem_mau_doan": dem_doan,
        "theo_doi_thay_doi": [i.get("theo_doi_chen", 0) + i.get("theo_doi_xoa", 0) for i in infos],
        "chu_thich": [i.get("chu_thich", []) for i in infos],
        "muc": muc,
        "hang": rows,
    }
    if theo_dieu:
        kq["tong_dieu_thay_doi"] = sum(1 for m in la_dieu if m["thay_doi"])
        kq["phan_khac_thay_doi"] = [m["dieu"] for m in muc if m["thay_doi"] and m not in la_dieu]
    else:
        kq["tong_dieu_thay_doi"] = kq["tong_thay_doi"]
        kq["phan_khac_thay_doi"] = []
    kq["cau_tong_quat"] = C.cau_tong_quat(kq)
    kq["bang_tom_tat"] = bang_tom_tat(muc, so_ban, rows)
    return kq


def so_chinh(m, so_ban):
    """Với mỗi bản: các con số xuất hiện ở bản đó nhưng không có ở cả mọi bản (tức là chỗ số liệu thật sự khác nhau)."""
    K = ("ban_goc", "lan_1", "lan_2")[:so_ban]
    tap = [m["so"][k] for k in K]
    ra = []
    for ds in tap:
        v = []
        for x in ds:
            if x not in v and not all(x in d for d in tap):
                v.append(x)
        ra.append(v)
    return ra


def trich_chu(rows_m, i, toi_da=90):
    """Đoạn chữ ngắn thể hiện chỗ khác ở bản i, dùng khi không có con số nào khác: chữ bị bỏ (bản gốc), chữ mới thêm (các bản sau)."""
    mi = []
    for r in rows_m:
        if r.get("la_tieu_de"):
            continue
        if i == 0:
            ct = [t for loai, t in r["chi_tiet_goc_lan_1"] if loai == "bo"]
            if not ct and r["ban_goc"] and r["lan_1"] is None:
                ct = [r["ban_goc"]]
        elif i == 1:
            ct = [t for loai, t in r["chi_tiet_goc_lan_1"] if loai != "giu" and loai != "bo"]
            if not ct and r["lan_1"] and r["ban_goc"] is None:
                ct = [r["lan_1"]]
        else:
            ct = [t for loai, t in r["chi_tiet_lan_1_lan_2"] if loai != "giu" and loai != "bo"]
            if not ct and r["lan_2"] and r["lan_1"] is None:
                ct = [r["lan_2"]]
        mi += [re.sub(r"\s+", " ", x).strip() for x in ct if x.strip()]
    t = " … ".join(mi)
    if len(t) > toi_da:   # giữ đầu và cuối câu, vì ý chính (ví dụ "không giới hạn") thường ở cuối
        t = t[:35].rstrip() + " … " + t[-50:].lstrip()
    return ('"' + t + '"') if t else ""


def bang_tom_tat(muc, so_ban=3, rows=None):
    """Mỗi mục có thay đổi một dòng: giá trị chính ở từng bản và loại thay đổi."""
    K = ("ban_goc", "lan_1", "lan_2")[:so_ban]
    ra = []
    for m in muc:
        if not m["thay_doi"]:
            continue
        sc = so_chinh(m, so_ban)
        o = []
        for i, k in enumerate(K):
            van = m[k]
            if van is None:
                o.append("(không có)")
            elif i >= 1 and van == m[K[0]]:
                o.append("như bản gốc" if so_ban == 3 else "như bản 1")
            elif i >= 2 and van == m[K[1]]:
                o.append("như lần 1")
            else:
                ds = sc[i]
                if not ds:
                    hs = {r["id"]: r for r in (rows or [])}
                    o.append(trich_chu([hs[x] for x in m["hang"] if x in hs], i) or "(chữ đổi, số không đổi)")
                elif len(ds) > 5:
                    o.append(", ".join(ds[:5]) + f" (+{len(ds) - 5} số khác)")
                else:
                    o.append(", ".join(ds))
        ra.append({"id": m["id"], "khoa": m["khoa"], "nhan_ngan": m["nhan_ngan"], "tieu_de": m["tieu_de_ngan"], "dieu": m["dieu"], "gia_tri": o, "loai": m["nhan"], "qua_lai": m["qua_lai"], "doi_so_dieu": m["doi_so_dieu"]})
    return ra


def dong_bang_tom_tat(d):
    """Một dòng bảng Markdown: cột đầu là số điều thật; không có số thứ tự nội bộ. Dấu | trong chữ hợp đồng (hàng bảng) đổi thành /."""
    cac = [d["nhan_ngan"], d["tieu_de"], " → ".join(d["gia_tri"]), d["loai"] + (" (CHÚ Ý: sửa rồi sửa lại)" if d["qua_lai"] else "")]
    return "| " + " | ".join(x.replace("|", "/") for x in cac) + " |"


def bang_md(kq, nh):
    cot = "Điều" if kq["che_do"] == "dieu" else "Đoạn"
    L = [f"| {cot} | Nội dung | " + " → ".join(nh) + " (số liệu chính) | Loại thay đổi |", "|---|---|---|---|"]
    return L + [dong_bang_tom_tat(d) for d in kq["bang_tom_tat"]]


def dong_hien(kq, m):
    """Các dòng đoạn của một mục cần hiện trong báo cáo: dòng tiêu đề (làm mốc) và mọi dòng có đổi."""
    hs = {r["id"]: r for r in kq["hang"]}
    out = [hs[i] for i in m["hang"] if hs[i]["thay_doi"] or hs[i].get("la_tieu_de")]
    return out


# ---------------------------------------------------------------- báo cáo chữ
def NHAN_HIEN_THEO(kq):
    return dict(NHAN) if kq.get("so_ban", 3) == 3 else dict(NHAN, **NHAN_HAI_BAN)


def md_diff(ct):
    s = ""
    for loai, t in ct:
        if loai == "giu":
            s += t
        elif loai == "bo":
            s += f"[-{t.strip()}-]" + (" " if t.endswith(" ") else "")
        else:
            s += f"{{+{t.strip()}+}}" + (" " if t.endswith(" ") else "")
    return s


def dong_md(r, k):
    """Chữ của một đoạn ở bản k (0 gốc, 1 lần 1, 2 lần 2), có đánh dấu chỗ bỏ/thêm so với bản trước."""
    van = (r["ban_goc"], r["lan_1"], r["lan_2"])[k]
    if van is None:
        if k == 0 or (r["ban_goc"] is None and r["lan_1"] is None):
            return "(không có)"
        return "(bỏ)" if (r["ban_goc"] if k == 1 else r["lan_1"]) is not None else "(không có)"
    if k == 1 and r["ban_goc"] is not None and r["chi_tiet_goc_lan_1"]:
        return md_diff(r["chi_tiet_goc_lan_1"])
    if k == 2 and r["lan_1"] is not None and r["chi_tiet_lan_1_lan_2"]:
        return md_diff(r["chi_tiet_lan_1_lan_2"])
    return van


def viet_md(kq, path):
    ten = kq["phien_ban"]
    dv = kq["don_vi"]
    hai = kq.get("so_ban", 3) == 2
    nh = ("Bản 1", "Bản 2") if hai else ("Bản gốc", "Lần 1", "Lần 2")
    L = ["# So sánh hai bản hợp đồng" if hai else "# So sánh ba bản hợp đồng", ""]
    L += [f"Bản 1: {ten[0]}", f"Bản 2: {ten[1]}", ""] if hai else [f"Bản gốc (mình gửi): {ten[0]}", f"Khách sửa lần 1: {ten[1]}", f"Khách sửa lần 2: {ten[2]}", ""]
    if kq["tong_thay_doi"] == 0:
        L += [f"KẾT LUẬN: máy không thấy chỗ nào khác về chữ giữa {'hai bản' if hai else 'ba bản'}. Đây là so chữ bằng chương trình; "
              "số liệu quan trọng vẫn nên đối chiếu bằng mắt.", ""]
    L += [kq["cau_tong_quat"]]
    if not hai:
        L += [f"Chỗ khách sửa rồi sửa lại (quay lại hoặc đổi qua đổi lại): {kq['tong_qua_lai']} {dv}."]
    L += [""]
    if kq["che_do"] == "dieu":
        L += ["Ghép theo số điều: mỗi điều là một mục, tiêu đề điều và các đoạn của điều nằm chung. "
              f"Trong các điều có đổi, {kq['tong_doan_thay_doi']} trên {kq['tong_hang']} đoạn có đổi.", ""]
    for ma, n in sorted(kq["dem_mau"].items(), key=lambda x: -x[1]):
        if ma != "giu":
            L.append(f"- {NHAN_HIEN_THEO(kq)[ma]}: {n} {dv}")
    if kq["bang_tom_tat"]:
        L += ["", "## Bảng tóm tắt", "", "Chép nguyên bảng này vào câu trả lời cho người dùng (đủ mọi dòng, cột đầu là số điều thật, không tự kể theo trí nhớ).", ""] + bang_md(kq, nh)
    for i, t in enumerate(kq["theo_doi_thay_doi"]):
        if t and ten[i]:
            L += ["", f"Lưu ý: {ten[i]} có theo dõi thay đổi của Word ({t} chỗ). So sánh dùng nội dung sau khi chấp nhận hết."]
    for i, c in enumerate(kq["chu_thich"]):
        if c and ten[i]:
            L += ["", f"Chú thích (comment) trong {ten[i]}, cần đọc kỹ:"] + [f"- {x}" for x in c]
    L += ["", "Chú giải: [-chữ bị bỏ-]  {+chữ thêm vào+}. " + ("Phần Bản 2 so với Bản 1." if hai else "Phần Lần 1 so với bản gốc, phần Lần 2 so với Lần 1."),
          "Đây là so sánh tự động bằng chương trình, không phải tư vấn pháp lý.", ""]
    nhom_dau = None
    for m in kq["muc"]:
        if not m["thay_doi"]:
            continue
        dong = dong_hien(kq, m)
        if kq["che_do"] == "doan":
            if m["dieu"] != nhom_dau:
                L += [f"## {m['dieu']}", ""]
                nhom_dau = m["dieu"]
            r = dong[0]
            L.append(f"### {m['nhan_ngan']}. {m['nhan']}" + (" (CHÚ Ý: sửa rồi sửa lại)" if m["qua_lai"] else ""))
            for k, nhan_p in enumerate(nh):
                L.append(f"{nhan_p}: " + dong_md(r, k))
        else:
            L.append(f"## {m['dieu']}" + (f" ({m['nhan_ngan'].split(' (', 1)[1].rstrip(')')})" if m["doi_so_dieu"] else ""))
            L.append(f"Loại: {m['nhan']}" + (" (CHÚ Ý: sửa rồi sửa lại)" if m["qua_lai"] else ""))
            sd = m["so_dieu"]
            if m["doi_so_dieu"]:
                L.append("Đổi số điều: " + "; ".join(f"{n} {x if x else '-'}" for n, x in zip(("bản gốc", "lần 1", "lần 2"), sd)) +
                         ". Kiểm lại các chỗ khác trong hợp đồng viện dẫn tới điều này.")
            L.append("")
            for k, nhan in enumerate(nh):
                L.append(f"{nhan}:")
                co = False
                for r in dong:
                    d = dong_md(r, k)
                    if d in ("(không có)", "(bỏ)") and r.get("la_tieu_de"):
                        continue
                    L.append("- " + d)
                    co = True
                if not co:
                    L.append("- (không có điều này)")
            ko_doi = m["so_doan"] - len([r for r in dong if not r.get("la_tieu_de")]) - (1 if any(r.get("la_tieu_de") for r in dong) else 0)
            if ko_doi > 0:
                L.append(f"(còn {ko_doi} đoạn khác trong điều này không đổi)")
            so = m["so"]
            ks = (("bản 1", "ban_goc"), ("bản 2", "lan_1")) if kq.get("so_ban", 3) == 2 else (("gốc", "ban_goc"), ("lần 1", "lan_1"), ("lần 2", "lan_2"))
            if any(so[a] != so[b] for (_, a), (_, b) in zip(ks, ks[1:])):
                L.append("Số liệu qua các bản: " + "; ".join(f"{n} {', '.join(so[k]) or '-'}" for n, k in ks))
        L.append("")
    Path(path).write_text("\n".join(L), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="So ba bản hợp đồng theo từng điều khoản (hoặc hai bản nếu bỏ --v2)")
    ap.add_argument("--v0", required=True, help="bản mình gửi (so hai bản: bản thứ nhất)")
    ap.add_argument("--v1", required=True, help="bản khách sửa lần 1 (so hai bản: bản thứ hai)")
    ap.add_argument("--v2", help="bản khách sửa lần 2. Bỏ đi thì so HAI bản v0 và v1, ghi so-sanh-2-ban.*")
    ap.add_argument("--ra", default="ket-qua")
    ap.add_argument("--word", action="store_true", help="ghi thêm so-sanh-3-ban.docx (bảng tô màu theo vòng sửa; chỉ khi so ba bản)")
    a = ap.parse_args()
    hai = a.v2 is None
    tep = [a.v0, a.v1] if hai else [a.v0, a.v1, a.v2]
    V, infos = [], []
    for t in tep:
        try:
            khoi, info = D.doc_van_ban(t)
        except D.LoiDocTep as e:
            print("LỖI: " + str(e))
            if e.ma == 3 and e.trang_thieu:
                C.in_buoc_tiep(C.lenh("chuan_bi_anh_quet.py", t, "--ra", a.ra, "--trang", ",".join(map(str, e.trang_thieu))))
            sys.exit(e.ma)
        if not khoi:
            loi(f"{t} không có chữ nào. Kiểm lại tệp.")
        V.append(khoi)
        infos.append(info)
    if hai:
        V.append([dict(b) for b in V[1]])
        infos.append(infos[1])
    ten = [Path(t).name for t in tep]
    kq = tao_ket_qua(V, ten, infos, so_ban=2 if hai else 3)
    ra = Path(a.ra)
    ra.mkdir(parents=True, exist_ok=True)
    tien = "so-sanh-2-ban" if hai else "so-sanh-3-ban"
    C.ghi_json(ra / f"{tien}.json", kq)
    viet_md(kq, ra / f"{tien}.md")
    dv = kq["don_vi"]
    if hai:
        print(f"Hai bản có {kq['so_doan'][0]} và {kq['so_doan'][1]} đoạn. Ghép theo {dv}.")
        if kq["tong_thay_doi"] == 0:
            print("KẾT LUẬN: máy không thấy chỗ nào khác về chữ giữa hai bản.")
        else:
            print(f"KẾT LUẬN: hai bản khác nhau ở {kq['tong_thay_doi']} {dv}.")
    else:
        print(f"Ba bản có {kq['so_doan'][0]}, {kq['so_doan'][1]}, {kq['so_doan'][2]} đoạn. Ghép theo {dv}.")
        if kq["tong_thay_doi"] == 0:
            print("KẾT LUẬN: máy không thấy chỗ nào khác về chữ giữa ba bản.")
    print(kq["cau_tong_quat"])
    for ma, n in sorted(kq["dem_mau"].items(), key=lambda x: -x[1]):
        if ma != "giu":
            print(f"  {NHAN_HIEN_THEO(kq)[ma]}: {n}")
    if not hai:
        print(f"Chỗ khách sửa rồi sửa lại: {kq['tong_qua_lai']} {dv}")
    if kq["bang_tom_tat"]:
        print("")
        print("Chép nguyên bảng này vào câu trả lời cho người dùng (đủ mọi dòng, cột đầu là số điều thật, không tự kể theo trí nhớ):")
        print("")
        nh = ("Bản 1", "Bản 2") if hai else ("Bản gốc", "Lần 1", "Lần 2")
        for dong in bang_md(kq, nh):
            print(dong)
        print("")
    out = [ra / f"{tien}.json", ra / f"{tien}.md"]
    if a.word:
        if hai:
            print("(--word chỉ dùng khi so ba bản; so hai bản chỉ ghi .json và .md)")
        else:
            import bao_cao_word as BC
            w = ra / "so-sanh-3-ban.docx"
            BC.ghi_so_sanh_rieng(kq, w)
            out.append(w)
    print("FILE RA:", " | ".join(str(x) for x in out))
    if hai:
        print("Máy chỉ so CHỮ của hai bản. Không nói được ảnh có chữ ký, con dấu hay bị chỉnh sửa; số liệu quan trọng vẫn đối chiếu bằng mắt.")
    else:
        C.in_buoc_tiep(C.lenh("checklist_hd.py", "--loai", "<loại hợp đồng: xem --cac-loai>", "--hop-dong", a.v2, "--so-sanh-3", ra / "so-sanh-3-ban.json",
                              "--ben-minh", "<Bên A hoặc Bên B>", "--ra", a.ra),
                       "(--loai: chạy checklist_hd.py --cac-loai để xem 6 loại, chọn loại gần nhất)")


if __name__ == "__main__":
    main()
