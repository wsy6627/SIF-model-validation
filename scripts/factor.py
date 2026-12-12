from pathlib import Path as P
import shutil,json,hashlib,difflib
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
arms=["final","project"]
def edits(arm):
 return [('ebal.m','trial=base; histG=delta; histX=base;',"""if size(histG,2)==2
            trial=stateIn+(trial-stateIn)*(max(1,8*norm(delta))/norm(trial-stateIn));
        else
            trial=base;
        end
        histG=delta; histX=base;""",arm=='project')]
import sys
if P('recipes').exists():
 sys.path.insert(0,str(P('recipes/scripts').resolve()))
 source=P('model')
else:
 local=P('../../../..')/'pre'
 sys.path.insert(0,str((local/'tools').resolve()))
 source=local/'SCOPE-master/SCOPE-master'
from prepare_stress_case import prepare
assert list(plan['cases'])==['lhs-spectrum']
origin=P('cases/lhs-spectrum/final')
target=P('cases/S11/final')
prepare(source,target,'leaf-element')
for f in ['SCOPE.m','soltir_tp7.m']:shutil.copyfile(origin/f,target/f)
shutil.copytree(origin/'src',target/'src')
origin.parent.rename('unused')
plan['cases']={'S11':'leaf-element'}
(ev/'S11').mkdir()
(ev/'S11/final.json').write_text(json.dumps({p.relative_to(target).as_posix():hashlib.sha256(p.read_bytes() if p.suffix in ('.mat','.png') else p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in target.rglob('*') if p.is_file()}))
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

