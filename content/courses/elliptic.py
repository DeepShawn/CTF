"""Small prime-field curves. Teaching arithmetic only, not constant-time software."""

EC = "modern.ecc"
ADD = '''
# 教学曲线 y² = x³ + ax + b，坐标在模 p 下计算。None 表示无穷远点。
p, a, b = 17, 2, 2
G = (5, 1)

def valid(P):
    if P is None:
        return True
    x, y = P
    return 0 <= x < p and 0 <= y < p and (y*y-x**3-a*x-b) % p == 0

def add(P, Q):
    if not valid(P) or not valid(Q):
        raise ValueError("坐标不在曲线上")
    if P is None or Q is None:
        return Q if P is None else P
    x, y = P
    u, v = Q
    if x == u and (y+v) % p == 0:
        return None
    if P == Q:
        slope = (3*x*x+a) * pow(2*y, -1, p) % p
    else:
        slope = (v-y) * pow(u-x, -1, p) % p
    t = (slope*slope-x-u) % p
    return t, (slope*(x-t)-y) % p
'''
MUL = ADD + '''
def mul(k, P):
    if k < 0:
        raise ValueError("本例只接收非负整数")
    R = None
    while k:
        if k & 1:
            R = add(R, P)
        P = add(P, P)
        k >>= 1
    return R
'''

rows = [
    ("Background Reading", "验证曲线和坐标", "确定参数|检查非奇异条件|代入等式",
     "在素数 p 大于 3 的有限域里，短 Weierstrass 曲线写成 y²≡x³+ax+b。坐标都是 0 到 p−1 的整数，比较等式两侧时分别取余。再额外约定一个无穷远点 O。",
     "先算 4a³+27b² 模 p，结果必须非零。示例里 (5,1) 和 (5,16) 都在曲线上，因为两者的纵坐标平方后同余，(5,2) 不满足。",
     "把 a 和 b 都设成 0。判别条件会阻止使用奇异曲线。这里使用很小的 p 便于枚举，与真实应用的参数规模不同。",
     '''
p, a, b = 17, 2, 2
check = (4*a**3 + 27*b*b) % p
print("非奇异检查值", check)
if not check:
    raise ValueError("曲线是奇异的")
for x, y in [(5, 1), (5, 16), (5, 2)]:
    left = y*y % p
    right = (x**3 + a*x + b) % p
    print((x, y), left, right, left == right)
''', "3.3", EC),

    ("Point Negation", "找一个点的加法逆元", "保留横坐标|纵坐标取负|相加验证",
     "曲线里 y 只以平方出现，因此把 y 换成 −y 仍满足方程。把结果对 p 取余回到标准范围，得到 −P。一个点加它的逆元等于无穷远点 O。",
     "模 17 时 −1 与 16 同余。程序用 None 表示 O，这个值参与点加是单位元。不能擅自用普通坐标 (0,0) 代替。",
     "把 P 改成 (6,3)。先检查负点在曲线上，再核对 P 加负点以及 P 加 O 的结果。",
     '''
P = G
x, y = P
negative = (x, -y % p)
print("负点", negative, "有效", valid(negative))
print("相消", add(P, negative))
print("加单位元", add(P, None))
''', "3.3", EC, ADD),

    ("Point Addition", "分别计算点加与倍点", "选斜率公式|乘分母逆元|检查新点",
     "不同横坐标用割线斜率 (v−y)/(u−x)。同一点相加叫倍点，用切线斜率 (3x²+a)/(2y)。分数都要改成乘分母的模逆，遇到互为负点先返回 O。",
     "新横坐标为斜率平方减去两个旧横坐标，新纵坐标为斜率乘横坐标差再减旧纵坐标。这里 Q=2G，算 G+Q 就得到 3G。",
     "把 P 和 Q 调换，观察两个方向结果相同。再试 add(G,(5,16))，确认没有尝试对零求逆。",
     '''
P, Q = G, (6, 3)
slope = (Q[1]-P[1])*pow(Q[0]-P[0], -1, p) % p
R = add(P, Q)
print("倍点", add(P, P), "等于 Q", add(P, P) == Q)
print("割线斜率", slope, "点和", R)
print("在曲线上", valid(R), "交换律", R == add(Q, P))
''', "3.3", EC, ADD),

    ("Scalar Multiplication", "用倍加法计算 k 倍点", "拆二进制|累加选中的点|倍点并右移",
     "标量乘法 kG 代表 k 个 G 相加。13 写成二进制 1101，所以只需累加 G、4G 和 8G。每轮看最低位，决定是否把当前点加入累计值。",
     "R 从无穷远点出发，P 每轮翻倍。输出中位为 0 时 R 保持不动。演示最后用直接相加 13 次作为独立对照。",
     "把 k 换成 0 或 19，观察两者都回到 O。第二种情况与这条曲线上的基点阶有关。",
     '''
k = 13
n, P, R = k, G, None
while n > 0:
    bit = n & 1
    if bit:
        R = add(R, P)
    print("位", bit, "当前点", P, "累计", R)
    P, n = add(P, P), n >> 1
direct = None
for i in range(k):
    direct = add(direct, G)
print("直接相加", direct, "一致", R == direct)
''', "3.3", EC, ADD),

    ("Curves and Logs", "从两边核对椭圆曲线密钥交换", "生成公开点|交换并相乘|比对横坐标",
     "椭圆曲线上的离散对数问题是已知 G 和 kG 反求 k。正向的标量乘法很快。ECDH 正是用正向运算，让双方从私有标量和对方的公开点算出同一点。",
     "左边算 u(vG)，右边算 v(uG)。先核对整个点，再看横坐标 x。把 x 写成字节时必须遵守约定的长度和顺序，并按协议进行密钥派生。",
     "把 u 改成 19。此时公开点是 O，不能用作共享秘密。实际协议先验证对方公开点和子群。",
     '''
u, v = 3, 5
U, V = mul(u, G), mul(v, G)
print("公开点", U, V)
if U is None or V is None:
    raise ValueError("无效的公开点")
left, right = mul(u, V), mul(v, U)
print("共享点", left, right, left == right)
print("横坐标", left[0], "字节", left[0].to_bytes(1, "big").hex())
''', "3.3", EC, MUL),

    ("Efficient Exchange", "从横坐标恢复压缩点", "算方程右侧|求两个平方根|用奇偶位选择",
     "在奇素数域里，给定横坐标，纵坐标通常有两个互为相反数的选择。常见压缩点格式用 02 表示偶数根，用 03 表示奇数根。这里单独展示奇偶位。",
     "x=5 对应 y=1 和 16。选择奇数根还原 (5,1)。只有 x 时无法唯一确定原点，但对互为相反数的两点乘同一标量，结果横坐标仍然相同。",
     "把 parity 改成 0，比较乘完之后的横纵坐标。这里枚举小域求根，大素数要用模平方根算法并检查无根的输入。",
     '''
x, parity = 5, 1
rhs = (x**3+a*x+b) % p
roots = [y for y in range(p) if y*y % p == rhs]
print("候选根", roots)
points = [(x, y) for y in roots if y % 2 == parity]
if not points:
    raise ValueError("无匹配坐标")
print("选择", points[0], "乘 3", mul(3, points[0]))
print("两个方向", [mul(3, (x,y)) for y in roots])
''', "3.3", EC, MUL),

    ("Montgomery's Ladder", "用双寄存器执行蒙哥马利阶梯", "初始化相邻倍点|从高位更新|核对相隔一个基点",
     "本节换用蒙哥马利曲线 y²=x³+Ax²+x。加法横坐标公式比前面的曲线多减 A。阶梯维护 R0=kP、R1=(k+1)P，每读一位都执行一次点加和一次倍点。",
     "若新位为 0，前缀变为 2k，若为 1 则变成 2k+1。核对每轮 R0+P 是否等于 R1。这里使用易读的分支和模逆，Python 演示不具有恒定时间保证。",
     "把标量从 13 换成 8。二进制长度相同，观察更新轮数。固定操作次数本身不足以证明实现能防止侧信道泄露。",
     '''
p, A, P = 101, 5, (2, 38)
def plus(U, V):
    if U is None or V is None:
        return V if U is None else U
    x, y = U
    u, v = V
    if x == u and (y+v) % p == 0:
        return None
    if U == V:
        s = (3*x*x+2*A*x+1)*pow(2*y, -1, p) % p
    else:
        s = (v-y)*pow(u-x, -1, p) % p
    t = (s*s-A-x-u) % p
    return t, (s*(x-t)-y) % p

k = 13
R0, R1 = None, P
for bit in bin(k)[2:]:
    both = plus(R0, R1)
    if bit == "0":
        R0, R1 = plus(R0, R0), both
    else:
        R0, R1 = both, plus(R1, R1)
    print(bit, R0, R1, "相邻", plus(R0, P) == R1)
print("结果", R0)
''', "3.3", "modern.curveorder"),

    ("Smooth Criminal", "检查点的阶和最大素因子", "累加至 O|分解点阶|检查大素数因子",
     "最小的正整数 r 满足 rG=O 时，称 r 为点的阶。如果 r 只由小素数组成，就称它很光滑。群里的关系可能被拆到较小的子群中，安全性不能只看坐标有多长。",
     "示例换成模 23 的曲线 y²=x³+x+1。逐次相加，基点第 28 次回到 O。28=2²×7，最大素因子只有 7。实际选参要验证足够大的素数阶子群。",
     "把基点换成它的倍点，比较点阶。曲线上点的总数和一个指定点的阶可能不同。",
     '''
p, a, b = 23, 1, 1
P = (19, 18)
R = None
for r in range(1, 40):
    R = add(R, P)
    if R is None:
        break
print("点阶", r)
n, factors = r, []
for d in range(2, r+1):
    while n % d == 0:
        factors.append(d)
        n //= d
print("素因子", factors, "最大", max(factors))
''', "3.3", "modern.curveorder", ADD),

    ("Curveball", "核对可信曲线参数和基点", "固定参数|核查基点|验证公开点",
     "仅验证一个点在曲线上，不能说明整套参数符合预期。曲线身份还包含有限域、系数、基点和子群阶。把这些值与可信配置逐项核对，再判断公开点是否可用。",
     "示例第二个候选基点也在曲线上，但与约定的 G 不同。第三条公开点是 O，仍要拒绝。真实证书的信任链与签名应交给系统验证器检查。",
     "把公开点换成 (5,2)。不满足曲线方程的点必须在标量运算之前拒绝。实际系统优先使用受支持的命名曲线。",
     '''
trusted = (p, a, b, G, 19)
for base, Q in [(G, (6,3)), ((6,3), (6,3)), (G, None)]:
    exact = (p, a, b, base, 19) == trusted
    member = Q is not None and valid(Q) and mul(19, Q) is None
    print("基点在曲线上", valid(base), "匹配", exact)
    print("公开点合格", member, "允许", exact and member)
''', "3.3", EC, MUL),

    ("ProSign 3", "发现重复的签名分量", "按公钥分组|记录 r 和消息|报告可疑重复",
     "ECDSA 为每次签名使用临时标量 k，签名分量 r 取自 kG 的横坐标。若同一公钥对不同消息产生相同 r，需要检查随机数生成与状态管理。这里只检查虚构审计记录。",
     "字典用公钥代号与 r 共同索引。相同消息的重复记录、不同公钥的相同 r 都单独处理。告警表示需要复查，不能由重复 r 就断定临时标量完全相同。",
     "修改最后一条记录的 r，再看告警。真实签名应使用经审查的确定性实现或可靠的安全随机源，避免用时间戳生成临时标量。",
     '''
rows = [("A", 8, "m1"), ("A", 8, "m1"), ("B", 8, "m2"), ("A", 8, "m3")]
seen = {}
for key, r, message in rows:
    first = seen.setdefault((key, r), message)
    print(key, r, message, "需复查" if first != message else "未见冲突")
''', "3.3", EC),

    ("Moving Problems", "计算小子群的嵌入度", "确定 p 和 r|计算各次幂|查找首次余 1",
     "若素数 r 是曲线群阶的因子且与域大小 p 互素，使 r 整除 pᵏ−1 的最小正整数 k 称为嵌入度。某些配对能将子群关系映射到扩域的乘法群。",
     "第一组 p=43、r=11，来自 y²=x³+x 的 44 阶曲线，43 对 11 余 −1，所以平方就余 1。第二组来自前面的 17 元域和 19 阶点，首次余 1 更晚。",
     "把查找上限改成 5。范围内未找到只说明上限不足。小嵌入度提示需要评估扩域上的安全性，单一数值不能代替完整选参审查。",
     '''
for p, r in [(43, 11), (17, 19)]:
    residues = []
    for k in range(1, 21):
        residues.append(pow(p, k, r))
        if residues[-1] == 1:
            print("域", p, "子群阶", r, "余数", residues, "嵌入度", k)
            break
    else:
        print("当前范围内未找到")
''', "3.3", "modern.curveorder"),
]
