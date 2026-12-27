from __future__ import annotations
import tempfile, unittest
from pathlib import Path
from scripts.validate_engineering_release_200 import audit_standard

def standard_text() -> str:
    lines=["# SAM engineering release standard","## Часть A. 100 улучшений приложения"]
    lines.extend(f"- [ ] **A{i:03d}** Application requirement {i}." for i in range(1,101))
    lines.append("## Часть B. 100 действий по релизам")
    lines.extend(f"- [ ] **B{i:03d}** Release requirement {i}." for i in range(1,101))
    return "\n".join(lines)+"\n"

class EngineeringRelease200Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.standard=self.root/"docs/standards/ENGINEERING_AND_RELEASE_200.md"
        self.standard.parent.mkdir(parents=True)
        self.standard.write_text(standard_text(),encoding="utf-8")
    def tearDown(self): self.temp.cleanup()
    def audit(self): return audit_standard(self.root)
    def test_exact_200_item_register_passes_with_all_items_open(self):
        report=self.audit()
        self.assertTrue(report["ok"],report["errors"])
        self.assertEqual(report["items"],200)
        self.assertEqual(report["counts"]["open"],200)
        self.assertEqual(report["counts"]["completed"],0)
    def test_missing_item_is_rejected(self):
        text=self.standard.read_text(encoding="utf-8")
        self.standard.write_text(text.replace("- [ ] **A050** Application requirement 50.\n",""),encoding="utf-8")
        report=self.audit()
        self.assertFalse(report["ok"])
        self.assertIn("A050",report["missing_ids"][0])
    def test_duplicate_identifier_is_rejected(self):
        text=self.standard.read_text(encoding="utf-8")
        text=text.replace("- [ ] **B001** Release requirement 1.","- [ ] **A001** Duplicate release requirement.")
        self.standard.write_text(text,encoding="utf-8")
        report=self.audit()
        self.assertFalse(report["ok"])
        self.assertIn("A001",report["duplicate_ids"])
    def test_completed_item_requires_real_repository_evidence(self):
        text=self.standard.read_text(encoding="utf-8")
        text=text.replace("- [ ] **A001** Application requirement 1.","- [x] **A001** Application requirement 1. Evidence: tests/evidence.py")
        self.standard.write_text(text,encoding="utf-8")
        report=self.audit()
        self.assertFalse(report["ok"])
        self.assertTrue(any("does not exist" in error for error in report["errors"]))
    def test_completed_item_passes_with_existing_evidence_file(self):
        evidence=self.root/"tests/evidence.py"
        evidence.parent.mkdir()
        evidence.write_text("# actual evidence location",encoding="utf-8")
        text=self.standard.read_text(encoding="utf-8")
        text=text.replace("- [ ] **A001** Application requirement 1.","- [x] **A001** Application requirement 1. Evidence: tests/evidence.py")
        self.standard.write_text(text,encoding="utf-8")
        report=self.audit()
        self.assertTrue(report["ok"],report["errors"])
        self.assertEqual(report["counts"]["completed"],1)
    def test_partial_and_not_applicable_items_require_rationale(self):
        text=self.standard.read_text(encoding="utf-8")
        text=text.replace("- [ ] **A001** Application requirement 1.","- [~] **A001** Application requirement 1. — Partial: bounded subset only")
        text=text.replace("- [ ] **B001** Release requirement 1.","- [-] **B001** Release requirement 1. — N/A: this product has no Windows target")
        self.standard.write_text(text,encoding="utf-8")
        report=self.audit()
        self.assertTrue(report["ok"],report["errors"])
        self.assertEqual(report["counts"]["partial"],1)
        self.assertEqual(report["counts"]["not_applicable"],1)
    def test_unsafe_evidence_path_is_rejected(self):
        text=self.standard.read_text(encoding="utf-8")
        text=text.replace("- [ ] **A001** Application requirement 1.","- [x] **A001** Application requirement 1. Evidence: ../../secret.txt")
        self.standard.write_text(text,encoding="utf-8")
        report=self.audit()
        self.assertFalse(report["ok"])
        self.assertTrue(any("unsafe" in error for error in report["errors"]))
    def test_wrong_part_placement_is_rejected(self):
        text=self.standard.read_text(encoding="utf-8")
        text=text.replace("**A001**","**B001**")
        self.standard.write_text(text,encoding="utf-8")
        report=self.audit()
        self.assertFalse(report["ok"])
        self.assertTrue(any("appears under part A" in error for error in report["errors"]))

if __name__=="__main__": unittest.main()
