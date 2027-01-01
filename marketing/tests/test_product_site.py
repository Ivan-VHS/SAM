import json
import tempfile
import unittest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from validate_product_site import validate_html, validate_site


GOOD_SCHEMA = json.dumps({
    "@context": "https://schema.org",
    "@type": "WebPage",
    "name": "Sample product",
    "description": "A useful sample product page description."
})


def page(*, description=True, h1_count=1, schema=GOOD_SCHEMA, fragment="#overview", image_alt="A sample product screen"):
    description_tag = '<meta name="description" content="A sample description long enough for search snippets.">' if description else ""
    headings = "".join("<h1>Sample product</h1>" for _ in range(h1_count))
    image = f'<img src="screen.png" alt="{image_alt}">' if image_alt is not None else '<img src="screen.png">'
    return f'''<!doctype html><html lang="en"><head><title>Sample product | Ivan-VHS</title>{description_tag}
    <script type="application/ld+json">{schema}</script><link rel="stylesheet" href="site.css"></head>
    <body>{headings}<main id="overview"><a href="{fragment}">Overview</a>{image}</main></body></html>'''


class ProductSiteValidationTests(unittest.TestCase):
    def test_accepts_valid_page_and_local_assets(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "site.css").write_text("body { color: #111; }", encoding="utf-8")
            (root / "screen.png").write_bytes(b"fixture")
            errors = validate_html(page(), root / "index.html", root)
            self.assertEqual(errors, [])

    def test_rejects_missing_meta_description(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            errors = validate_html(page(description=False), root / "index.html", root)
            self.assertTrue(any("description" in error.lower() for error in errors))

    def test_rejects_multiple_h1_headings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            errors = validate_html(page(h1_count=2), root / "index.html", root)
            self.assertTrue(any("h1" in error.lower() for error in errors))

    def test_rejects_invalid_json_ld(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            errors = validate_html(page(schema="{not-json}"), root / "index.html", root)
            self.assertTrue(any("json-ld" in error.lower() for error in errors))

    def test_rejects_broken_fragment_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            errors = validate_html(page(fragment="#missing"), root / "index.html", root)
            self.assertTrue(any("fragment" in error.lower() for error in errors))

    def test_rejects_image_without_alt_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            errors = validate_html(page(image_alt=None), root / "index.html", root)
            self.assertTrue(any("alt" in error.lower() for error in errors))

    def test_site_validator_checks_every_html_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "index.html").write_text(page(), encoding="utf-8")
            (root / "guide.html").write_text(page(description=False), encoding="utf-8")
            errors = validate_site(root)
            self.assertTrue(any("guide.html" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
