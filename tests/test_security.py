"""Unit tests for the URL-validation security layer."""
import pytest
from fastapi import HTTPException

from app.security import generate_code, validate_target_url


@pytest.mark.parametrize("url", [
    "https://google.com",
    "http://example.com/a/b?c=1",
])
def test_good_urls_pass(url):
    assert validate_target_url(url) == url


@pytest.mark.parametrize("url", [
    "http://localhost/x",
    "http://127.0.0.1",
    "http://169.254.169.254/latest/meta-data",   # cloud metadata (SSRF)
    "https://10.0.0.5",                           # private range
    "https://192.168.1.1",
    "http://foo.internal",
])
def test_bad_urls_blocked(url):
    with pytest.raises(HTTPException):
        validate_target_url(url)


def test_generated_code_length_and_charset():
    code = generate_code()
    assert len(code) == 7
    assert all(ch.isalnum() for ch in code)
