"""Small textbook examples. Protocol sections check local parameters and negotiation records."""

RSA, NUM = "modern.rsalab", "modern.numtheory"
rows = [
    ("Modular Exponentiation", "把大指数拆成平方与乘法", "写出指数位|按位平方|对照模幂",
     "先看指数的二进制表示。处理下一位时，已有指数先乘 2，所以当前结果要平方。若新位是 1，再乘一次底数。每次都能取余，避免构造巨大的幂。",
     "指数 13 写成 1101。各前缀分别代表 1、3、6、13，打印的值就是底数对应次幂的余数。最后用三参数 pow 复核。",
     "把指数改成 8，比较为 0 的位是否执行了额外乘法。Python 中乘方写成 **，^ 表示异或。",
     '''
a, e, n = 6, 13, 29
result, prefix = 1, 0
for bit in bin(e)[2:]:
    result = result*result % n
    if bit == "1":
        result = result*a % n
    prefix = 2*prefix + int(bit)
    print("位", bit, "指数", prefix, "值", result)
print("对照", pow(a, e, n))
''', "3.3", NUM),

    ("Public Keys", "从两个素数构造 RSA 公钥", "相乘得到 n|检查消息范围|计算密文",
     "RSA 公钥包含模数 n 和公开指数 e。本组教学数字固定为 p=29、q=41、e=17，便于把接下来几节串起来。先用大端序把一个字母读成非负整数 m。",
     "模数 1189 限定 m 的范围是 0 到 1188。K 的数值是 75，算 m 的 e 次方模 n 得 626。真实加密要使用标准填充方案，例如 RSA-OAEP。",
     "把 K 改为 OK。两个字节组成的整数已经超过模数，程序会提示范围问题。直接取余会丢失信息。",
     '''
p, q, e = 29, 41, 17
n = p*q
m = int.from_bytes(b"K", "big")
if not 0 <= m < n:
    raise ValueError("消息超出模数范围")
print("公钥", (n, e), "消息整数", m)
print("密文", pow(m, e, n))
''', "3.3", RSA),

    ("Euler's Totient", "数一数有多少个可逆元素", "列出范围|筛选互素|验证乘积",
     "欧拉函数 φ(n) 计算 1 到 n 中与 n 互素的整数个数。两个不同素数相乘时，删去 p 和 q 的倍数并补回重复删除的一项，就得到 (p−1)(q−1)。",
     "分别用逐个计数和公式计算 29×41 的欧拉函数。结果都是 1120。这是下一节对指数求逆时使用的模数。",
     "把 q 设成和 p 一样。对 p² 应写 p×(p−1)，不同素数的公式不再成立。逐个计数只用于小数验算。",
     '''
from math import gcd
p, q = 29, 41
n = p*q
count = sum(gcd(i, n) == 1 for i in range(1, n+1))
print("计数", count, "公式", (p-1)*(q-1))
print("相等", count == (p-1)*(q-1))
''', "3.3", NUM),

    ("Private Keys", "从已知素数算出私有指数", "算 φ|检查互素|求 d 并回代",
     "取 d 使 e×d 比 1 多出 φ(n) 的整数倍。这样先做 e 次幂再做 d 次幂就能还原代表消息的整数。求逆前必须确认公开指数与 φ 互素。",
     "17 的模 1120 逆元是 593。乘积 10081 恰好是 9×1120+1。注意求逆时用 φ，处理消息时用 n。",
     "把 e 换成 7，检查最大公因数。与 φ 有公共因子的指数无法用这个公式求逆。",
     '''
from math import gcd
p, q, e = 29, 41, 17
phi = (p-1)*(q-1)
g = gcd(e, phi)
print("phi", phi, "最大公因数", g)
if g == 1:
    d = pow(e, -1, phi)
    print("d", d, "商与余数", divmod(e*d, phi))
else:
    print("需要重新选 e")
''', "3.3", RSA),

    ("RSA Decryption", "把 RSA 密文还原成字节", "核对参数|计算私钥幂|按长度解码",
     "这里已知私有指数 d。把前面得到的密文整数 c 做 d 次模幂，得到明文整数。将它按约定字节序写回字节，再尝试读取文字。",
     "626 经运算得到 75，十六进制为 4b，对应字母 K。再用公开指数 17 加密一次，结果应回到 626。这里仅演示单个裸整数。",
     "将输出宽度从 1 改为 2，比较前导零。真实 RSA 消息要按协议检查填充，不能把任意解密结果直接视作文字。",
     '''
n, e, d, c = 1189, 17, 593, 626
m = pow(c, d, n)
data = m.to_bytes(1, "big")
print("明文整数", m, "字节", data.hex(), "文字", data.decode())
print("重算密文", pow(m, e, n))
''', "3.3", RSA),

    ("RSA Signatures", "分清签名和验证的方向", "消息摘要|私钥签名|公钥验证",
     "演示中发送者先把消息摘要映射到一个很小的整数，再用 d 做模幂。接收者拿到消息和签名，用 e 做模幂，并与独立计算的消息代表值比较。",
     "两次验证共用同一签名，第二次换了消息。输出先给出收到的代表值，再给出重算值。签名用来验证来源和内容，不隐藏消息。",
     "给消息加一个空格再次核对。这里只保留很小的摘要余数，容易碰撞，真实签名请用成熟密码库实现的 RSA-PSS。",
     '''
from hashlib import sha256
n, e, d = 1189, 17, 593
def representative(data):
    return int.from_bytes(sha256(data).digest(), "big") % n

sig = pow(representative(b"note"), d, n)
print("教学签名", sig)
for data in [b"note", b"note!"]:
    got = pow(sig, e, n)
    want = representative(data)
    print(data, got, want, got == want)
''', "3.3", RSA),

    ("Factoring", "用小整数理解除数配对", "确定上界|试除小数|相乘验证",
     "合数 n 若能写成 a×b，且 a 不大于 b，那么 a 不超过 n 的平方根。试除时只需找较小的一边。这里用 437 展示简单方法的工作量。",
     "isqrt 返回不超过平方根的最大整数，range 的右端不包含在内，所以加 1。找到第一个因子后用整除求另一个因子，最后乘回来。",
     "将 n 改为 49，检查能否试到 7。这个方法只适合很小的课堂整数，规模增大时试除次数迅速上升。",
     '''
from math import isqrt
n = 437
print("上界", isqrt(n))
for a in range(2, isqrt(n)+1):
    if n % a == 0:
        b = n // a
        print("因子", a, b, "核对", a*b == n)
        break
else:
    print("未发现非平凡因子")
''', "3.3", NUM),

    ("Monoprime", "辨认素数模数的特殊情况", "确认素数|改用 p−1|验证可逆",
     "若教学模数本身就是素数 p，1 到 p−1 里的数全部与它互素，欧拉函数直接是 p−1。此时仅凭公开的 p 就知道指数周期，无法提供常规 RSA 的安全性。",
     "示例明确给定素数 43。指数 5 在模 42 下可逆，取逆后便能将教学整数还原。对合数使用同一周期会出错。",
     "将 e 改成 6，观察指数逆元的前提。素数适用于很多有限域算法，但不适合作为 RSA 的完整模数。",
     '''
from math import gcd
p, e, m = 43, 5, 9
phi = p-1
print("周期", phi, "公因数", gcd(phi, e))
if gcd(phi, e) == 1:
    d = pow(e, -1, phi)
    c = pow(m, e, p)
    print("d", d, "密文", c, "还原", pow(c, d, p))
''', "3.3", RSA),

    ("Manyprime", "组合多个不同素数的欧拉函数", "核对因子|累计乘积|回代消息",
     "已知 n 的因子是互不相同的素数时，φ(n) 是各个 p−1 的乘积。列表中每新增一个不同素数，就要同时更新模数和欧拉函数。",
     "循环打印每加入一个素数后的 n 和 φ。对最终 φ 求 7 的逆元，再对消息做一次往返。列表中的因子均已事先确认为素数。",
     "将 13 换成 11。重复素因子需要素数幂的公式，程序会提示。多加入几个很小的素数并不能保证安全。",
     '''
primes = [5, 11, 13]
if len(set(primes)) != len(primes):
    raise ValueError("本例要求各素因子互异")
n = phi = 1
for p in primes:
    n *= p
    phi *= p-1
    print("加入", p, "模数", n, "phi", phi)
e, m = 7, 42
d = pow(e, -1, phi)
print("d", d, "还原", pow(pow(m, e, n), d, n))
''', "3.3", RSA),

    ("Salty", "识别指数为 1 的恒等映射", "限定范围|比较两个指数|逐项检查",
     "当 e=1 时，m 的一次方就是 m。只要 m 已在 0 到 n−1 之间，取余也不会改变它。即使模数很大，整个变换仍会原样输出。",
     "并排观察两组数。第一组所有输入都不变，第二组可能恰好保留个别特殊值，因此只测 0 或 1 不足以判断行为。",
     "加入 0 和 1 再看。检查公钥参数时应拒绝指数 1，生产系统使用规范允许的参数和加密填充。",
     '''
n = 1189
messages = [2, 7, 19, 75]
for e in [1, 17]:
    values = [pow(m, e, n) for m in messages]
    print("指数", e, "输出", values)
    print("全部不变", values == messages)
''', "3.3", RSA),

    ("Modulus Inutilis", "判断乘方后是否真的取了余", "计算立方|比较模数|核查整数根",
     "小消息直接做三次幂，若 m³ 小于模数 n，那么 c 与普通整数 m³ 完全相同。此时可以用整数立方根解释结果。这里固定使用几个很小的课堂数字。",
     "先看除法的商是否为零。接着找不超过密文的最大完整立方，只有立方等于密文时才叫精确根。发生回绕后不能照此推断原值。",
     "比较 10 与 11 的立方，找到开始回绕的位置。真实加密应使用经过审查的随机化填充，例如 OAEP。",
     '''
n = 1189
for m in [7, 10, 11]:
    q, c = divmod(m**3, n)
    root = 0
    while (root+1)**3 <= c:
        root += 1
    print("输入", m, "商", q, "密文", c)
    print("整数根", root, "精确", root**3 == c)
''', "3.3", RSA),

    ("Working with Fields", "在有限域中做除法", "定义非零元素|列出乘法逆元|验证除法",
     "在素数 p 下，0 到 p−1 构成一个有限域。每个非零元素都有唯一的乘法逆元，除以它等于乘上逆元。零永远没有乘法逆元。",
     "用模 11 的逆元表看 3 与 4 如何配对。7 除以 3 得到 6，因为 6×3 对 11 取余回到 7。普通的小数除法无法表达这个结果。",
     "将分母设为 0，字典里找不到这一项。若把 p 换成合数，某些非零元素也会失去逆元。",
     '''
p = 11
inv = {a: pow(a, -1, p) for a in range(1, p)}
print("逆元表", inv)
a, b = 7, 3
x = a*inv[b] % p
print("商", x, "乘回", x*b % p)
''', "3.3", NUM),

    ("Generators of Groups", "验证一个数能否生成整个乘法群", "从 1 开始|连续乘 g|记录回到 1 的次数",
     "模素数 p 的非零元素在乘法下组成大小为 p−1 的群。一个元素 g 连乘多少次首次回到 1，这个次数叫作它的阶。阶等于 p−1 时，它能生成整个群。",
     "模 23 时，2 只产生 11 个不同元素，5 能走完 22 个。这里讨论整个乘法群，协议也可以特意使用经过验证的大素数阶子群。",
     "把 g 换成 1 或 22，看看周期如何缩短。逐次列举只适合小群，不能靠尝试所有幂来检查实际的大参数。",
     '''
p = 23
for g in [2, 5]:
    x, powers = 1, []
    for i in range(1, p):
        x = x*g % p
        powers.append(x)
        if x == 1:
            break
    print(g, powers)
    print("阶", len(powers), "生成整个群", len(powers) == p-1)
''', "3.3", NUM),

    ("Computing Public Values", "生成双方的 DH 公开值", "约定 p 和 g|各选私有指数|计算 A 和 B",
     "Diffie–Hellman 简称 DH。双方共享素数 p 和底数 g，甲保留 a，乙保留 b。甲公布 A=gᵃ mod p，乙公布 B=gᵇ mod p。",
     "本组使用 23 和 5。对比逐次相乘与 pow 的结果，甲的公开值为 4，乙为 11。区分大小写，公开值不是私有指数。",
     "只改变 a，观察 A 改变而 B 不变。这里为了能手算而使用很小的数字，实际密钥交换要由成熟协议完成。",
     '''
p, g = 23, 5
a, b = 4, 9
A, B = pow(g, a, p), pow(g, b, p)
print("A", A, "B", B)
x = 1
for i in range(a):
    x = x*g % p
    print("第", i+1, "次乘法", x)
print("核对甲", x == A)
''', "3.3", NUM),

    ("Computing Shared Secrets", "从两侧验证 DH 共享值", "交换公开值|各自做模幂|比较三种算法",
     "甲对收到的 B 做 a 次幂，乙对收到的 A 做 b 次幂。因为 (gᵇ)ᵃ 与 (gᵃ)ᵇ 都等于 g 的 ab 次方，两边不需要互相传递私有指数。",
     "左侧、右侧、直接计算三个值都应是 13。相同的共享值只说明运算一致，协议还需认证对方身份，防止公开值被替换。",
     "把左侧误写为 pow(A,a,p)，看看是否仍然相等。确保每一侧使用对方的公开值和自己的私有指数。",
     '''
p, g, a, b = 23, 5, 4, 9
A, B = pow(g, a, p), pow(g, b, p)
left = pow(B, a, p)
right = pow(A, b, p)
direct = pow(g, a*b, p)
print("甲", left, "乙", right, "直接计算", direct)
print("一致", left == right == direct)
''', "3.3", NUM),

    ("Deriving Symmetric Keys", "把共享整数变成会话密钥", "约定字节表示|提取伪随机值|按用途扩展",
     "共享整数要先按协议转成字节。十进制字符串 13 和数值 13 的二进制字节不同。示例采用固定两字节大端表示，再演示 HKDF-SHA256 的提取和单块扩展。",
     "第一轮 HMAC 用盐提取中间值。第二轮输入用途标签和序号 01，截取 16 字节。相同输入与标签会派生相同结果，换用途后输出改变。",
     "将 ikm 换成 str(shared).encode()，比较第一行。使用现有协议时必须严格遵循它的编码、哈希与截断约定。短教学整数没有实际安全性。",
     '''
import hmac
shared = 13
ikm = shared.to_bytes(2, "big")
print("整数编码", ikm.hex(), "文字编码", str(shared).encode().hex())
prk = hmac.digest(b"demo salt", ikm, "sha256")
for label in (b"send", b"receive", b"send"):
    block = hmac.digest(prk, label + bytes([1]), "sha256")
    print(label, block[:16].hex())
''', "3.3", "hash.hmac"),

    ("Parameter Injection", "拒绝不合规的密钥交换参数", "核对约定组|检查公开值范围|验证子群",
     "如果未经核验就接受对方提供的参数，计算可能落在过小的集合里。接收端先固定可信组，再检查收到的元素是否属于预期子群。样本组 p=23、g=2、阶 q=11。",
     "公开值 4 通过。1 虽然满足幂等于 1，却是应排除的单位元。5 不在目标子群中。换掉约定的生成元也应拒绝。所有记录都是本地数字。",
     "增加一条公开值为 8 的记录。通过数学检查仍不能证明身份，实际握手还要认证完整参数和通信双方。",
     '''
trusted = (23, 2, 11)
for p, g, y in [(23, 2, 4), (23, 2, 1), (23, 2, 5), (23, 3, 4)]:
    same = (p, g) == trusted[:2]
    valid = same and 2 <= y <= p-2 and pow(y, trusted[2], p) == 1
    print("组", (p, g), "公开值", y, "接受" if valid else "拒绝")
''', "3.3", NUM),

    ("Export-grade", "检查协商记录是否发生降级", "核对提议|检查安全策略|核验协商记录",
     "兼容旧系统时，双方可能还认识过时的弱参数。接收端必须有本地最低要求，不能因为对方选择了较弱的选项就自动接受。这里用离线标签模拟协商记录。",
     "先核对选择是否出现在原提议中，再检查本地许可列表和握手认证状态。三者都满足才接受。布尔值假设由协议库提供，本例不实现网络握手。",
     "给记录加入一个从未提议的选项。就算认证状态标成真也应拒绝。协议中的选项清单和最终选择都应受到认证保护。",
     '''
offered = ["group-A", "legacy-small"]
allowed = {"group-A"}
records = [("group-A", True), ("legacy-small", True), ("group-A", False)]
for group, authenticated in records:
    checks = [group in offered, group in allowed, authenticated]
    print(group, checks, "接受" if all(checks) else "拒绝")
''', "3.3", "hash.hmac"),
]
