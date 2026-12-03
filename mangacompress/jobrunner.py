# -*- coding: utf-8 -*-
"""Run the CLI in a subprocess and parse its LOG/PROGRESS/DONE lines."""
import json
import os
import subprocess
import threading
import time

CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


class JobRunner:
    def __init__(self, env):
        self.env = env
        self.proc = None
        self.stop_file = None

    def start(self, cmd, cwd, stop_file, on_progress, on_log, on_done):
        self.stop_file = stop_file
        try:
            os.remove(stop_file)
        except OSError:
            pass
        self.proc = subprocess.Popen(
            cmd, cwd=cwd, env=self.env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, encoding="utf-8", errors="replace",
            bufsize=1, creationflags=CREATE_NO_WINDOW)
        try:
            for line in self.proc.stdout:
                line = line.rstrip("\r\n")
                if not line:
                    continue
                if line.startswith("PROGRESS "):
                    try:
                        on_progress(json.loads(line[9:]))
                    except Exception:
                        pass
                elif line.startswith("LOG "):
                    on_log(line[4:])
                elif line.startswith("DONE "):
                    try:
                        on_done(json.loads(line[5:]))
                    except Exception:
                        pass
                else:
                    on_log(line)
        finally:
            try:
                self.proc.stdout.close()
            except Exception:
                pass
        return self.proc.wait()

    def request_stop(self):
        if self.stop_file:
            try:
                open(self.stop_file, "w").write("stop")
            except OSError:
                pass
        threading.Thread(target=self._kill_later, daemon=True).start()

    def kill(self):
        if self.proc is not None:
            try:
                self.proc.terminate()
            except Exception:
                pass

    def _kill_later(self):
        time.sleep(10)
        if self.proc is not None and self.proc.poll() is None:
            self.kill()
