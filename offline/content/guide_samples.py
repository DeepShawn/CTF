"""Generate the small, offline files used by the command manuals."""

import base64
import gzip
import io
import ipaddress
import sqlite3
import struct
import tarfile
import wave
import zipfile
import zlib
from contextlib import closing
from pathlib import Path


def zip_bytes(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


def sample_png():
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    header = struct.pack(">IIBBBBB", 2, 2, 8, 2, 0, 0, 0)
    rows = b"\x00\xff\x00\x00\x00\xff\x00\x00\x00\x00\xff\xff\xff\xff"
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b"")


def sample_pdf():
    page = b"BT /F1 12 Tf 20 150 Td (CTFKit offline demo) Tj ET\n"
    objects = (
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 220 200] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(page) + page + b"endstream",
    )
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, contents in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf.extend(f"{number} 0 obj\n".encode("ascii") + contents + b"\nendobj\n")
    xref = len(pdf)
    size = len(objects) + 1
    pdf.extend(f"xref\n0 {size}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets:
        pdf.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    pdf.extend(f"trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    return bytes(pdf)


def sample_tar():
    stream = io.BytesIO()
    entry = tarfile.TarInfo("sample.txt")
    entry.size = 3
    with tarfile.open(fileobj=stream, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        archive.addfile(entry, io.BytesIO(b"abc"))
    return gzip.compress(stream.getvalue(), mtime=0)


def sample_database():
    with closing(sqlite3.connect(":memory:")) as database:
        database.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY, label TEXT NOT NULL)")
        database.executemany("INSERT INTO notes VALUES (?, ?)", ((1, "alpha"), (2, "beta")))
        database.commit()
        return database.serialize()


def sample_elf():
    # ELF64 container with a text comment and no executable sections.
    names = b"\0.shstrtab\0.comment\0"
    comment = b"CTFKit offline demo\0"
    section_offset = 128
    identity = b"\x7fELF\x02\x01\x01" + bytes(9)
    header = struct.pack("<16sHHIQQQIHHHHHH", identity, 1, 62, 1, 0, 0, section_offset, 0, 64, 0, 0, 64, 3, 1)
    body = (header + names + comment).ljust(section_offset, b"\0")
    names_header = struct.pack("<IIQQQQIIQQ", 1, 3, 0, 0, len(header), len(names), 0, 0, 1, 0)
    comment_header = struct.pack("<IIQQQQIIQQ", 11, 1, 0, 0, len(header) + len(names), len(comment), 0, 0, 1, 0)
    return body + bytes(64) + names_header + comment_header


def sample_capture():
    # A synthetic DNS query in a capture file. The addresses are documentation values.
    dns = bytes.fromhex("123401000001000000000000") + b"\x07example\x04test\0\x00\x01\x00\x01"
    udp = struct.pack("!HHHH", 53000, 53, 8 + len(dns), 0) + dns
    source = ipaddress.IPv4Address("192.0.2.1").packed
    destination = ipaddress.IPv4Address("198.51.100.2").packed
    header = struct.pack("!BBHHHBBH4s4s", 0x45, 0, 20 + len(udp), 1, 0, 64, 17, 0, source, destination)
    checksum = sum(struct.unpack("!10H", header))
    checksum = (checksum & 0xffff) + (checksum >> 16)
    checksum = (checksum & 0xffff) + (checksum >> 16)
    ip = header[:10] + struct.pack("!H", (~checksum) & 0xffff) + header[12:]
    frame = bytes(12) + b"\x08\x00" + ip + udp
    pcap = struct.pack("<IHHIIII", 0xa1b2c3d4, 2, 4, 0, 0, 65535, 1)
    return pcap + struct.pack("<IIII", 1700000000, 0, len(frame), len(frame)) + frame


def sample_wav():
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setparams((1, 2, 8000, 0, "NONE", "not compressed"))
        wav.writeframes(struct.pack("<8h", 0, 500, 1000, 500, 0, -500, -1000, -500) * 100)
    return output.getvalue()


def guide_archive():
    samples = {
        "README.txt": (
            "CTFKit 工具手册示例文件\n"
            "解压后，用终端进入本目录，再执行手册中的命令。\n"
            "这些是小型合成数据。cert.pem 仅用于读取公开证书字段。\n"
        ).encode("utf-8"),
        "sample.txt": b"abc",
        "changed.txt": b"aBc",
        "greeting.txt": b"Hello\n",
        "sample.b64": b"SGVsbG8K\n",
        "sample.bin": b"\0\0CTFKit\0Notes\0\x01",
        "sample.png": sample_png(),
        "sample.pdf": sample_pdf(),
        "sample.zip": zip_bytes({"sample.txt": b"abc", "notes.txt": b"evidence\n"}),
        "sample.tar.gz": sample_tar(),
        "greeting.txt.gz": gzip.compress(b"Hello\n", mtime=0),
        "sample.log": b"INFO ready\nERROR example\nINFO done\n",
        "sample.json": b'{"status":200,"path":"/","items":[1,3]}\n',
        "sample.db": sample_database(),
        "cert.pem": Path(__file__).with_name("fixtures").joinpath("sample-cert.pem").read_bytes(),
        "sample.der": bytes.fromhex("30 06 02 01 2a 02 01 07"),
        "sample.elf": sample_elf(),
        "sample.pcap": sample_capture(),
        "sample.wav": sample_wav(),
        "sample.yar": b'rule DemoMarker { strings: $marker = "CTFKit" condition: $marker }\n',
        "fruits.txt": b"apple\npear\napple\n",
    }
    archive = zip_bytes({f"ctfkit-samples/{name}": data for name, data in samples.items()})
    return base64.b64encode(archive).decode("ascii")
