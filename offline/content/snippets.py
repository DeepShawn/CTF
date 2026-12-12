"""Build runnable examples from the reusable, standard-library modules."""

import ast
import base64
import contextlib
import inspect
import io
import zipfile
from pathlib import Path

from .courses import guide

from examples.ctfkit_examples import analysis, basics, crypto, encoding, files, inspection
from examples.ctfkit_examples import enumerate_data as enum

ROOT = Path(__file__).resolve().parents[1]

# The last argument is a literal call using classroom sample data.
CATALOG = (
    ("number-forms", "Python 入门", "在十进制、十六进制和二进制之间换算", "第 2 个参数是输入进制。把 `2a` 按十六进制读成整数 42，再用 `hex` 和 `bin` 改变显示方式。", basics.number_forms, "'2a', 16"),
    ("slice", "Python 入门", "读取字符串指定范围", "索引从 0 开始。`[1:4]` 取位置 1、2 和 3。先打印长度，再对照截取结果。", basics.take_slice, "'ABCDE', 1, 4"),
    ("file-read", "Python 入门", "按字节读取文件开头", "先在临时目录写入演示文件，再用 `rb` 读取前 4 字节。复用时把 `path` 指向自己的文件副本。", basics.file_prefix, "path, 4"),
    ("file-lines", "Python 入门", "按行读取 UTF-8 文本", "先创建一个含中文的示例文件，再用 `enumerate` 给每行编号。便于记录原文中的位置。", basics.file_lines, "path"),
    ("text-counts", "Python 入门", "统计重复行出现的次数", "先用 `splitlines()` 划分行，再用 `Counter` 按文字累计。可与终端 `sort | uniq -c` 的计数对照。", basics.text_counts, "'apple\\npear\\napple\\n'"),
    ("decode-error", "Python 入门", "定位 UTF-8 解码错误的字节", "尝试解码 `41 ff 42`。异常给出从零开始的偏移 1，十六进制 `ff` 是这里遇到的第一个无效字节。", basics.decode_or_report, "bytes.fromhex('41 ff 42')"),
    ("chunk-bytes", "Python 入门", "按固定长度分组查看字节", "每次移动 `width` 个字节。最后一组可以不足指定宽度，结果会保留它的起始位置。", basics.chunk_bytes, "b'ABCDE', 2"),
    ("result-record", "Python 入门", "在结果字典中添加新字段", "保留已有文件名，再记录字节数。字典适合把多个中间量放在同一个输出中。", basics.insert_record, "{'name': 'sample.txt'}, 'bytes', 3"),
    ("base64", "编码", "Base64 转为文字", "先还原字节，再把字节按 UTF-8 读成文字。输出是 Hello。", encoding.base64_text, "'SGVsbG8='"),
    ("hex", "编码", "十六进制转文字", "每两个十六进制数字是一个字节。示例会将 48 69 读成 Hi。", encoding.hex_text, "'48 69'"),
    ("bytes", "编码", "UTF-8 字节与长度", "字符数与字节数可能不同。海是一个字符，UTF-8 占三个字节。", encoding.utf8_bytes, "'海'"),
    ("base32", "编码", "Base32 往返", "用同一规则编码和解码，核对末尾的填充符。", encoding.base32_roundtrip, "'Hi'"),
    ("url", "编码", "读取 URL 参数", "从字符串取出查询参数及重复键，适合查看保存的 HTTP 报文。", encoding.url_parameters, "'https://example.test/?page=2&tag=A&tag=B'"),
    ("endian", "编码", "大小端整数", "小端先存最低有效字节。对同一组字节分别读两种结果。", encoding.integer_orders, "'12 34 56 78'"),
    ("unicode", "编码", "打印 Unicode 码点", "当内容看起来相同，用 U+ 编号确认夹在字符间的不可见符号。", encoding.codepoints, "'A\\u200b海'"),
    ("json", "编码", "整理 JSON", "解析文本并按键名排序。JSON 输入需要双引号包围属性名。", encoding.pretty_json, "'{\"name\":\"样本\",\"count\":2}'"),
    ("base64url", "编码", "解码 URL 安全 Base64", "先补齐末尾的等号，再按 URL 安全字符表解码。输出中 `fb ff` 是原始字节。", encoding.base64url_bytes, "'-_8'"),
    ("base85", "编码", "Base85 编码和还原", "选定同一种 Base85 字符表后，分别观察编码文本与恢复后的原文。", encoding.base85_roundtrip, "'Hello'"),
    ("binary-text", "编码", "二进制分组转文字", "每个八位分组对应一个字节，按 UTF-8 读回。01001000 是十六进制 `48`，代表字母 H。", encoding.bits_text, "'01001000 01101001'"),
    ("quoted-printable", "编码", "解码 Quoted-Printable", "每个 `=HH` 是一个十六进制字节。解码后再按 UTF-8 解释中文。", encoding.quoted_printable_text, "b'=E6=B5=B7'"),
    ("percent-text", "编码", "读取百分号转义的字节", "`%E6%B5%B7` 解成三个字节，再读作「海」。普通百分号解码会保留输入中的加号。", encoding.percent_text, "'%E6%B5%B7+OK'"),
    ("utf16-bom", "编码", "由 BOM 判断 UTF-16 字节序", "开头 `ff fe` 表示小端。剩余 `48 00` 和 `69 00` 分别对应 H 和 i。", encoding.utf16_with_bom, "bytes.fromhex('ff fe 48 00 69 00')"),
    ("normalize-nfc", "编码", "比较 Unicode 规范化前后的字节", "字母 e 与组合重音可以写成两个码点。NFC 会把这个组合变为一个码点，UTF-8 字节随之改变。", encoding.normalize_nfc, "'e\\u0301'"),
    ("visible-whitespace", "编码", "把不可见的空白显示出来", "将空格和控制字符标成可见记号。`<CR><LF>` 表示一组 Windows 行尾。", encoding.visible_whitespace, "'A B\\tC\\r\\nD'"),
    ("packed-ints", "编码", "用 struct 打包大小端整数", "格式 `>Hb` 表示大端无符号短整数加一个有符号字节。把打包后的字节按相同规则读回来。", encoding.packed_ints, "0x1234, -2"),
    ("html-entities", "编码", "还原 HTML 字符引用", "用标准库读取命名和数字实体。输出是普通文字，可用来检查保存的网页片段。", encoding.html_entity_text, "'&lt;A&gt; &amp; &#x6D77;'"),
    ("hash", "密码学", "计算 SHA-256", "摘要是固定长度的字节指纹。对 abc 输出 64 个十六进制数字。", crypto.sha256_text, "'abc'"),
    ("hmac", "密码学", "用已有密钥计算 HMAC", "把消息和双方已有的密钥作为字节传入，得到认证标签。", crypto.hmac_tag, "b'hello', b'classroom'"),
    ("verify-hash", "密码学", "核对 SHA-256 摘要", "用可信来源的摘要重新验算。True 表示两组摘要相同。", crypto.verify_digest, "b'abc', 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'"),
    ("xor", "密码学", "已知密钥的字节异或", "同一密钥异或两次会得到原字节。输出字节可另用十六进制查看。", crypto.xor_bytes, "bytes.fromhex('5a'), bytes.fromhex('0f')"),
    ("padding", "密码学", "PKCS#7 填充", "填充字节的值等于补入的字节数。按 8 字节对齐时，Hi 后面有六个 06。", crypto.pkcs7_bytes, "b'Hi', 8"),
    ("pow", "密码学", "计算模幂", "`pow` 的第三项是模数。用小整数验算 9 的 5 次方除以 23 的余数。", crypto.modular_power, "9, 5, 23"),
    ("inverse", "密码学", "计算模逆", "7 与 26 互素。结果乘 7 后除以 26，余数应为 1。", crypto.modular_inverse, "7, 26"),
    ("rsa", "密码学", "RSA 已知参数验算", "用课件中的小整数演示加密和还原。这里已知公钥与私钥指数。", crypto.rsa_roundtrip, "65, 3233, 17, 2753"),
    ("crc", "密码学", "计算 CRC32 校验值", "用于确认文件传输是否损坏。123456789 是常见公开校验向量。", crypto.crc32_checksum, "b'123456789'"),
    ("pbkdf2", "密码学", "用已知口令派生演示密钥", "固定演示密钥和盐可以复算。实际使用时，盐应为独立随机值。", crypto.derive_test_key, "b'example phrase', b'ctfkit-public-salt'"),
    ("gcd-steps", "密码学", "观察欧几里得算法的每次取余", "每行依次显示被除数、除数、整数商与余数。余数为零时，当时的除数就是最大公因数。", crypto.gcd_trace, "48, 18"),
    ("extended-gcd", "密码学", "回代核对扩展欧几里得的系数", "返回最大公因数及系数 `x`、`y`。把它们代回 `30*x + 18*y`，结果应等于最大公因数。", crypto.extended_gcd, "30, 18"),
    ("crt-pair", "密码学", "合成两条同余条件", "求一个除以 3 余 2、除以 5 余 3 的最小非负数。结果为 8，每增加 15 都满足这两条条件。", crypto.crt_pair, "2, 3, 3, 5"),
    ("xor-known-steps", "密码学", "逐字节核对已知密钥的 XOR", "位置从 0 开始。每步展示输入字节、同一个已知密钥字节与结果。`48 XOR 2a` 得到 `62`。", crypto.xor_known_steps, "b'Hi', 0x2a"),
    ("kpa-xor", "已知明文", "XOR · 只计算已知位置", "将 `Hel` 与密文前三字节对齐。结果为 `2a 2a 2a ?? ??`，后两项还没有依据。", crypto.xor_observed, "bytes.fromhex('62 4f 46 46 45'), b'Hel'"),
    ("kpa-single", "已知明文", "XOR · 假定同一个字节重复", "假如周期为 1，前三项都应推出 `2a`。工具会标明最后两个字母是推算结果。", crypto.xor_period_sample, "bytes.fromhex('62 4f 46 46 45'), b'Hel', 1"),
    ("kpa-repeat", "已知明文", "XOR · 从中间片段对齐", "已知 `OTE` 从偏移 1 开始，周期为 3。对应密钥位置依次是 1、2、0，按原顺序写出 `41 42 43`。", crypto.xor_period_sample, "bytes.fromhex('0f 0d 17 04 00 0c 0e 09'), b'OTE', 3, 1"),
    ("kpa-caesar", "已知明文", "凯撒 · 用两对字母验证位移", "H 到 K 向后移动 3 位。检查 E 到 H 也移动了 3 位，再核对剩余字母。", crypto.caesar_known, "'KHOOR', 'HE'"),
    ("kpa-vigenere", "已知明文", "维吉尼亚 · 按位置求位移", "按 A 为 0 计算，`RIJ` 减去 `HEL` 得到 `KEY`。将周期改为 4，观察未确定的位置。", crypto.vigenere_known, "'RIJVS', 'HEL', 3"),
    ("kpa-affine", "已知明文", "仿射 · 缩小相容参数范围", "只知道 A 对应 I，仍有多种乘数。补充 F 对应 H 后，只剩 `a=5, b=8`。", crypto.affine_known, "'IHHWVC', 'AF'"),
    ("kpa-hill", "已知明文", "希尔 · 从两列求二阶矩阵", "把 `HE` 和 `LP` 分别写成列向量。求出模逆，再左乘密文矩阵。结果按行是 `3 3 2 5`。", crypto.hill_known, "'HIAT', 'HELP'"),
    ("pkcs7-unpad", "密码学", "校验并移除 PKCS#7 填充", "先查总字节数，再用最后一个字节判断应移除多少字节。示例末尾的六个字节均为 `06`。", crypto.unpad_known, "b'Hi' + bytes([6]) * 6, 8"),
    ("sha-family", "密码学", "用三种 SHA 算法核对同一输入", "用 `abc` 比较 SHA-256、SHA-512 和 SHA3-256 的摘要。记录算法名才能准确复算。", crypto.sha_family, "b'abc'"),
    ("hmac-verify", "密码学", "验证已有的 HMAC 标签", "用已知消息与密钥重新计算，再和十六进制参考标签比较。尝试仅修改消息文本，观察结果变化。", crypto.verify_hmac_tag, "b'hello', b'classroom', '6e5ebf9ac851cdbadd32089a3af3b3799d63c4e294903ab4cca4f0b4cd87240f'"),
    ("dh-demo", "密码学", "用公开教学数字验算 Diffie–Hellman", "先分别算出公开值，再用自己的指数和对方的公开值计算共享结果。示例两边均得到 2。", crypto.dh_roundtrip, "23, 5, 6, 15"),
    ("byte-entropy", "密码学", "计算样本的字节熵", "先按字节计数并换算为概率，再求 Shannon 熵。四种等频字节的熵为每字节 2 位。", crypto.byte_entropy, "b'AABBCCDD'"),
    ("blake2s", "密码学", "生成指定长度的 BLAKE2s 摘要", "`digest_size` 以字节计。16 字节的摘要用 32 个十六进制字符打印。", crypto.blake2s_hex, "b'abc', 16"),
    ("caesar-shift", "密码学", "用已知位移做凯撒转换", "向后移动 3 位后，Z 回到 C。减去同样的位移可还原，空格和标点保留。", crypto.caesar_shift, "'Az by!', 3"),
    ("vigenere-key", "密码学", "观察维吉尼亚的已知密钥轮换", "用 A 到 Z 表示 0 到 25。示例会让密钥 `BC` 依次提供位移 1、2、1、2。", crypto.vigenere_letters, "'ABCD', 'BC'"),
    ("file-hash", "文件", "分块读取文件摘要", "将字节流分成 64 KiB 小块。把 BytesIO 换成以 rb 模式打开的文件即可复用。", files.stream_sha256, "io.BytesIO(b'abc')"),
    ("hexview", "文件", "打印字节偏移与可见字符", "从左到右是起始偏移、十六进制字节和可见字符。不显示的字节写成点。", files.hex_rows, "b'Hi\\x00CTFKit\\n', 8"),
    ("png", "文件", "读 PNG 的宽高", "先查 PNG 签名，再从 IHDR 读两个大端整数。输入是合成的文件头。", files.png_dimensions, "bytes.fromhex('89504e470d0a1a0a0000000d494844520000006000000040080200000000000000')"),
    ("gif", "文件", "读 GIF 画布尺寸", "GIF 用小端字节存逻辑画布宽和高。实际各帧大小可能不同。", files.gif_dimensions, "b'GIF89a\\x20\\x00\\x10\\x00\\x00\\x00\\x00'"),
    ("zip", "文件", "列出 ZIP 条目", "读取目录中的文件名和原始大小。示例在内存创建压缩包，无需现成附件。", files.zip_inventory, "sample"),
    ("wave", "文件", "读 WAV 采样参数", "8000 Hz 表示每秒 8000 个样本。位深指每个样本用了多少位。", files.wave_format, "sample"),
    ("elf", "文件", "判断 ELF 的位宽和字节序", "读取 ELF 头部的两个标记。示例只含文件头字节。", files.elf_identity, "b'\\x7fELF\\x02\\x01\\x01' + bytes(9)"),
    ("pdf", "文件", "读 PDF 版本", "从开头的 ASCII 版本标记判断格式。版本字段不代表全文都可直接读。", files.pdf_version, "b'%PDF-1.7\\n'"),
    ("file-signatures", "文件", "按开头签名字节辨认常见类型", "示例从 PDF 文件头识别格式。可用 `file` 交叉核对同一个文件，遇到未知类型再查看结构。", files.file_signature, "b'%PDF-1.4\\n'"),
    ("ascii-offsets", "文件", "从二进制定位可打印片段", "示例包含两个不可打印边界。每项先给起始偏移，再给连续的 ASCII 文本。", files.ascii_offsets, "b'\\0\\0CTFKit\\0Notes\\0', 5"),
    ("first-diff", "文件", "定位两个字节序列的首个差异", "结果为从零开始的偏移以及更改前后的值。对照 `cmp` 时记得其字节位置从 1 开始。", files.first_difference, "b'abc', b'aBc'"),
    ("png-chunks", "文件", "按长度和偏移浏览 PNG 数据块", "先跳过八字节签名，再逐块读取长度、类型并跳到下一块。结果包括 IHDR、IDAT 与 IEND。", files.png_chunk_list, "bytes.fromhex('89504e470d0a1a0a0000000d4948445200000002000000020802000000fdd49a730000001249444154789c63f8cfc0c000c20cff8100001fee05fb0bd9688b0000000049454e44ae426082')"),
    ("gzip-info", "文件", "读取 gzip 末尾的 CRC 与长度", "尾项两个整数采用小端。这里只读取末尾成员的记录值，命令 `gzip -t` 可另外验算完整性。", files.gzip_trailer, "sample"),
    ("zip-crc", "文件", "查看 ZIP 条目记录的 CRC", "条目有名称、原始大小和 CRC。可以先比较目录字段，再按需要验证文件内容。", files.zip_entry_info, "sample"),
    ("tar-entries", "文件", "从内存 tar 列出条目", "样例在内存创建一个归档，再显示文件名与大小。替换成二进制文件流后可直接复用。", files.tar_inventory, "sample"),
    ("pcm-levels", "媒体", "解读 PCM 16 位振幅", "每两个字节组成有符号的样本。输出列出样本序列和绝对值最大的峰值。", files.pcm16_levels, "bytes.fromhex('00 00 e8 03 18 fc')"),
    ("bmp-size", "媒体", "读取 BMP 尺寸和存放方向", "BMP 宽和高为小端整数。示例高度字段为 -16，因此有 16 行，并按从上到下顺序存放。", files.bmp_dimensions, "b'BM' + bytes(12) + struct.pack('<Iii', 40, 32, -16) + bytes(28)"),
    ("der-tlv", "文件", "读取 DER 的类型、长度与值", "示例使用短格式。`30` 是序列类型，`06` 是内容长，后面正好有六个字节。", files.der_record, "bytes.fromhex('30 06 02 01 2a 02 01 07')"),
    ("pem-der", "密码学", "从 PEM 包装取出 DER 字节", "确认首尾标记一致，再解码中间的 Base64。本示例用普通数据演示包装结构。", files.pem_to_der, "'-----BEGIN SAMPLE-----\\nMAYCASoCAQc=\\n-----END SAMPLE-----', 'SAMPLE'"),
    ("sqlite-header", "文件", "读取 SQLite 的页大小与文本编码", "前 16 字节是文件标记。根据固定偏移读取页大小和编码编号，再用 `sqlite3` 读表内容。", files.sqlite_header, "b'SQLite format 3\\0' + bytes.fromhex('10 00') + bytes(38) + bytes.fromhex('00 00 00 01') + bytes(40)"),
    ("timestamp", "记录分析", "Unix 时间转 UTC", "Unix 秒数从 1970 年 1 月 1 日 UTC 计起。结果尾部 +00:00 表明是 UTC。", analysis.utc_timestamp, "1700000000"),
    ("csv", "记录分析", "统计 CSV 指定列", "先读表头找出列名，再累计每个值出现的次数。", analysis.csv_counts, "'status,path\\n200,/\\n404,/about\\n200,/help\\n', 'status'"),
    ("log", "记录分析", "统计访问日志状态码", "在访问记录中定位被引号包住的请求行，后面是状态码。", analysis.web_status_counts, "'192.0.2.1 - - [11/Dec/2026] \"GET / HTTP/1.1\" 200 32\\n'"),
    ("http", "记录分析", "读取重复的 HTTP 头", "保留原始顺序与重名字段。空行标记头部结束。", analysis.http_headers, "'HTTP/1.1 200 OK\\r\\nSet-Cookie: theme=light\\r\\nSet-Cookie: lang=zh\\r\\n\\r\\nbody'"),
    ("network", "记录分析", "检查 IP 网段归属", "CIDR 的 /24 表示网络号占前 24 位。比较全部在本机完成。", analysis.address_in_network, "'192.0.2.17', '192.0.2.0/24'"),
    ("modbus", "记录分析", "读已有 Modbus 报文的字段", "从保存的首部读事务号和功能码，并校验长度。", analysis.modbus_header, "bytes.fromhex('00 2a 00 00 00 06 01 03 00 0a 00 02')"),
    ("line-search", "记录分析", "按字面搜索并记录日志行号", "与 `grep -nF` 类似。先在每一行找固定文字，再把匹配行和行号一起输出。", analysis.line_search, "'INFO ready\\nERROR example\\nINFO done\\n', 'ERROR'"),
    ("jsonl", "记录分析", "逐行读 JSON Lines", "每个非空行独立解析为 JSON。适合把一行一条的日志加载成列表。", analysis.json_lines, "'{\"id\":1}\\n{\"id\":2}\\n'"),
    ("http-parts", "记录分析", "拆分保存的 HTTP 首行、头部和正文", "用 `CRLF CRLF` 定位头部结束，再按字节读取正文。示例的正文是 Hi。", analysis.http_message_parts, "b'HTTP/1.1 200 OK\\r\\nContent-Type: text/plain\\r\\n\\r\\nHi'"),
    ("timezone-utc", "记录分析", "把带时区的日志时间统一为 UTC", "原始时间写在 UTC+08:00。转成 UTC 后可与使用 UTC 的其他记录对照。", analysis.to_utc, "'2026-12-11T12:30:00+08:00'"),
    ("pcap-summary", "记录分析", "读取经典 PCAP 的捕获长度", "先确认文件的字节序，再从记录头读取捕获长与原始长。示例只保存了 8 字节记录中的前 4 字节。", analysis.pcap_summary, "sample"),
    ("dns-header", "记录分析", "读取保存的 DNS 首部", "两个字节一组。从 12 字节首部读取事务 ID、是否为响应、问题与回答数量。", analysis.dns_header, "bytes.fromhex('12 34 01 00 00 01 00 00 00 00 00 00')"),
    ("cidr-range", "记录分析", "列出 CIDR 网段的边界", "将网络地址和前缀一起交给标准库。示例 `/30` 有 4 个地址，输出包含范围两端。", analysis.subnet_range, "'192.0.2.17/30'"),
    ("csv-json", "记录分析", "将 CSV 的带引号字段转换为 JSON", "表头用作键名。CSV 中引号里的逗号属于同一字段，输出保持它的文本内容。", analysis.csv_to_json, "'name,note\\nalpha,\"a,b\"\\n'"),
    ("http-length", "记录分析", "核对 HTTP 正文的字节长度", "Content-Length 按字节计。一个「海」在 UTF-8 中占三字节，可以与头部声明直接比较。", analysis.http_content_length, "b'HTTP/1.1 200 OK\\r\\nContent-Length: 3\\r\\n\\r\\n' + '海'.encode('utf-8')"),
    ("marker-find", "记录分析", "定位文件里的固定字节标记", "示例在本地字节中找 `CTFKit`。给出偏移和十六进制后，可对照 xxd 的结果。", analysis.marker_find, "b'\\0\\0CTFKit\\0Notes', b'CTFKit'"),
    ("xor-single", "爆破与枚举", "单字节 XOR 的 256 个候选", "每个字节都异或同一个数。先用已知片段 Hello 找到 0x2a，再将最后一个参数换成空字节串 b'' 查看全部 256 个结果。", enum.single_xor, "bytes.fromhex('62 4f 46 46 45 0a 4c 58 45 47 0a 69 7e 6c 61 43 5e 04'), b'Hello'"),
    ("caesar-all", "爆破与枚举", "凯撒的全部 26 种左移", "每个元组依次写出左移位数和文字。搜索 Hello 可以看到位移 3，非字母不参与移位。", enum.caesar_rows, "'Khoor!'"),
    ("affine-all", "爆破与枚举", "枚举 312 组仿射参数", "a 与 26 互素，b 在 0 到 25 之间。按单词 cipher 筛选后核对 a、b 和完整文本。把最后一个参数改成空字符串可以看全部。", enum.affine_rows, "'ihhwvc swfrcp', 'cipher'"),
    ("fence-lines", "爆破与枚举", "普通栅栏的栏数枚举", "按下标对栏数取余分行。例子在 2 栏读出 HELLO，每个候选使用了同一组字符。", enum.rails, "'HLOEL', False"),
    ("fence-zigzag", "爆破与枚举", "W 型栅栏的折返路径", "把最后一个参数设为 True，周期变成 2 × (栏数 − 1)。从 3 栏的行号 0、1、2、1、0 读回 HELLO。", enum.rails, "'HOELL', True"),
    ("rot-visible", "爆破与枚举", "枚举可见 ASCII 位移", "数字和标点也一起移动时，逐个试 0～93。示例在左移 47 位时得到 Hello!。", enum.printable_shifts, "'w6==@P', 'Hello'"),
    ("rot-combined", "爆破与枚举", "字母与数字的 260 组位移", "外层枚举字母，内层枚举数字。输出先列出两种位移，再给出还原的字符串。把片段改成 Hello 就能观察同分数字。", enum.two_shifts, "'Khoor-47', 'Hello-9'"),
    ("period-ioc", "爆破与枚举", "维吉尼亚密码的周期统计", "分别按 1～6 列排字母，观察每列的相同字母比例。示例每隔 3 个字母重复，周期 3 和 6 都会得高分，先核对较短的周期。", enum.period_ioc, "'ABCABCABCABCABCABC', 6"),
    ("byte-bases", "爆破与枚举", "按 2～36 进制解释字节", "每项当成一个完整数字，剔除范围超出 255 的解释。输入 48 和 69，找到 16 进制时的 Hi。", enum.byte_bases, "['48', '69']"),
    ("bit-offsets", "爆破与枚举", "枚举位流偏移、位序和反色", "先跳过开头的若干位，再按 8 位分组。输出给出偏移、最高位或最低位在前、反色掩码和片段。掩码 0 表示不反色。", enum.bit_alignments, "'1110100100001101001', b'Hi'"),
    ("rotate-byte", "爆破与枚举", "字节 ROR 的 8 种旋转", "对每个字节独立循环右移。比较数值和字节串，右移 1 位得到 48 69。", enum.rotations, "bytes.fromhex('90 d2')"),
    ("toy-collision", "爆破与枚举", "玩具哈希的 16 张卡片", "通过卡片编号取余演示碰撞。将参数从 2 改成 4，观察同组卡片数如何从 4 变为 1。固定模型仅用于理解短摘要。", enum.short_hash_groups, "2"),
    ("png-height", "爆破与枚举", "按 PNG 头部 CRC 枚举原始高度", "先生成 3 × 2 的固定样本头，再枚举高度 1～16，将每次重算的 CRC 与记录值比较。输出显示匹配高度 2。", enum.png_height, ""),
    ("gray-planes", "爆破与枚举", "逐一读出灰度像素的 8 个位平面", "每个灰度值取同一位，按顺序拼接。位号 0 对应最低位，得到 01001000，即十进制 72。", enum.image_planes, "[80, 81, 80, 80, 81, 80, 80, 80]"),
    ("pixel-sizes", "爆破与枚举", "枚举像素总数对应的画布宽高", "把 24 分成两整数之积，横版和竖版分别列出。若知道图像近似正方形，优先核对 4 × 6 和 6 × 4。", enum.pixel_sizes, "24"),
    ("bacon-pairs", "爆破与枚举", "培根密码的两种符号映射", "每 5 位组成一组，分别试原始位和全部取反的位。掩码 0 对应 CAT，超出 26 字母表的位置标为问号。", enum.bacon_symbols, "'000100000010011'"),
    ("text-codecs", "爆破与枚举", "枚举文字编码并严格解码", "偶数字节可有多种解释。先看原始文件的编码约定，再对照能读回中文的结果。", enum.try_text_codecs, "'海风'.encode('utf-8')"),
    ("feistel-demo", "密码学", "四轮 Feistel 再逆向验算", "每一轮记录左右两半，最后按相反顺序代入轮密钥。True 表示还原结果与输入完全相同。", inspection.feistel_rounds, "bytes.fromhex('12 34'), [1, 2, 3, 4]"),
    ("pigpen-grid", "密码学", "生成猪圈密码图形", "按井字格和叉形格读边框。J～R 和 W～Z 的图形右侧加点，用 CAT 和 JAM 比较。", inspection.pigpen, "'CATJAM'"),
    ("rsa-params", "密码学", "从已给小素数验算 RSA", "先计算 n 和 φ，再用模逆得到 d。输出末两项分别是密文 2790 和还原整数 65。", inspection.rsa_parameters, ""),
    ("point-double", "密码学", "椭圆曲线倍点与回代", "计算切线斜率和倍点坐标，再代回原曲线。最后一项 True 表示新点仍在同一条曲线上。", inspection.point_double, ""),
    ("tls-size", "记录分析", "检查 TLS 记录是否截断", "读取类型、版本、声明长度、可用长度和缺少字节数。样本声明 4 字节，实际只提供了 2 字节。", inspection.tls_record, "bytes.fromhex('17 03 03 00 04 aa bb')"),
    ("sector", "文件", "计算扇区号和扇区内偏移", "0x401 等于十进制 1025。每个扇区有 512 字节，结果是 2 号扇区内偏移 1，末项还原原始偏移。", inspection.sector_position, "0x401, 512"),
    ("zip-flags", "文件", "对照 ZIP 两处加密标志", "只读取一个内存生成的 ZIP 元数据。结果为文件名、中央目录最低位和本地文件头最低位，两个 0 表示均未声明加密。", inspection.zip_headers, "sample"),
    ("login-window", "防护与核对", "登录失败事件的滑动窗口", "已脱敏的记录按秒排列，向前看 60 秒。第 60 秒处不再包含第 0 秒，牢记窗口的左边界。", inspection.failure_window, "[0, 15, 28, 60, 92], 60"),
    ("cookie-check", "防护与核对", "核对会话 Cookie 缺少的属性", "属性名不区分大小写。示例只检查三个常用属性是否出现，输出缺少的 HttpOnly。", inspection.cookie_attributes, "'session=x; Secure; SameSite=Lax'"),
    ("bounds", "防护与核对", "先用除法核对可用容量", "8 个元素，每个 4 字节，另预留 1 字节。容量为 32 时检查失败，将最后一个参数改为 33 后通过。", inspection.safe_size, "8, 4, 1, 32"),
    ("object-lifetime", "防护与核对", "核对内存对象的创建与释放记录", "用集合记住仍然有效的对象。第 3 行再次释放 A，需要复查。结尾还留有 B，需确认所有者。", inspection.lifecycle, "[('new', 'A'), ('free', 'A'), ('free', 'A'), ('new', 'B')]"),
    ("rtu-check", "记录分析", "校验 Modbus RTU 记录", "对存档串行帧按字节核对 CRC，最后两个字节按小端读入。True 说明这条样本通过校验。", inspection.rtu_check, "bytes.fromhex('01 03 02 00 2a 39 9b')"),
    ("query-counts", "防护与核对", "审计重复查询参数的名称", "保留空值，让出现两次的 tag 和空的 page 都参与统计。输出只记录名称与次数。", inspection.parameters_seen, "'tag=A&tag=B&page='"),
    ("url-policy", "防护与核对", "离线检查固定站点 URL 规则", "只比较协议、主机和端口，不访问网页。这个示例适用于固定的文档入口，真实服务还需要限制出站访问及重定向。", inspection.url_policy, "'https://docs.example.test/guide'"),
    ("login-counts", "防护与核对", "按代号统计登录结果", "用匿名代号记录成功和失败次数，标出需要进一步核对的账号。日志中不保存口令。", inspection.login_distribution, "[('U1', 'FAIL'), ('U2', 'OK'), ('U1', 'FAIL')]"),
    ("bit-space", "密码学", "比较位数与可能值数量", "每多一位，组合数翻倍。单字节有 8 位，所以一共 256 个不同取值。", inspection.size_space, "8"),
)

ZIP_SAMPLE = """sample = io.BytesIO()
with zipfile.ZipFile(sample, 'w') as target:
    target.writestr('sample.txt', 'hello')
sample.seek(0)"""

TEXT_SAMPLE = """import tempfile

folder = tempfile.TemporaryDirectory()
path = Path(folder.name, 'sample.txt')
path.write_text('Hi\\n海\\n', encoding='utf-8')"""

SETUP = {
    "file-read": TEXT_SAMPLE,
    "file-lines": TEXT_SAMPLE,
    "zip": ZIP_SAMPLE,
    "zip-crc": ZIP_SAMPLE,
    "zip-flags": ZIP_SAMPLE,
    "wave": """sample = io.BytesIO()
with wave.open(sample, 'wb') as target:
    target.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
    target.writeframes(b'\\x00\\x00\\x01\\x00')
sample.seek(0)""",
    "gzip-info": """import gzip

sample = gzip.compress(b'Hello\\n', mtime=0)""",
    "tar-entries": """sample = io.BytesIO()
contents = b'abc'
entry = tarfile.TarInfo('sample.txt')
entry.size = len(contents)
with tarfile.open(fileobj=sample, mode='w') as target:
    target.addfile(entry, io.BytesIO(contents))
sample.seek(0)""",
    "pcap-summary": """header = struct.pack('<IHHIIII', 0xa1b2c3d4, 2, 4, 0, 0, 65535, 147)
record = struct.pack('<IIII', 1700000000, 0, 4, 8)
sample = header + record + b'demo'""",
}


def imports_by_module():
    result = {}
    for module in (analysis, basics, crypto, encoding, files, enum, inspection):
        source = inspect.getsource(module)
        statements = {}
        for node in ast.parse(source).body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = frozenset(alias.asname or alias.name.split(".")[0] for alias in node.names)
                statements[names] = ast.get_source_segment(source, node)
        result[module.__name__] = statements
    return result


def build_scripts():
    imports = imports_by_module()
    scripts = []
    for key, group, title, description, function, args in CATALOG:
        setup = SETUP.get(key, "")
        example = f"{setup}\nprint({function.__name__}({args}))".strip()
        if setup == TEXT_SAMPLE:
            example += "\nfolder.cleanup()"
        definition = inspect.getsource(function).strip()
        referenced = {node.id for node in ast.walk(ast.parse(definition + "\n" + example)) if isinstance(node, ast.Name)}
        before = "\n".join(source for names, source in imports[function.__module__].items() if names & referenced)
        code = "\n\n\n".join(part for part in (before, definition, example) if part) + "\n"
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exec(compile(code, f"example/{key}.py", "exec"), {"__name__": "__main__"})
        scripts.append({"id": key, "group": group, "title": title, "summary": description,
                        "code": code, "expected": stdout.getvalue().removesuffix("\n")})
    if len({script["id"] for script in scripts}) != len(scripts):
        raise ValueError("代码库示例 ID 重复")
    return scripts


def script_archive(scripts, book=None):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        def write(name, data):
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)

        for path in sorted((ROOT / "examples" / "ctfkit_examples").glob("*.py")):
            write(f"ctfkit_examples/{path.name}", path.read_bytes())
        for script in scripts:
            write(f"snippets/{script['id']}.py", script["code"])
            write(f"outputs/{script['id']}.txt", script["expected"] + "\n")
        write("LICENSE", (ROOT / "LICENSE").read_bytes())
        write("CryptoHack 课程索引.md", guide(scripts))
        if book:
            by_id = {item["id"]: item["title"] for item in scripts}
            lines = ["# 按教材查找示例", "", "按小节号或起始页查找。示例在 snippets 目录，对照输出在 outputs 目录。"]
            for topic in book["topics"]:
                lines.extend(["", f"## {topic['id']} {topic['title']} · 第 {topic['page']} 页", "", topic["note"], ""])
                for section in topic["sections"]:
                    lines.append(f"- {section['id']} {section['title']} · 第 {section['page']} 页 · {section['action']}")
                    lines.append(f"  - {section['hint']}")
                for key in topic["scripts"]:
                    lines.append(f"- [{by_id[key]}](snippets/{key}.py) · [输出](outputs/{key}.txt)")
            write("教材索引.md", "\n".join(lines) + "\n")
        index = "\n".join(f"| {item['group']} | {item['title']} | `snippets/{item['id']}.py` |" for item in scripts)
        write("README.md", "# CTFKit 示例代码\n\n在解压目录运行 `python3 snippets/base64.py`。"
              "每个样例自带输入，对照 `outputs` 下的同名文本即可复核结果。"
              "可从 `ctfkit_examples` 导入函数。所有示例使用 Python 3 标准库。按教材查找请打开「教材索引.md」，按课程查找请打开「CryptoHack 课程索引.md」。\n\n"
              "| 分类 | 示例 | 文件 |\n| --- | --- | --- |\n" + index + "\n")
    return base64.b64encode(stream.getvalue()).decode("ascii")
