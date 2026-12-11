"""Read common local file structures without running or extracting them."""

import hashlib
import io
import struct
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
