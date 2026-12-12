"""Record only the top level of each built-in classroom example, never user code."""

import contextlib
import io
import sys


def record(key, setup, source):
    namespace = {"__name__": "__main__"}
    if setup:
        exec(compile(setup, f"{key}-support.py", "exec"), namespace)
    hidden = set(namespace)
    program = compile(source, f"{key}.py", "exec")
    frames, previous = [], {}
    line, position = None, 0
    output = io.StringIO()

    def trace(frame, event, arg):
        nonlocal line, position
        if frame.f_code is not program:
            return None
        # Line events precede execution. Snapshot the previous line on the next event.
        if line is not None and event in ("line", "return"):
            changed = []
            for name, value in namespace.items():
                if name in hidden or name.startswith("_") or not isinstance(
                    value, (int, str, bytes, tuple, list, dict, type(None), bytearray)
                ):
                    continue
                display = repr(value)
                if len(display) > 128:
                    display = display[:125] + "…"
                if previous.get(name) != display:
                    previous[name] = display
                    changed.append((name, display))
            text = output.getvalue()
            if position != len(text):
                changed.append(("输出", text[position:].rstrip("\n")))
                position = len(text)
            if changed:
                frames.append({"line": line, "variables": changed})
        line = frame.f_lineno
        return trace

    old = sys.gettrace()
    with contextlib.redirect_stdout(output):
        try:
            sys.settrace(trace)
            exec(program, namespace)
        finally:
            sys.settrace(old)
    return output.getvalue().rstrip("\n"), frames
