from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROFILE_PATH = ROOT / "design-system" / "display-profile-16x9-8k.v1.json"
LAYOUT_PATH = ROOT / "design-system" / "ui-resolution-layout-v2.json"
CSS_PATH = ROOT / "design-system" / "ui-resolution-layout-v2.css"


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_display_profile_is_canonical_8k_16x9():
    profile = _json(PROFILE_PATH)
    canvas = profile["canonical_canvas"]
    assert (canvas["width_px"], canvas["height_px"]) == (7680, 4320)
    assert canvas["aspect_ratio"] == "16:9"
    assert profile["desktop_window"]["reference_size_logical_px"] == {
        "width": 1600, "height": 900
    }
    assert profile["desktop_window"]["uhd_max_size_logical_px"] == {
        "width": 2560, "height": 1440
    }
    assert profile["scaling"]["canonical_capture_resolution"] == "7680x4320"


def test_layout_contract_uses_8k_and_keeps_lower_size_regressions():
    layout = _json(LAYOUT_PATH)
    canonical = layout["canvas"]["canonical_visual_regression"]
    assert (canonical["width_px"], canonical["height_px"]) == (7680, 4320)
    assert canonical["aspect_ratio"] == "16:9"
    supporting = {
        (item["width_px"], item["height_px"])
        for item in layout["canvas"]["supporting_visual_regressions"]
    }
    assert {(3840, 2160), (1920, 1080), (1366, 768), (768, 1024), (390, 844)} <= supporting
    assert any("7680x4320" in gate for gate in layout["quality_gates"])


def test_geometry_styles_are_opt_in_and_preserve_content_scroll():
    css = CSS_PATH.read_text(encoding="utf-8")
    assert ".ui-16x9-workspace" in css
    assert ".ui-workspace-scroll" in css
    assert ".ui-modal-surface" in css
    assert "aspect-ratio: 16 / 9" in css
    assert "overflow: auto" in css
    assert "--ui-control-height: 44px" in css
    assert "color-scheme:" not in css
    assert "--accent:" not in css


def test_shared_layout_stylesheet_is_loaded_by_a_real_ui_entrypoint():
    control_center = ROOT / "control-center" / "index.html"
    game_surface = ROOT / "Potreby_Combo_Arena.html"
    entrypoint = control_center if control_center.is_file() else game_surface
    assert entrypoint.is_file(), "A reviewed web UI entrypoint must exist"
    html = entrypoint.read_text(encoding="utf-8")
    assert "ui-resolution-layout-v2.css" in html
    if "utka-ui-2027-layer.css" in html:
        assert html.index("ui-resolution-layout-v2.css") < html.index("utka-ui-2027-layer.css")


def test_known_native_and_web_workspaces_keep_their_product_geometry():
    dak_shell = ROOT / "desktop-native" / "src" / "blackline_shell.cpp"
    if dak_shell.is_file():
        source = dak_shell.read_text(encoding="utf-8")
        assert "QSize initialSize(1600, 900)" in source
        assert "Qt::KeepAspectRatio" in source
        assert "Duck OS // BLACKLINE" in source

    sam_shell = ROOT / "ui" / "index.html"
    if sam_shell.is_file():
        source = sam_shell.read_text(encoding="utf-8")
        assert "ui-resolution-layout-v2.css" in source
        assert "width:min(2560px" in source
        assert "height:min(1440px" in source
        assert "aspect-ratio:16 / 9" in source

    reaper_control = ROOT / "control-center" / "index.html"
    if reaper_control.is_file():
        source = reaper_control.read_text(encoding="utf-8")
        assert ".embedded-app-frame" in source
        assert "aspect-ratio:16/9" in source

    potreby_game = ROOT / "Potreby_Combo_Arena.html"
    if potreby_game.is_file():
        source = potreby_game.read_text(encoding="utf-8")
        assert "width: min(2560px" in source
        assert "height: min(1440px" in source
        assert "overflow: auto" in source

    pytyliki = ROOT / "desktop" / "pytyliki_desktop.py"
    if pytyliki.is_file():
        source = pytyliki.read_text(encoding="utf-8")
        assert "self.aspect(16, 9, 16, 9)" in source
        assert "DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2" in source

    kaskad = ROOT / "desktop" / "kaskad_desktop.py"
    if kaskad.is_file():
        source = kaskad.read_text(encoding="utf-8")
        assert "self.aspect(16, 9, 16, 9)" in source

    ventu = ROOT / "src" / "mainwindow.cpp"
    if ventu.is_file():
        source = ventu.read_text(encoding="utf-8")
        assert "fitLandscapeWindow" in source
        assert "Qt::KeepAspectRatio" in source

def test_browser_visual_regression_has_physical_8k_capture():
    script_path = ROOT / ".github" / "scripts" / "browser-visual-regression.mjs"
    if not script_path.is_file():
        return
    source = script_path.read_text(encoding="utf-8")
    assert '"8k-uhd"' in source
    assert "deviceScaleFactor: 3" in source
    assert "width: 2560" in source
    assert "height: 1440" in source
    assert "7680x4320 physical screenshot" in source
    assert "imageHeader.readUInt32BE(16)" in source
    assert "imageHeader.readUInt32BE(20)" in source
    assert "Saved 8K screenshot is not exactly 7680x4320 pixels." in source
    assert "window.devicePixelRatio" in source
    assert "fullPage: viewport.fullPage !== false" in source

# unittest adapter so native CI runners can execute these checks without pytest.
import unittest as _unittest


class UiLayoutContractTestCase(_unittest.TestCase):
    def test_01_display_profile(self):
        test_display_profile_is_canonical_8k_16x9()

    def test_02_responsive_viewports(self):
        test_layout_contract_uses_8k_and_keeps_lower_size_regressions()

    def test_03_geometry_helpers(self):
        test_geometry_styles_are_opt_in_and_preserve_content_scroll()

    def test_04_shared_stylesheet_order(self):
        test_shared_layout_stylesheet_is_loaded_by_a_real_ui_entrypoint()

    def test_05_product_workspaces(self):
        test_known_native_and_web_workspaces_keep_their_product_geometry()

    def test_06_physical_8k_capture(self):
        test_browser_visual_regression_has_physical_8k_capture()
