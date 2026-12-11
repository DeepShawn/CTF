"""Brainfuck 与 Ook!（教材 1.1.12）。"""

import re

from ..registry import TRACE_ITEMS, ToolError, field, text_input, tool

MAX_STEPS = 5_000_000


def run_bf(code, stdin=b"", max_steps=MAX_STEPS, *, step=None):
    """执行 Brainfuck 程序。纸带 30000 格、每格 0～255 循环。"""
    code = [c for c in code if c in "+-<>[].,"]
    jump, stack = {}, []
    for i, c in enumerate(code):
        if c == "[":
            stack.append(i)
        elif c == "]":
            if not stack:
                raise ToolError("第 %d 个指令处的 ] 没有对应的 [" % (i + 1))
            j = stack.pop()
            jump[i], jump[j] = j, i
    if stack:
        raise ToolError("有 %d 个 [ 没有对应的 ]" % len(stack))
    tape = bytearray(30000)
    ptr = pc = steps = 0
    inp = iter(stdin)
    out = bytearray()
    if step:
        step("初始化纸带", "纸带各格初始为零，括号索引成对登记", length=len(tape), pointer=ptr, tape=bytes(tape[:8]))
    while pc < len(code):
        c = code[pc]
        if c == "+":
            tape[ptr] = (tape[ptr] + 1) & 255
        elif c == "-":
            tape[ptr] = (tape[ptr] - 1) & 255
        elif c == ">":
            ptr += 1
            if ptr >= len(tape):
                raise ToolError("指针越过了纸带右端")
        elif c == "<":
            ptr -= 1
            if ptr < 0:
                raise ToolError("指针越过了纸带左端")
        elif c == ".":
            out.append(tape[ptr])
        elif c == ",":
            tape[ptr] = next(inp, 0)
        elif c == "[" and tape[ptr] == 0:
            pc = jump[pc]
        elif c == "]" and tape[ptr] != 0:
            pc = jump[pc]
        pc += 1
        steps += 1
        if step and steps <= TRACE_ITEMS:
            start = max(0, ptr - 3)
            step("执行指令 %d" % steps, BF_OPERATIONS[c], instruction=c, next_pc=pc, pointer=ptr,
                 first_cell=start, tape=bytes(tape[start:start + 8]), output=bytes(out))
        if steps > max_steps:
            raise ToolError("执行超过 %d 步仍未结束，可能是死循环" % max_steps)
    if step:
        step("输出纸带程序结果", "读取输出指令收集的字节", steps=steps, pointer=ptr, output=bytes(out))
    return bytes(out)


OOK = {"Ook. Ook?": ">", "Ook? Ook.": "<", "Ook. Ook.": "+", "Ook! Ook!": "-",
       "Ook! Ook.": ".", "Ook. Ook!": ",", "Ook! Ook?": "[", "Ook? Ook!": "]"}
SHORT_OOK = {k.replace("Ook", "").replace(" ", ""): v for k, v in OOK.items()}
_OOK_TOKEN = re.compile(r"Ook[.?!]")
BF_OPERATIONS = {">": "指针右移一格", "<": "指针左移一格", "+": "当前格加一并模 256",
                 "-": "当前格减一并模 256", ".": "输出当前格", ",": "从输入读取一个字节",
                 "[": "当前格为零时跳过括号块", "]": "当前格非零时回到循环起点"}


def ook_to_bf(text):
    tokens = _OOK_TOKEN.findall(text)
    marks = "".join(token[-1] for token in tokens) if tokens else re.sub(r"[^.?!]", "", text)
    if len(marks) % 2:
        raise ToolError("Ook! 的符号必须成对，末尾少了一个符号")
    out = []
    for i in range(0, len(marks), 2):
        pair = marks[i:i + 2]
        if pair not in SHORT_OOK:
            raise ToolError("第 %d 组“%s”不是有效的 Ook! 指令" % (i // 2 + 1, pair))
        out.append(SHORT_OOK[pair])
    return "".join(out)


def text_to_bf(data):
    """生成输出给定字节的 Brainfuck 程序（每个字符从上一个字符的值加减得到）。"""
    out, cur = [], 0
    for b in data:
        d = b - cur
        if abs(d) > 15:
            q, r = divmod(abs(d), 10)
            sign = "+" if d > 0 else "-"
            out.append(">" + "+" * q + "[<" + sign * 10 + ">-]<" + sign * r + ".")
        else:
            out.append(("+" if d > 0 else "-") * abs(d) + ".")
        cur = b
    return "".join(out)


@tool(
    "encoding.brainfuck", "Brainfuck / Ook! 解释器", "encoding", "1.1.12",
    trace_when={"action": ["执行"]},
    summary="执行 Brainfuck 或 Ook! 程序，或把文本转成 Brainfuck",
    principle="""
    Brainfuck 是只有 8 个指令的编程语言，操作一条每格存一个字节的纸带：

    | 指令 | 作用 |
    |---|---|
    | `>` `<` | 指针右移、左移一格 |
    | `+` `-` | 当前格加 1、减 1 |
    | `.` `,` | 输出、读入当前格（一个字节） |
    | `[` `]` | 当前格为 0 时跳过循环 / 不为 0 时回到循环开头 |

    **Ook!** 把这 8 个指令换成 `Ook.`、`Ook?`、`Ook!` 两两组合，可以一一翻译成 Brainfuck。

    **怎么认出来**：满屏的 `+-<>[].`，或满屏的 `Ook`。
    """,
    inputs=[text_input("程序", placeholder="++++++++[>++++++++++++<-]>++++++.")],
    options=[field("action", "segmented", "操作", default="执行", choices=["执行", "文本 → Brainfuck", "Ook! → Brainfuck"]),
             field("stdin", "string", "程序输入", default="", visible_when={"action": "执行"})],
    examples=[{"text": "++++++++++[>++++++++++<-]>++.++++++.-----------.++++++.", "action": "执行"}],
    keywords=["brainfuck", "bf", "ook"],
)
def brainfuck_tool(text, action="执行", stdin="", *, _step=None):
    if action == "文本 → Brainfuck":
        return text_to_bf(text.encode("utf-8"))
    if action == "Ook! → Brainfuck":
        return ook_to_bf(text)
    code = ook_to_bf(text) if _OOK_TOKEN.search(text) else text
    from ..util import show
    return show(run_bf(code, stdin.encode("utf-8"), step=_step))
