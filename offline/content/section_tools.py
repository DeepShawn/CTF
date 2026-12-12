"""Explicit tool, task, observation and sample for each photographed third-level heading."""

import base64
import io
import math
import struct
import wave

from .guide_samples import sample_capture, sample_elf, sample_pdf, sample_png, sample_wav, zip_bytes


def sample(name, data):
    return {"name": name, "$b64": base64.b64encode(data).decode("ascii")}


def tone():
    out = io.BytesIO()
    with wave.open(out, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        values = [int(8000 * sum(math.sin(2 * math.pi * f * i / 8000) for f in (770, 1336))) for i in range(960)]
        wav.writeframes(struct.pack("<960h", *values))
    return sample("key5.wav", out.getvalue())


def assignments(browser=True):
    rows = {}

    def add(number, key, action, hint, /, **params):
        if number in rows:
            raise ValueError(f"重复的小节 {number}")
        rows[number] = {"tool": key, "action": action, "hint": hint, "params": params}

    # Small data-only fixtures. The JPEG and MP3 fragments teach container fields only.
    png = sample("colors.png", sample_png())
    elf = sample("notes.o", sample_elf())
    capture = sample("dns.pcap", sample_capture())
    archive = bytearray(zip_bytes({"notes.txt": b"Hello\n"}))
    archive[6] ^= 1
    wav = sample("wave.wav", sample_wav())
    jpeg = bytes.fromhex("ffd8 ffe0 0010 4a46494600 0101 00 0001 0001 0000 fffe 0007 48656c6c6f ffd9")
    gif = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///ywAAAAAAQABAAACAkwBADs=")
    doc = zip_bytes({"word/document.xml": (
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body><w:p><w:r><w:rPr><w:vanish/></w:rPr><w:t>Hidden note</w:t></w:r></w:p></w:body></w:document>'
    ).encode()})

    add("0.4.0", "misc.budget", "计算虚拟机内存余量", "把实例数量从 2 改成 3，核对主机是否还留有足够内存。")
    add("0.4.1", "misc.py2check", "查 Python 版本差异", "先看第一处提示，对照 Python 2 与 Python 3 的写法。")
    add("0.4.2", "misc.budget", "合计容器内存上限", "四个容器各限 512 MiB。提高上限，观察还能同时放下几个。", limit=512, count=4)
    add("1.1.0", "encoding.ascii", "十进制转字符", "先看 72 和 105，它们分别对应 H 和 i。", text="72 105")
    add("1.1.1", "encoding.base64", "还原 Base64 字节", "结果应为 Hello。删掉末尾的等号，对照填充说明。")
    add("1.1.2", "encoding.base32", "还原 Base32 字节", "MY====== 代表一个字节，用字母 f 反向编码核对。", text="MY======")
    add("1.1.3", "encoding.base16", "十六进制转文字", "每两位是一字节。48 69 对应 Hi。", text="4869")
    add("1.1.4", "encoding.bases", "对照多种 Base 解码", "观察哪些字母表可以接受这段输入，能解码的结果仍需核对语义。")
    add("1.1.5", "forensics.hexview", "查看字节与偏移", "样本只有 Hi 和一个零字节。左列是位置，中间是字节，右侧是可打印字符。", file=sample("bytes.bin", b"Hi\0"))
    add("1.1.6", "encoding.quoted_printable", "解读等号转义", "先找出每组等号后的两位十六进制，再看它们拼成的汉字。")
    add("1.1.7", "encoding.uuencode", "生成 UUencode", "用 Hello 作输入，比较第一位记录的长度和剩余编码。", text="Hello")
    add("1.1.8", "encoding.xxencode", "生成 XXencode", "和上一节使用相同内容，观察字符表变化。", text="Hello")
    add("1.1.9", "encoding.url", "还原百分号编码", "先看 %20 怎样变成空格，再看连续的 UTF-8 字节。", text="Hi%20%E4%BD%A0")
    add("1.1.10", "encoding.morse", "把点划转换为字母", "用空格分隔字母，示例得到 SOS。", text="... --- ...")
    add("1.1.11", "encoding.jsfuck", "读短表达式", "观察空数组、布尔值和下标怎样组成字母 f。")
    add("1.1.12", "encoding.brainfuck", "运行短指令序列", "观察加号累加计数、句点输出字符，示例输出 A。", text="++++++++[>++++++++<-]>+.")
    add("1.1.13", "encoding.magic", "识别嵌套编码", "从第一层开始读候选结果，结合字符集和可读性逐层确认。")
    add("1.2.0", "forensics.network", "换算 IP 网段", "前缀为 27 时还剩 5 位，检查是否含 32 个地址。")
    add("1.2.1", "forensics.pcap", "查看抓包概览", "先记下包数和协议，再在视图里切换到 DNS 复核。", file=capture, view="概览")
    add("1.2.2", "forensics.pcap", "从流量提取可见文本", "可见字符串中先找到 example，切至 DNS 查看协议解析后的完整名称。", file=capture, view="全部字符串")
    add("1.2.3", "forensics.header", "读 ICMP 类型与代码", "前两个字节是 08 和 00，类型 8 表示回显请求。")
    add("1.2.4", "forensics.header", "解释 Telnet 协商", "ff 表示开始协商，fb 是 WILL，01 表示回显选项。", protocol="Telnet", text="ff fb 01")
    add("1.2.5", "forensics.header", "解释 FTP 响应码", "将 226 换成 550，比较完成与失败的类别。", protocol="FTP", text="226")
    add("1.2.6", "forensics.pcap", "解析 DNS 查询", "在查询名称中找到 example.test，对照概览的 UDP 记录。", file=capture, view="DNS")
    add("1.2.7", "web.http_inspect", "检查 HTTP 消息边界", "找到空行后的 Hello，它恰好占 5 个字节。")
    add("1.2.8", "forensics.usb", "读 HID 键盘记录", "非零键码 04 表示 A 键，全零报告代表松开。", text="00 00 04 00 00 00 00 00\n00 00 00 00 00 00 00 00")
    add("1.2.9", "forensics.tls", "核对 TLS 记录长度", "第二条声明 4 字节，实际只有 2 字节。定位截断记录。")
    add("1.2.10", "forensics.header", "拆解无线帧控制位", "第一个字节 80 表示管理帧中的信标，检查它的子类型。", text="80 00", protocol="802.11")
    add("1.3.0", "forensics.logs", "汇总访问状态码", "先按响应码数请求，再看路径和来源的分布。")
    add("1.3.1", "forensics.logs", "统计系统身份事件", "两行脱敏记录来自同一来源。分别统计失败和会话开启。", format="Linux 身份",
        text="Dec 10 auth: Failed password for USER from 192.0.2.2\nDec 10 auth: session opened for USER")
    add("1.4.0", "hash.file", "核对原件摘要", "更换文件后观察 SHA-256 是否还和预期值一致。")
    add("1.4.1", "forensics.carve", "定位文件内的 PNG", "样本前面有 8 字节填充。在偏移 8 处找 PNG 文件头。", file=sample("block.bin", bytes(8) + sample_png()))
    add("1.4.2", "forensics.offset", "磁盘扇区换算", "每扇区 512 字节时，偏移 0x401 落在编号 2 的扇区内第 1 字节偏移。")
    add("1.4.3", "forensics.strings", "从快照提取文本", "样本只有两段可读文字。核对每段起始位置与最短长度。", file=sample("snapshot.bin", b"\0\0buffer-one\0\0buffer-two\0"))
    add("1.5.0", "forensics.zip", "检查 ZIP 目录", "先看 notes.txt 的压缩方式、大小和 CRC32。")
    add("1.5.1", "forensics.zip", "对照两个加密标记", "这个合成样本的目录和本地头声明不一致。对比上一节的正常样本。", file=sample("flags.zip", archive))
    add("1.5.2", "forensics.archivepolicy", "核对归档口令保护", "只选口令来源和加密类型。观察独立长口令与旧算法各自的影响。", known=False)
    add("1.5.3", "hash.digest", "核对 CRC32 校验值", "在摘要列表找 CRC32。123456789 的标准值为 cbf43926，校验和不能证明文件唯一。", text="123456789")
    add("1.5.4", "forensics.archivepolicy", "评估已知明文风险", "保持公开模板选项开启，比较传统 ZipCrypto 与 AES 的核对建议。", known=True, unique=True)
    add("1.6.0", "misc.lookup", "检索本地资料", "关键词「校验」会命中两行，记录原行号。")
    add("1.6.1", "misc.lookup", "组合关键词筛选", "对比「全部」和「任意」，看包含两个关键词的记录如何被筛出。", terms="PNG 校验", match="全部")

    add("2.1.0", "stego.lsb", "提取像素最低位", "从 R、G、B 逐通道读取最低位。小样本主要用于核对位序。", file=png, mode="手动设置")
    add("2.1.1", "stego.png", "检查 PNG 图块与高度", "从 IHDR 开始，核对尺寸与记录的 CRC 是否相符。")
    add("2.1.2", "stego.jpg", "读取 JPEG 标记", "这是文件头片段。找到 FFFE 注释段和内容 Hello，再找 FFD9。", file=sample("markers.jpg", jpeg))
    add("2.1.3", "stego.gif", "拆分 GIF 帧", "用 1 像素的样本检查帧数与画布大小，换动图可比较各帧。", file=sample("pixel.gif", gif))
    add("2.1.4", "stego.bitplane", "并排观察八个位平面", "先看第 0 位再看第 7 位，比较最低位和最高位的规律。", all_bits=True)
    add("2.1.5", "stego.combine", "图像逐通道异或", "两个输入相同，输出应为全黑。换成另一张同尺寸图片观察差异。", file=png, file2=png, op="异或")
    add("2.1.6", "stego.pixels", "用 01 矩阵绘图", "每行代表一行像素，切换反色观察边框。", text="11111\n10001\n10101\n10001\n11111")
    for index, (view, label, hint) in enumerate([
        ("格式与帧头", "核对 WAV 元数据", "800 个样本除以每秒 8000 个，时长为 0.1 秒。"),
        ("波形", "观察时域波形", "横向是时间，纵向是振幅，先找重复周期。"),
        ("频谱", "定位重复频率", "样本每 8 个采样点重复一次，主要频率约为 1000 Hz。"),
        ("采样最低位", "拼合采样最低位", "前 16 个采样点的最低位按高位优先拼成 Hi。"),
        ("格式与帧头", "拆读 MP3 帧头", "合成帧仅用于结构检查。比较两帧的偏移、码率与采样率。"),
        ("DTMF", "从双音识别按键", "样本由 770 Hz 和 1336 Hz 合成，交叉位置对应按键 5。"),
        ("高低电平", "将振幅转换成位流", "非负采样记为 1，负采样记为 0。与波形对照一个周期。"),
    ]):
        data = wav
        if index == 3:
            raw = bytearray(sample_wav())
            for i, bit in enumerate("0100100001101001"):
                raw[44 + 2 * i] |= int(bit)
            data = sample("bits.wav", raw)
        if index == 4:
            data = sample("frame-headers.mp3", (bytes.fromhex("ff fb 90 00") + bytes(413)) * 2)
        if index == 5:
            data = tone()
        add(f"2.2.{index}", "stego.audio", label, hint, view=view, file=data)
    add("2.4.0", "stego.zerowidth", "查找零宽字符", "可见字母间还有不可见字符，第一种排列会还原 Hi。", text="H" + "".join("\u200b" if bit == "0" else "\u200c" for bit in "0100100001101001") + "i")
    add("2.4.1", "forensics.documents", "读取 Word 隐藏文本", "合成的文档片段用隐藏属性标记了 Hidden note。", file=sample("hidden.docx", doc))
    add("2.4.2", "forensics.documents", "读取 PDF 头与对象", "先查 PDF 版本号和对象数量，保留原始副本。", file=sample("page.pdf", sample_pdf()))
    add("2.5.0", "stego.qrsize", "换算版本与网格", "第 1 版是 21 格，加上四周各 4 格的空白，每边共 29 格。")
    if browser:
        add("2.5.1", "stego.qr", "生成并绘制二维码", "修改内容后点「生成二维码」，再点「绘制并识别」核对方阵。", content="CTFKit QR", repair=False)
        add("2.5.2", "stego.qr", "补全定位图案并识别", "演示将左上角的定位图案清空后重新补全。可重复查看缺损与修复结果。", content="CTFKit REPAIR", repair=True)
    else:
        add("2.5.1", "stego.qrsize", "计算绘图画布", "按每格 10 像素换算绘图尺寸，网页版可绘图和识别。", scale=10, value=2)
        add("2.5.2", "stego.qrsize", "核对待修复网格", "按现有边长反推版本，检查网格是否完整，网页版可补定位图案。", kind="边长", value=25)

    add("3.1.0", "classical.railfence", "比较栅栏分组", "在候选中查找 HELLO，比较不同栏数的结果。", text="HLOEL")
    add("3.1.1", "classical.caesar", "列出 26 种位移", "在结果中找到 Hello，核对它与 Khoor 相差几位。", text="Khoor")
    add("3.1.2", "classical.rot", "执行固定 ROT13", "把结果再做一次 ROT13，应还原原文。", text="Uryyb")
    add("3.1.3", "classical.atbash", "做字母镜像", "A 与 Z、B 与 Y 对应，观察首尾翻转。", text="ABCXYZ")
    add("3.1.4", "classical.pigpen", "查猪圈符号表", "核对 CAT 三个字母的位置和带点情况。")
    add("3.1.5", "classical.bacon", "拆分五位符号", "每五个 A 或 B 映射一个字母。检查有无剩余位。")
    add("3.1.6", "classical.substitution", "按给定代换表还原", "固定密钥表中，同一个字母在不同位置始终采用相同映射。")
    add("3.1.7", "classical.affine", "枚举可逆仿射参数", "查找 affine cipher，对照 a 为 5、b 为 8 的一行。")
    add("3.1.8", "classical.frequency", "比较单字母频率", "交换字母标签不会改变各项计数，先观察最高频项。")
    add("3.1.9", "classical.vigenere", "观察循环代换表", "输入全是 A，密钥为 ABC，结果每三位重复一次。", text="AAAAAAAAA", mode="加密", key="ABC")
    add("3.1.10", "classical.vigenere", "按已知密钥还原", "密文 RIJVS 用 KEY 循环相减，结果应为 HELLO。", text="RIJVS", key="KEY", mode="解密")
    add("3.1.11", "classical.hill", "验算矩阵解密", "将输入两两成组，观察逆矩阵乘法与模 26 的结果。")
    add("3.2.0", "modern.xor", "按已知密钥异或", "41 与 20 异或得到 61。用相同密钥再算一次会还原 41。", output_format="十六进制")
    add("3.2.1", "modern.length", "比较流与分组长度", "16 字节刚好占一块。PKCS#7 仍要再填一块，流模式保持原长度。")
    add("3.2.2", "modern.xor_single", "逐个比较单字节 XOR", "在全部 256 项中搜 Hello，检查对应的密钥 0x2a。", view="全部 256 项")
    add("3.2.3", "modern.rc4", "观察 RC4 密钥流", "用教学密钥 Key 处理示例，输出 Plaintext。RC4 只供理解旧算法。", output_format="文本")
    add("3.2.4", "modern.feistel", "逐轮跟踪左右半块", "第 1 轮右半块会成为第 2 轮左半块。用反向模式核对可逆性。")
    common = dict(input_format="十六进制", output_format="十六进制", key_format="十六进制", action="加密", mode="ECB", padding="不填充", iv="")
    add("3.2.5", "modern.block", "验算 DES 标准向量", "用单块的公开教学参数，结果是 85e813540f0ab405。DES 仅用于旧算法学习。",
        text="0123456789abcdef", key="133457799bbcdff1", algorithm="DES", **common)
    add("3.2.6", "modern.block", "逐轮核对 AES-128", "标准输出从 69c4 开始。打开逐步运行，对照第 1 轮的 16 个状态字节。",
        text="00112233445566778899aabbccddeeff", key="000102030405060708090a0b0c0d0e0f", algorithm="AES", **common)
    add("3.2.7", "modern.padding", "计算 PKCS#7 尾字节", "4 字节补到 16 字节，需要追加 12 个十六进制的 0c。", text="41424344", scheme="PKCS#7")
    add("3.2.8", "modern.block", "比较 CBC 的相邻块", "明文前后两块相同。先看 CBC 两块密文的差别，再改 ECB 比较。固定 IV 只供演算。",
        algorithm="AES", mode="CBC", text="0123456789abcdef" * 2, padding="不填充", output_format="十六进制")
    add("3.3.0", "modern.rsalab", "走完 RSA 小整数往返", "先算 61 × 53，再核对 65 加密得到 2790，解密后回到 65。")
    add("3.3.1", "modern.rsa_key", "检查教学模数位数", "查看公钥 n 的二进制长度。教学样本过短，不能用于实际保密。")
    add("3.3.2", "modern.numtheory", "核对指数互素条件", "检查 e 为 17 与 φ 为 3120 的最大公因数，等于 1 才存在模逆。", op="最大公因数 / 扩展欧几里得", text="17\n3120")
    add("3.3.3", "modern.numtheory", "验算教学指数的模逆", "给定 e 和 φ，核对 17 × 2753 除以 3120 的余数为 1。", op="模逆", text="17\n3120")
    add("3.3.4", "modern.broadcast", "比较多接收方的输入", "把编码方式切到「不同标号」，观察加密前的整数怎样改变。")
    add("3.3.5", "modern.ecc", "核对点的曲线方程", "将点 (3,6) 代入方程，比较两侧模 97 的余数。", op="检查点是否在曲线上")
    add("3.3.6", "modern.ecc", "计算公开点 k·P", "点乘是曲线密码的基础步骤。标量为 2 时查看倍点结果，完整加密还需要密钥派生和认证。", op="k · P", k="2")
    add("3.3.7", "modern.curveorder", "检查群阶的素因子", "在模 97 上得到 100 个点。观察群阶是否只含小素因子。")
    add("3.3.8", "modern.curveorder", "识别异常曲线", "示例共有 5 个点，恰好等于素数 p。换回上一节的参数作对照。", p=5, a=3, b=2)
    add("3.4.0", "hash.toy", "观察短摘要碰撞", "把摘要位数从 2 调到 4，对比固定 16 张卡片发生碰撞的对数。")
    add("3.4.1", "hash.digest", "核对 MD5 摘要", "找到 abc 的 MD5，开头是 90015098。改动一个字母再对照。", text="abc")
    add("3.4.2", "hash.hmac", "用 HMAC 验证消息", "给消息追加一个字符，观察认证码变化。采用 HMAC 避免简单前缀哈希的长度扩展风险。", text="hello", algorithm="sha256")

    add("4.0.0", "web.http_inspect", "识别请求与响应", "先看首行的方法和路径，再在头部找到 Host。", text="GET /notes HTTP/1.1\nHost: example.test\n\n")
    add("4.0.1", "web.http_inspect", "按字节计正文长度", "一个「好」在 UTF-8 中占 3 字节。对照这里的长度字段。", text="HTTP/1.1 200 OK\nContent-Length: 3\n\n好")
    add("4.0.2", "web.http_inspect", "核对报文副本", "这份文本声明长度为 6，正文只有 5 字节。检查复制时是否遗漏末尾换行。", text="HTTP/1.1 200 OK\nContent-Length: 6\n\nHello")
    add("4.1.0", "web.events", "汇总防火墙拒绝记录", "P1 等代表不同端口的匿名代号。对比每个来源的拒绝次数与端口种类。")
    add("4.1.1", "web.events", "汇总路径缺页记录", "D1 等代表不同路径。检查同一来源是否短时间出现多条缺页记录。", event="404", text="S1 404 D1\nS1 404 D2\nS1 404 D1\nS2 200 D2")
    add("4.1.2", "web.http_inspect", "检查响应头披露", "在 Server 行查找软件标识。它可由服务端设置，不能作为真实版本证明。", text="HTTP/1.1 200 OK\nServer: Demo/1.0\nContent-Length: 0\n\n")
    add("4.2.0", "web.authlog", "统计异常登录窗口", "观察同一账号在 60 秒内的失败记录，切换来源分组比较。")
    add("4.2.1", "web.parameters", "检查重复请求参数", "page 出现两次。只允许单值时，应在后端拒绝重复。")
    add("4.2.2", "modern.space", "计算均匀密钥空间", "把随机位数从 128 调到 64，比较取值数量和单次命中概率。", bits=128, samples=1)
    add("4.2.3", "modern.space", "估算随机数重复概率", "观察 32 位随机数抽取 10000 次的碰撞概率，再增加位数。")
    add("4.2.4", "forensics.distribution", "统计词项重复率", "以颜色标签为例，核对 4 行中有 1 行重复。不要输入真实口令。")
    add("4.3.0", "web.types", "辨认 PHP 标量类型", "第一项带引号，第二项没有。先看两项类型，再比较两个相等结果。", text='"12"\n12')
    add("4.3.1", "web.types", "对照宽松和严格比较", "布尔值参与宽松比较时，字符串 0 会被视为假。严格比较还要求类型一致。", text='false\n"0"')
    add("4.4.0", "web.policy", "检查服务端校验", "浏览器检查只能提升体验。核对后端是否独立检查文件内容。", policy="上传目录", text="独立存储=是\n允许执行=否\n允许覆盖配置=否\n服务端校验=否")
    add("4.4.1", "web.upload", "交叉核对 MIME 与签名", "文件签名为 PNG，声明却是 JPEG。更改声明后重新运行。", file=png, mime="image/jpeg")
    add("4.4.2", "web.upload", "验证类型允许列表", "将未列入允许列表的后缀改为 png，复核其他条件。", file=png, name="icon.raw")
    add("4.4.3", "web.policy", "核对上传目录配置", "检查是否允许目录级配置覆盖，上传目录应和可执行区域分开。", policy="上传目录", text="独立存储=是\n允许执行=否\n允许覆盖配置=是\n服务端校验=是")
    add("4.4.4", "web.upload", "检查名称和最终后缀", "多段扩展名需要规范化。将文件名改成 icon.png 重新检查。", file=png, name="icon.backup.png")
    add("4.4.5", "stego.jpg", "核对图片结束标记", "这个结构片段在结束标记后追加了四个普通字节，查看报告中的附加长度。", file=sample("tail.jpg", jpeg + b"NOTE"))
    add("4.4.6", "web.upload", "核对文件大小限制", "把原本 32 字节的上限改成 128，再运行观察初核是否通过。", file=png, limit=32)
    add("4.5.0", "web.binding", "核对值与查询模板", "查找模板里的问号，数字 7 应单独留在参数数组中。")
    add("4.5.1", "web.binding", "区分整数和文本列", "第二项应是文本。给 9 加上双引号重新运行。", kind="整数和文本", text="[7, 9]")
    add("4.5.2", "web.binding", "检查排序字段映射", "参数数量正确，但排序代号未通过。改用 name 验证。", kind="文本", text='["blue"]', order="other")
    add("4.5.3", "web.events", "复核自动化测试报告", "把已保存的 SQLmap 测试报告脱敏后按示例记录数据库报错。区分资源数和报错次数。", event="DBERR", text="S1 DBERR T1\nS1 DBERR T1\nS1 DBERR T2\nS2 200 T3")
    add("4.5.4", "web.parameters", "对照字符和字节长度", "编码后的汉字占 3 个字节。统一请求、驱动与数据库的字符编码。", text="name=%E5%A5%BD", names="name")
    add("4.5.5", "web.events", "统计 WAF 拦截事件", "查看不同来源被拦截次数。拦截记录不能代替代码中的参数绑定。", event="BLOCK", threshold=2, text="S1 BLOCK T2\nS2 BLOCK T3\nS1 BLOCK T2")
    add("4.5.6", "web.policy", "核对数据库文件权限", "只读业务账号不需要写文件或管理用户。", policy="数据库最小权限", text="只读查询=是\n可写文件=是\n可管理用户=否")
    add("4.5.7", "web.policy", "检查错误信息边界", "对外只返回可追踪的编号，把详细记录保存在受控日志中。", policy="错误处理", text="外部显示堆栈=是\n返回事件编号=否\n内部日志脱敏=是")
    add("4.6.0", "web.dispatch", "识别非资源代号", "普通资源代号可以查表，带冒号的流标记会被拒绝。", text="welcome\nstream:demo")
    add("4.6.1", "web.dispatch", "检查文件选择范围", "对照允许的页面名称、未知名称和路径三种输入。", text="about\nother\nnotes/page")
    add("4.6.2", "web.dispatch", "检查编码与归档标记", "第二、三行含特殊标记，观察为何应在分派前拒绝。", text="about\narchive:note\nsample%00")
    add("4.7.0", "web.policy", "复核进程调用配置", "先检查调用目标是否固定，再看权限和参数分离情况。", policy="进程调用", text="固定程序=是\n参数分离=否\n低权限运行=是\n启用命令解释器=否")
    add("4.7.1", "web.dispatch", "核对无参数动作", "即使没有参数，也应只允许预定义的动作名。", kind="操作", text="status\nhelp\nunknown")
    add("4.8.0", "web.origin", "比较 HTTP 来源", "协议、主机、端口三项需要逐一比较。观察两条记录中的主机差异。")
    add("4.8.1", "web.policy", "复核会话请求保护", "来源校验与令牌校验要分开核对。补齐缺项后再运行。", policy="会话请求", text="校验来源=是\n校验令牌=否")
    add("4.8.2", "encoding.html", "转义 HTML 正文", "检查小于号和 & 怎样变成实体。此处只处理普通 HTML 正文环境。", text="A < B & B > C", mode="编码")

    add("5.0.0", "reverse.build", "核对 C 程序生成过程", "从 hello.c 开始，沿预处理、编译、汇编、链接依次核对每一步产物。")
    add("5.0.1", "reverse.fileinfo", "从文件头确认架构", "样本只有 ELF 头和文字记录，不含可执行代码。先查字长和节表。", file=elf)
    add("5.0.2", "reverse.pyc", "按魔数核对 Python 版本", "这是 Python 3.11 的字节码文件头。将开头的 a7 换成其他版本的魔数，可比较识别差异。",
        file=sample("header.pyc", bytes.fromhex("a7 0d 0d 0a") + bytes(12)))
    add("5.1.0", "forensics.filetype", "核实二进制格式", "即使没有文件扩展名，也能从最开头的 7f 45 4c 46 识别 ELF。", file=sample("unknown", sample_elf()))
    add("5.1.1", "forensics.strings", "提取编译注释", "在可见字符串中查找 CTFKit offline demo，记下对应偏移。", file=elf)
    add("5.2.0", "forensics.hexview", "逐字节读 ELF 标识", "先看前四字节，再核对第 5、6 字节的位数与字节序标记。", file=elf, length=32)
    add("5.2.1", "reverse.fileinfo", "对照节表与工具输出", "在节表找到 .comment，和十六进制视图中的名称对照。", file=sample("sections.o", sample_elf().replace(b"offline", b"section")))
    add("5.2.2", "reverse.algo", "识别公开算法常量", "样本放入 AES S 盒开头的 8 个字节。命中常量还不足以证明完整算法存在。",
        file=sample("constants.bin", bytes.fromhex("00 00 63 7c 77 7b f2 6b 6f c5")))
    add("5.3.0", "reverse.compare", "比较单步前后变量", "看 count 增加时 left 如何减少，对照两列差值。")
    add("5.3.1", "reverse.asm", "按类别查汇编含义", "先区分数据移动、算术与比较，再查看寄存器视图。", view="常用指令")
    add("5.3.2", "reverse.compare", "核对 OllyDbg 寄存器快照", "用去掉地址的 32 位寄存器样本核对数值差。", text="EAX=0x10\nECX=4", after="EAX=0x11\nECX=3")
    add("5.3.3", "reverse.compare", "核对 GDB 局部变量", "观察循环前后的索引和累计值，判断哪一项保持不变。", text="i=2\nsum=3\nmax=8", after="i=3\nsum=6\nmax=8")
    add("5.3.4", "reverse.compare", "对照 IDA 本地变量记录", "对照两次记录中的状态名称和值，区分新增与变化。", text="stage=read\nunit=byte", after="stage=done\nunit=byte\nresult=ok", numeric=False)
    add("5.3.5", "reverse.compare", "核对两端调试记录", "先比较本地符号与远端快照的构建批次和架构，版本不同要先校正。", text="build=42\narch=x64\nstep=3", after="build=41\narch=x64\nstep=3", numeric=False)

    add("6.2.0", "pwn.calls", "观察栈深度变化", "连续进入三个函数，查看最大深度与最后仍未退出的函数。", text="+main +draw +pixel -pixel -draw")
    add("6.2.1", "pwn.calls", "回放完整调用", "进入函数要压栈，返回时先退出最近进入的函数，最后栈应为空。")
    add("6.2.2", "pwn.checksec", "核对 ELF 加固记录", "这里是合成的目标文件，缺少运行时程序头。未检测到的标记需要结合最终构建复核。", file=elf)
    add("6.2.3", "pwn.calls", "核对返回顺序", "第三个事件试图先退出外层函数，观察栈顶应返回的位置。", text="+main +read -main -read -main")
    add("6.2.4", "pwn.edges", "检查内存权限记录", "只比较区域标签和权限。数据区出现未允许的执行权限时应复核。", text="data read\ndata write\ncode execute", events="data read\ndata execute")
    add("6.2.5", "pwn.edges", "检查单个意外转移", "把观察到的调用与允许的单条关系作对照。", text="read finish", events="read unknown")
    add("6.2.6", "pwn.edges", "检查两段调用关系", "第一段符合，第二段偏离。查看首次偏差行。", text="main read\nread finish", events="main read\nread show")
    add("6.2.7", "pwn.edges", "核对多段调用关系", "按日志顺序找到第一处偏差，再对照后续调用。", text="main read\nread parse\nparse show\nshow finish", events="main read\nread parse\nparse other\nother finish")
    add("6.2.8", "pwn.edges", "复核进程权限申请", "按最小权限清单核对已记录的操作类别。", text="reader read\nreader close", events="reader read\nreader write\nreader close")
    add("6.2.9", "pwn.edges", "核对动态依赖关系", "对照已批准的模块清单，找出新增的依赖关系。", text="viewer image\nimage codec", events="viewer image\nimage codec\nimage unknown")
    add("6.2.10", "pwn.pack", "查看 64 位整数表示", "检查 0x1234 在 8 个字节内如何排列，切换大端比较。", text="0x1234", bits="64")
    add("6.2.11", "reverse.compare", "比较 libc 构建清单", "核对供应商与包版本，单凭文件名无法确定精确版本。", text="libc=2.35\nbuild=8\narch=64", after="libc=2.35\nbuild=9\narch=64", numeric=False)
    add("6.3.0", "pwn.template", "对照占位符和类型", "模板有两个占位符，核对它们是否依次匹配字符串、整数。")
    add("6.3.1", "pwn.template", "检查模板来源", "切换固定模板开关，看来源提示如何改变。", fixed=False, text="label=%s", types="str")
    add("6.3.2", "pwn.template", "定位缺少的格式参数", "第二个占位符缺少对应值，应阻止不完整的调用。", text="id=%d total=%d", types="int")
    add("6.3.3", "pwn.template", "标记地址信息披露", "检查模板中不应对外展示的地址类型。这里只填写类型名。", text="source=%p", types="ptr")
    add("6.3.4", "pwn.template", "拒绝额外格式操作", "不在只读教学子集的标记会被拒绝。改成普通数值显示再复核。", text="total=%?", types="int")
    add("6.3.5", "pwn.template", "比较两种整数宽度", "对照 ILP32 与 LP64 下 long 和指针的宽度。", text="count=%ld size=%zu", types="long size", model="LP64")
    add("6.3.6", "pwn.template", "汇总模板与隐私风险", "同时核对模板来源、敏感字段和参数错配。", text="label=%s count=%d", types="private str", fixed=False)
    add("6.4.0", "pwn.edges", "比对控制流允许关系", "按静态关系对照实际记录，在首个未允许的关系处停下复核。")
    add("6.4.1", "pwn.calls", "发现连续错序返回", "栈顶不匹配时工具保留原状态，从第一处错误开始核对。", text="+main +read +scan -read -main -scan")
    add("6.4.2", "pwn.checksec", "查栈保护符号线索", "合成文件只添加了栈保护符号文字。出现符号只是一条线索，不能证明所有函数都受保护。",
        file=sample("symbol.o", sample_elf() + b"__stack_chk_fail\0"))
    add("6.4.3", "pwn.calls", "核对初始化调用顺序", "复核初始化与清理操作是否各自成对返回。", text="+start +init +load -load -init +main -main -start")
    add("6.4.4", "pwn.edges", "核对运行时符号来源", "比对预期库与实际记录的符号提供者，记录偏差。", text="format libraryA\nrender libraryB", events="format libraryA\nrender libraryC")

    def pool(number, title, hint, blocks, request, policy="首次适配", **kwargs):
        add(number, "pwn.pool", title, hint, text=blocks, request=request, policy=policy, **kwargs)

    def life(number, title, hint, events, version="教学样本"):
        add(number, "pwn.lifetime", title, hint, text=events.replace(" / ", "\n"), version=version)

    def chain(number, title, hint, nodes, group="教学样本", kind="双向"):
        add(number, "pwn.links", title, hint, text=nodes.replace(" / ", "\n"), group=group, kind=kind)

    pool("7.0.0", "比较空闲池策略", "同一请求在不同策略中可能取到不同的块。先看序号，再对照余量。", "64 40 32 40", 40, "全部比较")
    life("7.0.1", "回放分配和释放", "创建后使用，最后释放。结束时检查是否还有存活对象。", "A new item / A use item / A free item")
    pool("7.0.2", "估算连续空间缺口", "总量够但单块不够。观察何时需要额外空间，此处不发起系统调用。", "32 32 32", 80)
    pool("7.1.0", "计算块头与对齐开销", "请求 17 字节，加 8 字节管理开销，按 16 对齐后需 32 字节。", "16 32 48", 17, overhead=8, align="16")
    pool("7.1.1", "按块大小分组", "在最后一张表里找出现次数最多的尺寸。", "16 32 16 64 32 16", 16, "全部比较")
    pool("7.1.2", "回放同尺寸后进先出", "三个同尺寸块里会先取到最新的一项。", "32 32 32", 32, "同尺寸后进先出")
    pool("7.1.3", "回放同尺寸先进先出", "沿用上一节的块清单，这次会选中最早的一项。", "32 32 32", 32, "同尺寸先进先出")
    pool("7.1.4", "比较大块余量", "查看满足需求且余量最小的一项。", "2048 1024 1536", 1200, "最佳适配")
    pool("7.1.5", "按原顺序查看未分类块", "不预先排序，观察第一个可容纳请求的块。", "64 192 128", 96)
    pool("7.1.6", "横向比较五种选择", "在同一组空间中对照精确匹配、大小和位置。", "64 32 16 32 48", 32, "全部比较")
    pool("7.2.0", "核对请求取整", "请求 25 字节，按 8 字节向上对齐后再查找。", "24 32 40", 25)
    pool("7.2.1", "选择最近的小块", "找出相同尺寸中的最后一项，留意其他尺寸会被跳过。", "16 24 16 32", 16, "同尺寸后进先出")
    pool("7.2.2", "选择最早的精确匹配", "看第一个足够大的块和第一个相等的块是否为同一项。", "128 64 96 64", 64, "同尺寸先进先出")
    pool("7.2.3", "选择最小可用大块", "需求为 1100 字节，先核对对齐，再找剩余最少的块。", "4096 2048 1536", 1100, "最佳适配")
    pool("7.2.4", "检查首次适配结果", "第一个可用块不一定是最节省的一块。换成最佳适配观察差值。", "256 128 96", 96)
    pool("7.2.5", "核对同尺寸大块的顺序", "两个最小合格块同样大，本模型选择先登记的一项。", "4096 2048 2048", 2000, "最佳适配")
    pool("7.2.6", "计算更大块的余量", "请求超过前两块，比较扩大到第三块后的余量。", "128 256 1024", 512)
    pool("7.2.7", "核对尾部空间", "只考虑最后一块。减小请求量，查看何时满足。", "4096 512 128", 200, "只看尾块")
    pool("7.2.8", "汇总分配与对齐", "加入管理开销后，逐项比较哪些策略还能满足请求。", "24 32 64 128", 25, "全部比较", overhead=8)
    pool("7.4.0", "核对异常尺寸登记", "管理开销与对齐会改变目标大小，先查看哪些记录并不匹配。", "32 48 64", 41, "同尺寸后进先出", overhead=8)
    chain("7.4.1", "检查相邻节点引用", "对照 A 和 B 的双向引用，找出不能相互确认的节点。", "small A - B / small B - -")
    life("7.4.2", "检查对象是否已登记", "检查未创建对象的释放记录，随后核对正常的创建和释放。", "T free Y / T new X / T free X")
    add("7.4.3", "pwn.bounds", "检查尾部容量与整数上限", "对照 16 位长度上限和所需字节，超出容量时要停止。", text="16384", unit="4", reserve="0", capacity="65535", bits="16")
    life("7.4.4", "汇总对象所有权异常", "样本同时包含越权和释放后使用，核对首次出错的位置。", "A new X / B use X / A free X / A use X")
    chain("7.5.0", "复核移除节点后的引用", "节点 B 已移除，但仍有引用指向它。找出需要同步更新的记录。", "list A - B / list C A -")
    chain("7.5.1", "检查单向链中的环", "从 A 开始读下一项，观察何时回到见过的代号。", "fast A - B / fast B - A", kind="单向")
    chain("7.5.2", "复核未分类列表", "同一节点不应被两个不同集合同时登记。", "pending A - B / pending B A - / ready B - -")
    add("7.6.0", "pwn.bounds", "检查差一错误", "容量 8 字节却请求写入 9 字节。把数量改为 8，再看结论。", text="9", unit="1", reserve="0", capacity="8")
    add("7.6.1", "pwn.bounds", "预留字符串结束字节", "8 字节内容外还要有一个零字节。把容量调成 9 复核。", text="8", unit="1", reserve="1", capacity="8")
    life("7.6.2", "识别重复释放记录", "第二次释放已经结束生命周期的对象会被单独标出。", "A new X / A free X / A free X")
    chain("7.8.0", "核对线程缓存清单", "查看两个组的节点数与各自起点，先熟悉正常记录。", "T1 A - B / T1 B - - / T2 C - -", kind="单向")
    chain("7.8.1", "找同一缓存重复登记", "沿单向关系检查重复的 A 记录，批次只标识样本来源。", "T1 A - B / T1 B - - / T1 A - B", "2.27", "单向")
    life("7.8.2", "核对相邻释放事件", "同一线程的两次释放之间没有再次创建对象。", "T new A / T free A / T free A", "2.27")
    chain("7.8.3", "检查跨缓存重复项", "核对 A 是否同时属于两个组，按记录批次保存结果。", "T1 A - - / T2 A - -", "2.29", "单向")
    life("7.8.4", "找出间隔重复释放", "两次释放 A 之间穿插了 B 的记录。逐个对象跟踪状态。", "T new A / T new B / T free A / T free B / T free A", "2.29")
    chain("7.8.5", "复核节点转移后的残留", "转入缓存后，旧组仍有邻接记录指向该节点。", "old A - B / cache B - -", "2.29")
    chain("7.8.6", "核对迁移后的反向引用", "前向关系存在，但相邻项没有指回原节点。", "old A - - / cache B - C / cache C - -", "迁移记录 1")
    chain("7.8.7", "检查多组归属和断链", "分别定位重复归属与指向不存在节点的关系。", "old A - B / old B A - / cache B - C / cache C B D", "迁移记录 2")
    chain("7.8.8", "检查大块索引断点", "同一组出现两个起点，确认中途是否缺少连接。", "large A - B / large B A - / large C - -", "大块清单 1")
    chain("7.8.9", "定位多重前驱", "查看哪些节点同时指向 C，核对反向引用。", "large A - C / large B - C / large C A -", "大块清单 2")
    life("7.8.10", "核对线程移交顺序", "移交后原线程再次使用对象，应检查同步与归属。", "T1 new A / T1 move:T2 A / T1 use A / T2 free A", "2.31")
    life("7.8.11", "检查清理是否完成", "对比已释放对象和仍在使用的对象，在结尾补上缺少的释放记录。", "T new A / T new B / T free A / T use B", "清理复核")
    add("7.9.0", "reverse.byteaudit", "比较修改前后的字节", "找出发生改变的字节。位置从 0 开始。")
    add("7.9.1", "reverse.compare", "核对段属性变化", "观察数据段权限变化，并查找新出现的只读段。", text="code=RX\ndata=RW", after="code=RX\ndata=R\nextra=R", numeric=False)
    add("7.9.2", "reverse.byteaudit", "核对指令长度清单", "已记录的第二项长度发生变化，比较前后总字节数。", text="2 4 3 1", after="2 5 3 1", mode="长度清单")
    add("7.9.3", "reverse.compare", "对比边界逻辑结果", "固定输入记录，复核超长分支从接受变为拒绝。", text="empty=reject\nlimit=allow\nlong=allow", after="empty=reject\nlimit=allow\nlong=reject", numeric=False)
    add("7.9.4", "reverse.compare", "核对回归测试清单", "检查修复项是否通过，并确认其他测试没有消失。", text="format=ok\nlength=fail\nload=ok", after="format=ok\nlength=ok\nload=ok", numeric=False)

    add("8.0.0", "ics.inventory", "区分采集、控制与监视", "从职责列看传感器、控制器和人机界面各自负责什么。")
    add("8.0.1", "ics.inventory", "查找备份状态缺项", "把记录从未知改成已备份，观察需复核列的变化。", text="A PLC 控制 未知\nB 工程站 维护 已备份")
    add("8.0.2", "ics.inventory", "整理系统组成", "对照输入、逻辑控制、输出三类设备，检查重复代号。", text="A 传感器 现场 无需\nB PLC 控制 已备份\nA 执行器 现场 无需")
    add("8.0.3", "ics.inventory", "按层统计资产记录", "对比控制区和监控区的记录数量，观察历史库归属。", text="A PLC 控制 已备份\nB HMI 监控 已备份\nC 历史库 监控 已备份")
    add("8.1.0", "ics.logic", "模拟两个串联触点", "打开 B 后核对真值表，串联触点需要 A 和 B 同时为真。")
    add("8.1.1", "ics.logic", "对照指令表与布尔值", "LD 读入 A，OR 与 B 做逻辑或。对照输入开关和输出 Y。", op="并联")
    add("8.1.2", "ics.catalog", "识别控制语言缩写", "比较图形化语言 LD、FBD 和文本语言 ST 的全称。")
    add("8.1.3", "ics.catalog", "分类工程文件记录", "只按扩展名归类，先核实来源和软件版本。", text="demo.project\nsample.l5x\nreport.csv\nbackup.zap16")
    add("8.2.0", "ics.modbus", "读已保存的 Modbus 响应", "只读合成记录。核对功能类别和返回的数据值。", text="000100000005010302002a")
    add("8.2.1", "ics.s7", "读 S7 记录字段", "在离线记录中区分消息类型与功能字段。")
    add("8.2.2", "ics.reference", "查阅工控协议对照表", "先看资料中的协议名称，再比较用途和字段说明。", view="工控协议")
    return rows
