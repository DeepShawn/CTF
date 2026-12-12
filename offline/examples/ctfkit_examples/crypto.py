"""Known-input cryptography and arithmetic examples."""

import hashlib
import hmac
import math
import zlib
from collections import Counter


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


def derive_test_key(passphrase, salt, rounds=200_000):
    """Derive a 32-byte PBKDF2-HMAC-SHA256 key with known inputs."""
    if rounds < 1:
        raise ValueError("迭代次数必须为正整数")
    native = getattr(hashlib, "pbkdf2_hmac", None)
    if native is not None:
        return native("sha256", passphrase, salt, rounds).hex()

    # Browser Python can lack OpenSSL. A 32-byte result uses one SHA-256 block.
    keyed_hash = hmac.new(passphrase, digestmod="sha256")
    first = keyed_hash.copy()
    first.update(salt + (1).to_bytes(4, "big"))
    previous = first.digest()
    result = int.from_bytes(previous, "big")
    for _ in range(rounds - 1):
        current = keyed_hash.copy()
        current.update(previous)
        previous = current.digest()
        result ^= int.from_bytes(previous, "big")
    return result.to_bytes(32, "big").hex()


def gcd_trace(left, right):
    """Show the quotients and remainders of the Euclidean algorithm."""
    left, right = abs(left), abs(right)
    steps = []
    while right:
        quotient, remainder = divmod(left, right)
        steps.append((left, right, quotient, remainder))
        left, right = right, remainder
    return {"steps": steps, "gcd": left}


def extended_gcd(left, right):
    """Return the gcd and coefficients satisfying left*x + right*y = gcd."""
    remainder, next_remainder = left, right
    x, next_x = 1, 0
    y, next_y = 0, 1
    while next_remainder:
        quotient = remainder // next_remainder
        remainder, next_remainder = next_remainder, remainder - quotient * next_remainder
        x, next_x = next_x, x - quotient * next_x
        y, next_y = next_y, y - quotient * next_y
    if remainder < 0:
        return -remainder, -x, -y
    return remainder, x, y


def crt_pair(a, modulus_a, b, modulus_b):
    """Combine two congruences for coprime moduli and report the period."""
    if min(modulus_a, modulus_b) < 2 or math.gcd(modulus_a, modulus_b) != 1:
        raise ValueError("moduli must be greater than one and coprime")
    offset = ((b - a) * pow(modulus_a, -1, modulus_b)) % modulus_b
    period = modulus_a * modulus_b
    return {"solution": (a + modulus_a * offset) % period, "period": period}


def xor_known_steps(data, key):
    """Show every operation with one already supplied XOR key byte."""
    if not 0 <= key <= 255:
        raise ValueError("key must be a byte")
    return [(index, f"{value:02x} XOR {key:02x} = {value ^ key:02x}") for index, value in enumerate(data)]


def unpad_known(data, block_size):
    """Validate PKCS#7 block length and suffix bytes before removing them."""
    if not 1 <= block_size <= 255 or not data or len(data) % block_size:
        raise ValueError("the data must contain complete nonempty blocks")
    count = data[-1]
    if not 1 <= count <= block_size or data[-count:] != bytes([count]) * count:
        raise ValueError("invalid PKCS#7 suffix")
    return data[:-count]


def sha_family(data):
    """Apply three explicitly named hash algorithms to the same bytes."""
    return {name: hashlib.new(name, data).hexdigest() for name in ("sha256", "sha512", "sha3_256")}


def verify_hmac_tag(message, key, expected_tag):
    """Compare the HMAC of known bytes with a supplied reference tag."""
    actual = hmac.digest(key, message, "sha256")
    return hmac.compare_digest(actual, bytes.fromhex(expected_tag))


def dh_roundtrip(prime, generator, private_a, private_b):
    """Show both sides of a known-input, small-number key exchange."""
    public_a = pow(generator, private_a, prime)
    public_b = pow(generator, private_b, prime)
    shared_a = pow(public_b, private_a, prime)
    shared_b = pow(public_a, private_b, prime)
    return {"public": (public_a, public_b), "shared": (shared_a, shared_b)}


def byte_entropy(data):
    """Measure the Shannon entropy of a byte sample in bits per byte."""
    count = len(data)
    if not count:
        return 0.0
    probabilities = (frequency / count for frequency in Counter(data).values())
    return round(-sum(p * math.log2(p) for p in probabilities), 6)


def blake2s_hex(data, digest_size=32):
    """Produce a BLAKE2s digest of a chosen byte length."""
    return hashlib.blake2s(data, digest_size=digest_size).hexdigest()


def caesar_shift(text, offset):
    """Shift ASCII letters using a supplied amount, preserving case."""
    transformed = []
    for char in text:
        if 'A' <= char <= 'Z' or 'a' <= char <= 'z':
            first = ord('A' if char.isupper() else 'a')
            char = chr(first + (ord(char) - first + offset) % 26)
        transformed.append(char)
    return "".join(transformed)


def vigenere_letters(text, key):
    """Combine uppercase letters with a supplied, repeating letter key."""
    if not key or any(not 'A' <= char <= 'Z' for char in text + key):
        raise ValueError("use uppercase A–Z and a nonempty key")
    first = ord('A')
    output = []
    for index, letter in enumerate(text):
        shift = ord(key[index % len(key)]) - first
        output.append(chr(first + (ord(letter) - first + shift) % 26))
    return "".join(output)


def xor_observed(cipher, known, offset=0):
    """只回代给出的已知字节，不外推其他位置。"""
    if not known or offset < 0 or offset + len(known) > len(cipher):
        raise ValueError("已知片段超出密文范围")
    observed = ["??"] * len(cipher)
    for i, p in enumerate(known, offset):
        k = p ^ cipher[i]
        assert p ^ k == cipher[i]
        observed[i] = f"{k:02x}"
    return " ".join(observed)


def xor_period_sample(cipher, known, period, offset=0):
    """输入明确的重复周期，标记还没有观测到的项。"""
    if not known or not 1 <= period <= 128 or offset < 0 or offset + len(known) > len(cipher):
        raise ValueError("请核对周期与位置")
    key = [None] * period
    for i, p in enumerate(known, offset):
        j = i % period
        value = p ^ cipher[i]
        if key[j] not in (None, value):
            raise ValueError(f"位置 {i} 与先前给出的条件不符")
        key[j] = value
    return " ".join("??" if k is None else f"{k:02x}" for k in key)


def caesar_known(cipher, prefix):
    """两个序号的差给出位移，用其余字母核对。"""
    if not prefix or len(prefix) > len(cipher) or not all("A" <= c <= "Z" for c in cipher + prefix):
        raise ValueError("请填写对齐的大写英文字母")
    shift = (ord(cipher[0]) - ord(prefix[0])) % 26
    output = "".join(chr(65 + (ord(c) - 65 - shift) % 26) for c in cipher)
    if not output.startswith(prefix):
        raise ValueError("位移不一致")
    return shift, output


def vigenere_known(cipher, prefix, period):
    """根据大写字母前缀观察重复位移。"""
    if not 1 <= period <= 32 or not prefix or len(prefix) > len(cipher):
        raise ValueError("请核对前缀和周期")
    if not all("A" <= c <= "Z" for c in cipher + prefix):
        raise ValueError("请只用大写英文字母")
    key = ["?"] * period
    for i, p in enumerate(prefix):
        k = chr(65 + (ord(cipher[i]) - ord(p)) % 26)
        if key[i % period] not in ("?", k):
            raise ValueError("前缀与周期不符")
        key[i % period] = k
    return "".join(key)


def affine_known(cipher, prefix):
    """第一个字母约束 b，后面的字母检验候选。"""
    if not prefix or len(prefix) > len(cipher) or not all("A" <= c <= "Z" for c in cipher + prefix):
        raise ValueError("请填写对齐的大写英文字母")
    pairs = [(ord(p) - 65, ord(c) - 65) for p, c in zip(prefix, cipher)]
    matches = []
    for a in range(1, 26):
        if math.gcd(a, 26) != 1:
            continue
        b = (pairs[0][1] - a * pairs[0][0]) % 26
        if all((a * p + b) % 26 == c for p, c in pairs):
            matches.append((a, b))
    return matches


def hill_known(cipher, plain):
    """两个二字母分组作为两列，计算二阶密钥矩阵。"""
    if len(plain) != 4 or len(cipher) != 4 or not all("A" <= c <= "Z" for c in plain + cipher):
        raise ValueError("两栏各填四个大写字母")
    a, c, b, d = [ord(ch) - 65 for ch in plain]
    u, w, v, x = [ord(ch) - 65 for ch in cipher]
    inv = pow(a * d - b * c, -1, 26)
    result = []
    for left, right in [(u, v), (w, x)]:
        result.append([(left * d - right * c) * inv % 26, (-left * b + right * a) * inv % 26])
    if math.gcd(result[0][0] * result[1][1] - result[0][1] * result[1][0], 26) != 1:
        raise ValueError("得到的密钥矩阵不可逆")
    return result
