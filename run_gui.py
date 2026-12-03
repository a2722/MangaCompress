# -*- coding: utf-8 -*-
"""GUI entry point (works with python.exe and pythonw.exe; logs crash to a file)."""
import datetime
import os
import sys
import traceback

APP_DIR = os.path.dirname(os.path.abspath(__file__))
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)


def _log_error(text):
    base = os.environ.get("LOCALAPPDATA") or APP_DIR
    logdir = os.path.join(base, "MangaCompress")
    try:
        os.makedirs(logdir, exist_ok=True)
    except Exception:
        pass
    path = os.path.join(logdir, "gui_error.log")
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n=== %s ===\n" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            f.write(text + "\n")
    except Exception:
        pass
    return path


def main():
    try:
        from mangacompress.gui import launch
        launch()
    except Exception:
        tb = traceback.format_exc()
        path = _log_error(tb)
        try:
            import tkinter as tk
            from tkinter import messagebox
            r = tk.Tk()
            r.withdraw()
            messagebox.showerror("漫画压缩器启动失败", tb[-1800:] + "\n\n日志：" + path)
            r.destroy()
        except Exception:
            pass


if __name__ == "__main__":
    main()
