#!/usr/bin/env python3
"""Read-only handbook navigator and link checker for SAM."""
import argparse,json,re,sys
from pathlib import Path
from urllib.parse import unquote,urlsplit
ROOT=Path(__file__).resolve().parents[1]
DOCS=ROOT/"docs"/"handbook"
PAGES=["index.md","LEARNING_PATH.md","ARCHITECTURE_MAP.md","BRANCHES_AND_VERSIONING.md","QUALITY_AND_COMPLETION.md","SUPPLEMENTARY_MATERIALS.md","DESIGN_SYSTEM.md"]
TITLES=["Start","Learn","Architecture","Branches/versions","Quality/evidence","Materials","Design"]
LINK_RE=re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
def check():
 missing=["docs/handbook/"+p for p in PAGES if not (DOCS/p).is_file()]
 broken=[]
 if DOCS.is_dir():
  for source in sorted(DOCS.glob('*.md')):
   for n,line in enumerate(source.read_text(encoding='utf-8').splitlines(),1):
    for raw in LINK_RE.findall(line):
     target=raw.strip().split(maxsplit=1)[0].strip('<>'); u=urlsplit(target)
     if u.scheme or target.startswith('#') or not u.path: continue
     q=(source.parent/unquote(u.path)).resolve()
     try: q.relative_to(ROOT.resolve())
     except ValueError: broken.append({'source':str(source.relative_to(ROOT)),'line':n,'target':target,'reason':'outside repository'}); continue
     if not q.exists(): broken.append({'source':str(source.relative_to(ROOT)),'line':n,'target':target,'reason':'missing'})
 return {'project':'SAM','status':'pass' if not missing and not broken else 'incomplete','missing_pages':missing,'broken_links':broken}
def main():
 p=argparse.ArgumentParser(); p.add_argument('command',choices=['map','check','self-test'],nargs='?',default='map'); p.add_argument('--json',action='store_true'); a=p.parse_args()
 if a.command=='map':
  r={'project':'SAM','pages':[{'title':t,'path':'docs/handbook/'+f} for t,f in zip(TITLES,PAGES)]}
  if a.json: print(json.dumps(r,ensure_ascii=False,indent=2))
  else:
   print('SAM handbook compass')
   for x in r['pages']: print('- '+x['title']+': '+x['path'])
  return 0
 r=check()
 if a.command=='self-test': r['self_test']={'catalog':len(PAGES)==7,'root':ROOT.is_dir()}; r['status']='pass' if r['status']=='pass' and all(r['self_test'].values()) else 'incomplete'
 if a.json: print(json.dumps(r,ensure_ascii=False,indent=2))
 else: print('SAM: '+r['status']); [print('MISSING: '+x) for x in r['missing_pages']]; [print('BROKEN: '+str(x)) for x in r['broken_links']]
 return 0 if r['status']=='pass' else 1
if __name__=='__main__': sys.exit(main())
