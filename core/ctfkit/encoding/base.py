"""Base 系列编码（教材 1.1.1～1.1.4）：Base64、Base32、Base16、Base58、Base62、Base85、Base91、Base92。

这些编码的共同思路：把字节看成一串二进制位（或一个大整数），
再按固定的“码表”换成可打印字符。码表大小决定了名字：Base64 用 64 个字符。
"""

import base64
import binascii
import re

from ..registry import TRACE_ITEMS, ToolError, field, mode, text_input, tool
from ..util import B64_STD, INPUT_FORMATS, b64decode, padded_base_input, show_both, to_bytes

B64_URL = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
B32_STD = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
B58_BTC = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
B62 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"


def _check_table(table, size, *, padded=False):
    if not isinstance(table, str):
        raise ToolError("码表必须是文本")
    if len(table) != size:
        raise ToolError("码表应为 %d 个字符，当前为 %d 个" % (size, len(table)))
    if len(set(table)) != size:
        raise ToolError("码表中有重复字符")
    if any(c.isspace() for c in table):
        raise ToolError("码表不能包含空白字符")
    if padded and "=" in table:
        raise ToolError("码表不能包含填充符 =")


def _translate(s, src, dst):
    return s.translate(str.maketrans(src, dst))


# ---------------------------------------------------------------- Base64

def b64encode(data, table=B64_STD):
    return _translate(base64.b64encode(data).decode("ascii"), B64_STD, table)


@tool(
    "encoding.base64", "Base64 编码 / 解码", "encoding", "1.1.1",
    trace_when={},
    summary="最常见的编码；支持 URL 安全码表与自定义码表（换表 Base64）",
    flowchart=["选择标准、URL 安全或自定义码表", "把字符换成 6 位索引", "按 8 位还原字节", "显示文本或字节内容"],
    principle="""
    Base64 把每 3 个字节（24 位）分成 4 组、每组 6 位，每组的值 0～63 去码表里查一个字符。
    最后不足 3 个字节时补 0，并用 `=` 把结果补到 4 的倍数。
    解码时会忽略空白，也允许省略末尾全部的 `=`。

    **怎么认出来**：只含 `A-Z a-z 0-9 + /`，末尾可能有 1～2 个 `=`，长度是 4 的倍数。
    `flag{` 编码后以 `ZmxhZ` 开头。

    **换表 Base64**：出题人把 64 个字符打乱顺序。知道新码表后，选择“自定义”并填入即可。
    逆向题里看到一段 64 个不重复字符的字符串，通常就是新码表。

    标准码表下 `SGk=` 解码为 `48 69` 两个字节，按 ASCII 读取为 `Hi`。末尾的 `=` 标记最后一组少了一个原始字节。
    """,
    inputs=[text_input(placeholder="ZmxhZ3toZWxsb30=")],
    options=[
        mode(default="解码"),
        field("table", "select", "码表", default="标准", choices=["标准", "URL 安全", "自定义"]),
        field("custom", "string", "自定义码表", default="", placeholder="64 个不重复的字符",
              help="码表不含空白或填充符 =", visible_when={"table": "自定义"}),
        field("input_format", "segmented", "输入格式", default="文本", choices=INPUT_FORMATS,
              visible_when={"mode": "编码"}),
    ],
    examples=[{"text": "ZmxhZ3toZWxsb30=", "mode": "解码"}, {"text": "flag{hello}", "mode": "编码"}],
    keywords=["base64", "b64", "换表"],
)
def base64_tool(text, mode="解码", table="标准", custom="", input_format="文本", *, _step=None):
    t = {"标准": B64_STD, "URL 安全": B64_URL}.get(table, custom)
    _check_table(t, 64, padded=True)
    if mode == "编码":
        data = to_bytes(text, input_format)
        encoded = b64encode(data, t)
        if _step:
            _base64_steps(_step, data, encoded, t, mode)
        return encoded
    data = b64decode(text, t)
    if _step:
        _base64_steps(_step, data, "".join(text.split()), t, mode)
    return show_both(data)


def _base64_steps(step, data, encoded, alphabet, mode):
    encode = mode == "编码"
    step("读取输入", "把输入读成字节" if encode else "去除输入中的空白", mode=mode,
         alphabet=alphabet, **({"data": data} if encode else {"encoded": encoded}))
    for offset in range(0, min(len(encoded), 4 * TRACE_ITEMS), 4):
        chars = encoded[offset:offset + 4]
        indices = [alphabet.index(ch) for ch in chars.rstrip("=")]
        block = offset // 4
        step("第 %d 组" % (block + 1), "每 6 位查一次码表，末组用 = 对齐" if encode else "查表得到 6 位值，再按 8 位还原字节",
             group=chars, indices=indices, bits=" ".join(format(n, "06b") for n in indices), data=data[3 * block:3 * block + 3])
    step("输出结果", "拼接所有分组", **({"result": encoded} if encode else {"result": data}))


# ---------------------------------------------------------------- Base32

def b32decode(text, table=B32_STD, *, casefold=False):
    data = padded_base_input(text, table, B32_STD, 8, casefold=casefold)
    try:
        return base64.b32decode(data)
    except binascii.Error:
        raise ToolError("长度不对：去掉 = 后的字符数不可能由 Base32 产生") from None


@tool(
    "encoding.base32", "Base32 编码 / 解码", "encoding", "1.1.2",
    summary="大写字母 A-Z 与数字 2-7，常以多个 = 结尾",
    principle="""
    Base32 每 5 个字节（40 位）分成 8 组、每组 5 位，查 32 个字符的码表。
    结果长度是 8 的倍数，不足时用 `=` 补齐，所以末尾常见 1、3、4、6 个 `=`。
    解码时会忽略空白，也允许省略末尾全部的 `=`。标准码表兼容 ASCII 小写字母。

    **怎么认出来**：只含大写字母和数字 `2-7`（没有 0、1、8、9）。
    """,
    inputs=[text_input(placeholder="MZWGCZ33NBSWY3DPPU======")],
    options=[
        mode(default="解码"),
        field("custom", "string", "自定义码表", default="", placeholder="留空使用标准码表（32 个字符）",
              help="码表不含空白或填充符 ="),
        field("input_format", "segmented", "输入格式", default="文本", choices=INPUT_FORMATS,
              visible_when={"mode": "编码"}),
    ],
    examples=[{"text": "MZWGCZ33NBSWY3DPPU======", "mode": "解码"}],
    keywords=["base32", "b32"],
)
def base32_tool(text, mode="解码", custom="", input_format="文本"):
    t = custom or B32_STD
    _check_table(t, 32, padded=True)
    if mode == "编码":
        return _translate(base64.b32encode(to_bytes(text, input_format)).decode("ascii"), B32_STD, t)
    return show_both(b32decode(text, t, casefold=not custom))


# ---------------------------------------------------------------- Base16

@tool(
    "encoding.base16", "Base16（十六进制）", "encoding", "1.1.3",
    summary="每个字节写成两位十六进制",
    principle="""
    Base16 就是十六进制：每个字节（8 位）分成两个 4 位，每 4 位用 `0-9 A-F` 中的一个字符表示。
    结果长度是原来的 2 倍。解码时会忽略空格、`0x`、`\\x` 等分隔写法。
    """,
    inputs=[text_input(placeholder="666C61677B6865787D")],
    options=[mode(default="解码"),
             field("upper", "switch", "大写字母", default=True, visible_when={"mode": "编码"}),
             field("sep", "string", "分隔符", default="", placeholder="如空格", visible_when={"mode": "编码"})],
    examples=[{"text": "666C61677B6865787D", "mode": "解码"}],
    keywords=["hex", "base16", "十六进制"],
)
def base16_tool(text, mode="解码", upper=True, sep=""):
    from ..util import parse_hex
    if mode == "编码":
        h = text.encode("utf-8").hex()
        if upper:
            h = h.upper()
        return sep.join(h[i:i + 2] for i in range(0, len(h), 2))
    return show_both(parse_hex(text))


# ---------------------------------------------------------------- 大整数类：Base58、Base62

def int_encode(data, table):
    n = int.from_bytes(data, "big")
    out = []
    while n:
        n, r = divmod(n, len(table))
        out.append(table[r])
    pad = len(data) - len(data.lstrip(b"\0"))        # 开头的 0 字节各记作一个码表首字符
    return table[0] * pad + "".join(reversed(out))


def int_decode(text, table):
    s = re.sub(r"\s", "", text)
    n = 0
    for c in s:
        i = table.find(c)
        if i < 0:
            raise ToolError("包含码表以外的字符：%s" % c)
        n = n * len(table) + i
    pad = len(s) - len(s.lstrip(table[0]))
    body = n.to_bytes((n.bit_length() + 7) // 8, "big") if n else b""
    return b"\0" * pad + body


@tool(
    "encoding.base58", "Base58 编码 / 解码", "encoding", "1.1.4",
    summary="比特币地址使用的编码，去掉了容易看错的 0 O I l",
    principle="""
    Base58 把整段数据看成一个大整数，不断除以 58，余数去码表里查字符（与进制转换完全相同）。
    码表去掉了 `0`、`O`、`I`、`l` 四个容易混淆的字符，也没有 `+` `/`。

    **怎么认出来**：只含字母和数字，但其中没有 `0 O I l`。
    开头的 0 字节各编码成一个 `1`。
    """,
    inputs=[text_input(placeholder="StV1DL6CwTryKyV")],
    options=[mode(default="解码"),
             field("custom", "string", "自定义码表", default="", placeholder="留空使用比特币码表"),
             field("input_format", "segmented", "输入格式", default="文本", choices=INPUT_FORMATS,
                   visible_when={"mode": "编码"})],
    examples=[{"text": "StV1DL6CwTryKyV", "mode": "解码"}],
    keywords=["base58", "bitcoin"],
)
def base58_tool(text, mode="解码", custom="", input_format="文本"):
    t = custom or B58_BTC
    _check_table(t, 58)
    if mode == "编码":
        return int_encode(to_bytes(text, input_format), t)
    return show_both(int_decode(text, t))


@tool(
    "encoding.base62", "Base62 编码 / 解码", "encoding", "1.1.4",
    summary="只用数字与大小写字母，常见于短链接",
    principle="""
    与 Base58 相同的大整数做法，码表为 `0-9 A-Z a-z` 共 62 个字符，没有任何符号。
    不同网站的码表顺序可能不同（如小写在前），解不出来时试试自定义码表。
    """,
    inputs=[text_input()],
    options=[mode(default="解码"),
             field("custom", "string", "自定义码表", default="", placeholder="留空使用 0-9A-Za-z"),
             field("input_format", "segmented", "输入格式", default="文本", choices=INPUT_FORMATS,
                   visible_when={"mode": "编码"})],
    examples=[{"text": "flag{62}", "mode": "编码"}],
    keywords=["base62"],
)
def base62_tool(text, mode="解码", custom="", input_format="文本"):
    t = custom or B62
    _check_table(t, 62)
    if mode == "编码":
        return int_encode(to_bytes(text, input_format), t)
    return show_both(int_decode(text, t))


# ---------------------------------------------------------------- Base85

def b85decode(text, variant="ASCII85"):
    s = re.sub(r"\s", "", text)
    if variant == "ASCII85":
        if s.startswith("<~"):
            if not s.endswith("~>"):
                raise ToolError("ASCII85 缺少 ~> 结束标记")
            s = s[2:]
        if s.endswith("~>"):
            s = s[:-2]
        tail = s.rsplit("z", 1)[-1]
        decoder = base64.a85decode
    else:
        tail = s
        decoder = base64.b85decode
    if len(tail) % 5 == 1:
        raise ToolError("%s 末组至少需要两个字符" % variant)
    try:
        return decoder(s)
    except ValueError as e:
        raise ToolError("无法按 %s 解码：%s" % (variant, e)) from None


@tool(
    "encoding.base85", "Base85 / ASCII85", "encoding", "1.1.4",
    summary="每 4 字节编码成 5 个字符；有 ASCII85 与 RFC 1924 两种码表",
    principle="""
    Base85 把每 4 个字节看成一个 32 位整数，用 85 进制写成 5 位，所以只膨胀 25%（Base64 是 33%）。

    - **ASCII85**（Adobe，PDF 中常见）：码表是 ASCII 33 `!` 到 117 `u`，全 0 的 4 字节缩写为 `z`，
      常用 `<~` 和 `~>` 包起来；
    - **RFC 1924**（Python `base64.b85encode`）：码表是 `0-9 A-Z a-z` 加 23 个符号。

    **怎么认出来**：字符种类非常多，包含各种标点符号。
    """,
    inputs=[text_input(placeholder="<~Ao(mgHXSlkI/~>")],
    options=[mode(default="解码"),
             field("variant", "segmented", "码表", default="ASCII85", choices=["ASCII85", "RFC 1924"]),
             field("input_format", "segmented", "输入格式", default="文本", choices=INPUT_FORMATS,
                   visible_when={"mode": "编码"})],
    examples=[{"text": "<~Ao(mgHXSlkI/~>", "mode": "解码"}],
    keywords=["base85", "ascii85", "a85", "b85"],
)
def base85_tool(text, mode="解码", variant="ASCII85", input_format="文本"):
    if mode == "编码":
        data = to_bytes(text, input_format)
        if variant == "ASCII85":
            return base64.a85encode(data, adobe=True).decode("ascii")
        return base64.b85encode(data).decode("ascii")
    return show_both(b85decode(text, variant))


# ---------------------------------------------------------------- Base91

B91 = ("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"
       "!#$%&()*+,./:;<=>?@[]^_`{|}~\"")


def b91encode(data):
    b = n = 0
    out = []
    for byte in data:
        b |= byte << n
        n += 8
        if n > 13:
            v = b & 8191
            if v > 88:
                b >>= 13
                n -= 13
            else:
                v = b & 16383
                b >>= 14
                n -= 14
            out.append(B91[v % 91] + B91[v // 91])
    if n:
        out.append(B91[b % 91])
        if n > 7 or b > 90:
            out.append(B91[b // 91])
    return "".join(out)


def b91decode(text):
    clean = re.sub(r"\s", "", text)
    v = -1
    b = n = 0
    out = bytearray()
    for c in clean:
        if c not in B91:
            raise ToolError("包含码表以外的字符：%s" % c)
        d = B91.index(c)
        if v < 0:
            v = d
        else:
            v += d * 91
            b |= v << n
            n += 13 if (v & 8191) > 88 else 14
            while n > 7:
                out.append(b & 255)
                b >>= 8
                n -= 8
            v = -1
    if v >= 0:
        out.append((b | v << n) & 255)
    if b91encode(out) != clean:
        raise ToolError("Base91 长度或末尾的位无效")
    return bytes(out)


@tool(
    "encoding.base91", "Base91 编码 / 解码", "encoding", "1.1.4",
    summary="basE91：用 91 个可打印字符，比 Base64 更紧凑",
    principle="""
    basE91 每次取 13 或 14 位，用两个 91 进制字符表示（91² = 8281 > 2¹³ = 8192）。
    码表包含除 `-`、`'`、`\\`、空格以外的几乎所有可打印 ASCII 字符。
    """,
    inputs=[text_input()],
    options=[mode(default="解码"),
             field("input_format", "segmented", "输入格式", default="文本", choices=INPUT_FORMATS,
                   visible_when={"mode": "编码"})],
    examples=[{"text": "fPNKd", "mode": "解码"}],
    keywords=["base91"],
)
def base91_tool(text, mode="解码", input_format="文本"):
    if mode == "编码":
        return b91encode(to_bytes(text, input_format))
    return show_both(b91decode(text))


# ---------------------------------------------------------------- Base92

def _b92chr(v):
    if v == 0:
        return "!"
    if v <= 61:
        return chr(ord("#") + v - 1)
    return chr(ord("a") + v - 62)


def _b92ord(c):
    if c == "!":
        return 0
    if "#" <= c <= "_":
        return ord(c) - ord("#") + 1
    if "a" <= c <= "}":
        return ord(c) - ord("a") + 62
    raise ToolError("包含码表以外的字符：%s" % c)


def b92encode(data):
    if not data:
        return "~"
    value = bits = 0
    out = []
    for byte in data:
        value = (value << 8) | byte
        bits += 8
        if bits >= 13:
            bits -= 13
            v = value >> bits
            out.append(_b92chr(v // 91) + _b92chr(v % 91))
            value &= (1 << bits) - 1
    if 0 < bits <= 6:
        out.append(_b92chr(value << (6 - bits)))
    elif bits:
        v = value << (13 - bits)
        out.append(_b92chr(v // 91) + _b92chr(v % 91))
    return "".join(out)


def b92decode(text):
    s = re.sub(r"\s", "", text)
    if s in ("", "~"):
        return b""
    value = bits = 0
    out = bytearray()
    for i in range(0, len(s), 2):
        v, width = _b92ord(s[i]), 6
        if i + 1 < len(s):
            v, width = v * 91 + _b92ord(s[i + 1]), 13
        if v >= 1 << width:
            raise ToolError("Base92 第 %d 组超出 %d 位表示范围" % (i // 2 + 1, width))
        value = (value << width) | v
        bits += width
        while bits >= 8:
            bits -= 8
            out.append(value >> bits)
            value &= (1 << bits) - 1
    if b92encode(out) != s:
        raise ToolError("Base92 长度或末尾的补零位无效")
    return bytes(out)


@tool(
    "encoding.base92", "Base92 编码 / 解码", "encoding", "1.1.4",
    summary="每 13 位编码成两个字符；空数据编码为 ~",
    principle="""
    Base92 每次取 13 位，写成两个 91 进制字符；最后剩下不足 7 位时只用一个字符表示 6 位。
    码表是 `!` 与 `#` 到 `_`、`a` 到 `}`（不含双引号与反引号）。
    """,
    inputs=[text_input()],
    options=[mode(default="解码"),
             field("input_format", "segmented", "输入格式", default="文本", choices=INPUT_FORMATS,
                   visible_when={"mode": "编码"})],
    examples=[{"text": "Fc_$aOTdKnsM*k", "mode": "解码"}],
    keywords=["base92"],
)
def base92_tool(text, mode="解码", input_format="文本"):
    if mode == "编码":
        return b92encode(to_bytes(text, input_format))
    return show_both(b92decode(text))
