from __future__ import annotations

import argparse
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from build_suite import build  # noqa: E402


class SamSuiteBundleTests(unittest.TestCase):
    def make_source_tree(self, root: Path) -> tuple[Path, Path]:
        sam = root / "SAM"
        (sam / "tools").mkdir(parents=True)
        (sam / "README.md").write_text("# SAM\n", encoding="utf-8")
        (sam / "tools" / "samctl.py").write_text("print('SAM')\n", encoding="utf-8")
        (sam / "LICENSE").write_text("Apache-2.0\n", encoding="utf-8")

        reaper = root / "Reaper"
        memento = reaper / "applications" / "memento"
        (memento / "assets").mkdir(parents=True)
        (reaper / "design-system").mkdir(parents=True)
        (reaper / "reaper").mkdir(parents=True)
        (reaper / "ecosystem" / "memento").mkdir(parents=True)
        (reaper / "ecosystem" / "ynifed").mkdir(parents=True)

        for name in (
            "index.html", "styles.css", "styles-part-2.css", "styles-part-3.css",
            "styles-part-4.css", "app.js", "policy.js", "policy.rpr",
            "policy-vectors.v1.json", "manifest.webmanifest",
            "application.contract.json",
        ):
            (memento / name).write_text("fixture\n", encoding="utf-8")
        (memento / "index.html").write_text(
            '<link rel="stylesheet" href="../../design-system/ivhs-concept-2027.css">',
            encoding="utf-8",
        )
        (memento / "sw.js").write_text(
            'const APP_SHELL = ["./", "./index.html"];', encoding="utf-8"
        )
        (memento / "version.json").write_text(
            '{"product":"MEMENTO","release":"1.0.0-FINAL"}', encoding="utf-8"
        )
        (memento / "assets" / "memento-mark.svg").write_text("<svg/>", encoding="utf-8")
        (reaper / "design-system" / "ivhs-concept-2027.css").write_text(
            "body { color: white; }\n", encoding="utf-8"
        )
        (reaper / "reaper" / "__init__.py").write_text("__version__ = 'test'\n", encoding="utf-8")
        (reaper / "pyproject.toml").write_text("[project]\nname='test'\n", encoding="utf-8")
        (reaper / "LICENSE").write_text("Apache-2.0\n", encoding="utf-8")
        (reaper / "ecosystem" / "memento.rpr").write_text("# Memento\n", encoding="utf-8")
        (reaper / "ecosystem" / "memento" / "rift.rpr").write_text("# Rift\n", encoding="utf-8")
        (reaper / "ecosystem" / "ynifed.rpr").write_text("# Ynifed\n", encoding="utf-8")
        (reaper / "ecosystem" / "ynifed" / "repository.rpr").write_text("# Graph\n", encoding="utf-8")
        return sam, reaper

    def test_builds_a_self_contained_bundle_with_honest_ynifed_status(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sam, reaper = self.make_source_tree(root)
            archive = build(argparse.Namespace(
                sam_dir=sam,
                reaper_dir=reaper,
                ynifed_dir=None,
                output=root / "output",
                version="0.1.0-test",
            ))

            with zipfile.ZipFile(archive) as zipped:
                names = set(zipped.namelist())
                prefix = "SAM-Suite-0.1.0-test/"
                self.assertIn(prefix + "SAM/tools/samctl.py", names)
                self.assertIn(prefix + "MEMENTO/index.html", names)
                self.assertIn(prefix + "ReaperRuntime/reaper/__init__.py", names)
                self.assertIn(prefix + "Contracts/Ynifed/repository.rpr", names)
                self.assertIn(prefix + "Ynifed/STATUS.md", names)

                html = zipped.read(prefix + "MEMENTO/index.html").decode("utf-8")
                worker = zipped.read(prefix + "MEMENTO/sw.js").decode("utf-8")
                status = zipped.read(prefix + "Ynifed/STATUS.md").decode("utf-8")
                self.assertIn("./design-system/ivhs-concept-2027.css", html)
                self.assertIn("./design-system/ivhs-concept-2027.css", worker)
                self.assertIn("not available", status)

    def test_can_include_a_separate_ynifed_checkout(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            sam, reaper = self.make_source_tree(root)
            ynifed = root / "Ynifed"
            ynifed.mkdir()
            (ynifed / "README.md").write_text("# Ynifed\n", encoding="utf-8")
            archive = build(argparse.Namespace(
                sam_dir=sam,
                reaper_dir=reaper,
                ynifed_dir=ynifed,
                output=root / "output",
                version="0.1.0-test",
            ))

            with zipfile.ZipFile(archive) as zipped:
                names = set(zipped.namelist())
                prefix = "SAM-Suite-0.1.0-test/"
                self.assertIn(prefix + "Ynifed/README.md", names)
                manifest = zipped.read(prefix + "bundle-info.json").decode("utf-8")
                self.assertIn('"full-source-included"', manifest)


if __name__ == "__main__":
    unittest.main()
