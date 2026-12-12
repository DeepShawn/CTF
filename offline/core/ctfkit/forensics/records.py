"""按格式或长度读取离线样本。"""

from ..registry import TRACE_ITEMS, ToolError, field, text_input, tool
from ..util import fields, parse_hex, parse_int, table


@tool(
    "forensics.tls", "TLS 记录边界", "forensics", "1.2.9",
    summary="检查已保存的 TLS 字节流，列出记录类型、版本字段、偏移和截断情况",
    flowchart=["粘贴从记录头开始的字节", "读取固定 5 字节", "按大端长度划分正文", "检查下一条的起点"],
    principle="""
    在 Wireshark 中先按一个方向重组 TCP 字节流，复制从 TLS 记录开头算起的十六进制数据。
    TLS 记录头占 5 字节。第一字节是类型，接着两字节是记录层版本，最后两字节按大端序表示正文长度。
    示例首条为 15 03 03 00 02，类型 0x15 表示告警，正文占 2 字节，下一条从偏移 7 开始。

    若出现截断，先核对是否只复制了一个 TCP 分段。TLS 1.3 也可在此处写 03 03，
    最终协商版本要回到握手信息核实。本工具只读外层记录，无法显示加密正文的实际内容。
    """,
    inputs=[text_input("单方向 TLS 数据，十六进制")],
    examples=[{"text": "15 03 03 00 02 01 00 17 03 03 00 04 aa bb"}],
    keywords=["tls", "ssl", "https", "流量", "tcp"], trace_when={}, live=False,
)
def tls(text, *, _step=None):
    data = parse_hex(text)
    if not 5 <= len(data) <= 1024 * 1024:
        raise ToolError("请粘贴 5 字节到 1 MiB 的 TLS 记录")
    kinds = {20: "切换密码规范", 21: "告警", 22: "握手", 23: "应用数据", 24: "心跳"}
    offset, rows = 0, []
    if _step:
        _step("检查起点", "记录头固定占 5 字节", total=len(data), header=data[:5])
    while offset < len(data):
        if len(rows) >= 512:
            raise ToolError("超过 512 条记录，请截取部分数据再查看")
        head = data[offset:offset + 5]
        if len(head) < 5:
            rows.append([offset, "头部截断", "—", "—", len(head), f"头部缺 {5 - len(head)} 字节"])
            break
        if head[0] not in kinds or head[1] != 3:
            raise ToolError(f"偏移 {offset} 的类型或版本不符合常见 TLS 记录头。请检查复制起点及传输方向")
        length = int.from_bytes(head[3:], "big")
        actual = min(length, len(data) - offset - 5)
        status = "长度相符" if actual == length else f"正文缺 {length - actual} 字节"
        rows.append([offset, kinds[head[0]], head[1:3].hex(" "), length, actual, status])
        if _step and len(rows) <= TRACE_ITEMS:
            _step(f"第 {len(rows)} 条记录", "预期下一起点 = 当前起点 + 5 + 声明长度",
                  offset=offset, header=head, length=length, actual=actual, expected_next=offset + 5 + length, status=status)
        offset += 5 + actual
    return table(["偏移", "类型", "版本字段", "声明长度", "实有字节", "检查"], rows)


@tool(
    "forensics.offset", "镜像扇区与偏移", "forensics", "1.4.2",
    summary="在镜像字节偏移、逻辑扇区号和扇区内位置之间换算，支持十六进制",
    flowchart=["选择逻辑扇区大小", "统一为字节偏移", "整除得到扇区号", "对照扇区内余数"],
    principle="""
    逻辑扇区是按固定字节数划分的区域，编号从 0 开始。扇区为 512 字节时，偏移 0x401 等于 1025，
    恰好是第 2 号扇区开始再往后 1 字节。反向换算时把扇区号乘以扇区大小，再加上扇区内偏移。

    这里按整个原始镜像计算。若从分区内部计数，请先加上分区起始偏移。可把结果填入十六进制查看器核对。
    """,
    inputs=[text_input("每行一个字节偏移，或一对扇区号与扇区内偏移")],
    options=[field("mode", "select", "输入方式", default="字节偏移", choices=["字节偏移", "扇区号和扇区内偏移"]),
             field("size", "select", "逻辑扇区大小（字节）", default="512", choices=["512", "1024", "2048", "4096"])],
    examples=[{"text": "0x401\n4096"}, {"text": "2 1", "mode": "扇区号和扇区内偏移"}],
    keywords=["磁盘", "内存", "取证", "镜像", "lba", "offset"], trace_when={}, live=False,
)
def offset_tool(text, mode="字节偏移", size="512", *, _step=None):
    size = int(size)
    rows = []
    if _step:
        _step("确定单位", "按字节计算，扇区号从 0 起", mode=mode, size=size)
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != (1 if mode == "字节偏移" else 2) or len(rows) >= 256:
            raise ToolError("每行按模式输入一个偏移或用空格分开的两个数，最多 256 行")
        values = [parse_int(s) for s in parts]
        if min(values) < 0 or (len(values) == 2 and values[1] >= size):
            raise ToolError(f"只能使用非负整数，扇区内偏移范围为 0～{size - 1}")
        value = values[0] if len(values) == 1 else values[0] * size + values[1]
        if value.bit_length() > 64:
            raise ToolError("字节偏移超出 64 位范围")
        sector, remainder = divmod(value, size)
        rows.append([str(value), hex(value), str(sector), remainder])
        if _step and len(rows) <= TRACE_ITEMS:
            _step(f"第 {len(rows)} 行", "偏移 = 扇区号 × 扇区大小 + 余数",
                  offset=value, size=size, sector=sector, remainder=remainder)
    if not rows:
        raise ToolError("请先输入偏移，例如 0x401")
    return table(["十进制字节偏移", "十六进制", "扇区号", "扇区内偏移"], rows)


@tool(
    "pwn.bounds", "分配大小与边界检查", "pwn", "7.0.1",
    summary="用整数验算元素数、单项大小和尾部空间，检查 16、32、64 位计数的容量上限",
    flowchart=["读元素个数和大小", "保留尾部空间", "用除法计算最大安全个数", "比较所需容量与可用空间"],
    principle="""
    例如存放 8 个各占 4 字节的元素，再预留 1 字节，需要 33 字节。若缓冲区只有 32 字节，就应停止写入。
    可以先做除法，确认个数不超过 (可用空间 − 预留) 向下整除单项大小的结果，避免先乘法导致计数溢出。

    这里模拟无符号长度字段。真实程序还需核对分配是否成功和对象的有效期，释放后不再使用原引用。
    工具只做整数计算，不分配输入所指定的内存。
    """,
    inputs=[field("text", "string", "元素数量", default="8")],
    options=[field("unit", "string", "单个元素占用字节", default="4"),
             field("reserve", "string", "额外预留字节", default="1"),
             field("capacity", "string", "可用容量（字节）", default="32"),
             field("bits", "segmented", "无符号长度位宽", default="32", choices=["16", "32", "64"])],
    examples=[{"text": "8"}, {"text": "7"}], trace_when={}, live=False,
    keywords=["malloc", "堆", "边界", "长度", "栈", "溢出", "内存"],
)
def bounds(text, unit="4", reserve="1", capacity="32", bits="32", *, _step=None):
    count, unit, reserve, capacity = [parse_int(v) for v in (text, unit, reserve, capacity)]
    if min(count, reserve, capacity) < 0 or unit < 1 or max(count, reserve, capacity, unit).bit_length() > 64:
        raise ToolError("请输入 64 位以内的非负整数，单个元素大小至少为 1 字节")
    limit = (1 << int(bits)) - 1
    remaining = min(limit, capacity) - reserve
    fit = remaining // unit if remaining >= 0 else -1
    required = count * unit + reserve
    if _step:
        _step("核对长度字段", "最大值 = 2ᵇ − 1", bits=bits, limit=limit, capacity=capacity)
        _step("先预留再整除", "可用 = min(容量, 字段上限) − 预留", remaining=remaining, unit=unit, max_count=fit if fit >= 0 else "预留不足")
        _step("比较容量", "用 Python 整数计算实际需要的字节数", count=count, required=required, fits=count <= fit)
    return fields([["所需字节", str(required)], ["可容纳元素数", str(fit) if fit >= 0 else "连预留空间也不足"],
                   ["长度字段", "可表示" if required <= limit else "超出位宽"],
                   ["可用容量", "足够" if required <= capacity else f"还差 {required - capacity} 字节"],
                   ["结论", "大小检查通过" if count <= fit else "停止写入，先核对长度"]])


@tool(
    "ics.rtu", "Modbus RTU 帧校验", "ics", "8.2.0",
    summary="只读核对一条已保存的串行帧，检查末尾两个字节的 CRC-16/MODBUS 是否一致",
    flowchart=["确认来自串行记录", "分离末尾两字节", "逐字节计算 CRC", "按低字节在前核对"],
    principle="""
    先确认来源是 Modbus RTU 串行记录。TCP 报文使用另一种帧头，请用 Modbus 报文解析。
    按一帧一行的思路，每次复制一整帧。最后两字节为校验值，低字节在前。

    CRC 从 0xffff 开始。将每个数据字节与当前值异或，再做 8 次右移，每次移出 1 时再异或 0xa001。
    结果不符时，核查是否缺字节、拼接了多帧或选错协议。校验一致只能说明通过此项差错检查。
    """,
    inputs=[text_input("已保存的完整 RTU 帧，十六进制")],
    examples=[{"text": "01 03 02 00 2a 39 9b"}], trace_when={}, live=False,
    keywords=["modbus", "rtu", "crc16", "串行", "工控"],
)
def rtu(text, *, _step=None):
    frame = parse_hex(text)
    if not 4 <= len(frame) <= 256:
        raise ToolError("请粘贴一条 4～256 字节的 RTU 帧，保留最后两个校验字节")
    expected = int.from_bytes(frame[-2:], "little")
    crc = 0xffff
    if _step:
        _step("分离记录值", "最后两字节按小端读取", data=frame[:-2], tail=frame[-2:], recorded=f"{expected:04x}")
    for i, byte in enumerate(frame[:-2]):
        before = crc
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xa001 if crc & 1 else 0)
        if _step and i < TRACE_ITEMS:
            _step(f"处理字节 {i + 1}", "异或当前字节，然后逐位右移 8 次", before=f"{before:04x}", byte=f"{byte:02x}", crc=f"{crc:04x}")
    if _step:
        _step("比较校验值", "计算值与记录值按相同字节序比较", matches=crc == expected)
    return fields([["帧长", len(frame)], ["记录值（低字节在前）", frame[-2:].hex(" ")],
                   ["CRC 核对", "一致" if crc == expected else "不一致，请核对边界或传输记录"]])
