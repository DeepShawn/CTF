"""Exercise the actual offline session script, without a network or browser."""
import asyncio
import contextlib
import io
import json
import linecache
import runpy
import sys
import unittest
from pathlib import Path


class PythonDesk(unittest.TestCase):
    def setUp(self):
        main = sys.modules["__main__"]
        self.addCleanup(sys.modules.__setitem__, "__main__", main)
        for key in ("dont_write_bytecode", "argv", "path"):
            self.addCleanup(setattr, sys, key, getattr(sys, key))
        self.addCleanup(sys.settrace, sys.gettrace())
        sys.path = sys.path[:]
        self.addCleanup(linecache.clearcache)
        source = Path(__file__).resolve().parents[1] / "apps/web/python-session.py"
        self.session = runpy.run_path(str(source))["session"]

    def execute(self, code, mode="run", **extra):
        data = dict(code=code, name="main.py", mode=mode, **extra)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            result = asyncio.run(self.session.execute(json.dumps(data)))
        return json.loads(result), out.getvalue()

    def test_stdio_args_and_interactive(self):
        result, output = self.execute(
            'import sys\nx = int(input())\nprint(sys.argv, input())',
            stdin="21\n你好", args='"two words" 0')
        self.assertTrue(result["ok"])
        self.assertEqual(output, "['main.py', 'two words', '0'] 你好\n")
        self.assertIn(["x", "int", "21"], result["values"])
        result, output = self.execute('import asyncio\nawait asyncio.sleep(0)\nx * 2', "console")
        self.assertEqual(output, "42\n")
        self.assertTrue(result["ok"])
        result, _ = self.execute("input()", "console")
        self.assertEqual(result["kind"], "EOFError")
        self.assertEqual(self.execute("x", "console")[1], "21\n")

    def test_trace_and_return(self):
        result, _ = self.execute("a = 3\nb = a + 1", "trace")
        steps = result["steps"]
        self.assertEqual([s["event"] for s in steps], ["line", "line", "return"])
        self.assertEqual(steps[1]["values"], [["a", "int", "3"]])
        self.assertEqual(steps[-1]["values"][-1], ["b", "int", "4"])
        result, output = self.execute("for i in range(300):\n    v = i\nprint(v)", "trace")
        self.assertTrue(result["truncated"])
        self.assertEqual(len(result["steps"]), 240)
        self.assertEqual(output, "299\n")

    def test_diagnostics(self):
        for code, kind in [('value = 8\nvalue / 0', 'ZeroDivisionError'),
                           ('value = 8\nif value', 'SyntaxError')]:
            with self.subTest(kind=kind):
                result, _ = self.execute(code)
                self.assertFalse(result["ok"])
                self.assertEqual(result['kind'], kind)
                self.assertEqual(result['filename'], 'main.py')
                self.assertEqual(result['line'], 2)
                self.assertNotIn('python-session.py', result['error'])
        self.assertTrue(self.execute('raise SystemExit(0)')[0]['ok'])

    def test_preview_is_bounded_and_does_not_call_custom_repr(self):
        result, _ = self.execute(
            'class Box:\n    def __repr__(self): raise ValueError()\n'
            'v = Box()\nitems = [v]\nitems.append(items)\nn = 1 << 10000')
        self.assertIn(['v', 'Box', '<Box>'], result['values'])
        self.assertIn(['n', 'int', '<10001 bits>'], result['values'])
        self.assertLess(len(str(result['values'])), 350)


if __name__ == "__main__":
    unittest.main()
