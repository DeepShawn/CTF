"""Parse data from saved text, logs and protocol headers."""

import csv
import io
import ipaddress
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
