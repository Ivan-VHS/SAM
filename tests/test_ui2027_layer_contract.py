from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "control-center" / "index.html").read_text(encoding="utf-8")
LEGACY = (ROOT / "design-system" / "ivhs-concept-2027.css").read_text(encoding="utf-8")
LAYER = (ROOT / "design-system" / "utka-ui-2027-layer.css").read_text(encoding="utf-8")


def test_control_center_uses_one_scoped_2027_layer_last():
    assert re.search(r"<body\b[^>]*data-ui-2027=\"shell\"", HTML, re.IGNORECASE)
    links = re.findall(r"""<link[^>]+rel=["']stylesheet["'][^>]*>""", HTML, re.IGNORECASE)
    assert links, "Control Center must declare its stylesheets"
    assert "utka-ui-2027-layer.css" in links[:-1], "The scoped 2027 layer must remain enabled"
    assert "product-palette.v2.css" in links[-1], "Product palette must load last"


def test_legacy_design_system_has_no_appended_duplicate_override():
    assert "UTKA UI 2027 — strict visual pass" not in LEGACY
    assert "UTKA UI 2027 — visual override" not in LEGACY
    assert "UTKA UI 2027 — minimum interactive target contract" not in LEGACY


def test_new_rules_are_scoped_to_control_center_shell():
    assert 'body[data-ui-2027="shell"]' in LAYER
    assert 'body[data-ui-2027="shell"] .cards>.card' in LAYER
    assert not re.search(r"(?m)^\.card(?:[ >:{,])", LAYER)
    assert not re.search(r"(?m)^button\s*\{", LAYER)
    assert not re.search(r"(?m)^input\s*\{", LAYER)


def test_embedded_workbench_keeps_16_by_9_without_constraining_the_document():
    assert "aspect-ratio:16/9" in LAYER
    assert "Final 16:9 frame override" not in HTML
    assert not re.search(r"(?m)^body\s*\{[^}]*aspect-ratio", HTML)


def test_scoped_layer_css_is_well_formed_and_targets_are_accessible():
    assert LAYER.count("{") == LAYER.count("}")
    assert "min-height:44px" in LAYER
    assert "font:13px/1.4 inherit" not in LAYER
