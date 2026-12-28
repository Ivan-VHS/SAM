from __future__ import annotations

import unittest
from unittest.mock import patch

import sam_app


class SamApplicationEntrypointTests(unittest.TestCase):
    def test_default_command_is_control_center(self) -> None:
        parser = sam_app.build_parser()
        args, forwarded = parser.parse_known_args([])
        self.assertEqual(args.command, "ui")
        self.assertEqual(forwarded, [])

    def test_cli_command_routes_to_canonical_samctl(self) -> None:
        with patch("sam_app._run_control_command", return_value=4) as run:
            self.assertEqual(sam_app.main(["fleet-dry-run", "--format", "json"]), 4)
        run.assert_called_once_with("fleet-dry-run", ["--format", "json"])

    def test_ui_options_are_rejected_for_control_commands(self) -> None:
        with patch("sam_app._run_control_command") as run:
            with self.assertRaises(SystemExit):
                sam_app.main(["verify", "--no-browser"])
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
