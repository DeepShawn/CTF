import math

import random

from ..registry import TRACE_ITEMS, ToolError, field, text_input, tool

from ..util import fields, i2b, parse_int, show

def egcd(a, b, *, step=None):
    """扩展欧几里得：返回 (g, x, y)，满足 a*x + b*y = g = gcd(a, b)。用循环实现，大数也不会递归过深。"""
    x0, y0, x1, y1 = 1, 0, 0, 1
    turn = 0
    while b:
        q, a, b = a // b, b, a % b
        x0, x1 = x1, x0 - q * x1
        y0, y1 = y1, y0 - q * y1
        if step and turn < TRACE_ITEMS:
            turn += 1
            step("带余除法 %d" % turn, "q = a // b，(a, b) ← (b, a mod b)，同步更新 Bézout 系数",
                 q=q, a=a, b=b, x=x0, y=y0)
    return (-a, -x0, -y0) if a < 0 else (a, x0, y0)

def invert(a, m, *, step=None):
    if m < 1:
        raise ToolError("模数必须为正整数")
    g, x, _ = egcd(a % m, m, step=step)
    if g != 1:
        raise ToolError("%s 与 %s 不互素（最大公因数为 %s），没有模逆" % (short(a), short(m), short(g)))
    return x % m

def _power_steps(base, exp, modulus, step):
    base, acc = base % modulus, 1 % modulus
    for index in range(TRACE_ITEMS):
        if exp == 0:
            break
        bit = exp & 1
        if bit:
            acc = acc * base % modulus
        next_base = base * base % modulus
        step("处理指数位 %d" % index, "低位为 1 时累乘，随后平方并右移指数",
             exp=exp, bit=bit, base=base, acc=acc, next_base=next_base)
        base, exp = next_base, exp >> 1
    if exp:
        remainder = pow(base, exp, modulus)
        acc = acc * remainder % modulus
        step("合并其余指数位", "acc = acc × pow(base, exp, modulus) mod modulus", base=base, exp=exp, remainder=remainder, acc=acc)
    return acc

def crt(remainders, moduli):
    """中国剩余定理：求 x ≡ r_i (mod m_i)。模数不必两两互素，但需要相容。返回 (x, M)。"""
    remainders, moduli = tuple(remainders), tuple(moduli)
    if len(remainders) != len(moduli):
        raise ToolError("余数和模数必须一一配对")
    x, m = 0, 1
    for r, mi in zip(remainders, moduli):
        if mi < 1:
            raise ToolError("模数必须为正整数")
        g, p, _ = egcd(m, mi)
        if (r - x) % g:
            raise ToolError("同余方程组无解：模数 %s 与 %s 不互素且余数不相容" % (short(m), short(mi)))
        lcm = m // g * mi
        x = (x + (r - x) // g * p % (mi // g) * m) % lcm
        m = lcm
    return x, m

def iroot(x, k):
    """整数 k 次方根，返回 (根, 是否恰好开尽)。用牛顿迭代，几千位的大数也很快。"""
    if k < 1:
        raise ToolError("开方次数必须为正整数")
    if x < 0:
        raise ToolError("不能对负数开方")
    if x < 2:
        return x, True
    r = 1 << ((x.bit_length() + k - 1) // k)
    while True:
        y = ((k - 1) * r + x // r ** (k - 1)) // k
        if y >= r:
            break
        r = y
    while r ** k > x:
        r -= 1
    while (r + 1) ** k <= x:
        r += 1
    return r, r ** k == x

SMALL_PRIMES = [p for p in range(2, 1000) if all(p % d for d in range(2, int(p ** 0.5) + 1))]

def is_prime(n, rounds=32):
    """Miller-Rabin 素性检测。对 2^64 以下的数用固定底数，结果是确定的。"""
    if n < 2:
        return False
    for p in SMALL_PRIMES:
        if n % p == 0:
            return n == p
    d, s = n - 1, 0
    while d % 2 == 0:
        d //= 2
        s += 1
    bases = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37] if n < 3317044064679887385961981 else \
        [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37] + [random.randrange(2, n - 1) for _ in range(rounds)]
    for a in bases:
        x = pow(a, d, n)
        if x in (1, n - 1):
            continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1:
                break
        else:
            return False
    return True

def short(n, width=60):
    s = str(n)
    return s if len(s) <= width else "%s…%s（%d 位）" % (s[:20], s[-20:], len(s))
