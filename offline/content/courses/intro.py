"""Characters, byte encodings and XOR."""

rows = [
    ("Finding Flags", "从日志中取出完整标记", "分行|匹配边界|核对原文",
     "一段输出常混着时间和提示。先确定要找的前缀和左右边界，再保留完整匹配。这里约定笔记编号形如 NOTE[四位数字]，方括号在正则表达式里要转义。",
     "finditer 依次返回匹配对象。group(0) 是整个标记，group(1) 只取数字。span 给出左闭右开的区间，原文按这个区间切片可以复核。",
     "把 0312 改成 312 再运行。少了一位就会被跳过。要保留前导零，请一直使用字符串。",
     r'''
import re
log = "start NOTE[0312] / NOTE[7] / done"
for m in re.finditer(r"NOTE\[([0-9]{4})\]", log):
    left, right = m.span()
    print("区间", left, right)
    print("完整标记", log[left:right], "编号", m[1])
''', "0.4", "encoding.ascii"),

    ("Great Snakes", "读懂 Python 的循环和输出", "读列表|逐个变换|连接字符",
     "等号右侧先计算，结果再存进左侧变量。for 让 value 依次取列表里的数。把每个数减一，用 chr 将整数转换成字符，最后用 join 拼成文字。",
     "第一个数 76 减一变成 75，对应 K。输出前几行展示输入、转换后的数和字符，最后一行才是组合结果。缩进决定每轮执行哪些语句。",
     "把最后的 print 缩进到循环里，再运行一次。每轮会输出当时已经拼好的部分。只运行自己读懂的代码。",
     '''
values = [76, 106, 117]
letters = []
for value in values:
    number = value - 1
    letters.append(chr(number))
    print(value, number, letters[-1])
print("".join(letters))
''', "0.4", "encoding.ascii"),

    ("ASCII", "把十进制字符编号读成文字", "确认范围|按 ASCII 解码|编码回查",
     "ASCII 把 0 到 127 映射为字符，其中 32 是空格。列表里的 65 是一个十进制整数，字符串 '65' 却有两个字符，先看输入类型。",
     "bytes 把整数列表装进字节序列，decode 再按 ASCII 解读。中间的空格也占一个字节。重新编码得到原始列表表示没有损失信息。",
     "把 32 换成 45，观察空格如何变成连字符。遇到超过 127 的字节先确认字符编码。",
     '''
numbers = [65, 32, 66]
text = bytes(numbers).decode("ascii")
print("文字", repr(text))
print("逐字符", [(c, ord(c)) for c in text])
print("回查", list(text.encode("ascii")) == numbers)
''', "1.1", "encoding.ascii"),

    ("Hex", "每两位十六进制还原一个字节", "去掉空格|成对转字节|解释编码",
     "十六进制的一位表示 4 个二进制位，因此两位恰好表示一个字节。先把 4f 4b 变为两个字节，再考虑能否读成文本。不要把数字 4 和字母 f 当作两个字节。",
     "4f 等于 4×16+15，也就是 79。fromhex 会忽略字节之间的空格，hex 会把字节重新写成小写十六进制。",
     "改成 e6 b5 b7 再运行，三字节只对应一个汉字。十六进制位数是奇数时要先排查是否漏写前导零。",
     '''
s = "4f 4b"
data = bytes.fromhex(s)
print("十进制", list(data))
print("文字", data.decode("utf-8"))
print("回查", data.hex(" "))
''', "1.1", "encoding.base16"),

    ("Base64", "从十六进制转换到 Base64", "还原字节|重分 6 位组|解码验证",
     "Base64 每次把三个字节的 24 位分成四组，每组 6 位，对应一个可打印字符。输入如果已经写成十六进制，先还原字节，否则编码的是数字和字母本身。",
     "四个字节先组成一个完整的三字节组，剩余一字节用两个等号补齐显示长度。解码后必须回到原始字节，不能只看结果是否可读。",
     "去掉最后的 21，比较等号个数。编码能改变表示方式，读回内容无需密钥。",
     '''
import base64
raw = bytes.fromhex("4b 69 74 21")
encoded = base64.b64encode(raw)
print("字节", raw, "Base64", encoded.decode("ascii"))
back = base64.b64decode(encoded, validate=True)
print("回查", back.hex(), back == raw)
''', "1.1", "encoding.base64"),

    ("Bytes and Big Integers", "整数与大端字节序互转", "记录长度|按大端读数|恢复前导零",
     "把每个字节看成 256 进制的一位。大端表示高位在前，01 02 的数值是 1×256+2。整数本身不记录开头有几个零字节。",
     "bit_length 返回有效位数。加 7 再整除 8，相当于向上取整到整字节。最短表示只有两字节，指定原长度才能恢复开头的 00。",
     "把三处 big 都改成 little，观察数值和回查。读写时字节序必须一致。",
     '''
data = bytes.fromhex("00 01 02")
n = int.from_bytes(data, "big")
width = max(1, (n.bit_length() + 7) // 8)
print("数值", n, "最短表示", n.to_bytes(width, "big").hex())
print("保留长度", n.to_bytes(len(data), "big").hex())
''', "1.1", "encoding.radix"),

    ("XOR Starter", "用同一字节异或两次", "读入字节|逐位比较|再做一次",
     "异或的规则是两个位相同得 0，不同得 1。Python 用 ^ 表示异或。十六进制 20 只有一个位置为 1，所以它只翻转那个位置。",
     "先逐位对照 01000001 与 00100000。得到 01100001，字母 A 变成 a。再翻一次同一位置，原字节就恢复了。",
     "把 key 设为 0，观察每一位为什么都保持原值。只对英文字母使用这里的大小写规律。",
     '''
data, key = b"Ab", 0x20
for b in data:
    print(f"{b:08b} ^ {key:08b} = {b ^ key:08b}")
out = bytes(b ^ key for b in data)
print(out, bytes(b ^ key for b in out))
''', "3.2", "modern.xor"),

    ("XOR Properties", "用相消规律拆开组合量", "列出组合|消去重复项|代回检查",
     "交换异或的顺序不会改变结果。相同值异或得 0，而任何值与 0 异或仍是原值。因此知道 a 和 a⊕b 时，可以再异或一次 a 得到 b。",
     "先从 ab 分离 b，再从 bc 分离 c。两条组合量直接异或也能消去中间的 b，得到 a⊕c。每一步都能用原式检验。",
     "把 ab 的最低位翻转，观察 b 和 c 同时变化。每个组合量必须在同一字节位置上比较。",
     '''
a, ab, bc = 0x12, 0x26, 0x62
b = ab ^ a
c = bc ^ b
print("b, c", hex(b), hex(c))
print("相消", hex(ab ^ bc), hex(a ^ c))
print("回查", (a ^ b, b ^ c) == (ab, bc))
''', "3.2", "modern.xor"),

    ("Favourite byte", "逐个检验单字节 XOR 候选", "遍历 256 个值|筛选格式|重新异或",
     "一个字节只有 0 到 255 这 256 种取值。教学样本由三个大写字母和一个感叹号构成，所有位置都使用同一个字节做异或。先用格式筛选，再查看具体字符。",
     "每行显示候选的十进制值、十六进制值、候选文本和回代结果。回代能检查程序逻辑，但单凭回代不能证明猜测的文本符合原意。",
     "只保留 word[:3].isupper() 这个条件，观察为什么会留下多个候选。短文本里可打印字符很多，额外格式信息很重要。",
     '''
cipher = bytes.fromhex("1e 1c 01 74")
for key in range(256):
    word = bytes(b ^ key for b in cipher)
    if word[:3].isalpha() and word[:3].isupper() and word.endswith(b"!"):
        back = bytes(b ^ key for b in word)
        print(key, hex(key), word, back == cipher)
''', "3.2", "modern.xor_single"),

    ("You either know, XOR you don't", "从已知前缀求循环密钥", "对齐前缀|求密钥槽|验证周期",
     "若每三个位置重复用同一组密钥字节，明文与对应密文异或一次就给出该位置的密钥。这里已知开头四字节，前三个位置覆盖全部密钥槽，第四个用来检查首槽是否真的重复。",
     "逐行看位置、槽号和恢复值。0 和 3 都指向槽 0。先检查重复位置一致，再按 i 对周期取余对齐整个密钥。前缀越短，能验证的条件越少。",
     "把周期改成 2，会在同一槽得到不同值。若周期未知，先把结果当成一段密钥流，不能直接断定完整密钥。",
     '''
cipher = bytes.fromhex("09 07 0f 0d 0d 62")
known, period = b"HELL", 3
slots = {}
for i, b in enumerate(known):
    j, k = i % period, cipher[i] ^ b
    print("位置", i, "槽", j, "值", hex(k))
    if j in slots and slots[j] != k:
        raise ValueError("周期或对齐位置有冲突")
    slots[j] = k
if len(slots) != period:
    raise ValueError("密钥还有未知位置")
key = bytes(slots[j] for j in range(period))
print("密钥", key.hex(), key)
print("文字", bytes(x ^ key[i % period] for i, x in enumerate(cipher)))
''', "3.2", "modern.known_plain"),
]
