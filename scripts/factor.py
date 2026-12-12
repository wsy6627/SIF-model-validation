from pathlib import Path as P
import shutil,json,hashlib,difflib
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
arms=["final","init","gamma","six","uniform","joint","project","projectJoint"]
for key in list(plan['cases']):
 if key not in ('history0','history1','history3','timeseries'):
  plan['cases'].pop(key)
  (P('cases')/key).rename(P('unused_'+key))
def edits(arm):
 e='ebal.m'
 return [(e,'    Tsold   = soil.Tsold;',"""    if k==1, soil.Tsold=soil.Tsold+2; end
    Tsold   = soil.Tsold;""",arm in ('init','joint','projectJoint')),
 (e,'GAM         = soil.GAM;','GAM         = 0.8*soil.GAM;',arm in ('gamma','joint','projectJoint')),
 (e,'kernel=1./(sqrt(tm)+sqrt([0;tm(1:end-1)]));','kernel=1./(sqrt(tm)+sqrt([0;tm(1:end-1)])); kernel(7:12)=0;',arm=='six'),
 (e,'dt=[Deltat;soil.durations];','dt=Deltat*ones(12,1);',arm=='uniform'),
 (e,'trial=base; histG=delta; histX=base;',"""if size(histG,2)==2
            trial=stateIn+(trial-stateIn)*(max(1,8*norm(delta))/norm(trial-stateIn));
        else
            trial=base;
        end
        histG=delta; histX=base;""",arm in ('project','projectJoint'))]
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

