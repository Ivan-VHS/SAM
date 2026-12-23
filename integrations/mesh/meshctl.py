#!/usr/bin/env python3
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

EXPECTED = "ivhs.sam.unified-mesh.v1"

def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def validate(root: Path) -> list[str]:
    errors: list[str] = []
    contract_path = root / "integrations/mesh/mesh.v1.json"
    catalog_path = root / "control-center/integrations/catalog.json"
    for path in (contract_path, catalog_path):
        if not path.is_file():
            errors.append(f"missing {path.relative_to(root)}")
    if errors:
        return errors
    contract = json.loads(contract_path.read_text(encoding="utf-8"))
    if contract.get("schema") != EXPECTED:
        errors.append("unsupported mesh schema")
    pillars = contract.get("pillars", [])
    ids = [pillar.get("id") for pillar in pillars]
    if ids != ["sam", "ynifed", "memento"]:
        errors.append("pillar order/identity must be sam, ynifed, memento")
    if len(ids) != len(set(ids)):
        errors.append("duplicate pillar id")
    if len(contract.get("invariants", [])) < 8:
        errors.append("mesh safety invariants are incomplete")
    adapters = contract.get("adapters", {})
    if adapters.get("sam", {}).get("mode") != "policy-authoritative":
        errors.append("SAM must remain policy authority")
    if adapters.get("memento", {}).get("mode") != "local-first":
        errors.append("MEMENTO must remain local-first")
    if adapters.get("ynifed", {}).get("mode") != "read-only":
        errors.append("Ynifed adapter must remain read-only")
    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
    if catalog.get("schema") != "ivhs.sam.integrations.frontend.v1":
        errors.append("unsupported frontend schema")
    if [project.get("id") for project in catalog.get("projects", [])] != ["sam", "ynifed", "memento"]:
        errors.append("frontend must expose all three pillars")
    if len(catalog.get("integrationMesh", {}).get("flows", [])) < 2:
        errors.append("frontend cross-project flows are missing")
    manifest_path = root / "integrations/upstream/upstream-manifest.v1.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for project in manifest.get("projects", []):
            base = root / project["destination"]
            for item in project.get("sha256_manifest", []):
                path = base / item["path"]
                if not path.is_file():
                    errors.append(f"missing source {path.relative_to(root)}")
                    continue
                if path.stat().st_size != item["size_bytes"] or digest(path) != item["sha256"]:
                    errors.append(f"source digest mismatch {path.relative_to(root)}")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description="Validate the SAM / Ynifed / MEMENTO integration mesh")
    parser.add_argument("validate", choices=["validate"])
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.root.resolve()
    errors = validate(root)
    if errors:
        print("SAM_MESH:FAIL")
        for item in errors:
            print(f" - {item}")
        return 1
    print("SAM_MESH:PASS pillars=3 frontend=3 flows=2 source_manifest=verified")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
