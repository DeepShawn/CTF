"""Read common local file structures without running or extracting them."""

import base64
import hashlib
import io
import re
import struct
import tarfile
import wave
import zipfile


def stream_sha256(stream):
    """Read a binary stream in chunks to avoid loading the whole file."""
    digest = hashlib.sha256()
    for chunk in iter(lambda: stream.read(65536), b""):
        digest.update(chunk)
    return digest.hexdigest()


def hex_rows(data, width=16):
    """Print offsets, bytes and the ASCII view of a local byte sequence."""
    if width < 1:
        raise ValueError("width must be positive")
    rows = []
    for offset in range(0, len(data), width):
        chunk = data[offset:offset + width]
        ascii_view = "".join(chr(byte) if 32 <= byte < 127 else "." for byte in chunk)
        rows.append(f"{offset:08x}  {chunk.hex(' '):<{width * 3}}  {ascii_view}")
    return "\n".join(rows)


def png_dimensions(header):
    """Read the dimensions from a PNG signature and its IHDR chunk."""
    if len(header) < 33 or header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError("the PNG header must include an IHDR chunk")
    return struct.unpack_from(">II", header, 16)


def gif_dimensions(header):
    """Read the little-endian width and height from a GIF header."""
    if len(header) < 13 or header[:6] not in (b"GIF87a", b"GIF89a"):
        raise ValueError("the GIF screen descriptor is incomplete")
    return struct.unpack_from("<HH", header, 6)


def zip_inventory(stream):
    """Read entry names and original sizes from ZIP metadata."""
    with zipfile.ZipFile(stream) as archive:
        return [(entry.filename, entry.file_size) for entry in archive.infolist()]


def wave_format(stream):
    """Read the number of channels, sample rate and bit depth of a local WAV."""
    with wave.open(stream, "rb") as source:
        return {"channels": source.getnchannels(), "rate_hz": source.getframerate(),
                "bits_per_sample": source.getsampwidth() * 8, "frames": source.getnframes()}


def elf_identity(header):
    """Read the bit width and byte order in ELF's identification area."""
    if len(header) < 16 or header[:4] != b"\x7fELF" or header[4] not in (1, 2) or header[5] not in (1, 2):
        raise ValueError("the ELF identification bytes are malformed")
    return {"bits": 32 if header[4] == 1 else 64, "order": "little" if header[5] == 1 else "big"}


def pdf_version(header):
    """Read the version marker from a local PDF header."""
    first_line = header.splitlines()[0] if header else b""
    if not first_line.startswith(b"%PDF-"):
        raise ValueError("PDF version marker is missing")
    return first_line[5:].decode("ascii")


def file_signature(data):
    """Identify familiar formats using their initial signature bytes."""
    signatures = {b"\x89PNG\r\n\x1a\n": "PNG", b"%PDF-": "PDF", b"GIF87a": "GIF",
                  b"GIF89a": "GIF", b"PK\x03\x04": "ZIP", b"\x7fELF": "ELF"}
    return next((kind for prefix, kind in signatures.items() if data.startswith(prefix)), "unknown")


def ascii_offsets(data, minimum=4):
    """Find contiguous printable ASCII along with zero-based offsets."""
    if minimum < 1:
        raise ValueError("minimum must be positive")
    pattern = rb"[ -~]{%d,}" % minimum
    return [(match.start(), match.group().decode("ascii")) for match in re.finditer(pattern, data)]


def first_difference(first, second):
    """Report the first changed position, including a shorter file's end."""
    for index, (left, right) in enumerate(zip(first, second)):
        if left != right:
            return {"offset": index, "before": f"{left:02x}", "after": f"{right:02x}"}
    if len(first) != len(second):
        return {"offset": min(len(first), len(second)), "lengths": (len(first), len(second))}
    return None


def png_chunk_list(data):
    """List PNG chunks by declared size and offset without decoding pixels."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("missing PNG signature")
    offset = 8
    chunks = []
    while offset + 12 <= len(data):
        length, tag = struct.unpack_from(">I4s", data, offset)
        end = offset + 12 + length
        if end > len(data):
            raise ValueError("truncated PNG chunk")
        chunks.append((offset, tag.decode("ascii"), length))
        if tag == b"IEND":
            return chunks
        offset = end
    raise ValueError("missing IEND chunk")


def gzip_trailer(data):
    """Read the CRC32 and stored size of the final gzip member."""
    if len(data) < 18 or data[:3] != b"\x1f\x8b\x08":
        raise ValueError("invalid gzip header")
    crc, size = struct.unpack_from("<II", data, len(data) - 8)
    return {"crc32": f"{crc:08x}", "size_mod_2_32": size}


def zip_entry_info(stream):
    """Read original size and stored CRC from each ZIP directory entry."""
    with zipfile.ZipFile(stream) as archive:
        return [(entry.filename, entry.file_size, f"{entry.CRC:08x}") for entry in archive.infolist()]


def tar_inventory(stream):
    """Read names and sizes from a tar archive without extracting files."""
    with tarfile.open(fileobj=stream, mode="r:*") as archive:
        return [(entry.name, entry.size) for entry in archive if entry.isfile()]


def pcm16_levels(data):
    """Read the signed 16-bit samples of one PCM channel."""
    if len(data) % 2:
        raise ValueError("a 16-bit sample needs two bytes")
    values = [sample for (sample,) in struct.iter_unpack("<h", data)]
    return {"samples": values, "peak": max(map(abs, values), default=0)}


def bmp_dimensions(data):
    """Read the width and signed height from a Windows BMP header."""
    if len(data) < 54 or data[:2] != b"BM" or struct.unpack_from("<I", data, 14)[0] < 40:
        raise ValueError("a BITMAPINFOHEADER is required")
    width, height = struct.unpack_from("<ii", data, 18)
    return {"width": width, "height": abs(height), "top_down": height < 0}


def der_record(data):
    """Read one DER tag and length that fit in a single byte each."""
    if len(data) < 2:
        raise ValueError("DER record needs a tag and length")
    tag, length = data[:2]
    if tag & 0x1f == 0x1f or length >= 128 or len(data) != length + 2:
        raise ValueError("expected a single short-form tag and length")
    return {"tag": f"{tag:02x}", "length": length, "value": data[2:].hex(" ")}


def pem_to_der(text, label):
    """Read the Base64 body between matching PEM boundary lines."""
    lines = text.strip().splitlines()
    if len(lines) < 3 or lines[0] != f"-----BEGIN {label}-----" or lines[-1] != f"-----END {label}-----":
        raise ValueError("PEM boundary does not match the label")
    return base64.b64decode("".join(line.strip() for line in lines[1:-1]), validate=True)


def sqlite_header(data):
    """Read the SQLite database page size and text encoding marker."""
    if len(data) < 100 or data[:16] != b"SQLite format 3\0":
        raise ValueError("incomplete SQLite database header")
    size = struct.unpack_from(">H", data, 16)[0]
    code = struct.unpack_from(">I", data, 56)[0]
    encodings = {0: "unset", 1: "UTF-8", 2: "UTF-16LE", 3: "UTF-16BE"}
    return {"page_size": 65536 if size == 1 else size, "text_encoding": encodings.get(code, "unknown")}
