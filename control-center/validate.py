#!/usr/bin/env python3
"""Validate Control Center metadata against repository paths."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FILE=Path(__file__).with_name("catalog.json")
def exists(value):
 p=(ROOT/value).resolve()
 try:p.relative_to(ROOT.resolve())
 except ValueError:return False
 return p.exists()
def main():
 try:data=json.loads(FILE.read_text(encoding="utf-8"))
 except (OSError,json.JSONDecodeError) as exc:print("catalog error:",exc,file=sys.stderr);return 2
 errors=[]
 if not exists(data.get("mainApplication",{}).get("path","")):errors.append("main application path missing")
 ids=set()
 for g in data.get("groups",[]):
  if not g.get("id") or g["id"] in ids:errors.append("invalid/duplicate group id: "+str(g.get("id")))
  ids.add(g.get("id"))
  for item in g.get("items",[]):
   if not exists(item.get("path","")):errors.append("missing path: "+str(item.get("path")))
 for name in ("index.html","styles.css","app.js"):
  if not (FILE.parent/name).is_file():errors.append("missing asset: "+name)
 if errors:print("\n".join("ERROR: "+e for e in errors),file=sys.stderr);return 1
 print(f"Control Center OK: {data['repo']} · {len(data['groups'])} layers · {sum(len(g['items']) for g in data['groups'])} entries.")
 return 0
if __name__=="__main__":raise SystemExit(main())
