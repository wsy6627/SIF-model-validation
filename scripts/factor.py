from pathlib import Path as P
import shutil,json,hashlib,difflib
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
arms=["final","half","trust","both","minus","strictN","strictTrustN"]
if plan['block']=='series':
 for key in list(plan['cases']):
  if key not in ('batch','timeseries'):
   plan['cases'].pop(key)
   (P('cases')/key).rename(P('unused_'+key))
def edits(arm):
 e='ebal.m'
 return [(e,'wz=sqrt(nlm);','wz=0.5*sqrt(nlm);',arm in ('half','both')),
 (e,'zEff=meteo.z-canopy.d;','zEff=meteo.z-canopy.d; meteo.L=-zEff;',arm in ('minus','strictN','strictTrustN')),
 (e,'maxEBer     = 1;', 'maxEBer     = 1e-4;',arm.startswith('strict')),
 (e,'zEff/aeroLin)>1e-3','zEff/aeroLin)>1e-7',arm.startswith('strict')),
 (e,'    Tch=reshape(trial',"""    dz=abs(trial(end)-stateIn(end))/wz;
    if dz>2 && lastMerit<Inf
        trial=stateIn+(2/dz)*(trial-stateIn);
    end
    Tch=reshape(trial""",arm in ('trust','both','strictTrustN'))]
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

