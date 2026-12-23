"""KHU INSIDE 를 내 PC 에서만 연다 (python khu.py → http://127.0.0.1:8766).

공지는 웹 대시보드(GitHub Pages)의 최신 data.json 을 읽고, 받지 못하면 이 폴더의 docs/data/data.json 을 쓴다.
사이트를 새로 수집하지 않는다. 화면은 khu/ 폴더에 있고 docs/ 밖이라 GitHub Pages 에 공개되지 않는다.
"""
import json
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

HOST, PORT = "127.0.0.1", 8766
BASE = Path(__file__).resolve().parent
REMOTE = "https://ssapgun.github.io/notice-watch/data/data.json"
LOCAL = BASE / "docs" / "data" / "data.json"
KEEP = 600   # 받은 공지를 다시 쓰는 시간(초)
FILES = {    # 여기 적힌 파일만 내보낸다
    "/": (BASE / "khu" / "index.html", "text/html; charset=utf-8"),
    "/style.css": (BASE / "khu" / "style.css", "text/css; charset=utf-8"),
    "/app.js": (BASE / "khu" / "app.js", "text/javascript; charset=utf-8"),
    "/logo.png": (BASE / "khu" / "logo.png", "image/png"),
    "/curriculum_ae.json": (BASE / "docs" / "curriculum_ae.json", "application/json; charset=utf-8"),
}
_lock = threading.Lock()
_cache = {"at": 0.0, "body": b""}


def notices() -> bytes:
    with _lock:
        if _cache["body"] and time.time() - _cache["at"] < KEEP:
            return _cache["body"]
        try:
            req = urllib.request.Request(REMOTE, headers={"User-Agent": "notice-watch-khu-local"})
            with urllib.request.urlopen(req, timeout=8) as r:
                body = r.read()
            if not json.loads(body).get("items"):
                raise ValueError("공지가 비어 있다")
        except Exception as e:
            print(f"최신 공지를 받지 못해 PC 에 있는 사본을 쓴다: {e}")
            body = LOCAL.read_bytes()
        _cache.update(at=time.time(), body=body)
        return body


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path = urlparse(self.path).path
        try:
            if path == "/data.json":
                body, ctype = notices(), "application/json; charset=utf-8"
            elif path in FILES:
                body, ctype = FILES[path][0].read_bytes(), FILES[path][1]
            else:
                return self.send_error(404)
        except OSError:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)


class Server(ThreadingHTTPServer):
    allow_reuse_address = sys.platform != "win32"   # 윈도우에서는 같은 포트에 두 번 열리는 것을 막는다


def main() -> None:
    url = f"http://{HOST}:{PORT}/"
    try:
        srv = Server((HOST, PORT), Handler)
    except OSError:
        print(f"이미 켜져 있다. 브라우저에서 연다: {url}")
        webbrowser.open(url)
        return
    print(f"KHU INSIDE: {url}  (끄려면 Ctrl+C 또는 창 닫기)")
    threading.Timer(0.5, webbrowser.open, (url,)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
