"""离线版的本地数据阅读和已知参数计算入口。"""

import io
import zipfile

from .crypto.ecc import Curve, parse_point
from .crypto.nt import _power_steps, crt, egcd, invert, is_prime
from .crypto.rsa import parse_key
from .crypto.symmetric import _format_result, xor_with
from .pwn.tools import checksec
from .registry import ToolError, field, text_input, tool
from .util import DATA_FORMATS, OUTPUT_FORMATS, fields, parse_int, table, to_bytes

MATH_OPS = ["最大公因数 / 扩展欧几里得", "模逆", "模幂", "中国剩余定理"]
POINT_OPS = ["P + Q", "k · P", "检查点是否在曲线上"]


@tool(
    "modern.xor", "已知密钥 XOR", "modern", "3.2.2",
    summary="用给定密钥逐字节异或",
    flowchart=["读取数据和密钥", "按长度循环对齐密钥", "对各字节异或", "显示输出字节"],
    principle="""异或逐位比较两个值。同一数据用同一密钥异或两次就能还原。输入十六进制 `41` 和密钥 `20`，得到 `61`。""",
    trace_when={},
    inputs=[text_input("数据")],
    options=[field("input_format", "select", "数据格式", default="十六进制", choices=DATA_FORMATS),
             field("key", "string", "密钥", default=""), field("key_format", "select", "密钥格式", default="十六进制", choices=DATA_FORMATS),
             field("output_format", "select", "输出格式", default="十六进制", choices=OUTPUT_FORMATS)],
    examples=[{"text": "41", "key": "20"}],
)
def xor_known(text, input_format="十六进制", key="", key_format="十六进制", output_format="十六进制", *, _step=None):
    out = xor_with(to_bytes(text, input_format), to_bytes(key, key_format), step=_step)
    return _format_result(out, output_format, _step)


@tool(
    "modern.numtheory", "数论工具箱", "modern", "3.3",
    summary="最大公因数、模逆、模幂和中国剩余定理",
    principle="每行输入一个整数。模幂按底数、指数、模数的顺序输入。中国剩余定理按余数和模数交替输入。",
    flowchart=["为运算输入整数", "验证参数范围", "按公式计算", "核对余数"],
    trace_when={"op": MATH_OPS[:3]},
    inputs=[text_input("每行一个整数")],
    options=[field("op", "select", "运算", default=MATH_OPS[2], choices=MATH_OPS)],
    examples=[{"text": "65\n17\n3233"}, {"text": "17\n3120", "op": "模逆"}, {"text": "240\n46", "op": MATH_OPS[0]}],
    live=False,
)
def arithmetic(text, op=MATH_OPS[2], *, _step=None):
    nums = [parse_int(line) for line in text.splitlines() if line.strip()]
    expected = 3 if op == "模幂" else 2
    if len(nums) < expected:
        raise ToolError("请按顺序输入至少 %d 个整数" % expected)
    if _step:
        _step("读取参数", "把各行读成整数", params=nums)
    a, b = nums[:2]
    if op == MATH_OPS[0]:
        g, x, y = egcd(a, b, step=_step)
        if _step:
            _step("核对最大公因数", "a·x + b·y = gcd(a, b)", a=a, b=b, x=x, y=y, gcd=g)
        return fields([["最大公因数", g], ["系数 x", x], ["系数 y", y]])
    if op == "模逆":
        result = invert(a, b, step=_step)
        if _step:
            _step("核对逆元", "a × result mod b", a=a, b=b, result=result, remainder=a * result % b)
        return fields([["a⁻¹ mod b", result]])
    if op == "模幂":
        m = nums[2]
        if m < 1:
            raise ToolError("模数必须大于零")
        base = a if b >= 0 else invert(a, m, step=_step)
        result = _power_steps(base, abs(b), m, _step) if _step else pow(base, abs(b), m)
        if _step:
            _step("输出模幂", "读取平方乘的累积余数", result=result, modulus=m)
        return fields([["aᵇ mod m", result], ["十六进制", hex(result)]])
    if len(nums) % 2:
        raise ToolError("请成对输入余数、模数")
    result, period = crt(nums[::2], nums[1::2])
    return fields([["满足同余的最小非负整数", result], ["解的周期", period]])


@tool(
    "modern.ecc", "椭圆曲线点运算", "modern", "3.3.5",
    summary="检查点、计算点加法和标量乘法",
    principle="椭圆曲线上的点满足 y² ≡ x³ + a·x + b (mod p)。标量乘法用倍点与点加累积结果。",
    flowchart=["输入曲线参数", "检查点是否在曲线上", "执行点加或倍加", "读取结果坐标"],
    trace_when={},
    inputs=[text_input("点 P", "3, 6")],
    options=[field("op", "select", "运算", default=POINT_OPS[1], choices=POINT_OPS),
             field("Q", "string", "点 Q", default="", visible_when={"op": POINT_OPS[0]}),
             field("k", "string", "标量 k", default="2", visible_when={"op": POINT_OPS[1]}),
             field("a", "string", "a", default="2"), field("b", "string", "b", default="3"), field("p", "string", "p", default="97")],
    examples=[{"text": "3, 6", "k": "2"}],
    live=False,
)
def points(text, op=POINT_OPS[1], Q="", k="2", a="2", b="3", p="97", *, _step=None):
    prime = parse_int(p, "p")
    if not is_prime(prime):
        raise ToolError("p 应为素数")
    curve = Curve(parse_int(a), parse_int(b), prime)
    point = parse_point(text, "P")
    if point is None or not curve.on_curve(point):
        raise ToolError("请输入曲线上的点 P")
    if _step:
        x, y = point
        _step("检查点 P", "y² mod p = (x³ + a·x + b) mod p", P=point, left=y * y % prime,
              right=(pow(x, 3, prime) + curve.a * x + curve.b) % prime, p=prime)
    if op == POINT_OPS[2]:
        return fields([["结果", "P 在曲线上"]])
    if op == POINT_OPS[0]:
        second = parse_point(Q, "Q")
        if second is None or not curve.on_curve(second):
            raise ToolError("请输入曲线上的点 Q")
        result = curve.add(point, second)
        formula = "有限域上的点加法"
    else:
        result = curve.mul(parse_int(k, "k"), point, step=_step)
        formula = "读取倍加法的累积点"
    display = "无穷远点 O" if result is None else str(result)
    if _step:
        _step("输出点坐标", formula, R=display)
    return fields([[op, display]])


@tool(
    "modern.rsa_key", "RSA 密钥读取", "modern", "3.3.0",
    summary="查看已有 PEM 或 OpenSSH RSA 密钥的字段",
    principle="PEM 正文是 Base64 编码。解码后按标记对应的格式读取整数。公钥的两个主要字段为 n 和 e。",
    inputs=[text_input("PEM 或 OpenSSH 密钥")],
    examples=[{"text": "-----BEGIN RSA PUBLIC KEY-----\nMAwCBQDVyTbVAgMBAAE=\n-----END RSA PUBLIC KEY-----"}],
    live=False,
)
def read_rsa_key(text):
    kind, values = parse_key(text)
    return fields([["格式", kind], *[[name, str(value)] for name, value in values.items()],
                   ["模数位数", values["n"].bit_length()]])


@tool(
    "forensics.zip", "ZIP 结构检查", "forensics", "1.5.0",
    summary="对照中央目录与本地文件头中的加密标志，读取压缩方法、大小和 CRC32",
    flowchart=["找到中央目录", "按偏移读本地文件头", "对照两处最低位", "记录不一致与校验字段"],
    principle="""
    ZIP 中央目录是一张总表。每个条目前还有自己的本地文件头。通用标志的最低位为 1 表示声明加密。
    如果两边声明不一致，请从原始副本重新核对结构。仅凭这一位无法判断文件能否正常打开。

    点「填入示例」可以检查一个只含 notes.txt 的合成归档。CRC32 是目录中的记录值，
    这里只读元数据，不解压内容。对照下载完整性请另用文件摘要工具。
    """,
    inputs=[field("file", "file", "ZIP 文件")],
    examples=[{"file": {"$b64": "UEsDBBQAAAAAAAAAIQAWNZYxBgAAAAYAAAAJAAAAbm90ZXMudHh0SGVsbG8KUEsBAhQDFAAAAAAAAAAhABY1ljEGAAAABgAAAAkAAAAAAAAAAAAAAIABAAAAAG5vdGVzLnR4dFBLBQYAAAAAAQABADcAAAAtAAAAAAA=", "name": "notes.zip"}}],
    keywords=["压缩包", "伪加密", "目录", "crc32", "加密标志"], trace_when={}, live=False,
)
def zip_structure(file=b"", *, _step=None):
    try:
        with zipfile.ZipFile(io.BytesIO(file)) as archive:
            records = archive.infolist()
    except (zipfile.BadZipFile, UnicodeError):
        raise ToolError("ZIP 文件缺少有效的中央目录") from None
    if len(records) > 5000:
        raise ToolError("归档超过 5000 项，请选择较小的副本")
    rows = []
    if _step:
        _step("读取总表", "从中央目录取得条目及本地文件头偏移", entries=len(records), size=len(file))
    for rec in records:
        off = rec.header_offset
        header = file[off:off + 30] if off >= 0 else b""
        central = rec.flag_bits
        if len(header) != 30 or header[:4] != b"PK\x03\x04":
            local, note = None, "本地头无效"
        else:
            local = int.from_bytes(header[6:8], "little")
            note = "加密声明不一致" if (central ^ local) & 1 else ("均声明加密" if central & 1 else "均未声明加密")
        rows.append([rec.filename, note, hex(central), hex(local) if local is not None else "—",
                     rec.file_size, rec.compress_size, rec.compress_type, f"{rec.CRC:08x}"])
        if _step and len(rows) <= 12:
            _step(f"对照条目 {len(rows)}", "比较两份标志的最低位", offset=off, central=central, local=local, note=note)
    if _step:
        _step("汇总", "标志只说明声明情况，CRC 是记录值", entries=len(rows), mismatched=sum(row[1] == "加密声明不一致" for row in rows))
    return table(["名称", "加密声明", "目录标志", "本地标志", "原始长度", "压缩长度", "压缩方法", "CRC32"], rows)


@tool(
    "pwn.checksec", "ELF 防护检查", "pwn", "6.2",
    summary="读取 ELF 的 PIE、NX、RELRO 与栈保护标志",
    principle="PIE 支持随机化装载地址。NX 控制可写内存能否执行。RELRO 缩小链接表的可写范围。检查结果可用来复核构建配置。",
    inputs=[field("file", "file", "ELF 文件")],
    live=False,
)
def hardening(file=b""):
    header, protections = checksec(file)
    if not header["phnum"]:
        symbol = "找到符号文字，需复核" if b"__stack_chk_fail" in file else "未找到符号文字"
        return fields([["位数", header["bits"]], ["程序头", "无，无法确定最终装载时的保护状态"],
                       ["Canary（栈保护）", symbol]])
    return fields([["位数", 64 if header["is64"] else 32], *list(protections.items())])
