"""离线数据、环境与协议的入门计算。"""

import ipaddress
import re
from collections import Counter

from ..registry import ToolError, field, text_input, tool
from ..util import fields, table


@tool("misc.budget", "虚拟机与容器内存预算", "misc", "0.4",
      summary="估算同时运行多个环境后，主机还剩多少内存。",
      principle="MiB 是内存单位，1 GiB 等于 1024 MiB。虚拟机填分配量，容器填内存上限。这是最保守的预算，实际内存还受共享页、缓存与系统开销影响。",
      flowchart=["换算容量", "扣除系统预留", "累计实例上限", "检查余量"],
      inputs=[field("total", "number", "主机容量（MiB）", 8192, min=1, max=10**7)],
      options=[field("reserve", "number", "系统及其他软件预留（MiB）", 3072, min=0, max=10**7),
               field("limit", "number", "每个实例分配量或上限（MiB）", 2048, min=1, max=10**7),
               field("count", "number", "实例数量", 2, min=1, max=10000)],
      examples=[{"total": 8192, "count": 2}], trace_when={})
def budget(total, reserve, limit, count, *, _step=None):
    available = total - reserve
    left = available - count * limit
    if _step:
        _step("扣除系统预留", "available = total − reserve", total=total, reserve=reserve, available=available)
        _step("核对余量", "left = available − count × limit", count=count, limit=limit, left=left)
    return fields([["可用于实例（MiB）", max(0, available)], ["最多容纳（个）", max(0, available // limit)],
                   ["预计剩余（MiB）" if left >= 0 else "预算缺口（MiB）", abs(left)]])


@tool("forensics.network", "IP 地址与网段换算", "forensics", "1.2.0",
      summary="将 IPv4 或 IPv6 地址与前缀长度换算成掩码和范围。",
      principle="斜杠后的数字是前缀位数。地址总数包括所有位组合，实际可分配数量还要看地址类型和网络约定。全程只计算数字。",
      flowchart=["拆出地址和前缀", "求网络掩码", "首尾地址", "统计位组合"],
      inputs=[text_input("带前缀的地址，例如 192.0.2.37/27")],
      examples=[{"text": "192.0.2.37/27"}, {"text": "2001:db8::1/64"}])
def network(text):
    try:
        if "/" not in text:
            raise ValueError
        ip = ipaddress.ip_interface(text.strip())
    except ValueError:
        raise ToolError("请提供地址和前缀长度，如 192.0.2.37/27") from None
    net = ip.network
    return fields([["协议", f"IPv{net.version}"], ["掩码", str(net.netmask)], ["网段", str(net)],
                   ["首地址", str(net.network_address)], ["末地址", str(net[-1])], ["地址总数", str(net.num_addresses)]])


@tool("forensics.header", "协议头与状态码阅读器", "forensics", "1.2",
      summary="从已保存的 ICMP、Telnet、FTP 或 802.11 片段中取出关键字段。",
      principle="""只读单个片段。ICMPv4 从类型字节开始。Telnet 只接收三字节的协商标记。FTP 输入一行三位响应码。
      802.11 填帧控制的两个字节，低两位为版本，再两位为类型，接下来四位为子类型。不要包含无线抓包的 Radiotap 头。""",
      flowchart=["选择协议", "核对片段长度", "按字节位置取值", "查字段含义"],
      inputs=[text_input("十六进制字节，FTP 填三位状态码")],
      options=[field("protocol", "select", "协议", "ICMPv4", choices=["ICMPv4", "Telnet", "FTP", "802.11"])],
      examples=[{"text": "08 00 f7 ff 00 00 00 00"}], trace_when={})
def header(text, protocol, *, _step=None):
    if _step:
        _step("分清表示方法", "FTP 读取十进制，其他选项读取十六进制", protocol=protocol, length=len(text))
    if protocol == "FTP":
        if not re.fullmatch(r"[1-5][0-9]{2}", text.strip()):
            raise ToolError("只填三位 FTP 响应码，例如 226")
        code = int(text)
        category = ["", "初步肯定", "完成", "还需补充信息", "临时失败", "永久失败"][code // 100]
        items = [["状态码", code], ["状态类别", category], ["常见含义", {
            150: "即将传输数据", 200: "命令成功", 220: "服务就绪", 221: "结束会话",
            226: "数据连接已关闭，操作完成", 425: "数据连接失败", 550: "文件不可用",
        }.get(code, "请结合响应文本核对")]]
    else:
        try:
            data = bytes.fromhex(text)
        except ValueError:
            raise ToolError("请每两位填写一个十六进制字节，如 80 00") from None
        if protocol == "ICMPv4":
            if not 4 <= len(data) <= 65535:
                raise ToolError("ICMPv4 至少需要类型、代码和两字节校验和")
            typ = {0: "回显应答", 3: "目标不可达", 8: "回显请求", 11: "超时"}.get(data[0], "其他类型")
            items = [["类型", f"{data[0]} · {typ}"], ["代码", data[1]], ["校验和字段", data[2:4].hex()]]
            if data[0] in (0, 8) and len(data) >= 8:
                items += [["标识", int.from_bytes(data[4:6], "big")], ["序号", int.from_bytes(data[6:8], "big")]]
        elif protocol == "Telnet":
            if len(data) != 3 or data[0] != 255 or data[1] not in range(251, 255):
                raise ToolError("请填 IAC 协商片段的三个字节，例如 ff fb 01")
            items = [["开始标记", "IAC"], ["协商", ("WILL", "WONT", "DO", "DONT")[data[1] - 251]],
                     ["选项", {0: "二进制", 1: "回显", 3: "抑制继续标记", 24: "终端类型"}.get(data[2], str(data[2]))]]
        else:
            if len(data) != 2:
                raise ToolError("只填帧控制的两个字节，例如 80 00")
            typ, sub = (data[0] >> 2) & 3, data[0] >> 4
            items = [["版本", data[0] & 3], ["类型", ("管理", "控制", "数据", "扩展")[typ]],
                     ["子类型", "8 · Beacon 信标" if (typ, sub) == (0, 8) else sub],
                     ["受保护标记", (data[1] >> 6) & 1]]
    if _step:
        _step("解释字段", "根据字段值查协议定义", result=items)
    return fields(items)


@tool("misc.lookup", "本地资料关键词筛选", "misc", "1.6",
      summary="按行查找多组关键词，保留原始行号。",
      principle="关键词用空格隔开。选择「全部」会缩小范围，选择「任意」可以同时检索同义词。只检索当前输入框，不访问网络。",
      flowchart=["拆分关键词", "统一大小写", "逐行匹配", "列出原文"],
      inputs=[text_input("本地笔记，每行一条")],
      options=[field("terms", "string", "关键词", "校验"), field("match", "segmented", "匹配", "任意", choices=["任意", "全部"])],
      examples=[{"text": "文件校验 SHA256\nPNG 分块 CRC 校验\n音频采样"}])
def lookup(text, terms, match):
    keys = set(terms.casefold().split())
    if not 1 <= len(keys) <= 20 or len(text) > 200000:
        raise ToolError("请提供 1～20 个关键词和不超过 20 万字的文本")
    rows = []
    for i, line in enumerate(text.splitlines(), 1):
        lower = line.casefold()
        if (all if match == "全部" else any)(k in lower for k in keys):
            rows.append([i, line])
    return [fields([["匹配行数", len(rows)], ["显示上限", 200]]), table(["原行号", "内容"], rows[:200])]


@tool("stego.qrsize", "二维码版本与网格尺寸", "stego", "2.5.0",
      summary="在标准二维码的版本、每边模块数和画布大小之间换算。",
      principle="一个模块就是一个黑格或白格。标准 QR 的第 1 版边长 21 格，每升一版增加 4 格。四边各预留 4 格空白。此计算不适用于 Micro QR。",
      flowchart=["读版本或边长", "验证网格", "加静区", "换算像素"],
      inputs=[field("value", "number", "版本或格数", 1, min=1, max=177)],
      options=[field("kind", "segmented", "输入类型", "版本", choices=["版本", "边长"]),
               field("scale", "number", "每格像素", 8, min=1, max=100)],
      examples=[{"value": 1}])
def qrsize(value, kind, scale):
    side = 17 + 4 * value if kind == "版本" else value
    if not 21 <= side <= 177 or (side - 17) % 4:
        raise ToolError("标准版本为 1～40，边长只能是 21、25、29…177")
    return fields([["版本", (side - 17) // 4], ["每边格数", side], ["含静区边长（格）", side + 8],
                   ["正方形画布边长（像素）", (side + 8) * scale]])


@tool("forensics.distribution", "样本分布与重复统计", "forensics", "4.2.4",
      summary="对非敏感标签逐行去重，统计长度分布和重复比例，不回显内容。",
      principle="先去掉空行和首尾空格，再按整行比较。重复率以多出现的行数除以所有非空行数。请用公开的分类标签，不输入口令。",
      flowchart=["去除空行", "统计不同项", "长度分布", "计算重复率"],
      inputs=[text_input("非敏感样本标签，每行一个")], examples=[{"text": "red\nblue\nred\nwhite"}])
def distribution(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not 1 <= len(lines) <= 50000:
        raise ToolError("请填 1～50000 行非敏感标签")
    repeats = len(lines) - len(set(lines))
    return [fields([["非空行", len(lines)], ["重复行", repeats], ["重复率", f"{repeats / len(lines):.1%}"]]),
            table(["长度（字符）", "行数"], sorted(Counter(map(len, lines)).items()))]
