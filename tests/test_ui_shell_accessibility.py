from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
STYLES = ROOT / "ui" / "styles.css"


class ControlRoomAccessibilityTests(unittest.TestCase):
    def test_primary_actions_and_navigation_have_accessible_targets(self) -> None:
        css = STYLES.read_text(encoding="utf-8")
        self.assertIn(".nav { min-height: 44px; height: auto; }", css)
        self.assertIn(".button { min-height: 44px;", css)
        self.assertIn(".icon-btn, .profile { width: 44px; height: 44px;", css)

    def test_keyboard_focus_and_reduced_motion_are_explicit(self) -> None:
        css = STYLES.read_text(encoding="utf-8")
        self.assertIn("button:focus-visible", css)
        self.assertIn("outline: 3px solid var(--accent)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)


if __name__ == "__main__":
    unittest.main()
