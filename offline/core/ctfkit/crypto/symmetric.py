from ..registry import TRACE_ITEMS, ToolError, field, text_input, tool

from ..util import DATA_FORMATS, ENGLISH_FREQ, OUTPUT_FORMATS, english_score, fields, find_flags, from_bytes, printable_ratio, show, table, to_bytes

from .ciphers import AES, DES, PADS, TripleDES, mode_decrypt, mode_encrypt, pad, rc4, unpad

def xor_with(data, key, *, step=None):
    if not key:
        raise ToolError("密钥不能为空")
    result = bytes(b ^ key[i % len(key)] for i, b in enumerate(data))
    if step:
        step("读取数据与密钥", "按选择的格式读取字节，密钥下标按长度循环", data=data, key=key, key_length=len(key))
        for i in range(min(len(data), TRACE_ITEMS)):
            key_index = i % len(key)
            step("异或字节 %d" % (i + 1), "result[i] = data[i] ⊕ key[i mod len(key)]",
                 i=i, data_byte=data[i:i + 1], key_index=key_index, key_byte=key[key_index:key_index + 1], result=result[i:i + 1])
    return result

def _format_result(data, fmt, step):
    result = from_bytes(data, fmt)
    if step:
        step("输出结果", "按所选格式显示结果字节", output_format=fmt, length=len(data), data=data, result=result)
    return result

def text_score(b):
    s = printable_ratio(b) * 50
    try:
        t = b.decode("ascii")
    except UnicodeDecodeError:
        return s
    return s + english_score(t) * 0.5 + (100 if find_flags(t) else 0)

def single_byte_candidates(data, *, step=None):
    """Return each byte and its score in descending readability order."""
    candidates = []
    for key in range(256):
        key_byte = bytes([key])
        plaintext = xor_with(data, key_byte)
        score = round(text_score(plaintext), 1)
        candidates.append((key, score))
        if step and key < 2:
            step(f"试算密钥 0x{key:02x}", "plaintext[i] = ciphertext[i] ⊕ key",
                 key=key_byte, ciphertext=data, plaintext=plaintext, score=score)
    candidates.sort(key=lambda candidate: -candidate[1])
    return candidates

@tool(
    "modern.xor_single", "单字节 XOR 爆破", "modern", "3.2.2",
    summary="遍历 256 个单字节密钥，按可读性排列候选文本",
    principle="""
    单字节 XOR 把同一个字节作为密钥，用于输入的每一个位置。一个字节有 8 位，因此共有 256 个候选值。

    粘贴密文，选择它的表示格式，再点「运行」。十六进制每两位数字表示一个字节；Base64 则先解码成字节。
    工具将每个候选密钥与密文字节异或，用可读字符比例和英文特征排序。高分表示更像可读英文。
    短文本、中文和二进制数据需要多看几行候选。可选「全部 256 项」，并用十六进制列核对字节。

    先点「填入示例」，可以看到 `0x2a` 对应 `Hello from CTFKit.`。找到合适的密钥后，
    在「已知密钥 XOR」里输入原密文和该密钥，就能得到完整结果。
    """,
    flowchart=["按格式读入密文", "依次试 0x00～0xff", "为每条输出计算可读性分数", "按分数展示候选文本和字节"],
    trace_when={},
    inputs=[text_input("密文", "62 4f 46 46 45 0a 4c 58 45 47 0a 69 7e 6c 61 43 5e 04")],
    options=[field("input_format", "select", "密文格式", default="十六进制", choices=DATA_FORMATS),
             field("view", "select", "显示候选", default="前 20 项", choices=["前 20 项", "全部 256 项"])],
    examples=[{"text": "62 4f 46 46 45 0a 4c 58 45 47 0a 69 7e 6c 61 43 5e 04"}],
    keywords=["xor", "异或", "爆破", "单字节", "候选", "single-byte"],
    live=False,
)
def xor_single_tool(text, input_format="十六进制", view="前 20 项", *, _step=None):
    data = to_bytes(text, input_format)
    if not data:
        raise ToolError("请粘贴需要处理的密文")
    if len(data) > 16 * 1024:
        raise ToolError("请选取不超过 16 KiB 的密文字节再运行")
    if _step:
        _step("读取密文字节", "按所选格式得到原始字节。一个密钥会用于所有位置。",
              ciphertext=data, length=len(data), key_count=256)
    candidates = single_byte_candidates(data, step=_step)
    shown = candidates if view == "全部 256 项" else candidates[:20]
    if _step:
        key, score = candidates[0]
        plaintext = xor_with(data, bytes([key]))
        _step("核对首位候选", "第一个密文字节 ⊕ 候选密钥 = 第一个明文字节。",
              ciphertext_byte=f"{data[0]:08b}", key=f"0x{key:02x}", key_bits=f"{key:08b}",
              plaintext_byte=f"{plaintext[0]:08b}", plaintext=plaintext, score=score)
        _step("显示排序结果", "将候选按可读性分数从高到低排列。", tested=len(candidates), shown=len(shown))
    rows = []
    for key, score in shown:
        plaintext = xor_with(data, bytes([key]))
        preview = show(plaintext)
        if preview.startswith("（不是可读文本"):
            preview = "不可读文本"
        elif len(preview) > 120:
            preview = preview[:120] + "…"
        hex_preview = plaintext[:32].hex(" ") + (" …" if len(plaintext) > 32 else "")
        rows.append([f"0x{key:02x}", key, score, preview, hex_preview])
    return table(["密钥（十六进制）", "密钥（十进制）", "可读性分数", "文本预览", "十六进制预览"], rows)

@tool(
    "modern.rc4", "RC4", "modern", "3.2.3",
    trace_when={},
    summary="流密码 RC4 加密 / 解密（同一个操作）",
    flowchart=["把密钥和数据读成字节", "用密钥调度初始化 S 盒", "生成密钥流并按设置丢弃前缀", "把密钥流与数据逐字节异或"],
    principle="""
    RC4 是流密码：用密钥生成一串伪随机的“密钥流”，再与数据逐字节异或，所以加密和解密是同一个操作。

    1. **KSA（密钥调度）**：S 盒初始化为 0～255，用密钥把它打乱；
    2. **PRGA（伪随机生成）**：每输出一个字节就交换 S 盒中的两项，取出一个字节作为密钥流。

    逆向题中看到长度为 256 的数组初始化、再用 `i`、`j` 两个下标交换的循环，多半是 RC4。
    RC4 的前几个字节有统计偏差，有的实现会丢弃前 N 个字节（RC4-drop），可在“丢弃字节数”中设置。

    输入十六进制 `bbf316e8d940af0ad3`，密钥使用文本 `Key`，丢弃字节数为 0，得到 `Plaintext`。
    这是用于学习和核对历史数据的公开算例。现代协议通常使用带认证的加密方案，如 AES-GCM 或 ChaCha20-Poly1305。
    """,
    inputs=[text_input("数据")],
    options=[field("input_format", "segmented", "数据格式", default="十六进制", choices=DATA_FORMATS),
             field("key", "string", "密钥", default="key"),
             field("key_format", "segmented", "密钥格式", default="文本", choices=DATA_FORMATS),
             field("drop", "number", "丢弃字节数", default=0, min=0, max=4096),
             field("output_format", "segmented", "输出格式", default="文本", choices=OUTPUT_FORMATS)],
    examples=[{"text": "bbf316e8d940af0ad3", "key": "Key"}],
    keywords=["rc4", "arc4", "流密码"],
)
def rc4_tool(text, input_format="十六进制", key="key", key_format="文本", drop=0, output_format="文本", *, _step=None):
    k = to_bytes(key, key_format)
    if not k:
        raise ToolError("密钥不能为空")
    result = rc4(k, to_bytes(text, input_format), int(drop), step=_step)
    return _format_result(result, output_format, _step)

ALGOS = {"AES": AES, "DES": DES, "3DES": TripleDES}

MODES = ["ECB", "CBC", "CFB", "OFB", "CTR"]

def _padding_step(step, scheme, bs, data, result, *, remove=False):
    if remove:
        tail = data[len(result):]
        step("去除填充", "按 %s 规则验证末尾字节并去除填充" % scheme,
             block_size=bs, padding=tail, removed=len(tail), result=result)
    else:
        tail = result[len(data):]
        step("添加填充", "按 %s 规则补齐末块" % scheme,
             block_size=bs, length=len(data), added=len(tail), padding=tail, result=result)

@tool(
    "modern.block", "AES / DES / 3DES", "modern", "3.2.5～3.2.8",
    trace_when={},
    summary="分组密码加密 / 解密：ECB、CBC、CFB、OFB、CTR 模式与多种填充",
    flowchart=["按输入格式解码为字节", "核对算法、模式、密钥与 IV", "按模式加解密并处理填充", "按输出格式显示结果"],
    principle="""
    分组密码每次加密固定长度的一块（AES 16 字节、DES 8 字节）。数据更长时按“模式”把多块串起来：

    | 模式 | 做法 | 特点 |
    |---|---|---|
    | ECB | 每块单独加密 | 相同明文块得到相同密文块，会泄露图案；可以逐块重排、替换 |
    | CBC | 加密前先与上一块密文异或，第一块与 IV 异或 | 改动上一块密文的某一位，会翻转下一块明文的同一位（**字节翻转攻击**） |
    | CFB / OFB / CTR | 把分组密码当作密钥流发生器 | 变成流密码，不需要填充；同一 IV 重复使用会泄露明文异或 |

    **填充**：ECB、CBC 要求数据长度是块长的倍数，不足时补齐。最常见的 PKCS#7 补 n 个值为 n 的字节；
    解密后填充不正确，通常说明密钥、IV 或模式不对（Padding Oracle 攻击就利用了这一点）。

    **密钥长度**：AES 为 16 / 24 / 32 字节，DES 为 8 字节，3DES 为 16 或 24 字节。
    题目给出的密钥是文本还是十六进制要看清楚。本工具是纯 Python 实现，结果与 pycryptodome 一致，适合处理题目中的小数据。

    `41` 作为文本是两个字节，作为十六进制是一个字节。密钥长度按解码后的字节数计算。
    CBC、CFB、OFB 的 IV 和本工具的 CTR 初始计数器都是一个分组长。AES 中这些值占 16 字节，写成十六进制有 32 个字符。

    第一个示例把 `AES example` 以 AES-CBC 和 PKCS#7 加密，输出 Base64。
    将结果用于解密时，将数据格式切换为 Base64、输出格式切换为文本，算法、模式、密钥、IV 和填充沿用加密时的值。
    """,
    inputs=[text_input("数据")],
    options=[field("action", "segmented", "操作", default="解密", choices=["加密", "解密"]),
             field("algorithm", "segmented", "算法", default="AES", choices=list(ALGOS)),
             field("mode", "segmented", "模式", default="CBC", choices=MODES),
             field("key", "string", "密钥", default=""),
             field("key_format", "segmented", "密钥格式", default="文本", choices=DATA_FORMATS),
             field("iv", "string", "IV / 计数器初值", default="", visible_when={"mode": ["CBC", "CFB", "OFB", "CTR"]},
                   help="留空则为全 0"),
             field("iv_format", "segmented", "IV 格式", default="十六进制", choices=DATA_FORMATS,
                   visible_when={"mode": ["CBC", "CFB", "OFB", "CTR"]}),
             field("padding", "select", "填充", default="PKCS#7", choices=PADS, visible_when={"mode": ["ECB", "CBC"]}),
             field("input_format", "segmented", "数据格式", default="Base64", choices=DATA_FORMATS),
             field("output_format", "segmented", "输出格式", default="文本", choices=OUTPUT_FORMATS)],
    examples=[{"text": "AES example", "action": "加密", "key": "0123456789abcdef", "iv": "00000000000000000000000000000000",
               "input_format": "文本", "output_format": "Base64"},
              {"text": "aDAz6YvWFSiFM4seQGAscA==", "action": "解密", "key": "0123456789abcdef"}],
    keywords=["aes", "des", "3des", "cbc", "ecb", "ctr", "分组", "对称"],
)
def block_tool(text, action="解密", algorithm="AES", mode="CBC", key="", key_format="文本", iv="", iv_format="十六进制",
               padding="PKCS#7", input_format="Base64", output_format="文本", *, _step=None):
    cls = ALGOS[algorithm]
    k = to_bytes(key, key_format)
    try:
        cipher = cls(k)
    except ValueError as e:
        raise ToolError(str(e))
    bs = cls.block_size
    ivb = b""
    if mode != "ECB":
        ivb = to_bytes(iv, iv_format) if iv else bytes(bs)
    data = to_bytes(text, input_format)
    if _step:
        _step("准备分组运算", "按输入格式读取数据、密钥及模式参数", action=action, cipher=algorithm, mode=mode,
              block_size=bs, key=k, iv=ivb, data=data)
    try:
        if action == "加密":
            if mode in ("ECB", "CBC") and padding != "不填充":
                padded = pad(data, bs, padding)
                if _step:
                    _padding_step(_step, padding, bs, data, padded)
                data = padded
            return _format_result(mode_encrypt(cipher, mode, data, ivb, step=_step), output_format, _step)
        out = mode_decrypt(cipher, mode, data, ivb, step=_step)
        if mode in ("ECB", "CBC") and padding != "不填充":
            try:
                unpadded = unpad(out, bs, padding)
            except ValueError as e:
                if _step:
                    _step("填充检查失败", "保留完整解密结果", padding=padding, error=str(e), data=out)
                return [fields([["提示", str(e) + "。下面是未去除填充的结果"]]), _format_result(out, output_format, _step)]
            if _step:
                _padding_step(_step, padding, bs, out, unpadded, remove=True)
            out = unpadded
        return _format_result(out, output_format, _step)
    except ValueError as e:
        raise ToolError(str(e))

@tool(
    "modern.padding", "填充", "modern", "3.2.7",
    trace_when={},
    summary="PKCS#7、零填充、ANSI X9.23、ISO/IEC 7816-4 的添加与检查",
    flowchart=["把十六进制输入读成字节", "选择块长与填充方式", "按规则补齐或检查末块", "输出处理后的十六进制"],
    principle="""
    分组密码要求数据长度是块长（AES 16、DES 8）的整数倍，不足时按约定补齐：

    | 方式 | 补什么（缺 n 个字节） | 例子（缺 3 个） |
    |---|---|---|
    | PKCS#7 | n 个值为 n 的字节 | `03 03 03` |
    | ANSI X9.23 | n−1 个 0，最后一个为 n | `00 00 03` |
    | ISO/IEC 7816-4 | `80` 后接 0 | `80 00 00` |
    | 零填充 | 全部补 0（原文末尾是 0 时无法区分） | `00 00 00` |

    PKCS#7 在长度恰好是块长倍数时也要补一整块（16 个 `0x10`），这样解密时才能无歧义地去掉填充。
    检查时，数据必须按块对齐。除了零填充，末块还必须含有该方式规定的填充字节。

    `66 6c 61 67` 共 4 字节，块长为 16 时还差 12 字节。PKCS#7 在末尾加 12 个 `0c`。
    将生成的数据用于“检查并去除”，得到原来的 `666c6167`。
    """,
    inputs=[text_input("数据（十六进制）", placeholder="666c6167")],
    options=[field("action", "segmented", "操作", default="添加填充", choices=["添加填充", "检查并去除"]),
             field("scheme", "select", "方式", default="PKCS#7", choices=PADS[:-1]),
             field("block", "number", "块长", default=16, min=1, max=255)],
    examples=[{"text": "666c6167", "action": "添加填充"}],
    keywords=["padding", "pkcs7", "填充"],
)
def padding_tool(text, action="添加填充", scheme="PKCS#7", block=16, *, _step=None):
    data = to_bytes(text, "十六进制")
    bs = int(block)
    if _step:
        _step("读取数据和块长", "每两位十六进制字符转成一个字节", data=data, length=len(data), block_size=bs, scheme=scheme)
    if action == "添加填充":
        result = pad(data, bs, scheme)
        if _step:
            _padding_step(_step, scheme, bs, data, result)
        return result.hex()
    try:
        result = unpad(data, bs, scheme)
    except ValueError as e:
        raise ToolError(str(e))
    if _step:
        _padding_step(_step, scheme, bs, data, result, remove=True)
    return fields([["去除填充后", result.hex()], ["填充正确", "是"]])
