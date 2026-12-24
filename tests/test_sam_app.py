from __future__ import annotations

import unittest

from sam_app import validate_loopback_host


class SamLauncherTests(unittest.TestCase):
    def test_accepts_loopback_addresses(self) -> None:
        for host in ("127.0.0.1", "::1", "localhost"):
            with self.subTest(host=host):
                self.assertEqual(host, validate_loopback_host(host))

    def test_rejects_public_interfaces_and_invalid_hosts(self) -> None:
        for host in ("0.0.0.0", "192.0.2.1", "example.com", "not an address"):
            with self.subTest(host=host):
                with self.assertRaises(ValueError):
                    validate_loopback_host(host)


if __name__ == "__main__":
    unittest.main()
