"""Safe URL syntax and network destination validation."""

import ipaddress
import socket
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit


def normalize_absolute_http_url(value: str) -> str:
    """Normalize a usable absolute HTTP(S) URL, or raise ValueError."""
    if not isinstance(value, str):
        raise ValueError("URL must be a string")

    value = value.strip()
    if not value:
        raise ValueError("URL cannot be empty")

    parsed = urlsplit(value)
    scheme = parsed.scheme.lower()
    if scheme not in ("http", "https"):
        raise ValueError("URL must use HTTP or HTTPS")
    if not parsed.netloc or not parsed.hostname:
        raise ValueError("URL must include a hostname")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("URL credentials are not allowed")

    port = parsed.port
    if port is not None and port not in (80, 443):
        raise ValueError("Unsafe URL port")

    hostname = parsed.hostname.rstrip(".").lower()
    if len(hostname) > 253:
        raise ValueError("Hostname is too long")

    if ":" in hostname:
        host_text = f"[{hostname}]"
    else:
        host_text = hostname

    port_text = f":{port}" if port is not None else ""
    normalized = urlunsplit((scheme, host_text + port_text, parsed.path or "/", parsed.query, ""))
    return normalized


def is_blocked_ip(address: str) -> bool:
    """Return True for IP ranges that must not receive application traffic."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return True

    return (
        not ip.is_global
        or ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_public_destination(url: str) -> str:
    """Validate URL syntax and resolve every hostname answer to public IPs."""
    normalized = normalize_absolute_http_url(url)
    parsed = urlsplit(normalized)
    hostname = parsed.hostname
    if not hostname:
        raise ValueError("URL must include a hostname")

    try:
        ipaddress.ip_address(hostname)
        addresses = [hostname]
    except ValueError:
        try:
            answers = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80),
                                         type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise ValueError("Hostname could not be resolved") from exc
        addresses = list(dict.fromkeys(answer[4][0] for answer in answers))

    if not addresses:
        raise ValueError("Hostname did not resolve")
    blocked = [address for address in addresses if is_blocked_ip(address)]
    if blocked:
        raise ValueError("Destination resolves to a non-public address")
    return normalized
