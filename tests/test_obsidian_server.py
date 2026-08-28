import asyncio
import importlib
import sys
import types
import unittest
from unittest.mock import patch


class FakeMCP:
    def __init__(self, _name):
        pass

    def tool(self):
        return lambda function: function

    def run(self):
        pass


fastmcp = types.ModuleType("mcp.server.fastmcp")
fastmcp.FastMCP = FakeMCP
sys.modules.setdefault("mcp", types.ModuleType("mcp"))
sys.modules.setdefault("mcp.server", types.ModuleType("mcp.server"))
sys.modules.setdefault("mcp.server.fastmcp", fastmcp)

httpx = types.ModuleType("httpx")
httpx.AsyncClient = object
httpx.HTTPError = Exception
sys.modules["httpx"] = httpx

obsidian_server = importlib.import_module("obsidian_server")


class FakeResponse:
    text = "ok"

    def raise_for_status(self):
        pass


class FakeAsyncClient:
    verify = None

    def __init__(self, *, timeout, verify):
        self.timeout = timeout
        type(self).verify = verify

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        pass

    async def get(self, _url, *, headers, params):
        self.headers = headers
        self.params = params
        return FakeResponse()


class ConfigurationTests(unittest.TestCase):
    def test_parse_tls_verify_accepts_enabled_values(self):
        for value in ("true", "1", "yes", "on", " TRUE "):
            with self.subTest(value=value):
                self.assertTrue(obsidian_server.parse_tls_verify(value))

    def test_parse_tls_verify_rejects_other_values(self):
        for value in ("false", "0", "no", "off", ""):
            with self.subTest(value=value):
                self.assertFalse(obsidian_server.parse_tls_verify(value))

    def test_make_request_uses_configured_tls_verification(self):
        with (
            patch.object(obsidian_server, "TLS_VERIFY", True, create=True),
            patch.object(obsidian_server.httpx, "AsyncClient", FakeAsyncClient),
        ):
            body = asyncio.run(obsidian_server.make_request("GET", "/"))

        self.assertEqual("ok", body)
        self.assertTrue(FakeAsyncClient.verify)


if __name__ == "__main__":
    unittest.main()
