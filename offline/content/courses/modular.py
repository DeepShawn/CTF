"""Number theory over small integers."""

NUM = "modern.numtheory"
rows = [
    ("Greatest Common Divisor", "辗转相除求最大公因数", "做除法|换成余数|停在整除处",
     "同时整除 a 和 b 的数也能整除 a−qb。把较大的数换成除法的余数，公因数集合不变，数字却逐步变小。这就是欧几里得算法。",
     "divmod 一次给出商 q 和余数 r。第一轮 84=2×30+24，下一轮改算 30 除以 24。最后非零的余数 6 就是答案，两次取余都应为 0。",
     "把两个输入换成 35 和 12。若结果为 1，就称它们互素，这是下一步求模逆的重要条件。",
     '''
x, y = 84, 30
a, b = x, y
while b:
    q, r = divmod(a, b)
    print(a, "=", q, "*", b, "+", r)
    a, b = b, r
print("最大公因数", a, "回查", x % a, y % a)
''', "3.3", NUM),

    ("Extended GCD", "追踪贝祖等式里的两个系数", "初始化两行|同倍数消元|代回原式",
     "把每个余数都写成原始两个数的倍数之和。初始两行是 a=1a+0b、b=0a+1b。每次求余，系数也做相同的减法，便能一直追踪来源。",
     "每行依次是余数、a 的系数、b 的系数。最后一行满足 99x+78y=3。负系数完全正常，交换输入也会交换系数含义。",
     "将输入换成 17 和 43。若等式右侧是 1，取 x 对 43 的余数，便得到 17 的模逆。",
     '''
a, b = 99, 78
r, s = a, b
x, u, y, v = 1, 0, 0, 1
while s:
    q = r // s
    r, s = s, r - q*s
    x, u = u, x - q*u
    y, v = v, y - q*v
    print(r, x, y)
print("回查", a*x + b*y, "等于", r)
''', "3.3", NUM),

    ("Modular Arithmetic 1", "理解取模和同余", "确定模数|计算余数|检查差值",
     "把 12 个数排成一圈，相差 12 的两个位置重合。对正模数 m，Python 的 x % m 总会落在 0 到 m−1。两个数余数相同就称为模 m 同余。",
     "负数也按同样规则绕圈。−5 加 12 到达 7。检查两数之差能否被 12 整除，与比较余数是同一个判据。",
     "将 m 改成 10，观察原先同余的三个数怎样分开。不要把整除符号 // 和取余符号 % 混用。",
     '''
m = 12
for x in [-5, 7, 31]:
    q, r = divmod(x, m)
    print(x, "商", q, "余数", r, "重组", q*m+r)
print("同余", (31 - (-5)) % m == 0)
''', "3.3", NUM),

    ("Modular Arithmetic 2", "用费马小定理缩小指数", "检查素数|化简指数|模幂对照",
     "p 为素数且 a 不是 p 的倍数时，a 的 p−1 次方除以 p 余 1。因此每凑齐一组 p−1 次乘法，就能省掉这组。Python 的三参数 pow 可以直接算模幂。",
     "这里模数是 13，指数每增加 12，余数不变。分开看 pow(a, p−1, p) 和原指数的结果，避免把指数也对 p 取余。",
     "把 a 改成 13 试试，程序会拦住不满足条件的输入。模数换成合数时也不能直接套用这个结论。",
     '''
a, e, p = 7, 1234, 13
if a % p == 0:
    raise ValueError("底数必须与素数 p 互素")
small = e % (p - 1)
print("一整组", pow(a, p-1, p), "剩余指数", small)
print("对照", pow(a, e, p), pow(a, small, p))
''', "3.3", NUM),

    ("Modular Inverting", "用乘法逆元完成模除法", "确认互素|求逆元|乘回原数",
     "普通除法会产生小数，模运算要找一个整数 u 使 a×u 除以 m 余 1。解 ax≡b 时把等式两边同乘 u，就得到 x≡bu。",
     "pow(a, -1, m) 求模逆。7×15 除以 26 余 1，所以 7x≡5 的解是 5×15 对 26 取余，最后乘 7 检查余数。",
     "改为 a=6。最大公因数大于 1 时没有逆元，需要单独讨论同余方程有几个解。",
     '''
from math import gcd
a, b, m = 7, 5, 26
if gcd(a, m) == 1:
    u = pow(a, -1, m)
    x = b*u % m
    print("逆元", u, "乘积余数", a*u % m)
    print("x", x, "回查", a*x % m)
else:
    print("无逆元，公因数为", gcd(a, m))
''', "3.3", NUM),

    ("Quadratic Residues", "列出模素数下的平方和根", "遍历小整数|平方取余|按余数分组",
     "若有整数 x 满足 x²≡a，就说 a 在这个模数下有平方根。把小素数下所有 x 的平方归类，能直观看出哪些数能开方。",
     "在模 13 下，4² 与 9² 都余 3。两根相加等于 13，因为 9 和 −4 同余。零只有一个根，空列表表示没有根。",
     "依次试 a=0、2、3，比较三个输出。完整列表只适合小模数，大数先用下一节的判据。",
     '''
p, a = 13, 3
roots = {}
for x in range(p):
    roots.setdefault(x*x % p, []).append(x)
print("能开方的余数", sorted(roots))
print("对应的根", roots.get(a % p, []))
''', "3.3", NUM),

    ("Legendre Symbol", "不用开方也能判断是否有根", "规约输入|计算欧拉判据|解释符号",
     "对奇素数 p，计算 a 的 (p−1)/2 次方并模 p。结果 1 表示非零平方，0 表示 a 是 p 的倍数，p−1 则代表符号 −1，说明没有平方根。",
     "模 13 时会看到 12，它与 −1 同余。符号只回答根是否存在，不给出根的大小。列表里的三个输入分别演示三种情况。",
     "把 a 列表换成 4、9、16。它们都是真正的平方，符号应相同。指数用 // 保证类型仍是整数。",
     '''
p = 13
for a in [0, 3, 2]:
    r = pow(a, (p - 1)//2, p)
    symbol = -1 if r == p-1 else r
    print("输入", a, "余数", r, "符号", symbol)
''', "3.3", NUM),

    ("Modular Square Root", "逐轮求模平方根", "拆分 p−1|找非平方|修正候选根",
     "普通开方不能处理取余后的数。Tonelli–Shanks 算法把 p−1 拆成奇数 q 乘 2 的 m 次方，用一个非平方数构造修正因子。示例固定使用奇素数 41。",
     "循环保持 x²≡a×t。每轮找到让 t 连续平方后变为 1 的最小次数 i，把 m 缩小到 i，同时更新根 x 和偏差 t。t=1 时将两根平方验算。",
     "把 a 改成 0 或 3，观察提前返回。若 p 除以 4 余 3，非零平方还可直接用 pow(a,(p+1)//4,p) 求一根。",
     '''
def roots(a, p):
    a %= p
    if a == 0:
        return [0]
    if pow(a, (p-1)//2, p) != 1:
        return []
    q, m = p-1, 0
    while q % 2 == 0:
        q, m = q//2, m+1
    z = next(i for i in range(2, p) if pow(i, (p-1)//2, p) == p-1)
    c, t, x = pow(z, q, p), pow(a, q, p), pow(a, (q+1)//2, p)
    print("奇数部分", q, "次数", m, "非平方", z)
    while t != 1:
        i = next(j for j in range(1, m) if pow(t, 2**j, p) == 1)
        b = pow(c, 2**(m-i-1), p)
        c, m = b*b % p, i
        x, t = x*b % p, t*c % p
        print("候选根", x, "偏差", t, "次数", m)
    return sorted([x, p-x])

a, p = 5, 41
values = roots(a, p)
print("根", values, "回查", [v*v % p for v in values])
''', "3.3", NUM),

    ("Chinese Remainder Theorem", "把多条余数条件拼回一个数", "计算总模数|构造选择项|逐条回查",
     "中国剩余定理能合并两两互素的模数。总模数 M 除以当前模数 m 得到 N，它是其他模数的倍数。再乘 N 在模 m 下的逆元，就得到只对当前条件贡献 1 的选择项。",
     "每项乘上对应余数再求和，最后对 M 取余。回查列表须按原顺序得到 1、2、3。所有解都能写成最小非负解加 M 的整数倍。",
     "将最后一条换成余 4，确认其他两条依旧成立。模数不互素时，这个逆元公式可能不存在。",
     '''
from math import prod
pairs = [(1, 3), (2, 5), (3, 7)]
M = prod(m for r, m in pairs)
total = 0
for r, m in pairs:
    N = M // m
    weight = N * pow(N, -1, m)
    print("模数", m, "选择项", weight)
    total += r * weight
x = total % M
print("合并", x, "周期", M)
print("回查", [x % m for r, m in pairs])
''', "3.3", NUM),

    ("Adrien's Signs", "从平方剩余观察正负号", "选择小素数|映射正负|读回位串",
     "23 除以 4 余 3，因而 −1 在模 23 下没有平方根。任意非零平方数取负后会落入另一类。用两类分别表示 0 和 1，就能看见符号泄露的信息。",
     "样本先把 2、3、4、5 平方，再按符号取正或负。对每项使用欧拉判据，余 1 读作 0，余 p−1 读作 1。位序和映射约定都要保留。",
     "改用 p=13。此时 −1 本身就是平方，正负两类合并，原来的判别方法失效。非零条件同样重要。",
     '''
p = 23
signs = [1, -1, -1, 1]
data = [s*x*x % p for x, s in enumerate(signs, 2)]
labels = [pow(v, (p-1)//2, p) for v in data]
print("样本", data, "判据", labels)
print("读回", "".join("0" if z == 1 else "1" for z in labels))
''', "3.3", NUM),

    ("Modular Binomials", "对齐二项式的幂并消元", "统一次数|消去同一项|检查公因数",
     "设 n=pq。展开 (ap+bq) 的正整数次幂，所有混合项都含 pq，在模 n 下变成 0。让两条式子的指数都达到 6，就能比较剩下的纯幂。",
     "小样本两式是 (2p+q)² 和 (3p+q)³。分别再取三次方和平方，两式都有 q⁶。相减后只剩 p⁶ 的倍数，和 n 的最大公因数能检验这一点。",
     "把第二个 3*p 改为 2*p。两式完全抵消时会得到 n 自身，说明这组关系没有区分力。",
     '''
from math import gcd
p, q = 7, 13
n = p*q
a = pow(2*p + q, 2, n)
b = pow(3*p + q, 3, n)
left, right = pow(a, 3, n), pow(b, 2, n)
print("对齐后", left, right)
print("差对 p 取余", (left-right) % p)
print("公因数", gcd(left-right, n))
''', "3.3", NUM),
]
