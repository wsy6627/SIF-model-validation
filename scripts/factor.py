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
        histG=delta; histX=base;""",arm=='project'),('ebal.m', '    m=0;', '    best=base; bestRank=0;\n    guardLimit=max(abs(stateIn(end)),abs(stateIn(end)+delta(end)))+log(8)*wz;\n    guardRadius=max(1,8*norm(delta));\n    m=0;', True), ('ebal.m', "        trial=trial-(Qmix(:,m)'*delta)*Pmix(:,m);", "        trial=trial-(Qmix(:,m)'*delta)*Pmix(:,m);\n        if abs(trial(end))<=guardLimit && norm(trial-stateIn)<=guardRadius\n            best=trial;bestRank=size(histG,2)-ix+1;\n        end", True),
        ('ebal.m','    delta=stateOut-stateIn;','    if counter==1\n        weakCount=0; resumed=false;\n        initialState=stateIn; initialState(end)=0;\n    end\n    sensitivity=constants.kappa*constants.g*zEff/(rhoa*cp*(meteo.Ta+273.15)*meteo.ustar^3);\n    if sensitivity>hypot(1,zEff/aeroLin),weakCount=weakCount+1;end\n    delta=stateOut-stateIn;\n    if resumed\n        if counter==floor(maxit/2)+1\n            holding=true;\n            zWeight=.25;\n        end\n        if holding && (max([maxEBercu,maxEBerch,maxEBers,abs(budget)])<=1 || counter>floor(maxit/2)+10)\n            holding=false;histG=[];histX=[];lastMerit=Inf;\n            zWeight=1/max(4,1+sensitivity/hypot(1,zEff/meteo.L));\n        end\n        if holding\n            delta(end)=0;\n        elseif zWeight>=.25\n            delta(end)=.25*wz*asinh((zEff/meteo.L-zEff/aeroLin)/hypot(1,zEff/aeroLin));\n        else\n            delta(end)=zWeight*delta(end);\n        end\n    end',True),
        ('ebal.m','    Tch=reshape(trial','    if counter==floor(maxit/2) && 2*weakCount>counter\n        resumed=true;trial=initialState;\n        histG=[];histX=[];lastMerit=Inf;\n    elseif ~isempty(histG) && abs(trial(end))>max(abs(stateIn(end)),abs(stateIn(end)+delta(end)))+log(8)*wz\n        trial=best;histG=delta;histX=base;\n    end\n    Tch=reshape(trial',True)]
import sys
if P('recipes').exists():
 sys.path.insert(0,str(P('recipes/scripts').resolve()))
 source=P('model')
else:
 local=P('../../../..')/'pre'
 sys.path.insert(0,str((local/'tools').resolve()))
 source=local/'SCOPE-master/SCOPE-master'
from prepare_stress_case import prepare
if plan['block']=='spectrum':
 assert list(plan['cases'])==['lhs-spectrum']
 origin=P('cases/lhs-spectrum/final')
 target=P('cases/S11/final')
 prepare(source,target,'leaf-element')
 for f in ['SCOPE.m','soltir_tp7.m']:shutil.copyfile(origin/f,target/f)
 shutil.copytree(origin/'src',target/'src')
 plan['cases']['S11']='leaf-element'
 (ev/'S11').mkdir()
 (ev/'S11/final.json').write_text(json.dumps({p.relative_to(target).as_posix():hashlib.sha256(p.read_bytes() if p.suffix in ('.mat','.png') else p.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for p in target.rglob('*') if p.is_file()}))

import subprocess
# Same public RTMz revision as SCOPE validation commit 53d784fe22e49418c8784aade2cbe652e42d04ff.
patch="--- a/src/RTMs/RTMz.m\n+++ b/src/RTMs/RTMz.m\n@@ -116 +116 @@\n-    etau = repmat(Kn2Cx(Knu),1,13,36);\n+    etau = repmat(Kn2Cx(Knu(:)).',nlori,1);\n@@ -118,2 +118 @@\n-    etau           = permute(Kn2Cx(Knu),[3 1 2]);    % make dimensions [nl,nlinc,nlazi]\n-    etau           = reshape(etau,nl,468);    % expand orientations in a vector >> [nl,nlori]\n+    etau = reshape(Kn2Cx(Knu),nlori,nl);\n@@ -121 +120 @@\n-etau_lidf = bsxfun(@times,reshape(etau,nlori,nl),repmat(lidf*laz,36,1));     %[nlori,nl]\n+etau_lidf = bsxfun(@times,etau,repmat(lidf*laz,36,1));     %[nlori,nl]\n@@ -195,2 +194,2 @@\n-rad.rso(iwlfi)          = rad.rso(iwlfi) + LoF_(:,1)./(rad.Esun_(iwlfi));\n-rad.rdo(iwlfi)          = rad.rdo(iwlfi) + LoF_(:,2)./(rad.Esky_(iwlfi));\n+rad.rso(iwlfi)          = rad.rso(iwlfi) + pi*LoF_(:,1)./(rad.Esun_(iwlfi));\n+rad.rdo(iwlfi)          = rad.rdo(iwlfi) + pi*LoF_(:,2)./(rad.Esky_(iwlfi));\n"
for key in plan['cases']:
 path=P('cases')/key/'final'
 subprocess.run(['git','apply','--ignore-space-change','--unidiff-zero','--directory='+path.as_posix(),'-'],input=patch.encode(),check=True)
 f=ev/key/'final.json'
 inv=json.loads(f.read_bytes())
 rel='src/RTMs/RTMz.m'
 inv[rel]=hashlib.sha256((path/rel).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
 f.write_text(json.dumps(inv))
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
plan['arms']=arms[1:]
(ev/'plan.json').write_text(json.dumps(plan))

