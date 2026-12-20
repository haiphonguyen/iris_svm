"""Launch a command, record only its window with ffmpeg (gdigrab), stop when it exits."""
import argparse
import ctypes
import ctypes.wintypes as wt
import subprocess
import sys
import time

user32 = ctypes.windll.user32
ctypes.windll.shcore.SetProcessDpiAwareness(2)


def windows():
    out = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(h, _):
        if user32.IsWindowVisible(h):
            n = user32.GetWindowTextLengthW(h)
            if n:
                b = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(h, b, n + 1)
                out.append((h, b.value))
        return True
    user32.EnumWindows(cb, 0)
    return out


ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--title", required=True, help="substring of the window title")
ap.add_argument("--tail", type=float, default=3.0)
ap.add_argument("--fps", type=int, default=15)
ap.add_argument("--done-file", help="stop recording when this file appears (before the window closes)")
ap.add_argument("cmd", nargs=argparse.REMAINDER)
a = ap.parse_args()

import os
if a.done_file and os.path.exists(a.done_file):
    os.remove(a.done_file)
proc = subprocess.Popen(a.cmd)
hwnd, title, t0 = None, None, time.time()
while time.time() - t0 < 120 and hwnd is None:
    for h, t in windows():
        if a.title in t:
            hwnd, title = h, t
            break
    time.sleep(0.2)
if hwnd is None:
    sys.exit("window '%s' not found" % a.title)
user32.ShowWindow(hwnd, 3)                      # maximize
user32.SetForegroundWindow(hwnd)
time.sleep(0.8)
print("recording window:", title, flush=True)
class RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]
rc = RECT()
user32.GetWindowRect(hwnd, ctypes.byref(rc))
sw, sh = user32.GetSystemMetrics(0), user32.GetSystemMetrics(1)
x0, y0 = max(rc.l, 0), max(rc.t, 0)
w, h = (min(rc.r, sw) - x0) // 2 * 2, (min(rc.b, sh) - y0) // 2 * 2
print("screen region:", x0, y0, w, h, flush=True)
ff = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "gdigrab", "-framerate", str(a.fps),
                       "-draw_mouse", "1", "-offset_x", str(x0), "-offset_y", str(y0), "-video_size", "%dx%d" % (w, h),
                       "-i", "desktop", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-pix_fmt", "yuv420p", "-y", a.out],
                      stdin=subprocess.PIPE)
while proc.poll() is None and not (a.done_file and os.path.exists(a.done_file)):
    time.sleep(0.2)
time.sleep(a.tail)
try:
    ff.communicate(b"q", timeout=30)
except Exception:
    ff.kill()
proc.wait()
print("saved", a.out, "exit code of the recorded command:", proc.returncode, flush=True)
