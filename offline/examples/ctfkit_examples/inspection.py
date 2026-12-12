"""Explanations of cryptography and defensive data checks using small, fixed samples."""

import io
import math
import zipfile
from collections import Counter
from urllib.parse import urlsplit


def feistel_rounds(data, keys):
    """先记录正向每轮的左右两半，再反向验证。"""
    left, right = data
    states = []
    for k in keys:
        left, right = right, left ^ ((right + k) % 256)
        states.append(bytes([left, right]).hex(" "))
    for k in reversed(keys):
        left, right = right ^ ((left + k) % 256), left
    return states, bytes([left, right]) == data


def pigpen(text):
    """A～I 为无点井格，J～R 复用相同边框并加点。"""
    grid = "┘⊔└⊐□⊏┐⊓┌"
    cross = "∨><∧"
    shapes = [c + dot for group in (grid, cross) for dot in ("", "·") for c in group]
    return " ".join(shapes[ord(c) - 65] for c in text.upper() if "A" <= c <= "Z")


def rsa_parameters():
    """使用给定的小素数，依次验算 n、φ、d、密文和还原值。"""
    p, q, e, m = 61, 53, 17, 65
    n = p * q
    phi = (p - 1) * (q - 1)
    assert math.gcd(e, phi) == 1
    d = pow(e, -1, phi)
    c = pow(m, e, n)
    return n, phi, d, c, pow(c, d, n)


def point_double():
    """在 y² = x³ + 2x + 3 模 97 的曲线上验算 2P。"""
    x, y, p = 3, 6, 97
    slope = (3 * x * x + 2) * pow(2 * y, -1, p) % p
    u = (slope * slope - 2 * x) % p
    v = (slope * (x - u) - y) % p
    return slope, (u, v), (v * v - u ** 3 - 2 * u - 3) % p == 0


def tls_record(data):
    """读取一条记录的长度，核对实际可用的正文。"""
    if len(data) < 5:
        raise ValueError("记录头不足 5 字节")
    declared = int.from_bytes(data[3:5], "big")
    actual = len(data[5:5 + declared])
    return data[0], data[1:3].hex(), declared, actual, declared - actual


def sector_position(offset, size):
    """用整数除法定位，再还原字节地址作为复核。"""
    sector, inside = divmod(offset, size)
    return sector, inside, sector * size + inside


def zip_headers(sample):
    """仅检查归档内记录的标志，不提取文件。"""
    rows = []
    raw = sample.getvalue()
    with zipfile.ZipFile(sample) as z:
        for item in z.infolist():
            start = item.header_offset
            if raw[start:start + 4] != b"PK\x03\x04":
                raise ValueError("文件头缺失")
            local = int.from_bytes(raw[start + 6:start + 8], "little")
            rows.append((item.filename, item.flag_bits & 1, local & 1))
    return rows


def failure_window(seconds, width):
    """输入是已脱敏失败事件的秒数，计算每个时刻之前窗口内的数量。"""
    ordered = sorted(seconds)
    left = 0
    rows = []
    if width <= 0:
        raise ValueError("窗口宽度必须为正")
    for right, now in enumerate(ordered):
        while now - ordered[left] >= width:
            left += 1
        rows.append((now, right - left + 1))
    return rows


def cookie_attributes(line):
    """跳过名称和值，只看分号之后的属性。"""
    parts = line.split(";")[1:]
    attrs = {p.strip().split("=", 1)[0].lower() for p in parts}
    return sorted({"secure", "httponly", "samesite"} - attrs)


def safe_size(count, size, tail, limit):
    """检查尾部预留和单项大小，再比较个数上限。"""
    if min(count, tail, limit) < 0 or size <= 0 or tail > limit:
        return False
    return count <= (limit - tail) // size


def lifecycle(events):
    """在纸面记录中核对成对的创建和释放操作。"""
    live, notes = set(), []
    for i, (action, name) in enumerate(events, 1):
        if action == "new" and name not in live:
            live.add(name)
        elif action == "free" and name in live:
            live.remove(name)
        else:
            notes.append((i, name))
    return notes, sorted(live)


def rtu_check(frame):
    """只比较串行帧末尾的两字节与本地计算结果。"""
    if not 4 <= len(frame) <= 256:
        raise ValueError("请检查串行帧边界")
    value = 0xffff
    for byte in frame[:-2]:
        value ^= byte
        for _ in range(8):
            value = (value >> 1) ^ (0xa001 if value & 1 else 0)
    return value == int.from_bytes(frame[-2:], "little")


def parameters_seen(query):
    """只记录查询参数名及次数，避免把原始值留在报告中。"""
    from urllib.parse import parse_qsl
    pairs = parse_qsl(query, keep_blank_values=True)
    return dict(Counter(key for key, value in pairs))


def url_policy(text):
    """对一个固定文档站点检查 HTTPS、主机和端口，不发出访问请求。"""
    try:
        url = urlsplit(text)
        return (url.scheme == "https" and url.hostname == "docs.example.test"
                and url.username is None and url.port in (None, 443))
    except ValueError:
        return False


def login_distribution(events):
    """每个匿名账号统计两类事件，计数不保留任何凭据。"""
    totals = {}
    for user, status in events:
        row = totals.setdefault(user, {"OK": 0, "FAIL": 0})
        row[status] += 1
    return totals


def size_space(width):
    """计算位数与不同数值个数的关系，不生成候选内容。"""
    return [(n, 2 ** n) for n in range(1, width + 1)]
