# -*- coding: utf-8 -*-
"""Application logic (layout lives in gui_ui.py, subprocess runner in jobrunner.py)."""
import json
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox

from . import config
from .gui_ui import AD_MODES, build_ui
from .hashing import compute_hashes, load_samples, save_samples
from .jobrunner import JobRunner

try:
    from tkinterdnd2 import TkinterDnD
    HAS_DND = True
except Exception:  # pragma: no cover
    HAS_DND = False

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI_ENTRY = os.path.join(APP_DIR, "run_cli.py")
IMG_EXT = config.IMG_EXT


class App:
    def __init__(self):
        self.root = TkinterDnD.Tk() if HAS_DND else tk.Tk()
        self.has_dnd = HAS_DND
        self.settings = self._load_settings()
        self.samples = load_samples(config.DEFAULT_SAMPLES)
        self.jobs = {}
        self.job_seq = 0
        self.msgq = queue.Queue()
        self.running = False
        self.stopping = False
        self.last_out = None
        self.runner = None
        build_ui(self)
        self._refresh_samples_label()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(120, self._poll_queue)

    # ------------------------------------------------------------- settings
    def _load_settings(self):
        try:
            return json.load(open(config.SETTINGS_FILE, encoding="utf-8"))
        except Exception:
            return {}

    def _save_settings(self):
        s = {
            "max_edge": self.var_edge.get(), "qc": self.var_qc.get(),
            "qg": self.var_qg.get(), "workers": self.var_workers.get(),
            "ad_mode": self.var_admode.get(), "use_qr": self.var_qr.get(),
            "use_samples": self.var_samples.get(), "qr_action": self.var_qraction.get(),
            "dhash_thr": self.var_dthr.get(), "phash_thr": self.var_pthr.get(),
        }
        try:
            os.makedirs(os.path.dirname(config.SETTINGS_FILE), exist_ok=True)
            json.dump(s, open(config.SETTINGS_FILE, "w", encoding="utf-8"),
                      ensure_ascii=False, indent=1)
        except Exception:
            pass

    # ------------------------------------------------------------- logging
    def _log(self, msg):
        self.logbox.configure(state="normal")
        self.logbox.insert("end", time.strftime("[%H:%M:%S] ") + str(msg) + "\n")
        self.logbox.see("end")
        self.logbox.configure(state="disabled")

    # ------------------------------------------------------------- drag&drop
    def _on_drop(self, event):
        try:
            paths = self.root.tk.splitlist(event.data)
        except Exception:
            paths = [event.data]
        folders, images = [], []
        for p in paths:
            p = str(p).strip().strip("{}")
            if os.path.isdir(p):
                folders.append(p)
            elif os.path.splitext(p)[1].lower() in IMG_EXT:
                images.append(p)
        for d in folders:
            self.add_job(d)
        if images:
            self.add_samples(images)

    # ------------------------------------------------------------- jobs
    def choose_folder(self):
        d = filedialog.askdirectory(title="选择漫画文件夹")
        if d:
            self.add_job(d)

    def add_job(self, path):
        src = os.path.abspath(path)
        if any(j["src"] == src for j in self.jobs.values()):
            return
        out = src.rstrip("\\/") + config.SUFFIX
        self.job_seq += 1
        iid = f"job{self.job_seq}"
        job = {"iid": iid, "src": src, "out": out, "status": "等待", "size": ""}
        self.jobs[iid] = job
        self.tree.insert("", "end", iid=iid, values=(src, out, "等待", "计算中…"))
        self._log(f"加入队列：{src}")
        threading.Thread(target=self._measure_job, args=(iid, src), daemon=True).start()

    def _measure_job(self, iid, src):
        total = 0
        try:
            for dp, dn, fn in os.walk(src):
                for f in fn:
                    try:
                        total += os.path.getsize(os.path.join(dp, f))
                    except OSError:
                        pass
        except Exception:
            pass
        self.msgq.put(("size", iid, total))

    def remove_selected(self):
        for iid in self.tree.selection():
            self.tree.delete(iid)
            self.jobs.pop(iid, None)

    def clear_jobs(self):
        if not self.running:
            self.tree.delete(*self.tree.get_children())
            self.jobs.clear()

    def _set_status(self, iid, status):
        job = self.jobs.get(iid)
        if not job:
            return
        job["status"] = status
        vals = list(self.tree.item(iid, "values"))
        if vals:
            vals[2] = status
            self.tree.item(iid, values=vals)

    # ------------------------------------------------------------- samples
    def add_samples(self, paths):
        self._log(f"计算样图哈希：{len(paths)} 张 …")

        def work():
            added = 0
            for p in paths:
                try:
                    dh, ph = compute_hashes(p)
                    self.samples.append({"name": os.path.basename(p), "dhash": dh, "phash": ph})
                    added += 1
                except Exception as e:
                    self.msgq.put(("log", f"样图失败 {os.path.basename(p)}: {e}", None))
            try:
                save_samples(config.DEFAULT_SAMPLES, self.samples)
            except Exception:
                pass
            self.msgq.put(("samples", None, added))

        threading.Thread(target=work, daemon=True).start()

    def _refresh_samples_label(self):
        n = len(self.samples)
        names = "、".join(s.get("name", "") for s in self.samples[:6])
        if n > 6:
            names += " …"
        self.samples_label.configure(text=f"样图：{n} 张" + (f"（{names}）" if n else ""))

    def clear_samples(self):
        self.samples = []
        try:
            save_samples(config.DEFAULT_SAMPLES, self.samples)
        except Exception:
            pass
        self._refresh_samples_label()
        self._log("已清空广告样图")

    # ------------------------------------------------------------- options
    def _read_opts(self):
        try:
            return {
                "edge": max(400, min(6000, int(self.var_edge.get()))),
                "qc": max(40, min(100, int(self.var_qc.get()))),
                "qg": max(40, min(100, int(self.var_qg.get()))),
                "workers": max(1, min(64, int(self.var_workers.get()))),
                "mode": AD_MODES.get(self.var_admode.get(), "report"),
                "use_qr": bool(self.var_qr.get()),
                "use_samples": bool(self.var_samples.get()),
                "qr_action": bool(self.var_qraction.get()),
                "dthr": int(self.var_dthr.get()),
                "pthr": int(self.var_pthr.get()),
            }
        except ValueError:
            messagebox.showerror("参数错误", "数值参数格式不正确")
            return None

    # ------------------------------------------------------------- run
    def start(self):
        if self.running:
            return
        opts = self._read_opts()
        if not opts:
            return
        jobs = [j for j in self.jobs.values() if j["status"] != "完成"]
        if not jobs:
            messagebox.showinfo("提示", "先拖入漫画文件夹")
            return
        self._save_settings()
        self.running = True
        self.stopping = False
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self._log("=" * 60)
        threading.Thread(target=self._run_queue, args=(jobs, opts), daemon=True).start()

    def _run_queue(self, jobs, opts):
        for job in jobs:
            if self.stopping:
                break
            self.msgq.put(("job_status", job["iid"], "压缩中"))
            self._run_one(job, opts)
        self.msgq.put(("all_done", None, None))

    def _run_one(self, job, opts):
        stop_file = os.path.join(config.DEFAULT_STATE_DIR, "stop_gui.txt")
        os.makedirs(config.DEFAULT_STATE_DIR, exist_ok=True)
        cmd = [sys.executable, CLI_ENTRY,
               "--src", job["src"], "--out", job["out"],
               "--workers", str(opts["workers"]),
               "--max-edge", str(opts["edge"]),
               "--qc", str(opts["qc"]), "--qg", str(opts["qg"]),
               "--ad-mode", opts["mode"],
               "--samples", config.DEFAULT_SAMPLES,
               "--stop-file", stop_file,
               "--dhash-thr", str(opts["dthr"]),
               "--phash-thr", str(opts["pthr"]),
               "--state-dir", config.DEFAULT_STATE_DIR]
        if not opts["use_qr"]:
            cmd.append("--no-qr")
        if not opts["use_samples"]:
            cmd.append("--no-samples")
        if not opts["qr_action"]:
            cmd.append("--no-qr-action")

        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONPATH"] = APP_DIR + os.pathsep + env.get("PYTHONPATH", "")
        self.runner = JobRunner(env)
        rc = self.runner.start(
            cmd, APP_DIR, stop_file,
            lambda d: self.msgq.put(("progress", job, d)),
            lambda m: self.msgq.put(("log", m, None)),
            lambda d: self.msgq.put(("done", job, d)))
        if self.stopping:
            self.msgq.put(("job_status", job["iid"], "已停止"))
        else:
            self.msgq.put(("job_status", job["iid"], "完成" if rc == 0 else "失败"))

    def stop(self):
        if not self.running:
            return
        self.stopping = True
        if self.runner:
            self.runner.request_stop()
        self._log("已请求停止：当前文件处理完后退出；再点开始可续传。")
        self.btn_stop.configure(state="disabled")

    def open_output(self):
        target = self.last_out
        if not target:
            for j in self.jobs.values():
                if j["status"] == "完成":
                    target = j["out"]
        if not target:
            sel = self.tree.selection()
            if sel and sel[0] in self.jobs:
                target = self.jobs[sel[0]]["out"]
        if target and os.path.isdir(target):
            os.startfile(target)
        else:
            messagebox.showinfo("提示", "还没有生成输出目录")

    # ------------------------------------------------------------- queue
    def _poll_queue(self):
        try:
            while True:
                kind, a, b = self.msgq.get_nowait()
                if kind == "progress":
                    job, d = a, b
                    total = d.get("total") or 1
                    done = d.get("done", 0)
                    self.bar["value"] = min(100, done / total * 100)
                    if d.get("finished"):
                        self.var_status.set(
                            f"完成：{os.path.basename(job['out'])} · "
                            f"{d.get('out_gb', 0):.2f} GB · 失败 {d.get('fail', 0)} · "
                            f"广告候选 {d.get('ad_candidates', 0)}")
                    else:
                        from .utils import human_eta
                        self.var_status.set(
                            f"[{os.path.basename(job['src'])}] {done}/{total} · "
                            f"{d.get('out_gb', 0):.2f}/{d.get('total_gb', 0):.2f} GB · "
                            f"{d.get('mbps', 0)} MB/s · ETA {human_eta(d.get('eta_sec'))} · "
                            f"失败 {d.get('fail', 0)}")
                elif kind == "log":
                    self._log(a)
                elif kind == "done":
                    self.last_out = a["out"]
                    if b.get("report"):
                        self._log(f"广告报告：{b['report']}（候选 {b.get('ad_candidates', 0)}，"
                                  f"处理 {b.get('ad_acted', 0)}）")
                elif kind == "job_status":
                    self._set_status(a, b)
                elif kind == "size":
                    iid, total = a, b
                    if iid in self.jobs:
                        from .utils import human_gb
                        self.jobs[iid]["size"] = human_gb(total)
                        vals = list(self.tree.item(iid, "values"))
                        if vals:
                            vals[3] = human_gb(total)
                            self.tree.item(iid, values=vals)
                elif kind == "samples":
                    self._refresh_samples_label()
                    if b:
                        self._log(f"已加入 {b} 张广告样图（共 {len(self.samples)} 张）")
                elif kind == "all_done":
                    self.running = False
                    self.stopping = False
                    self.btn_start.configure(state="normal")
                    self.btn_stop.configure(state="disabled")
                    if self.bar["value"] > 0:
                        self.bar["value"] = 100
                    self._log("队列处理结束。")
                    if self.last_out:
                        try:
                            messagebox.showinfo("完成", f"压缩完成：\n{self.last_out}")
                        except Exception:
                            pass
        except queue.Empty:
            pass
        self.root.after(120, self._poll_queue)

    def on_close(self):
        if self.running:
            if not messagebox.askyesno("退出", "正在压缩，确定要退出吗？\n（可以下次再点开始续传）"):
                return
            if self.runner:
                self.runner.request_stop()
                self.runner.kill()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def launch():
    App().run()
