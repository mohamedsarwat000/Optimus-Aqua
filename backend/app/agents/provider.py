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


async def custom_provider_http_client(base_url: str) -> AsyncClient:
    invalid_url = "أدخل عنوان HTTPS عاماً لمزود نموذج اللغة، مثل https://api.openai.com/v1."
    try:
        url = URL(base_url)
    except InvalidURL:
        raise ValueError(invalid_url) from None

    if (
        url.scheme != "https"
        or not url.host
        or "@" in base_url.partition("://")[2].partition("/")[0]
        or "?" in base_url
        or "#" in base_url
        or "\\" in base_url
        or any(character.isspace() for character in base_url)
    ):
        raise ValueError(invalid_url)

    hostname = url.raw_host.decode("ascii")
    try:
        records = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(
                hostname, url.port or 443, type=socket.SOCK_STREAM
            ),
            timeout=5,
        )
    except (OSError, TimeoutError):
        raise ValueError("تعذر العثور على عنوان مزود نموذج اللغة.") from None

    addresses = [ipaddress.ip_address(record[4][0]) for record in records]
    if not addresses or not all(map(_is_public, addresses)):
        raise ValueError(invalid_url)

    # Connect to the validated address while verifying TLS for the configured hostname.
    address = str(next((ip for ip in addresses if ip.version == 4), addresses[0]))

    async def pin_destination(request: Request) -> None:
        if (request.url.scheme, request.url.raw_host, request.url.port) != (
            url.scheme, url.raw_host, url.port
        ):
            raise ValueError(invalid_url)
        request.headers["Host"] = url.netloc.decode("ascii")
        request.extensions["sni_hostname"] = hostname
        request.url = request.url.copy_with(host=address)

    return DefaultAsyncHttpxClient(
        event_hooks={"request": [pin_destination]},
        follow_redirects=False,
        trust_env=False,
    )
