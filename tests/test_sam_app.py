from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sam_app


class SamNativeEntrypointTests(unittest.TestCase):
    def test_default_command_is_native_ui(self) -> None:
        args, forwarded = sam_app.build_parser().parse_known_args([])
        self.assertEqual(args.command, "ui")
        self.assertEqual(forwarded, [])
        self.assertTrue(callable(sam_app.SamDesktopApp))

    def test_http_and_browser_runtime_were_removed(self) -> None:
        for name in ("SamRequestHandler", "LocalOnlyHTTPServer", "IPv6LocalOnlyHTTPServer", "validate_loopback_host"):
            self.assertFalse(hasattr(sam_app, name))

    def test_cli_command_routes_to_canonical_samctl(self) -> None:
        with patch("sam_app._run_control_command", return_value=4) as run:
            self.assertEqual(sam_app.main(["fleet-dry-run", "--format", "json"]), 4)
        run.assert_called_once_with("fleet-dry-run", ["--format", "json"])

    def test_fleet_alias_maps_to_canonical_subcommands(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "tools").mkdir()
            (root / "tools" / "samctl.py").write_text("# fixture\n", encoding="utf-8")
            with patch.object(sam_app, "ROOT", root):
                argv = sam_app._command_argv("fleet-dry-run", ["--format", "json"])
        self.assertIsNotNone(argv)
        self.assertEqual(argv[1], str(root / "tools" / "samctl.py"))
        self.assertEqual(argv[2:], ["fleet", "dry-run", "--format", "json"])

    def test_missing_cli_has_no_server_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(sam_app, "ROOT", Path(temporary)):
                self.assertIsNone(sam_app._command_argv("verify", []))

    def test_browser_options_are_rejected_for_cli_commands(self) -> None:
        with patch("sam_app._run_control_command") as run:
            with self.assertRaises(SystemExit):
                sam_app.main(["verify", "--no-browser"])
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
