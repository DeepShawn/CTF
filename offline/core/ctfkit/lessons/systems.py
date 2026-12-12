"""对比静态快照、抽象调用日志与显示模板。"""

import re

from ..registry import TRACE_ITEMS, ToolError, field, text_input, tool
from ..util import fields, table


@tool("reverse.compare", "调试快照与回归对照", "reverse", "5.3",
      summary="对比前后两份已保存的变量、版本、段属性或测试结果，标记增删和变化。",
      principle="把一次观察写成若干行 名称=值，左右两栏名称相同代表同一对象。数字模式支持十进制和 0x 开头的十六进制。先核对程序版本、采样位置和计量单位，再比较数值。本页不连接调试器。",
      flowchart=["按行拆分名称和值", "校验重复键", "按名称对齐", "识别变化"],
      inputs=[text_input("之前，每行一个 名称=值"), text_input("之后", id="after")],
      options=[field("numeric", "switch", "按整数比较并计算差值", False)],
      examples=[{"text": "count=2\nleft=9", "after": "count=3\nleft=8", "numeric": True}], trace_when={})
def compare(text, after, numeric, *, _step=None):
    def parse(data):
        result = {}
        if len(data) > 20000 or len(data.splitlines()) > 200:
            raise ToolError("每份快照最多 200 行、20000 字")
        for line in data.strip().splitlines():
            key, _, value = map(str.strip, line.partition("="))
            if not key or not value or key in result:
                raise ToolError("每行需要一个 名称=值，同一栏内名称不能重复")
            try:
                result[key] = int(value, 0) if numeric else value
                if numeric and abs(result[key]) >= 2**128:
                    raise ValueError
            except ValueError:
                raise ToolError("数值模式仅接受 128 位以内整数，例如 12、0x0c。也可以关掉数值比较。") from None
        return result
    a, b = parse(text), parse(after)
    if not a and not b:
        raise ToolError("先填写一份快照")
    if _step:
        _step("按名称归并", "取两份快照的键并集", before=len(a), after=len(b), total=len(a.keys() | b.keys()))
    rows = []
    for k in sorted(a.keys() | b.keys()):
        diff = "新增" if k not in a else "移除" if k not in b else "一致" if a[k] == b[k] else "变化"
        if numeric and diff == "变化":
            diff = f"{b[k] - a[k]:+d}"
        rows.append([k, str(a.get(k, "—")), str(b.get(k, "—")), diff])
    changes = sum(r[-1] != "一致" for r in rows)
    if _step:
        _step("统计变动", "同名键比较，缺少的一侧记为增删", changed=changes, unchanged=len(rows) - changes)
    return [fields([["发生变化的项目", changes]]), table(["名称", "之前", "之后", "变化"], rows)]


@tool("reverse.byteaudit", "字节或指令长度对照", "reverse", "7.9",
      summary="比较两段静态十六进制数据，或逐项核对两份指令长度清单。",
      principle="每两位十六进制代表一个字节。清单模式填已经测得的每条指令字节数，位置以累计长度为准。插入内容会使后面的相同字节错位。这里不修改、反汇编或运行文件。",
      flowchart=["解析两段输入", "比较总长度", "按位置对齐", "列出不同项"],
      inputs=[text_input("原记录"), text_input("新记录", id="after")],
      options=[field("mode", "segmented", "输入内容", "字节", choices=["字节", "长度清单"])],
      examples=[{"text": "41 42 43", "after": "41 44 43"}])
def byteaudit(text, after, mode):
    def parse(s):
        if len(s) > 4000:
            raise ToolError("每栏最多 4000 字")
        try:
            if mode == "字节":
                return [f"{x:02x}" for x in bytes.fromhex(s)]
            lengths = [int(x) for x in s.split()]
            if any(x < 1 or x > 64 for x in lengths):
                raise ValueError
            return lengths
        except ValueError:
            raise ToolError("字节填十六进制，长度清单填空格分隔的 1～64 十进制整数") from None
    a, b = parse(text), parse(after)
    if not a or not b:
        raise ToolError("请同时填写两栏")
    size = len if mode == "字节" else sum
    rows = []
    for i in range(max(len(a), len(b))):
        x, y = a[i] if i < len(a) else "—", b[i] if i < len(b) else "—"
        if x != y:
            rows.append([i, x, y])
    return [fields([["原总字节数", size(a)], ["新总字节数", size(b)], ["不同项数", len(rows)]]),
            table(["序号（从 0 起）", "之前", "之后"], rows)]


@tool("pwn.calls", "函数调用栈回放", "pwn", "6.2",
      summary="按顺序回放进入与退出事件，找出未返回、顺序错误或意外退出。",
      principle="""把调用栈想成一摞卡片。进入函数放一张，退出时只能拿走最上面一张。
      这里用 +名字 表示进入，-名字 表示退出。遇到不匹配会保留原栈以便排查，后续异常可能是前一项导致。只处理符号标签，不能据此判定真实程序遭到攻击。""",
      flowchart=["读事件", "进入时入栈", "退出时核对栈顶", "检查未闭合调用"],
      inputs=[text_input("事件用空格或换行分隔，例如 +main +read -read -main")],
      examples=[{"text": "+main +read -read -main"}], trace_when={})
def calls(text, *, _step=None):
    stack, rows, faults, peak = [], [], 0, 0
    tokens = text.split()
    if not 1 <= len(tokens) <= 128:
        raise ToolError("请提供 1～128 个进出事件")
    for i, token in enumerate(tokens, 1):
        if not re.fullmatch(r"[+-][a-zA-Z]\w{0,20}", token):
            raise ToolError(f"第 {i} 个事件需要 +名称 或 -名称")
        name = token[1:]
        if token.startswith("+"):
            action = "进入"
            stack.append(name)
        elif stack and stack[-1] == name:
            action = "退出"
            stack.pop()
        else:
            action = f"应先退出 {stack[-1]}" if stack else "空栈退出"
            faults += 1
        peak = max(peak, len(stack))
        rows.append([i, token, action, len(stack), stack[-1] if stack else "空"])
        if _step and i <= TRACE_ITEMS:
            _step(f"第 {i} 次变动", "进入时入栈，退出时只能弹出同名栈顶", event=token, stack=stack, result=action)
    if _step:
        _step("复核栈记录", "统计最大深度、未返回和错序", peak=peak, pending=stack, faults=faults)
    return [fields([["最大深度", peak], ["错序次数", faults], ["未返回", " → ".join(stack) or "无"]]),
            table(["步", "记录", "判定", "深度", "栈顶"], rows)]


@tool("pwn.edges", "控制流与权限记录比对", "pwn", "6.4",
      summary="把已保存的函数关系、权限申请或模块加载记录与允许列表逐行比对。",
      principle="用两个短标签表达一次来源和去向。例如 main read 表示主流程调用读取函数。先给定允许的关系，再对照观察记录。遗漏的规则也会产生告警，请核实记录和规则版本。",
      flowchart=["读允许关系", "提取观测关系", "查集合", "标记首次偏差"],
      inputs=[text_input("允许列表，每行两个标签，空格分开"), text_input("观察记录，格式相同", id="events")],
      examples=[{"text": "main read\nread parse", "events": "main read\nread show"}], trace_when={})
def edges(text, events, *, _step=None):
    def pairs(s):
        lines = [l.split() for l in s.strip().splitlines()]
        if not 1 <= len(lines) <= 200 or any(len(pair) != 2 or any(len(x) > 48 for x in pair) for pair in lines):
            raise ToolError("每栏 1～200 行，每行填写两个短标签")
        return list(map(tuple, lines))
    allowed, observed = set(pairs(text)), pairs(events)
    bad = [i for i, pair in enumerate(observed, 1) if pair not in allowed]
    if _step:
        _step("建立允许集合", "相同的允许关系只保留一次", size=len(allowed))
        _step("逐一核对", "如果观测关系不在集合中，记录对应行号", observed=len(observed), unexpected=bad)
    return [fields([["首次偏差行", bad[0] if bad else "无"], ["未列入规则", len(bad)]]),
            table(["行号", "来源", "目标", "检查"], [[i, x, y, "复核" if i in bad else "符合"] for i, (x, y) in enumerate(observed, 1)])]


@tool("pwn.template", "格式模板与类型检查", "pwn", "6.3",
      summary="静态检查 C 风格显示模板的占位符、参数数量和敏感字段标记。",
      principle="""用 int、long、size、str、ptr 标记已知参数类型。敏感数据用 private 标记，不提供实际值。
      仅识别 %d、%ld、%zu、%s、%p 和 %% 的教学子集。未知格式一律退回人工检查。整数宽度使用常见 ILP32、LP64 模型。模板不会被执行。""",
      flowchart=["辨认占位符", "去掉字面百分号", "按位置检查类型", "检查来源和敏感标记"],
      inputs=[text_input("显示模板，不填真实参数值")],
      options=[field("types", "string", "参数类型，用空格分开", "str int"),
               field("model", "segmented", "数据模型", "LP64", choices=["ILP32", "LP64"]),
               field("fixed", "switch", "模板由程序固定", True)],
      examples=[{"text": "name=%s count=%d"}], trace_when={})
def template(text, types, model, fixed, *, _step=None):
    marks = re.findall(r"%(?:%|ld|zu|[dsp]|.|$)", text, re.S)
    marks = [m for m in marks if m != "%%"]
    args = types.split()
    if not text or len(text) > 4096 or max(len(marks), len(args)) > 128:
        raise ToolError("请填短模板，最多 128 个参数")
    targets = {"%d": "int", "%ld": "long", "%zu": "size", "%s": "str", "%p": "ptr"}
    rows = []
    if _step:
        _step("识别占位符", "%% 表示文字百分号，不消耗参数", fields=len(marks), arguments=len(args))
    for i in range(max(len(marks), len(args))):
        m = marks[i] if i < len(marks) else "—"
        arg = args[i] if i < len(args) else "—"
        need = targets.get(m)
        status = ("先隐藏敏感值" if arg == "private" else "多余参数" if m == "—" else
                  "不在教学子集，拒绝" if not need else "参数缺失" if arg == "—" else "类型不符" if arg != need
                  else "请隐藏地址" if need == "ptr" else "符合")
        rows.append([i + 1, m, need or "—", arg, status])
    errors = sum(r[-1] != "符合" for r in rows)
    if _step:
        _step("复核类型与来源", "逐个比较期望类型与实际类型，额外标出外部模板", fixed=fixed, issues=errors)
    return [fields([["模板来源", "固定" if fixed else "应固定模板，把外部内容作为数据"],
                    ["int / long / 指针（位）", "32 / 64 / 64" if model == "LP64" else "32 / 32 / 32"],
                    ["需复核参数", errors]]), table(["位置", "标记", "期望", "实际", "检查"], rows)]


@tool("reverse.build", "从源码到程序的阶段检查", "reverse", "5.0.0",
      summary="给一组 C 文件名标注编译阶段，找出缺少的中间产物或记录顺序错误。",
      principle="示例展示常见的 C 工具链。预处理展开宏和头文件，编译生成汇编，汇编生成目标文件，链接生成程序。实际构建往往不保留中间文件，缺少记录不等于编译失败。只读取名称。",
      flowchart=["读取文件名", "识别扩展名", "对照生成顺序", "列出未记录阶段"],
      inputs=[text_input("按生成顺序每行写一个文件名，最终程序可用 .exe 或 .out")],
      examples=[{"text": "hello.c\nhello.i\nhello.s\nhello.o\nhello.out"}])
def stages(text):
    names = text.strip().splitlines()
    if not 1 <= len(names) <= 128:
        raise ToolError("请提供 1～128 个文件名")
    kinds = ["源文件", "预处理结果", "汇编文本", "目标文件", "链接后程序"]
    known = {"c": 0, "i": 1, "s": 2, "o": 3, "obj": 3, "exe": 4, "out": 4}
    rows, seen = [], set()
    for name in names:
        stage = known.get(name.strip().rpartition(".")[2].lower()) if "." in name else None
        if stage is None:
            rows.append([name, "未知", "核对实际格式"])
        else:
            rows.append([name, kinds[stage], "早于前面记录的阶段" if stage < max(seen, default=-1) else "顺序符合"])
            seen.add(stage)
    return [table(["记录", "产物类型", "核对"], rows),
            fields([["未记录的阶段", "、".join(k for i, k in enumerate(kinds) if i not in seen) or "无"]])]
