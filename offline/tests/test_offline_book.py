"""Test the same isolated source profile that is bundled into the standalone HTML."""

import base64
import io
import string
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from content.book import EXAMPLES
from content.study import build_study
from scripts.portable_sources import make_package


class OfflineBook(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        make_package(Path(tmp.name))
        sys.path.insert(0, tmp.name)
        cls.addClassCleanup(sys.path.remove, tmp.name)
        from ctfkit import registry

        cls.reg = registry
        cls.tools = {t["id"]: t for t in registry.all_tools()}
        cls.available = set(cls.tools) | {"stego.qr", "stego.video"}
        cls.study = build_study(cls.available)

    def output(self, tool_id, **params):
        result = self.reg.run(tool_id, params)
        self.assertTrue(result["ok"], result.get("error"))
        return result["output"]

    def test_directory(self):
        book = self.study["book"]
        self.assertEqual(len(book["chapters"]), 9)
        topics = book["topics"]
        self.assertEqual(len(topics), 57)
        numbers = [item for entry in topics for item in [entry, *entry["sections"]]]
        self.assertEqual(len(numbers), 283)
        self.assertEqual(len(set(t["id"] for t in numbers)), len(numbers))
        pages = [t["page"] for t in numbers]
        self.assertEqual(sorted(pages), pages)
        self.assertEqual(set(k for t in topics for k in t["tools"]), self.available)
        self.assertEqual(set(k for t in topics for k in t["scripts"]), {s["id"] for s in self.study["scripts"]})
        for t in self.tools.values():
            key = t["chapter"].split("～")[0]
            if "." in key:
                self.assertIn(key, {row["id"] for row in numbers})
        self.assertEqual(len({k.replace("_", "-") for k in self.available}), len(self.available))

    def test_saved_files(self):
        archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(self.study["scriptArchive"])))
        with archive:
            index = archive.read("教材索引.md").decode()
            for item in self.study["scripts"]:
                filename = f"snippets/{item['id']}.py"
                self.assertIn(filename, index)
                self.assertEqual(archive.read(filename).decode(), item["code"])
                self.assertEqual(archive.read(f"outputs/{item['id']}.txt").decode(), item["expected"] + "\n")
        for manual in self.study["guides"]:
            self.assertNotIn("source", manual)

    def test_examples(self):
        for tool in self.tools.values():
            for example in tool["examples"]:
                with self.subTest(tool=tool["id"]):
                    self.output(tool["id"], **example)
        for code, (key, overrides) in EXAMPLES.items():
            with self.subTest(code=code):
                params = {**self.tools[key]["examples"][0], **overrides}
                traced = self.reg.trace(key, params)
                self.assertTrue(traced["ok"], traced.get("error"))
                self.assertEqual(traced["output"], self.output(key, **params))
                self.assertGreater(len(traced["steps"]), 1)
                self.assertTrue(all(s["variables"] and s["algorithm"] for s in traced["steps"]))

    def test_candidates(self):
        for key, count, example in [
            ("classical.caesar", 26, {"text": "Khoor"}),
            ("classical.affine", 312, {"text": "ihhwvc swfrcp", "mode": "枚举全部"}),
            ("modern.xor_single", 256, {"text": "62 4f 46 46 45", "view": "全部 256 项"}),
            ("classical.rotset", 94, {"text": "w6==@P"}),
            ("classical.rotset", 260, {"text": "Khoor-47", "alphabet": "字母和数字分别移位"}),
            ("stego.bitalign", 32, {"text": "1110100100001101001"}),
            ("reverse.rotate", 8, {"text": "90 d2"}),
        ]:
            rows = self.output(key, **example)["rows"]
            self.assertEqual(len(rows), count, key)
        rows = self.output("classical.affine", text="ihhwvc swfrcp", mode="枚举全部")["rows"]
        self.assertEqual(len({(a, b) for a, b, _, _ in rows}), 312)
        self.assertEqual([row[3] for row in rows if row[:2] == [5, 8]], ["affine cipher"])
        rows = self.output("stego.bitalign", text="1110100100001101001")["rows"]
        self.assertIn([3, "MSB", "否", 0, 100.0, "Hi", "48 69"], rows)
        for bits, pairs in (("2", 24), ("3", 8), ("4", 0)):
            result = self.output("hash.toy", bits=bits)
            self.assertEqual(dict(result["items"][0]["items"])["碰撞对数"], pairs)

    def test_crypto(self):
        string_in = string.ascii_uppercase
        icons = self.output("classical.pigpen", text=string_in)["items"][0]["value"]
        self.assertEqual(self.output("classical.pigpen", text=icons, mode="图形转字母")["items"][0]["value"], string_in)
        for text, keys in (("00 ff", "df 01 08"), ("12 34", "80 0f 03 24")):
            result = self.output("modern.feistel", text=text, keys=keys)["items"][0]["items"][0][1]
            back = self.output("modern.feistel", text=result, keys=keys, mode="反向")
            self.assertEqual(back["items"][0]["items"][0][1], text)
        self.assertEqual(dict(self.output("modern.rsalab", text="65")["items"])["密文 c"], 2790)

    def test_integrity(self):
        sample = self.tools["forensics.zip"]["examples"][0]["file"]
        data = base64.b64decode(sample["$b64"])
        row = self.output("forensics.zip", file=data)["rows"][0]
        self.assertEqual(row[1], "均未声明加密")
        inconsistent = data[:6] + bytes([data[6] ^ 1]) + data[7:]
        self.assertEqual(self.output("forensics.zip", file=inconsistent)["rows"][0][1], "加密声明不一致")
        self.assertIn("不一致", self.output("ics.rtu", text="01 03 02 00 2a 39 9a")["items"][-1][1])
        self.assertEqual(self.output("forensics.tls", text="17 03 03 00 04 aa bb")["rows"][0][-1], "正文缺 2 字节")
        self.assertEqual(self.output("forensics.offset", text="0xffffffffffffffff")["rows"][0][0], str(2**64 - 1))

    def test_log_and_bounds(self):
        rows = self.output("web.authlog", text="2025-01-01T00:01:00Z A X FAIL\n2025-01-01T08:00:00+08:00 A Y FAIL")["items"][1]["rows"]
        self.assertEqual(rows[0][1:4], [2, 0, 1])
        secret = "never-echo-cookie-value"
        for result in [self.reg.trace("web.cookies", {"text": f"x={secret}; Secure; HttpOnly; SameSite=Lax"}),
                       self.output("web.cookies", text=f"x={secret}")]:
            self.assertNotIn(secret, str(result))
        self.assertIn("停止", self.output("pwn.bounds", text="8")["items"][-1][1])
        self.assertIn("通过", self.output("pwn.bounds", text="7")["items"][-1][1])

    def test_invalid_inputs(self):
        for key, params in [
            ("web.authlog", {"text": "2025-01-01T00:00:00 A X FAIL"}),
            ("forensics.zip", {"file": b"empty"}), ("stego.bitalign", {"text": "0000000"}),
            ("encoding.bases", {"text": "zzz"}), ("modern.rsalab", {"p": 53}),
            ("modern.rsalab", {"e": 13}), ("modern.feistel", {"text": "010203"}),
            ("classical.pigpen", {"mode": "图形转字母", "text": "·"}),
            ("forensics.offset", {"mode": "扇区号和扇区内偏移", "text": "1 512"}),
            ("pwn.bounds", {"unit": "0"}), ("ics.rtu", {"text": "00"}),
        ]:
            self.assertFalse(self.reg.run(key, params)["ok"], key)

    def test_each_subsection_runs_its_own_preset(self):
        from content.section_tools import assignments

        rows = [row for t in self.study["book"]["topics"] for row in t["sections"]]
        self.assertEqual(len(rows), 226)
        self.assertEqual(len({(r["id"], r["tool"]) for r in rows}), 226)
        self.assertEqual({r["id"] for r in rows}, set(assignments(browser=False)))
        self.assertEqual([r["id"] for r in rows if r["id"].startswith("5.0.")], ["5.0.0", "5.0.1", "5.0.2"])
        signatures = set()
        for row in rows:
            key, params = row["tool"], row["params"]
            with self.subTest(section=row["id"], tool=key):
                self.assertTrue(row["hint"] and row["action"])
                self.assertIn(key, self.available)
                if key == "stego.qr":
                    self.assertTrue(params["content"])
                    self.assertEqual(params["repair"], row["id"] == "2.5.2")
                    continue
                spec = self.tools[key]
                example = {**(spec["examples"] or [{}])[0], **params}
                self.assertFalse(set(example) - {f["id"] for f in spec["inputs"] + spec["options"]})
                signature = key, repr(sorted({**self.reg.defaults(spec), **example}.items()))
                self.assertNotIn(signature, signatures)
                signatures.add(signature)
                output = self.output(key, **example)
                self.assertTrue(output.get("value") or output.get("items") or output.get("rows") or output.get("data"))
                if row["id"] == "3.2.5":
                    self.assertEqual(output["value"], "85e813540f0ab405")
                if row["id"] == "3.2.6":
                    self.assertEqual(output["value"], "69c4e0d86a7b0430d8cdb78070b4c55a")
                if row["id"] == "2.2.5":
                    self.assertEqual(output["items"][1]["items"][0][1], "5")
        for row in assignments(browser=False).values():
            if row["tool"] == "stego.qrsize":
                self.output(row["tool"], **row["params"])

    def test_subsection_calculators(self):
        def result(key, **params):
            value = self.output(key, **params)
            return dict((value["items"][0] if value["type"] == "group" else value)["items"])

        self.assertEqual(result("modern.curveorder", p=97, a=2, b=3)["群阶（含无穷远点）"], 100)
        self.assertEqual(result("modern.curveorder", p=5, a=3, b=2)["群阶（含无穷远点）"], 5)
        self.assertEqual(result("modern.length", length=0)["CBC 字节数"], 16)
        self.assertEqual(result("modern.length", length=16)["CBC 字节数"], 32)
        self.assertEqual(result("stego.qrsize", kind="边长", value=177)["版本"], 40)
        self.assertEqual(result("web.types", text='false\n"0"')["宽松相等 =="], "true")
        self.assertEqual(result("web.types", text='false\n"0"')["严格相等 ==="], "false")
        self.assertEqual(result("pwn.lifetime", text="A new X\nA free X\nA free X")["异常事件"], 1)
        self.assertEqual(result("pwn.lifetime", text="A new X\nA move:B X\nB free X")["异常事件"], 0)
        self.assertEqual(result("pwn.calls", text="+A +B -A")["错序次数"], 1)
        self.assertEqual(result("pwn.links", text="x A - B\nx B A -")["异常项"], 0)
        self.assertGreater(result("pwn.links", text="x A B B\nx B A A")["异常项"], 0)
        self.assertEqual(result("pwn.pool", request=17, overhead=8, align="16", text="16 32")["需要的连续字节"], 32)
        self.assertEqual(result("ics.logic", a=True, b=False, op="串联常闭 B")["本次 Y"], 1)
        for key, params in [
            ("stego.qrsize", {"kind": "边长", "value": 22}), ("modern.curveorder", {"p": 9}),
            ("modern.curveorder", {"a": 0, "b": 0}), ("forensics.header", {"protocol": "FTP", "text": "x"}),
            ("pwn.links", {"text": "A - -"}), ("web.types", {"text": '[]\n"1"'}),
            ("web.parameters", {"text": "name=%FF"}), ("pwn.pool", {"text": "-3"}),
        ]:
            self.assertFalse(self.reg.run(key, params)["ok"], key)

    def test_known_plaintext(self):
        examples = [s for s in self.study["scripts"] if "knownIndex" in s]
        self.assertEqual(len(examples), 7)
        for script in examples:
            key = script["tool"]
            params = self.tools[key]["examples"][script["knownIndex"]]
            traced = self.reg.trace(key, params)
            self.assertTrue(traced["ok"], traced.get("error"))
            self.assertEqual(traced["output"], self.output(key, **params))
            self.assertGreater(len(traced["steps"]), 1)
            self.assertTrue(all(step["algorithm"] and step["variables"] for step in traced["steps"]))

        def summary(key, **params):
            return dict(self.output(key, **params)["items"][0]["items"])

        xor = "modern.known_plain"
        classic = "classical.known_plain"
        cipher = "62 4f 46 46 45"
        observed = summary(xor, text=cipher, plain="Hel")
        self.assertEqual(observed["明文预览"], "Hel□□")
        self.assertEqual(observed["密钥流片段"], "2a 2a 2a ?? ??")
        self.assertEqual(summary(xor, text=cipher, plain="Hel", period=1)["明文预览"], "Hello")
        self.assertEqual(summary(xor, text=cipher, plain="48 ?? 6c", format="十六进制")["未知字节"], 3)
        self.assertEqual(summary(xor, text="0f 0d 17 04 00 0c 0e 09", plain="OTE", offset=1, period=3)["明文预览"], "NOTEBOOK")
        self.assertEqual(summary(xor, text="e4 bd a0", plain="你")["明文预览"], "你")
        self.assertIn("冲突", self.reg.run(xor, {"text": cipher, "plain": "Hey", "period": 1})["error"])
        self.assertEqual(summary(classic, text="KHOOR", plain="HE")["位移"], 3)
        self.assertEqual(summary(classic, text="RIJVS", plain="HE", period=3, mode="维吉尼亚")["周期密钥"], "KE□")
        self.assertEqual(summary(classic, text="IHHWVC", plain="A", mode="仿射")["相容参数组数"], 12)
        self.assertEqual(self.output(classic, text="IHHWVC", plain="AF", mode="仿射")["items"][1]["rows"], [[5, 8, "AFFINE"]])
        hill = summary(classic, text="HIATWS", plain="HELP", mode="希尔 2×2")
        self.assertEqual(hill["密钥矩阵（按行）"], "3 3 2 5")
        self.assertEqual(hill["明文预览"], "HELPME")
        self.assertEqual(summary(classic, text="AAHIATWS", plain="AAHELP", mode="希尔 2×2")["明文预览"], "AAHELPME")
        for key, params in [
            (xor, {"text": "ff", "plain": "??", "format": "十六进制"}),
            (xor, {"text": "ff", "plain": "Hi"}), (xor, {"text": "ff", "plain": "a", "offset": 1}),
            (xor, {"text": "ff", "plain": "aa ?", "format": "十六进制"}),
            (classic, {"text": "abcd", "plain": "aaaa", "mode": "希尔 2×2"}),
            (classic, {"text": "HIATWS", "plain": "HELPAB", "mode": "希尔 2×2"}),
            (classic, {"text": "AB", "plain": "AA"}), (classic, {"text": "AB", "plain": "中文"}),
        ]:
            self.assertFalse(self.reg.run(key, params)["ok"], (key, params))
