"""CryptoHack course index. Only English headings and order come from the public outlines.
Examples, walkthroughs and teaching data are local to CTFKit.
"""

from .replay import record

from . import elliptic, intro, modular, public_key, symmetric

TRACKS = (
    ("intro", "密码学入门", "Introduction to CryptoHack", "入门", "在字符、字节和整数之间转换，再用异或还原一段短消息。", intro.rows),
    ("modular", "模运算", "Modular Arithmetic", "入门", "从带余除法出发，算逆元、找平方根，把多个余数拼回一个数。", modular.rows),
    ("symmetric", "对称密码", "Symmetric Cryptography", "进阶", "看一个字节如何穿过 AES 的一轮，再检查分组、计数器和认证。", symmetric.rows),
    ("public-key", "公钥密码", "Public-Key Cryptography", "进阶", "用小整数走完 RSA 和 DH，分清公开值、私有值和共享秘密。", public_key.rows),
    ("elliptic", "椭圆曲线", "Elliptic Curves", "挑战", "从验证坐标开始，动手算点加与倍点，最后检查曲线和签名参数。", elliptic.rows),
)


def build_courses(scripts, available):
    courses = []
    for slug, title, english, level, about, rows in TRACKS:
        ids = []
        for n, row in enumerate(rows, 1):
            name, label, flow, why, read, change, source, topic, tool, *helpers = row
            key = f"ch-{slug}-{n:02d}"
            ids.append(key)
            if tool and tool not in available:
                raise ValueError(f"{key} 关联的工具不存在 {tool}")
            code = "\n\n".join(s.strip() for s in [*helpers, source]) + "\n"
            expected, frames = record(key, "\n\n".join(helpers), source.strip())
            if not expected or not frames:
                raise ValueError(f"{key} 缺少示例输出或演算步骤")
            scripts.append(dict(id=key, group="CryptoHack · " + title, title=f"{n:02d} · {label}",
                                summary=why, expected=expected, frames=frames, code=code,
                                course=slug, original=name, topic=topic, tool=tool, flow=flow.split("|"),
                                reading=read, change=change, example=source.strip() if helpers else None))
        courses.append(dict(id=slug, title=title, english=english, level=level, summary=about, ids=ids))
    return courses


def guide(scripts):
    lines = ["# CryptoHack 课程速查", "", "按公开课程顺序列出英文短标题，讲解和演示数据由 CTFKit 独立编写。",
             "在解压后的文件夹里运行 `python3 snippets/ch-intro-01.py`。各脚本可独立运行，无需安装扩展库。", ""]
    group = None
    for item in scripts:
        if "course" not in item:
            continue
        if group != item["group"]:
            group = item["group"]
            lines.extend([f"## {group}", ""])
        key = item["id"]
        lines.extend([f"### {item['title']} · {item['original']}", "", item["summary"], "",
                      " → ".join(item["flow"]), "", f"[Python 代码](snippets/{key}.py) · [示例输出](outputs/{key}.txt)",
                      "", item["reading"], "", "**动手试试**　" + item["change"], ""])
    return "\n".join(lines)
