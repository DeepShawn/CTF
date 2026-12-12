"""仅处理本地文本的 HTTP、类型和应用防护工具。"""

import json
import re
from collections import Counter, defaultdict
from urllib.parse import parse_qsl, urlsplit

from ..registry import ToolError, field, text_input, tool
from ..util import fields, table


@tool("web.events", "脱敏事件分组统计", "web", "4.1",
      summary="按来源代号汇总防火墙丢弃、缺页、数据库报错或拦截事件。",
      principle="每行只有来源代号、事件类型和资源代号，用空格分隔。按来源统计总次数和不同资源数。高重复度可以提示排查方向，需要结合时间、正常重试和维护记录判断。",
      flowchart=["读取三列事件", "筛选类型", "按来源归组", "比较次数和资源数量"],
      inputs=[text_input("每行填 来源代号 类型 资源代号，如 S1 DROP P1")],
      options=[field("event", "select", "事件类型", "DROP", choices=["DROP", "404", "DBERR", "BLOCK"]),
               field("threshold", "number", "复核次数下限", 3, min=1, max=5000)],
      examples=[{"text": "S1 DROP P1\nS1 DROP P2\nS2 DROP P1\nS1 DROP P3"}])
def events(text, event, threshold):
    rows = text.strip().splitlines()
    if not 1 <= len(rows) <= 5000:
        raise ToolError("请提供 1～5000 行记录")
    buckets = defaultdict(list)
    for i, line in enumerate(rows, 1):
        parts = line.split()
        if len(parts) != 3 or not all(re.fullmatch(r"[\w-]{1,32}", token) for token in parts):
            raise ToolError(f"第 {i} 行应是三列短代号，列间用空格")
        source, kind, resource = parts
        if event == kind:
            buckets[source].append(resource)
    return [fields([["原始行数", len(rows)], ["匹配行数", sum(map(len, buckets.values()))]]),
            table(["来源", "次数", "不同资源", "达复核线"],
                  [[k, len(v), len(set(v)), "是" if len(v) >= threshold else "否"] for k, v in buckets.items()])]


@tool("web.parameters", "请求参数与编码复核", "web", "4.2.1",
      summary="核对查询参数重名、UTF-8 字节长度与允许的字段名称。",
      principle="参数名也要做 URL 解码。重复名可能使前后端取到不同的值。对只应出现一次的字段拒绝重复，按统一编码处理，再用数据库驱动绑定值。输出不回显参数值。",
      flowchart=["分隔键值对", "严格 UTF-8 解码", "按键计数", "核对允许列表"],
      inputs=[text_input("不含路径的查询串")],
      options=[field("names", "string", "允许的键名，空格分隔", "page sort")],
      examples=[{"text": "page=1&page=2&sort=asc"}])
def parameters(text, names):
    if not text.strip() or len(text) > 20000 or re.search(r"%(?![0-9a-fA-F]{2})", text):
        raise ToolError("请提供有效的查询串，百分号后需要两个十六进制字符")
    try:
        pairs = parse_qsl(text.strip().lstrip("?"), keep_blank_values=True, strict_parsing=True,
                          errors="strict", max_num_fields=256)
    except ValueError:
        raise ToolError("请按 UTF-8 编码并用 & 分隔，最多 256 对键值") from None
    if not pairs:
        raise ToolError("请填写至少一对键值")
    counts = Counter(k for k, _ in pairs)
    allowed = set(names.split())
    return table(["键名", "出现次数", "值的字符数", "UTF-8 字节数", "单值字段检查"],
                 [[k, counts[k], len(v), len(v.encode()), "未允许" if k not in allowed else
                   "拒绝重复" if counts[k] > 1 else "通过"] for k, v in pairs])


@tool("web.types", "PHP 8 标量比较演算", "web", "4.3",
      summary="比较两个整数、布尔值或短字符串的类型、宽松相等和严格相等。",
      principle="""每行用 JSON 写一个值。加双引号表示字符串。严格比较要求类型和值同时相同。
      只演示常见小整数、普通十进制整数字符串、非数字字符串及布尔值。有布尔值时，两边先按 PHP 的真值转换。空串和字符串 "0" 为假。""",
      flowchart=["解析两行", "记录类型", "决定转换规则", "对照两种相等"],
      inputs=[text_input("两个值，每行一个")], examples=[{"text": '7\n"7"'}], trace_when={})
def compare(text, *, _step=None):
    def scalar(line):
        try:
            v = json.loads(line)
        except ValueError:
            raise ToolError('字符串用双引号包住，如 "7"') from None
        if type(v) is bool:
            return "bool", v, v
        if type(v) is int and abs(v) <= 10**9:
            return "int", v, v
        if type(v) is str and len(v) <= 64:
            if re.fullmatch(r"\s*[+-]?[0-9]{1,9}\s*", v):
                return "string", v, int(v)
            if re.fullmatch(r"\s*[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\s*", v):
                raise ToolError("教学模式的数字字符串只支持 1～9 位整数")
            return "string", v, v
        raise ToolError("仅接受小整数、布尔值和最多 64 字的字符串")
    lines = text.splitlines()
    if len(lines) != 2 or len(text) > 512:
        raise ToolError("每行一个值，共两行")
    t1, v1, a = scalar(lines[0])
    t2, v2, b = scalar(lines[1])
    strict = t1 == t2 and v1 == v2
    if _step:
        _step("记录原类型", "严格相等要求类型和值相同", left=t1, right=t2, strict=strict)
    if "bool" in (t1, t2):
        a, b = (v not in (False, "", "0") for v in (v1, v2))
        rule = "双方转为布尔值"
    elif type(a) is int and type(b) is int:
        rule = "比较整数值"
    else:
        a, b, rule = str(v1), str(v2), "比较字符串"
    if _step:
        _step("宽松比较", rule, left=a, right=b, equal=a == b)
    return fields([["左 / 右类型", f"{t1} / {t2}"], ["转换规则", rule],
                   ["宽松相等 ==", str(a == b).lower()], ["严格相等 ===", str(strict).lower()]])


@tool("web.upload", "上传元数据交叉核对", "web", "4.4",
      summary="对照允许的图片后缀、声明的 MIME、文件头与大小限制。",
      principle="浏览器给出的文件名与类型可能不准确。先限定允许的格式，再比对文件头和大小。即使全部一致，也需要服务端完整解析、重新编码并隔离存储。这里只做元数据检查。",
      flowchart=["取最终后缀", "查允许类型", "核对签名和声明", "检查字节数"],
      inputs=[field("file", "file", "本地样本")],
      options=[field("name", "string", "拟上传的文件名", "icon.png"),
               field("mime", "string", "声明的 Content-Type", "image/png"),
               field("limit", "number", "大小上限（字节）", 102400, min=1, max=1000000000)],
      examples=[{"file": {"$b64": "SGVsbG8=", "name": "note.txt"}}], live=False)
def upload(file, name, mime, limit):
    if not file:
        raise ToolError("请先选择文件")
    ext = name.rpartition(".")[2].lower() if "." in name else ""
    expected = {"png": "image/png", "gif": "image/gif", "jpeg": "image/jpeg", "jpg": "image/jpeg"}.get(ext)
    detected = next((kind for head, kind in [(b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"),
                                             (b"GIF89a", "image/gif"), (b"GIF87a", "image/gif")]
                     if file.startswith(head)), "无法识别")
    accepted = expected == mime.strip().lower() == detected and len(file) <= limit and bool(re.fullmatch(r"[\w-]+\.\w+", name))
    return fields([["后缀应对应", expected or "未允许"], ["声明类型", mime], ["文件头推测", detected],
                   ["名称策略", "单个扩展名" if re.fullmatch(r"[\w-]+\.\w+", name) else "需规范化名称"],
                   ["实际字节数", len(file)], ["大小限制", "超限" if len(file) > limit else "符合"],
                   ["判断", "初核一致，继续完整解析" if accepted else "拒绝并复核"]])


@tool("web.binding", "查询模板与绑定参数检查", "web", "4.5",
      summary="用固定的参数化查询模板，核对输入类型、占位符数量和可选排序列。",
      principle="问号表示一个值。字符串留在参数列表中，驱动负责处理数据。列名与排序方向通常不能用值占位符，应从固定映射中选取。这里不打开数据库或执行查询。",
      flowchart=["选择查询模板", "解析 JSON 数组", "逐项核对类型", "单独检查列标识"],
      inputs=[text_input("参数数组（JSON）")],
      options=[field("kind", "select", "字段类型", "整数", choices=["整数", "文本", "整数和文本"]),
               field("order", "string", "排序字段代号，可选 name 或 id", "id")],
      examples=[{"text": "[7]"}], trace_when={})
def binding(text, kind, order, *, _step=None):
    if len(text) > 4096:
        raise ToolError("请用短数组演示")
    try:
        params = json.loads(text)
    except ValueError:
        raise ToolError('请填写 JSON 数组，例如 [7, "blue"]') from None
    if not isinstance(params, list):
        raise ToolError("请用方括号包住参数")
    columns = {"整数": ["id"], "文本": ["name"], "整数和文本": ["id", "name"]}[kind]
    template = "SELECT id, name FROM colors WHERE " + " AND ".join(c + " = ?" for c in columns)
    if _step:
        _step("拆分模板和数据", "每个问号需要一个绑定值", columns=columns, provided=len(params))
    ok = len(params) == len(columns)
    rows = []
    for i, c in enumerate(columns):
        valid = i < len(params) and type(params[i]) is (int if c == "id" else str)
        ok &= valid
        rows.append([i + 1, c, "整数" if c == "id" else "文本", "符合" if valid else "缺少或类型不符"])
    sort_ok = order in ("name", "id")
    if _step:
        _step("核对允许列表", "字段名仅允许 id 或 name", binding_ok=ok, order_ok=sort_ok)
    return [template + (" ORDER BY " + order if sort_ok else ""), table(["位置", "列", "需要", "检查"], rows),
            fields([["参数个数", f"{len(params)} / {len(columns)}"], ["排序字段", "已允许" if sort_ok else "不在允许列表"],
                    ["综合", "可交给驱动绑定" if ok and sort_ok else "拒绝"]])]


_RULES = {
    "上传目录": {"独立存储": True, "允许执行": False, "允许覆盖配置": False, "服务端校验": True},
    "数据库最小权限": {"只读查询": True, "可写文件": False, "可管理用户": False},
    "错误处理": {"外部显示堆栈": False, "返回事件编号": True, "内部日志脱敏": True},
    "进程调用": {"固定程序": True, "参数分离": True, "低权限运行": True, "启用命令解释器": False},
    "会话请求": {"校验来源": True, "校验令牌": True, "仅安全方法读取": True},
    "数据库工具": {"使用测试数据": True, "仅离线报告": True, "隐藏标识": True, "保留敏感参数": False},
}


@tool("web.policy", "应用配置逐项复核", "web", "4",
      summary="把已知配置与限定场景下的目标值逐项比较，列出遗漏与不一致。",
      principle="选择场景，按每行「项目=是」或「项目=否」记录现状。缺项会显示待确认。表格只检查自述的配置，实际运行状态还需管理员复核。",
      flowchart=["选择策略", "读取配置行", "检查缺失项", "列出建议值"],
      inputs=[text_input("配置记录，每行填 项目=是 或 项目=否")],
      options=[field("policy", "select", "场景", "上传目录", choices=list(_RULES))],
      examples=[{"text": "独立存储=是\n允许执行=否\n允许覆盖配置=是\n服务端校验=否"}])
def policy(text, policy):
    rules = _RULES[policy]
    given = {}
    for line in text.strip().splitlines():
        key, _, val = line.strip().partition("=")
        if not key or key in given or val not in ("是", "否"):
            raise ToolError("每行一个不重复的配置项，以 =是 或 =否 结尾")
        given[key] = val
    target = {k: "是" if v else "否" for k, v in rules.items()}
    rows = [[k, given.get(k, "未填写"), v, "待确认" if k not in given else "符合" if given[k] == v else "需调整"]
            for k, v in target.items()]
    rows.extend([k, given[k], "—", "本场景未定义"] for k in given if k not in target)
    return table(["配置项", "记录值", "目标值", "检查"], rows)


@tool("web.dispatch", "资源与操作允许列表", "web", "4.6",
      summary="检查本地资源代号、动作名或标记的编码形式，明确拒绝原因。",
      principle="外部只传短代号，程序按固定映射选取资源或动作。拒绝路径、流包装器、控制字符及未知代号。不会打开文件、加载模块或调用系统命令。",
      flowchart=["读取代号", "检查控制字符和路径标记", "对照固定字典", "输出判定"],
      inputs=[text_input("代号列表，每行一个")],
      options=[field("kind", "segmented", "代号用途", "资源", choices=["资源", "操作"])],
      examples=[{"text": "welcome\nabout\nother"}])
def dispatch(text, kind):
    known = {"welcome": "欢迎页", "about": "关于页"} if kind == "资源" else {"help": "显示帮助", "status": "读取状态"}
    tokens = text.splitlines()
    if not 1 <= len(tokens) <= 200 or len(text) > 4096:
        raise ToolError("请提供 1～200 行，最多 4096 字符")
    rows = []
    for i, token in enumerate(tokens, 1):
        if any(ord(c) < 32 for c in token) or "%" in token:
            reason = "控制或编码标记"
        elif ":" in token:
            reason = "不接受协议、流或归档路径"
        elif not re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,31}", token):
            reason = "只接受短代号"
        else:
            reason = known.get(token, "未知代号")
        rows.append([i, "允许" if token in known else "拒绝", reason])
    return table(["行号", "判定", "用途或原因"], rows)


@tool("web.origin", "HTTP 来源三元组对照", "web", "4.8.0",
      summary="核对两个 HTTP 来源的协议、主机和规范化端口。",
      principle="浏览器同源要求协议、主机、端口都相同，省略端口时 HTTP 默认为 80，HTTPS 默认为 443。这里只读 ASCII 域名的标准来源字符串。同源结果不能代替令牌和会话校验。",
      flowchart=["读取来源", "补齐默认端口", "逐项比较", "确认是否同源"],
      inputs=[text_input("第一行填预期来源，第二行填 Origin 值")],
      examples=[{"text": "https://portal.test\nhttps://other.test"}])
def origin(text):
    def parts(line):
        try:
            if not re.fullmatch(r"https?://[A-Za-z0-9.-]+(?::[0-9]{1,5})?/?", line, re.I):
                raise ValueError
            url = urlsplit(line)
            port = url.port if url.port is not None else (443 if url.scheme == "https" else 80)
            return url.scheme, url.hostname, port
        except ValueError:
            raise ToolError("请用标准来源，例如 https://portal.test 或 https://portal.test:8443") from None
    if len(text.strip().splitlines()) != 2:
        raise ToolError("请填写两行来源")
    a, b = map(parts, text.strip().splitlines())
    return ["同源" if a == b else "不同源", table(["字段", "预期", "实际", "比较"],
        [[k, x, y, "一致" if x == y else "不同"] for k, x, y in zip(("协议", "主机", "端口"), a, b)])]
