from __future__ import annotations

import unittest
from unittest.mock import patch

import sam


class UnifiedEntrypointTests(unittest.TestCase):
    def test_default_launch_opens_control_center(self) -> None:
        with patch("sam.ui_main", return_value=0) as ui_main:
            self.assertEqual(sam.main([]), 0)
        ui_main.assert_called_once_with([])

    def test_dashboard_alias_opens_control_center(self) -> None:
        with patch("sam.ui_main", return_value=0) as ui_main:
            self.assertEqual(sam.main(["dashboard", "--no-browser"]), 0)
        ui_main.assert_called_once_with(["--no-browser"])

    def test_cli_alias_uses_existing_control_plane(self) -> None:
        with patch("sam.cli_main", return_value=3) as cli_main:
            self.assertEqual(sam.main(["cli", "verify", "--repo", "."]), 3)
        cli_main.assert_called_once_with(["verify", "--repo", "."])

    def test_direct_cli_commands_remain_supported(self) -> None:
        with patch("sam.cli_main", return_value=0) as cli_main:
            self.assertEqual(sam.main(["fleet", "dry-run"]), 0)
        cli_main.assert_called_once_with(["fleet", "dry-run"])


if __name__ == "__main__":
    unittest.main()
