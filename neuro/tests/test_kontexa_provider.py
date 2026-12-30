from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import unittest

from kontexa.provider import OpenAICompatibleProvider, ProviderError


class ProviderContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class StubHandler(BaseHTTPRequestHandler):
            redirect_target_calls = 0
            authorization_headers = []

            def do_POST(self):
                if self.path == "/redirect/v1/chat/completions":
                    self.send_response(307)
                    self.send_header("Location", "/v1/chat/completions")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if self.path == "/v1/chat/completions":
                    type(self).redirect_target_calls += 1
                    type(self).authorization_headers.append(self.headers.get("Authorization", ""))
                length = int(self.headers.get("Content-Length", "0"))
                json.loads(self.rfile.read(length).decode("utf-8"))
                payload = {"choices": [{"message": {"content": "Локальный перевод готов."}}]}
                body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args):
                return

        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), StubHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def test_local_compatible_contract(self):
        provider = OpenAICompatibleProvider(base_url=self.base_url, model="local-model")
        text = provider.translate([{"role": "user", "content": "hello"}])
        self.assertEqual(text, "Локальный перевод готов.")
        self.assertTrue(provider.endpoint.endswith("/v1/chat/completions"))
        self.assertEqual(self.server.RequestHandlerClass.authorization_headers[-1], "")

    def test_remote_http_and_https_are_rejected(self):
        for endpoint in ("http://example.com/v1", "https://api.example.com/v1"):
            with self.subTest(endpoint=endpoint), self.assertRaises(ProviderError):
                OpenAICompatibleProvider(base_url=endpoint, model="m")

    def test_dns_names_and_loopback_lookalikes_are_rejected(self):
        for endpoint in (
            "http://localhost:8765/v1",
            "http://127.0.0.1.evil/v1",
            "http://127.0.0.2:8765/v1",
        ):
            with self.subTest(endpoint=endpoint), self.assertRaises(ProviderError):
                OpenAICompatibleProvider(base_url=endpoint, model="m")

    def test_credentials_are_rejected(self):
        with self.assertRaisesRegex(ProviderError, "API keys are disabled"):
            OpenAICompatibleProvider(
                base_url=self.base_url,
                model="local-model",
                api_key="must-not-leave-process",
            )

    def test_redirects_and_proxy_environment_are_not_followed(self):
        before = self.server.RequestHandlerClass.redirect_target_calls
        provider = OpenAICompatibleProvider(
            base_url=self.base_url.replace("/v1", "/redirect/v1"),
            model="local-model",
        )
        with self.assertRaisesRegex(ProviderError, "redirect"):
            provider.translate([{"role": "user", "content": "private document"}])
        self.assertEqual(self.server.RequestHandlerClass.redirect_target_calls, before)


if __name__ == "__main__":
    unittest.main()
