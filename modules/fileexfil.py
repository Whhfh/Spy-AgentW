import os, base64


def read_b64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def listdir(path):
    out = []
    try:
        for n in os.listdir(path):
            p = os.path.join(path, n)
            try:
                st = os.stat(p)
                out.append({"name": n, "size": st.st_size,
                            "dir": os.path.isdir(p)})
            except Exception:
                continue
    except Exception as e:
        return {"error": str(e)}
    return out
