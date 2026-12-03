# -*- coding: utf-8 -*-
"""Small shared helpers: long paths, logging, progress, stop flag."""
import json
import os
import time

STOP_FILE = None
VERBOSE = True


def set_stop_file(path):
    global STOP_FILE
    STOP_FILE = path or None


def stop_requested():
    return bool(STOP_FILE) and os.path.exists(STOP_FILE)


def wpath(p):
    """Windows long-path prefix when needed."""
    if os.name != "nt" or not p:
        return p
    p = os.path.abspath(p)
    if p.startswith("\\\\?\\"):
        return p
    if p.startswith("\\\\"):
        return "\\\\?\\UNC\\" + p[2:]
    if len(p) >= 240:
        return "\\\\?\\" + p
    return p


def log(msg):
    if VERBOSE:
        try:
            print("LOG " + str(msg), flush=True)
        except Exception:
            pass


def emit_progress(d):
    try:
        print("PROGRESS " + json.dumps(d, ensure_ascii=False), flush=True)
    except Exception:
        pass


def human_gb(n):
    return f"{n / 1024 ** 3:.2f} GB"


def human_eta(sec):
    if not sec or sec < 0 or sec > 86400 * 3:
        return "--"
    sec = int(sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    if h:
        return f"{h}h{m:02d}m"
    return f"{m}m{s:02d}s" if m else f"{s}s"
