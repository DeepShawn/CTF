"""古典图形、分组结构与已知 RSA 参数的逐步验算。"""

import math
import string

from ..registry import TRACE_ITEMS, ToolError, field, text_input, tool
from ..util import fields, parse_hex, parse_int, table
from .nt import is_prime

_GRID = "┘⊔└⊐□⊏┐⊓┌"
_X = "∨><∧"
_PIGPEN = [c + dot for grid in (_GRID, _X) for dot in ("", "·") for c in grid]


@tool(
    "classical.pigpen", "猪圈密码图形对照", "classical", "3.1.4",
    summary="按九宫格和交叉格在字母与图形之间转换，附可复制的 26 字母表",
    flowchart=["选字母或图形输入", "辨认格子边框", "区分带点与不带点", "按位置查表"],
    principle="""
    先看结果中的对照表。第一个井字格按从左到右、从上到下排 A～I，记录每格内侧的边框。
    左上角只有右边和下边，所以 A 写作 ┘。第二个井字格 J～R 用相同图形加点。
    两个叉形格按上、左、右、下放 S～V 和 W～Z。不同资料的排列可能不同，请先确认顺序。

    为便于打字，点写在图形右边，可用中点或英文句点。一个图形写完可以加空格，单词用 / 隔开。
    点「填入示例」可看到 CAT 对应 └ ┘ >，再次填入示例可反向查字母。
    """,
    inputs=[{**text_input("英文字母或图形"), "symbols": _PIGPEN}],
    options=[field("mode", "segmented", "方向", default="字母转图形", choices=["字母转图形", "图形转字母"])],
    examples=[{"text": "CAT"}, {"text": "└ ┘ >", "mode": "图形转字母"}],
    keywords=["pigpen", "共济会", "猪圈", "图形密码"], trace_when={}, live=False,
)
def pigpen(text, mode="字母转图形", *, _step=None):
    if not text.strip() or len(text) > 4096:
        raise ToolError("请填写 1～4096 个字符，可先用 CAT 查看符号对照")
    letters = string.ascii_uppercase
    encode = mode == "字母转图形"
    if encode:
        if any(c not in string.ascii_letters and not c.isspace() for c in text):
            raise ToolError("请输入英文字母，单词之间用空格分隔")
        words = text.upper().split()
    else:
        words = []
        for word in "".join(text.split()).replace(".", "·").split("/"):
            cells = []
            for c in word:
                if c in _GRID + _X:
                    cells.append(c)
                elif c == "·" and cells and not cells[-1].endswith("·"):
                    cells[-1] += c
                else:
                    raise ToolError("请按对照表输入图形，点只能写在图形之后，每个单词用 / 分隔")
            if not cells:
                raise ToolError("每个单词至少需要一个图形")
            words.append(cells)
    converted, count = [], 0
    for word in words:
        symbols = []
        for symbol in word:
            i = letters.index(symbol) if encode else _PIGPEN.index(symbol)
            symbols.append(_PIGPEN[i] if encode else letters[i])
            if _step and count < TRACE_ITEMS:
                _step(f"查第 {count + 1} 个格子", "同一位置的字母和图形互相对应",
                      index=i, letter=letters[i], shape=_PIGPEN[i], dotted=_PIGPEN[i].endswith("·"))
            count += 1
        converted.append((" " if encode else "").join(symbols))
    result = (" / " if encode else " ").join(converted)
    if _step:
        _step("合并单词", "只在单词边界添加分隔符", result=result)
    rows = [[letters[i], _PIGPEN[i], letters[i + 13], _PIGPEN[i + 13]] for i in range(13)]
    return [result, table(["字母", "图形", "字母", "图形"], rows)]


@tool(
    "modern.feistel", "Feistel 轮运算", "modern", "3.2.4",
    summary="把两个字节分成左右两半，用给定轮密钥逐轮计算与反向还原",
    flowchart=["拆为左右各一字节", "计算轮函数", "异或并交换左右半部", "按相反顺序验算"],
    principle="""
    Feistel 描述一种搭建分组密码的方法。这里用两个字节和一个简化轮函数做演示。
    输入 12 34，左半 L 是 12，右半 R 是 34。第一把轮密钥 K 是 01，全部按十六进制读。
    F 是 (R + K) 对 256 取余，得到 35。把 R 放到新左边，L 和 35 异或得到新右边 27。

    每个密钥字节对应一轮，最后直接拼接 L 和 R。还原时保留原密钥顺序，程序从末轮向前算。
    已知新左边就知道旧右边，所以只需再次异或就能取回旧左边。这个两字节模型只用于理解结构。
    """,
    inputs=[text_input("两个字节，十六进制", "12 34")],
    options=[field("mode", "segmented", "方向", default="正向", choices=["正向", "反向"]),
             field("keys", "string", "轮密钥，每轮一字节", default="01 02 03 04")],
    examples=[{"text": "12 34"}, {"text": "34 27", "keys": "01", "mode": "反向"}],
    keywords=["feistel", "轮函数", "分组密码", "异或"], trace_when={}, live=False,
)
def feistel(text, mode="正向", keys="01 02 03 04", *, _step=None):
    raw, schedule = parse_hex(text), parse_hex(keys)
    if len(raw) != 2 or not 1 <= len(schedule) <= 32:
        raise ToolError("数据需要 2 字节，轮密钥需要 1～32 字节，每个字节用两位十六进制表示")
    left, right = raw
    reverse = mode == "反向"
    rows = []
    if _step:
        _step("拆分字节", "左边取第一个字节，右边取第二个字节", L=left, R=right, keys=schedule)
    for i in (reversed(range(len(schedule))) if reverse else range(len(schedule))):
        key = schedule[i]
        before = bytes([left, right])
        f = ((left if reverse else right) + key) % 256
        if reverse:
            left, right = right ^ f, left
        else:
            left, right = right, left ^ f
        after = bytes([left, right])
        rows.append([i + 1, before.hex(" "), f"{key:02x}", f"{f:02x}", after.hex(" ")])
        if _step:
            formula = "(L, R) ← (R ⊕ F(L, K), L)" if reverse else "(L, R) ← (R, L ⊕ F(R, K))"
            _step(f"第 {i + 1} 轮", formula, before=before, K=key, F=f, L=left, R=right, after=after)
    return [fields([["输出（十六进制）", after.hex(" ")]]), table(["轮", "输入", "K", "F", "输出"], rows)]


@tool(
    "modern.rsalab", "RSA 小整数验算", "modern", "3.3.0",
    summary="给定两个小素数、公开指数和消息，逐步算出 n、φ、d 和加解密结果",
    flowchart=["检查 p 和 q", "算出 n 与 φ", "用模逆得到 d", "先加密再解密并对照"],
    principle="""
    先填写两个不同的小素数 p 和 q。模数 n 是它们的乘积。一次能放入的消息是 0 到 n−1 之间的整数。
    例子中 n = 61 × 53 = 3233，φ = 60 × 52 = 3120。公开指数 e 取 17，与 3120 互素。

    d 是满足 e × d 除以 φ 余 1 的数。本例 d 为 2753。将 65 的 17 次方除以 n 取余得到 2790，
    再计算 2790 的 d 次方对 n 取余，回到 65。这里始终给出两个小素数。
    这是不带填充的算术演示，实际消息要用成熟库和标准的 OAEP 编码。
    """,
    inputs=[field("text", "string", "消息整数 m", default="65")],
    options=[field("p", "number", "素数 p", default=61, min=3, max=997),
             field("q", "number", "素数 q", default=53, min=3, max=997),
             field("e", "number", "公开指数 e", default=17, min=3, max=999999)],
    examples=[{"text": "65", "p": 61, "q": 53, "e": 17}],
    keywords=["rsa", "欧拉函数", "模逆", "模幂"], trace_when={}, live=False,
)
def rsa_lab(text, p=61, q=53, e=17, *, _step=None):
    if p == q or not is_prime(p) or not is_prime(q):
        raise ToolError("p、q 需要是不同的素数，例如 61 和 53")
    n = p * q
    phi = (p - 1) * (q - 1)
    if not 1 < e < phi or math.gcd(e, phi) != 1:
        raise ToolError(f"公开指数 e 必须大于 1、小于 {phi} 且与 {phi} 互素")
    m = parse_int(text, "消息")
    if not 0 <= m < n:
        raise ToolError(f"消息整数必须在 0～{n - 1} 之间")
    d = pow(e, -1, phi)
    c = pow(m, e, n)
    back = pow(c, d, n)
    if _step:
        _step("计算模数", "n = p × q", p=p, q=q, n=n)
        _step("计算欧拉函数", "φ = (p − 1) × (q − 1)", p=p, q=q, phi=phi)
        _step("验证逆元", "d = e⁻¹ mod φ，检查 e × d 的余数", e=e, d=d, phi=phi, remainder=e * d % phi)
        _step("加密", "c = mᵉ mod n", m=m, e=e, n=n, c=c)
        _step("解密与核对", "m′ = cᵈ mod n", c=c, d=d, n=n, result=back, match=back == m)
    return fields([["模数 n", n], ["φ(n)", phi], ["私钥指数 d", d], ["密文 c", c], ["还原 m", back], ["与原消息一致", "是" if back == m else "否"]])
