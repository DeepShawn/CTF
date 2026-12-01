"""流量分析（教材 1.2）：pcap / pcapng 解析、HTTP / DNS / FTP 提取、USB 键盘与鼠标还原。"""

import struct

from ..registry import ToolError, field, tool
from ..util import fields, file_out, find_flags, parse_hex, show, table
from .files import PCAP_MAGIC, identify


def parse_pcap(data):
    """解析 pcap 或 pcapng，返回数据包列表 [(时间戳, 链路层类型, 帧字节)]。"""
    if data[:4] in PCAP_MAGIC:
        return _parse_classic(data)
    if data[:4] == b"\x0a\x0d\x0d\x0a":
        return _parse_pcapng(data)
    raise ToolError("不是 pcap / pcapng 文件")


def _parse_classic(data):
    end, divisor = PCAP_MAGIC[data[:4]]
    if len(data) < 24:
        raise ToolError("pcap 全局头不完整")
    linktype = struct.unpack_from(end + "I", data, 20)[0] & 0xFFFF
    pkts, i = [], 24
    while i < len(data):
        if i + 16 > len(data):
            raise ToolError("pcap 数据包头不完整（偏移 %d）" % i)
        ts, fraction, caplen, origlen = struct.unpack_from(end + "IIII", data, i)
        i += 16
        if i + caplen > len(data) or caplen > origlen or fraction >= divisor:
            raise ToolError("pcap 数据包长度或时间戳无效（偏移 %d）" % (i - 16))
        pkts.append((ts + fraction / divisor, linktype, data[i:i + caplen]))
        i += caplen
    return pkts


def _interface_options(body, endian):
    resolution, offset = 10 ** -6, 0
    i = 8
    while i + 4 <= len(body):
        code, length = struct.unpack_from(endian + "HH", body, i)
        i += 4
        if code == 0:
            break
        if i + length > len(body):
            raise ToolError("pcapng 接口选项不完整")
        if code == 9 and length == 1:
            v = body[i]
            resolution = (2 if v & 128 else 10) ** -(v & 127)
        elif code == 14 and length == 8:
            offset = struct.unpack_from(endian + "q", body, i)[0]
        i += (length + 3) & ~3
    return resolution, offset


def _parse_pcapng(data):
    pkts, i = [], 0
    end, interfaces = None, []
    while i < len(data):
        if i + 12 > len(data):
            raise ToolError("pcapng 块头不完整（偏移 %d）" % i)
        if data[i:i + 4] == b"\x0a\x0d\x0d\x0a":
            end = {b"\x4d\x3c\x2b\x1a": "<", b"\x1a\x2b\x3c\x4d": ">"}.get(data[i + 8:i + 12])
            interfaces = []
        if end is None:
            raise ToolError("pcapng 字节序标记无效")
        btype, blen = struct.unpack_from(end + "II", data, i)
        if blen < 12 or blen % 4 or i + blen > len(data):
            raise ToolError("pcapng 块长度无效（偏移 %d）" % i)
        if struct.unpack_from(end + "I", data, i + blen - 4)[0] != blen:
            raise ToolError("pcapng 块的首尾长度不一致（偏移 %d）" % i)
        body = data[i + 8:i + blen - 4]
        if btype == 0x0A0D0D0A:
            if len(body) < 16:
                raise ToolError("pcapng 节头不完整")
        elif btype == 1:
            if len(body) < 8:
                raise ToolError("pcapng 接口描述不完整")
            linktype, _, snaplen = struct.unpack_from(end + "HHI", body)
            resolution, offset = _interface_options(body, end)
            interfaces.append((linktype, snaplen, resolution, offset))
        elif btype == 6:
            if len(body) < 20:
                raise ToolError("pcapng 增强数据包头不完整")
            interface, high, low, caplen, origlen = struct.unpack_from(end + "IIIII", body)
            if interface >= len(interfaces) or caplen > origlen or 20 + ((caplen + 3) & ~3) > len(body):
                raise ToolError("pcapng 数据包的接口编号或长度无效")
            linktype, _, resolution, offset = interfaces[interface]
            ts = ((high << 32) | low) * resolution + offset
            pkts.append((ts, linktype, body[20:20 + caplen]))
        elif btype == 3:
            if len(body) < 4 or not interfaces:
                raise ToolError("pcapng 简单数据包缺少有效接口或长度")
            origlen = struct.unpack_from(end + "I", body)[0]
            linktype, snaplen, _, _ = interfaces[0]
            caplen = min(snaplen, origlen) if snaplen else origlen
            if 4 + ((caplen + 3) & ~3) != len(body):
                raise ToolError("pcapng 简单数据包长度无效")
            pkts.append((0, linktype, body[4:4 + caplen]))
        i += blen
    return pkts


def eth_parse(frame, linktype):
    """返回 (协议, 源, 目的, 载荷)。只处理以太网 / IPv4 / TCP / UDP。"""
    if linktype == 1:
        if len(frame) < 14:
            return None
        etype = struct.unpack(">H", frame[12:14])[0]
        payload = frame[14:]
        if etype != 0x0800:
            return ("其他", "", "", payload)
    elif linktype == 101:
        payload = frame
    elif linktype == 113:
        if len(frame) < 16:
            return None
        payload = frame[16:]
        if frame[14:16] != b"\x08\x00":
            return ("其他", "", "", payload)
    else:
        return ("链路层%d" % linktype, "", "", frame)
    if len(payload) < 20 or payload[0] >> 4 != 4:
        return None
    ihl = (payload[0] & 0xF) * 4
    total_len = struct.unpack_from(">H", payload, 2)[0]
    if ihl < 20 or ihl > min(total_len, len(payload)):
        return None
    proto = payload[9]
    src = ".".join(map(str, payload[12:16]))
    dst = ".".join(map(str, payload[16:20]))
    seg = payload[ihl:total_len]
    if struct.unpack_from(">H", payload, 6)[0] & 0x1FFF:
        return ("IP/%d 分片" % proto, src, dst, seg)
    if proto == 6 and len(seg) >= 20:
        sport, dport = struct.unpack(">HH", seg[0:4])
        doff = (seg[12] >> 4) * 4
        if not 20 <= doff <= len(seg):
            return None
        return ("TCP", "%s:%d" % (src, sport), "%s:%d" % (dst, dport), seg[doff:])
    if proto == 17 and len(seg) >= 8:
        sport, dport, length = struct.unpack_from(">HHH", seg)
        if length < 8:
            return None
        return ("UDP", "%s:%d" % (src, sport), "%s:%d" % (dst, dport), seg[8:length])
    if proto == 1:
        return ("ICMP", src, dst, seg[8:] if len(seg) >= 8 else b"")
    return ("IP/%d" % proto, src, dst, seg)


@tool(
    "forensics.pcap", "流量包分析", "forensics", "1.2",
    summary="打开 pcap / pcapng，统计协议与会话，提取 HTTP 文件、DNS 查询、ICMP 数据与所有字符串",
    principle="""
    pcap 文件记录了一段时间内的网络数据包。分析步骤：

    1. **看协议分布和会话**：知道有哪些主机在通信、用的什么协议；
    2. **追踪流**：把某条 TCP 连接的所有数据拼起来看完整内容（HTTP 请求响应、FTP 命令等）；
    3. **导出对象**：HTTP 传输的文件、图片；
    4. **搜 flag**：直接在全部载荷里搜 `flag{`。

    本工具相当于 Wireshark 的“协议分级 + 追踪流 + 导出对象”。常见考点：
    HTTP 上传 / 下载的文件、DNS 隧道（把数据拆进域名）、ICMP 载荷藏数据、WebShell 的 Base64 流量。
    大文件（超过几十 MB）建议在电脑上用 Wireshark。
    """,
    inputs=[field("file", "file", "pcap / pcapng 文件")],
    options=[field("view", "select", "查看", default="概览",
                   choices=["概览", "HTTP", "DNS", "ICMP 载荷", "搜索 flag", "全部字符串"])],
    keywords=["pcap", "wireshark", "流量", "tshark", "pcapng", "http", "dns"],
    live=False,
)
def pcap_tool(file=b"", view="概览"):
    if not file:
        raise ToolError("请先上传 pcap 文件")
    pkts = parse_pcap(file)
    if not pkts:
        raise ToolError("没有解析到数据包")
    parsed = [p for p in (eth_parse(f, lt) for _, lt, f in pkts) if p]
    if view == "概览":
        from collections import Counter
        protos = Counter(p[0] for p in parsed)
        convs = Counter()
        for proto, s, d, _ in parsed:
            if proto in ("TCP", "UDP"):
                convs[tuple(sorted([s, d]))] += 1
        return [fields([["数据包总数", len(pkts)], ["协议分布", "，".join("%s %d" % kv for kv in protos.most_common())]]),
                table(["会话（双方）", "包数"], [[" ↔ ".join(k), v] for k, v in convs.most_common(30)])]
    if view == "HTTP":
        return _http_view(parsed)
    if view == "DNS":
        rows = []
        for proto, s, d, payload in parsed:
            if proto == "UDP" and (d.endswith(":53") or s.endswith(":53")) and len(payload) > 12:
                name = _dns_name(payload)
                if name:
                    rows.append([s, d, name])
        if not rows:
            return "没有找到 DNS 查询。"
        joined = "".join(r[2].split(".")[0] for r in rows)
        return [table(["源", "目的", "查询域名"], rows[:500]),
                fields([["各域名首段拼接（DNS 隧道常见）", joined[:500]]])]
    if view == "ICMP 载荷":
        rows, blob, first_bytes = [], bytearray(), bytearray()
        for proto, s, d, payload in parsed:
            if proto == "ICMP" and payload:
                rows.append([s, d, len(payload), show(payload[:40])])
                blob += payload
                first_bytes.append(payload[0])
        if not rows:
            return "没有找到带载荷的 ICMP 包。"
        return [table(["源", "目的", "载荷长度", "载荷"], rows[:500]),
                fields([["所有载荷拼接", show(bytes(blob))[:500]], ["每包取首字节", show(bytes(first_bytes))[:200]]])]
    # 搜索 flag / 全部字符串
    import re
    alldata = b"\n".join(p[3] for p in parsed)
    if view == "搜索 flag":
        flags = find_flags(alldata.decode("latin-1"))
        return fields([["找到的 flag", "，".join(dict.fromkeys(flags)) or "无（试试“全部字符串”或先导出 HTTP 对象）"]])
    strings = sorted(set(m.group(0).decode("latin-1") for m in re.finditer(rb"[\x20-\x7e]{6,}", alldata)))
    return table(["字符串"], [[s[:300]] for s in strings[:2000]])


def _dns_name(payload):
    if len(payload) < 12 or payload[4:6] == b"\0\0":
        return ""
    i, parts = 12, []
    visited = set()
    while i < len(payload) and i not in visited:
        visited.add(i)
        ln = payload[i]
        if ln == 0:
            return ".".join(parts)
        if ln & 0xC0 == 0xC0 and i + 1 < len(payload):
            i = (ln & 0x3F) << 8 | payload[i + 1]
            continue
        if ln > 63 or i + 1 + ln > len(payload):
            return ""
        parts.append(payload[i + 1:i + 1 + ln].decode("latin-1", "replace"))
        i += 1 + ln
    return ""


def _http_view(parsed):
    # 按 TCP 会话重组载荷
    streams = {}
    for proto, s, d, payload in parsed:
        if proto != "TCP" or not payload:
            continue
        streams.setdefault((s, d), bytearray()).extend(payload)
    out, rows = [], []
    for (s, d), data in streams.items():
        data = bytes(data)
        if data[:4] in (b"GET ", b"POST", b"HEAD", b"PUT ") or data.startswith(b"HTTP/"):
            line = data.split(b"\r\n", 1)[0].decode("latin-1", "replace")
            rows.append([s, d, line[:120]])
            # 导出响应体
            if b"\r\n\r\n" in data:
                body = data.split(b"\r\n\r\n", 1)[1]
                kind = identify(body[:64])
                if kind and kind[0][0] in ("png", "jpg", "gif", "zip", "pdf", "elf", "bmp", "gz"):
                    out.append(file_out(body, "http_object.%s" % kind[0][0], caption="%s → %s：%s" % (s, d, kind[0][1])))
    if not rows:
        return "没有找到 HTTP 流量。"
    return [table(["源", "目的", "请求 / 响应行"], rows[:300])] + out


# ---------------------------------------------------------------- USB 键盘 / 鼠标

USB_KEYS = {
    0x04: "a", 0x05: "b", 0x06: "c", 0x07: "d", 0x08: "e", 0x09: "f", 0x0a: "g", 0x0b: "h", 0x0c: "i", 0x0d: "j",
    0x0e: "k", 0x0f: "l", 0x10: "m", 0x11: "n", 0x12: "o", 0x13: "p", 0x14: "q", 0x15: "r", 0x16: "s", 0x17: "t",
    0x18: "u", 0x19: "v", 0x1a: "w", 0x1b: "x", 0x1c: "y", 0x1d: "z",
    0x1e: "1", 0x1f: "2", 0x20: "3", 0x21: "4", 0x22: "5", 0x23: "6", 0x24: "7", 0x25: "8", 0x26: "9", 0x27: "0",
    0x28: "\n", 0x29: "[ESC]", 0x2a: "[BACKSPACE]", 0x2b: "\t", 0x2c: " ", 0x2d: "-", 0x2e: "=", 0x2f: "[",
    0x30: "]", 0x31: "\\", 0x33: ";", 0x34: "'", 0x35: "`", 0x36: ",", 0x37: ".", 0x38: "/",
}
USB_SHIFT = {"1": "!", "2": "@", "3": "#", "4": "$", "5": "%", "6": "^", "7": "&", "8": "*", "9": "(", "0": ")",
             "-": "_", "=": "+", "[": "{", "]": "}", "\\": "|", ";": ":", "'": "\"", "`": "~", ",": "<", ".": ">", "/": "?"}


def decode_usb_keyboard(reports):
    out = []
    pressed = set()
    caps_lock = False
    for r in reports:
        if len(r) < 8:
            continue
        keys = dict.fromkeys(r[2:8])
        if any(k in keys for k in (1, 2, 3)):  # HID rollover / POST fail / undefined
            continue
        shift = bool(r[0] & 0x22)
        for key in keys:
            if key in pressed:
                continue
            if key == 0x39:
                caps_lock = not caps_lock
            ch = USB_KEYS.get(key)
            if ch is None:
                continue
            if "a" <= ch <= "z" and shift != caps_lock:
                ch = ch.upper()
            elif shift:
                ch = USB_SHIFT.get(ch, ch)
            if ch == "[BACKSPACE]":
                if out:
                    out.pop()
            else:
                out.append(ch)
        pressed = set(keys)
    return "".join(out)


@tool(
    "forensics.usb", "USB 流量还原", "forensics", "1.2.8",
    summary="从 USB HID 数据还原键盘输入（含大小写、退格）或画出鼠标轨迹",
    principle="""
    USB 键盘、鼠标通过 HID 报文传输按键和移动。题目通常用 `tshark` 把这些报文导出成一列十六进制，交给本工具还原。

    **键盘**：每个报文 8 字节，第 1 字节是修饰键，第 3～8 字节是按键编码
    （`0x04`=a、`0x05`=b……）。用完整报文区分持续按住与再次按下，Shift 和 Caps Lock 决定大小写。

    **鼠标**：每个报文第 1 字节是按键，第 2、3 字节是 X、Y 的相对移动量（有符号）。
    把每一步累加画成轨迹图，常常画出 flag。

    **导出方法**：`tshark -r usb.pcap -T fields -e usbhid.data`（或 `usb.capdata`），
    把输出粘贴进来，一行一个报文。
    """,
    inputs=[field("text", "text", "USB HID 数据（每行一个报文，十六进制）", placeholder="0000040000000000\n0000050000000000")],
    options=[field("device", "segmented", "设备", default="键盘", choices=["键盘", "鼠标"])],
    keywords=["usb", "hid", "键盘", "鼠标", "tshark", "usbhid"],
    live=False,
)
def usb_tool(text, device="键盘"):
    reports = []
    for i, line in enumerate(text.splitlines(), 1):
        if line.strip():
            try:
                reports.append(parse_hex(line))
            except ToolError as e:
                raise ToolError("第 %d 行：%s" % (i, e)) from None
    if not reports:
        raise ToolError("请粘贴 USB HID 数据，一行一个报文")
    if device == "键盘":
        # 有些报文第一个字节不是修饰键而是报文号，自动对齐到 8 字节
        norm = []
        for r in reports:
            if len(r) == 8:
                norm.append(r)
            elif len(r) > 8:
                norm.append(r[-8:])
            else:
                norm.append(r.ljust(8, b"\0"))
        typed = decode_usb_keyboard(norm)
        return fields([["还原的输入", typed], ["其中的 flag", "，".join(find_flags(typed)) or "无"]])
    # 鼠标：画轨迹
    x = y = 0
    pts = [(0, 0)]
    minx = miny = maxx = maxy = 0
    for r in reports:
        if len(r) < 3:
            continue
        dx = r[1] - 256 if r[1] > 127 else r[1]
        dy = r[2] - 256 if r[2] > 127 else r[2]
        x += dx
        y += dy
        pts.append((x, y))
        minx, maxx, miny, maxy = min(minx, x), max(maxx, x), min(miny, y), max(maxy, y)
    w, h = maxx - minx + 1, maxy - miny + 1
    if w * h > 4_000_000 or w <= 0 or h <= 0:
        raise ToolError("轨迹范围异常（%d × %d），数据可能不是鼠标报文" % (w, h))
    from ..imagelib import encode_png
    from ..util import image
    scale = max(1, min(4, 1200 // max(w, h)))
    canvas = [(255, 255, 255)] * (w * scale * h * scale)
    for px, py in pts:
        cx, cy = (px - minx) * scale, (py - miny) * scale
        for a in range(scale):
            for b in range(scale):
                idx = (cy + b) * w * scale + cx + a
                if 0 <= idx < len(canvas):
                    canvas[idx] = (15, 107, 99)
    return [image(encode_png(w * scale, h * scale, canvas, "RGB"), "image/png", "鼠标轨迹（%d × %d）" % (w, h)),
            fields([["报文数", len(reports)], ["轨迹范围", "%d × %d" % (w, h)]])]
