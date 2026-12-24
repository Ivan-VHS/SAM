#!/usr/bin/env python3
"""Validate local exchange contracts and the complete Ivan-VHS peer graph."""
import argparse
import copy
import hashlib
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "ecosystem" / "manifest.v1.json"
RECEIPT = ROOT / "ecosystem" / "receipt.example.v1.json"
SCHEMA = ROOT / "ecosystem" / "vhs-exchange-envelope.v1.schema.json"
REGISTRY = ROOT / "ecosystem" / "registry.v1.json"
CONTRACT_RE = re.compile(r"^org\.ivanvhs\.[a-z0-9.-]+/[0-9]+\.[0-9]+$")
ARTIFACT_RE = re.compile(r"^[a-z][a-z0-9.-]*\.v1$")
ARTIFACT_ID_RE = re.compile(r"^urn:ivanvhs:[a-z0-9-]+:[a-z0-9._-]+$")
MAX_DOCUMENT_BYTES = 4 * 1024 * 1024

class ContractError(ValueError):
    """Raised when a contract or artifact violates the exchange policy."""

def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ContractError(f"duplicate JSON key: {key}")
        result[key] = value
    return result

def _finite_float(token):
    value = float(token)
    if not math.isfinite(value):
        raise ContractError(f"non-finite JSON number: {token}")
    return value

def _reject_constant(token):
    raise ContractError(f"non-standard JSON number: {token}")

def parse_document(raw, source_name="<memory>"):
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise ContractError(
            f"{source_name}: document exceeds the {MAX_DOCUMENT_BYTES}-byte limit"
        )
    try:
        decoded = raw.decode("utf-8")
        document = json.loads(
            decoded,
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_float=_finite_float,
        )
    except ContractError as exc:
        raise ContractError(f"{source_name}: {exc}") from exc
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError, ValueError) as exc:
        raise ContractError(f"{source_name}: invalid JSON: {exc}") from exc
    if not isinstance(document, dict):
        raise ContractError(f"{source_name}: top-level JSON value must be an object")
    return document

def load(path):
    try:
        with path.open("rb") as source:
            raw = source.read(MAX_DOCUMENT_BYTES + 1)
    except OSError as exc:
        raise ContractError(f"{path.name}: {exc}") from exc
    return parse_document(raw, path.name)

def canonical_payload_bytes(payload):
    try:
        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ContractError("payload is not finite canonical JSON") from exc
    return canonical.encode("utf-8")

def validate_manifest(manifest):
    allowed = {"schemaVersion", "project", "releaseTrain", "contracts",
               "capabilities", "guardrails", "qualityGates"}
    if set(manifest) != allowed or manifest.get("schemaVersion") != "1.0.0":
        raise ContractError("manifest fields or schema version are invalid")
    if not re.fullmatch(r"nextgen-[0-9]{4}\.[0-9]{2}", str(manifest.get("releaseTrain", ""))):
        raise ContractError("invalid releaseTrain")
    project = manifest.get("project")
    if not isinstance(project, dict) or not all(
        isinstance(project.get(key), str) and project[key].strip()
        for key in ("id", "name", "repository", "domain")
    ):
        raise ContractError("incomplete project identity")
    if (project["repository"] != f"Ivan-VHS/{project['name']}"
            or not re.fullmatch(r"[a-z][a-z0-9-]*", project["id"])):
        raise ContractError("noncanonical project identity")

    contracts = manifest.get("contracts")
    if not isinstance(contracts, dict) or set(contracts) != {"provided", "consumed"}:
        raise ContractError("contracts must declare provided and consumed")
    for side, entries in contracts.items():
        if not isinstance(entries, list):
            raise ContractError(f"{side} contracts must be a list")
        identifiers = []
        for entry in entries:
            expected = {"id", "version", "direction"}
            if side == "consumed":
                expected.add("mode")
            if not isinstance(entry, dict) or set(entry) != expected:
                raise ContractError(f"malformed {side} contract entry")
            identifier = entry["id"]
            version = entry["version"]
            direction = "provided" if side == "provided" else "consumed"
            if (not isinstance(identifier, str) or not CONTRACT_RE.fullmatch(identifier)
                    or not isinstance(version, str) or not version
                    or not identifier.endswith("/" + version)
                    or entry["direction"] != direction):
                raise ContractError(f"invalid {side} contract declaration")
            if side == "consumed" and entry["mode"] != "validated-snapshot":
                raise ContractError("peer contracts must use validated-snapshot mode")
            identifiers.append(identifier)
        if len(identifiers) != len(set(identifiers)):
            raise ContractError(f"duplicate {side} contract IDs")

    capabilities = manifest.get("capabilities")
    if not isinstance(capabilities, list) or not capabilities:
        raise ContractError("capabilities must be a non-empty list")
    capability_ids = []
    for capability in capabilities:
        if not isinstance(capability, dict) or set(capability) != {
            "id", "maturity", "runtimeAdapter"
        }:
            raise ContractError("malformed capability declaration")
        if (not isinstance(capability["id"], str)
                or not re.fullmatch(r"[a-z][a-z0-9.-]*", capability["id"])
                or capability["maturity"] != "contract-ready"
                or capability["runtimeAdapter"] != "not-included-in-this-overlay"):
            raise ContractError("capability maturity or adapter status is overstated")
        capability_ids.append(capability["id"])
    if len(capability_ids) != len(set(capability_ids)):
        raise ContractError("duplicate capability IDs")
    for field in ("guardrails", "qualityGates"):
        values = manifest.get(field)
        if not isinstance(values, list) or not values or any(
            not isinstance(value, str) or not value.strip() for value in values
        ):
            raise ContractError(f"{field} must contain non-empty strings")
    return manifest

def validate_schema(schema):
    required = {
        "schemaVersion", "artifactId", "contractId", "artifactType",
        "createdAt", "traceId", "producer", "payload", "integrity", "provenance"
    }
    if (schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema"
            or schema.get("type") != "object"
            or schema.get("additionalProperties") is not False
            or set(schema.get("required", [])) != required):
        raise ContractError("exchange schema header or required fields are invalid")
    properties = schema.get("properties", {})
    if not required.issubset(properties):
        raise ContractError("exchange schema is missing required property definitions")
    if properties["schemaVersion"].get("const") != "1.0.0":
        raise ContractError("exchange schema version is not pinned")
    if properties["integrity"].get("properties", {}).get("algorithm", {}).get("const") != "sha256":
        raise ContractError("exchange schema must require SHA-256 integrity")
    return schema

def validate_registry(registry, manifest=None):
    if (not isinstance(registry, dict)
            or set(registry) != {"schemaVersion", "releaseTrain", "projects"}
            or registry.get("schemaVersion") != "1.0.0"
            or registry.get("releaseTrain") != "nextgen-2026.12"):
        raise ContractError("registry identity or release train is invalid")
    projects = registry.get("projects")
    if not isinstance(projects, list) or len(projects) != 10:
        raise ContractError("registry must describe the ten repositories in this rollout")
    ids = []
    names = []
    provider_map = {}
    for project in projects:
        if not isinstance(project, dict) or set(project) != {
            "id", "name", "provides", "consumes"
        }:
            raise ContractError("malformed registry project")
        project_id = project["id"]
        name = project["name"]
        if (not isinstance(project_id, str)
                or not re.fullmatch(r"[a-z][a-z0-9-]*", project_id)
                or not isinstance(name, str) or not name.strip()):
            raise ContractError("invalid registry project identity")
        ids.append(project_id)
        names.append(name)
        for side in ("provides", "consumes"):
            values = project[side]
            if (not isinstance(values, list)
                    or any(not isinstance(value, str) or not CONTRACT_RE.fullmatch(value)
                           for value in values)
                    or len(values) != len(set(values))):
                raise ContractError(f"invalid or duplicate {side} contract IDs for {project_id}")
        for contract_id in project["provides"]:
            provider_map.setdefault(contract_id, set()).add(project_id)
    if len(ids) != len(set(ids)) or len(names) != len(set(names)):
        raise ContractError("registry has duplicate project identities")
    for project in projects:
        for contract_id in project["consumes"]:
            peers = provider_map.get(contract_id, set()) - {project["id"]}
            if not peers:
                raise ContractError(
                    f"{project['id']} consumes {contract_id} without a peer provider"
                )
    if manifest is not None:
        own = next((item for item in projects if item["id"] == manifest["project"]["id"]), None)
        if own is None or own["name"] != manifest["project"]["name"]:
            raise ContractError("manifest project is absent from the global registry")
        provided = sorted(item["id"] for item in manifest["contracts"]["provided"])
        consumed = sorted(item["id"] for item in manifest["contracts"]["consumed"])
        if provided != sorted(own["provides"]) or consumed != sorted(own["consumes"]):
            raise ContractError("local manifest disagrees with the global provider/consumer registry")
    return registry

def validate_receipt(receipt, manifest, registry):
    required = {
        "schemaVersion", "artifactId", "contractId", "artifactType", "createdAt",
        "traceId", "producer", "consumer", "payload", "integrity", "provenance"
    }
    if not isinstance(receipt, dict) or set(receipt) != required:
        raise ContractError("receipt fields are missing or unexpected")
    if receipt["schemaVersion"] != "1.0.0" or not ARTIFACT_ID_RE.fullmatch(
        str(receipt["artifactId"])
    ):
        raise ContractError("invalid envelope identity")
    provided = {item["id"] for item in manifest["contracts"]["provided"]}
    contract_id = receipt["contractId"]
    if contract_id not in provided:
        raise ContractError("receipt uses an undeclared provider contract")
    if not ARTIFACT_RE.fullmatch(str(receipt["artifactType"])):
        raise ContractError("invalid artifactType")
    try:
        timestamp = datetime.fromisoformat(str(receipt["createdAt"]).replace("Z", "+00:00"))
        if timestamp.tzinfo is None or timestamp.utcoffset() is None:
            raise ValueError("timezone missing")
        UUID(str(receipt["traceId"]))
    except ValueError as exc:
        raise ContractError("timestamp or traceId is invalid") from exc
    producer = receipt["producer"]
    if (not isinstance(producer, dict)
            or set(producer) != {"id", "version"}
            or producer["id"] != manifest["project"]["id"]
            or not isinstance(producer["version"], str) or not producer["version"]):
        raise ContractError("producer identity does not match the manifest")
    consumer = receipt["consumer"]
    if consumer is not None:
        if not isinstance(consumer, dict) or set(consumer) != {"id"}:
            raise ContractError("consumer must be null or an object containing id")
        projects = {item["id"]: item for item in registry["projects"]}
        consumer_project = projects.get(consumer["id"])
        if consumer_project is None or contract_id not in consumer_project["consumes"]:
            raise ContractError("consumer is not declared for this contract")
    if not isinstance(receipt["payload"], dict):
        raise ContractError("payload must be an object")
    integrity = receipt["integrity"]
    if (not isinstance(integrity, dict) or set(integrity) != {"algorithm", "digest"}
            or integrity["algorithm"] != "sha256"
            or not re.fullmatch(r"[a-f0-9]{64}", str(integrity["digest"]))):
        raise ContractError("invalid SHA-256 integrity field")
    canonical = canonical_payload_bytes(receipt["payload"])
    if hashlib.sha256(canonical).hexdigest() != integrity["digest"]:
        raise ContractError("payload integrity mismatch")
    provenance = receipt["provenance"]
    if (not isinstance(provenance, dict)
            or set(provenance) != {"sourceRef", "toolVersion", "limitations"}
            or not all(isinstance(provenance.get(key), str) and provenance[key].strip()
                       for key in ("sourceRef", "toolVersion"))
            or not isinstance(provenance.get("limitations"), list)
            or any(not isinstance(item, str) or not item.strip()
                   for item in provenance["limitations"])):
        raise ContractError("incomplete provenance")
    return receipt

def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--self-test", action="store_true")
    parser.add_argument(
        "--json",
        action="store_true",
        dest="json_output",
        help="emit a machine-readable validation report",
    )
    args = parser.parse_args(argv)
    try:
        manifest = validate_manifest(load(MANIFEST))
        registry = validate_registry(load(REGISTRY), manifest)
        validate_schema(load(SCHEMA))
        receipt = validate_receipt(load(RECEIPT), manifest, registry)
        if args.self_test:
            mutations = (
                ("foreign producer", {"producer": {"id": "foreign", "version": "1"}}),
                ("undeclared contract", {"contractId": "org.ivanvhs.unknown/1.0"}),
                ("timezone missing", {"createdAt": "2026-12-19T00:00:00"}),
                ("payload tampering", {"payload": {"tampered": True}}),
                ("invalid consumer", {"consumer": {"id": "unknown"}}),
            )
            for label, mutation in mutations:
                bad = copy.deepcopy(receipt)
                bad.update(mutation)
                try:
                    validate_receipt(bad, manifest, registry)
                except (ContractError, TypeError, AttributeError):
                    continue
                raise ContractError(f"negative fixture accepted: {label}")
            broken_graph = copy.deepcopy(registry)
            broken_graph["projects"] = [
                project for project in broken_graph["projects"] if project["id"] != "pytyliki"
            ]
            try:
                validate_registry(broken_graph, manifest)
            except ContractError:
                pass
            else:
                raise ContractError("registry without a peer provider was accepted")

            parser_fixtures = (
                ("duplicate keys", b'{"status":"old","status":"new"}'),
                ("NaN", b'{"value":NaN}'),
                ("Infinity", b'{"value":Infinity}'),
                ("overflowing float", b'{"value":1e9999}'),
                ("non-object document", b"[]"),
                ("invalid UTF-8", b"\xff"),
            )
            for label, raw in parser_fixtures:
                try:
                    parse_document(raw, label)
                except ContractError:
                    continue
                raise ContractError(f"negative JSON fixture accepted: {label}")

            try:
                parse_document(b" " * (MAX_DOCUMENT_BYTES + 1), "oversized fixture")
            except ContractError:
                pass
            else:
                raise ContractError("oversized JSON fixture was accepted")

            try:
                canonical_payload_bytes({"value": float("nan")})
            except ContractError:
                pass
            else:
                raise ContractError("non-finite payload was accepted")

        report = {
            "status": "ok",
            "project": {
                "id": manifest["project"]["id"],
                "name": manifest["project"]["name"],
                "repository": manifest["project"]["repository"],
            },
            "releaseTrain": manifest["releaseTrain"],
            "checks": [
                "bounded-json-input",
                "duplicate-key-rejection",
                "finite-json-numbers",
                "manifest-identity",
                "schema-contract",
                "provider-consumer-graph",
                "receipt-provenance",
                "sha256-payload-integrity",
            ],
            "selfTest": bool(args.self_test),
        }
        if args.json_output:
            print(json.dumps(report, ensure_ascii=False, sort_keys=True))
        else:
            suffix = " and negative fixtures" if args.self_test else ""
            print(
                f"OK {manifest['project']['repository']}: manifest, schema, receipt, "
                f"SHA-256, ten-project peer graph{suffix}"
            )
        return 0
    except (ContractError, KeyError, TypeError, AttributeError) as exc:
        if args.json_output:
            print(json.dumps({"status": "error", "error": str(exc)}, ensure_ascii=False))
        else:
            print(f"CONTRACT ERROR: {exc}", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
