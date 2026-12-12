"""Conversions between bytes, text and common display formats."""

import base64
import html
import json
import quopri
import struct
import unicodedata
from urllib.parse import parse_qsl, unquote_to_bytes, urlsplit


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


def base64url_bytes(text):
    """Add missing padding and decode with the URL-safe alphabet."""
    padded = text + "=" * (-len(text) % 4)
    return base64.b64decode(padded, altchars=b"-_", validate=True)


def base85_roundtrip(text):
    """Use the same Base85 alphabet for the encoder and decoder."""
    encoded = base64.b85encode(text.encode("utf-8"))
    return {"base85": encoded.decode("ascii"), "restored": base64.b85decode(encoded).decode("utf-8")}


def bits_text(text):
    """Convert space-separated eight-bit groups to bytes and then UTF-8."""
    groups = text.split()
    if any(len(group) != 8 or set(group) - {"0", "1"} for group in groups):
        raise ValueError("each group must contain eight bits")
    return bytes(int(group, 2) for group in groups).decode("utf-8")


def quoted_printable_text(data):
    """Decode quoted-printable bytes and interpret the resulting UTF-8."""
    return quopri.decodestring(data).decode("utf-8")


def percent_text(text):
    """Decode percent escapes through bytes, preserving literal plus signs."""
    return unquote_to_bytes(text).decode("utf-8")


def utf16_with_bom(data):
    """Let the byte-order mark select UTF-16 byte order."""
    if data[:2] not in (b"\xff\xfe", b"\xfe\xff"):
        raise ValueError("UTF-16 byte-order mark is missing")
    return data.decode("utf-16")


def normalize_nfc(text):
    """Show the byte effect of composing equivalent Unicode characters."""
    normalized = unicodedata.normalize("NFC", text)
    return {"before": text.encode("utf-8").hex(" "), "after": normalized.encode("utf-8").hex(" ")}


def visible_whitespace(text):
    """Display spaces, tabs and line endings without dropping them."""
    marks = str.maketrans({" ": "·", "\t": "<TAB>", "\r": "<CR>", "\n": "<LF>\n"})
    return text.translate(marks)


def packed_ints(number, signed_value):
    """Store a big-endian unsigned short and signed byte; read them back."""
    data = struct.pack(">Hb", number, signed_value)
    return {"bytes": data.hex(" "), "values": struct.unpack(">Hb", data)}


def html_entity_text(text):
    """Decode HTML character references in a local string."""
    return html.unescape(text)
