"""AES and mode examples reuse the exact pure-Python block primitive shipped in CTFKit."""

import ast
import inspect
from pathlib import Path


from examples.ctfkit_examples.crypto import derive_test_key


def aes_source():
    # Include only the AES definitions in standalone scripts, without a ctfkit import.
    path = Path(__file__).resolve().parents[2] / "core/ctfkit/crypto/ciphers.py"
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source).body
    first = next(n for n in tree if isinstance(n, ast.Assign) and n.targets[0].id == "SBOX")
    last = next(n for n in tree if isinstance(n, ast.ClassDef) and n.name == "AES")
    return "\n".join(source.splitlines()[first.lineno-1:last.end_lineno])


AES = aes_source()
BLOCK = "modern.block"
rows = [
    ("Keyed Permutations", "为什么分组加密必须可逆", "列出输入|按密钥置换|建立反查表",
     "固定密钥后，每个输入块应映到一个不同的输出块，才能唯一解密。先把分组缩小到 3 位，只有 8 种可能。这里用异或再加一模拟一个置换。",
     "表的下标是输入，表项是输出。反表把输入输出调换。检查是否有 8 个不同输出，再看输入 3 能否原样回来。真实 AES 的分组是 128 位。",
     "把生成表的表达式换成 (2*x) % 8。只有四种结果，反表会覆盖旧值，不能唯一恢复原输入。",
     '''
key = 5
table = [((x ^ key) + 1) % 8 for x in range(8)]
inverse = {y: x for x, y in enumerate(table)}
print("置换表", table, "不同输出", len(inverse))
print("往返", 3, table[3], inverse[table[3]])
''', "3.2", "modern.feistel"),

    ("Resisting Bruteforce", "估算密钥空间的增长", "确定位数|计算组合数|换算时间",
     "每多一位独立随机比特，可能值数量翻倍。若每个密钥等可能，按固定顺序不重复地尝试，平均在第 (N+1)/2 次遇到它。这里只计算量级。",
     "假设每秒能检查十亿次，把平均次数除以速率，再除以每年的秒数。科学计数法里的 e+12 代表乘以 10 的 12 次方。这个假设速率没有测量含义。",
     "把 128 换成 129，比较平均年数。AES 固定使用 128 位分组，密钥长度另有 128、192、256 位三种选择。",
     '''
rate = 10**9
for bits in [32, 64, 128, 192, 256]:
    count = 2**bits
    years = (count+1) / (2*rate*365.25*86400)
    print(bits, "位", count, "种", f"{years:.3e} 年")
''', "3.2", "misc.budget"),

    ("Structure of AES", "按列排出 AES 状态矩阵", "读取 16 字节|按列填入|按列读回",
     "AES 每次处理 16 字节。将它们看作四行四列的状态，最先到来的四字节填第一列。行号 r 和列号 c 都从 0 开始，对应原下标 r+4c。",
     "第一行应为 0、4、8、12。遍历时外层列、内层行，才能读回最初的 16 字节。矩阵方向错了，后面的行移位也会错。",
     "把下标换成 4*r+c，观察回查结果。只改变显示布局时也要相应改变读回的顺序。",
     '''
block = bytes(range(16))
state = [[block[r+4*c] for c in range(4)] for r in range(4)]
for row in state:
    print(row)
back = bytes(state[r][c] for c in range(4) for r in range(4))
print("按列还原", back == block)
''', "3.2", BLOCK),

    ("Round Keys", "用轮密钥逐字节异或", "展开主密钥|选取一轮|异或还原",
     "AES-128 由 16 字节主密钥展开出 11 组轮密钥，编号 0 到 10。AddRoundKey 就是状态与当前轮密钥按相同位置逐字节异或，每个字节各用一次。",
     "打印第 1 轮密钥和混合状态。再次使用同一轮密钥异或就能撤销这一步，但还没有撤销该轮的其他变换。",
     "把轮号换成 0 或 10，对比首字节和回查。始终检查两个输入等长，否则 zip 会在较短处结束。",
     '''
key = bytes(range(16))
keys = aes_expand_key(key)
state = bytes([0x41]*16)
round_key = keys[1]
out = bytes(a ^ b for a, b in zip(state, round_key))
print("组数", len(keys), "本轮", bytes(round_key).hex())
print("混合后", out.hex())
print("撤销", bytes(a ^ b for a, b in zip(out, round_key)) == state)
''', "3.2", BLOCK, AES),

    ("Confusion through Substitution", "用 S 盒和逆 S 盒替换字节", "定位字节|查替换表|查逆表",
     "SubBytes 用同一张含 256 项的表替换每个字节。看 16×16 表时，高四位是行，低四位是列。非线性替换使输入与输出之间的关系更复杂。",
     "53 是十六进制数，行号为 5，列号为 3。查表得到 ed，再用逆表查 ed 应得到 53。字节在状态中的位置没有移动。",
     "将输入换成 00 00 ff。两个相同输入得到相同替换值。区分「查逆表」和「把表倒序」这两件事。",
     '''
data = bytes.fromhex("53 00 7c")
for x in data:
    y = SBOX[x]
    print(f"{x:02x} 行{x>>4} 列{x&15} → {y:02x} → {INV_SBOX[y]:02x}")
print("不同表项", len(set(SBOX)))
''', "3.2", BLOCK, AES),

    ("Diffusion through Permutation", "跟踪一个差异如何扩散", "设置差异|移动各行|混合各列",
     "ShiftRows 把第 r 行循环左移 r 格，让原来同一列的字节进入不同列。MixColumns 再把一整列四字节线性组合，每个输出都依赖同列多个输入。",
     "用非零字节的位置模拟两份状态的差异。第一次行移位只换位置，列混合使一处扩到四处。再做一轮这两个步骤后，差异可到达 16 处。",
     "把初始非零位置从 1 换成 0，观察第一行不移动。这里专门隔离两个扩散步骤，完整 AES 还包含替换和轮密钥。",
     '''
state = [0]*16
state[1] = 1
for i in (1, 2):
    shifted = _shift_rows(state)
    state = _mix_columns(shifted)
    print("第", i, "次移位", [j for j,b in enumerate(shifted) if b])
    print("混合后", [j for j,b in enumerate(state) if b])
''', "3.2", BLOCK, AES),

    ("Bringing It All Together", "跑完 AES-128 的十轮和逆过程", "初始轮密钥|十轮变换|逆序解密",
     "先加第 0 组轮密钥。第 1 至 9 轮依次做字节替换、行移位、列混合、轮密钥加。第 10 轮省略列混合。解密时用相反顺序的轮密钥配合逆变换。",
     "用公开的 FIPS 197 测试向量做独立核验。每一行是当前状态的 16 字节，最终密文应以 69c4 开头。最后两项分别检查标准密文和解密结果。",
     "把输入第一个字节 00 改成 01。标准向量检查会变成 False，解密回查仍为 True。能往返本身不足以保证实现符合标准。",
     '''
def show(name, algorithm, **values):
    print(name, values["state"].hex())

aes = AES(bytes(range(16)))
data = bytes.fromhex("00112233445566778899aabbccddeeff")
cipher = aes.encrypt_block(data, step=show)
expected = "69c4e0d86a7b0430d8cdb78070b4c55a"
print("标准向量", cipher.hex() == expected)
print("解密还原", aes.decrypt_block(cipher) == data)
''', "3.2", BLOCK, AES),

    ("Modes of Operation Starter", "用已知密钥还原一个完整分组", "填充到 16 字节|单块往返|检查并移除填充",
     "AES 原语只读固定大小的分组。先把一小段文字按 UTF-8 编码，再用 PKCS#7 补齐。若还缺 n 字节，就填 n 个值为 n 的字节。这里刻意只演示一个独立分组。",
     "先看原字节数和填充长度，再看密文的十六进制。解密后先检查末字节范围和整段填充值，最后才把剩余内容解释为文本。实际消息应使用带认证的模式。",
     "将文字换成两个汉字再算，按编码后的字节数计算长度。恰好满 16 字节还需要额外一块填充，超出本例的一块范围。",
     '''
raw = "hello".encode()
assert len(raw) < 16
n = 16 - len(raw)
padded = raw + bytes([n])*n
aes = AES(bytes(range(16)))
cipher = aes.encrypt_block(padded)
print("原长", len(raw), "填充", n, "密文", cipher.hex())
back = aes.decrypt_block(cipher)
k = back[-1]
if not (1 <= k <= 16 and back[-k:] == bytes([k])*k):
    raise ValueError("填充不匹配")
print("读回", back[:-k].decode())
''', "3.2", "modern.padding", AES),

    ("Passwords as Keys", "比较直接摘要与带盐密钥派生", "固定演示输入|改变盐值|比较派生结果",
     "人能记住的短语通常比随机密钥更容易预测。快速摘要即使有 32 字节，也不会让输入凭空增加随机性。密钥派生函数把盐和计算成本一起纳入计算。",
     "同一段教学文字换盐后会得到不同的派生值，用相同参数则可复算。这里只显示前 32 个十六进制字符，即 16 字节。这里用 PBKDF2 和很低的轮数方便离线观察，固定盐与轮数仅用于演示。",
     "将第二个盐改成第一个，比较结果。实际应用须用独立随机盐和经过评估的成本，优先使用成熟的口令派生库。",
     '''
phrase = b"sample classroom text"
print("摘要前缀", hashlib.sha256(phrase).hexdigest()[:12])
for salt in (b"lesson-A", b"lesson-B", b"lesson-A"):
    derived = derive_test_key(phrase, salt, 1000)
    print("盐", salt, "派生值", derived[:32])
''', "3.4", "hash.digest", "import hashlib, hmac\n" + inspect.getsource(derive_test_key)),

    ("ECB Oracle", "检查重复分组泄露的模式", "分成等长块|独立加密|标出相同位置",
     "ECB 对每块使用同一密钥独立加密，所以相同明文块得到相同密文块。把本地加密函数看作只返回结果的黑盒，单看重复位置就能知道部分结构。",
     "构造三块，其中第一块和第三块相同。字典保存每块第一次出现的位置。检测到相等时只能推断两块内容相同，不能从相等关系读出内容。",
     "把第三块的最后一个 A 换成 B。比较密文和重复位置。真实数据没有重复块也不能据此排除 ECB。",
     '''
aes = AES(bytes(range(16)))
data = [b"A"*16, b"B"*16, b"A"*16]
seen = {}
for i, block in enumerate(data):
    value = aes.encrypt_block(block)
    print(i, value.hex())
    if value in seen:
        print("相同位置", seen[value], i)
    seen.setdefault(value, i)
''', "3.2", BLOCK, AES),

    ("ECB CBC WTF", "给 CBC 解密补上前一块", "记录 IV|解密当前块|异或前块",
     "CBC 把前后块连起来。记前一个密文块为 prev，第一块用初始向量 IV 代替。加密前先算 P⊕prev，解密时单独解一块只能得到中间值 D(C)，还要再异或 prev。",
     "两行分别打印中间值和还原文字。每轮最后把当前密文交给下一轮。若错误地把上一个明文当作 prev，第二块就无法还原。",
     "把 IV 临时换成全零，比较第一块的中间值与原文。固定 IV 便于复算，实际 CBC 加密需不可预测的新 IV 并提供认证。",
     '''
def xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))

aes = AES(bytes(range(16)))
prev = bytes(range(16, 32))
for plain in (b"A"*16, b"B"*16):
    block = aes.encrypt_block(xor(plain, prev))
    middle = aes.decrypt_block(block)
    print("中间值", middle.hex())
    print("还原", xor(middle, prev))
    prev = block
''', "3.2", BLOCK, AES),

    ("Flipping Cookie", "在使用数据前检测改动", "绑定 IV 和密文|计算认证标签|比较并拒绝",
     "CBC 解密包含异或，收到的字节若被改动，解出的内容也可能随之改变。保密和防篡改是两个不同目标。这里用离线模拟记录演示接收方怎样先检查完整性。",
     "演示标签同时覆盖固定长度的 IV 和密文。接收方用独立认证密钥重算 HMAC，再用 compare_digest 比较。保持旧标签而改变任一字段都应被拒绝。",
     "给记录追加一个字节再验证。实际系统宜使用成熟的认证加密接口，验证失败就停止，不能继续解析数据。",
     '''
import hmac
key = b"demo authentication key"
iv, block = bytes(16), b"sample block 001"
def tag(iv, data):
    return hmac.digest(key, iv + data, "sha256")

expected = tag(iv, block)
for header, data in [(iv, block), (bytes([1])*16, block), (iv, block+b"!")]:
    ok = hmac.compare_digest(tag(header, data), expected)
    print("接受" if ok else "拒绝")
''', "3.4", "hash.hmac"),

    ("Symmetry", "跟踪 OFB 的反馈与异或", "加密反馈值|生成密钥流|再异或还原",
     "OFB 先加密 IV 得到第一段密钥流，再把这一段送回加密函数生成下一段。明文只参与最后的异或，因此收发两端都使用 AES 的加密方向。",
     "每行先看当前反馈值，再看处理后的字节。最后一段即使不足 16 字节，也只取需要的长度。用相同起点再算一次，异或相消即可还原。",
     "把文字缩短到三个字节，观察输出长度。例中固定 IV 仅为复算，同一密钥不能给两条独立消息复用 IV。",
     '''
aes = AES(bytes(range(16)))
def ofb(data, state):
    result = bytearray()
    for i in range(0, len(data), 16):
        state = aes.encrypt_block(state)
        print("反馈", state.hex())
        result.extend(a ^ b for a, b in zip(data[i:i+16], state))
    return bytes(result)

iv = bytes(range(16, 32))
cipher = ofb(b"one block and a tail", iv)
print("密文", cipher.hex())
print("还原", ofb(cipher, iv))
''', "3.2", BLOCK, AES),

    ("Bean Counter", "检查 CTR 的计数器是否重复", "组装输入块|逐块计数|检查唯一性",
     "CTR 把一次性标识 nonce 与计数器拼成一个分组，再加密得到密钥流。相同密钥下，若输入块重复，生成的那段密钥流也会重复，两个密文异或会抵消它。",
     "这里前 12 字节固定，后 4 字节按大端记录编号。第一组编号正常递增，第二组重复使用 0。程序在再次生成同一段之前报警并停止。",
     "把序列改成 [1, 2, 1]。不相邻的重复也能被发现。实际设计还要确保跨消息、重启后不会重复或回绕。",
     '''
aes = AES(bytes(range(16)))
nonce = b"example-id12"
for counters in ([0, 1, 2], [0, 0, 0]):
    seen = set()
    for n in counters:
        block = nonce + n.to_bytes(4, "big")
        if block in seen:
            print("停止，计数器重复", n)
            break
        seen.add(block)
        print(n, "密钥流前缀", aes.encrypt_block(block).hex()[:12])
''', "3.2", BLOCK, AES),
]
