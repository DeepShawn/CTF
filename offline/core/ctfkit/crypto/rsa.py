import base64
import re
from ..registry import ToolError

def der_read(data, i=0):
    """读一个 DER 元素：返回 (标签, 内容, 下一个元素的位置)。"""
    tag = data[i]
    length = data[i + 1]
    i += 2
    if length & 0x80:
        nb = length & 0x7F
        length = int.from_bytes(data[i:i + nb], "big")
        i += nb
    return tag, data[i:i + length], i + length

def der_seq(data):
    out, i = [], 0
    while i < len(data):
        tag, val, i = der_read(data, i)
        out.append((tag, val))
    return out

def parse_key(text):
    s = text.strip()
    if s.startswith("ssh-rsa "):
        blob = base64.b64decode(s.split()[1])
        parts, i = [], 0
        while i < len(blob):
            ln = int.from_bytes(blob[i:i + 4], "big")
            parts.append(blob[i + 4:i + 4 + ln])
            i += 4 + ln
        return "OpenSSH 公钥", {"e": int.from_bytes(parts[1], "big"), "n": int.from_bytes(parts[2], "big")}
    m = re.search(r"-----BEGIN ([A-Z ]+)-----(.*?)-----END \1-----", s, re.S)
    if not m:
        raise ToolError("没有找到 -----BEGIN ... KEY----- 格式的密钥，也不是 ssh-rsa 公钥")
    kind = m.group(1)
    try:
        der = base64.b64decode(re.sub(r"\s|[A-Za-z-]+:.*\n", "", m.group(2)))
    except Exception:
        raise ToolError("密钥内容不是有效的 Base64")
    if "ENCRYPTED" in kind or "Proc-Type" in m.group(2):
        raise ToolError("这是加密的私钥，需要先用密码解密：openssl rsa -in key.pem -out plain.pem")
    _, body, _ = der_read(der)
    items = der_seq(body)
    ints = lambda seq: [int.from_bytes(v, "big") for t, v in seq if t == 0x02]   # noqa: E731
    if kind == "RSA PUBLIC KEY":
        n, e = ints(items)[:2]
        return "PKCS#1 公钥", {"n": n, "e": e}
    if kind == "PUBLIC KEY":
        bitstr = [v for t, v in items if t == 0x03][0][1:]       # 去掉“未使用位数”字节
        _, inner, _ = der_read(bitstr)
        n, e = ints(der_seq(inner))[:2]
        return "X.509 SubjectPublicKeyInfo 公钥", {"n": n, "e": e}
    if kind == "RSA PRIVATE KEY":
        v = ints(items)
        return "PKCS#1 私钥", dict(zip(["version", "n", "e", "d", "p", "q", "dp", "dq", "qinv"], v))
    if kind == "PRIVATE KEY":
        octet = [v for t, v in items if t == 0x04][0]
        _, inner, _ = der_read(octet)
        v = ints(der_seq(inner))
        return "PKCS#8 私钥", dict(zip(["version", "n", "e", "d", "p", "q", "dp", "dq", "qinv"], v))
    raise ToolError("暂不支持 %s" % kind)
