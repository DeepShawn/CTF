"""构建网页与应用使用的中文学习内容。"""

from .book import build_book
from .courses import build_courses
from .guide_samples import guide_archive
from .kali import guides
from .references import CHECKED, resources
from .snippets import build_scripts, script_archive

START = [
    {"title": "0–2 分钟 · 保留原件", "steps": [
        "先看比赛规则、剩余时间和允许使用的工具。下载文件后保留一份原件。",
        "每次操作都记下工具、输入和参数。处理文件时把结果另存，再和原件对照。",
    ]},
    {"title": "2–5 分钟 · 选对入口", "steps": [
        "拿到一段文字，先用 Base64 示例看一遍。粘贴 `SGVsbG8=`，选「解码」。输出 `Hello` 后，你就完成了一次文本到字节再到文字的转换。",
        "拿到文件，先在「文件识别」中选原文件的副本。扩展名是名字的一部分，开头的签名字节才是识别依据。",
        "认识 SHA-256。它为文件内容算出固定长度的指纹，适合核对下载或比较两次输出。",
    ]},
    {"title": "5–10 分钟 · 学会核对输出", "steps": [
        "有密钥和加密参数时，先确认算法、数据格式、密钥格式、模式及 IV。IV 是给算法的初始值。",
        "打开 AES 工具的「逐步运行」，先点「演示示例」。在第 1 轮对照算法名称和 state。state 是当前分组中的 16 个字节。",
        "遇到乱码时先切换十六进制输出，核对字节数。输入解不开时对照原始换行、分隔符和文本编码。",
    ]},
]

LESSONS = [
    ("0", "开启 CTF 学习", "先练环境、字节与结果验证",
     ("把题面和附件保留在一个目录。记录每次变换的输入、参数与输出。相同的字节可以写成文字、十六进制或 Base64，工具按实际输入格式读取。",
      "学习时先用示例验算，再替换成题目附件。使用命令行时可用 `ctfkit info` 查看参数与原理。Python 2.7 用于阅读旧教材示例，日常脚本使用 Python 3。",
      "Python 3 将文本 `str` 和字节 `bytes` 分开。文本先用 `encode('utf-8')` 得到字节。Base64 和哈希接收字节。Python 2 的 `print` 语句改为函数调用。要求整数商时使用 `//`。"),
     ["确认输入格式", "用示例复算", "处理附件", "核对结果"],
     ["encoding.base64", "misc.py2check", "encoding.radix"]),
    ("1", "编码、证据与日志", "从表示、结构和时间线理解数据",
     ("Base64 把每 3 字节编码成 4 个字符，十六进制用两个字符表示一个字节。先按格式解码一层，再看结果是可读文本还是含文件签名的二进制。",
      "文件扩展名便于分类。文件签名和长度字段提供结构证据，ZIP 中央目录记录条目偏移、压缩方法与大小。保留原件，分析副本并用摘要标识。",
      "分析访问日志时按时间、状态码和路径交叉核对。检查捕获的 pcap 时从链路层到应用层定位数据。留意截断帧和字节序，HTTP Content-Length 以字节计数。"),
     ["记录输入", "检查编码或文件头", "读取结构和时间", "用独立字段复核"],
     ["encoding.magic", "encoding.jsfuck", "forensics.filetype", "forensics.pcap", "forensics.logs", "forensics.zip"]),
    ("2", "图像、音频与文本隐写", "练习从容器到像素和样本的观察顺序",
     ("先看文件头尾与元数据，再检查像素和低位。PNG 的 IHDR 包含尺寸和颜色格式，GIF 每一帧有独立的停留时间。图片像素通道可分开观察。",
      "采样率是每秒样本数。波形展示振幅随时间变化，频谱展示频率成分。DTMF 将一组低频和一组高频组合为按键。PCM 最低位按约定的顺序成组后可写成字节。",
      "零宽字符与行尾空白可用码点确认。二维码结构包含定位、校正与数据区域。读取图像时临近像素的颜色、透明度与安静区都会影响识别。"),
     ["确认容器格式", "读取元数据", "定位像素或样本", "核对提取结果"],
     ["stego.png", "stego.bitplane", "stego.lsb", "stego.audio", "stego.video", "stego.zerowidth",
      "stego.homoglyph", "stego.qr", "forensics.documents"]),
    ("3.1", "古典密码", "从字母编号、查表和位置变化入手",
     ("替换令字母的值发生变化，换位令位置改变。凯撒使用固定移位，维吉尼亚让密钥字母循环，栅栏按行列移动字符。",
      "用 0 到 25 表示英文字母。凯撒取模 26 使 z 回到 a。维吉尼亚中空格与标点可原样保留。解密前要核对课件的分组和大小写约定。",
      "用已知明文计算一小段，再将结果回代。双字母算法的填充和 I/J 合并会影响还原的字面拼写。"),
     ["确定字母表", "确认映射与分组", "应用逆操作", "用短样本验算"],
     ["classical.known_plain", "classical.caesar", "classical.affine", "classical.rotset", "classical.pigpen", "classical.railfence", "classical.vigenere", "classical.hill", "classical.playfair"]),
    ("3.2", "对称加密", "核对输入、密钥、分组模式与填充",
     ("输入框里的字符串需要按指定格式成为字节。AES 固定处理 16 字节的块。工作模式规定各块之间的关系，密钥和 IV 的长度也按字节计算。",
      "单字节 XOR 用同一个字节作用于每个位置。已知是单字节 XOR 时，打开对应工具，选择密文格式并查看候选结果。十六进制列可用来检查看不出文字的候选。",
      "CBC 的第一个分组用 IV，与上一块的密文关联后续分组。CTR 从计数器生成密钥流。PKCS#7 的每个新字节都等于新增字节数。",
      "在逐步运行中查看 AES 的字节代换、行移位、列混合和轮密钥加。用同一组已知参数做一次加密、解密来核对输入与输出。"),
     ["将输入读成字节", "检查模式和块长", "按算法逐轮处理", "核对输出编码"],
     ["modern.known_plain", "modern.xor_single", "modern.xor", "modern.feistel", "modern.block", "modern.padding", "modern.rc4"]),
    ("3.3", "公钥算法与数论", "通过已知参数观察模幂和点运算",
     ("公钥模数 n 为运算边界，模幂每次累乘都可先取余。RSA 教学算例用 n = 3233、e = 17、d = 2753，整数 65 经公钥运算得到 2790，再用已有私钥指数还原。正式加密使用标准 OAEP 编码。",
      "扩展欧几里得给出最大公因数及线性组合系数。互素时可以求模逆。中国剩余定理把相容余数合在同一个解中。",
      "椭圆曲线标量乘法将标量写成二进制，根据每个低位执行倍点和点加。先将输入点代入曲线方程，输出点也可以用同一方程复核。"),
     ["核对公开参数", "选择模运算", "观察中间状态", "回代验证"],
     ["modern.rsalab", "modern.numtheory", "modern.rsa_key", "modern.ecc"]),
    ("3.4", "哈希与消息认证", "从原始字节验证摘要或认证标签",
     ("哈希把任意长度的字节映射到固定长度摘要。末尾换行和 UTF-8 编码会改变摘要。SHA-256 的 256 位摘要可写成 64 个十六进制字符。",
      "HMAC 用共享密钥计算内层和外层摘要。比较可信参考值前，要核对消息字节、哈希算法与密钥。CRC 可用于检测数据损坏。",
      "长度和前缀只是识别线索。SHA-256、SHA3-256 与 BLAKE2s 都可产生同样长度的十六进制文本。"),
     ["确定原始字节", "选择摘要或 HMAC", "重算结果", "与参考值比较"],
     ["hash.toy", "hash.digest", "hash.hmac", "hash.identify"]),
    ("4", "Web 报文与输入防护", "静态观察 HTTP、编码边界与认证数据",
     ("请求行说明方法、目标、版本，响应行说明状态。HTTP 头后的空行结束头部。保留头字段的原始顺序，尤其是可能重复的 Set-Cookie。",
      "HTML 文本、HTML 属性和 URL 参数处在不同上下文，需要分别编码。查询数据库应通过绑定参数传值。读取序列化数据时校验结构与字段类型。",
      "从本地样本解析 JWT 的头与声明，依据应用的配置核对签名、受众和过期时间。HttpOnly、Secure、SameSite 分别约束脚本访问、传输和跨站请求。"),
     ["保存报文", "拆分首行与头字段", "核对编码边界", "检查认证配置"],
     ["web.authlog", "web.cookies", "web.http_inspect", "web.jwt_inspect", "encoding.html", "encoding.url"]),
    ("5", "程序文件静态阅读", "从文件头、节表、字节序定位数据",
     ("ELF 文件头给出位数和字节序。PE 先有 DOS 头，再通过偏移定位 PE 签名。先判断结构，再将偏移与实际文件大小比较。",
      "程序里可打印字符往往是常量、日志或表名。结合文件偏移与节范围查看，避免把偶然命中的字节当成有效字符串。",
      "机器字的字节序会改变存储顺序。静态查看不会执行附件。读 pyc 前先用魔数确认解释器版本。"),
     ["读取文件头", "辨认位数和字节序", "定位节及字符串", "核对偏移范围"],
     ["reverse.rotate", "reverse.fileinfo", "reverse.pyc", "forensics.hexview", "forensics.strings", "pwn.pack"]),
    ("6", "二进制内存与边界", "理解宽度、地址表示及常见保护",
     ("固定宽度的整数范围由位数和有无符号决定。符号扩展与字节序是独立概念。读取长度字段前核对剩余字节数和整数上限。",
      "栈上的局部变量有固定容量。读写前验证长度，使用带容量的接口。NX、栈保护、PIE 和 RELRO 分别保护不同的运行时边界。",
      "构建产物可以用 ELF 检查工具核对保护标志。结合编译参数和运行平台控制测试结论。"),
     ["明确位宽", "核查长度边界", "读取保护标志", "复核构建参数"],
     ["pwn.pack", "pwn.checksec", "reverse.fileinfo"]),
    ("7", "二进制加固与审计", "检查对象生命周期、链接权限及加固证据",
     ("动态内存分配与释放需有一致的所有权定义。释放后清理仍可达的引用，避免重复释放。给输入分配空间前检查长度与元素大小的乘积。",
      "全 RELRO 常结合链接表只读与启动时完成绑定。PIE 支持随机化模块基址。保护标志需要结合程序头和动态段一起判断。",
      "使用地址检测器、边界测试和错误路径审计复核安全性。当输入校验错误时，记录完整的复现条件与修复后的可验证行为。"),
     ["检查缓冲区尺寸", "确认所有权与生命周期", "检查构建保护", "验证错误路径"],
     ["pwn.bounds", "pwn.checksec", "pwn.pack", "reverse.fileinfo"]),
    ("8", "工业协议流量阅读", "从只读记录中识别报文层次和地址",
     ("Modbus TCP 的 MBAP 头包含事务标识、协议标识、长度和单元号，功能码及数据随后出现。关注字段所占字节，读寄存器时每个寄存器宽两个字节。",
      "串行帧常带 CRC，用于检查传输差错。S7 通信可先看 TPKT 总长度，再看 COTP 与应用数据。先对照长度，再阅读字段。",
      "比较同一记录中的请求与响应，按事务 ID 配对。描述读操作所返回的单位数和字节数，并记录状态码。"),
     ["找到协议头", "计算首部与数据长度", "读取功能与单位", "配对请求与响应"],
     ["ics.modbus", "ics.rtu", "ics.s7", "ics.reference", "forensics.pcap"]),
]

def build_study(available):
    lessons = [
        {"id": chapter, "title": title, "summary": summary, "paragraphs": paragraphs, "steps": steps,
         "tools": [tool for tool in tools if tool in available]}
        for chapter, title, summary, paragraphs, steps, tools in LESSONS
    ]
    scripts = build_scripts()
    courses = build_courses(scripts, available)
    manuals = guides()
    script_ids = {script["id"] for script in scripts}
    if missing := {item["snippet"] for item in manuals} - script_ids:
        raise ValueError(f"手册引用了缺失的代码示例 {sorted(missing)}")
    book = build_book(available, scripts)
    return {"courses": courses, "book": book, "start": START, "lessons": lessons, "scripts": scripts, "scriptArchive": script_archive(scripts, book),
            "guides": manuals, "guideArchive": guide_archive(), "resources": resources(), "resourceChecked": CHECKED}
