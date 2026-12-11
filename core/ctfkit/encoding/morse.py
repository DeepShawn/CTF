"""摩斯密码（教材 1.1.10）。"""

import re

from ..registry import ToolError, field, mode, text_input, tool

MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.", "H": "....",
    "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.", "O": "---", "P": ".--.",
    "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..", "É": "..-..",  # ITU-R M.1677-1 的重音 E
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-", "5": ".....",
    "6": "-....", "7": "--...", "8": "---..", "9": "----.",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "'": ".----.", "!": "-.-.--", "/": "-..-.",
    "(": "-.--.", ")": "-.--.-", "&": ".-...", ":": "---...", ";": "-.-.-.", "=": "-...-",
    "+": ".-.-.", "-": "-....-", "_": "..--.-", "\"": ".-..-.", "$": "...-..-", "@": ".--.-.",
    "{": "-.--.", "}": "-.--.-", "×": "-..-",  # 花括号借用圆括号，乘号与 X 同码
}
REVERSE = {}
for _k, _v in MORSE.items():
    REVERSE.setdefault(_v, _k)


@tool(
    "encoding.morse", "摩斯密码", "encoding", "1.1.10",
    summary="点、划与分隔符；可自定义符号（如 0/1、A/B）",
    principle="""
    摩斯密码用短信号（点 `.`）和长信号（划 `-`）的组合表示字母和数字，字母之间用空格隔开，
    单词之间常用 `/` 隔开。例如 `SOS` 是 `... --- ...`。

    **常见变形**：点和划换成其他符号（`0`/`1`、`A`/`B`、`嘀`/`嗒`），或藏在音频、灯光闪烁中。
    摩斯密码不区分大小写，解出来全是大写，提交 flag 时注意题目要求。
    摩斯密码没有花括号，题目中常用圆括号代替，或者只编码花括号里面的内容。
    """,
    inputs=[text_input(placeholder="..-. .-.. .- --. / -- --- .-. ... .")],
    options=[mode(default="解码"),
             field("dot", "string", "点", default="."),
             field("dash", "string", "划", default="-"),
             field("sep", "string", "字母分隔符", default=" ", help="连用两次自定义分隔符可分词")],
    examples=[{"text": "..-. .-.. .- --. / -- --- .-. ... .", "mode": "解码"}],
    keywords=["morse", "摩斯", "摩尔斯"],
)
def morse_tool(text, mode="解码", dot=".", dash="-", sep=" "):
    if not dot or not dash or dot.startswith(dash) or dash.startswith(dot):
        raise ToolError("点和划必须是不同的符号，且不能互为前缀")
    if any(c.isspace() or c in "/|" for c in dot + dash):
        raise ToolError("点和划不能包含空白、/ 或 |")
    sep = sep or " "
    if not set(sep) - set(dot + dash):
        raise ToolError("字母分隔符至少需要一个点、划未使用的字符")
    if mode == "编码":
        replace = str.maketrans({".": dot, "-": dash})
        words = []
        for w in text.split():
            codes = []
            for c in w:
                code = MORSE.get(c.upper() if "a" <= c <= "z" or c == "é" else c)
                if code is None:
                    raise ToolError("“%s”没有对应的摩斯码" % c)
                codes.append(code.translate(replace))
            words.append(sep.join(codes))
        return (" / " if sep == " " else sep * 2).join(words)
    separators = [r"\s{3,}" if sep == " " else r"(?:%s){2,}" % re.escape(sep)]
    separators.extend(r"\s*%s\s*" % re.escape(c) for c in "/|" if c not in sep)
    if "\n" not in sep and "\r" not in sep:
        separators.append(r"[\r\n]+")
    words = re.split("|".join(separators), text.strip())
    symbols = re.compile(r"(?:%s|%s)" % (re.escape(dot), re.escape(dash)))
    group = re.compile(symbols.pattern + "+")
    out = []
    for w in words:
        letters = []
        for part in (w.split() if sep == " " else w.split(sep)):
            p = part.strip()
            if not p:
                continue
            if not group.fullmatch(p):
                raise ToolError("“%s”中有点、划以外的符号，检查点和划的设置" % p)
            code = symbols.sub(lambda m: "." if m[0] == dot else "-", p)
            letters.append(REVERSE.get(code, "[%s]" % p))
        if letters:
            out.append("".join(letters))
    return " ".join(out)
