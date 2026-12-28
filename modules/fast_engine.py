import asyncio, socket, ssl, ipaddress, os, sys, ctypes, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
import urllib.request

_C_SRC = r"""
#include <stdint.h>
#include <sys/socket.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <time.h>

int fast_connect(const char *ip, int port, int timeout_ms) {
    int fd = socket(AF_INET, SOCK_STREAM | SOCK_NONBLOCK, 0);
    if (fd < 0) return -1;
    struct sockaddr_in a = {0};
    a.sin_family = AF_INET;
    a.sin_port = htons(port);
    if (inet_pton(AF_INET, ip, &a.sin_addr) != 1) { close(fd); return -1; }
    int r = connect(fd, (struct sockaddr*)&a, sizeof(a));
    if (r == 0) { close(fd); return 0; }
    if (errno != EINPROGRESS) { close(fd); return -1; }
    fd_set wfds; FD_ZERO(&wfds); FD_SET(fd, &wfds);
    struct timeval tv = {timeout_ms / 1000, (timeout_ms % 1000) * 1000};
    r = select(fd + 1, NULL, &wfds, NULL, &tv);
    int err = 0; socklen_t len = sizeof(err);
    if (r > 0) getsockopt(fd, SOL_SOCKET, SO_ERROR, &err, &len);
    close(fd);
    return (r > 0 && err == 0) ? 0 : -1;
}
"""


def _load_c_ext():
    if not sys.platform.startswith("linux"):
        return None
    try:
        cache = os.path.join(tempfile.gettempdir(), ".spyagent_fast.so")
        if not os.path.exists(cache):
            src = cache + ".c"
            with open(src, "w") as f:
                f.write(_C_SRC)
            subprocess.run(["gcc", "-O3", "-shared", "-fPIC",
                            "-o", cache, src],
                           check=True, timeout=30, capture_output=True)
            try:
                os.unlink(src)
            except Exception:
                pass
        lib = ctypes.CDLL(cache)
        lib.fast_connect.argtypes = [ctypes.c_char_p, ctypes.c_int, ctypes.c_int]
        lib.fast_connect.restype = ctypes.c_int
        return lib
    except Exception:
        return None


_C = _load_c_ext()


def c_fast_connect(ip: str, port: int, timeout_ms: int = 300) -> bool:
    if _C is not None:
        return _C.fast_connect(ip.encode(), port, timeout_ms) == 0
    s = socket.socket()
    s.settimeout(timeout_ms / 1000)
    try:
        return s.connect_ex((ip, port)) == 0
    finally:
        s.close()


class FastEngine:
    def __init__(self, concurrency: int = 1024):
        self.sem = asyncio.Semaphore(concurrency)
        self.executor = ThreadPoolExecutor(max_workers=concurrency)
        self._c_available = _C is not None
        self._concurrency = concurrency

    async def tcp_probe(self, ip: str, port: int, timeout: float = 0.3):
        async with self.sem:
            if self._c_available:
                loop = asyncio.get_event_loop()
                ok = await loop.run_in_executor(
                    self.executor, c_fast_connect, ip, port, int(timeout * 1000))
                return (ip, port, ok)
            try:
                r, w = await asyncio.wait_for(
                    asyncio.open_connection(ip, port), timeout=timeout)
                w.close()
                return (ip, port, True)
            except Exception:
                return (ip, port, False)

    async def scan(self, cidr: str, ports):
        net = ipaddress.ip_network(cidr, strict=False)
        hosts = list(net.hosts()) if net.num_addresses > 2 else [net.network_address]
        tasks = [self.tcp_probe(str(ip), p) for ip in hosts for p in ports]
        out = []
        for coro in asyncio.as_completed(tasks):
            ip, port, ok = await coro
            if ok:
                out.append((ip, port))
        return out

    async def banner_grab(self, ip: str, port: int, timeout: float = 1.5) -> str:
        async with self.sem:
            try:
                r, w = await asyncio.wait_for(
                    asyncio.open_connection(ip, port), timeout=timeout)
                try:
                    data = await asyncio.wait_for(r.read(2048), timeout=timeout)
                except Exception:
                    data = b""
                w.close()
                return data.decode("utf-8", "replace")
            except Exception:
                return ""

    async def http_probe(self, url: str, timeout: float = 3.0):
        async with self.sem:
            try:
                req = urllib.request.Request(
                    url, headers={"User-Agent": "Mozilla/5.0"})
                resp = await asyncio.to_thread(
                    urllib.request.urlopen, req, None, timeout)
                body = await asyncio.to_thread(resp.read, 4096)
                return (resp.status, resp.headers.get("Server", ""),
                        body.decode("utf-8", "replace"))
            except Exception as e:
                return (None, "", str(e))

    def close(self):
        self.executor.shutdown(wait=False)
