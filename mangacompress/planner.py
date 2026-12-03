# -*- coding: utf-8 -*-
"""Source walking, output-name planning, directory creation, non-image copies."""
import collections
import hashlib
import os
import shutil

from .config import IMG_EXT, JUNK_NAMES, JUNK_EXT, MAX_NAME_BYTES
from .utils import log, wpath

ILLEGAL = set('<>:"/\\|?*') | {chr(i) for i in range(32)}
RESERVED = {"CON", "PRN", "AUX", "NUL"} | {f"COM{i}" for i in range(1, 10)} | {f"LPT{i}" for i in range(1, 10)}


def _truncate_utf8(s, max_bytes):
    b = s.encode("utf-8", "surrogatepass")
    if len(b) <= max_bytes:
        return s
    return b[:max_bytes].decode("utf-8", "ignore")


def sanitize_component(name):
    if name in ("", ".", ".."):
        return "_"
    out = "".join("_" if c in ILLEGAL else c for c in name).rstrip(" .")
    if not out:
        out = "_"
    if out.split(".")[0].upper() in RESERVED:
        out = "_" + out
    raw = out.encode("utf-8", "surrogatepass")
    if len(raw) > MAX_NAME_BYTES:
        h = hashlib.md5(raw).hexdigest()[:8]
        base, ext = os.path.splitext(out)
        if len(ext.encode("utf-8", "surrogatepass")) > 16:
            ext = ""
        suffix = "~" + h
        budget = MAX_NAME_BYTES - len((suffix + ext).encode("utf-8", "surrogatepass"))
        out = _truncate_utf8(base, max(1, budget)) + suffix + ext
    return out


def walk_source(src):
    root = wpath(src)
    files = []
    for dp, dn, fn in os.walk(root):
        rd = os.path.relpath(dp, root)
        for f in fn:
            p = os.path.join(dp, f)
            rel = f if rd in (".", "") else os.path.join(rd, f)
            ext = os.path.splitext(f)[1].lower()
            try:
                sz = os.path.getsize(p)
            except OSError:
                continue
            files.append({"abs": p, "rel": rel, "ext": ext, "size": sz,
                          "name": f.lower(), "stem": os.path.splitext(f)[0]})
    files.sort(key=lambda x: x["rel"])
    return files


def build_plan(files):
    imgs, copies, junk = [], [], 0
    for f in files:
        if f["name"] in JUNK_NAMES or f["ext"] in JUNK_EXT:
            junk += 1
        elif f["ext"] in IMG_EXT:
            imgs.append(f)
        else:
            copies.append(f)

    by_parent = collections.defaultdict(list)
    for f in imgs:
        by_parent[os.path.dirname(f["rel"])].append(f)

    plan = []
    for parent, lst in by_parent.items():
        used = set()

        def uniq(name):
            base, ext = os.path.splitext(name)
            cand = name
            k = 1
            while cand.casefold() in used:
                k += 1
                cand = f"{base}~{k}{ext}"
            used.add(cand.casefold())
            return cand

        for f in sorted(lst, key=lambda x: x["rel"]):
            stem, ext = f["stem"], (f["ext"] or ".jpg")
            jpg = uniq(stem + ".jpg")
            if ext == ".jpg":
                alt = jpg
            elif ext == ".jpeg":
                alt = uniq(stem + ".jpeg")
            else:
                alt = uniq(stem + ext)
            f = dict(f)
            f["out_rel"] = os.path.join(parent, jpg) if parent else jpg
            f["out_rel_alt"] = os.path.join(parent, alt) if parent else alt
            plan.append(f)
    return plan, copies, junk


def make_dirs(rel_paths, out_root):
    dirs = set()
    for rel in rel_paths:
        d = os.path.dirname(rel)
        while d and d not in dirs:
            dirs.add(d)
            d = os.path.dirname(d)
    os.makedirs(wpath(out_root), exist_ok=True)
    for d in sorted(dirs):
        os.makedirs(wpath(os.path.join(out_root, d)), exist_ok=True)


def copy_other(copies, out_root):
    n = 0
    for f in copies:
        dst = os.path.join(out_root, f["rel"])
        try:
            os.makedirs(wpath(os.path.dirname(dst)), exist_ok=True)
            tmp = wpath(dst) + ".tmp"
            shutil.copyfile(f["abs"], tmp)
            os.replace(tmp, wpath(dst))
            n += 1
        except Exception as e:
            log(f"copy failed {f['rel']}: {e}")
    return n
