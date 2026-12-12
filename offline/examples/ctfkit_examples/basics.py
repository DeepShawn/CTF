"""Small starting points for Python, bytes and local files."""

from collections import Counter
from pathlib import Path


def number_forms(text, base):
    """Read one integer and display it in three bases."""
    value = int(text, base)
    return {"decimal": value, "hex": hex(value), "binary": bin(value)}


def take_slice(text, start, stop):
    """Extract a slice. The stop position is excluded."""
    return {"length": len(text), "slice": text[start:stop], "last": text[-1:]}


def file_prefix(path, limit):
    """Read at most limit bytes from a file opened in binary mode."""
    if limit < 0:
        raise ValueError("limit must be non-negative")
    with Path(path).open("rb") as source:
        header = source.read(limit)
    return {"read": len(header), "hex": header.hex(" ")}


def file_lines(path):
    """Read UTF-8 lines and give each line a one-based number."""
    with Path(path).open(encoding="utf-8") as source:
        return [(number, line.removesuffix("\n")) for number, line in enumerate(source, 1)]


def text_counts(text):
    """Count repeated lines, preserving the order of their first occurrence."""
    return dict(Counter(text.splitlines()))


def decode_or_report(data):
    """Keep the offset and bytes of the first invalid UTF-8 sequence."""
    try:
        return {"text": data.decode("utf-8")}
    except UnicodeDecodeError as error:
        return {"offset": error.start, "bytes": data[error.start:error.end].hex(" ")}


def chunk_bytes(data, width):
    """Split bytes into consecutive chunks and keep their offsets."""
    if width < 1:
        raise ValueError("width must be positive")
    return [(offset, data[offset:offset + width].hex(" ")) for offset in range(0, len(data), width)]


def insert_record(records, title, value):
    """Copy a dictionary and set one named field for the next step."""
    updated = dict(records)
    updated[title] = value
    return updated
