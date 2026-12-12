import re

import struct

from ..registry import ToolError, field, tool

from ..util import fields, parse_hex, parse_int, table

@tool(
    "pwn.pack", "打包 / 解包（p32 / p64）", "pwn", "6.2.3",
    summary="整数与字节互转，等价于 pwntools 的 p32 / p64 / u32 / u64",
    principle="""
    PWN 中要把地址写成字节发给程序。地址在内存里是**小端序**（低字节在前），如地址 `0x400586`
    发送的字节是 `86 05 40 00`。pwntools 用 `p32(0x400586)` / `p64(...)` 打包，`u32(data)` / `u64(...)` 解包。
    """,
    inputs=[field("text", "string", "整数 / 十六进制字节", default="0x400586")],
    options=[field("action", "segmented", "操作", default="打包（整数→字节）", choices=["打包（整数→字节）", "解包（字节→整数）"]),
             field("bits", "segmented", "位数", default="64", choices=["32", "64"]),
             field("endian", "segmented", "字节序", default="小端", choices=["小端", "大端"])],
    examples=[{"text": "0x400586", "action": "打包（整数→字节）", "bits": "64"},
              {"text": "86 05 40 00", "action": "解包（字节→整数）", "bits": "32"}],
    keywords=["p32", "p64", "u32", "u64", "pack", "打包", "小端"],
)
def pack_tool(text, action="打包（整数→字节）", bits="64", endian="小端"):
    nbytes = int(bits) // 8
    e = "<" if endian == "小端" else ">"
    if action.startswith("打包"):
        v = parse_int(text, "整数")
        if v >= 1 << int(bits) or v < 0:
            raise ToolError("数值超出 %s 位范围" % bits)
        data = v.to_bytes(nbytes, "little" if endian == "小端" else "big")
        return fields([["字节（十六进制）", data.hex()], ["Python 字节串", repr(data)],
                       ["\\x 形式", "".join("\\x%02x" % b for b in data)]])
    data = parse_hex(text)
    if len(data) > nbytes:
        data = data[:nbytes]
    data = data.ljust(nbytes, b"\0")
    return fields([["整数", str(struct.unpack(e + {4: "I", 8: "Q"}[nbytes], data)[0])],
                   ["十六进制", hex(struct.unpack(e + {4: "I", 8: "Q"}[nbytes], data)[0])]])

def read_elf_header(data):
    if data[:4] != b"\x7fELF":
        raise ToolError("不是 ELF 文件")
    is64 = data[4] == 2
    le = data[5] == 1
    e = "<" if le else ">"
    bits = 64 if is64 else 32
    off = 16
    etype, machine = struct.unpack(e + "HH", data[off:off + 4])
    if is64:
        phoff = struct.unpack(e + "Q", data[32:40])[0]
        phentsize, phnum = struct.unpack(e + "HH", data[54:58])
    else:
        phoff = struct.unpack(e + "I", data[28:32])[0]
        phentsize, phnum = struct.unpack(e + "HH", data[42:46])
    machines = {0x3e: "x86-64", 0x03: "x86", 0xb7: "AArch64", 0x28: "ARM", 0x08: "MIPS"}
    return {"bits": bits, "e": e, "is64": is64, "etype": etype, "machine": machines.get(machine, "0x%x" % machine),
            "phoff": phoff, "phentsize": phentsize, "phnum": phnum}

def checksec(data):
    h = read_elf_header(data)
    e, is64 = h["e"], h["is64"]
    segs = []
    for i in range(h["phnum"]):
        base = h["phoff"] + i * h["phentsize"]
        if is64:
            ptype, flags = struct.unpack(e + "II", data[base:base + 8])
            voff = struct.unpack(e + "Q", data[base + 8:base + 16])[0]
            fsz = struct.unpack(e + "Q", data[base + 32:base + 40])[0]
        else:
            ptype = struct.unpack(e + "I", data[base:base + 4])[0]
            voff = struct.unpack(e + "I", data[base + 4:base + 8])[0]
            flags = struct.unpack(e + "I", data[base + 24:base + 28])[0]
            fsz = struct.unpack(e + "I", data[base + 16:base + 20])[0]
        segs.append((ptype, flags, voff, fsz))
    # NX: 有没有 GNU_STACK（ptype 0x6474e551）且不可执行
    nx = True
    for ptype, flags, _, _ in segs:
        if ptype == 0x6474E551:
            nx = not (flags & 1)
    # PIE: etype == 3 (ET_DYN)
    pie = h["etype"] == 3
    # RELRO
    relro = "无"
    for ptype, _, _, _ in segs:
        if ptype == 0x6474E552:   # GNU_RELRO
            relro = "部分"
    canary = b"__stack_chk_fail" in data
    # Full RELRO 的粗略判断：有 GNU_RELRO 段，且导入表里没有延迟绑定的迹象（这里保守地标为部分）
    fortify = b"__printf_chk" in data or b"__memcpy_chk" in data or b"__strcpy_chk" in data
    return h, {"NX（栈不可执行）": "开启" if nx else "关闭", "Canary（栈保护）": "开启" if canary else "关闭",
               "PIE（地址随机化）": "开启" if pie else "关闭", "RELRO": relro + " RELRO" if relro != "无" else "无",
               "FORTIFY": "开启" if fortify else "未检测到"}
