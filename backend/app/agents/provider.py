import asyncio
import ipaddress
import socket

from httpx2 import AsyncClient, InvalidURL, Request, URL
from openai import DefaultAsyncHttpxClient


_IPV6_GLOBAL_UNICAST = ipaddress.IPv6Network("2000::/3")


def _is_public(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if not address.is_global or address.is_multicast:
        return False
    if isinstance(address, ipaddress.IPv6Address):
        return address in _IPV6_GLOBAL_UNICAST and not (address.sixtofour or address.teredo)
    return True


async def custom_provider_http_client(
    base_url: str, *, configured_base_url: str | None = None
) -> AsyncClient:
    invalid_url = "أدخل عنوان HTTP أو HTTPS صالحاً لمزود نموذج اللغة."
    try:
        url = URL(base_url)
    except InvalidURL:
        raise ValueError(invalid_url) from None

    if (
        url.scheme not in {"http", "https"}
        or not url.host
        or "@" in base_url.partition("://")[2].partition("/")[0]
        or "?" in base_url
        or "#" in base_url
        or "\\" in base_url
        or any(character.isspace() for character in base_url)
    ):
        raise ValueError(invalid_url)

    hostname = url.raw_host.decode("ascii")
    default_port = 443 if url.scheme == "https" else 80
    try:
        records = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(
                hostname, url.port if url.port is not None else default_port, type=socket.SOCK_STREAM
            ),
            timeout=5,
        )
    except (OSError, TimeoutError):
        raise ValueError("تعذر العثور على عنوان مزود نموذج اللغة.") from None

    addresses = [ipaddress.ip_address(record[4][0]) for record in records]
    if not addresses:
        raise ValueError("تعذر العثور على عنوان مزود نموذج اللغة.")
    if not all(map(_is_public, addresses)):
        try:
            configured_url = URL(configured_base_url) if configured_base_url else None
        except InvalidURL:
            configured_url = None
        if configured_url is None or str(url).rstrip("/") != str(configured_url).rstrip("/"):
            raise ValueError("اضبط عنوان المزود المحلي في OPENAI_BASE_URL على الخادم أولاً.")

    # Pin the validated address and preserve the hostname for routing and HTTPS verification.
    address = str(next((ip for ip in addresses if ip.version == 4), addresses[0]))

    async def pin_destination(request: Request) -> None:
        if (request.url.scheme, request.url.raw_host, request.url.port) != (
            url.scheme, url.raw_host, url.port
        ):
            raise ValueError(invalid_url)
        request.headers["Host"] = url.netloc.decode("ascii")
        if url.scheme == "https":
            request.extensions["sni_hostname"] = hostname
        request.url = request.url.copy_with(host=address)

    return DefaultAsyncHttpxClient(
        event_hooks={"request": [pin_destination]},
        follow_redirects=False,
        trust_env=False,
    )
