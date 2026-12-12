"""Small alphabets and formats. Each function also runs as a standalone example."""

import math
import string
import struct
import zlib
from collections import Counter


def single_xor(data, fragment):
    """遍历每一个字节值。fragment 是已知片段，传入 b'' 会列出全部结果。"""
    matches = []
    for key in range(256):
        plain = bytes(value ^ key for value in data)
        if fragment in plain:
            matches.append((f"0x{key:02x}", plain))
    return matches


def caesar_rows(text):
    """把英文字母当成环，依次左移 0～25 位。"""
    letters = string.ascii_lowercase
    rows = []
    for k in range(26):
        moved = letters[-k:] + letters[:-k]
        mapping = str.maketrans(letters + letters.upper(), moved + moved.upper())
        rows.append((k, text.translate(mapping)))
    return rows


def affine_rows(ciphertext, fragment):
    """只枚举与 26 互素的乘数，筛选包含已知单词的行。"""
    rows = []
    for a in range(1, 26):
        if math.gcd(a, 26) != 1:
            continue
        inv = pow(a, -1, 26)
        for b in range(26):
            result = ""
            for char in ciphertext.lower():
                if "a" <= char <= "z":
                    x = inv * (ord(char) - 97 - b) % 26
                    result += chr(97 + x)
                else:
                    result += char
            if fragment in result:
                rows.append((a, b, result))
    return rows


def rails(text, zigzag):
    """从每个位置所在的行号构造读取顺序，再把字符放回原位。"""
    rows = []
    for k in range(2, len(text)):
        cycle = 2 * (k - 1)
        line = []
        for i in range(len(text)):
            r = i % cycle
            line.append(min(r, cycle - r) if zigzag else i % k)
        order = sorted(range(len(text)), key=lambda i: line[i])
        output = [""] * len(text)
        for pos, char in zip(order, text):
            output[pos] = char
        rows.append((k, "".join(output)))
    return rows


def printable_shifts(ciphertext, fragment):
    """在感叹号到波浪号之间循环左移。"""
    rows = []
    for k in range(94):
        plain = "".join(chr(33 + (ord(c) - 33 - k) % 94) if 33 <= ord(c) <= 126 else c
                        for c in ciphertext)
        if fragment in plain:
            rows.append((k, plain))
    return rows


def two_shifts(text, fragment):
    """字母与数字的位移可以不同，两个循环分别控制它们。"""
    rows = []
    for k in range(26):
        for d in range(10):
            result = ""
            for c in text:
                if "0" <= c <= "9":
                    result += chr(48 + (ord(c) - 48 - d) % 10)
                elif c in string.ascii_letters:
                    base = 65 if c.isupper() else 97
                    result += chr(base + (ord(c) - base - k) % 26)
                else:
                    result += c
            if fragment in result:
                rows.append((k, d, result))
    return rows


def period_ioc(text, maximum):
    """重合指数等于从列中无放回抽两个字母，恰好相同的概率。"""
    letters = "".join(c for c in text.lower() if "a" <= c <= "z")
    scores = []
    for period in range(1, min(maximum, len(letters) // 2) + 1):
        total = 0
        for j in range(period):
            column = letters[j::period]
            pairs = sum(n * (n - 1) for n in Counter(column).values())
            total += pairs / (len(column) * (len(column) - 1))
        scores.append((period, round(total / period, 4)))
    return scores


def byte_bases(tokens):
    """同一组不带前缀的数字可以按多种进制解释。"""
    outputs = []
    for base in range(2, 37):
        if any(int(c, 36) >= base for token in tokens for c in token):
            continue
        values = [int(s, base) for s in tokens]
        if all(0 <= n <= 255 for n in values):
            outputs.append((base, bytes(values)))
    return outputs


def bit_alignments(bits, fragment):
    """每次只翻转单个字节的位序，反色时再异或 255。"""
    rows = []
    for offset in range(8):
        for direction in (1, -1):
            chunks = [bits[i:i + 8] for i in range(offset, len(bits) - 7, 8)]
            raw = bytes(int(chunk[::direction], 2) for chunk in chunks)
            for mask in (0, 255):
                result = bytes(v ^ mask for v in raw)
                if fragment in result:
                    rows.append((offset, "MSB" if direction == 1 else "LSB", mask, result))
    return rows


def rotations(data):
    """8 位的循环右移，移出低位接回高位。"""
    rows = []
    for k in range(8):
        moved = bytes(((v >> k) | (v << (8 - k))) & 255 for v in data)
        rows.append((k, moved.hex(" "), moved))
    return rows


def short_hash_groups(bits):
    """把固定的 16 张卡片放入 4、8 或 16 个抽屉。"""
    if bits not in (2, 3, 4):
        raise ValueError("请选择 2、3 或 4 位")
    groups = [[] for _ in range(2 ** bits)]
    for n in range(16):
        card = "ABCD"[n // 4] + "ABCD"[n % 4]
        groups[(5 * n + 1) % len(groups)].append(card)
    return groups


def png_height():
    """仅在一份固定的 PNG 头部样本中，核对 1～16 的高度值。"""
    header = b"IHDR" + struct.pack(">II5B", 3, 2, 8, 2, 0, 0, 0)
    recorded = zlib.crc32(header)
    rows = []
    for height in range(1, 17):
        test = b"IHDR" + struct.pack(">II5B", 3, height, 8, 2, 0, 0, 0)
        if zlib.crc32(test) == recorded:
            rows.append((height, f"{recorded:08x}"))
    return rows


def image_planes(values):
    """把八个灰度像素的同一位拼在一起，比较各位平面。"""
    rows = []
    for bit in range(8):
        binary = "".join(str((v >> bit) & 1) for v in values)
        rows.append((bit, binary, int(binary, 2)))
    return rows


def pixel_sizes(count):
    """每个像素用一次，画布宽度必须整除总数。"""
    rows = []
    for width in range(1, math.isqrt(count) + 1):
        if count % width == 0:
            height = count // width
            rows.append((width, height))
            if width != height:
                rows.append((height, width))
    return sorted(rows)


def bacon_symbols(bits):
    """分别假定 0 或 1 表示 A，按 26 字母版本的培根表还原。"""
    if set(bits) - set("01") or len(bits) % 5:
        raise ValueError("每组需要 5 个二进制数字")
    rows = []
    for mask in (0, 31):
        values = [int(bits[i:i + 5], 2) ^ mask for i in range(0, len(bits), 5)]
        rows.append((mask, "".join(chr(65 + n) if n < 26 else "?" for n in values)))
    return rows


def try_text_codecs(data):
    """逐一尝试本地文字编码，只保留可以严格解码的解释。"""
    possible = []
    for name in ("ascii", "utf-8", "utf-16-le", "utf-16-be", "latin-1"):
        try:
            possible.append((name, data.decode(name)))
        except UnicodeDecodeError:
            continue
    return possible
