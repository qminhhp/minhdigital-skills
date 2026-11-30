#!/usr/bin/env python3
"""nho: tìm lại các phiên làm việc Claude Code cũ.

Lập chỉ mục toàn văn các bản ghi phiên (~/.claude/projects/*/*.jsonl) vào một
file SQLite (FTS5) trên máy của bạn, rồi tìm bằng từ khoá, kể cả gõ không dấu.
Chỉ dùng thư viện chuẩn của Python 3.10+. Chạy được trên Mac, Linux, Windows.

Lệnh:
  nho.py nap                             nạp thêm phần mới vào chỉ mục
  nho.py tim <từ khoá...> [lọc]          tìm (tự nạp phần mới trước)
  nho.py xem <id> [--day-du N]           dòng thời gian một phiên
  nho.py gan-day [--so 20]               các phiên gần đây
  nho.py xoa-chi-muc                     xoá toàn bộ chỉ mục (không động vào bản ghi gốc)
  nho.py hook <Stop|SessionEnd>          tuỳ chọn: để hook gọi, đọc JSON ở stdin

Biến môi trường (tuỳ chọn):
  NHO_DIR        thư mục chứa chỉ mục (mặc định ~/.nho)
  NHO_PROJECTS   thư mục bản ghi phiên (mặc định ~/.claude/projects)
  NHO_BO_LOAI    các loại đoạn KHÔNG lưu, cách nhau dấu phẩy: ket_qua,lenh,tra_loi,file
                 (ví dụ NHO_BO_LOAI=ket_qua,lenh để không lưu kết quả và lệnh có thể chứa mật khẩu)
"""
import argparse
import datetime as dt
import json
import os
import sqlite3
import sys
from pathlib import Path

NHO_DIR = Path(os.environ.get("NHO_DIR", Path.home() / ".nho"))
PROJECTS = Path(os.environ.get("NHO_PROJECTS", Path.home() / ".claude" / "projects"))
DB_PATH = NHO_DIR / "nho.db"
BO_LOAI = {x.strip() for x in os.environ.get("NHO_BO_LOAI", "").split(",") if x.strip()}

# Gioi han ky tu moi loai doan (prompt khong cat)
CAT = {"ket_qua": 2000, "tra_loi": 8000, "lenh": 2000, "file": 500}
TOOL_FILE = {"Edit", "Write", "Read", "NotebookEdit"}
# Noi dung "user" do he thong chen, khong phai nguoi go
KHONG_PHAI_PROMPT = ("<task-notification>", "<local-command-stdout>", "<local-command-stderr>",
                     "<system-reminder>", "<bash-input>", "<bash-stdout>", "<bash-stderr>")

SCHEMA = """
CREATE TABLE IF NOT EXISTS phien (
  id TEXT PRIMARY KEY,
  file TEXT NOT NULL,
  du_an TEXT,
  cha TEXT,
  bat_dau TEXT, ket_thuc TEXT,
  so_prompt INTEGER DEFAULT 0,
  tieu_de TEXT,
  offset_da_doc INTEGER DEFAULT 0,
  dong_da_doc INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS doan (
  id INTEGER PRIMARY KEY,
  phien TEXT NOT NULL,
  thu_tu INTEGER,
  luc TEXT,
  loai TEXT,
  file TEXT,
  noi_dung TEXT
);
CREATE INDEX IF NOT EXISTS doan_phien ON doan(phien, thu_tu);
CREATE VIEW IF NOT EXISTS doan_v AS
  SELECT id, noi_dung, replace(replace(noi_dung,'đ','d'),'Đ','D') AS khong_dau FROM doan;
CREATE VIRTUAL TABLE IF NOT EXISTS doan_fts USING fts5(
  noi_dung, khong_dau, content='doan_v', content_rowid='id',
  tokenize='unicode61 remove_diacritics 2'
);
CREATE TRIGGER IF NOT EXISTS doan_ai AFTER INSERT ON doan BEGIN
  INSERT INTO doan_fts(rowid, noi_dung, khong_dau)
    VALUES (new.id, new.noi_dung, replace(replace(new.noi_dung,'đ','d'),'Đ','D'));
END;
CREATE TRIGGER IF NOT EXISTS doan_ad AFTER DELETE ON doan BEGIN
  INSERT INTO doan_fts(doan_fts, rowid, noi_dung, khong_dau)
    VALUES ('delete', old.id, old.noi_dung, replace(replace(old.noi_dung,'đ','d'),'Đ','D'));
END;
"""


def mo_db(duong_dan=None):
    duong_dan = duong_dan or DB_PATH
    if str(duong_dan) != ":memory:":
        Path(duong_dan).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(duong_dan))
    con.row_factory = sqlite3.Row
    try:
        con.executescript(SCHEMA)
    except sqlite3.OperationalError as e:
        sys.exit(f"Bản Python này không có SQLite FTS5 ({e}). Cài Python 3.10+ từ python.org.")
    return con


def _cat(loai, s):
    n = CAT.get(loai)
    return s if not n or len(s) <= n else s[:n]


def _text_cua(content):
    """Ghep text tu content dang chuoi hoac list block."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return ""


def phan_tich_dong(d):
    """Mot dong jsonl -> ([doan], meta). Doan: loai, file, noi_dung, luc."""
    meta = {"cwd": d.get("cwd"), "tieu_de": None, "la_prompt": False, "luc": d.get("timestamp")}
    loai_dong = d.get("type")
    luc = d.get("timestamp")
    doans = []
    if loai_dong == "ai-title":
        meta["tieu_de"] = d.get("aiTitle")
        return doans, meta
    if loai_dong == "attachment":
        a = d.get("attachment") or {}
        if a.get("type") == "queued_command":  # nguoi dung gui them giua luot
            t = _text_cua(a.get("prompt")).strip()
            if t and not t.startswith(KHONG_PHAI_PROMPT):
                meta["la_prompt"] = True
                doans.append({"loai": "prompt", "file": None, "noi_dung": t, "luc": luc})
        return doans, meta
    if loai_dong not in ("user", "assistant") or d.get("isMeta"):
        return doans, meta
    content = (d.get("message") or {}).get("content")
    if loai_dong == "user":
        if isinstance(content, str):
            if content.lstrip().startswith(KHONG_PHAI_PROMPT):
                doans.append({"loai": "ket_qua", "file": None, "noi_dung": _cat("ket_qua", content), "luc": luc})
            else:
                meta["la_prompt"] = True
                doans.append({"loai": "prompt", "file": None, "noi_dung": content, "luc": luc})
        elif isinstance(content, list):
            for b in content:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    t = _text_cua(b.get("content"))
                    if t:
                        doans.append({"loai": "ket_qua", "file": None, "noi_dung": _cat("ket_qua", t), "luc": luc})
            t = _text_cua(content).strip()
            if t:
                if t.startswith(KHONG_PHAI_PROMPT):
                    doans.append({"loai": "ket_qua", "file": None, "noi_dung": _cat("ket_qua", t), "luc": luc})
                else:
                    meta["la_prompt"] = True
                    doans.append({"loai": "prompt", "file": None, "noi_dung": t, "luc": luc})
        return doans, meta
    # assistant
    if isinstance(content, str):
        content = [{"type": "text", "text": content}]
    for b in content or []:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "text" and b.get("text", "").strip():
            doans.append({"loai": "tra_loi", "file": None, "noi_dung": _cat("tra_loi", b["text"]), "luc": luc})
        elif b.get("type") == "tool_use":
            ten = b.get("name", "")
            inp = b.get("input") or {}
            if ten == "Bash":
                nd = (inp.get("description", "") + "\n" + inp.get("command", "")).strip()
                doans.append({"loai": "lenh", "file": None, "noi_dung": _cat("lenh", nd), "luc": luc})
            elif ten in TOOL_FILE:
                fp = inp.get("file_path") or inp.get("notebook_path")
                nd = f"{ten} {fp}"
                if ten == "Edit" and inp.get("old_string"):
                    nd += "\n" + inp["old_string"][:300]
                doans.append({"loai": "file", "file": fp, "noi_dung": _cat("file", nd), "luc": luc})
            else:
                nd = ten + " " + json.dumps(inp, ensure_ascii=False)[:500]
                doans.append({"loai": "lenh", "file": None, "noi_dung": _cat("lenh", nd), "luc": luc})
    return doans, meta


def _phien_theo_file(con, path):
    return con.execute("select * from phien where file=?", (str(path),)).fetchone()


def nap_phien(con, path, cha=None):
    """Nap phan moi cua mot ban ghi phien. Tra {'phien', 'doan_moi'}."""
    path = Path(path)
    row = _phien_theo_file(con, path)
    size = path.stat().st_size
    offset = row["offset_da_doc"] if row else 0
    dong_so = row["dong_da_doc"] if row else 0
    pid = row["id"] if row else None
    if row and size < offset:  # file bi ghi lai tu dau
        con.execute("delete from doan where phien=?", (pid,))
        con.execute("update phien set so_prompt=0, offset_da_doc=0, dong_da_doc=0, bat_dau=NULL, ket_thuc=NULL where id=?", (pid,))
        offset, dong_so = 0, 0
        row = _phien_theo_file(con, path)
    meta = {"cwd": row["du_an"] if row else None, "tieu_de": row["tieu_de"] if row else None,
            "bat_dau": row["bat_dau"] if row else None, "ket_thuc": row["ket_thuc"] if row else None,
            "so_prompt": row["so_prompt"] if row else 0}
    if cha and not pid:
        pid = f"{cha}:{path.stem}"
    moi = []
    with open(path, "rb") as f:
        f.seek(offset)
        for raw in f:
            offset += len(raw)
            dong_so += 1
            try:
                d = json.loads(raw.decode("utf-8", "replace"))
            except Exception:
                continue
            if not isinstance(d, dict):
                continue
            if not pid and d.get("sessionId"):
                pid = d["sessionId"]
            doans, m = phan_tich_dong(d)
            meta["cwd"] = meta["cwd"] or m["cwd"]
            if m["tieu_de"]:
                meta["tieu_de"] = m["tieu_de"]
            if m["luc"] and (doans or m["la_prompt"]):
                meta["bat_dau"] = meta["bat_dau"] or m["luc"]
                meta["ket_thuc"] = m["luc"]
            if m["la_prompt"]:
                meta["so_prompt"] += 1
            for x in doans:
                if x["loai"] not in BO_LOAI:
                    moi.append((dong_so, x))
    if not pid:
        pid = path.stem
    if not meta["tieu_de"]:
        for _, x in moi:
            if x["loai"] == "prompt" and not x["noi_dung"].lstrip().startswith("<"):
                meta["tieu_de"] = x["noi_dung"].strip().replace("\n", " ")[:100]
                break
    con.execute("""insert into phien(id,file,du_an,cha,bat_dau,ket_thuc,so_prompt,tieu_de,offset_da_doc,dong_da_doc)
                   values(?,?,?,?,?,?,?,?,?,?)
                   on conflict(id) do update set du_an=excluded.du_an, cha=excluded.cha,
                     bat_dau=excluded.bat_dau, ket_thuc=excluded.ket_thuc, so_prompt=excluded.so_prompt,
                     tieu_de=excluded.tieu_de, offset_da_doc=excluded.offset_da_doc, dong_da_doc=excluded.dong_da_doc""",
                (pid, str(path), meta["cwd"], cha, meta["bat_dau"], meta["ket_thuc"],
                 meta["so_prompt"], meta["tieu_de"], offset, dong_so))
    con.executemany("insert into doan(phien,thu_tu,luc,loai,file,noi_dung) values(?,?,?,?,?,?)",
                    [(pid, t, x["luc"], x["loai"], x["file"], x["noi_dung"]) for t, x in moi])
    con.commit()
    return {"phien": pid, "doan_moi": len(moi)}


def nap_tat_ca(con, projects=None):
    """Quet thu muc ban ghi phien. Chay lai chi nap phan moi. Tra so phien va so doan moi."""
    projects = Path(projects or PROJECTS)
    kq = {"phien": 0, "doan": 0}
    if not projects.is_dir():
        return kq
    for du_an in sorted(projects.iterdir()):
        if not du_an.is_dir():
            continue
        for f in sorted(du_an.glob("*.jsonl")):
            r = nap_phien(con, f)
            kq["phien"] += 1
            kq["doan"] += r["doan_moi"]
            for s in sorted((du_an / f.stem / "subagents").glob("*.jsonl")):
                r2 = nap_phien(con, s, cha=r["phien"])
                kq["phien"] += 1
                kq["doan"] += r2["doan_moi"]
    return kq


def gio_dia_phuong(iso, dinh_dang="%d/%m/%Y %H:%M"):
    """ISO UTC ('...Z') -> chuoi gio dia phuong cua may. Rong -> ''."""
    if not iso:
        return ""
    try:
        t = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return t.astimezone().strftime(dinh_dang)
    except Exception:
        return iso[:16]


def ten_du_an(cwd):
    if not cwd:
        return "?"
    p = Path(cwd)
    return p.name or str(p)


def xay_truy_van(tu):
    """Danh sach tu -> bieu thuc FTS5: moi tu/cum trong ngoac kep, AND ngam."""
    ra = []
    for t in tu:
        t = t.strip()
        if not t:
            continue
        if len(t) > 1 and t[0] == '"' and t[-1] == '"':
            t = t[1:-1]
        ra.append('"' + t.replace('"', '""') + '"')
    return " ".join(ra)


def _dieu_kien(du_an, tu_ngay, den_ngay, loai):
    sql, thams = [], []
    if du_an:
        sql.append("p.du_an like ?")
        thams.append(f"%{du_an}%")
    if tu_ngay:
        sql.append("substr(coalesce(d.luc, p.ket_thuc, ''),1,10) >= ?")
        thams.append(tu_ngay)
    if den_ngay:
        sql.append("substr(coalesce(d.luc, p.ket_thuc, ''),1,10) <= ?")
        thams.append(den_ngay)
    if loai:
        sql.append("d.loai = ?")
        thams.append(loai)
    return (" and " + " and ".join(sql) if sql else ""), thams


def tim(con, tu, du_an=None, tu_ngay=None, den_ngay=None, loai=None, so=10):
    """Tim toan van, gom theo phien, in bang gon."""
    q = xay_truy_van(tu)
    if not q:
        return "Cần từ khoá."
    dk, thams = _dieu_kien(du_an, tu_ngay, den_ngay, loai)
    rows = con.execute(f"""
        select d.phien, d.thu_tu, d.loai, d.file, d.luc,
               snippet(doan_fts, 0, '[', ']', '...', 24) as sn, bm25(doan_fts) as diem
        from doan_fts join doan d on d.id = doan_fts.rowid join phien p on p.id = d.phien
        where doan_fts match ?{dk}
        order by diem limit 600""", [q] + thams).fetchall()
    if not rows:
        return f"Không thấy: {q}"
    nhom = {}
    for r in rows:
        nhom.setdefault(r["phien"], []).append(r)
    ra = [f"# nho tìm: {q} — {len(nhom)} phiên, {len(rows)} đoạn"]
    for pid in list(nhom)[:so]:
        p = con.execute("select * from phien where id=?", (pid,)).fetchone()
        ra.append(f"\n## {pid[:8]} | {gio_dia_phuong(p['ket_thuc'])} | {ten_du_an(p['du_an'])} | {p['tieu_de'] or ''}")
        for r in nhom[pid][:2]:
            sn = r["sn"].replace("\n", " ").strip()[:220]
            ra.append(f"   [{r['loai']} #{r['thu_tu']}] {sn}")
        files = [x[0] for x in con.execute(
            "select distinct file from doan where phien=? and file is not null and loai='file' limit 5", (pid,))]
        if files:
            ra.append("   file: " + ", ".join(Path(f).name for f in files))
    if len(nhom) > so:
        ra.append(f"\n… còn {len(nhom) - so} phiên, thêm --so hoặc lọc --du-an/--tu.")
    return "\n".join(ra)


def _tim_phien(con, khoa):
    r = con.execute("select * from phien where id=?", (khoa,)).fetchone()
    if r:
        return r
    return con.execute("select * from phien where id like ? order by cha is not null, ket_thuc desc limit 1",
                       (khoa + "%",)).fetchone()


def _doc_dong_jsonl(path, thu_tu):
    with open(path, "rb") as f:
        for i, raw in enumerate(f, 1):
            if i == thu_tu:
                return raw.decode("utf-8", "replace")
    return None


def xem(con, khoa, day_du=None):
    """Dong thoi gian gon cua mot phien; --day-du N in nguyen van dong N cua jsonl."""
    p = _tim_phien(con, khoa)
    if not p:
        return f"Không thấy phiên: {khoa}"
    if day_du:
        raw = _doc_dong_jsonl(p["file"], int(day_du))
        if raw is None:
            return f"Không có dòng #{day_du} trong {p['file']}"
        try:
            d = json.loads(raw)
            msg = d.get("message", d)
            return json.dumps(msg, ensure_ascii=False, indent=1)[:20000]
        except Exception:
            return raw[:20000]
    ra = [f"# {p['id']} | {ten_du_an(p['du_an'])} | {gio_dia_phuong(p['bat_dau'])} -> {gio_dia_phuong(p['ket_thuc'])} | {p['so_prompt']} lời nhắc",
          f"Tiêu đề: {p['tieu_de'] or ''}", f"File: {p['file']}", ""]
    for d in con.execute("select thu_tu, luc, loai, file, noi_dung from doan where phien=? and loai != 'ket_qua' order by thu_tu", (p["id"],)):
        nd = d["noi_dung"].strip()
        if d["loai"] == "prompt":
            nd = nd.replace("\n", " ")[:300]
        elif d["loai"] == "lenh":
            nd = nd.splitlines()[0][:160]
        elif d["loai"] == "tra_loi":
            nd = nd.replace("\n", " ")[:200]
        elif d["loai"] == "file":
            nd = nd.splitlines()[0]
        ra.append(f"#{d['thu_tu']} {gio_dia_phuong(d['luc'], '%H:%M')} {d['loai']:7} {nd}")
    return "\n".join(ra)


def gan_day(con, so=20):
    rows = con.execute("""select * from phien where cha is null and so_prompt >= 1
                          order by ket_thuc desc limit ?""", (so,)).fetchall()
    if not rows:
        return "Chưa có phiên nào trong chỉ mục."
    ra = [f"# {len(rows)} phiên gần đây"]
    for p in rows:
        ra.append(f"{p['id'][:8]} | {gio_dia_phuong(p['ket_thuc'], '%d/%m %H:%M')} | {ten_du_an(p['du_an'])} | {(p['tieu_de'] or '')[:100]}")
    return "\n".join(ra)


def xoa_chi_muc():
    n = 0
    for ten in ("nho.db", "nho.db-wal", "nho.db-shm", "nho.db-journal"):
        f = NHO_DIR / ten
        if f.exists():
            f.unlink()
            n += 1
    return f"Đã xoá {n} file chỉ mục trong {NHO_DIR}. Bản ghi phiên gốc không bị động vào."


def hook(event, du_lieu):
    """Hook Claude Code (Stop/SessionEnd): nap phien hien tai. Khong bao gio nem loi."""
    try:
        path = du_lieu.get("transcript_path") or ""
        if event in ("Stop", "SessionEnd") and path and os.path.isfile(path):
            nap_phien(mo_db(), path)
    except Exception as e:
        try:
            NHO_DIR.mkdir(parents=True, exist_ok=True)
            with open(NHO_DIR / "nho.log", "a", encoding="utf-8") as f:
                f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} hook {event} lỗi: {e}\n")
        except Exception:
            pass
    return 0


def main(argv):
    for _luong in (sys.stdout, sys.stderr):  # Windows: in tiếng Việt ra ống/console không vỡ chữ
        if hasattr(_luong, "reconfigure"):
            _luong.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="nho", description="Tìm lại phiên làm việc Claude Code cũ")
    sub = ap.add_subparsers(dest="lenh", required=True)
    s = sub.add_parser("nap", help="nạp bản ghi phiên vào chỉ mục")
    s.add_argument("--tat-ca", action="store_true", help="(mặc định) quét mọi bản ghi, chỉ nạp phần mới")
    s.add_argument("--projects", help="thư mục bản ghi phiên (mặc định ~/.claude/projects)")
    s = sub.add_parser("tim", help="tìm toàn văn")
    s.add_argument("tu", nargs="+")
    s.add_argument("--du-an")
    s.add_argument("--tu", dest="tu_ngay", help="từ ngày YYYY-MM-DD")
    s.add_argument("--den", dest="den_ngay", help="đến ngày YYYY-MM-DD")
    s.add_argument("--loai", choices=["prompt", "tra_loi", "lenh", "ket_qua", "file"])
    s.add_argument("--so", type=int, default=10)
    s.add_argument("--khong-nap", action="store_true", help="không nạp phần mới trước khi tìm")
    s = sub.add_parser("xem", help="dòng thời gian một phiên")
    s.add_argument("id")
    s.add_argument("--day-du", type=int, help="in nguyên văn dòng jsonl số N")
    s = sub.add_parser("gan-day", help="các phiên gần đây")
    s.add_argument("--so", type=int, default=20)
    sub.add_parser("xoa-chi-muc", help="xoá toàn bộ chỉ mục")
    s = sub.add_parser("hook", help="gọi từ hook Claude Code, đọc JSON ở stdin")
    s.add_argument("event")
    a = ap.parse_args(argv)

    if a.lenh == "hook":
        try:
            du_lieu = json.loads(sys.stdin.read() or "{}")
        except Exception:
            du_lieu = {}
        return hook(a.event, du_lieu if isinstance(du_lieu, dict) else {})
    if a.lenh == "xoa-chi-muc":
        print(xoa_chi_muc())
        return 0
    con = mo_db()
    if a.lenh == "nap":
        kq = nap_tat_ca(con, a.projects)
        print(f"Đã quét {kq['phien']} bản ghi, thêm {kq['doan']} đoạn mới. Chỉ mục: {DB_PATH}")
    elif a.lenh == "tim":
        if not a.khong_nap:
            nap_tat_ca(con)
        print(tim(con, a.tu, a.du_an, a.tu_ngay, a.den_ngay, a.loai, a.so))
    elif a.lenh == "xem":
        print(xem(con, a.id, a.day_du))
    elif a.lenh == "gan-day":
        nap_tat_ca(con)
        print(gan_day(con, a.so))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
