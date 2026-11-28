import ipaddress
import socket
from urllib.parse import urlsplit

ALLOWED_SCHEMES = {"http", "https"}

ALLOWED_HOSTS = {"profiles.trustedpartner.example"}

BLOCKED_NETWORKS = [
    ipaddress.ip_network(cidr)
    for cidr in (
        "0.0.0.0/8",
        "10.0.0.0/8",
        "127.0.0.0/8",
        "169.254.0.0/16",
        "172.16.0.0/12",
    )
]

class URLValidationError(ValueError):
    """Raised when a user-supplied URL is not safe to fetch."""

def _resolve(hostname: str, port: int) -> set:
    try:
        infos = socket.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise URLValidationError("Host could not be resolved") from None
    return {info[4][0].split("%")[0] for info in infos}


def _is_blocked(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return any(ip in network for network in BLOCKED_NETWORKS)


def validate_url(url: str) -> None:
    if not url.isascii() or not url.isprintable() or " " in url or "\\" in url:
        raise URLValidationError("URL is malformed")
    try:
        parts = urlsplit(url)
        hostname, port = parts.hostname, parts.port
    except ValueError:
        raise URLValidationError("URL is malformed") from None

    if parts.scheme not in ALLOWED_SCHEMES:  # urlsplit lower-cases the scheme
        raise URLValidationError("Only http and https URLs are allowed")
    if parts.username is not None or parts.password is not None:
        raise URLValidationError("URLs with embedded credentials are not allowed")
    if hostname not in ALLOWED_HOSTS:  # urlsplit lower-cases the hostname
        raise URLValidationError("Host is not on the approved partner list")

    port = port or (443 if parts.scheme == "https" else 80)
    for address in _resolve(hostname, port):
        if _is_blocked(address):
            raise URLValidationError("Host resolves to a blocked internal address")
