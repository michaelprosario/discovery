import pytest

from src.infrastructure.url_safety import is_blocked_ip, normalize_absolute_http_url


@pytest.mark.parametrize("url", [
    "/go/v1/example",
    "ftp://example.com/article",
    "https://user:pass@example.com/article",
])
def test_relative_or_untrusted_urls_are_rejected(url):
    with pytest.raises(ValueError):
        normalize_absolute_http_url(url)


@pytest.mark.parametrize("address", [
    "127.0.0.1",
    "10.0.0.1",
    "192.168.1.1",
    "::1",
    "fe80::1",
])
def test_private_addresses_are_blocked(address):
    assert is_blocked_ip(address)
