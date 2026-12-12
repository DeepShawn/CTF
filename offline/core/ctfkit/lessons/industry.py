"""脱离设备的逻辑演算与资料整理。"""

from collections import Counter

from ..registry import ToolError, field, text_input, tool
from ..util import fields, table


@tool("ics.inventory", "工控资产与分区清单", "ics", "8.0",
      summary="按区域和设备角色整理脱敏记录，检查重复代号和备份缺项。",
      principle="每行四项，依次为资产代号、角色、分区、备份状态。这里只整理清单，不推测真实网段或访问设备。遇到重复代号请先找资料负责人对照。",
      flowchart=["读取清单", "对照角色", "统计分区", "标记重复或缺少备份"],
      inputs=[text_input("如 A 传感器 现场 已备份，状态可填 已备份、未备份、未知、无需")],
      examples=[{"text": "A 传感器 现场 无需\nB PLC 控制 已备份\nC HMI 监控 未备份"}])
def inventory(text):
    roles = {"传感器": "采集", "执行器": "输出", "PLC": "逻辑控制", "HMI": "人机界面", "历史库": "记录", "工程站": "维护"}
    rows = [s.split() for s in text.strip().splitlines()]
    if not 1 <= len(rows) <= 256 or any(len(r) != 4 or r[-1] not in ("已备份", "未备份", "未知", "无需") for r in rows):
        raise ToolError("请填 1～256 行，每行四列，例如 B PLC 控制 已备份")
    names, zones = Counter(r[0] for r in rows), Counter(r[2] for r in rows)
    return [table(["分区", "记录条数"], sorted(zones.items())), table(["代号", "职责", "分区", "需复核"],
            [[n, roles.get(k, "角色未分类"), z, "、".join(note for yes, note in
              [(names[n] > 1, "代号重复"), (b in ("未备份", "未知"), "备份"), (k not in roles, "角色")] if yes) or "无"]
             for n, k, z, b in rows])]


@tool("ics.logic", "布尔逻辑与梯形图对照", "ics", "8.1",
      summary="切换两个虚拟开关，对照触点关系、旧式指令表记法和真值表。",
      principle="把 1 看作真，0 看作假。串联要求两项都为真，并联只需一项为真。常闭触点取反。下面用 A、B 和 Y 作数学符号，仅演示布尔关系，不能下载到设备。",
      flowchart=["读虚拟输入", "核对触点", "计算与或非", "核对真值表"],
      inputs=[field("a", "switch", "输入 A", True), field("b", "switch", "输入 B", False)],
      options=[field("op", "select", "触点关系", "串联", choices=["串联", "并联", "串联常闭 B"])],
      examples=[{"op": "串联"}], trace_when={})
def logic(a, b, op, *, _step=None):
    expr, il, fn = {
        "串联": ("A ∧ B", "LD A → AND B", lambda x, y: x and y),
        "并联": ("A ∨ B", "LD A → OR B", lambda x, y: x or y),
        "串联常闭 B": ("A ∧ ¬B", "LD A → ANDN B", lambda x, y: x and not y),
    }[op]
    if _step:
        _step("读两个布尔值", "选中表示 1，未选中表示 0", A=int(a), B=int(b))
        _step("计算输出", "Y = " + expr, A=int(a), B=int(b), Y=int(fn(a, b)))
    return [fields([["布尔式", expr], ["指令表读法", il], ["本次 Y", int(fn(a, b))]]),
            table(["A", "B", "Y", "当前"], [[x, y, int(fn(x, y)), "✓" if (x, y) == (a, b) else ""]
                                         for x in (0, 1) for y in (0, 1)])]


@tool("ics.catalog", "工程文件与语言归类", "ics", "8.1",
      summary="按文件名或语言缩写整理工程资料，只读取名称。",
      principle="不同厂商使用不同扩展名，同一扩展名也可能具有其他含义。先核对工程来源和版本，避免仅凭后缀打开未知文件。",
      flowchart=["填文件名或缩写", "取末尾标记", "按资料类型对照", "记录未识别项"],
      inputs=[text_input("每行一个文件名或语言缩写")],
      examples=[{"text": "LD\nFBD\nST\nSFC\nIL"}])
def catalog(text):
    labels = {"LD": "梯形图", "FBD": "功能块图", "ST": "结构化文本", "SFC": "顺序功能图",
              "IL": "指令表（旧式）", "XML": "可扩展标记文档", "L5X": "工程交换文档",
              "ACD": "控制器工程", "PROJECT": "工程容器", "SCL": "结构化控制语言源文件",
              "CSV": "分隔表格", "AP16": "工程项目文件", "ZAP16": "归档工程"}
    rows = text.strip().splitlines()
    if not 1 <= len(rows) <= 200:
        raise ToolError("请填写 1～200 行名称")
    return table(["记录", "可能的类别"], [[line, labels.get(line.strip().split(".")[-1].upper(), "需手工核对")] for line in rows])
