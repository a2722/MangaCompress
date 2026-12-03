# -*- coding: utf-8 -*-
"""Perceptual hashes (dHash + pHash) and ad-sample storage."""
import json
import os

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")

import numpy as np
from PIL import Image, ImageOps

from .utils import wpath

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None


def dhash64(gray):
    px = np.asarray(gray.resize((9, 8), Image.BILINEAR), dtype=np.uint8)
    bits = 0
    for y in range(8):
        for x in range(8):
            bits = (bits << 1) | int(px[y, x] > px[y, x + 1])
    return bits


def phash64(gray):
    if cv2 is None:
        return 0
    try:
        a = np.asarray(gray.resize((32, 32), Image.LANCZOS), dtype=np.float32)
        d = cv2.dct(a)[:8, :8].copy()
        d[0, 0] = 0.0
        med = float(np.median(d))
        bits = 0
        for v in d.flatten():
            bits = (bits << 1) | int(v > med)
        return bits
    except Exception:
        return 0


def hamming(a, b):
    return int(a ^ b).bit_count()


def compute_hashes(path):
    """Hash one ad-sample image -> (dhash_int, phash_int)."""
    with Image.open(wpath(path)) as im:
        im.load()
        im = ImageOps.exif_transpose(im)
        g = im.convert("L")
        g.thumbnail((512, 512), Image.LANCZOS)
        return dhash64(g), phash64(g)


def load_samples(path):
    """Return list of {name, dhash:int, phash:int}."""
    if not path or not os.path.exists(path):
        return []
    try:
        obj = json.load(open(path, "r", encoding="utf-8"))
    except Exception:
        return []
    out = []
    for s in obj.get("samples", []):
        try:
            out.append({"name": s.get("name", ""),
                        "dhash": int(s["dhash"], 16),
                        "phash": int(s["phash"], 16)})
        except Exception:
            continue
    return out


def sample_triples(samples):
    """(name, dhash, phash) tuples handed to worker processes."""
    return [(s["name"], s["dhash"], s["phash"]) for s in samples]


def save_samples(path, samples):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = {"samples": [{"name": s["name"],
                         "dhash": format(s["dhash"], "016x"),
                         "phash": format(s["phash"], "016x")} for s in samples]}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
