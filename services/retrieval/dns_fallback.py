import socket
import time
from urllib.parse import urlparse

import dns.resolver

from core.config import get_config, logger


_QDRANT_HOST = urlparse(get_config().qdrant_url).hostname
_DNS_CACHE_TTL_SECONDS = 60.0
_dns_cache: tuple[float, list[str]] | None = None
_original_getaddrinfo = socket.getaddrinfo


def invalidate_dns_cache() -> None:
    global _dns_cache
    _dns_cache = None


def _resolve_qdrant_ips(host: str) -> list[str]:
    global _dns_cache

    now = time.monotonic()
    if _dns_cache is not None and now - _dns_cache[0] < _DNS_CACHE_TTL_SECONDS:
        return _dns_cache[1]

    last_error: Exception | None = None
    for nameservers in (None, ["1.1.1.1", "8.8.8.8"]):
        try:
            if nameservers is None:
                resolver = dns.resolver.Resolver(configure=True)
            else:
                resolver = dns.resolver.Resolver(configure=False)
                resolver.nameservers = nameservers
            resolver.timeout = 3
            resolver.lifetime = 5
            answer = resolver.resolve(host, "A")
            ips = [record.address for record in answer]
            if ips:
                _dns_cache = (now, ips)
                logger.warning(
                    "System DNS failed; resolved Qdrant host via direct DNS",
                    host=host,
                    addresses=ips,
                )
                return ips
        except Exception as exc:
            last_error = exc

    raise socket.gaierror(
        socket.EAI_NONAME,
        f"Qdrant host resolution failed via system and direct DNS: {last_error}",
    )


def _getaddrinfo_with_dns_fallback(
    host,
    port,
    family=0,
    type=0,
    proto=0,
    flags=0,
):
    try:
        return _original_getaddrinfo(host, port, family, type, proto, flags)
    except socket.gaierror:
        hostname = host.decode("ascii", "ignore") if isinstance(host, bytes) else host
        if hostname != _QDRANT_HOST:
            raise

        ips = _resolve_qdrant_ips(host)
        socktype = type or socket.SOCK_STREAM
        protocol = proto or socket.IPPROTO_TCP

        results = [
            (socket.AF_INET, socktype, protocol, "", (ip, int(port)))
            for ip in ips
            if family in (socket.AF_UNSPEC, socket.AF_INET)
        ]
        if not results:
            raise
        return results


def install_dns_fallback() -> None:
    if getattr(socket.getaddrinfo, "_datapilot_qdrant_fallback", False):
        return
    socket.getaddrinfo = _getaddrinfo_with_dns_fallback
    socket.getaddrinfo._datapilot_qdrant_fallback = True
