import asyncio
import json
import socket
import unittest
from unittest.mock import patch

from httpx2 import AsyncClient, MockTransport, Request, Response

from app.agents import base, provider


def dns_record(address: str) -> tuple:
    return (socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (address, 443))


class SimulationProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_custom_provider_uses_pinned_address_and_run_credentials(self) -> None:
        requests = []

        def mock_completion(request: Request) -> Response:
            requests.append(request)
            return Response(200, json={"choices": [{"message": {"content": "mock reply"}}]})

        with (
            patch.object(asyncio.get_running_loop(), "getaddrinfo", return_value=[dns_record("8.8.8.8")]),
            patch.object(
                provider,
                "DefaultAsyncHttpxClient",
                side_effect=lambda **options: AsyncClient(transport=MockTransport(mock_completion), **options),
            ),
            patch.object(base, "get_openai_client") as default_client,
        ):
            async with base.simulation_llm("custom-model", "mock-key", base_url="https://provider.test/v1"):
                reply = await base.run_tool_agent("system", "user", [], {})

        self.assertEqual(reply, "mock reply")
        default_client.assert_not_called()
        self.assertEqual(len(requests), 1)
        request = requests[0]
        self.assertEqual(str(request.url), "https://8.8.8.8/v1/chat/completions")
        self.assertEqual(request.headers["host"], "provider.test")
        self.assertEqual(request.extensions["sni_hostname"], "provider.test")
        self.assertEqual(request.headers["authorization"], "Bearer mock-key")
        self.assertEqual(json.loads(request.content)["model"], "custom-model")

    async def test_rejects_private_resolution_and_missing_custom_key(self) -> None:
        with patch.object(
            asyncio.get_running_loop(), "getaddrinfo",
            return_value=[dns_record("8.8.8.8"), dns_record("127.0.0.1")],
        ):
            with self.assertRaises(ValueError):
                await provider.custom_provider_http_client("https://provider.test/v1")

        with patch.object(base, "get_openai_client") as default_client:
            with self.assertRaises(ValueError):
                async with base.simulation_llm(None, None, base_url="https://provider.test/v1"):
                    self.fail("A custom provider must receive its own API key")
            default_client.assert_not_called()

    async def test_http_supports_public_and_configured_local_providers(self) -> None:
        requests = []

        def mock_provider(request: Request) -> Response:
            requests.append(request)
            return Response(200)

        with patch.object(
            provider,
            "DefaultAsyncHttpxClient",
            side_effect=lambda **options: AsyncClient(transport=MockTransport(mock_provider), **options),
        ):
            for url, address, port, configured_url in (
                ("http://provider.test/v1", "8.8.8.8", 80, None),
                ("http://localhost:11434/v1/", "127.0.0.1", 11434, "http://localhost:11434/v1"),
            ):
                with self.subTest(url=url), patch.object(
                    asyncio.get_running_loop(), "getaddrinfo", return_value=[dns_record(address)],
                ) as resolve:
                    async with await provider.custom_provider_http_client(
                        url, configured_base_url=configured_url
                    ) as client:
                        self.assertEqual((await client.get(url)).status_code, 200)
                    self.assertEqual(resolve.call_args.args[1], port)
                    self.assertEqual(requests[-1].url.host, address)
                    self.assertNotIn("sni_hostname", requests[-1].extensions)

    async def test_custom_provider_does_not_follow_redirects(self) -> None:
        requests = []

        def mock_redirect(request: Request) -> Response:
            requests.append(request)
            return Response(307, headers={"location": "http://127.0.0.1/chat/completions"})

        with (
            patch.object(asyncio.get_running_loop(), "getaddrinfo", return_value=[dns_record("8.8.8.8")]),
            patch.object(
                provider,
                "DefaultAsyncHttpxClient",
                side_effect=lambda **options: AsyncClient(transport=MockTransport(mock_redirect), **options),
            ),
        ):
            async with await provider.custom_provider_http_client("https://provider.test/v1") as client:
                response = await client.get("https://provider.test/v1")

        self.assertEqual(response.status_code, 307)
        self.assertEqual(len(requests), 1)
