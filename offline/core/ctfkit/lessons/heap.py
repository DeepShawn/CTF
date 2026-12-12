"""用标签和整数模拟资源管理，不访问进程或地址空间。"""

import re
from collections import Counter

from ..registry import TRACE_ITEMS, ToolError, field, text_input, tool
from ..util import fields, table


@tool("pwn.pool", "空闲块选择演算", "pwn", "7.2",
      summary="比较栈、队列、首次适配和最佳适配的选择，计算对齐、剩余空间和碎片。",
      principle="""每个数字是一块可用空间，按从早到晚的顺序排列。需求加上管理开销再向上取整到对齐单位。
      后进先出取最新同尺寸块，先进先出取最早同尺寸块。首次适配取第一个足够大的块，最佳适配让本次剩余最小。尾部模式只看最后一块。
      教学模型只有一次选择，不模拟真实 glibc 的分箱阈值、分割与合并规则。「余量」表示数学差值，未必能独立再分配。""",
      flowchart=["计算对齐后需求", "筛选合格空间", "按策略选择", "统计余量"],
      inputs=[text_input("空间大小（字节），从最早到最新，用空格分隔")],
      options=[field("request", "number", "请求字节数", 24, min=1, max=10000000),
               field("overhead", "number", "每块管理开销（字节）", 0, min=0, max=1024),
               field("align", "select", "对齐（字节）", "8", choices=["1", "4", "8", "16", "32"]),
               field("policy", "select", "选择策略", "首次适配",
                     choices=["首次适配", "最佳适配", "同尺寸后进先出", "同尺寸先进先出", "只看尾块", "全部比较"])],
      examples=[{"text": "32 24 16 24", "policy": "全部比较"}], trace_when={})
def pool(text, request, overhead, align, policy, *, _step=None):
    tokens = text.split()
    if not 1 <= len(tokens) <= 128 or not all(re.fullmatch(r"[1-9][0-9]{0,7}", k) for k in tokens):
        raise ToolError("请填 1～128 个正整数，每个最多八位，空格分开")
    blocks = list(map(int, tokens))
    unit = int(align)
    need = (request + overhead + unit - 1) // unit * unit
    fits = [i for i, n in enumerate(blocks) if n >= need]
    exact = [i for i, n in enumerate(blocks) if n == need]
    if _step:
        _step("向上对齐", "need = ceil((request + overhead) / align) × align",
              request=request, overhead=overhead, align=unit, need=need)
        _step("筛选块序号", "块大小 ≥ need 时可容纳，等于 need 时为精确匹配",
              fits=[i + 1 for i in fits], exact=[i + 1 for i in exact])
    choices = {"首次适配": fits[0] if fits else None,
               "最佳适配": min(fits, key=blocks.__getitem__, default=None),
               "同尺寸后进先出": exact[-1] if exact else None,
               "同尺寸先进先出": exact[0] if exact else None,
               "只看尾块": len(blocks) - 1 if blocks[-1] >= need else None}
    rows = []
    for name, pos in choices.items():
        if policy not in ("全部比较", name):
            continue
        result = [name, "无匹配", "—", "—"] if pos is None else [name, pos + 1, blocks[pos], blocks[pos] - need]
        rows.append(result)
        if _step:
            _step(name, "余量 = 所选块大小 − 对齐后需求", position=result[1], size=result[2], remaining=result[3])
    return [fields([["需要的连续字节", need], ["对齐补齐", need - request - overhead], ["总空闲字节", sum(blocks)],
                    ["最大单块", max(blocks)], ["单块不足但总量够", "是" if not fits and sum(blocks) >= need else "否"]]),
            table(["策略", "选中序号", "块大小", "余量"], rows),
            table(["块大小", "数量"], sorted(Counter(blocks).items()))]


@tool("pwn.lifetime", "对象生命周期与线程归属", "pwn", "7.8",
      summary="核对对象的创建、使用、移交和释放记录，指出重复释放、越权使用与未释放。",
      principle="""每行三个词，依次是线程代号、动作、对象代号。动作用 new、use、free，转交时写 move:接收方。
      该模型要求同一时刻有且只有一个拥有者。发现异常时保留原状态。摘要中的版本标签只供记录，结果依据所有权规则，不推断特定版本运行库的内部行为。""",
      flowchart=["创建对象记录", "核对拥有者", "检查状态转换", "汇总异常与存活对象"],
      inputs=[text_input("线程 动作 对象，每行一次事件")],
      options=[field("version", "string", "记录所属版本或批次", "教学样本")],
      examples=[{"text": "A new X\nA move:B X\nB free X\nA use X"}], trace_when={})
def lifetime(text, version, *, _step=None):
    owner, freed, rows, errors = {}, set(), [], 0
    lines = text.strip().splitlines()
    if not 1 <= len(lines) <= 256:
        raise ToolError("请提供 1～256 行事件")
    for i, line in enumerate(lines, 1):
        match = re.fullmatch(r"(\w{1,20})\s+(new|use|free|move:\w{1,20})\s+(\w{1,20})", line.strip())
        if not match:
            raise ToolError(f"第 {i} 行格式有误，如 A new X 或 A move:B X")
        actor, event, obj = match.groups()
        issue = ""
        if event == "new":
            if obj in owner:
                issue = "重复创建"
            else:
                owner[obj] = actor
                freed.discard(obj)
        elif obj not in owner:
            issue = "没有创建记录" if obj not in freed else "重复释放" if event == "free" else "释放后操作"
        elif owner[obj] != actor:
            issue = "不属于此线程"
        elif event == "free":
            del owner[obj]
            freed.add(obj)
        elif event.startswith("move:"):
            owner[obj] = event.split(":")[1]
        errors += bool(issue)
        state = owner.get(obj, "已释放" if obj in freed else "未创建")
        rows.append([i, actor, event, obj, state, issue or "符合"])
        if _step and i <= TRACE_ITEMS:
            _step(f"事件 {i}", "只有存活对象的拥有者能使用、转交或释放它",
                  actor=actor, event=event, obj=obj, state=state, issue=issue or "无")
    if _step:
        _step("结束时核对", "汇总异常，列出仍在使用的对象", anomalies=errors, live=owner)
    return [fields([["记录标签", version], ["异常事件", errors], ["仍存活", "、".join(owner) or "无"]]),
            table(["行", "线程", "动作", "对象", "当前归属", "结果"], rows)]


@tool("pwn.links", "空闲列表一致性检查", "pwn", "7.5",
      summary="检查抽象节点清单的重复、前后引用、断链、环和跨组归属。",
      principle="""每行填 组名 节点 前一项 后一项。用短代号命名，短横线表示没有相邻项。单向模式忽略前一项。
      每组视作一条以空值结束的直线链。双向时 A 的下一项是 B，B 的前一项就应是 A。实际分配器也可能采用有哨兵的环形结构，此处只检查简化的记录。""",
      flowchart=["按节点编号建表", "检查重复与跨组", "对照相邻引用", "从起点遍历与查环"],
      inputs=[text_input("每行四列，如 blue A - B")],
      options=[field("kind", "segmented", "结构", "双向", choices=["双向", "单向"]),
               field("group", "string", "记录批次或版本", "教学样本")],
      examples=[{"text": "blue A - B\nblue B A C\nblue C B -"}], trace_when={})
def links(text, kind, group, *, _step=None):
    nodes, issues = {}, []
    lines = text.strip().splitlines()
    if not 1 <= len(lines) <= 256:
        raise ToolError("请提供 1～256 行节点记录")
    for i, line in enumerate(lines, 1):
        cols = line.split()
        if len(cols) != 4 or any(not re.fullmatch(r"\w{1,16}|-", col) for col in cols) or "-" in cols[:2]:
            raise ToolError(f"第 {i} 行应是四列短代号，如 blue A - B")
        bucket, name, prev, nxt = cols
        if name in nodes:
            issues.append([name, "重复登记" if nodes[name][0] == bucket else "同时属于多个组"])
        else:
            nodes[name] = bucket, prev, nxt
    if _step:
        _step("按代号登记", "同一个代号只应占一个位置", registered=len(nodes), duplicate=len(issues))
    incoming = Counter()
    for k, (bucket, prev, nxt) in nodes.items():
        if nxt in nodes:
            incoming[nxt] += 1
        for v, back in ([(nxt, 1), (prev, 2)] if kind == "双向" else [(nxt, 1)]):
            if v == "-":
                continue
            if v not in nodes:
                issues.append([k, "缺少相邻项 " + v])
            elif nodes[v][0] != bucket:
                issues.append([k, "跨组引用 " + v])
            elif kind == "双向" and nodes[v][back] != k:
                issues.append([k, "反向引用不一致 " + v])
    for k, n in incoming.items():
        if n > 1:
            issues.append([k, "多个前驱"])
    starts = Counter(nodes[k][0] for k in nodes if not incoming[k])
    for group_name in sorted({v[0] for v in nodes.values()}):
        if starts[group_name] != 1:
            issues.append([group_name, f"起点数为 {starts[group_name]}，应为 1"])
    seen = set()
    for k in nodes:
        chain = set()
        while k in nodes and k not in seen:
            if k in chain:
                issues.append([k, "遇到环"])
                break
            chain.add(k)
            k = nodes[k][2]
        seen.update(chain)
    if _step:
        _step("检查引用与环", "已访问节点不能在同一条直线链中再次出现", starts=dict(starts), issues=issues)
    return [fields([["记录标签", group], ["节点总量", len(nodes)], ["异常项", len(issues)]]),
            table(["代号", "需复核之处"], issues) if issues else "本次记录通过直线链检查。"]
