"""用本机无网络容器运行主动提交的 Python 脚本。"""

import argparse
import hmac
import json
import secrets
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

IMAGES = {"2": "python:2.7.18-slim-buster", "3": "python:3.13-alpine"}
MAX_SCRIPT = 48_000
MAX_OUTPUT = 64_000
TIME_LIMIT = 10


def run_script(version, script):
    if version not in IMAGES or not isinstance(script, str):
        raise ValueError("请选择 Python 2.7 或 Python 3 并提供脚本文本")
    source = script.encode("utf-8")
    if len(source) > MAX_SCRIPT:
        raise ValueError("脚本超过 48 KB")
    if version == "2" and b"coding" not in b"\n".join(source.splitlines()[:2]):
        source = b"# coding: utf-8\n" + source
    name = "ctfkit-script-" + secrets.token_hex(12)
    command = ["docker", "run", "--name", name, "--rm", "--pull", "never", "--interactive",
               "--network", "none", "--read-only", "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=16m",
               "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--ipc", "none",
               "--user", "65534:65534", "--memory", "128m", "--cpus", "0.5", "--pids-limit", "32",
               "--log-driver", "none", "--env", "PYTHONIOENCODING=utf-8"]
    for variable in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        command.extend(("--env", variable + "="))
    command.extend((IMAGES[version], "python", "-B", "-u", "-"))
    proc = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = bytearray()
    exhausted = threading.Event()

    def feed():
        try:
            with proc.stdin as stream:
                stream.write(source)
        except (BrokenPipeError, OSError):
            pass

    def collect():
        with proc.stdout as stream:
            while True:
                data = stream.read1(8192)
                if not data:
                    return
                remaining = MAX_OUTPUT - len(output)
                output.extend(data[:remaining])
                if len(data) > remaining:
                    exhausted.set()
                    proc.terminate()
                    return

    writer = threading.Thread(target=feed, daemon=True)
    reader = threading.Thread(target=collect, daemon=True)
    writer.start()
    reader.start()
    error = ""
    try:
        code = proc.wait(timeout=TIME_LIMIT)
    except subprocess.TimeoutExpired:
        proc.kill()
        code = proc.wait()
        error = "脚本超过 %d 秒，已停止" % TIME_LIMIT
    finally:
        if error or exhausted.is_set():
            try:
                subprocess.run(["docker", "rm", "--force", name], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=5, check=False)
            except (OSError, subprocess.TimeoutExpired):
                pass
        reader.join(timeout=2)
        writer.join(timeout=2)
    if exhausted.is_set():
        error = "输出达到 64 KB，已停止"
    elif code and not error:
        error = "容器返回退出状态 %d" % code
    return {"ok": not error, "output": output.decode("utf-8", "replace"), "error": error}


class LocalServer(ThreadingHTTPServer):
    def __init__(self, port, page):
        super().__init__(("127.0.0.1", port), Request)
        self.page = page
        self.token = secrets.token_urlsafe(32)
        self.slots = threading.BoundedSemaphore(2)
        self.host = "127.0.0.1:%d" % self.server_port


class Request(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_bytes(self, status, data, mime):
        try:
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def send_json(self, status, result):
        self.send_bytes(status, json.dumps(result, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):
        if self.headers.get("Host") == self.server.host and urlsplit(self.path).path == "/":
            self.send_bytes(200, self.server.page, "text/html; charset=utf-8")
        else:
            self.send_error(404)

    def do_POST(self):
        if urlsplit(self.path).path != "/runner":
            self.send_error(404)
            return
        auth = self.headers.get("Authorization", "").encode("utf-8")
        origin = self.headers.get("Origin")
        same_origin = origin is None or origin == "http://" + self.server.host
        if self.headers.get("Host") != self.server.host or not same_origin or not hmac.compare_digest(
                auth, ("Bearer " + self.server.token).encode("ascii")):
            self.send_json(403, {"ok": False, "error": "本机运行器令牌无效"})
            return
        size = self.headers.get("Content-Length", "")
        if not size.isdecimal() or len(size) > 8 or int(size) > MAX_SCRIPT * 6 or self.headers.get_content_type() != "application/json":
            self.send_json(400, {"ok": False, "error": "请提交长度有效的 JSON"})
            return
        if not self.server.slots.acquire(blocking=False):
            self.send_json(429, {"ok": False, "error": "本机运行器正在处理其他脚本"})
            return
        try:
            self.connection.settimeout(5)
            payload = json.loads(self.rfile.read(int(size)))
            if not isinstance(payload, dict):
                raise ValueError("请提交 JSON 对象")
            self.send_json(200, run_script(payload.get("version"), payload.get("script")))
        except (ValueError, TypeError, OSError) as error:
            self.send_json(400, {"ok": False, "error": str(error)})
        finally:
            self.server.slots.release()


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--html", type=Path, default=Path("CTFKit.html"), help="单文件 HTML 的路径")
    args.add_argument("--port", type=int, default=8765)
    config = args.parse_args()
    if not config.html.is_file():
        args.error("请用 --html 指定已生成的 CTFKit.html")
    with LocalServer(config.port, config.html.read_bytes()) as server:
        print(f"打开 http://{server.host}/?runner=1#/scripts", flush=True)
        print(f"本机令牌 {server.token}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
