"""Known-input cryptography and arithmetic examples."""

import hashlib
import hmac
import math
import zlib


def sha256_text(text):
    """Hash the UTF-8 bytes of text. A final newline affects the digest."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def hmac_tag(message, key):
    """Compute a tag using a key already known to both sides."""
    return hmac.digest(key, message, "sha256").hex()


def verify_digest(data, expected):
    """Recompute a digest and compare it with a trusted reference."""
    reference = bytes.fromhex(expected)
    return hmac.compare_digest(hashlib.sha256(data).digest(), reference)


def xor_bytes(data, key):
    """Combine bytes with a supplied, repeating key."""
    if not key:
        raise ValueError("key must contain at least one byte")
    return bytes(byte ^ key[index % len(key)] for index, byte in enumerate(data))


def pkcs7_bytes(data, block_size):
    """Pad bytes to a block boundary, including one block if aligned."""
    if not 1 <= block_size <= 255:
        raise ValueError("block_size must be between 1 and 255")
    count = block_size - len(data) % block_size
    return data + bytes([count]) * count


def modular_power(value, exponent, modulus):
    """Use modular exponentiation without first evaluating the huge power."""
    return pow(value, exponent, modulus)


def modular_inverse(value, modulus):
    """Find the multiplicative inverse where the two numbers are coprime."""
    if modulus < 2 or math.gcd(value, modulus) != 1:
        raise ValueError("the modulus and value must be coprime")
    return pow(value, -1, modulus)


def rsa_roundtrip(value, modulus, public_exponent, private_exponent):
    """Demonstrate RSA integer arithmetic using explicitly supplied parameters."""
    if not 0 <= value < modulus:
        raise ValueError("value must be smaller than the modulus")
    encrypted = pow(value, public_exponent, modulus)
    restored = pow(encrypted, private_exponent, modulus)
    return {"encrypted": encrypted, "restored": restored}


def crc32_checksum(data):
    """Compute the eight-digit CRC32 checksum used to detect corruption."""
    return f"{zlib.crc32(data) & 0xffffffff:08x}"


def derive_test_key(passphrase, salt):
    """Derive a known-input classroom key using PBKDF2-HMAC-SHA256."""
    return hashlib.pbkdf2_hmac("sha256", passphrase, salt, 200_000).hex()
