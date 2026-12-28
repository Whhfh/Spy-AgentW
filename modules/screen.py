import io, os, subprocess, tempfile, shutil


def _is_wayland():
    return bool(os.environ.get("WAYLAND_DISPLAY"))


def capture():
    if _is_wayland() and shutil.which("grim"):
        try:
            tmp = tempfile.mktemp(suffix=".png")
            subprocess.run(["grim", tmp], check=True, timeout=5,
                           capture_output=True)
            data = open(tmp, "rb").read()
            os.unlink(tmp)
            return data
        except Exception:
            pass
    try:
        from PIL import ImageGrab
        img = ImageGrab.grab()
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()
    except Exception:
        pass
    for tool in (["scrot", "-o"], ["import", "-window", "root"]):
        if not shutil.which(tool[0]):
            continue
        try:
            tmp = tempfile.mktemp(suffix=".png")
            subprocess.run(tool + [tmp], check=True, timeout=5,
                           capture_output=True)
            data = open(tmp, "rb").read()
            os.unlink(tmp)
            return data
        except Exception:
            continue
    return None
