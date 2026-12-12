"""按用户提供的五页目录整理的主题、页码和离线学习入口。"""

from .section_tools import assignments

CHAPTERS = ["CTF 入门", "安全杂项", "隐写术", "密码学基础", "Web 安全", "软件逆向工程", "PWN 入门", "PWN 进阶", "工业控制系统安全"]


def topic(key, page, title, note, tools="", scripts="", children="", kind="动手操作"):
    sections = []
    for index, entry in enumerate(children.split("|") if children else []):
        start, label = entry.split(" ", 1)
        sections.append({"id": f"{key}.{index}", "page": int(start), "title": label})
    return {"id": key, "page": page, "title": title, "note": note, "kind": kind,
            "tools": tools.split(), "scripts": scripts.split(), "sections": sections}


# Each numbered entry references the starting page in the supplied edition.
TOPICS = [
    topic("0.0", 1, "CTF 比赛的历史", "CTF 是 Capture The Flag 的缩写。赛前先了解计分、时间和允许使用的工具，保留规则副本。", kind="入门"),
    topic("0.1", 1, "常见赛制", "解题赛通常按完成项目得分，攻防赛还涉及服务可用性和团队分工。先在比赛说明中确认赛制。", kind="入门"),
    topic("0.2", 3, "国内外比赛", "核对比赛时区、截止时间和提交方式。UTC 是世界协调时，东八区比 UTC 快八小时。", "misc.timestamp", "timezone-utc"),
    topic("0.3", 4, "战队与协作", "为每条记录写下文件名、来源、操作和结果。交接时传递原件的摘要和处理副本，避免重复尝试。", "hash.file", "result-record"),
    topic("0.4", 7, "实验环境与脚本", "本页内置 Python 3。先运行一段示例，核对输出，再改一行。需要虚拟机或 Docker 时要提前在本机备好镜像。",
          "misc.py2check encoding.ascii", "number-forms file-read decode-error slice file-lines chunk-bytes", "7 虚拟机|9 Python 脚本环境|11 Docker 使用环境"),
    topic("1.0", 13, "安全杂项概览", "拿到文字先看字符集和长度，拿到文件先看文件头。每完成一次转换，都保留上一步输入。",
          "encoding.magic encoding.text_ops misc.flagsearch forensics.filetype", "file-signatures byte-entropy"),
    topic("1.1", 13, "常见编码与解码", "数字串先用空格分组尝试进制。看见等号结尾时可试 Base64、Base32。十六进制转义只作字节阅读，未知代码不要执行。",
          "encoding.magic encoding.ascii encoding.ascii_table encoding.radix encoding.unicode encoding.corevalues encoding.bases encoding.charsets encoding.base64 encoding.base32 encoding.base16 encoding.base58 encoding.base62 encoding.base85 encoding.base91 encoding.base92 encoding.quoted_printable encoding.uuencode encoding.xxencode encoding.url encoding.morse encoding.jsfuck encoding.brainfuck",
          "byte-bases base64 base32 hex quoted-printable percent-text text-codecs base64url base85 binary-text utf16-bom",
          "13 ASCII|15 Base64|18 Base32|18 Base16|18 其他 Base 系列|21 Shellcode 字节表示|22 Quoted-printable|22 UUencode|23 XXencode|24 URL|24 摩斯|25 JSFuck|26 Brainfuck|28 编码类型识别"),
    topic("1.2", 30, "网络流量分析", "只打开已保存的捕获文件。先找会话、方向和协议，再核对各层的长度。TLS 工具读取外层记录，USB 工具接受已提取的 HID 字节。无线、Telnet 和 FTP 可从协议概览与已保存数据入手。",
          "forensics.pcap forensics.usb forensics.tls web.http_inspect", "pcap-summary dns-header tls-size http-parts network cidr-range",
          "31 网络协议基础|33 Wireshark|42 流量分析流程|44 ICMP|45 Telnet|47 FTP|48 DNS|50 HTTP|59 USB|60 TLS|62 IEEE 802.11"),
    topic("1.3", 65, "日志分析", "先统一时区，再统计响应码与事件。按时间顺序核对同一来源的失败峰值时，先匿名化账号和来源。",
          "forensics.logs web.authlog misc.timestamp", "log timezone-utc login-window timestamp jsonl csv csv-json", "65 Web 日志|70 系统设备日志"),
    topic("1.4", 75, "电子取证", "先给原件计算摘要。对镜像副本按扇区与字节定位，按文件头查找片段。内存样本可查看字节与字符串，完整系统状态仍需专门取证环境。",
          "hash.file forensics.filetype forensics.carve forensics.hexview forensics.offset forensics.strings", "file-hash sector ascii-offsets first-diff hexview sqlite-header",
          "77 常用技术|77 文件恢复|79 磁盘取证|81 内存取证"),
    topic("1.5", 84, "压缩文件与校验", "先对照中央目录和本地头的声明。CRC32 用于检查传输损坏。保护敏感归档时使用现代加密、独立长口令和安全备份。忘记口令时优先查找自己的备份与恢复资料。",
          "forensics.zip hash.file hash.toy", "zip-flags zip-crc crc toy-collision zip gzip-info tar-entries",
          "84 ZIP 格式|87 伪加密|89 压缩包密码爆破风险|91 CRC 碰撞与校验|93 已知明文风险", "结构与防护"),
    topic("1.6", 95, "信息搜集与检索", "断网时对本地资料做关键词检索。记录首次出现位置及其上下文，复查源文件和大小写。",
          "forensics.strings forensics.hexview", "line-search marker-find text-counts", "95 信息搜集|97 搜索引擎与关键词", "离线替代"),
    topic("2.0", 99, "隐写术概览", "载体是图片、音频或文档本身。先核对文件格式和元数据，再检查像素、采样值或不可见字符。",
          "forensics.filetype forensics.documents", "file-signatures"),
    topic("2.1", 100, "图像隐写", "先看图片尾部和元数据，再看 RGB 各通道的最低位。若位流无法按 8 位分组，试不同起点。PNG 头部校验匹配后还要检查实际像素。",
          "stego.png stego.jpg stego.gif stego.bitplane stego.lsb stego.bitalign stego.combine stego.pixels stego.img2pixels",
          "png-height png-chunks gray-planes bit-offsets pixel-sizes gif png bmp-size",
          "101 常见图像隐写|102 PNG|106 JPG|110 GIF|115 图像隐写分析|124 图像隐写进阶|133 像素值转换"),
    topic("2.2", 133, "音频隐写", "先记下采样率、声道与位深。波形横轴表示时间，频谱横轴表示频率。对 PCM 数据可检查低位与双音按键。MP3 支持帧头检查。",
          "stego.audio stego.bitalign", "wave pcm-levels bit-offsets", "135 常见音频格式|137 波形|138 频谱|139 音频 LSB|141 MP3|144 拨号音识别 DTMF|146 音频总结"),
    topic("2.3", 147, "视频隐写", "使用浏览器能解码的视频，按时间定位画面，导出静帧后交给图像工具。先确认浏览器支持这种容器和编解码器。",
          "stego.video stego.bitplane", "gray-planes"),
    topic("2.4", 148, "文本与文档隐写", "先检查零宽字符、行尾空白和相似字形。Word 看隐藏标志，PDF 先查文件头和属性。保留原始排版。",
          "stego.zerowidth stego.whitespace stego.homoglyph forensics.documents", "unicode visible-whitespace pdf normalize-nfc",
          "149 文本内容|149 Word|151 PDF"),
    topic("2.5", 154, "二维码", "识别时保留定位图案和四周空白。尝试旋转或对齐前保留原图，读出文字后再决定是否需要解码。只读取内容，不自动访问网址。",
          "stego.qr stego.pixels", "pixel-sizes", "156 基础与工具|156 画图|158 修复与识别"),
    topic("3.0", 161, "密码学简介", "编码规定怎样表示字节，加密需要密钥，哈希得到摘要。先判断手里的内容属于哪一种。",
          "encoding.magic hash.identify modern.xor", "bytes bit-space hash"),
    topic("3.1", 161, "古典密码", "字母频率相同但位置变化时先看栅栏。字母整体平移时先看凯撒。换位与替换都可能产生多条可读结果，保留所有候选并核对完整句子。",
          "classical.known_plain classical.railfence classical.caesar classical.rot classical.rotset classical.atbash classical.pigpen classical.bacon classical.substitution classical.frequency classical.affine classical.vigenere classical.hill classical.playfair classical.polybius classical.keyboard",
          "kpa-caesar kpa-vigenere kpa-affine kpa-hill fence-lines fence-zigzag caesar-all rot-visible rot-combined pigpen-grid bacon-pairs affine-all period-ioc caesar-shift vigenere-key",
          "163 栅栏|165 凯撒|166 ROT 位移|169 Atbash|170 猪圈|171 培根|171 简单替换|173 仿射|174 单表代换总结|176 多表代换|177 维吉尼亚|179 希尔"),
    topic("3.2", 184, "对称密码", "单字节异或只有 256 种可能，得分只帮助排序。分组密码要先弄清密钥、工作模式、填充和 IV。读 Feistel 表格时，逐轮对照左右两半。",
          "modern.known_plain modern.xor_single modern.xor modern.rc4 modern.feistel modern.block modern.padding",
          "kpa-xor kpa-single kpa-repeat xor-single xor-known-steps feistel-demo padding pkcs7-unpad xor",
          "185 基本模型|185 流密码与分组密码|186 XOR|190 RC4|191 Feistel|194 DES|195 AES|196 填充|197 分组模式"),
    topic("3.3", 206, "非对称密码", "使用已给小整数验算模幂、模逆和曲线点。比较参数复用和弱参数的风险，真实系统应使用独立密钥、标准曲线和随机化填充。目录中的攻击主题在这里对应数学基础和防护。",
          "modern.rsalab modern.numtheory modern.rsa_key modern.ecc", "rsa-params gcd-steps extended-gcd crt-pair point-double pow inverse rsa dh-demo pem-der der-tlv",
          "206 RSA 基础|208 模数 N 相关风险|212 指数 e 相关风险|214 私钥 d 相关风险|215 广播风险|217 ECC 基础|218 ECC 加密|219 Pohlig–Hellman|220 Smart 攻击", "原理与验算"),
    topic("3.4", 220, "哈希函数", "摘要长度相同也可能来自不同算法。先在固定的十六张卡片中观察短摘要碰撞，再对已知样本核对 SHA-256。消息认证可用标准 HMAC，避免自己拼接密钥与消息。",
          "hash.toy hash.digest hash.hmac hash.identify hash.file", "toy-collision hash verify-hash hmac-verify pbkdf2 hmac sha-family blake2s",
          "221 基本模型|221 MD5|223 长度扩展风险"),
    topic("4.0", 228, "Web 与 HTTP", "先把已保存的报文分成首行、头部、空行与正文。Content-Length 用字节计数，换行也会占字节。",
          "web.http_inspect encoding.url", "http-parts http-length http", "229 概述|229 HTTP 基础|231 环境与工具"),
    topic("4.1", 241, "Web 信息与资产记录", "按自有资产清单、保存的访问日志与响应头做核对。响应头中的产品名可以配置，不能单靠它判断真实版本。",
          "forensics.logs web.http_inspect", "log line-search", "241 端口扫描|246 目录探测|247 指纹识别", "离线审计"),
    topic("4.2", 258, "暴力破解风险与认证防护", "大量失败可能是自动重试，也可能是异常登录。用脱敏日志对照账号、来源和时间。重复参数要明确取值规则，密钥与令牌应使用系统安全随机源。字典会收窄猜测范围，使用随机长口令、独立盐和多因素认证来降低风险。",
          "web.authlog forensics.logs web.jwt_inspect hash.toy", "login-window login-counts query-counts bit-space pbkdf2",
          "258 用户名与密码爆破风险|264 参数爆破风险|268 密钥爆破风险|271 随机数爆破风险|275 字典", "原理与防护"),
    topic("4.3", 277, "PHP 类型与比较", "先验证输入类型，再比较内容。空串、数字零、布尔值在宽松比较时可能产生意外结果。对身份标识使用明确的类型和严格比较。",
          "misc.json", "json result-record", "277 PHP 代码基础|280 弱类型", "原理与防护"),
    topic("4.4", 283, "上传文件校验", "文件扩展名和客户端给出的 MIME 类型都需核对。服务端按允许类型解析内容，限制文件大小，独立命名并保存在不可执行的目录。",
          "forensics.filetype forensics.hexview hash.file", "file-signatures file-hash",
          "287 前端 JavaScript 检查|288 MIME-Type|288 黑名单|289 .htaccess|290 后缀名|291 图片复合内容|296 其他类型", "原理与防护"),
    topic("4.5", 296, "SQL 注入防护", "查询模板和输入值应分开传递。使用数据库驱动的参数绑定，表名和排序字段用固定允许列表。把详细错误留在受控日志中。",
          "encoding.url forensics.logs", "query-counts url", "297 SQL 注入|297 类型|300 实例分析|306 SQLmap|307 宽字节|309 WAF|310 文件权限|313 错误信息", "原理与防护"),
    topic("4.6", 317, "文件包含与路径边界", "让外部输入只选择预先定义的文件代号。读取前核对规范化后的路径和目录边界，避免把未知内容当作程序执行。",
          "forensics.filetype", "file-signatures", "321 PHP filter|322 文件包含类型|322 截断与 phar", "原理与防护"),
    topic("4.7", 324, "命令执行边界", "优先用语言提供的文件和字符串接口。需要调用子进程时固定程序、分开传递各个参数，并限制权限。",
          "forensics.logs", "line-search", "332 危险函数|333 无参数 RCE", "原理与防护"),
    topic("4.8", 338, "CSRF 与 XSS 防护", "CSRF 关心请求是否来自用户真实意图，XSS 关心输入有没有被当作页面代码。核对会话属性、请求令牌和输出位置对应的转义规则。",
          "web.cookies web.http_inspect encoding.html", "cookie-check html-entities", "338 CSRF|340 CSRF 防御|344 XSS", "原理与防护"),
    topic("4.9", 344, "SSRF 与出站访问", "服务器按用户输入访问地址时，应限定业务需要的目标、协议和端口。每次解析和重定向都要重新核对，并限制出站网络。",
          "encoding.url", "url-policy", kind="原理与防护"),
    topic("5.0", 347, "软件逆向工程简介", "从源代码到可执行文件通常要经过编译和链接。文件格式和处理器架构决定了如何阅读它。",
          "reverse.fileinfo", "elf", "347 软件是怎么生成的|349 软件逆向工程的定义及目标|349 软件逆向工程的发展史"),
    topic("5.1", 350, "逆向学习入口", "先认格式，提取可见字符串，记录每个字符串出现的文件偏移，保留原件摘要。未知文件只做静态阅读。",
          "forensics.filetype forensics.strings", "ascii-offsets", "350 特点|351 资料阅读"),
    topic("5.2", 352, "静态分析", "从 ELF 或 PE 文件头查架构与节表，再核对数据所在区域。某个常数可能属于多种算法，需要结合相邻信息复核。",
          "reverse.fileinfo reverse.algo reverse.pyc forensics.hexview", "elf first-diff", "352 原理与技巧|355 常用工具|359 静态分析实例"),
    topic("5.3", 383, "调试与汇编阅读", "先分清字节、字和寄存器宽度。用 90 d2 观察循环右移，先猜首字节，再逐步核对。这里只做指令速查和数据演算。",
          "reverse.asm reverse.rotate pwn.pack", "rotate-byte packed-ints endian", "383 调试技巧|384 汇编|392 OllyDbg|399 GDB|403 IDA 本地|407 IDA 远程", "指令与验算"),
    topic("6.0", 410, "PWN 简介", "理解运行时内存如何存放整数与字节，复核程序是否先检查输入长度。", "pwn.pack pwn.bounds", "packed-ints", kind="原理与防护"),
    topic("6.1", 410, "二进制安全基础", "从可信的本机构建副本读取文件结构和编译加固信息，结合平台判断。", "reverse.fileinfo pwn.checksec", "elf", kind="原理与防护"),
    topic("6.2", 414, "栈与函数调用", "局部对象有明确容量。为字符串的结束标记预留空间，写入前检查长度。检查编译保护时，把可执行文件类型与实际部署配置一起记录。",
          "pwn.bounds pwn.checksec reverse.asm", "bounds packed-ints",
          "415 认识栈结构|415 函数调用|418 Linux 基本保护|419 返回地址|421 Shellcode|423 单函数 ROP|427 两函数 ROP|431 多函数 ROP|433 ret2syscall|437 动态链接|442 64 位程序|443 libc 版本", "原理与防护"),
    topic("6.3", 443, "格式化字符串边界", "将显示模板固定在程序中，把外部文字作为数据传入。审计日志时检查敏感值是否被意外写出。",
          "forensics.strings", "line-search", "443 格式化原理|446 风险|447 栈信息泄露|448 内存信息泄露|450 内容覆盖|456 64 位差异|456 综合风险", "原理与防护"),
    topic("6.4", 457, "运行时加固", "用 ELF 防护检查复核编译产物，结合源码边界检查与编译设置分析。工具只能读取文件中可见的标志。",
          "pwn.checksec", "bounds", "457 控制流|463 ROP 链|463 Canary|472 初始化过程|474 动态解析", "原理与防护"),
    topic("6.5", 484, "栈与格式化字符串总结", "复核输入长度、固定输出格式、敏感字段、编译保护，并给每项保留验证记录。",
          "pwn.bounds pwn.checksec", "bounds", kind="原理与防护"),
    topic("7.0", 485, "堆管理器", "动态分配给对象分配空间，释放结束其生命周期。记录谁拥有对象、最后一次使用与释放的时间。",
          "pwn.bounds", "object-lifetime", "485 ptmalloc|486 malloc 和 free|487 内存分配与系统调用", "原理与防护"),
    topic("7.1", 488, "堆数据结构", "chunk 是分配器管理的内存单元，bin 是组织空闲单元的结构。实现会随运行库版本变化，先确认术语和平台。",
          "pwn.bounds", "bounds", "488 malloc_chunk|490 bin|492 fast bin|493 small bin|495 large bin|496 unsorted bin|497 bin 总结", "原理与防护"),
    topic("7.2", 497, "malloc 分配", "分配前核对元素计数与单项字节数，做乘法前先与容量上限比较。分配失败时不得继续读写。",
          "pwn.bounds", "bounds", "497 libc 分配入口|499 fast bin|500 small bin|501 large bin 1|503 unsorted bin|504 large bin 2|506 更大块|506 top chunk|507 总结", "原理与防护"),
    topic("7.3", 507, "free 释放", "约定唯一负责人释放对象，处理所有错误路径。释放后把可达引用一起清理。", scripts="object-lifetime", kind="原理与防护"),
    topic("7.4", 508, "堆使用风险", "每次访问前确认对象仍存活，读写范围仍在分配区间内。异常处理和正常返回要遵循相同所有权规则。",
          "pwn.bounds", "object-lifetime bounds", "508 House of Prime|509 House of Lore|509 House of Spirit|512 House of Force|514 House 系列总结", "原理与防护"),
    topic("7.5", 514, "链表完整性", "修改数据结构前要验证引用和所有权。依赖库及时升级，同时对删除操作做重复调用测试。",
          scripts="object-lifetime", children="514 unlink|524 fast bin|526 unsorted bin", kind="原理与防护"),
    topic("7.6", 526, "边界与重复释放", "从零编号的长度 N 数组，最后可用位置是 N−1。逐一核对空输入、恰好填满以及需要结束标记这三种情况。",
          "pwn.bounds", "bounds object-lifetime", "530 off by one|533 off by null|536 fast bin 重复释放", "原理与防护"),
    topic("7.7", 542, "调试与记录", "在自己的构建中保存调试记录，按对象名称、创建和释放顺序检查异常。", scripts="object-lifetime", kind="原理与防护"),
    topic("7.8", 545, "tcache 与对象生命周期", "线程缓存可减少分配时的开销。每个对象只释放一次，跨线程共享时需要明确同步规则。版本差异应查对应的库与构建信息。",
          scripts="object-lifetime bounds", children="547 数据结构与源码|549 tcache dup 2.27|551 重复释放 2.27|551 tcache dup 2.29|551 重复释放 2.29|557 stash unlink 2.29|560 stash unlink plus|562 stash unlink plus plus|566 large bin 1|569 large bin 2|569 tcache 2.31|572 总结", kind="原理与防护"),
    topic("7.9", 572, "补丁核对", "记录更新前后版本、可信摘要和边界测试结果。用副本复查字节变化，保存回退所需的原始文件。",
          "hash.file forensics.hexview", "first-diff file-hash", "573 数据变化|575 段变化|578 指令变化|580 逻辑变化|582 总结", "结构与防护"),
    topic("8.0", 583, "工业控制系统概述", "从离线资料区分现场设备、控制器和监控界面，记录每个字段的来源和单位。不要用真实设备试验。",
          "ics.reference", "modbus", "583 定义|586 安全模式|588 组成|601 架构", "离线阅读"),
    topic("8.1", 607, "控制系统编程", "梯形图用触点与线圈表示逻辑关系，指令表用顺序指令表达。先找输入、输出与扫描周期，再看逻辑。",
          "ics.reference", children="608 梯形图|635 指令表|650 其他编程语言|655 常见工程文件", kind="离线阅读"),
    topic("8.2", 656, "通信协议", "只在保存的样本上按层区分协议。Modbus TCP 看头部长度和事务号，RTU 看帧尾 CRC，S7 对照 TPKT 与应用层字段。",
          "ics.modbus ics.rtu ics.s7 ics.reference", "modbus rtu-check", "656 Modbus|689 西门子 S7|690 其他工控协议", "离线阅读"),
    topic("8.3", 697, "PLC 风险管理", "在资产清单中记录供应商、固件和维护时间，使用可信摘要复核备份。所有变更遵循现场安全与维护流程。",
          "hash.file", "file-hash", kind="原理与防护"),
]

# Each entry pairs the standalone code with a relevant tool, and optionally
# overrides its first example for the one-click demo on the enumeration page.
EXAMPLES = {
    "xor-single": ("modern.xor_single", {"view": "全部 256 项"}),
    "caesar-all": ("classical.caesar", {"text": "Khoor!"}),
    "affine-all": ("classical.affine", {}),
    "fence-lines": ("classical.railfence", {"text": "HLOEL"}),
    "fence-zigzag": ("classical.railfence", {"text": "HOELL", "variant": "W 型"}),
    "rot-visible": ("classical.rotset", {}),
    "rot-combined": ("classical.rotset", {"text": "Khoor-47", "alphabet": "字母和数字分别移位"}),
    "period-ioc": ("classical.vigenere", {"mode": "无密钥破解", "text": "ABC" * 12}),
    "byte-bases": ("encoding.bases", {}),
    "bit-offsets": ("stego.bitalign", {}),
    "rotate-byte": ("reverse.rotate", {}),
    "toy-collision": ("hash.toy", {}),
    "png-height": ("stego.png", {}),
    "gray-planes": ("stego.bitplane", {"all_bits": True}),
    "pixel-sizes": ("stego.pixels", {"text": "011000011000110011001100"}),
    "bacon-pairs": ("classical.bacon", {"text": "000100000010011", "symbols": "0 和 1", "both": True}),
    "text-codecs": ("encoding.charsets", {}),
}
# The second value selects a registered, tested sample in the corresponding tool.
KNOWN = {
    "kpa-xor": ("modern.known_plain", 0), "kpa-single": ("modern.known_plain", 1),
    "kpa-repeat": ("modern.known_plain", 2), "kpa-caesar": ("classical.known_plain", 0),
    "kpa-vigenere": ("classical.known_plain", 1), "kpa-affine": ("classical.known_plain", 2),
    "kpa-hill": ("classical.known_plain", 3),
}
RELATED = {
    "feistel-demo": "modern.feistel", "pigpen-grid": "classical.pigpen", "rsa-params": "modern.rsalab",
    "point-double": "modern.ecc", "tls-size": "forensics.tls", "sector": "forensics.offset",
    "zip-flags": "forensics.zip", "login-window": "web.authlog", "login-counts": "web.authlog",
    "cookie-check": "web.cookies", "bounds": "pwn.bounds", "object-lifetime": "pwn.bounds",
    "rtu-check": "ics.rtu", "query-counts": "encoding.url", "url-policy": "encoding.url",
    "bit-space": "hash.toy",
}


def build_book(available, scripts):
    ids = {s["id"] for s in scripts}
    named_tools = {key for t in TOPICS for key in t["tools"]}
    named_scripts = {key for t in TOPICS for key in t["scripts"]}
    enum_ids = {s["id"] for s in scripts if s["group"] == "爆破与枚举"}
    if {s["id"] for s in scripts if s["group"] == "已知明文"} != set(KNOWN):
        raise ValueError("已知明文专题与代码库不一致")
    if enum_ids != set(EXAMPLES):
        raise ValueError("枚举专题必须包括全部枚举示例")
    # QR and video tools are provided by browser APIs only.
    missing = named_tools.union(RELATED.values(), (pair[0] for pair in EXAMPLES.values())) - available - {"stego.qr", "stego.video"}
    if missing:
        raise ValueError(f"目录缺少工具 {sorted(missing)}")
    if missing := (named_scripts | set(RELATED)) - ids:
        raise ValueError(f"目录缺少代码 {sorted(missing)}")
    for s in scripts:
        key = s["id"]
        if key in EXAMPLES:
            s["tool"], s["demo"] = EXAMPLES[key]
        elif key in KNOWN:
            s["tool"], s["knownIndex"] = KNOWN[key]
        elif key in RELATED:
            s["tool"] = RELATED[key]
    links = assignments(browser="stego.qr" in available)
    expected = {row["id"] for topic in TOPICS for row in topic["sections"]}
    if links.keys() != expected:
        raise ValueError(f"教材工具对应关系不完整 {sorted(links.keys() ^ expected)}")
    if missing := {item["tool"] for item in links.values()} - available:
        raise ValueError(f"下级条目缺少工具 {sorted(missing)}")
    topics = []
    for topic in TOPICS:
        sections = [{**row, **links[row["id"]]} for row in topic["sections"]]
        tools = dict.fromkeys([k for k in topic["tools"] if k in available] + [row["tool"] for row in sections])
        extra = [s["id"] for s in scripts if s.get("topic") == topic["id"]]
        topics.append(dict(topic, tools=list(tools), sections=sections, scripts=topic["scripts"] + extra))
    return {"chapters": CHAPTERS, "topics": topics}
