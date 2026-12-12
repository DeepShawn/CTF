"""Local file checks, JSON readability and UTC timestamps."""

import hashlib
import hmac
import json
import re
from datetime import datetime, timezone

from ..registry import ToolError, field, text_input, tool
from ..util import fields


@tool(
    "hash.file", "文件摘要核对", "hash", "3.4",
    summary="计算文件的 SHA-256 与 SHA-512，也可与可信摘要比较",
    principle="文件摘要为相同的文件字节生成相同指纹。先选自己的文件副本。需要核对时，从可信来源复制完整 SHA-256，再观察是否匹配。",
    flowchart=["选择本地文件", "读取原字节", "计算 SHA-256 与 SHA-512", "可选核对已知摘要"],
    inputs=[field("file", "file", "本地文件")],
    options=[field("expected", "string", "可信 SHA-256（可选）", default="", help="填 64 位十六进制摘要。")],
    examples=[{"file": {"$b64": "YWJj", "name": "abc.txt"},
               "expected": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}],
    live=False,
)
def file_digest(file=b"", expected=""):
    digest = hashlib.sha256(file).hexdigest()
    report = [["文件字节数", len(file)], ["SHA-256", digest], ["SHA-512", hashlib.sha512(file).hexdigest()]]
    if expected.strip():
        reference = expected.strip().lower()
        if not re.fullmatch(r"[a-f0-9]{64}", reference):
            raise ToolError("SHA-256 应包含 64 位十六进制数字。请粘贴完整摘要。")
        report.append(["SHA-256 核对", "匹配" if hmac.compare_digest(reference, digest) else "不匹配"])
    return fields(report)


@tool(
    "misc.json", "JSON 整理与校验", "misc",
    summary="缩进或压缩 JSON，错误时定位行和列",
    principle="JSON 用花括号表示对象，用方括号表示数组。键名用双引号。缩进只改变展示，解析成功后可对照字段内容。",
    flowchart=["读取输入文本", "解析 JSON 值", "定位语法错误或输出格式化文本"],
    inputs=[text_input("JSON 文本", '{"status":200,"path":"/"}')],
    options=[field("style", "segmented", "输出格式", default="缩进", choices=["缩进", "紧凑"]),
             field("sort", "switch", "按键排序", default=False)],
    examples=[{"text": '{"status":200,"path":"/"}'}],
)
def json_format(text, style="缩进", sort=False):
    def constant(name):
        raise ToolError(f"JSON 不支持 {name}，请改用数字或 null。")

    def unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ToolError(f"同一对象中出现重复的键 {key!r}，请先确认要保留的值。")
            result[key] = value
        return result

    try:
        parsed = json.loads(text, parse_constant=constant, object_pairs_hook=unique_object)
    except json.JSONDecodeError as error:
        raise ToolError(f"第 {error.lineno} 行第 {error.colno} 列无法解析。检查引号、括号及逗号。") from None
    if style == "紧凑":
        return json.dumps(parsed, ensure_ascii=False, sort_keys=sort, separators=(",", ":"))
    return json.dumps(parsed, ensure_ascii=False, sort_keys=sort, indent=2)


@tool(
    "misc.timestamp", "Unix 时间与 UTC", "misc",
    summary="把秒或毫秒时间戳显示为 UTC 时间",
    principle="Unix 时间戳从 1970 年 1 月 1 日 UTC 计起。日志中常见 10 位的秒或 13 位的毫秒。根据数据来源选择单位。",
    flowchart=["读入整数", "确认单位", "换算并显示 UTC"],
    inputs=[text_input("Unix 时间戳", "1700000000")],
    options=[field("unit", "segmented", "原始单位", default="秒", choices=["秒", "毫秒"])],
    examples=[{"text": "1700000000000", "unit": "毫秒"}],
)
def timestamp(text, unit="秒"):
    try:
        value = int(text.strip())
        seconds = value / 1000 if unit == "毫秒" else value
        utc = datetime.fromtimestamp(seconds, timezone.utc)
    except (ValueError, OverflowError, OSError):
        raise ToolError("请输入 Python 可表示范围内的整数，并核对秒或毫秒。") from None
    return fields([["原始数值", value], ["单位", unit], ["UTC", utc.isoformat()]])
