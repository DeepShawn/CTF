"""只读解释 JSFuck 的数据表达式。"""

import math
import re

from ..registry import ToolError, field, text_input, tool

UNDEFINED = object()


def display(value):
    if value is UNDEFINED:
        return "undefined"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, list):
        return ",".join(display(item) if item is not UNDEFINED else "" for item in value)
    if isinstance(value, float) and math.isnan(value):
        return "NaN"
    return str(value)


def number(value):
    if isinstance(value, (bool, int, float)):
        return int(value) if isinstance(value, bool) else value
    text = display(value).strip()
    if not text:
        return 0
    try:
        return int(text, 10)
    except ValueError:
        return float("nan")


class Expression:
    def __init__(self, source):
        self.source = source
        self.pos = 0

    def take(self, char):
        if self.source[self.pos:self.pos + 1] != char:
            return False
        self.pos += 1
        return True

    def require(self, char):
        if not self.take(char):
            raise ToolError("第 %d 个字符处缺少 %s" % (self.pos + 1, char))

    def add(self, depth=0):
        value = self.unary(depth)
        while self.take("+"):
            right = self.unary(depth)
            if isinstance(value, (str, list)) or isinstance(right, (str, list)):
                value = display(value) + display(right)
            else:
                value = number(value) + number(right)
        return value

    def unary(self, depth):
        if depth > 70:
            raise ToolError("表达式嵌套过深")
        if self.take("+"):
            return number(self.unary(depth + 1))
        if self.take("!"):
            value = self.unary(depth + 1)
            if isinstance(value, list):
                return False
            return value is UNDEFINED or (isinstance(value, float) and math.isnan(value)) or not value
        if self.take("("):
            value = self.add(depth + 1)
            self.require(")")
        elif self.take("["):
            value = []
            if not self.take("]"):
                value = [self.add(depth + 1)]
                self.require("]")
        else:
            raise ToolError("第 %d 个字符处应为 []、括号、! 或 +" % (self.pos + 1))
        while self.take("["):
            key = display(self.add(depth + 1))
            self.require("]")
            if isinstance(value, (str, list)) and key == "length":
                value = len(value)
            elif isinstance(value, (str, list)) and re.fullmatch(r"0|[1-9][0-9]{0,8}", key):
                index = int(key)
                value = value[index] if index < len(value) else UNDEFINED
            else:
                value = UNDEFINED
        return value


@tool(
    "encoding.jsfuck", "JSFuck 数据表达式", "encoding", "1.1.11",
    summary="解释数组、布尔值、数字、字符串拼接与索引",
    flowchart=["检查六种字符", "解析括号和运算符", "按 JavaScript 的转换规则取值", "显示表达式结果"],
    principle="""JSFuck 用 `[]()!+` 表示 JavaScript 表达式。空数组在布尔转换中为真，`![]` 得到假，和空数组拼接会得到字符串 `false`。加号放在空数组前得到数字 0，因此 `(![]+[])[+[]]` 取出首字母 `f`。

    输入可以由数组、分组、加法、取反与索引组成。把结果当作文本阅读即可。""",
    inputs=[text_input("数据表达式", "(![]+[])[+[]]")],
    options=[],
    examples=[{"text": "(![]+[])[+[]]"}, {"text": "[][[]]+[]"}],
    live=False,
)
def jsfuck_tool(text):
    source = "".join(text.split())
    if not source or len(source) > 50000 or re.search(r"[^\[\]()!+]", source):
        raise ToolError("请输入由 []()!+ 组成的数据表达式，最多 50,000 个字符")
    expression = Expression(source)
    result = expression.add()
    if expression.pos != len(source):
        raise ToolError("当前位置需要数据运算，参数调用和其他语句无法解析")
    return display(result)
