"""工具注册表。

每个工具是一个普通的 Python 函数，用 ``@tool(...)`` 登记它的描述信息
（标题、教材章节、输入、选项、原理）。三端界面和命令行都从这里读取
描述信息（:func:`manifest`）并调用工具（:func:`run`），因此新增工具时
只需写一个函数，不需要分别写界面。

字段类型与 TesseraUI 组件的对应关系：

========== ==============================
类型        TesseraUI 组件
========== ==============================
text       TextArea（多行文本）
string     TextField（单行文本）
file       FileUpload（文件，工具收到 bytes）
number     NumberInput
select     Select
segmented  SegmentedControl
switch     Switch
========== ==============================
"""

import inspect
import json
from collections.abc import Mapping

CATEGORIES = {
    "encoding": {"title": "编码", "chapter": "1.1"},
    "forensics": {"title": "杂项与取证", "chapter": "1.2～1.5"},
    "stego": {"title": "隐写", "chapter": "2"},
    "classical": {"title": "古典密码", "chapter": "3.1"},
    "modern": {"title": "现代密码", "chapter": "3.2～3.3"},
    "hash": {"title": "哈希", "chapter": "3.4"},
    "web": {"title": "Web", "chapter": "4"},
    "reverse": {"title": "逆向", "chapter": "5"},
    "pwn": {"title": "PWN", "chapter": "6～7"},
    "ics": {"title": "工控", "chapter": "8"},
    "misc": {"title": "通用", "chapter": ""},
}

FIELD_TYPES = ("text", "string", "number", "select", "segmented", "switch", "file")
TRACE_ITEMS = 12  # 课堂示例展示前几次重复运算，并保留最终结果

_TOOLS = {}


class ToolError(ValueError):
    """工具输入有误时抛出，消息直接显示给用户，应写清楚如何修正。"""


def field(id, type="text", label="", default=None, choices=None, help="", placeholder="",
          min=None, max=None, visible_when=None):
    f = {"id": id, "type": type, "label": label}
    if default is not None:
        f["default"] = default
    if choices is not None:
        f["choices"] = list(choices)
    if help:
        f["help"] = help
    if placeholder:
        f["placeholder"] = placeholder
    if min is not None:
        f["min"] = min
    if max is not None:
        f["max"] = max
    if visible_when:
        f["visibleWhen"] = visible_when
    return f


def text_input(label="输入", placeholder="", id="text"):
    return field(id, "text", label, default="", placeholder=placeholder)


def mode(choices=("编码", "解码"), default=None, id="mode", label="模式"):
    return field(id, "segmented", label, default=default or choices[0], choices=choices)


def tool(id, title, category, chapter="", summary="", principle="", inputs=None, options=None,
         examples=None, keywords=(), live=True, flowchart=(), trace_when=None):
    """登记一个工具。

    - ``summary``：一句话说明，显示在工具列表中；
    - ``principle``：原理讲解（Markdown），显示在工具页的“讲解”中；
    - ``flowchart`` 存放按处理顺序排列的纯文本节点。
    - ``trace_when`` 用字段的可选值限定逐步运行的模式。空字典表示所有模式。
    - ``examples``：示例参数，界面上的“填入示例”按钮使用，也用于自动测试；
    - ``live``：是否在输入变化时自动计算（耗时的爆破类工具设为 False）。
    """
    if category not in CATEGORIES:
        raise ValueError("未知分类: %s" % category)
    for f in list(inputs or []) + list(options or []):
        if f["type"] not in FIELD_TYPES:
            raise ValueError("未知字段类型: %s" % f["type"])

    def deco(fn):
        if id in _TOOLS:
            raise ValueError("工具 id 重复: %s" % id)
        _TOOLS[id] = {
            "id": id,
            "title": title,
            "category": category,
            "chapter": chapter,
            "summary": summary,
            "principle": inspect.cleandoc(principle) if principle else "",
            "flowchart": list(flowchart),
            "traceWhen": trace_when,
            "inputs": list(inputs or [text_input()]),
            "options": list(options or []),
            "examples": list(examples or []),
            "keywords": list(keywords),
            "live": live,
            "fn": fn,
        }
        return fn

    return deco


def _ensure_loaded():
    # 导入各工具模块，使其中的 @tool 生效
    from . import tools  # noqa: F401


def all_tools():
    _ensure_loaded()
    return [t for t in _TOOLS.values()]


def get(id):
    _ensure_loaded()
    try:
        return _TOOLS[id]
    except KeyError:
        raise ToolError("没有这个工具：%s（用 ctfkit list 查看全部工具）" % id)


def defaults(t):
    params = {}
    for f in t["inputs"] + t["options"]:
        if "default" in f:
            params[f["id"]] = f["default"]
    return params


def normalize(result):
    """把工具的返回值统一成界面可以直接显示的结构。

    - 字符串 → ``{"type": "text", "value": ...}``
    - ``{"type": "table", "columns": [...], "rows": [[...]]}`` 原样返回
    - ``{"type": "fields", "items": [[标签, 值], ...]}`` 原样返回（DescriptionList）
    - 列表 → 依次规范化后放进 ``{"type": "group", "items": [...]}``
    """
    if result is None:
        return {"type": "text", "value": ""}
    if isinstance(result, (bytes, bytearray)):
        from .util import show_both
        return normalize(show_both(bytes(result)))
    if isinstance(result, str):
        return {"type": "text", "value": result}
    if isinstance(result, dict) and "type" in result:
        return result
    if isinstance(result, (list, tuple)):
        return {"type": "group", "items": [normalize(r) for r in result]}
    return {"type": "text", "value": str(result)}


def decode_param(v):
    """跨语言传参时字节写成 {"$b64": "..."}，在这里还原成 bytes。"""
    if isinstance(v, dict) and "$b64" in v:
        from .util import b64decode
        return b64decode(v["$b64"])
    return v


def _number_param(f, value, label):
    if isinstance(value, str):
        try:
            value = int(value)
        except ValueError:
            raise ToolError("%s必须是整数" % label) from None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ToolError("%s必须是整数" % label)
    if "min" in f and value < f["min"]:
        raise ToolError("%s不能小于 %d" % (label, f["min"]))
    if "max" in f and value > f["max"]:
        raise ToolError("%s不能大于 %d" % (label, f["max"]))
    return value


def _validate_param(f, value):
    kind = f["type"]
    label = f["label"] or f["id"]
    if kind == "number":
        return _number_param(f, value, label)
    if kind in ("select", "segmented") and value not in f["choices"]:
        raise ToolError("%s必须是以下选项之一：%s" % (label, " / ".join(map(str, f["choices"]))))
    if kind == "switch":
        if isinstance(value, str):
            word = value.strip().lower()
            if word in ("1", "true", "yes", "on", "是"):
                return True
            if word in ("", "0", "false", "no", "off", "否"):
                return False
        if isinstance(value, (bool, int)) and value in (0, 1):
            return bool(value)
        raise ToolError("%s必须是开关值（true 或 false）" % label)
    if kind == "file":
        if value in (None, ""):
            return b""
        if not isinstance(value, (bytes, bytearray)):
            raise ToolError("%s需要文件数据" % label)
    return value


def run(id, params=None):
    """调用工具，返回 ``{"ok": True, "output": ...}`` 或 ``{"ok": False, "error": ...}``。"""
    return _run(id, params)


def _run(id, params, step=None):
    try:
        t = get(id)
        p = defaults(t)
        if params is not None and not isinstance(params, Mapping):
            raise ToolError("参数必须是对象")
        p.update(params or {})
        checked = {}
        for f in t["inputs"] + t["options"]:
            key = f["id"]
            if key in p or f["type"] == "file":
                checked[key] = _validate_param(f, decode_param(p.get(key)))
        if step is not None:
            allowed = t["traceWhen"]
            if allowed is None:
                raise ToolError("此工具暂无逐步运行")
            for f in t["inputs"] + t["options"]:
                key = f["id"]
                if key in allowed and checked.get(key) not in allowed[key]:
                    raise ToolError("逐步运行时，请将%s设为%s" % (f["label"], " / ".join(allowed[key])))
            checked["_step"] = step
        return {"ok": True, "output": normalize(t["fn"](**checked))}
    except ToolError as e:
        return {"ok": False, "error": str(e)}
    except Exception as e:  # 工具内部错误也给出可读的提示，而不是让界面崩溃
        return {"ok": False, "error": "%s: %s" % (type(e).__name__, e)}


def _trace_value(value):
    if isinstance(value, (bytes, bytearray)):
        preview = value[:64].hex(" ") or "（空字节串）"
        return preview + (" …（共 %d 字节）" % len(value) if len(value) > 64 else "")
    if isinstance(value, str):
        preview = repr(value[:160])
        return preview if len(value) <= 160 and len(preview) <= 200 else preview[:200] + " …（共 %d 字符）" % len(value)
    if isinstance(value, int) and value.bit_length() > 512:
        value = hex(value)
    text = str(value)
    return text if len(text) <= 200 else text[:200] + " …"


def trace(id, params=None):
    """运行同一工具，附带逐步运行视图所需的变量快照。"""
    steps = []

    def step(title, algorithm, **variables):
        steps.append({"title": title, "algorithm": algorithm,
                      "variables": [[name, _trace_value(value)] for name, value in variables.items()]})

    result = _run(id, params, step)
    if result["ok"]:
        result["steps"] = steps
    return result


def _call_json(call, id, params_json):
    try:
        params = json.loads(params_json) if params_json else {}
        if not isinstance(params, dict):
            raise ValueError
    except (TypeError, ValueError):
        result = {"ok": False, "error": "参数必须是有效的 JSON 对象"}
    else:
        result = call(id, params)
    return json.dumps(result, ensure_ascii=False)


def run_json(id, params_json):
    return _call_json(run, id, params_json)


def trace_json(id, params_json):
    return _call_json(trace, id, params_json)


def source(id):
    """返回工具所在模块的源代码，界面上的“Python 代码”标签页显示它。"""
    t = get(id)
    return inspect.getsource(inspect.getmodule(t["fn"]))


def manifest():
    """全部工具的描述信息（不含函数本身），三端界面据此生成工具页。"""
    from . import __version__
    tools = []
    for t in all_tools():
        d = {k: v for k, v in t.items() if k != "fn"}
        d["module"] = t["fn"].__module__
        tools.append(d)
    return {"version": __version__, "categories": CATEGORIES, "tools": tools}
