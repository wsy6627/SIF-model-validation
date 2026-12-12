from pathlib import Path as P
import shutil,json,hashlib,difflib
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
arms=['final','dryAir','omitLower','joint']
def edits(arm):
 return [('ebal.m','Obukhov(constants,meteo,Hv)','Obukhov(constants,meteo,Htot)',arm in ('dryAir','joint')),
 ('resistances.m','pm0=psim(z0m,L,unst,st,x);','pm0=0;',arm in ('omitLower','joint'))]
for name in plan['cases']:
 for arm in arms[1:]:
  base=P('cases')/name
  dst=base/arm
  shutil.copytree(base/'final',dst)
  for fn,a,b,active in edits(arm):
   if not active:continue
   f=dst/'src/fluxes'/fn
   s=f.read_text(encoding='utf8')
   assert s.count(a)==1,(fn,a,s.count(a))
   v=s.replace(a,b)
   f.write_text(v,encoding='utf8')
   with (ev/name/(arm+'.diff')).open('a') as g:g.writelines(difflib.unified_diff(s.splitlines(True),v.splitlines(True),fn,arm))
  (ev/name/(arm+'.json')).write_text(json.dumps({p.relative_to(dst).as_posix():hashlib.sha256(p.read_bytes() if p.suffix in ('.mat','.png') else p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in dst.rglob('*') if p.is_file()}))
plan['arms']=arms
(ev/'plan.json').write_text(json.dumps(plan))
