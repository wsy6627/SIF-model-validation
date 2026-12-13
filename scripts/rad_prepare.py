"""Generate disjoint copies of public SCOPE. All versions and recipes pinned by the workflow."""
from pathlib import Path as P
import json, os, sys, shutil, subprocess, hashlib, difflib

def read(p): return P(p).read_text(encoding='utf8')
def write(p,t): P(p).write_bytes(t.encode())
def script(n): return read('scripts/rad_'+n+'.txt')
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def inv(folder):
    def sha(p):
        data=p.read_bytes()
        if p.suffix not in ['.mat','.png']: data=data.replace(b'\r\n',b'\n')
        return hashlib.sha256(data).hexdigest()
    return {p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}

group,solver=sys.argv[1:3]
assert solver in ['master','default','coupled']
assert group in ['spectrum','bsm','extra']
ev=P('evidence')
# Use the public T07 builder, including the same R recipe and projected solver.
P('upstream').mkdir()
for m in ['RTMt_sb.m','RTMt_planck.m']:shutil.copyfile(P('model/src/RTMs')/m,P('upstream')/m)
a=read('scripts/aero_prepare.py')
a=rep(a,"arms=['slope','mixing','final']","arms=['final']")
a=rep(a,"if group=='series':","""if group=='extra':
    cases={**matrix['options'],**matrix['layered'],**matrix['standard']}
    tests={k:cases[k] for k in ['single_sample','detailed_leaf_angles','low_light_199','low_light_200','layered_single','s4_layered_time_series','timeseries']}
elif group=='series':""")
write('prep_tmp.py',a)
subprocess.run([sys.executable,'-B','prep_tmp.py','R',group,'verify'],check=True)
# No additional S11 case in this experiment.
write('factor_tmp.py',rep(read('scripts/factor.py'),"if plan['block']=='spectrum':","if False:"))
subprocess.run([sys.executable,'-B','factor_tmp.py'],check=True)
plan=json.loads((ev/'plan.json').read_bytes())
arms=['clean','base','face','linear','expraw','beam','split','full','cent','sym','sif']
if solver=='master': arms=['clean','orig','origfix']
if group=='extra': arms=['clean','base','full','cent','sym','sif']
plan.update(arms=arms,solver=solver)
write(ev/'plan.json',json.dumps(plan,indent=2))

def rtmo(t,arm):
    anchor='[R_sd,R_dd,Xss,Xsd,Xdd] = calc_reflectances'
    t=rep(t,anchor,script('transport').replace('@ARM@',arm)+anchor)
    t=rep(t,' = calcTOCirr(atmo,meteo,rdd,rsd,wl,nwl);',' = calcTOCirr(atmo,meteo,rdd,rsd,wl,nwl,studyFull);')
    t=rep(t,' = calcTOCirr(atmo,meteo,rdd,rsd,wl,nwl)\n',' = calcTOCirr(atmo,meteo,rdd,rsd,wl,nwl,studyFull)\n')
    for band in ['o','t']:
        for src in ['Esun_','Esky_']:
            arg=f'{src}(J_{band}),wl(J_{band})'
            t=rep(t,'Sint('+arg+')',f'bandIntegral({src},wl,J_{band},studyFull)')
    t=rep(t,'%% 4. net fluxes',"""if studyExp
    Ps(1:nl) = exp(k*xl(1:nl)*LAI)*(-expm1(-k*iLAI)/(k*iLAI));
end
if strcmp(studyMode,'linear')
    assert(Xss>=0);
    beamScale = (Xss.^(0:nl-1)')./Ps(1:nl);
    soilScale = Xss^nl/Ps(end);
end
%% 4. net fluxes""")
    # Exact same energy integral for both leaf types and both soil classes.
    for args in ["Esun_.*epsc(j,:)',wl","Rndif_(j,:),wl","Esun_.*epss,wl","Emin_(nl+1,:).*epss',wl"]:
        t=rep(t,'Sint('+args+')','rnIntegral('+args+',studySplit)')
    t=rep(t,'%4.3 total direct',"""if strcmp(studyMode,'linear')
    Asun=Asun.*beamScale; Pnsun=Pnsun.*beamScale; Rnsun_PAR=Rnsun_PAR.*beamScale;
    Pnsun_Cab=Pnsun_Cab.*beamScale; Rnsun_Cab=Rnsun_Cab.*beamScale;
    Pnsun_Car=Pnsun_Car.*beamScale; Rnsun_Car=Rnsun_Car.*beamScale;
end
%4.3 total direct""")
    t=rep(t,'% incident PAR flux, integrated',"""if studyFace
        E_ = Emin_(j,:)+Eplu_(j+1,:);
    end
    % incident PAR flux, integrated""")
    t=rep(t,'Rnus        = Rndifsoil',"""if strcmp(studyMode,'linear'), Rndirsoil=Rndirsoil*soilScale; end
Rnus        = Rndifsoil""")
    t=rep(t,'% place output in structure rad',"""if studyFull || studySplit
    Eouto = .001*bandIntegral(Eout_,wl,wl<3000,studyFull);
    Eoutt = .001*bandIntegral(Eout_,wl,wl>=3000,studyFull);
end
"""+script('observe')+'\n% place output in structure rad')
    return t+"""
function val=bandIntegral(y,w,I,fullAxis)
if fullAxis
    wgt=.5*([diff(w);0]+[0;diff(w)]);
    val=sum(y(I).*wgt(I));
else
    val=Sint(y(I),w(I));
end
return;

function val=rnIntegral(y,w,split)
if split
    val=Sint(y(w<3000),w(w<3000))+Sint(y(w>=3000),w(w>=3000));
else
    val=Sint(y,w);
end
return;
"""

def thermal(t,arm,bulk):
    if arm=='cent':
        for n in ('Xdd','R_dd','rho_dd','tau_dd'):
            t=t.replace('rad.'+n,'rad.cold.'+n)
        return t
    assert t.count('Hc(j)*iLAI')==2
    eps='epsc' if bulk else 'epsc(i)'
    t=t.replace('Hc(j)*iLAI','Hc(j)*iLAI/(1+0.5*iLAI*'+eps+')')
    if bulk:
        t=rep(t,'epsc*(Emin(j) + Eplu(j+1))','epsc*.5*(Emin(j)+Emin(j+1)+Eplu(j)+Eplu(j+1))')
        t=t.replace('epsc*(Emin(1:end-1) + Eplu(2:end))','epsc*.5*(Emin(1:end-1)+Emin(2:end)+Eplu(1:end-1)+Eplu(2:end))')
    return t

def fluor(t):
    t=rep(t,'absfs               = abs(fs);','fs=fs.*rad.studyFactor;\nabsfs               = abs(fs);')
    t=rep(t,'Xdd         = rad.Xdd',"""Eminf_(:,1:nl)=.5*(Eminf_(:,1:nl)+Eminf_(:,2:end));
Epluf_(:,1:nl)=.5*(Epluf_(:,1:nl)+Epluf_(:,2:end));
Xdd         = rad.Xdd""")
    t=rep(t,'for j=nl:-1:1',"""rawSum=Femmin+Femplu;
ia=rad.ia(:,iwlfo)'; ib=rad.ib(:,iwlfo)';
fd=ia.*Femmin+ib.*Femplu;
Femplu=ib.*Femmin+ia.*Femplu; Femmin=fd;
for j=nl:-1:1""")
    t=rep(t,'sum(Femmin+Femplu,2)','sum(rawSum,2)')
    return rep(t,'piLo3     =',"""Fplu_(end,:)=rs'.*Fmin_(end,:);
Fmin_(layers,:)=.5*(Fmin_(layers,:)+Fmin_(layers+1,:));
Fplu_(2:nl+1,:)=.5*(Fplu_(layers,:)+Fplu_(layers+1,:));
Fplu_(1:nl,:)=Fplu_(2:nl+1,:);
piLo3     =""")

for name in plan['cases']:
    case=P('cases')/name
    root=case/'project'
    if solver=='default':
        for src in ['ebal.m','resistances.m','biochemical.m']:
            p=P('src/fluxes')/src
            t=read(case/'bare'/p)
            if src=='biochemical.m':t=rep(t,'Kn./(Kn +Kp+Kf+Kd)','Kn./(Kn +Kpa+Kf+Kd)')
            write(root/p,t)
    elif solver=='master':
        for f in (root/'src').rglob('*.m'):shutil.copyfile(P('model')/f.relative_to(root),f)
        for f in ['RTMt_sb.m','RTMt_planck.m']:
            # Recover unmodified upstream thermal files saved before preparing R.
            shutil.copyfile(P('upstream')/f,root/'src/RTMs'/f)
        shutil.copyfile('model/SCOPE.m',root/'SCOPE.m')
    else:
        p=root/'src/fluxes/ebal.m'
        write(p,rep(read(p),read('scripts/aero_trace.txt')+'\n',''))
    reference=inv(root)
    for arm in arms:
        dst=case/arm
        shutil.copytree(root,dst)
        if arm!='clean':
            p=dst/'src/fluxes/ebal.m'
            write(p,rep(read(p),'iter.counter    = counter;',script('energy')+'\niter.counter    = counter;'))
            p=dst/'src/RTMs/RTMo.m'
            write(p,rtmo(read(p),arm))
            if arm in ('cent','sym','sif'):
                for m in ['RTMt_sb','RTMt_planck']:
                    p=dst/('src/RTMs/'+m+'.m')
                    write(p,thermal(read(p),arm,m=='RTMt_sb'))
            if arm=='sif':
                p=dst/'src/RTMs/RTMf.m'
                write(p,fluor(read(p)))
        now=inv(dst)
        diff={k for k in now if now[k]!=reference[k]}
        assert set(now)==set(reference)
        assert diff <= {'src/RTMs/'+f+'.m' for f in ['RTMo','RTMt_sb','RTMt_planck','RTMf']}|{'src/fluxes/ebal.m'}
        write(ev/name/(arm+'.sha.json'),json.dumps(now,sort_keys=True))
        if name==next(iter(plan['cases'])):
            d=''.join(''.join(difflib.unified_diff(read(root/k).splitlines(True),read(dst/k).splitlines(True),'clean/'+k,arm+'/'+k)) for k in sorted(diff))
            write(ev/(arm+'.patch'),d)
