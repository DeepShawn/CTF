"""短参数演算与配置检查。"""

import math
from collections import Counter

from ..crypto.nt import is_prime
from ..registry import ToolError, field, tool
from ..util import fields, table


@tool("modern.length", "流与分组长度计算", "modern", "3.2.1",
      summary="比较同一段消息按字节处理和先做 PKCS#7 填充的结果。",
      principle="流模式逐字节处理，输出长度与输入相同。CBC 使用 PKCS#7 时要补齐整块，已经对齐也需再补一块，才能无歧义地去掉填充。这里不计 IV、随机数与认证标签。",
      flowchart=["记录字节数", "除以块长取余", "补齐整块", "比较两种长度"],
      inputs=[field("length", "number", "消息长度（字节）", 16, min=0, max=10**9)],
      options=[field("block", "segmented", "块长（字节）", "16", choices=["8", "16"])],
      examples=[{"length": 16}], trace_when={})
def lengths(length, block, *, _step=None):
    width = int(block)
    pad = width - length % width
    if _step:
        _step("确定末块", "r = length mod width", length=length, width=width, remainder=length % width)
        _step("补齐区块", "pad = width − r", pad=pad, total=length + pad)
    return fields([["流模式字节数", length], ["追加字节（十六进制）", (bytes([pad]) * pad).hex(" ")],
                   ["CBC 字节数", length + pad], ["总块数", (length + pad) // width]])


@tool("modern.space", "均匀随机量与碰撞概率", "modern", "4.2",
      summary="由位数比较取值空间、单次猜中概率和重复抽样的碰撞风险。",
      principle="b 位均匀独立随机量有 2 的 b 次方种取值。单次猜中指定值与任意两次取值相同是不同事件。碰撞率用生日近似，抽样次数接近取值总数时误差增大。不能由字符串长度推断真实随机性。",
      flowchart=["读取随机位数", "计算空间", "统计抽样对", "估计碰撞率"],
      inputs=[field("bits", "number", "独立随机位数", 32, min=1, max=256)],
      options=[field("samples", "number", "抽样次数", 10000, min=1, max=10**9)],
      examples=[{"bits": 32}], trace_when={})
def space(bits, samples, *, _step=None):
    total = 2 ** bits
    pairs = samples * (samples - 1) // 2
    prob = 1.0 if samples > total else -math.expm1(-pairs / total)
    if _step:
        _step("计算取值数量", "N = 2ᵇ", bits=bits, N=total)
        _step("估计至少重复一次的概率", "P ≈ 1 − exp(−n(n−1)/(2N))，n > N 时必然重复", n=samples, pairs=pairs, P=prob)
    return fields([["不同取值数量", str(total)], ["单次命中某个指定值", f"{1 / total:.4g}"],
                   ["可比较的样本对数", str(pairs)], ["至少一次碰撞（近似）", f"{100 * prob:.5g}%"]])


@tool("modern.broadcast", "RSA 广播与随机化对照", "modern", "3.3.4",
      summary="把一个小整数送给三个教学接收方，对比重复输入与独立编码的差异。",
      principle="""每一行用已知消息 m 和公开参数算 c = mᵉ mod n。请看「编码后」一列，三个模数不同，即使密文不同，加密前仍可能是同一个整数。
      在演示模式中给整数末位放不同标号，便于观察差别。标号是确定的，不能提供安全性。实际加密应使用标准库的 RSA-OAEP 与可靠随机源。""",
      flowchart=["给出小整数", "选择教学编码", "逐行做模幂", "比较加密前整数"],
      inputs=[field("message", "number", "小整数 m", 12, min=0, max=99)],
      options=[field("mode", "segmented", "编码方式", "相同输入", choices=["相同输入", "不同标号"])],
      examples=[{"message": 12}], trace_when={})
def broadcast(message, mode, *, _step=None):
    rows = []
    for i, n in enumerate((41 * 47, 53 * 59, 71 * 83), 1):
        encoded = message if mode == "相同输入" else message * 10 + i
        c = pow(encoded, 3, n)
        rows.append([i, n, encoded, c])
        if _step:
            _step(f"接收方 {i}", "c = encoded³ mod n", m=message, encoded=encoded, n=n, c=c)
    return [table(["接收方", "模数 n", "编码后", "密文 c"], rows),
            "观察到相同编码输入，缺少独立随机化。" if mode == "相同输入" else "三个教学标号使输入不同。实际应用需要随机化编码。"]


@tool("modern.curveorder", "小曲线点数与阶的检查", "modern", "3.3",
      summary="在小素数域上数出所有点，查看群阶的因数以及群阶是否等于 p。",
      principle="""先检查曲线 y² = x³ + ax + b 在模 p 下是否非奇异。按 y² 的余数分桶，逐个 x 求右侧，再加上无穷远点。
      群阶是曲线上的点数。Pohlig–Hellman 的风险与所用子群阶的因数有关，若全群阶只含小素因子，就没有大素数阶子群。
      Smart 相关的异常情形是素域上点数恰好等于 p。这里仅核对两个数学性质，小曲线均不能用于实际保密。""",
      flowchart=["检查素数与判别式", "统计平方余数", "累计仿射点并加一", "分解群阶", "比较阶与 p"],
      inputs=[field("p", "number", "素数 p（5～199）", 97, min=5, max=199)],
      options=[field("a", "number", "系数 a", 2, min=-999, max=999),
               field("b", "number", "系数 b", 3, min=-999, max=999)],
      keywords=["smart", "Pohlig-Hellman", "ECC", "异常曲线"],
      examples=[{"p": 97}, {"p": 5, "a": 3, "b": 2}], trace_when={})
def order(p, a, b, *, _step=None):
    if not is_prime(p) or (4 * a**3 + 27 * b**2) % p == 0:
        raise ToolError("p 要是素数，且 4a³ + 27b² 在模 p 下不能为零")
    squares = Counter(y * y % p for y in range(p))
    rows = []
    count = 1
    for x in range(p):
        rhs = (x**3 + a * x + b) % p
        count += squares[rhs]
        rows.append([x, rhs, squares[rhs], count])
        if _step and x < 5:
            _step(f"计数 x = {x}", "累计点数从无穷远点 1 开始，加上符合 y² ≡ 右侧的 y 个数",
                  x=x, residue=rhs, matches=squares[rhs], total=count)
    factors, n = [], count
    for d in range(2, count + 1):
        while n % d == 0:
            factors.append(d)
            n //= d
    if _step:
        _step("复核全群阶", "比较点数与 p，检查群阶素因子", order=count, factors=factors, anomalous=count == p)
    return [fields([["群阶（含无穷远点）", count], ["素因子", " × ".join(map(str, factors)) or "1"],
                    ["点数等于 p", "是，异常曲线" if count == p else "否"]]),
            table(["x", "右侧余数", "y 的个数", "累计点数"], rows)]


@tool("forensics.archivepolicy", "归档保护方式复核", "forensics", "1.5",
      summary="根据归档软件显示的加密方式、口令来源与内容特征检查保密风险。",
      principle="从压缩软件的属性页读取加密方式。传统 ZipCrypto 在已知部分原文时有结构性风险，换长口令也不能解决算法缺陷。请从可信原件重新创建现代加密归档。此处不收集任何口令。",
      flowchart=["读取保护方式", "标注已公开内容", "核对口令来源", "给出复核建议"],
      inputs=[field("scheme", "select", "归档显示的加密方式", "传统 ZipCrypto", choices=["未加密", "传统 ZipCrypto", "AES", "未知"])],
      options=[field("known", "switch", "含公开模板或已知原文", True),
               field("unique", "switch", "已使用独立生成的随机长口令", False)],
      examples=[{"scheme": "传统 ZipCrypto"}])
def archive(scheme, known, unique):
    review = {"未加密": "内容未受密码保护", "传统 ZipCrypto": "旧式加密，建议迁移到带完整性校验的现代格式",
              "AES": "继续核对实现、密钥派生和认证方式", "未知": "先核实归档软件的加密属性"}[scheme]
    known_risk = ("公开模板提高已知明文风险，应重新创建归档" if known and scheme == "传统 ZipCrypto"
                  else "有公开内容，仍需检查格式" if known else "未标注公开内容，不代表没有可预测的片段")
    return fields([["保护方式", review], ["明文条件", known_risk],
                   ["口令来源", "未使用" if scheme == "未加密" else "已确认独立生成" if unique else "请确认口令足够长且未复用"]])
