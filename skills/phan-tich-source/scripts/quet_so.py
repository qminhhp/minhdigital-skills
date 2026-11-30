# -*- coding: utf-8 -*-
"""Đọc/ghi so-source.csv (bản nhỏ dùng chung cho phan-tich-source, giữ nguyên mọi cột khác)."""
import csv
from pathlib import Path


def doc(du_an):
    f = Path(du_an) / "so-source.csv"
    if not f.exists():
        return []
    with open(f, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def ghi(du_an, rows, them_cot=()):
    f = Path(du_an) / "so-source.csv"
    cot = []
    if f.exists():
        with open(f, encoding="utf-8-sig", newline="") as fh:
            cot = list(csv.DictReader(fh).fieldnames or [])
    for c in list(them_cot) + [k for r in rows for k in r]:
        if c not in cot:
            cot.append(c)
    tam = f.with_suffix(".csv.tam")
    with open(tam, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cot, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cot})
    tam.replace(f)
