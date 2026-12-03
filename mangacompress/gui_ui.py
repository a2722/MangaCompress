# -*- coding: utf-8 -*-
"""Tkinter layout. Kept separate from app logic; everything is stored on `app`."""
import os
import tkinter as tk
from tkinter import ttk

from . import __version__

try:
    from tkinterdnd2 import DND_FILES
except Exception:  # pragma: no cover
    DND_FILES = None

AD_MODES = {
    "只报告（推荐）": "report",
    "移到隔离文件夹": "move",
    "直接删除": "delete",
    "关闭广告检测": "none",
}


def _register_drop(app, *widgets):
    if not (app.has_dnd and DND_FILES):
        return
    for w in widgets:
        try:
            w.drop_target_register(DND_FILES)
            w.dnd_bind("<<Drop>>", app._on_drop)
        except Exception:
            pass


def build_ui(app):
    root = app.root
    root.title(f"漫画批量压缩  ·  MangaCompress v{__version__}")
    root.geometry("1060x740")
    root.minsize(900, 600)
    try:
        root.option_add("*Font", ("Microsoft YaHei UI", 10))
    except Exception:
        pass
    s = app.settings

    header = tk.Frame(root, bg="#1f2937", height=58)
    header.pack(fill="x")
    header.pack_propagate(False)
    tk.Label(header, text="漫画批量压缩", bg="#1f2937", fg="white",
             font=("Microsoft YaHei UI", 16, "bold")).pack(side="left", padx=18)
    tk.Label(header, text=f"拖入文件夹即自动压缩  ·  v{__version__}", bg="#1f2937", fg="#9ca3af"
             ).pack(side="left", padx=6, pady=(4, 0))

    body = tk.Frame(root, bg="#f5f6f8")
    body.pack(fill="both", expand=True, padx=12, pady=8)

    # ---------------- folder drop zone
    app.drop = tk.Frame(body, bg="#eef4ff", highlightbackground="#2f7de1",
                        highlightthickness=2, cursor="hand2")
    app.drop.pack(fill="x", pady=(0, 6))
    app.drop_label = tk.Label(
        app.drop,
        text="把漫画文件夹拖到这里（可多个）→ 自动开始压缩\n输出：同级  <文件夹名>_compressed\n也可以点击这里选择文件夹",
        bg="#eef4ff", fg="#1d4ed8", justify="center", pady=10, cursor="hand2")
    app.drop_label.pack(fill="x")
    for w in (app.drop, app.drop_label):
        w.bind("<Button-1>", lambda e: app.choose_folder())
    _register_drop(app, app.drop, app.drop_label)

    # ---------------- toolbar (all controls that used to be at the bottom)
    tb = tk.Frame(body, bg="#f5f6f8")
    tb.pack(fill="x", pady=(0, 6))
    ttk.Button(tb, text="选择文件夹", command=app.choose_folder).pack(side="left")
    ttk.Button(tb, text="移除选中", command=app.remove_selected).pack(side="left", padx=6)
    ttk.Button(tb, text="清空列表", command=app.clear_jobs).pack(side="left")
    app.btn_resume = tk.Button(tb, text="继续", bg="#e5e7eb", fg="#374151", relief="flat",
                               padx=14, pady=3, state="disabled", command=app.resume)
    app.btn_resume.pack(side="left", padx=(14, 4))
    app.btn_stop = tk.Button(tb, text="停止", bg="#ef4444", fg="white", relief="flat",
                             padx=14, pady=3, state="disabled", command=app.stop)
    app.btn_stop.pack(side="left", padx=4)
    ttk.Button(tb, text="打开输出目录", command=app.open_output).pack(side="right")
    tk.Label(tb, text="拖入即自动开始 · 原文件夹不改动", bg="#f5f6f8",
             fg="#6b7280").pack(side="right", padx=10)

    # ---------------- job list
    jf = tk.Frame(body, bg="#f5f6f8")
    jf.pack(fill="x")
    cols = ("src", "out", "status", "size")
    app.tree = ttk.Treeview(jf, columns=cols, show="headings", height=5)
    for c, t, w in (("src", "源文件夹", 390), ("out", "输出文件夹", 390),
                    ("status", "状态", 90), ("size", "大小", 90)):
        app.tree.heading(c, text=t)
        app.tree.column(c, width=w, anchor="w")
    app.tree.pack(side="left", fill="x", expand=True)
    sb = ttk.Scrollbar(jf, orient="vertical", command=app.tree.yview)
    sb.pack(side="right", fill="y")
    app.tree.configure(yscrollcommand=sb.set)

    # ---------------- ad detection
    adf = ttk.LabelFrame(body, text=" 广告页检测 ")
    adf.pack(fill="x", pady=(6, 6))
    left = tk.Frame(adf, bg="#f5f6f8")
    left.pack(side="left", fill="both", expand=True, padx=8, pady=4)
    app.sdrop = tk.Frame(left, bg="#fff7ed", highlightbackground="#f59e0b",
                         highlightthickness=2)
    app.sdrop.pack(fill="x")
    app.sdrop_label = tk.Label(app.sdrop,
                               text="把「广告样图」拖到这里（可多张）\n自动计算 dHash + pHash",
                               bg="#fff7ed", fg="#b45309", justify="center", pady=7)
    app.sdrop_label.pack(fill="x")
    _register_drop(app, app.sdrop, app.sdrop_label)
    app.samples_label = tk.Label(left, text="样图：0 张", bg="#f5f6f8", anchor="w")
    app.samples_label.pack(fill="x", pady=(2, 0))
    ttk.Button(left, text="清空样图", command=app.clear_samples).pack(anchor="w", pady=1)

    right = tk.Frame(adf, bg="#f5f6f8")
    right.pack(side="right", fill="both", expand=True, padx=8, pady=4)
    app.var_qr = tk.BooleanVar(value=s.get("use_qr", True))
    app.var_samples = tk.BooleanVar(value=s.get("use_samples", True))
    app.var_qraction = tk.BooleanVar(value=s.get("qr_action", True))
    ttk.Checkbutton(right, text="检测二维码（QR）", variable=app.var_qr).grid(row=0, column=0, sticky="w")
    ttk.Checkbutton(right, text="使用样图哈希匹配", variable=app.var_samples).grid(row=1, column=0, sticky="w")
    ttk.Checkbutton(right, text="二维码页也参与自动处理", variable=app.var_qraction).grid(row=2, column=0, sticky="w")
    ttk.Label(right, text="自动处理方式：").grid(row=3, column=0, sticky="w", pady=(4, 0))
    app.var_admode = tk.StringVar(value=s.get("ad_mode", "只报告（推荐）"))
    ttk.Combobox(right, textvariable=app.var_admode, state="readonly",
                 values=list(AD_MODES.keys()), width=18).grid(row=3, column=1, sticky="w", pady=(4, 0))
    ttk.Label(right, text="dHash 阈值").grid(row=4, column=0, sticky="w", pady=(3, 0))
    app.var_dthr = tk.StringVar(value=str(s.get("dhash_thr", 6)))
    ttk.Spinbox(right, from_=0, to=32, width=6, textvariable=app.var_dthr).grid(row=4, column=1, sticky="w", pady=(3, 0))
    ttk.Label(right, text="pHash 阈值").grid(row=5, column=0, sticky="w")
    app.var_pthr = tk.StringVar(value=str(s.get("phash_thr", 10)))
    ttk.Spinbox(right, from_=0, to=32, width=6, textvariable=app.var_pthr).grid(row=5, column=1, sticky="w")

    # ---------------- compression options
    of = ttk.LabelFrame(body, text=" 压缩参数 ")
    of.pack(fill="x", pady=(0, 6))
    app.var_edge = tk.StringVar(value=str(s.get("max_edge", 2000)))
    app.var_qc = tk.StringVar(value=str(s.get("qc", 82)))
    app.var_qg = tk.StringVar(value=str(s.get("qg", 85)))
    app.var_workers = tk.StringVar(value=str(s.get("workers", min(12, os.cpu_count() or 4))))
    row = tk.Frame(of, bg="#f5f6f8")
    row.pack(fill="x", padx=8, pady=4)
    for label, var, lo, hi, inc, width in (
            ("长边上限(px)", app.var_edge, 800, 4000, 100, 7),
            ("彩色质量", app.var_qc, 60, 100, 1, 5),
            ("灰度质量", app.var_qg, 60, 100, 1, 5),
            ("并发进程", app.var_workers, 1, 48, 1, 5)):
        ttk.Label(row, text=label).pack(side="left")
        ttk.Spinbox(row, from_=lo, to=hi, increment=inc, width=width,
                    textvariable=var).pack(side="left", padx=(4, 16))

    # ---------------- progress + log (log is last so it can absorb spare height)
    pf = tk.Frame(body, bg="#f5f6f8")
    pf.pack(fill="x", pady=(0, 4))
    app.var_status = tk.StringVar(value="就绪 · 拖入文件夹自动开始")
    tk.Label(pf, textvariable=app.var_status, bg="#f5f6f8", fg="#374151", anchor="w").pack(fill="x")
    app.bar = ttk.Progressbar(pf, mode="determinate", maximum=100)
    app.bar.pack(fill="x", pady=2)

    lf = tk.Frame(body, bg="#f5f6f8")
    lf.pack(fill="both", expand=True)
    app.logbox = tk.Text(lf, height=6, bg="#111827", fg="#d1d5db", relief="flat",
                         wrap="word", font=("Consolas", 9))
    app.logbox.pack(side="left", fill="both", expand=True)
    lsb = ttk.Scrollbar(lf, orient="vertical", command=app.logbox.yview)
    lsb.pack(side="right", fill="y")
    app.logbox.configure(yscrollcommand=lsb.set, state="disabled")
