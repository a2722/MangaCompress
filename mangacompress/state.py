# -*- coding: utf-8 -*-
"""State/resume bookkeeping (per source+config)."""
import hashlib
import json
import os

from .utils import wpath


def load_state(path):
    st = {}
    if not os.path.exists(path):
        return st
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            if o.get("rel"):
                st[o["rel"]] = o
    return st


def state_key(src, out, max_edge, qc, qg, sample_triples):
    sig = hashlib.md5(repr(sample_triples).encode()).hexdigest()
    cfg = f"{src}|{out}|{max_edge}|{qc}|{qg}|{sig}"
    return hashlib.sha1(cfg.encode("utf-8")).hexdigest()[:16]


def source_key(src, out):
    return hashlib.sha1(f"{src}|{out}".encode("utf-8")).hexdigest()[:16]


def load_rel_set(path):
    if not os.path.exists(path):
        return set()
    return {l.strip() for l in open(path, encoding="utf-8") if l.strip()}


def add_rel_set(path, rels):
    old = load_rel_set(path)
    merged = sorted(old | set(rels))
    os.makedirs(wpath(os.path.dirname(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for x in merged:
            f.write(x + "\n")
