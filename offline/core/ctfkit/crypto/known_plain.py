"""已知明文的短样本演算。显示已知条件、依赖假设的推断和未定项。"""

import math
import re
import string

from ..registry import ToolError, field, text_input, tool
from ..util import fields, parse_hex, table
from .matrix import det, inverse_mod


def byte_label(n):
    return "??" if n is None else f"{n:02x}"


def preview(values):
    if None not in values:
        try:
            decoded = bytes(values).decode("utf-8")
            if decoded.isprintable():
                return decoded
        except UnicodeDecodeError:
            pass
    return "".join("□" if n is None else chr(n) if 32 <= n <= 126 else f"\\x{n:02x}" for n in values)


@tool("modern.known_plain", "已知明文攻击 · XOR 演算", "modern", "3.2.2",
      summary="对齐已知明文与异或密文，逐字节推导密钥流，核对单字节或指定周期假设。",
      principle="""
      **先试一次**。输入密文 62 4f 46 46 45，已知开头是 Hel，偏移为 0。H 的十六进制为 48。
      因为 48 ⊕ 62 = 2a，所以第一个位置使用了 2a。下两个位置也给出 2a。

      - 周期填 0 时，只能确定已知位置。后两字节标成 ??，预览为 Hel□□。
      - 若额外知道这是单字节重复 XOR，把周期改为 1。每个位置用同一字节 2a，于是得到 Hello。
      - 周期为 3 时，位置 0、3、6 共用一项，1、4、7 共用下一项。没有观察到的项仍然留空。

      **如何验证**。把推导的密钥字节和已知明文重新异或，对照原密文。回代成功说明条件相容，不能证明猜的明文或周期正确。
      留下一段未参与计算的已知内容做独立核对。未知位置用方框表示，非 ASCII 的不完整字节按十六进制显示。

      偏移从第 0 个字节开始。UTF-8 中汉字可能占多个字节。十六进制明文可以用 ?? 跳过一个字节。
      这种关系适用于教学用的异或模型。已知部分明文并不能直接推出 AES 密钥，也不能据此还原任意压缩包。
      """,
      flowchart=["将明文对齐到字节偏移", "Kᵢ = Cᵢ ⊕ Pᵢ", "按给定周期合并", "检查同位冲突", "回代与标记未知项"],
      inputs=[text_input("密文（十六进制，最多 128 字节）", "62 4f 46 46 45"),
              text_input("已知的明文片段", "Hel", id="plain")],
      options=[field("format", "segmented", "明文格式", "文本", choices=["文本", "十六进制"]),
               field("offset", "number", "明文起点（字节，从 0 起）", 0, min=0, max=127),
               field("period", "number", "假设的重复周期（0 表示不假设）", 0, min=0, max=128)],
      examples=[{"text": "62 4f 46 46 45", "plain": "Hel", "period": 0},
                {"text": "62 4f 46 46 45", "plain": "Hel", "period": 1},
                {"text": "0f 0d 17 04 00 0c 0e 09", "plain": "OTE", "offset": 1, "period": 3},
                {"text": "62 4f 46 46 45", "plain": "48 ?? 6c", "format": "十六进制"}],
      keywords=["KPA", "known plaintext", "明密文对", "异或", "密钥流", "单字节", "周期"], trace_when={}, live=False)
def xor_pairs(text, plain, format, offset, period, *, _step=None):
    if len(text) > 1200 or len(plain) > 1200:
        raise ToolError("请输入不超过 128 字节的教学片段")
    cipher = parse_hex(text)
    if not 1 <= len(cipher) <= 128:
        raise ToolError("请填 1～128 个密文字节，例如 62 4f 46 46 45")
    if format == "文本":
        values = list(plain.encode("utf-8"))
    else:
        raw = "".join(plain.split())
        if not re.fullmatch(r"(?:[0-9a-fA-F]{2}|\?\?)+", raw):
            raise ToolError("明文请每两位填一个十六进制字节，未知字节用 ??")
        values = [None if raw[i:i + 2] == "??" else int(raw[i:i + 2], 16) for i in range(0, len(raw), 2)]
    if not any(v is not None for v in values):
        raise ToolError("至少需要一个已知明文字节")
    if offset + len(values) > len(cipher):
        raise ToolError(f"片段有 {len(values)} 字节，从偏移 {offset} 开始会超出 {len(cipher)} 字节密文，请检查偏移和格式")
    known = {offset + i: n for i, n in enumerate(values) if n is not None}
    width = period or len(cipher)
    stream, first = [None] * width, {}
    if _step:
        _step("对齐已知片段", "实际位置 i = 偏移 + 片段内字节编号", offset=offset, period=period,
              cipher_size=len(cipher), known_positions=list(known))
    for i, p in known.items():
        slot = i % width
        k = cipher[i] ^ p
        if slot in first and stream[slot] != k:
            raise ToolError(f"周期 {period} 冲突。偏移 {first[slot]} 与 {i} 同属第 {slot} 项，"
                            f"却分别推出 {stream[slot]:02x} 和 {k:02x}。请核对明文、偏移，或把周期改为 0。")
        stream[slot] = k
        first.setdefault(slot, i)
        if _step:
            _step(f"偏移 {i} · 推导密钥字节", "K = C ⊕ P，同一周期位置必须给出相同结果",
                  i=i, C=byte_label(cipher[i]), P=byte_label(p), slot=slot, K=byte_label(k))
    output, rows = [], []
    for i, c in enumerate(cipher):
        slot = i % width
        k = stream[slot]
        p = c ^ k if k is not None else None
        output.append(p)
        status = "已知" if i in known else "按周期推算" if p is not None else "未知"
        rows.append([i, byte_label(c), byte_label(known.get(i)), slot, byte_label(k), byte_label(p), status])
        if _step and i not in known and i < 16:
            _step(f"偏移 {i} · {status}", "已有 K 时计算 P = C ⊕ K，缺少 K 则保留 ??",
                  i=i, C=byte_label(c), slot=slot, K=byte_label(k), P=byte_label(p))
    checked = sum((p ^ stream[i % width]) == cipher[i] for i, p in known.items())
    unknown = output.count(None)
    if _step:
        _step("回代核对", "逐项检查 P ⊕ K = C，另计未知项和推算项",
              verified=checked, inferred=len(output) - unknown - checked, unknown=unknown, preview=preview(output))
    return [fields([["明文预览", preview(output)], ["密钥流片段" if not period else "周期密钥（假设）", " ".join(map(byte_label, stream))],
                    ["明文字节", " ".join(map(byte_label, output))], ["已知位置回代", f"{checked} / {len(known)}"],
                    ["按周期推算", len(output) - unknown - checked], ["未知字节", unknown]]),
            table(["偏移", "密文 C", "已知 P", "密钥位置", "密钥 K", "结果 P", "依据"], rows),
            "回代只检查已知部分。请再用独立片段核对周期假设。" if period else "未假设重复，无法从已知部分推出其他位置。"]


def letters(text):
    if not text or len(text) > 128 or not all(c in string.ascii_letters for c in text):
        raise ToolError("请用 1～128 个 A 至 Z 的英文字母，不加空格，保持明密文逐字母对齐")
    return [ord(c) - 65 for c in text.upper()]


def alphabet(values):
    return "".join("□" if n is None else chr(n % 26 + 65) for n in values)


_CIPHERS = ["凯撒", "维吉尼亚", "仿射", "希尔 2×2"]


@tool("classical.known_plain", "已知明文攻击 · 古典密码", "classical", "3.1",
      summary="由已知明文前缀与对应密文核对凯撒、维吉尼亚、仿射或二阶希尔的教学参数。",
      principle="""
      **从字母开始**。A 记成 0，B 记成 1，依次到 Z 的 25。明文从密文首字母对齐，输入只保留英文字母。
      如果只知道中间一段，先把密文截到同一起点。维吉尼亚需要按密钥起点对齐，希尔需要从完整的分组开始。

      - 凯撒每个字母移动同样的格数。用第一个明密文对计算位移，再用剩余已知字母核对。
      - 维吉尼亚每个位置的位移是 (密文序号 − 明文序号) mod 26。按填写的周期合并位移，未观察到的位置显示 □。
      - 仿射公式为 C = aP + b (mod 26)。对每个可逆的 a 用第一对求 b，再验证其余字母。候选不唯一时补充已知字母。
      - 二阶希尔将两个连续字母排成一列。由两列组成 P 和 C，若 P 有模逆，求 K = C × P⁻¹ (mod 26)。依次尝试已知完整列对，最后回代所有列。

      这里显示的是与已知条件相容的参数。把未参与计算的部分和独立原文对照，才能进一步确认。
      """,
      flowchart=["字母映射到 0～25", "按已知前缀配对", "求位移或矩阵", "回代已知片段", "还原可确定位置"],
      inputs=[text_input("密文字母（从对应的明文起点开始）"), text_input("已知明文前缀", id="plain")],
      options=[field("mode", "select", "古典算法", "凯撒", choices=_CIPHERS),
               field("period", "number", "已知密钥周期（字母数）", 3, min=1, max=32, visible_when={"mode": "维吉尼亚"})],
      examples=[{"mode": "凯撒", "text": "KHOOR", "plain": "HE"},
                {"mode": "维吉尼亚", "text": "RIJVS", "plain": "HEL", "period": 3},
                {"mode": "仿射", "text": "IHHWVC", "plain": "AF"},
                {"mode": "希尔 2×2", "text": "HIATWS", "plain": "HELP"}],
      keywords=["KPA", "已知明文", "Hill", "Affine", "Vigenere", "Caesar", "密钥矩阵"], trace_when={}, live=False)
def classical_pairs(text, plain, mode, period=3, *, _step=None):
    c, p = letters(text), letters(plain)
    if len(p) > len(c):
        raise ToolError("已知明文不能长于密文")
    if _step:
        _step("按首字母对齐", "A = 0，B = 1，…，Z = 25", algorithm_name=mode, P=p, C=c[:len(p)])
    if mode in ("凯撒", "维吉尼亚"):
        size = 1 if mode == "凯撒" else period
        key, rows = [None] * size, []
        for i, x in enumerate(p):
            k, j = (c[i] - x) % 26, i % size
            if key[j] is not None and key[j] != k:
                raise ToolError(f"第 {i + 1} 个字母所需位移和先前冲突，请核对已知片段或周期")
            key[j] = k
            rows.append([i + 1, plain[i], text[i], x, c[i], j, k])
            if _step:
                _step(f"第 {i+1} 个字母", "K[i mod 周期] = (C − P) mod 26", C=c[i], P=x, slot=j, shift=k)
        out = [None if key[i % size] is None else (v - key[i % size]) % 26 for i, v in enumerate(c)]
        if _step:
            _step("用位移还原", "P = (C − K) mod 26，未定位的字母保留方框", shifts=key, preview=alphabet(out))
        return [fields([["位移" if mode == "凯撒" else "周期密钥", key[0] if mode == "凯撒" else alphabet(key)],
                        ["明文预览", alphabet(out)], ["前缀回代一致", "是" if p == out[:len(p)] else "否"]]),
                table(["序号", "明文", "密文", "P", "C", "密钥位置", "位移"], rows)]
    if mode == "仿射":
        rows = []
        for a in range(1, 26):
            if math.gcd(a, 26) != 1:
                continue
            b = (c[0] - a * p[0]) % 26
            matches = all((a * x + b) % 26 == c[i] for i, x in enumerate(p))
            if _step:
                _step(f"核对乘数 {a}", "b = (C₀ − a × P₀) mod 26，回代所有已知字母", a=a, b=b, matches=matches)
            if matches:
                inv = pow(a, -1, 26)
                rows.append([a, b, alphabet([(v - b) * inv for v in c])])
        if not rows:
            raise ToolError("没有可逆仿射参数符合全部已知字母，请检查明文和对齐位置")
        return [fields([["相容参数组数", len(rows)], ["判定", "唯一相容" if len(rows) == 1 else "仍有多解，请补充已知字母"]]),
                table(["乘数 a", "偏移 b", "明文候选"], rows)]
    if len(c) % 2 or len(p) % 2 or len(p) < 4:
        raise ToolError("二阶希尔要求密文和已知明文都是偶数个字母，至少需要两列已知明文（4 个字母）")

    def columns(values, i, j):
        return [[values[i], values[j]], [values[i+1], values[j+1]]]

    def product(matrix, col):
        return [sum(a * b for a, b in zip(row, col)) % 26 for row in matrix]

    def apply(matrix, values):
        return [n for i in range(0, len(values), 2) for n in product(matrix, values[i:i+2])]

    for i in range(0, len(p), 2):
        for j in range(i+2, len(p), 2):
            P = columns(p, i, j)
            if math.gcd(det(P), 26) != 1:
                continue
            C, inv = columns(c, i, j), inverse_mod(P)
            K = [product(list(zip(*inv)), row) for row in C]
            if _step:
                _step("选择可逆的两列", "gcd(det(P), 26) = 1", columns=[i//2+1, j//2+1], P=P, determinant=det(P), inverse=inv)
                _step("恢复二阶矩阵", "K = C × P⁻¹ mod 26", C=C, K=K)
            if apply(K, p) != c[:len(p)]:
                raise ToolError("推算的矩阵与其他明密文对不相符，请核对分组和前缀")
            if math.gcd(det(K), 26) != 1:
                raise ToolError("推算出的密钥矩阵不可逆，请核对明密文对")
            out = alphabet(apply(inverse_mod(K), c))
            if _step:
                _step("回代并验算", "验证 K × P，再算 P′ = K⁻¹ × C mod 26", verified_letters=len(p), plaintext=out)
            return [fields([["密钥矩阵（按行）", " ".join(str(v) for row in K for v in row)], ["明文预览", out],
                            ["已核对字母数", len(p)]]),
                    table(["矩阵", "第一行", "第二行"], [[name, str(m[0]), str(m[1])] for name, m in
                          [("P", P), ("P 的模逆", inv), ("C", C), ("K", K)]])]
    raise ToolError("当前找不到可逆的两列，请补充更多对齐的已知字母，或换一组可逆的明文列")
