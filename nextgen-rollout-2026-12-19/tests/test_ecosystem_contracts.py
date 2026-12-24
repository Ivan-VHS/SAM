import copy
import importlib.util
import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "ecosystem_validator", ROOT / "tools" / "verify_ecosystem_contracts.py"
)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

class ContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = MODULE.validate_manifest(MODULE.load(MODULE.MANIFEST))
        cls.registry = MODULE.validate_registry(MODULE.load(MODULE.REGISTRY), cls.manifest)
        cls.receipt = MODULE.load(MODULE.RECEIPT)
        cls.schema = MODULE.load(MODULE.SCHEMA)

    def test_manifest_and_local_registry_agree(self):
        self.assertEqual(
            sorted(item["id"] for item in self.manifest["contracts"]["provided"]),
            sorted(next(p for p in self.registry["projects"] if p["id"] == self.manifest["project"]["id"])["provides"]),
        )

    def test_global_graph_has_ten_repositories(self):
        self.assertEqual(len(self.registry["projects"]), 10)

    def test_every_consumer_has_a_peer_provider(self):
        MODULE.validate_registry(self.registry, self.manifest)

    def test_schema_header_and_required_fields(self):
        self.assertEqual(MODULE.validate_schema(self.schema), self.schema)

    def test_valid_receipt_and_integrity(self):
        self.assertEqual(
            MODULE.validate_receipt(self.receipt, self.manifest, self.registry),
            self.receipt,
        )

    def test_foreign_producer_is_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["producer"] = {"id": "foreign", "version": "0"}
        with self.assertRaises(MODULE.ContractError):
            MODULE.validate_receipt(bad, self.manifest, self.registry)

    def test_undeclared_contract_is_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["contractId"] = "org.ivanvhs.unknown/1.0"
        with self.assertRaises(MODULE.ContractError):
            MODULE.validate_receipt(bad, self.manifest, self.registry)

    def test_timezone_naive_timestamp_is_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["createdAt"] = "2026-12-19T00:00:00"
        with self.assertRaises(MODULE.ContractError):
            MODULE.validate_receipt(bad, self.manifest, self.registry)

    def test_payload_tampering_is_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["payload"]["tampered"] = True
        with self.assertRaises(MODULE.ContractError):
            MODULE.validate_receipt(bad, self.manifest, self.registry)

    def test_invalid_consumer_is_rejected(self):
        bad = copy.deepcopy(self.receipt)
        bad["consumer"] = {"id": "not-a-consumer"}
        with self.assertRaises(MODULE.ContractError):
            MODULE.validate_receipt(bad, self.manifest, self.registry)

    def test_missing_peer_provider_is_rejected(self):
        bad = copy.deepcopy(self.registry)
        bad["projects"] = [p for p in bad["projects"] if p["id"] != "pytyliki"]
        with self.assertRaises(MODULE.ContractError):
            MODULE.validate_registry(bad, self.manifest)

    def test_duplicate_json_keys_are_rejected(self):
        with self.assertRaises(MODULE.ContractError):
            MODULE.parse_document(b'{"state":"old","state":"new"}', "duplicate.json")

    def test_non_finite_json_numbers_are_rejected(self):
        for document in (
            b'{"value":NaN}',
            b'{"value":Infinity}',
            b'{"value":-Infinity}',
            b'{"value":1e9999}',
        ):
            with self.subTest(document=document):
                with self.assertRaises(MODULE.ContractError):
                    MODULE.parse_document(document, "non-finite.json")

    def test_document_size_is_bounded(self):
        with mock.patch.object(MODULE, "MAX_DOCUMENT_BYTES", 8):
            with self.assertRaises(MODULE.ContractError):
                MODULE.parse_document(b'{"value":1}', "oversized.json")

    def test_top_level_json_value_must_be_an_object(self):
        with self.assertRaises(MODULE.ContractError):
            MODULE.parse_document(b"[]", "array.json")

    def test_payload_canonicalization_is_order_independent(self):
        first = MODULE.canonical_payload_bytes({"b": 2, "a": 1})
        second = MODULE.canonical_payload_bytes({"a": 1, "b": 2})
        self.assertEqual(first, second)

    def test_non_finite_payload_is_rejected(self):
        with self.assertRaises(MODULE.ContractError):
            MODULE.canonical_payload_bytes({"value": float("nan")})

    def test_json_cli_emits_a_machine_readable_report(self):
        output = StringIO()
        with redirect_stdout(output):
            self.assertEqual(MODULE.main(["--json"]), 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["status"], "ok")
        self.assertEqual(report["project"]["repository"], self.manifest["project"]["repository"])
        self.assertIn("bounded-json-input", report["checks"])

if __name__ == "__main__":
    unittest.main()
