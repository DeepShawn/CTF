"""Match the five public course outlines and replay every stand-alone example."""

import base64
import contextlib
import hashlib
import io
import unittest
import zipfile

from content.courses import TRACKS
from content.study import build_study
from content.book import TOPICS
from content.section_tools import assignments


class Courses(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Keep this test independent of the installed Python package.
        tools = {t for row in TOPICS for t in row["tools"]}
        tools.update(row["tool"] for row in assignments(browser=True).values())
        cls.study = build_study(tools)
        cls.items = {s["id"]: s for s in cls.study["scripts"] if s.get("course")}

    def test_index_and_order(self):
        courses = self.study["courses"]
        self.assertEqual([len(c["ids"]) for c in courses], [10, 11, 14, 18, 11])
        ids = [key for c in courses for key in c["ids"]]
        self.assertEqual(len(set(ids)), 64)
        self.assertEqual(ids, list(self.items))
        self.assertEqual(len(TRACKS), len(courses))
        names = "\n".join(self.items[k]["original"] for k in ids)
        # UTF-8 titles in course and lesson order, checked against the five
        # public contents tables on 2026-12-12. Update only after checking them.
        self.assertEqual(hashlib.sha256(names.encode()).hexdigest(),
                         "4ad268831b85e3f79db710679415c37502f32f09b1939eab712d3eab54ddd3b0")

    def test_local_examples(self):
        with zipfile.ZipFile(io.BytesIO(base64.b64decode(self.study["scriptArchive"]))) as archive:
            guide = archive.read("CryptoHack 课程索引.md").decode()
            for key, item in self.items.items():
                with self.subTest(lesson=key):
                    self.assertRegex(key, r"^ch-[a-z-]+-\d\d$")
                    self.assertIn(item["original"], guide)
                    self.assertIn(item["reading"], guide)
                    self.assertIn(item["change"], guide)
                    self.assertEqual(len(item["flow"]), 3)
                    self.assertTrue(all(item["flow"]))
                    self.assertIn(f"snippets/{key}.py", guide)
                    code = archive.read(f"snippets/{key}.py").decode()
                    self.assertNotRegex(code, r"https?://|(?:flag|crypto)\{|(?:import|from) (?:socket|requests)")
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        exec(compile(code, key, "exec"), {"__name__": "__main__"})
                    self.assertEqual(out.getvalue().rstrip(), item["expected"])
                    frames = item["frames"]
                    self.assertGreater(len(frames), 1)
                    lines = (item["example"] or code).splitlines()
                    self.assertTrue(all(f["variables"] and 1 <= f["line"] <= len(lines) for f in frames))
                    printed = [v for f in frames for k, v in f["variables"] if k == "输出"]
                    self.assertEqual("\n".join(printed), item["expected"])

    def test_reference_values(self):
        for key, value in [
                ("intro-10", "414243 b'ABC'"), ("modular-08", "[13, 28]"),
                ("modular-09", "合并 52 周期 105"), ("symmetric-07", "标准向量 True"),
                ("symmetric-09", "0a24eb0807f94cb3fb9f3f44ae4e0c3f"),
                ("symmetric-12", "接受\n拒绝\n拒绝"), ("public-key-05", "字节 4b 文字 K"),
                ("public-key-15", "甲 13 乙 13"), ("elliptic-07", "结果 (86, 19)"),
                ("elliptic-11", "嵌入度 9")]:
            self.assertIn(value, self.items["ch-" + key]["expected"])
