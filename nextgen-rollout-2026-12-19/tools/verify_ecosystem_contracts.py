#!/usr/bin/env python3
import argparse, hashlib, json, re, sys
from datetime import datetime
from pathlib import Path
from uuid import UUID
ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/"ecosystem"/"manifest.v1.json"; RECEIPT=ROOT/"ecosystem"/"receipt.example.v1.json"; SCHEMA=ROOT/"ecosystem"/"vhs-exchange-envelope.v1.schema.json"
class ContractError(ValueError): pass
def load(p):
    try: return json.loads(p.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as e: raise ContractError(f"{p.name}: {e}") from e
def validate_manifest(m):
    allowed={"schemaVersion","project","releaseTrain","contracts","capabilities","guardrails","qualityGates"}
    if set(m)-allowed or m.get("schemaVersion")!="1.0.0": raise ContractError("unknown fields or unsupported manifest version")
    if not re.fullmatch(r"nextgen-[0-9]{4}\.[0-9]{2}",str(m.get("releaseTrain",""))): raise ContractError("invalid releaseTrain")
    p=m.get("project",{})
    if not all(isinstance(p.get(k),str) and p[k] for k in ("id","name","repository","domain")): raise ContractError("incomplete project identity")
    if p["repository"]!=f"Ivan-VHS/{p['name']}" or not re.fullmatch(r"[a-z][a-z0-9-]*",p["id"]): raise ContractError("noncanonical project identity")
    c=m.get("contracts",{})
    if set(c)!={"provided","consumed"}: raise ContractError("contracts must declare provided and consumed")
    for side in c:
        ids=[x.get("id") for x in c[side] if isinstance(x,dict)]
        if len(ids)!=len(c[side]) or len(ids)!=len(set(ids)): raise ContractError(f"malformed or duplicate {side} contracts")
        if any(not re.fullmatch(r"org\.ivanvhs\.[a-z0-9.-]+/1\.0",str(i)) for i in ids): raise ContractError("invalid contract id")
    caps=m.get("capabilities",[]); ids=[x.get("id") for x in caps if isinstance(x,dict)]
    if not ids or len(ids)!=len(caps) or len(ids)!=len(set(ids)): raise ContractError("malformed or duplicate capabilities")
    if not m.get("guardrails") or not m.get("qualityGates"): raise ContractError("guardrails and qualityGates are required")
    return m
def validate_receipt(r,m):
    req=("schemaVersion","artifactId","contractId","artifactType","createdAt","traceId","producer","payload","integrity","provenance")
    if any(k not in r for k in req): raise ContractError("missing required receipt field")
    if r["schemaVersion"]!="1.0.0" or not re.fullmatch(r"urn:ivanvhs:[a-z0-9-]+:[a-z0-9._-]+",str(r["artifactId"])): raise ContractError("invalid envelope identity")
    if r["contractId"] not in {x["id"] for x in m["contracts"]["provided"]}: raise ContractError("undeclared provider contract")
    if not re.fullmatch(r"[a-z][a-z0-9.-]*\.v1",str(r["artifactType"])): raise ContractError("invalid artifactType")
    try:
        dt=datetime.fromisoformat(str(r["createdAt"]).replace("Z","+00:00"))
        if dt.tzinfo is None: raise ValueError("timezone missing")
        UUID(str(r["traceId"]))
    except ValueError as e: raise ContractError("timestamp or traceId is invalid") from e
    if r["producer"].get("id")!=m["project"]["id"] or not r["producer"].get("version"): raise ContractError("producer does not match manifest")
    if not isinstance(r["payload"],dict): raise ContractError("payload must be an object")
    i=r["integrity"]
    if i.get("algorithm")!="sha256" or not re.fullmatch(r"[a-f0-9]{64}",str(i.get("digest",""))): raise ContractError("invalid SHA-256 integrity field")
    raw=json.dumps(r["payload"],sort_keys=True,separators=(",",":"),ensure_ascii=False).encode("utf-8")
    if hashlib.sha256(raw).hexdigest()!=i["digest"]: raise ContractError("payload integrity mismatch")
    if not all(k in r["provenance"] for k in ("sourceRef","toolVersion","limitations")): raise ContractError("incomplete provenance")
    return r
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--self-test",action="store_true"); a=ap.parse_args()
    try:
        if load(SCHEMA).get("$schema")!="https://json-schema.org/draft/2020-12/schema": raise ContractError("schema draft mismatch")
        m=validate_manifest(load(MANIFEST)); r=validate_receipt(load(RECEIPT),m)
        if a.self_test:
            for change in ({"traceId":None},{"contractId":"org.ivanvhs.unknown/1.0"},{"producer":{"id":"foreign","version":"1"}},{"payload":{"tampered":True}}):
                bad=dict(r); bad.update(change)
                try: validate_receipt(bad,m)
                except (ContractError,TypeError,AttributeError): continue
                raise ContractError("negative fixture was accepted")
        print(f"OK {m['project']['repository']}: manifest, receipt, integrity"+(" and negative fixtures" if a.self_test else "")); return 0
    except (ContractError,KeyError,TypeError,AttributeError) as e:
        print(f"CONTRACT ERROR: {e}",file=sys.stderr); return 1
if __name__=="__main__": raise SystemExit(main())
