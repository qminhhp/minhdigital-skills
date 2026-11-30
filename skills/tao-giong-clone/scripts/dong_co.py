# -*- coding: utf-8 -*-
"""Động cơ tạo giọng và nghe lại.

- DongCoThat: bộ máy giọng OmniVoice (tao_giong.py). Cần môi trường đã cài model (xem SKILL.md).
- DongCoThu: động cơ GIẢ chỉ dành cho bộ kiểm (bật bằng biến môi trường TAO_GIONG_DONG_CO=thu). Nó không phải giọng
  người, chỉ tạo âm hiệu có độ dài theo số âm tiết để thử hàng chờ, so chữ, tạo lại câu lệch mà không cần model nặng.
  Không dùng để làm video.
"""
import sys
sys.dont_write_bytecode = True

import hashlib
import os
import re
import struct
import time
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import tao_giong as L

SR = L.SR


class KhongCoMay(Exception):
    pass


class DongCoThat:
    ten = "that"

    def chuan_bi(self):
        try:
            L.may_giong()
        except SystemExit as e:
            raise KhongCoMay(str(e.code) if e.code else "Không nạp được bộ giọng")

    def tao_prompt(self, wav, ref_text):
        self.chuan_bi()
        return L.may_giong().create_voice_clone_prompt(ref_audio=str(wav), ref_text=ref_text)

    def tao(self, prompt, doc, seed, kieu, dich):
        L.tao_mot_ban(prompt, doc, seed, kieu, dich)

    def nghe(self, wav):
        try:
            return L.nghe_chu(wav)
        except SystemExit as e:
            raise KhongCoMay(str(e.code) if e.code else "Không nạp được bộ nghe chữ")


# ---------------------------------------------------------------- động cơ thử
TU_KHO = {"ffmpeg": "ép em pếch", "wifi": "u ai phai", "oauth": "ô ót"}      # từ máy thử luôn đọc sai
CHUNK = b"tHRu"


def _gan_chu(duong, chu):
    """Ghi chữ 'máy thử đã đọc' vào cuối tệp wav (một khối RIFF phụ) để nghe() lấy lại."""
    b = Path(duong).read_bytes()
    d = chu.encode("utf-8")
    if len(d) % 2:
        d += b" "
    b += CHUNK + struct.pack("<I", len(d)) + d
    b = b[:4] + struct.pack("<I", len(b) - 8) + b[8:]
    Path(duong).write_bytes(b)


def _lay_chu(duong):
    b = Path(duong).read_bytes()
    i = b.rfind(CHUNK)
    if i < 0:
        return ""
    n = struct.unpack("<I", b[i + 4:i + 8])[0]
    return b[i + 8:i + 8 + n].decode("utf-8", "replace").strip()


class DongCoThu:
    ten = "thu"

    def chuan_bi(self):
        return None

    def tao_prompt(self, wav, ref_text):
        return {"thu": True}

    def tao(self, prompt, doc, seed, kieu, dich):
        if os.environ.get("TAO_GIONG_THU_CHAM"):
            time.sleep(float(os.environ["TAO_GIONG_THU_CHAM"]))     # để thử hạn giờ
        tu = re.findall(r"[^\W_]+", doc)
        goc = int(hashlib.sha1(doc.encode()).hexdigest()[:7], 16)
        k = (seed - goc) // 7919                   # lần tạo thứ mấy (0, 1, 2...), theo cách tao_giong.py tính hạt giống
        doc_ra = [TU_KHO.get(t.lower(), t) for t in tu]
        if "lệch" in doc.lower() and (k < 3 or os.environ.get("TAO_GIONG_THU_LECH_MAI")) and len(doc_ra) > 3:
            doc_ra = doc_ra[:-2]                   # câu có chữ "lệch": ba lần đầu máy thử bỏ mất hai từ cuối
        dai_am = 0.2
        x = [np.zeros(int(0.15 * SR), np.float32)]
        for i, t in enumerate(" ".join(doc_ra).split()):
            f0 = 120 + (int(hashlib.md5(t.encode()).hexdigest()[:2], 16) % 80)
            m = int(dai_am * SR)
            tt = np.arange(m) / SR
            env = np.sin(np.pi * np.arange(m) / m) ** 0.5
            s = sum(np.sin(2 * np.pi * f0 * h * tt) / h for h in (1, 2, 3, 4)) * env * 0.12
            x += [s.astype(np.float32), np.zeros(int(0.04 * SR), np.float32)]
        x.append(np.zeros(int(0.2 * SR), np.float32))
        a = np.concatenate(x)
        L.ghi_wav(dich, a, SR)
        _gan_chu(dich, " ".join(doc_ra))

    def nghe(self, wav):
        chu = _lay_chu(wav)
        tep = os.environ.get("TAO_GIONG_THU_NGHE_NGUOC")      # mô phỏng bộ nghe chữ ghi số/viết tắt thay vì chữ đọc
        if tep:
            import json
            for doc, viet in json.loads(Path(tep).read_text(encoding="utf-8")).items():
                chu = re.sub(re.escape(doc), lambda m, v=viet: v, chu, flags=re.I)
        return chu


def chon():
    return DongCoThu() if os.environ.get("TAO_GIONG_DONG_CO", "").strip().lower() == "thu" else DongCoThat()
