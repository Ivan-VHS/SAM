from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from sam.sil import SilError, compile_file, parse, validate_declarations

ROOT = Path(__file__).resolve().parents[1]


class SilLanguageTests(unittest.TestCase):
    def test_repository_integration_manifest_compiles_deterministically(self) -> None:
        first = compile_file(Path("integrations/sam.sil"), ROOT)
        second = compile_file(Path("integrations/sam.sil"), ROOT)
        self.assertEqual(first, second)
        self.assertEqual(first["language"]["name"], "SAM Integration Language")
        self.assertEqual([item["id"] for item in first["integrations"]], ["github", "reaper", "sam-local"])

    def test_write_integration_requires_idempotency_and_confirmation(self) -> None:
        declaration = {
            "id": "unsafe-write", "adapter": "sam-local", "direction": "write",
            "contract": "contracts/merge_gate.v1.json", "capabilities": ["checks:retire"],
            "idempotency": "not_applicable", "timeout_ms": 1000,
            "requires_confirmation": False,
        }
        with self.assertRaises(SilError):
            validate_declarations([declaration], ROOT)

    def test_rejects_shell_and_secret_fields(self) -> None:
        for field in ("shell", "command", "token", "environment", "exec"):
            with self.subTest(field=field):
                source = f'''sil 1\nintegration alpha {{\n {field} = "echo no"\n}}\n'''
                with self.assertRaises(SilError):
                    parse(source)

    def test_rejects_duplicate_ids_and_nested_blocks(self) -> None:
        duplicate = "sil 1\nintegration alpha {\n}\nintegration alpha {\n}\n"
        with self.assertRaises(SilError):
            parse(duplicate)
        nested = "sil 1\nintegration alpha {\n nested {\n }\n}\n"
        with self.assertRaises(SilError):
            parse(nested)

    def test_contract_traversal_and_symlink_are_rejected(self) -> None:
        declaration = {
            "id": "safe-entry", "adapter": "sam-local", "direction": "read",
            "contract": "../outside.json", "capabilities": ["policy:check"],
            "idempotency": "not_applicable", "timeout_ms": 1000,
            "requires_confirmation": False,
        }
        with self.assertRaises(SilError):
            validate_declarations([declaration], ROOT)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            outside = root / "outside.json"
            outside.write_text("{}", encoding="utf-8")
            (root / "alias.json").symlink_to(outside)
            declaration["contract"] = "alias.json"
            with self.assertRaises(SilError):
                validate_declarations([declaration], root)

    def test_rejects_wrong_typed_adapter_instead_of_raising_type_error(self) -> None:
        declaration = {
            "id": "bad-entry", "adapter": [], "direction": "read",
            "contract": "contracts/merge_gate.v1.json", "capabilities": ["policy:check"],
            "idempotency": "not_applicable", "timeout_ms": 1000,
            "requires_confirmation": False,
        }
        with self.assertRaises(SilError):
            validate_declarations([declaration], ROOT)


if __name__ == "__main__":
    unittest.main()
