"""Parse data from saved text, logs and protocol headers."""

import csv
import io
import ipaddress
import json
import re
import struct
from collections import Counter
from datetime import datetime, timezone


def utc_timestamp(seconds):
    """Convert Unix seconds to a timestamp with an explicit UTC offset."""
    return datetime.fromtimestamp(seconds, tz=timezone.utc).isoformat()


def csv_counts(text, column):
    """Count CSV values using quoted-field handling and a named column."""
    rows = csv.DictReader(io.StringIO(text))
    if not rows.fieldnames or column not in rows.fieldnames:
        raise ValueError("CSV column not found")
    return dict(Counter(row[column] for row in rows))


def web_status_counts(text):
    """Count response status codes in local Apache-style access log lines."""
    status = re.compile(r'"[^"\r\n]*"\s+(\d{3})\s+')
    return dict(Counter(match[1] for line in text.splitlines() if (match := status.search(line))))


def http_headers(text):
    """Preserve the order and repetitions of headers from a saved message."""
    lines = text.splitlines()
    headers = []
    for line in lines[1:]:
        if not line:
            break
        key, separator, value = line.partition(":")
        if not separator:
            raise ValueError("a header must contain a colon")
        headers.append((key.strip(), value.strip()))
    return headers


def address_in_network(address, network):
    """Compare two local IP values without sending packets."""
    return ipaddress.ip_address(address) in ipaddress.ip_network(network)


def modbus_header(data):
    """Read the named fields from a saved Modbus/TCP message."""
    if len(data) < 8:
        raise ValueError("header and function code require at least eight bytes")
    transaction, protocol, length, unit, function = struct.unpack_from(">HHHBB", data)
    if protocol != 0 or length != len(data) - 6:
        raise ValueError("protocol ID or message length does not match")
    return {"transaction": transaction, "unit": unit, "function": function}


def line_search(text, marker):
    """Find literal text in saved lines and retain the line numbers."""
    return [(index, line) for index, line in enumerate(text.splitlines(), 1) if marker in line]


def json_lines(text):
    """Parse one JSON value per nonblank line."""
    return [json.loads(line) for line in text.splitlines() if line.strip()]


def http_message_parts(data):
    """Split a saved HTTP message into start line, header bytes and body."""
    headers, separator, body = data.partition(b"\r\n\r\n")
    if not separator:
        raise ValueError("header terminator is missing")
    first, *fields = headers.split(b"\r\n")
    return {"start_line": first.decode("ascii"), "header_lines": len(fields), "body": body}


def to_utc(text):
    """Normalize a time with an explicit numeric offset to UTC."""
    value = datetime.fromisoformat(text)
    if value.utcoffset() is None:
        raise ValueError("supply a time zone offset")
    return value.astimezone(timezone.utc).isoformat()


def pcap_summary(data):
    """Read saved classic PCAP frame lengths without interpreting payloads."""
    orders = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">",
              b"\x4d\x3c\xb2\xa1": "<", b"\xa1\xb2\x3c\x4d": ">"}
    order = orders.get(data[:4])
    if len(data) < 24 or order is None:
        raise ValueError("classic PCAP header is missing")
    link_type = struct.unpack_from(order + "I", data, 20)[0] & 0xffff
    offset = 24
    lengths = []
    while offset < len(data):
        if len(data) - offset < 16:
            raise ValueError("incomplete record header")
        _, _, captured, original = struct.unpack_from(order + "IIII", data, offset)
        offset += 16 + captured
        if offset > len(data) or captured > original:
            raise ValueError("record length is inconsistent")
        lengths.append((captured, original))
    return {"link_type": link_type, "frame_lengths": lengths}


def dns_header(data):
    """Read transaction ID and counts from a local DNS header."""
    if len(data) < 12:
        raise ValueError("DNS header requires 12 bytes")
    transaction, flags, questions, answers, _, _ = struct.unpack_from("!6H", data)
    return {"transaction": f"0x{transaction:04x}", "response": bool(flags & 0x8000),
            "questions": questions, "answers": answers}


def subnet_range(text):
    """Report the complete address range of a local CIDR value."""
    network = ipaddress.ip_network(text, strict=False)
    return {"first": str(network.network_address), "last": str(network.broadcast_address),
            "size": network.num_addresses}


def csv_to_json(text):
    """Read a CSV header and preserve text fields when exporting JSON."""
    rows = list(csv.DictReader(io.StringIO(text)))
    return json.dumps(rows, ensure_ascii=False)


def http_content_length(data):
    """Compare the Content-Length value with bytes in a saved message."""
    headers, separator, body = data.partition(b"\r\n\r\n")
    if not separator:
        raise ValueError("header terminator is missing")
    values = []
    for line in headers.split(b"\r\n")[1:]:
        name, delimiter, value = line.partition(b":")
        if delimiter and name.lower() == b"content-length":
            values.append(value.strip())
    if len(values) != 1 or not values[0].isdigit():
        raise ValueError("one decimal Content-Length is required")
    declared = int(values[0])
    return {"declared": declared, "actual": len(body), "matches": declared == len(body)}


def marker_find(data, marker):
    """Locate a known byte marker in a local sample."""
    if not marker:
        raise ValueError("marker must contain bytes")
    offset = data.find(marker)
    return {"offset": offset, "hex": marker.hex(" ")} if offset >= 0 else None
