# -*- coding: utf-8 -*-
"""Text checks shared by build / check-text / check-video.
Blocking rules (content rules the user chose), soft checks (unknown Vietnamese syllables, numbers to confirm, basic English typos)."""
import re
from pathlib import Path

import chung
from chung import _

HERE = Path(__file__).resolve().parent

# (regex, message vi, message en)
RULES = {
    "mac-dinh": [
        (r"(?<!\d)(?:\+?84|0)[\s.\-]?\d{2,3}[\s.\-]?\d{3}[\s.\-]?\d{3,4}(?!\d)", "có vẻ là số điện thoại", "looks like a phone number"),
        (r"[\w.+-]+@[\w-]+\.[\w.]+", "có email", "contains an email address"),
        (r"https?://|www\.", "có đường dẫn web", "contains a web address"),
    ],
    "noi-that": [
        (r"\bgiá\b|\d\s?(?:đồng|vnđ|đ|k|tr|triệu|nghìn|ngàn)\b|\bvnđ\b", "nói về giá", "mentions a price"),
        (r"%|phần trăm|\bgiảm\b|khuyến mãi|ưu đãi|\bsale\b|discount", "có % hoặc khuyến mãi", "mentions a percentage or a promotion"),
        (r"miễn phí|\bfree\b|complimentary", "chữ miễn phí/free về sản phẩm", "says free about the product"),
        (r"trả góp|installment|financing|\bloan\b", "nói về trả góp", "mentions installments"),
        (r"phong thủy|phong thuỷ|feng\s?shui", "nói phong thuỷ", "mentions feng shui"),
        (r"bàn thờ|ban thờ|tủ thờ|đồ thờ|altar|shrine", "đồ thờ", "religious altar furniture"),
        (r"\bprice\b|\bcost\b|\$\s?\d|\bUSD\b|\bdollars?\b", "nói về giá", "mentions a price"),
    ],
    "kol": [
        (r"\bAI\b|artificial intelligence|trí tuệ nhân tạo", "chữ AI trên hình (luật video KOL ảo)", "the word AI on screen (virtual-host rule)"),
    ],
    "kenh-ai": [
        (r"mua (?:bán|lại) tài khoản|bán lại|nâng cấp rẻ|tài khoản rẻ|resell|buy (?:an )?account|cheap account|student account|official price", "mua bán tài khoản / nâng cấp rẻ", "buying/selling accounts or cheap upgrades"),
    ],
}
SOFT_ONLY = {"kol"}      # these only warn on burned-in text (not blocking)


def rules_for(profiles, du_an=None):
    ds = [r for p in ["mac-dinh"] + list(profiles or []) for r in RULES.get(p, [])]
    if du_an:
        for nm in ("luat-noi-dung.txt", "content-rules.txt"):
            f = Path(du_an) / nm
            if f.exists():
                for ln in f.read_text(encoding="utf-8").splitlines():
                    ln = ln.split("#")[0].strip()
                    if ln:
                        ds.append((ln, "luật riêng của bạn", "your own rule"))
    return ds


LOANWORDS = ["sofa", "tivi", "wifi", "video", "clip", "app", "online", "email", "tv", "led", "usb", "pdf", "logo", "mp", "ok", "kg", "km", "cm", "mm", "ml"]
_syl = None


def _allow(du_an):
    if not du_an:
        return set()
    for nm in ("tu-cho-phep.txt", "allowed-words.txt"):
        f = Path(du_an) / nm
        if f.exists():
            return {x.strip().lower() for x in f.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")}
    return set()


def syllables():
    global _syl
    if _syl is None:
        _syl = set()
        for d in (HERE.parent / "data", HERE / "data", HERE.parent.parent.parent / "data"):
            f = d / "am-tiet-vi.txt"
            if f.exists():
                _syl = {x.strip().lower() for x in f.read_text(encoding="utf-8").splitlines() if x.strip()}
                break
    return _syl


UNITS = r"(?:km|kg|mg|cm|mm|m|ml|l|s|giây|phút|giờ|ngày|tuần|tháng|năm|bpm|kcal|cái|bộ|người|sec|seconds?|minutes?|hours?|days?|weeks?|months?|years?|inches|inch|feet|ft|lb|lbs)"


def check(items, lang, profiles=(), du_an=None, burned=True):
    """items: list of (where, text). Returns dict(block=[...], warn=[...], ask=[...]).
    block: breaks a content rule (stop). warn: probably a typo. ask: confirm with the user (numbers, names)."""
    out = {"block": [], "warn": [], "ask": []}
    rules = rules_for(profiles, du_an)
    syl = syllables() if lang == "vi" else set()
    seen_unknown = set()
    allow = set(LOANWORDS) | _allow(du_an)
    for where, text in items:
        t = text or ""
        for rx, mv, me in rules:
            m = re.search(rx, t, re.I)
            if m:
                prof_soft = False
                for p in profiles or []:
                    if p in SOFT_ONLY and (rx, mv, me) in RULES.get(p, []):
                        prof_soft = True
                msg = "%s: «%s» -> %s" % (where, m.group(0), me if chung.LANG == "en" else mv)
                (out["warn"] if prof_soft else out["block"]).append(msg)
        plain = chung._RE_STAR_CHARS.sub("", t)
        for why in chung.md_loi(t):
            out["warn"].append(_("%s: %s (máy tự làm sạch khi dựng, nhưng nên sửa trong kế hoạch)", "%s: %s (the machine cleans it when building, but fix it in the plan)") % (where, why))
        if "  " in plain:
            out["warn"].append(_("%s: có hai dấu cách liền nhau", "%s: double space") % where)
        if re.search(r"[,.;:!?](?=[A-Za-zÀ-ỹ])", plain):
            out["warn"].append(_("%s: thiếu dấu cách sau dấu câu", "%s: missing space after punctuation") % where)
        if re.search(r"\b(\w+)\s+\1\b", plain, re.I) and lang == "en":
            out["warn"].append(_("%s: lặp từ", "%s: repeated word") % where)
        for m in re.finditer(r"\d+(?:[.,]\d+)?\s*%?\s*" + UNITS + r"?", plain, re.I):
            if re.search(r"\d", m.group(0)):
                out["ask"].append(_("%s: số liệu «%s», xác nhận đúng", "%s: figure «%s», confirm it is right") % (where, m.group(0).strip()))
        if lang == "vi" and syl:
            for w in re.findall(r"[^\W\d_]+", plain.lower()):
                if w not in syl and w not in allow and w not in seen_unknown:
                    seen_unknown.add(w)
                    out["ask"].append(_("%s: từ lạ «%s» (sai chính tả hay tên riêng/từ mượn? Nếu đúng, thêm vào tu-cho-phep.txt)", "%s: unusual word «%s» (typo, or a name/loanword? If it is right, add it to allowed-words.txt)") % (where, w))
    return out


def in_ket_qua(r, ten=""):
    for k, nhan in (("block", _("CẤM (phải sửa)", "BLOCKING (must fix)")), ("warn", _("NGHI SAI", "SUSPECT")), ("ask", _("HỎI NGƯỜI DÙNG", "ASK THE USER"))):
        if r[k]:
            print("  %s (%d):" % (nhan, len(r[k])))
            for x in r[k][:60]:
                print("    - " + x)
