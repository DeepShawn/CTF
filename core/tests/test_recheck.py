"""标准码表、独立测试向量与格式边界的回归测试。"""

import base64 as std_base64
import binascii
import importlib.util
import inspect
import io
import math
import struct
import sys
import unittest
import zipfile
import zlib

from ctfkit import imagelib
from ctfkit.crypto import matrix, nt
from ctfkit.crypto.ecc import Curve
from ctfkit.encoding import base, esolang, legacy, morse
from ctfkit.forensics import archive, pcap
from ctfkit.registry import ToolError, all_tools, run
from ctfkit.reverse.tools import parse_pe


def result(tool, **params):
    response = run(tool, params)
    if not response["ok"]:
        raise AssertionError(response["error"])
    output = response["output"]
    return output["value"] if output["type"] == "text" else output


class TestEncodingReferences(unittest.TestCase):
    def test_base_tables(self):
        data = bytes(range(256))
        self.assertEqual(base.b64encode(data), std_base64.b64encode(data).decode())
        self.assertEqual(base.b64encode(data, base.B64_URL), std_base64.urlsafe_b64encode(data).decode())
        self.assertEqual(base.b32decode(std_base64.b32encode(data).decode()), data)
        # Bitcoin Core src/test/data/base58_encode_decode.json，向量覆盖整张码表。
        raw = bytes.fromhex("000111d38e5fc9071ffcd20b4a763cc9ae4f252bb4e48fd66a835e252ada93ff480d6dd43dc62a641155a5")
        expected = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
        self.assertEqual(base.int_encode(raw, base.B58_BTC), expected)
        self.assertEqual(base.int_decode(expected, base.B58_BTC), raw)
        self.assertEqual([base.int_encode(bytes([i]), base.B62) for i in range(62)], list("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"))
        # Base92 上游的单字节、多字节及完整 13 位组向量。
        for payload, encoded in ((b"", "~"), (b"\0", "!!"), (b"\1", "!B"), (b"\xff", "|_"),
                                 (b"aa", "D8*"), (b"a" * 13, "D81RPya.)hgNA(%s")):
            with self.subTest(encoded=encoded):
                self.assertEqual(base.b92encode(payload), encoded)
                self.assertEqual(base.b92decode(encoded), payload)

    def test_base_tail_groups(self):
        for length in range(1, 80):
            sample = bytes((i * 43 + length) % 256 for i in range(length))
            self.assertEqual(base.b91decode(base.b91encode(sample)), sample)
            self.assertEqual(base.b92decode(base.b92encode(sample)), sample)
        for fn, value in ((base.b91decode, "A"), (base.b92decode, "}}"), (base.b92decode, "!!}"),
                          (base.b92decode, "!#"), (base.b92decode, "a")):
            with self.subTest(decoder=fn.__name__, value=value), self.assertRaises(ToolError):
                fn(value)
        self.assertFalse(run("encoding.base85", {"text": "<~abc"})["ok"])
        self.assertFalse(run("encoding.base85", {"text": "z!"})["ok"])
        self.assertFalse(run("encoding.base85", {"text": "A", "variant": "RFC 1924"})["ok"])

    def test_ascii_and_uu_reference(self):
        self.assertEqual(legacy._parse_numbers("0b \\x41 0x42", 16), b"\x0bAB")
        self.assertEqual(legacy._parse_numbers("01100001\t1000010", 2), b"aB")
        with self.assertRaisesRegex(ToolError, "0～255"):
            legacy._parse_numbers("-1", 10)
        self.assertEqual(len(result("encoding.ascii_table")["rows"]), 95)
        for size in range(1, 46):
            data = bytes(range(size))
            line = binascii.b2a_uu(data).decode("ascii").rstrip("\n")
            minimum = 1 + (size * 8 + 5) // 6
            shortened = line[:minimum] + line[minimum:].rstrip(" ")
            self.assertEqual(legacy.uu_like_decode(shortened, legacy.UU_TABLE), data)
            encoded = legacy.uu_like_encode(data, legacy.UU_TABLE, header=False).splitlines()[0]
            self.assertEqual(binascii.a2b_uu(encoded), data)
            xline = line.translate(str.maketrans("".join(map(chr, range(32, 96))), legacy.XX_TABLE))
            self.assertEqual(legacy.uu_like_decode(xline, legacy.XX_TABLE), data)
        for tid, data in (("encoding.uuencode", "M0"), ("encoding.xxencode", "hA")):
            self.assertIn("长度不符", run(tid, {"text": data})["error"])

    def test_itu_morse_table_and_custom_delimiters(self):
        english = ".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.."
        digits = "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----."
        punctuation = ".-.-.- --..-- ---... ..--.. .----. -....- -..-. -.--. -.--.- .-..-. -...- .-.-. .--.-."
        for symbols, codes in (("ABCDEFGHIJKLMNOPQRSTUVWXYZ", english), ("0123456789", digits),
                               (".,:?'-/()\"=+@", punctuation), ("É", "..-.."), ("×", "-..-")):
            self.assertEqual(" ".join(morse.MORSE[c] for c in symbols), codes)
        opts = {"dot": "dit", "dash": "dah", "sep": "/"}
        self.assertEqual(result("encoding.morse", text="a é", mode="编码", **opts), "ditdah//ditditdahditdit")
        self.assertEqual(result("encoding.morse", text="ditdah//ditditdahditdit", **opts), "A É")
        self.assertFalse(run("encoding.morse", {"text": "A", "dot": "x", "dash": "xx"})["ok"])

    def test_unicode_single_pass_and_spacing(self):
        original = " \x00🙂 &lt; \\x41 \n"
        for style in ("\\uXXXX", "&#xXXXX;", "&#DDDD;", "U+XXXX"):
            with self.subTest(style=style):
                encoded = result("encoding.unicode", text=original, mode="编码", style=style)
                self.assertEqual(result("encoding.unicode", text=encoded), original)
                mixed = result("encoding.unicode", text=" A🙂 ", mode="编码", style=style, ascii_too=False)
                self.assertEqual(result("encoding.unicode", text=mixed), " A🙂 ")
        self.assertFalse(run("encoding.unicode", {"text": "\\ud800"})["ok"])
        self.assertFalse(run("encoding.unicode", {"text": "U+110000"})["ok"])

    def test_ook_and_corevalues_pairs(self):
        self.assertEqual(esolang.ook_to_bf(".? ?. .. !! !. .! !? ?!"), "><+-.,[]")
        self.assertEqual(esolang.run_bf(",.,.,.", b"AB"), b"AB\0")
        self.assertFalse(run("encoding.brainfuck", {"action": "Ook! → Brainfuck", "text": "Ook."})["ok"])
        self.assertFalse(run("encoding.brainfuck", {"action": "Ook! → Brainfuck", "text": "Ook? Ook?"})["ok"])
        self.assertEqual(result("encoding.corevalues", text="自由民主"), "A")
        for invalid in ("诚信", "诚信公正", "友善富强"):
            self.assertFalse(run("encoding.corevalues", {"text": invalid})["ok"])


class TestCalculationVectors(unittest.TestCase):
    def test_manifest_matches_all_callable_parameters(self):
        for tool in all_tools():
            fields = {field["id"]: field for field in tool["inputs"] + tool["options"]}
            with self.subTest(tool=tool["id"]):
                self.assertEqual(len(fields), len(tool["inputs"]) + len(tool["options"]))
                parameters = set(fields)
                if tool["traceWhen"] is not None:
                    parameters.add("_step")
                    for key, choices in tool["traceWhen"].items():
                        self.assertLessEqual(set(choices), set(fields[key]["choices"]))
                self.assertEqual(parameters, set(inspect.signature(tool["fn"]).parameters))
                for field in fields.values():
                    if "default" in field and "choices" in field:
                        self.assertIn(field["default"], field["choices"])
                    for key, choice in field.get("visibleWhen", {}).items():
                        self.assertIn(key, fields)
                        if "choices" in fields[key]:
                            allowed = set(choice if isinstance(choice, list) else [choice])
                            self.assertLessEqual(allowed, set(fields[key]["choices"]))
                for example in tool["examples"]:
                    self.assertLessEqual(set(example), set(fields))

    def test_classical_tables(self):
        letters = "abcdefghijklmnopqrstuvwxyz"
        self.assertEqual(result("classical.keyboard", text=letters, variant="字母表 → QWERTY"), "qwertyuiopasdfghjklzxcvbnm")
        self.assertEqual(result("classical.keyboard", text=" ".join(str(key) * n for key in range(2, 10)
                                                                   for n in range(1, 5 if key in (7, 9) else 4)),
                                variant="九宫格（重复次数）"), letters)
        self.assertFalse(run("classical.keyboard", {"text": "213", "variant": "九宫格（两位数）"})["ok"])
        self.assertFalse(run("classical.keyboard", {"text": "2222", "variant": "九宫格（重复次数）"})["ok"])
        self.assertEqual(result("classical.bacon", text="ijuvz", variant="24 字母", mode="编码"), "ABAAA ABAAA BAABB BAABB BABBB")
        self.assertEqual(result("classical.polybius", text="11 15; 24-55"), "aeiz")
        self.assertFalse(run("classical.polybius", {"text": "11 69 12"})["ok"])
        self.assertEqual(result("classical.vigenere", text="AKA", key="bc", mode="加密"), "BKC")

    def test_hill_integer_matrix(self):
        self.assertEqual(result("classical.hill", text="ACT", key="6 24 1 13 16 10 20 17 15", mode="加密"), "poh")
        self.assertEqual(result("classical.hill", text="poh", key="6 24 1 13 16 10 20 17 15"), "act")
        self.assertEqual(matrix.det([[0, 2, 1], [3, -1, 2], [5, 2, 0]]), 31)
        self.assertFalse(run("classical.hill", {"text": "one", "key": "3 3 2 5"})["ok"])

    def test_signed_arithmetic_and_elliptic_coordinates(self):
        for a, b in ((-240, 46), (240, -46), (-240, -46), (0, -11)):
            g, x, y = nt.egcd(a, b)
            self.assertEqual(g, math.gcd(a, b))
            self.assertEqual(a * x + b * y, g)
        self.assertEqual(nt.crt([-1, 3], [4, 6]), (3, 12))
        with self.assertRaises(ToolError):
            nt.crt([1, 2], [3])
        self.assertEqual(Curve(2, 3, 97).add((3, 6), (100, -91)), (80, 10))
        self.assertEqual(Curve(2, 3, 97).mul(1, (100, -91)), (3, 6))

    def test_crc32_table(self):
        for i, expected in enumerate(archive.CRC_TABLE):
            self.assertEqual(zlib.crc32(bytes([i]), 0xFFFFFFFF) ^ 0xFFFFFFFF, expected)


def png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


class TestFormatReferences(unittest.TestCase):
    def test_png_trns_compares_full_depth(self):
        header = struct.pack(">IIBBBBB", 2, 1, 16, 0, 0, 0, 0)
        gray = b"\x00\x12\x34\x12\x35"
        data = imagelib.PNG_SIG + png_chunk(b"IHDR", header) + png_chunk(b"tRNS", b"\x12\x34")
        data += png_chunk(b"IDAT", zlib.compress(gray)) + png_chunk(b"IEND", b"")
        self.assertEqual(imagelib.decode_png(data).pixels, [(18, 18, 18, 0), (18, 18, 18, 255)])
        truncated = data.replace(png_chunk(b"IDAT", zlib.compress(gray)), png_chunk(b"IDAT", zlib.compress(gray[:-1])))
        with self.assertRaisesRegex(ToolError, "图像数据不完整"):
            imagelib.decode_png(truncated)

    def test_bmp_channel_masks(self):
        offset = 70
        header = b"BM" + struct.pack("<IHHI", offset + 4, 0, 0, offset)
        dib = struct.pack("<IiiHHIIiiII", 56, 1, 1, 1, 32, 3, 4, 0, 0, 0, 0)
        masks = struct.pack("<IIII", 0xFF, 0xFF00, 0xFF0000, 0xFF000000)
        image = imagelib.decode_bmp(header + dib + masks + bytes((17, 34, 51, 68)))
        self.assertEqual(image.pixels, [(17, 34, 51, 68)])

    def test_gif_disposal(self):
        screen = b"GIF89a" + struct.pack("<HHBBB", 2, 1, 0x81, 0, 0)
        palette = bytes((0, 0, 0, 255, 0, 0, 0, 255, 0, 0, 0, 255))

        def single_pixel(x, color, disposal):
            gce = b"\x21\xf9\x04" + bytes((disposal << 2, 1, 0, 0, 0))
            descriptor = b"," + struct.pack("<HHHHB", x, 0, 1, 1, 0)
            codes = 4 | (color << 3) | (5 << 6)  # 清空、一个像素、结束，均为三位码。
            return gce + descriptor + b"\x02\x02" + codes.to_bytes(2, "little") + b"\x00"

        data = screen + palette
        for spec in ((0, 1, 1), (0, 2, 3), (1, 3, 2), (0, 2, 1)):
            data += single_pixel(*spec)
        gif = imagelib.decode_gif(data + b";")
        black, red, green, blue = [(0, 0, 0, 255), (255, 0, 0, 255), (0, 255, 0, 255), (0, 0, 255, 255)]
        self.assertEqual([f.pixels for f in gif.frames], [[red, black], [green, black], [red, blue], [green, black]])

    def test_pcap_byte_orders_and_interfaces(self):
        for order in ("<", ">"):
            with self.subTest(order=order):
                classic = struct.pack(order + "IHHIIII", 0xA1B23C4D, 2, 4, 0, 0, 65535, 1)
                classic += struct.pack(order + "IIII", 3, 250_000_000, 3, 3) + b"abc"
                self.assertEqual(pcap.parse_pcap(classic), [(3.25, 1, b"abc")])

                def block(kind, body):
                    length = len(body) + 12
                    return struct.pack(order + "II", kind, length) + body + struct.pack(order + "I", length)

                section = block(0x0A0D0D0A, struct.pack(order + "IHHq", 0x1A2B3C4D, 1, 0, -1))
                link1 = block(1, struct.pack(order + "HHI", 1, 0, 65535))
                res_ns = struct.pack(order + "HH", 9, 1) + b"\x09\0\0\0"
                link2 = block(1, struct.pack(order + "HHI", 101, 0, 65535) + res_ns)
                packet1 = block(6, struct.pack(order + "IIIII", 0, 0, 2_500_000, 3, 4) + b"one\0")
                packet2 = block(6, struct.pack(order + "IIIII", 1, 0, 1_500_000_000, 3, 3) + b"two\0")
                trace = section + link1 + link2 + packet1 + packet2
                self.assertEqual(pcap.parse_pcap(trace), [(2.5, 1, b"one"), (1.5, 101, b"two")])
                with self.assertRaises(ToolError):
                    pcap.parse_pcap(trace[:-1])

    def test_usb_keyboard_report_state(self):
        def report(mod, *keys):
            return bytes((mod, 0, *keys)).ljust(8, b"\0")

        reports = [report(0, 4, 5), report(0, 4, 5), report(0), report(2, 4, 30), report(0),
                   report(0, 0x39), report(0, 0x39, 6), report(2, 7)]
        self.assertEqual(pcap.decode_usb_keyboard(reports), "abA!Cd")
        self.assertEqual("".join(pcap.USB_KEYS[k] for k in range(4, 30)), "abcdefghijklmnopqrstuvwxyz")

    def test_zip_streamed_sizes_and_crc(self):
        class NonSeekable(io.BytesIO):
            def seek(self, *args, **kwargs):
                raise OSError("stream")

        buf = NonSeekable()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as f:
            f.writestr("note.txt", b"ordinary data")
        output = result("forensics.zip", file=buf.getvalue())
        saved = next(o for o in output["items"] if o["type"] == "file")
        self.assertEqual(std_base64.b64decode(saved["data"]), b"ordinary data")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_STORED) as f:
            f.writestr("note.txt", b"ordinary data")
        broken = buf.getvalue().replace(b"ordinary data", b"Ordinary data")
        self.assertFalse(any(o["type"] == "file" for o in result("forensics.zip", file=broken)["items"]))

    def test_pe_section_offset_and_pyc_version(self):
        pe = bytearray(64 + 24 + 104 + 40)
        pe[:2] = b"MZ"
        struct.pack_into("<I4sHH", pe, 60, 64, b"PE\0\0", 0x14C, 1)
        struct.pack_into("<H", pe, 64 + 20, 104)
        struct.pack_into("<H", pe, 64 + 24, 0x10B)
        struct.pack_into("<8sII", pe, 64 + 24 + 104, b".text", 123, 0x1000)
        self.assertEqual(parse_pe(pe)[1], [[".text", "0x1000", 123]])
        current = importlib.util.MAGIC_NUMBER
        version = "%d.%d" % sys.version_info[:2]
        self.assertEqual(dict(result("reverse.pyc", file=current)["items"])["Python 版本"], version)
        self.assertEqual(dict(result("reverse.pyc", file=b"\x2b\x0e\r\n")["items"])["Python 版本"], "3.14")

    def test_protocol_analysis_lengths(self):
        response = result("ics.modbus", text="00010000000701030400010203")
        self.assertEqual(response["items"][0]["rows"][0], [1, "3 读保持寄存器", "读寄存器响应，值 [1, 515]"])
        short = result("ics.modbus", text="0001000000070103040001")
        self.assertIn("实际长度不符", short["items"][0]["rows"][0][2])

        request = result("ics.s7", text="320100000400000e00000401120a10020001000084000000")
        self.assertEqual(request["rows"][0], ["作业请求", "读变量", "区域：DB 数据块"])
        ack = result("ics.s7", text="3203000004000002000000000400")
        self.assertEqual(ack["rows"][0], ["确认带数据", "读变量", ""])

    def test_trailing_whitespace_and_pixel_values(self):
        data = "a text " + " \t  \t  " + "\r\nlast line"
        # 只统计第一行末尾的八个字符，解出 0b00100100。
        self.assertEqual(dict(result("stego.whitespace", text=data)["items"])["二进制"], "00100100")
        self.assertFalse(run("stego.pixels", {"text": "(-1, 0, 255)"})["ok"])
        self.assertFalse(run("stego.pixels", {"text": "(0, 0, 256)"})["ok"])


if __name__ == "__main__":
    unittest.main()
