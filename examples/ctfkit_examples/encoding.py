"""Conversions between bytes, text and common display formats."""

import base64
import json
import unicodedata
from urllib.parse import parse_qsl, urlsplit


def hex_text(value):
    """Read pairs of hexadecimal digits, then decode those bytes as UTF-8."""
    return bytes.fromhex(value).decode("utf-8")


def utf8_bytes(text):
    """Show the actual bytes of a piece of text and their count."""
    data = text.encode("utf-8")
    return {"byte_count": len(data), "hex": data.hex(" ")}


def base64_text(value):
    """Validate Base64 before interpreting the result as UTF-8."""
    return base64.b64decode(value, validate=True).decode("utf-8")


def base32_roundtrip(text):
    """Encode UTF-8 bytes in Base32 and read the encoded value back."""
    encoded = base64.b32encode(text.encode("utf-8"))
    return encoded.decode("ascii"), base64.b32decode(encoded).decode("utf-8")


def url_parameters(url):
    """Read a local URL string without opening it. Keep repeated keys."""
    return parse_qsl(urlsplit(url).query, keep_blank_values=True)


def integer_orders(hex_value):
    """Read the same bytes as big-endian and little-endian integers."""
    data = bytes.fromhex(hex_value)
    return {order: int.from_bytes(data, order) for order in ("big", "little")}


def codepoints(text):
    """List characters by Unicode code point, including invisible ones."""
    return [(f"U+{ord(char):04X}", unicodedata.name(char, "UNNAMED")) for char in text]


def pretty_json(text):
    """Read JSON as data and print it with readable indentation."""
    return json.dumps(json.loads(text), ensure_ascii=False, sort_keys=True, indent=2)
