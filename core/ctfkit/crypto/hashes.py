import hashlib

import hmac

import itertools

import re

import string

import zlib

from ..registry import ToolError, field, text_input, tool

from ..util import INPUT_FORMATS, table, to_bytes

ALGORITHMS = ["md5", "sha1", "sha224", "sha256", "sha384", "sha512",
              "sha3_224", "sha3_256", "sha3_384", "sha3_512", "blake2b", "blake2s"]

def digest(name, data):
    if name == "crc32":
        return "%08x" % (zlib.crc32(data) & 0xFFFFFFFF)
    if name == "adler32":
        return "%08x" % (zlib.adler32(data) & 0xFFFFFFFF)
    return hashlib.new(name, data).hexdigest()

@tool(
    "hash.digest", "哈希计算", "hash", "3.4.0",
    trace_when={},
    summary="MD5、SHA-1、SHA-2、SHA-3、BLAKE2、CRC32 一次全部算出",
    flowchart=["选择文本或十六进制输入", "把输入转换为字节", "用各算法计算摘要或校验值", "按算法与位数查看结果"],
    principle="""
    哈希函数把任意长度的数据变成固定长度的“摘要”，有三个特点：

    1. **相同输入，结果一定相同**；输入改一个字节，结果完全不同；
    2. **不可逆**：无法从摘要算回原文，只能猜原文再比对（即“爆破”）；
    3. **长度固定**：MD5 是 128 位（32 个十六进制字符），SHA-1 是 160 位（40 个），SHA-256 是 256 位（64 个）。

    MD5 与 SHA-1 已能人为构造碰撞（两段不同数据得到相同摘要），不应再用于安全场合，但 CTF 中仍很常见。
    CRC32 不是密码学哈希，只用于校验数据是否损坏，很容易反推（见教材 1.5.3 CRC 碰撞）。

    文本 `abc` 的 UTF-8 字节是 `61 62 63`。换成十六进制模式输入 `616263` 会得到同一结果，SHA-256 摘要以 `ba7816bf` 开头。
    文本末尾的空格或换行也会参与计算。
    """,
    inputs=[text_input(placeholder="flag")],
    options=[field("input_format", "segmented", "输入格式", default="文本", choices=INPUT_FORMATS),
             field("upper", "switch", "大写字母", default=False)],
    examples=[{"text": "abc"}],
    keywords=["hash", "md5", "sha1", "sha256", "crc32", "哈希", "摘要"],
)
def digest_tool(text, input_format="文本", upper=False, *, _step=None):
    data = to_bytes(text, input_format)
    if _step:
        _step("准备输入字节", "按输入格式读取原始字节", input_format=input_format, data=data, length=len(data))
    rows = []
    for name in ALGORITHMS + ["crc32", "adler32"]:
        h = digest(name, data)
        label, bits = name.upper().replace("_", "-"), len(h) * 4
        rendered = h.upper() if upper else h
        rows.append([label, bits, rendered])
        if _step:
            _step("计算 %s" % label, "%s(data) → 十六进制" % label, algorithm_name=label, data=data, bits=bits, digest=rendered)
    return table(["算法", "位数", "结果"], rows)

@tool(
    "hash.hmac", "HMAC", "hash", "3.4.0",
    trace_when={},
    summary="带密钥的哈希：HMAC-MD5 / SHA-1 / SHA-256 / SHA-512",
    flowchart=["将消息和密钥编码为 UTF-8", "选择哈希算法", "计算内层和外层哈希", "输出十六进制认证标签"],
    principle="""
    HMAC 是带密钥的哈希：`HMAC(K, m) = H((K ⊕ opad) ‖ H((K ⊕ ipad) ‖ m))`。
    它用来验证消息没有被篡改、且确实来自持有密钥的人，常见于 API 签名与 JWT（HS256 即 HMAC-SHA256）。

    与直接计算 `H(密钥 + 消息)` 不同，HMAC 不受长度扩展攻击（教材 3.4.2）影响。

    接收方使用原始消息字节和同一密钥重算 HMAC，并用恒定时间比较检查标签。
    工具以 UTF-8 处理消息与密钥。填入示例并选择 SHA-256，标签以 `f7bc83f4` 开头。
    """,
    inputs=[text_input("消息", placeholder="message")],
    options=[field("key", "string", "密钥", default="key"),
             field("algorithm", "select", "算法", default="sha256", choices=["md5", "sha1", "sha256", "sha512"])],
    examples=[{"text": "The quick brown fox jumps over the lazy dog", "key": "key", "algorithm": "sha256"}],
    keywords=["hmac", "签名"],
)
def hmac_tool(text, key="key", algorithm="sha256", *, _step=None):
    k, message = key.encode("utf-8"), text.encode("utf-8")
    if not _step:
        return hmac.new(k, message, algorithm).hexdigest()
    size = hashlib.new(algorithm).block_size
    _step("读取消息与密钥", "将文本编码为 UTF-8 字节", message=message, key=k, hash_name=algorithm, block_size=size)
    normalized = (hashlib.new(algorithm, k).digest() if len(k) > size else k).ljust(size, b"\0")
    _step("归一化密钥", "超长密钥先取摘要，再补 0 至哈希块长", key=normalized, block_size=size)
    inner_key = bytes(byte ^ 0x36 for byte in normalized)
    outer_key = bytes(byte ^ 0x5c for byte in normalized)
    inner = hashlib.new(algorithm, inner_key + message).digest()
    _step("计算内层摘要", "inner = H((K ⊕ ipad) ‖ message)", inner_key=inner_key, message=message, inner=inner)
    tag = hashlib.new(algorithm, outer_key + inner).hexdigest()
    _step("计算认证标签", "tag = H((K ⊕ opad) ‖ inner)", outer_key=outer_key, inner=inner, tag=tag)
    return tag

HEX_BY_LEN = {
    8: ["CRC32", "Adler-32"],
    16: ["MySQL 3.x（OLD_PASSWORD）", "MD5 的一半（如截取的 16 位 MD5）"],
    32: ["MD5", "NTLM", "MD4"],
    40: ["SHA-1", "MySQL 5.x（去掉开头的 *）", "RIPEMD-160"],
    56: ["SHA-224", "SHA3-224"],
    64: ["SHA-256", "SHA3-256", "BLAKE2s"],
    96: ["SHA-384", "SHA3-384"],
    128: ["SHA-512", "SHA3-512", "BLAKE2b", "Whirlpool"],
}

PREFIXES = [
    (r"^\$1\$", "MD5-crypt（Linux /etc/shadow）"), (r"^\$2[abxy]?\$", "bcrypt"),
    (r"^\$5\$", "SHA-256-crypt（Linux /etc/shadow）"), (r"^\$6\$", "SHA-512-crypt（Linux /etc/shadow）"),
    (r"^\$y\$", "yescrypt（较新的 Linux /etc/shadow）"), (r"^\$apr1\$", "Apache MD5（.htpasswd）"),
    (r"^\$argon2", "Argon2"), (r"^\$P\$|^\$H\$", "phpass（WordPress、phpBB）"),
    (r"^\*[0-9A-F]{40}$", "MySQL 4.1+ 密码哈希"), (r"^pbkdf2_sha256\$", "PBKDF2（Django）"),
    (r"^\{SHA\}", "SHA-1 Base64（LDAP / .htpasswd）"), (r"^[a-f0-9]{32}:[^:]+$", "加盐的 MD5（哈希:盐）"),
]

@tool(
    "hash.identify", "哈希类型识别", "hash", "3.4.1",
    summary="按长度、字符集与前缀推测是哪种哈希",
    flowchart=["检查摘要字符串的前缀", "统计字符数并检查字符集", "列出符合格式的候选", "结合数据来源确认算法"],
    principle="""
    哈希值本身不带类型信息，只能根据**长度**和**格式**推测：

    - 32 个十六进制字符多半是 MD5，40 个是 SHA-1，64 个是 SHA-256；
    - `$1$`、`$6$` 开头的是 Linux `/etc/shadow` 中的加盐密码哈希；`$2a$`、`$2y$` 开头的是 bcrypt。

    同一长度可能对应多种算法，识别结果按常见程度排列，需要逐个尝试。

    64 个十六进制字符表示 256 位。SHA-256、SHA3-256 和 BLAKE2s 都可能产生这种外观。
    确认算法时查阅生成方文档，或用已知输入和摘要核对。
    """,
    inputs=[text_input("哈希值", placeholder="5f4dcc3b5aa765d61d8327deb882cf99")],
    examples=[{"text": "5f4dcc3b5aa765d61d8327deb882cf99"}],
    keywords=["识别", "identify", "hash type"],
)
def identify_tool(text):
    rows = []
    for line in [l.strip() for l in text.splitlines() if l.strip()][:50]:
        guesses = [name for pat, name in PREFIXES if re.search(pat, line)]
        if re.fullmatch(r"[0-9a-fA-F]+", line):
            guesses += HEX_BY_LEN.get(len(line), [])
            if len(line) == 32 and line.lower().startswith("0e") and line[2:].isdigit():
                guesses.append("注意：0e 开头且其余全是数字，PHP 弱类型比较中等于 0（教材 4.3）")
        elif re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", line) and len(line) % 4 == 0:
            n = len(line) * 3 // 4 - line.count("=")
            guesses += ["Base64 编码的 %d 字节数据（%d 字节对应 %s）" % (
                n, n, {16: "MD5", 20: "SHA-1", 32: "SHA-256", 64: "SHA-512"}.get(n, "未知算法"))]
        rows.append([line if len(line) <= 70 else line[:70] + "…", len(line), "；".join(guesses) or "无法识别"])
    if not rows:
        raise ToolError("请输入哈希值，一行一个")
    return table(["哈希值", "长度", "可能的类型"], rows)
