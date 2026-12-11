from ..registry import TRACE_ITEMS, ToolError
from ..util import parse_int
from .nt import invert

class Curve:
    def __init__(self, a, b, p):
        if p <= 3:
            raise ToolError("短 Weierstrass 曲线要求 p 大于 3")
        if (4 * a ** 3 + 27 * b ** 2) % p == 0:
            raise ToolError("4a³ + 27b² ≡ 0 (mod p)，这不是一条光滑的椭圆曲线")
        self.a, self.b, self.p = a % p, b % p, p

    def on_curve(self, P):
        if P is None:
            return True
        x, y = P
        return (y * y - x ** 3 - self.a * x - self.b) % self.p == 0

    def neg(self, P):
        return None if P is None else (P[0] % self.p, -P[1] % self.p)

    def add(self, P, Q):
        p = self.p
        if P is None:
            return None if Q is None else (Q[0] % p, Q[1] % p)
        if Q is None:
            return (P[0] % p, P[1] % p)
        dx = (Q[0] - P[0]) % p
        if dx == 0:
            if (P[1] + Q[1]) % p == 0:
                return None
            lam = (3 * P[0] * P[0] + self.a) * invert(2 * P[1], p) % p      # 切线斜率
        else:
            lam = (Q[1] - P[1]) * invert(dx, p) % p                         # 割线斜率
        x = (lam * lam - P[0] - Q[0]) % p
        return x, (lam * (P[0] - x) - P[1]) % p

    def mul(self, k, P, *, step=None):
        if k < 0:
            negative = self.neg(P)
            if step:
                step("处理负标量", "k·P = |k|·(−P)", k=k, P=P, negative_P=negative)
            return self.mul(-k, negative, step=step)
        R = None
        index = 0
        while k:                                                            # 倍加法（double-and-add）
            bit = k & 1
            if bit:
                R = self.add(R, P)
            doubled = self.add(P, P)
            if step and index < TRACE_ITEMS:
                step("处理标量位 %d" % index, "低位为 1 时 R ← R + P，随后令 P ← P + P 并右移标量",
                     k=k, bit=bit, P=P, R=R, next_P=doubled)
                index += 1
            P = doubled
            k >>= 1
        return R

def parse_point(s, name):
    nums = [x for x in s.replace("(", " ").replace(")", " ").replace(",", " ").split() if x]
    if not nums:
        return None
    if len(nums) != 2:
        raise ToolError("%s 应写成 x, y 两个数" % name)
    return parse_int(nums[0], name + " 的 x"), parse_int(nums[1], name + " 的 y")
