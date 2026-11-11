"""
Base-62 encoding.

Alphabet = 0-9 (10) + a-z (26) + A-Z (26) = 62 characters.
Same idea as decimal (base 10) or binary (base 2), just with 62 symbols.

Why base-62?  All 62 characters are URL-safe (no encoding needed) and
6 characters already give 62^6 = 56,800,235,584 unique codes.

Example:  encode_base62(125) -> "21"   because 125 = 2*62 + 1
"""

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)  # 62


def encode_base62(number: int) -> str:
    if number < 0:
        raise ValueError("number must be >= 0")
    if number == 0:
        return ALPHABET[0]

    chars = []
    while number > 0:
        number, remainder = divmod(number, BASE)  # divmod(125, 62) -> (2, 1)
        chars.append(ALPHABET[remainder])
    # Remainders come out least-significant first, so reverse them.
    return "".join(reversed(chars))


def decode_base62(code: str) -> int:
    number = 0
    for char in code:
        number = number * BASE + ALPHABET.index(char)
    return number


if __name__ == "__main__":
    # Quick self-test:  python -m app.shortener
    for n in (0, 1, 61, 62, 125, 1_000_000, 56_800_235_583):
        code = encode_base62(n)
        assert decode_base62(code) == n
        print(f"{n:>15} -> {code}")
