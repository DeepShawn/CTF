"""无需联网的报文和令牌检查。"""

import base64
import hashlib
import hmac
import json
import re
from urllib.parse import parse_qsl, urlsplit

from ..registry import ToolError, field, text_input, tool
from ..util import fields, table


@tool(
    "web.http_inspect", "HTTP 报文阅读", "web", "4.0.1",
    summary="检查请求行、响应状态、重复头与正文长度",
    flowchart=["粘贴已保存的报文", "找出首行与空行", "读取头字段和正文", "核对声明与实际字节数"],
    principle="""HTTP/1.x 报文的首行说明请求方法与路径，或响应状态。头字段按行分隔，空行后是正文。重复头字段按原顺序保留。

    Content-Length 用字节计数。报表中的正文长度按粘贴文本的 UTF-8 字节计算。""",
    inputs=[text_input("HTTP 报文")],
    examples=[{"text": "HTTP/1.1 200 OK\nContent-Type: text/plain; charset=utf-8\nContent-Length: 5\n\nHello"}],
)
def http_inspect(text):
    head, separator, body = text.partition("\r\n\r\n") if "\r\n\r\n" in text else text.partition("\n\n")
    lines = head.splitlines()
    if not lines:
        raise ToolError("请提供 HTTP 请求或响应")
    first = lines[0].split(maxsplit=2)
    if len(first) != 3:
        raise ToolError("报文首行至少应包含协议或方法、目标或状态码及版本或说明")
    if first[0].startswith("HTTP/"):
        overview = [["版本", first[0]], ["状态码", first[1]], ["状态说明", first[2]]]
        params = []
    else:
        overview = [["方法", first[0]], ["请求目标", first[1]], ["版本", first[2]]]
        try:
            params = parse_qsl(urlsplit(first[1]).query, keep_blank_values=True)
        except ValueError:
            raise ToolError("请求目标格式有误") from None
    headers = []
    for line in lines[1:]:
        key, colon, value = line.partition(":")
        if not colon or not key.strip():
            raise ToolError("无法识别头字段 " + line[:80])
        headers.append([key.strip(), value.strip()])
    result = [fields(overview + [["正文 UTF-8 字节数", len(body.encode("utf-8")) if separator else 0]]),
              table(["头字段", "值"], headers)]
    if params:
        result.append(table(["查询参数", "值"], params))
    if body:
        result.append(body)
    return result


def jwt_part(part):
    if not re.fullmatch(r"[A-Za-z0-9_-]*", part):
        raise ToolError("JWT 字段应使用无填充的 Base64url")
    return base64.b64decode(part + "=" * (-len(part) % 4), altchars=b"-_", validate=True)


@tool(
    "web.jwt_inspect", "JWT 检查", "web", "4.2",
    summary="读取头与声明，支持用已有密钥核对 HS256 标签",
    flowchart=["按点号拆开三个字段", "解码头与声明", "查看算法和时间字段", "按需核对 HS256 标签"],
    principle="""JWT 的常见紧凑形式由头、声明与签名三个 Base64url 字段组成。声明用来描述签发方、对象、有效期等信息。读取声明后，还要根据应用配置验证算法、签名以及受众和时间条件。

    填入已有的 HS256 密钥时，工具对原始前两个字段计算 HMAC，并使用恒定时间比较核对标签。""",
    inputs=[text_input("JWT")],
    options=[field("key", "string", "已有 HS256 密钥（可选）", default="")],
    live=False,
)
def jwt_inspect(text, key=""):
    parts = text.strip().split(".")
    if len(parts) != 3:
        raise ToolError("请提供含三个字段的 JWT")
    try:
        header, claims = [json.loads(jwt_part(part)) for part in parts[:2]]
        signature = jwt_part(parts[2])
    except (ValueError, UnicodeError):
        raise ToolError("JWT 字段格式有误") from None
    if not isinstance(header, dict) or not isinstance(claims, dict):
        raise ToolError("JWT 的头和声明需要是 JSON 对象")
    values = [["算法字段", header.get("alg", "未提供")], ["标签字节数", len(signature)]]
    if key:
        if header.get("alg") != "HS256":
            raise ToolError("标签核对适用于 HS256")
        computed = hmac.new(key.encode("utf-8"), ".".join(parts[:2]).encode("ascii"), hashlib.sha256).digest()
        values.append(["HS256 标签", "匹配" if hmac.compare_digest(signature, computed) else "不匹配"])
    return [fields(values), {"type": "code", "lang": "JWT Header", "value": json.dumps(header, ensure_ascii=False, indent=2)},
            {"type": "code", "lang": "JWT Claims", "value": json.dumps(claims, ensure_ascii=False, indent=2)}]
