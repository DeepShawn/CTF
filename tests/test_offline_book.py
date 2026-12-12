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
        self.assertEqual(len(numbers), 282)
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
