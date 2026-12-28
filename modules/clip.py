import os, subprocess, shutil


def _is_wayland():
    return bool(os.environ.get("WAYLAND_DISPLAY"))


def get_clipboard():
    if _is_wayland() and shutil.which("wl-paste"):
        try:
            r = subprocess.run(["wl-paste", "-n"], capture_output=True,
                               timeout=3)
            return r.stdout.decode("utf-8", "replace")
        except Exception:
            pass
    if shutil.which("xclip"):
        try:
            r = subprocess.run(["xclip", "-o", "-selection", "clipboard"],
                               capture_output=True, timeout=3)
            return r.stdout.decode("utf-8", "replace")
        except Exception:
            pass
    try:
        import tkinter as tk
        r = tk.Tk()
        r.withdraw()
        data = r.clipboard_get()
        r.destroy()
        return data
    except Exception:
        return ""
