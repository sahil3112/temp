import ipaddress
import socket
from urllib.parse import urlsplit

ALLOWED_SCHEMES = {"http", "https"}

ALLOWED_HOSTS = {"profiles.trustedpartner.example"}

BLOCKED_NETWORKS = [
    ipaddress.ip_network(cidr)
    for cidr in (
        "0.0.0.0/8",        # "this" network
        "10.0.0.0/8",       # private (RFC 1918)
        "100.64.0.0/10",    # carrier-grade NAT
        "127.0.0.0/8",      # loopback
        "169.254.0.0/16",   # link-local, includes the 169.254.169.254 cloud metadata service
        "172.16.0.0/12",    # private (RFC 1918)
        "192.168.0.0/16",   # private (RFC 1918)
        "224.0.0.0/4",      # multicast
        "240.0.0.0/4",      # reserved
        "::/128",           # IPv6 unspecified
        "::1/128",          # IPv6 loopback
        "64:ff9b::/96",     # NAT64 (can embed internal IPv4 addresses)
        "fc00::/7",         # IPv6 unique local
        "fe80::/10",        # IPv6 link-local
        "ff00::/8",         # IPv6 multicast
    )
]


class URLValidationError(ValueError):
    """Raised when a user-supplied URL is not safe to fetch."""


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


def _resolve(hostname: str, port: int) -> set:
    try:
        infos = socket.getaddrinfo(hostname, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror:
        raise URLValidationError("Host could not be resolved") from None
    return {info[4][0].split("%")[0] for info in infos}  # drop any IPv6 zone id


def _is_blocked(address: str) -> bool:
    ip = ipaddress.ip_address(address)
    if ip.version == 6 and ip.ipv4_mapped:  # ::ffff:127.0.0.1 is really 127.0.0.1
        ip = ip.ipv4_mapped
    return any(ip in network for network in BLOCKED_NETWORKS)
