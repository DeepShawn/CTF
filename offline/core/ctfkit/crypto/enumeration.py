"""可穷举的小型字母表、字节与位序。所有运算仅处理本地输入。"""

import re
import string

from ..registry import ToolError, field, text_input, tool
from ..util import english_score, fields, parse_hex, printable_ratio, show, table


def _preview(data):
    result = show(data)
    return result if not result.startswith("（不是可读文本") else "请核对十六进制"


@tool(
    "encoding.bases", "字节进制枚举", "encoding", "1.1.0",
    summary="一组数字不知道用几进制读？试遍 2～36 进制，只保留每项都能放入一字节的解释",
    flowchart=["按空格或逗号分组", "逐个试进制", "排除非法数字与越界值", "对照文本和字节"],
    principle="""
    先把每个字节单独写出来，用空格或逗号隔开。例如输入 `48 69`。十进制的 48 是字符 0，
    十六进制的 48 等于 4 × 16 + 8 = 72，对应 H。选择 16 这一行就会读到 Hi。

    每项使用 0～9 和 A～Z，省略 0x 等前缀。进制必须大于每一位的值，计算结果还必须在 0～255。
    可读率按 ASCII 可打印字符和常见空白的比例计算。中文要看 UTF-8 列。多个解释都成立时，需结合原始来源判断。
    """,
    inputs=[text_input("每组表示一个字节", "48 69")],
    examples=[{"text": "48 69"}, {"text": "110 151"}], trace_when={}, live=False,
    keywords=["爆破", "穷举", "radix", "ASCII", "八进制", "十进制", "十六进制"],
)
def bases(text, *, _step=None):
    parts = [p for p in re.split(r"[\s,，]+", text) if p]
    if not parts or any(not re.fullmatch(r"[a-zA-Z0-9]{1,8}", p) for p in parts):
        raise ToolError("每组请写 1～8 位数字或英文字母，用空格或逗号分隔，如 48 69")
    if len(parts) > 1024:
        raise ToolError("请截取不超过 1024 个字节组")
    minimum = max(2, max(int(c, 36) for part in parts for c in part) + 1)
    rows = []
    if _step:
        _step("确定最小进制", "最大一位的数值必须小于进制", first=parts[0], minimum=minimum, count=len(parts))
    for base in range(minimum, 37):
        values = [int(p, base) for p in parts]
        if max(values) > 255:  # positive positional numerals grow monotonically with base
            break
        data = bytes(values)
        ratio = round(printable_ratio(data) * 100, 1)
        rows.append([base, ratio, _preview(data), data.hex(" ")])
        if _step and (len(rows) <= 3 or base in (8, 10, 16)):
            _step(f"按 {base} 进制读", "从左到右累积。新值 = 上一步 × 进制 + 当前位",
                  base=base, first=parts[0], value=values[0], data=data, ascii_percent=ratio)
    if not rows:
        raise ToolError("没有进制满足所有分组都在 0～255 内。请确认分隔符，去掉 0x 等前缀")
    rows.sort(key=lambda row: -row[1])
    if _step:
        _step("对照解释", "按 ASCII 可读率降序，同分保留较小进制在前", valid=len(rows), bases=[r[0] for r in rows])
    return table(["进制", "ASCII 可读率 (%)", "UTF-8", "十六进制"], rows)


@tool(
    "stego.bitalign", "比特流对齐枚举", "stego", "2.1.4",
    summary="给定 01 串，组合起点、位序与 0/1 反转，最多查看 32 种解读",
    flowchart=["去掉空白", "跳过 0～7 位", "每 8 位试正序、倒序和反色", "核对尾数和可读文本"],
    principle="""
    从图像或音频取出的位流可能没有对齐。偏移 3 表示先略过 3 位，再每 8 位切成一组。
    MSB 指第一位权重为 128，LSB 指第一位权重为 1。反色会交换每一个 0 和 1。
    例如 `1110100100001101001` 跳过开头 111，按 MSB 读出 01001000 和 01101001，即 Hi。

    位序只在每个字节内部翻转。每行只处理完整字节，剩余位数列在「尾位」中。
    短结果很容易碰巧可读，先找连续词语，再回到原位流核对偏移。
    """,
    inputs=[text_input("二进制位流", "1110100100001101001")],
    examples=[{"text": "1110100100001101001"}], live=False, trace_when={},
    keywords=["爆破", "二进制", "lsb", "msb", "位序", "反相", "隐写"],
)
def bit_align(text, *, _step=None):
    bits = "".join(text.split())
    if not re.fullmatch(r"[01]{8,16384}", bits):
        raise ToolError("请粘贴 8～16384 位的 0 和 1，可带空白")
    rows = []
    for offset in range(min(8, len(bits) - 7)):
        count, tail = divmod(len(bits) - offset, 8)
        groups = [bits[i:i + 8] for i in range(offset, offset + count * 8, 8)]
        if _step:
            _step(f"跳过 {offset} 位", "剩余位数除以 8，商是字节数，余数是尾位数",
                  offset=offset, first=groups[0], count=count, tail=tail)
        for order in ("MSB", "LSB"):
            raw = bytes(int(chunk if order == "MSB" else chunk[::-1], 2) for chunk in groups)
            for flip in (False, True):
                data = bytes(v ^ 255 for v in raw) if flip else raw
                ratio = round(printable_ratio(data) * 100, 1)
                rows.append([offset, order, "是" if flip else "否", tail, ratio, _preview(data), data.hex(" ")])
                if _step and offset == 0:
                    _step("读字节", "按位序读入，反色时再异或 255", order=order, flip=flip, data=data, ascii_percent=ratio)
    rows.sort(key=lambda row: (-row[4], row[3]))
    if _step:
        _step("排列候选", "先看可读率，再看未用尾位数。可以搜索已知片段", tried=len(rows), first=rows[0][:6])
    return table(["偏移", "位序", "反色", "尾位", "可读率 (%)", "UTF-8", "十六进制"], rows)


@tool(
    "classical.rotset", "ROT 符号与数字枚举", "classical", "3.1.2",
    summary="逐一尝试 94 种可见 ASCII 位移，或分别移动字母和数字，列出 260 组组合",
    flowchart=["选字符表", "列出位移", "在各自字符表循环左移", "按英文特征排序"],
    principle="""
    如果标点也变了，先选「可见 ASCII」。从 ! 到 ~ 共 94 个字符，空格和中文保持不变。
    解密用 `33 + (字符值 − 33 − k) % 94`。k = 47 就是 ROT47。

    如果字母与数字各自在自己的范围内变化，选择第二种。字母位移 0～25，数字位移 0～9，
    共 26 × 10 种。示例 Khoor-47 在字母左移 3、数字左移 5 后是 Hello-92。
    英文评分无法区分数字位移，需用已知片段核对。只含字母可直接使用凯撒工具。
    """,
    inputs=[text_input("待还原的文字")],
    options=[field("alphabet", "select", "移位范围", default="可见 ASCII", choices=["可见 ASCII", "字母和数字分别移位"])],
    examples=[{"text": "w6==@P"}, {"text": "Khoor-47", "alphabet": "字母和数字分别移位"}],
    keywords=["爆破", "穷举", "rot47", "rot18", "rot5", "移位"], trace_when={}, live=False,
)
def rotations(text, alphabet="可见 ASCII", *, _step=None):
    if not 1 <= len(text) <= 4096:
        raise ToolError("请输入 1～4096 个字符")
    separate = alphabet != "可见 ASCII"
    letters = string.ascii_lowercase
    digits = string.digits
    visible = "".join(map(chr, range(33, 127)))
    rows = []
    for k in range(26 if separate else 94):
        for d in range(10 if separate else 1):
            if separate:
                shifted = letters[-k:] + letters[:-k]
                source = letters + letters.upper() + digits
                target = shifted + shifted.upper() + digits[-d:] + digits[:-d]
            else:
                source, target = visible, visible[-k:] + visible[:-k]
            plain = text.translate(str.maketrans(source, target))
            score = english_score(plain)
            rows.append([k, d if separate else "同左", score, plain])
            if _step and ((k < 3 and d == 0) or (k, d) in ((3, 5), (47, 0))):
                _step("试算位移", "原下标 = (当前下标 − 位移) mod 字符表长度", k=k, digit=rows[-1][1], text=plain, score=score)
    rows.sort(key=lambda row: -row[2])
    if _step:
        _step("查看得分", "英文得分只用于排序。不同数字可能同分", tried=len(rows), first=rows[0])
    return table(["字母位移" if separate else "ASCII 位移", "数字位移", "得分", "结果"], rows)


@tool(
    "reverse.rotate", "字节循环移位枚举", "reverse", "5.3.1",
    summary="逐字节循环右移 0～7 位，同时对照二进制、十六进制和文本",
    flowchart=["读取十六进制字节", "枚举 8 种位数", "移出的低位补到最高位", "同时核对数值和字符"],
    principle="""
    汇编中的 ROR 会把移出的低位接到高位。一个字节只有 8 位，右移 8 次就回到起点。
    例如 90 的二进制为 10010000，循环右移 1 位得到 01001000，也就是 48，对应 H。
    ROL 左移 k 位与 ROR 右移 (8−k) 位等价。此处独立处理每个字节，字节之间没有进位。
    """,
    inputs=[text_input("十六进制字节", "90 d2")],
    examples=[{"text": "90 d2"}], trace_when={}, live=False,
    keywords=["爆破", "枚举", "位运算", "rol", "ror", "循环移位"],
)
def rotate_bytes(text, *, _step=None):
    raw = parse_hex(text)
    if not 1 <= len(raw) <= 4096:
        raise ToolError("请填写 1～4096 字节的十六进制数据")
    rows = []
    for k in range(8):
        out = bytes(((v >> k) | (v << (8 - k))) & 255 for v in raw)
        rows.append([k, (-k) % 8, f"{out[0]:08b}", out.hex(" "), _preview(out)])
        if _step:
            _step(f"右移 {k} 位", "out = ((v >> k) | (v << (8 − k))) & 255",
                  first=f"{raw[0]:08b}", k=k, after=f"{out[0]:08b}", out=out)
    return table(["ROR", "等价 ROL", "首字节", "十六进制", "UTF-8"], rows)


@tool(
    "hash.toy", "玩具哈希碰撞枚举", "hash", "3.4.0",
    summary="用 16 张双字母卡片演示短摘要为什么会重复，比较 2、3、4 位输出",
    flowchart=["固定 16 张卡片", "为两个字母编号", "计算小整数余数", "把相同余数的卡片放在一起"],
    principle="""
    先想象只有 4 个抽屉，往里放 16 张卡片。至少有两张会落在同一抽屉，这就叫碰撞。
    让 A、B、C、D 分别代表 0、1、2、3，给卡片编号 n = 4 × 第一个数 + 第二个数。
    这里自定义一个很小的函数 `h(n) = (5 × n + 1) mod 2ᵇ`，b 为输出位数。
    选 2 位时，AA 和 BA 的编号分别为 0 和 4，余数都是 1。选 4 位，16 张卡片恰好各占一个抽屉。

    这是用小整数展示枚举与碰撞的教学模型。只看短摘要无法唯一确定来源。核对文件请用完整的 SHA-256，
    存储账号口令需采用带独立随机盐的专用口令哈希函数。
    """,
    inputs=[field("bits", "segmented", "玩具摘要的位数", default="2", choices=["2", "3", "4"])],
    examples=[{"bits": "2"}, {"bits": "4"}], trace_when={}, live=False,
    keywords=["爆破", "哈希爆破原理", "碰撞", "枚举", "hash", "摘要"],
)
def toy_hash(bits="2", *, _step=None):
    width = int(bits)
    buckets = [[] for _ in range(2 ** width)]
    for n in range(16):
        card = "ABCD"[n // 4] + "ABCD"[n % 4]
        code = (5 * n + 1) % len(buckets)
        buckets[code].append(card)
        if _step:
            _step(f"放入 {card}", "h = (5 × n + 1) mod 2ᵇ", card=card, n=n, b=width, h=code, cards=list(buckets[code]))
    pairs = sum(len(bucket) * (len(bucket) - 1) // 2 for bucket in buckets)
    if _step:
        _step("计算碰撞对数", "同一抽屉有 m 张卡片，就有 m × (m − 1) ÷ 2 对碰撞", buckets=len(buckets), pairs=pairs)
    return [fields([["卡片数", 16], ["抽屉数", len(buckets)], ["碰撞对数", pairs]]),
            table(["摘要（二进制）", "卡片", "数量"], [[f"{i:0{width}b}", "  ".join(row), len(row)] for i, row in enumerate(buckets)])]


@tool(
    "encoding.charsets", "字符编码枚举", "encoding", "1.1.13",
    summary="用多种字符编码严格解读同一组字节，比较中文、字节序和回编结果",
    flowchart=["还原十六进制字节", "逐一严格解码", "标出失败位置", "重新编码核对原始字节"],
    principle="""
    已经拿到一串字节却看到乱码时，文字编码可能选错。粘贴十六进制，工具会尝试常见编码。
    例如 e6 b5 b7 e9 a3 8e 按 UTF-8 读取是「海风」。按 UTF-16 也可能读出文字，但含义不同。

    失败位置是从 0 数起的字节偏移。相同的字节能被多种编码接受，回编一致也不能独自证明选择正确。
    应结合语言、文件标记和来源判断。控制字符以转义符显示。
    """,
    inputs=[text_input("原始字节，十六进制", "e6 b5 b7 e9 a3 8e")],
    examples=[{"text": "e6 b5 b7 e9 a3 8e"}, {"text": "48 00 69 00"}], trace_when={}, live=False,
    keywords=["乱码", "utf8", "unicode", "gbk", "big5", "爆破", "编码识别"],
)
def charsets(text, *, _step=None):
    data = parse_hex(text)
    if not 1 <= len(data) <= 8192:
        raise ToolError("请提供 1～8192 字节的十六进制数据")
    rows = []
    for codec in ("ascii", "utf-8", "utf-16-le", "utf-16-be", "gbk", "gb18030", "big5", "latin-1"):
        try:
            decoded = data.decode(codec)
            result = repr(decoded)[1:-1]
            status = "回编一致" if decoded.encode(codec) == data else "回编不同"
        except UnicodeDecodeError as exc:
            status, result = f"偏移 {exc.start} 无效", "—"
        except UnicodeEncodeError:
            status = "无法回编"
        except LookupError:
            status, result = "运行环境未包含此编码", "—"
        rows.append([codec, status, result])
        if _step:
            _step("尝试 " + codec, "严格解码，再按同一编码写回字节作比较", codec=codec, status=status, result=result)
    return table(["字符编码", "核对", "文本"], rows)
