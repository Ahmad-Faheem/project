"""Unit tests: pure functions, no database, no network."""
from app.shortener import decode_base62, encode_base62


def test_roundtrip():
    for n in (0, 1, 61, 62, 125, 1_000_000, 56_800_235_583):
        assert decode_base62(encode_base62(n)) == n


def test_known_values():
    assert encode_base62(0) == "0"
    assert encode_base62(61) == "Z"
    assert encode_base62(62) == "10"
    assert encode_base62(125) == "21"
