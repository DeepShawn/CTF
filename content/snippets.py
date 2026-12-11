"""Build runnable examples from the reusable, standard-library modules."""

import ast
import base64
import contextlib
import inspect
import io
import zipfile
from pathlib import Path

from examples.ctfkit_examples import analysis, crypto, encoding, files

ROOT = Path(__file__).resolve().parents[1]

# The last argument is a literal call using classroom sample data.
CATALOG = (
    ("base64", "编码", "Base64 转为文字", "先还原字节，再把字节按 UTF-8 读成文字。输出是 Hello。", encoding.base64_text, "'SGVsbG8='"),
    ("hex", "编码", "十六进制转文字", "每两个十六进制数字是一个字节。示例会将 48 69 读成 Hi。", encoding.hex_text, "'48 69'"),
    ("bytes", "编码", "UTF-8 字节与长度", "字符数与字节数可能不同。海是一个字符，UTF-8 占三个字节。", encoding.utf8_bytes, "'海'"),
    ("base32", "编码", "Base32 往返", "用同一规则编码和解码，核对末尾的填充符。", encoding.base32_roundtrip, "'Hi'"),
    ("url", "编码", "读取 URL 参数", "从字符串取出查询参数及重复键，适合查看保存的 HTTP 报文。", encoding.url_parameters, "'https://example.test/?page=2&tag=A&tag=B'"),
    ("endian", "编码", "大小端整数", "小端先存最低有效字节。对同一组字节分别读两种结果。", encoding.integer_orders, "'12 34 56 78'"),
    ("unicode", "编码", "打印 Unicode 码点", "当内容看起来相同，用 U+ 编号确认夹在字符间的不可见符号。", encoding.codepoints, "'A\\u200b海'"),
    ("json", "编码", "整理 JSON", "解析文本并按键名排序。JSON 输入需要双引号包围属性名。", encoding.pretty_json, "'{\"name\":\"样本\",\"count\":2}'"),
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
    ("file-hash", "文件", "分块读取文件摘要", "将字节流分成 64 KiB 小块。把 BytesIO 换成以 rb 模式打开的文件即可复用。", files.stream_sha256, "io.BytesIO(b'abc')"),
    ("hexview", "文件", "打印字节偏移与可见字符", "从左到右是起始偏移、十六进制字节和可见字符。不显示的字节写成点。", files.hex_rows, "b'Hi\\x00CTFKit\\n', 8"),
    ("png", "文件", "读 PNG 的宽高", "先查 PNG 签名，再从 IHDR 读两个大端整数。输入是合成的文件头。", files.png_dimensions, "bytes.fromhex('89504e470d0a1a0a0000000d494844520000006000000040080200000000000000')"),
    ("gif", "文件", "读 GIF 画布尺寸", "GIF 用小端字节存逻辑画布宽和高。实际各帧大小可能不同。", files.gif_dimensions, "b'GIF89a\\x20\\x00\\x10\\x00\\x00\\x00\\x00'"),
    ("zip", "文件", "列出 ZIP 条目", "读取目录中的文件名和原始大小。示例在内存创建压缩包，无需现成附件。", files.zip_inventory, "sample"),
    ("wave", "文件", "读 WAV 采样参数", "8000 Hz 表示每秒 8000 个样本。位深指每个样本用了多少位。", files.wave_format, "sample"),
    ("elf", "文件", "判断 ELF 的位宽和字节序", "读取 ELF 头部的两个标记。示例只含文件头字节。", files.elf_identity, "b'\\x7fELF\\x02\\x01\\x01' + bytes(9)"),
    ("pdf", "文件", "读 PDF 版本", "从开头的 ASCII 版本标记判断格式。版本字段不代表全文都可直接读。", files.pdf_version, "b'%PDF-1.7\\n'"),
    ("timestamp", "记录分析", "Unix 时间转 UTC", "Unix 秒数从 1970 年 1 月 1 日 UTC 计起。结果尾部 +00:00 表明是 UTC。", analysis.utc_timestamp, "1700000000"),
    ("csv", "记录分析", "统计 CSV 指定列", "先读表头找出列名，再累计每个值出现的次数。", analysis.csv_counts, "'status,path\\n200,/\\n404,/about\\n200,/help\\n', 'status'"),
    ("log", "记录分析", "统计访问日志状态码", "在访问记录中定位被引号包住的请求行，后面是状态码。", analysis.web_status_counts, "'192.0.2.1 - - [11/Dec/2026] \"GET / HTTP/1.1\" 200 32\\n'"),
    ("http", "记录分析", "读取重复的 HTTP 头", "保留原始顺序与重名字段。空行标记头部结束。", analysis.http_headers, "'HTTP/1.1 200 OK\\r\\nSet-Cookie: theme=light\\r\\nSet-Cookie: lang=zh\\r\\n\\r\\nbody'"),
    ("network", "记录分析", "检查 IP 网段归属", "CIDR 的 /24 表示网络号占前 24 位。比较全部在本机完成。", analysis.address_in_network, "'192.0.2.17', '192.0.2.0/24'"),
    ("modbus", "记录分析", "读已有 Modbus 报文的字段", "从保存的首部读事务号和功能码，并校验长度。", analysis.modbus_header, "bytes.fromhex('00 2a 00 00 00 06 01 03 00 0a 00 02')"),
)

SETUP = {
    "zip": """sample = io.BytesIO()
with zipfile.ZipFile(sample, 'w') as target:
    target.writestr('sample.txt', 'hello')
sample.seek(0)""",
    "wave": """sample = io.BytesIO()
with wave.open(sample, 'wb') as target:
    target.setparams((1, 2, 8000, 0, 'NONE', 'not compressed'))
    target.writeframes(b'\\x00\\x00\\x01\\x00')
sample.seek(0)""",
}


def imports_by_module():
    result = {}
    for module in (analysis, crypto, encoding, files):
        source = inspect.getsource(module)
        result[module.__name__] = [ast.get_source_segment(source, node) for node in ast.parse(source).body
                                   if isinstance(node, (ast.Import, ast.ImportFrom))]
    return result


def build_scripts():
    imports = imports_by_module()
    scripts = []
    for key, group, title, description, function, args in CATALOG:
        before = "\n".join(imports[function.__module__])
        setup = SETUP.get(key, "")
        example = f"{setup}\nprint({function.__name__}({args}))".strip()
        code = f"{before}\n\n\n{inspect.getsource(function).strip()}\n\n\n{example}\n"
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            exec(compile(code, f"example/{key}.py", "exec"), {"__name__": "__main__"})
        scripts.append({"id": key, "group": group, "title": title, "summary": description,
                        "code": code, "expected": stdout.getvalue().strip()})
    return scripts


def script_archive(scripts):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        def write(name, data):
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)

        for path in sorted((ROOT / "examples" / "ctfkit_examples").glob("*.py")):
            write(f"ctfkit_examples/{path.name}", path.read_bytes())
        for script in scripts:
            write(f"snippets/{script['id']}.py", script["code"])
        write("LICENSE", (ROOT / "LICENSE").read_bytes())
        write("README.md", "# CTFKit 示例代码\n\n运行 `python3 snippets/base64.py`。"
              "也可从 `ctfkit_examples` 中导入函数。所有样例仅使用 Python 3 标准库。\n")
    return base64.b64encode(stream.getvalue()).decode("ascii")
