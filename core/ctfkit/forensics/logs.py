"""本地访问日志与身份事件的汇总。"""

import csv
import io
import re
from collections import Counter
from urllib.parse import urlsplit

from ..registry import ToolError, field, text_input, tool
from ..util import fields, table

ACCESS = re.compile(r'^(\S+)\s+\S+\s+\S+\s+\[([^]]+)\]\s+"([^"]*)"\s+([1-5]\d\d)\s+(\d+|-)')
AUTH_EVENT = re.compile(r"\b(Accepted password|Accepted publickey|Failed password|session opened|session closed)\b", re.I)
AUTH_HOST = re.compile(r"\bfrom ([0-9a-f:.]+)\b", re.I)
EVENT_IDS = {"4624": "登录成功", "4625": "登录失败", "4634": "会话结束", "4720": "创建账户",
             "4726": "删除账户", "1102": "审核日志被清除"}


def access_stats(lines):
    statuses, methods, paths, sources = Counter(), Counter(), Counter(), Counter()
    matched, total_bytes = 0, 0
    for line in lines:
        match = ACCESS.match(line)
        if not match:
            continue
        source, _, request, status, size = match.groups()
        matched += 1
        statuses[status] += 1
        sources[source] += 1
        if size != "-":
            total_bytes += int(size)
        parts = request.split()
        if len(parts) >= 2:
            methods[parts[0]] += 1
            try:
                paths[urlsplit(parts[1]).path or "/"] += 1
            except ValueError:
                paths[parts[1].split("?", 1)[0]] += 1
    return matched, [fields([["响应字节数", total_bytes]]), table(["状态码", "次数"], sorted(statuses.items())),
                     table(["方法", "次数"], methods.most_common(30)), table(["路径", "次数"], paths.most_common(30)),
                     table(["来源", "次数"], sources.most_common(30))]


def auth_stats(lines):
    events, sources = Counter(), Counter()
    for line in lines:
        event = AUTH_EVENT.search(line)
        if event:
            events[event.group(1).lower()] += 1
            source = AUTH_HOST.search(line)
            if source:
                sources[source.group(1)] += 1
    return sum(events.values()), [table(["身份事件", "次数"], events.most_common()),
                                  table(["来源", "次数"], sources.most_common(30))]


def windows_stats(text):
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    names = {(name or "").strip().lower().replace(" ", ""): name for name in reader.fieldnames or ()}
    header = names.get("eventid") or names.get("id") or names.get("事件id") or names.get("事件编号")
    if not header:
        raise ToolError("CSV 表头需要包含 Event ID 或事件 ID")
    events = Counter()
    for row in reader:
        value = (row.get(header) or "").strip()
        if value.isdecimal():
            events[value] += 1
    return sum(events.values()), [table(["事件 ID", "含义", "次数"],
                                      [[key, EVENT_IDS.get(key, "查看事件来源"), count] for key, count in events.most_common(50)])]


@tool(
    "forensics.logs", "日志统计", "forensics", "1.3",
    summary="统计 Web 访问、Linux 身份事件与 Windows 导出 CSV",
    flowchart=["选择日志格式", "逐行提取事件字段", "统计次数和来源", "结合时间范围核对异常"],
    principle="""先查看来源、时间范围和日志格式。Web 访问日志可按状态码、请求方法、路径、来源统计。Linux 身份日志可汇总成功与失败事件。Windows 事件查看器可将事件导出为 CSV，再按事件 ID 统计。

    一条 404 只能说明请求未命中资源。结合重复次数、时间分布与应用日志判断是否需要调阅证据。查询字符串从路径统计中移除。""",
    inputs=[text_input("日志文本")],
    options=[field("format", "select", "格式", default="Web 访问", choices=["Web 访问", "Linux 身份", "Windows CSV"])],
    examples=[{"text": '192.0.2.32 - - [10/Dec/2026:14:30:00 +0000] "GET /notes HTTP/1.1" 200 96\n192.0.2.32 - - [10/Dec/2026:14:30:01 +0000] "GET /old HTTP/1.1" 404 32'}],
    live=False,
)
def logs_tool(text, format="Web 访问"):
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        raise ToolError("请粘贴要分析的日志")
    if format == "Windows CSV":
        count, groups = windows_stats(text)
        return [fields([["识别到的事件", count]]), *groups]
    parser = access_stats if format == "Web 访问" else auth_stats
    count, groups = parser(lines)
    return [fields([["识别到的行", count], ["其余行", len(lines) - count]]), *groups]
