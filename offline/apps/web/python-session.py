"""Python 工作台的会话。由独立的 Web Worker 载入，和工具注册表分开。"""

import ast
import io
import json
import linecache
import os
import shlex
import sys
import traceback
import types

MAX_STEPS = 240


def preview(value, depth=0):
    """Inspect plain data without calling arbitrary user-defined repr methods."""
    kind = type(value)
    if kind is int and value.bit_length() > 1024:
        return f"<{value.bit_length()} bits>"
    if kind in (str, bytes, bytearray):
        return repr(value[:160])[:220] + ("…" if len(value) > 160 else "")
    if kind in (int, float, complex, bool, type(None), range):
        return repr(value)
    if kind in (list, tuple, dict, set, frozenset):
        if depth >= 2:
            return f"<{kind.__name__} × {len(value)}>"
        left, right = {list: "[]", tuple: "()"}.get(kind, "{}")
        items = []
        for i, item in enumerate(value):
            if i == 6:
                items.append("…")
                break
            text = preview(item, depth + 1)
            if kind is dict:
                text += ": " + preview(value[item], depth + 1)
            items.append(text)
        if kind is tuple and len(value) == 1:
            items.append("")
        if kind in (set, frozenset) and not items:
            return kind.__name__ + "()"
        text = left + ", ".join(items) + right
        return text if len(text) <= 220 else text[:220] + "…"
    return "<" + kind.__name__[:60] + ">"


def variables(namespace, limit):
    rows = []
    for name, value in namespace.items():
        if not isinstance(name, str) or name.startswith("__") or isinstance(value, types.ModuleType):
            continue
        rows.append((name[:100], type(value).__name__[:60], preview(value)))
        if len(rows) >= limit:
            break
    return rows


class TerminalInput(io.RawIOBase):
    def __init__(self, ask):
        self.ask = ask
        self.pending = b""
        self.done = False

    def readable(self):
        return True

    def readinto(self, buffer):
        if not self.pending and not self.done:
            from pyodide.ffi import run_sync
            sys.stdout.flush()
            line = run_sync(self.ask())
            if not isinstance(line, str):
                self.done = True
            else:
                self.pending = (line + "\n").encode()
        n = min(len(buffer), len(self.pending))
        buffer[:n] = self.pending[:n]
        self.pending = self.pending[n:]
        return n


def error_details(exc, filename):
    tb = exc.__traceback__
    while tb and tb.tb_frame.f_code.co_filename != filename:
        tb = tb.tb_next
    line = getattr(exc, "lineno", None)
    path = getattr(exc, "filename", None) if isinstance(exc, SyntaxError) else None
    frame = tb
    while frame and not isinstance(exc, SyntaxError):
        source = frame.tb_frame.f_code.co_filename
        if source.startswith("/work/") or source == filename:
            path, line = source, frame.tb_lineno
        frame = frame.tb_next
    text = "".join(traceback.format_exception(type(exc), exc, tb, limit=-12))
    return {"error": text[-12000:], "kind": type(exc).__name__, "line": line,
            "filename": os.path.basename(path or filename)}


class Session:
    def __init__(self):
        self.main = types.ModuleType("__main__")
        sys.modules["__main__"] = self.main
        sys.dont_write_bytecode = True
        if "/work" not in sys.path:
            sys.path.insert(0, "/work")

    async def execute(self, payload, ask=None):
        params = json.loads(payload)
        shell = params["mode"] == "console"
        filename = "<console>" if shell else "/work/" + params["name"]
        src = params["code"]
        state = self.main.__dict__
        old_streams = sys.stdin, sys.stdout, sys.stderr
        steps = []
        result = {"ok": True, "steps": steps, "truncated": False}

        def record(frame, event, arg):
            if frame.f_code.co_filename != filename:
                return None
            if event in ("line", "return", "exception"):
                if len(steps) == MAX_STEPS:
                    result["truncated"] = True
                    sys.settrace(None)
                    return None
                steps.append({"line": frame.f_lineno, "event": event, "scope": frame.f_code.co_name[:80],
                              "values": variables(frame.f_locals, 20)})
            return record

        try:
            # Load pure Python archives through zipimport, without unpacking or running installers.
            for archive in params.get("wheels", ()):
                sys.path.append("/work/" + archive)
            data = params.get("stdin", "")
            stream = TerminalInput(ask) if ask else io.BytesIO(data.encode("utf-8"))
            sys.stdin = io.TextIOWrapper(io.BufferedReader(stream), encoding="utf-8")
            linecache.cache[filename] = (len(src), None, src.splitlines(True), filename)
            if not shell:
                state["__file__"] = filename
                sys.argv = [params["name"], *shlex.split(params.get("args", ""))]
            flags = ast.PyCF_ALLOW_TOP_LEVEL_AWAIT
            tree = compile(src, filename, "exec", flags | ast.PyCF_ONLY_AST, dont_inherit=True)
            # Interactive mode also displays the value of the final expression.
            expr = None
            if shell and tree.body and isinstance(tree.body[-1], ast.Expr):
                expr = ast.Expression(tree.body.pop().value)
            body = compile(tree, filename, "exec", flags, dont_inherit=True)
            if params["mode"] == "trace":
                sys.settrace(record)
            pending = eval(body, state)
            if isinstance(pending, types.CoroutineType):
                await pending
            if expr:
                value = eval(compile(expr, filename, "eval", flags, dont_inherit=True), state)
                if isinstance(value, types.CoroutineType):
                    value = await value
                if value is not None:
                    state["_"] = value
                    sys.displayhook(value)
        except SystemExit as exc:
            if exc.code not in (0, None):
                result.update(ok=False, **error_details(exc, filename))
        except BaseException as exc:
            result.update(ok=False, **error_details(exc, filename))
        finally:
            sys.settrace(None)
            sys.stdin, sys.stdout, sys.stderr = old_streams
            sys.stdout.flush()
            sys.stderr.flush()
        result["values"] = variables(state, 100)
        return json.dumps(result, ensure_ascii=True)


session = Session()
