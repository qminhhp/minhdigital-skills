#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Chạy boc_loi.py với danh sách "câu bịa quen thuộc" để trống, dùng khi SOÁT LẠI một clip bị nghi
loại nhầm lời thật. Các kiểm khác giữ nguyên: clip câm, câu rơi vào đoạn im lặng, model tự nhận không có lời, lặp.
Ngoài kết quả thường còn ghi muc-tin.json: từng câu giữ lại và câu bị loại kèm no_speech, logprob của model.
Cách dùng y hệt boc_loi.py. Không dành cho người dùng gõ trực tiếp."""
import sys
sys.dont_write_bytecode = True

import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boc_loi as L  # noqa: E402

L.CAU_AO_GIAC = ()
CAP = []
_goc = L.loc_ao_giac


def _loc(segs, nl, goi_y, cau_them):
    giu, bo = _goc(segs, nl, goi_y, cau_them)
    CAP.append({"giu": [{"bat_dau": s["bat_dau"], "ket_thuc": s["ket_thuc"], "chu": s["chu"], "no_speech": s.get("no_speech", 0), "logprob": s.get("logprob", 0)} for s in giu],
                "bo": [{"bat_dau": s["bat_dau"], "ket_thuc": s["ket_thuc"], "chu": s["chu"], "no_speech": s.get("no_speech", 0), "logprob": s.get("logprob", 0), "ly_do": s.get("ly_do")} for s in bo]})
    return giu, bo


L.loc_ao_giac = _loc

if __name__ == "__main__":
    ra = None
    for i, a in enumerate(sys.argv):
        if a == "--ra" and i + 1 < len(sys.argv):
            ra = Path(sys.argv[i + 1])
    try:
        L.main()
    finally:
        if ra is not None and ra.is_dir():
            (ra / "muc-tin.json").write_text(json.dumps(CAP[-1] if CAP else {"giu": [], "bo": []}, ensure_ascii=False, indent=1), encoding="utf-8")
