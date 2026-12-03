# -*- coding: utf-8 -*-
"""Single-image analysis + JPEG encoding (runs inside worker processes)."""
import os
import shutil

os.environ.setdefault("OPENCV_LOG_LEVEL", "ERROR")

import numpy as np
from PIL import Image, ImageOps

from .hashing import dhash64, hamming, phash64
from .utils import wpath

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None

Image.MAX_IMAGE_PIXELS = None


def analyze(work, want_qr, samples, td, tp):
    """Return gray,std,chroma,qr,dhash,phash,best_d,best_p,hash_hit."""
    thumb = work.resize((64, 64), Image.BILINEAR)
    arr = np.asarray(thumb)
    if arr.ndim == 3:
        a = arr.astype(np.int16)
        d01 = np.abs(a[:, :, 0] - a[:, :, 1])
        d12 = np.abs(a[:, :, 1] - a[:, :, 2])
        d02 = np.abs(a[:, :, 0] - a[:, :, 2])
        maxdiff = int(max(d01.max(), d12.max(), d02.max()))
        chroma = float((d01.mean() + d12.mean() + d02.mean()) / 3.0)
        gray = maxdiff <= 6
    else:
        gray, chroma = True, 0.0
    g = thumb.convert("L")
    std = float(np.asarray(g, dtype=np.float32).std())
    dh = dhash64(g)
    ph = phash64(g)

    qr = False
    if want_qr and cv2 is not None:
        try:
            qimg = work.convert("L")
            w, h = qimg.size
            sc = min(1.0, 800.0 / max(w, h))
            if sc < 1.0:
                qimg = qimg.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.BILINEAR)
            arrg = np.asarray(qimg)
            det = cv2.QRCodeDetector()
            data, pts, _ = det.detectAndDecode(arrg)
            if data:
                qr = True
            elif pts is not None and len(pts) > 0:
                qr = True
            else:
                ok, pts2 = det.detect(arrg)
                qr = bool(ok and pts2 is not None and len(pts2) > 0)
        except Exception:
            qr = False

    best_d = best_p = 64
    for _name, sdh, sph in samples:
        d = hamming(dh, sdh)
        if d < best_d:
            best_d = d
        p = hamming(ph, sph)
        if p < best_p:
            best_p = p
    hit = bool(samples) and (best_d <= td or best_p <= tp)
    return gray, std, chroma, qr, dh, ph, best_d, best_p, hit


def process_one(job):
    (src, dst, dst_alt, rel, out_rel, out_rel_alt, max_edge, qc, qg,
     want_qr, samples, td, tp) = job
    src, dst, dst_alt = wpath(src), wpath(dst), wpath(dst_alt)
    res = {"rel": rel, "out_rel": out_rel, "status": "ok"}
    tmp = dst + ".tmp"
    im = None
    try:
        src_size = os.path.getsize(src)
        res["src_size"] = src_size
        im = Image.open(src)
        fmt = (im.format or "").upper()
        im.load()
        im = ImageOps.exif_transpose(im)
        w, h = im.size
        res["w"], res["h"] = w, h

        has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        if has_alpha:
            rgba = im.convert("RGBA")
            bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
            bg.alpha_composite(rgba)
            work = bg.convert("RGB")
        elif im.mode in ("L", "1", "I;16"):
            work = im.convert("L")
        else:
            try:
                work = im.convert("RGB")
            except Exception:
                work = im.convert("L").convert("RGB")

        gray, std, chroma, qr, dh, ph, bd, bp, hit = analyze(work, want_qr, samples, td, tp)
        res.update({"gray": gray, "std": round(std, 2), "chroma": round(chroma, 2),
                    "qr": qr, "dhash": format(dh, "016x"), "phash": format(ph, "016x"),
                    "hash_d": bd, "hash_p": bp, "hash_hit": hit, "fmt": fmt})

        # already tiny JPEG -> keep bytes
        if fmt == "JPEG" and max(w, h) <= max_edge and src_size <= 300_000:
            shutil.copyfile(src, tmp)
            os.replace(tmp, dst)
            res.update({"status": "copy", "out_size": src_size, "ow": w, "oh": h})
            return res

        enc = work.convert("L") if gray else work
        scale = min(1.0, float(max_edge) / max(enc.size))
        if scale < 1.0:
            enc = enc.resize((max(1, round(enc.size[0] * scale)),
                              max(1, round(enc.size[1] * scale))), Image.LANCZOS)
        res["ow"], res["oh"] = enc.size

        kw = dict(quality=(qg if gray else qc), optimize=True, progressive=True)
        if not gray:
            kw["subsampling"] = 2
        enc.save(tmp, "JPEG", **kw)
        out_size = os.path.getsize(tmp)
        if out_size >= src_size * 0.995:      # JPEG would not save space
            os.remove(tmp)
            tmp2 = dst_alt + ".tmp"
            shutil.copyfile(src, tmp2)
            os.replace(tmp2, dst_alt)
            res.update({"status": "copy", "out_size": src_size, "ow": w, "oh": h,
                        "out_rel": out_rel_alt})
            return res
        res["out_size"] = out_size
        os.replace(tmp, dst)
        return res
    except Exception as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        res["status"] = "fail"
        res["err"] = f"{type(e).__name__}: {e}"
        try:
            tmp2 = dst_alt + ".tmp"
            shutil.copyfile(src, tmp2)
            os.replace(tmp2, dst_alt)
            res.update({"status": "copy", "out_size": os.path.getsize(dst_alt),
                        "out_rel": out_rel_alt})
        except Exception:
            pass
        return res
    finally:
        try:
            if im is not None:
                im.close()
        except Exception:
            pass
