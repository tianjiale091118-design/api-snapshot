#!/usr/bin/env python3
"""SSH ProxyCommand: 经本机 HTTP 代理用 CONNECT 隧道连到 ssh.github.com:443。
代理地址从环境变量 HTTPS_PROXY 读, 没有就读 /etc/environment。"""
import base64, os, re, select, socket, sys
from urllib.parse import urlparse

def proxy_url():
    for k in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
        if os.environ.get(k):
            return os.environ[k]
    try:
        for line in open("/etc/environment"):
            m = re.match(r'\s*(?:export\s+)?HTTPS_PROXY="?([^"\s]+)"?', line)
            if m:
                return m.group(1)
    except OSError:
        pass
    return None

def main():
    u = urlparse(proxy_url())
    s = socket.create_connection((u.hostname, u.port), timeout=20)
    auth = ""
    if u.username:
        raw = f"{u.username}:{u.password or ''}".encode()
        auth = "Proxy-Authorization: Basic " + base64.b64encode(raw).decode() + "\r\n"
    s.sendall(f"CONNECT ssh.github.com:443 HTTP/1.1\r\nHost: ssh.github.com:443\r\n{auth}\r\n".encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = s.recv(4096)
        if not chunk:
            sys.exit("proxy closed")
        buf += chunk
    if b" 200 " not in buf.split(b"\r\n")[0]:
        sys.exit("CONNECT failed: " + buf.split(b"\r\n")[0].decode(errors="replace"))
    s.setblocking(False)
    fds = [s, sys.stdin.buffer]
    while True:
        r, _, _ = select.select(fds, [], [], 60)
        if not r:
            break
        for f in r:
            if f is s:
                data = s.recv(65536)
                if not data:
                    return
                sys.stdout.buffer.write(data)
                sys.stdout.buffer.flush()
            else:
                data = os.read(0, 65536)
                if not data:
                    return
                s.sendall(data)

if __name__ == "__main__":
    main()
