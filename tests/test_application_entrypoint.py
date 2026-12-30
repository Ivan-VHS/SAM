from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sam_app


class SamApplicationEntrypointTests(unittest.TestCase):
    def test_default_command_is_native_control_center(self) -> None:
        parser = sam_app.build_parser()
        args, forwarded = parser.parse_known_args([])
        self.assertEqual(args.command, "ui")
        self.assertEqual(forwarded, [])
        self.assertTrue(callable(sam_app.SamDesktopApp))

    def test_native_entrypoint_has_no_http_or_browser_runtime(self) -> None:
        self.assertFalse(hasattr(sam_app, "SamRequestHandler"))
        self.assertFalse(hasattr(sam_app, "LocalOnlyHTTPServer"))
        self.assertFalse(hasattr(sam_app, "IPv6LocalOnlyHTTPServer"))

    def test_cli_command_routes_to_canonical_samctl(self) -> None:
        with patch("sam_app._run_control_command", return_value=4) as run:
            self.assertEqual(sam_app.main(["fleet-dry-run", "--format", "json"]), 4)
        run.assert_called_once_with("fleet-dry-run", ["--format", "json"])

    def test_command_argv_uses_repository_samctl(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            tools = root / "tools"
            tools.mkdir()
            (tools / "samctl.py").write_text("# test entry point\n", encoding="utf-8")
            with patch.object(sam_app, "ROOT", root):
                argv = sam_app._command_argv("fleet-dry-run", ["--format", "json"])
        self.assertIsNotNone(argv)
        self.assertEqual(argv[1], str(root / "tools" / "samctl.py"))
        self.assertEqual(argv[2:], ["fleet", "dry-run", "--format", "json"])

    def test_missing_samctl_is_reported_without_fallback_server(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            with patch.object(sam_app, "ROOT", Path(temporary)):
                self.assertIsNone(sam_app._command_argv("verify", []))

    def test_ui_options_are_rejected_for_control_commands(self) -> None:
        with patch("sam_app._run_control_command") as run:
            with self.assertRaises(SystemExit):
                sam_app.main(["verify", "--no-browser"])
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
