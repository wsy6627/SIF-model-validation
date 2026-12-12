"""Public SCOPE fixtures for sequential transport tests."""
from pathlib import Path as P
import json, hashlib, sys, subprocess, shutil, difflib, re
from collections import Counter
sys.path.insert(0, str(P('recipes/scripts').resolve()))
from prepare_stress_case import prepare

edition, group, mode=sys.argv[1:]
assert mode=='verify'
assert edition in ('B','R')
model=P('model')
cfg=json.loads(P('recipes/scripts/recipes.json').read_bytes())
out=P('evidence')
out.mkdir()
def read(f):
    b=f.read_bytes()
    return b if f.suffix in ('.mat','.png') else b.replace(b'\r\n',b'\n')
def sha(b):
    return hashlib.sha256(b).hexdigest()
def inventory(folder):
    return {p.relative_to(folder).as_posix():sha(read(p)) for p in sorted(folder.rglob('*')) if p.is_file()}
def patch(dst,src):
    subprocess.run(['git','apply','--ignore-space-change','--unidiff-zero',
                    '--directory='+dst.as_posix(),src],check=True)
def unique(text,anchor,replace):
    assert text.count(anchor)==1,anchor
    return text.replace(anchor,replace)
def put(f,t):
    f.write_bytes(t.encode('utf8'))
def writejson(f,d):
    put(f,json.dumps(d,indent=2,sort_keys=True))
base={n:read(model/n) for n in cfg['official_files']}
for n,h in cfg['official_files'].items():
    assert sha(base[n])==h,n
if edition=='R':
    for p in ['hemi/scripts/hemi-pi.patch','scripts/bulk.patch','scripts/spectral.patch']:
        patch(model,p)
matrix=cfg['matrix']
if group=='series':
    tests={**matrix['standard'],**matrix['layered'],**{'history'+str(x):'timeseries' for x in [0,1,3]}}
    if edition=='B':
        tests.pop('s4_equal')
        tests.pop('s4_perturbed')
        tests.update(s4_layered_time_series='S4-layered-time-series',
                     s4_short_layered_time_series='S4-short-layered-time-series')
elif group.startswith('options'):
    tests=dict(list(matrix['options'].items())[int(group[-1])-1::3])
else:
    tests=matrix[group]
arms=['slope','mixing','final']
old=None
writejson(out/'plan.json',dict(edition=edition,block=group,mode=mode,arms=arms,cases=tests))
for name,recipe in tests.items():
    tmp=P('cases')/name
    init=tmp/'bare'
    if name.startswith('lhs-'):
        prepare(model,init,name)
    else:
        shutil.copytree(model/'input',init/'input')
        shutil.copyfile(model/'set_parameter_filenames.csv',init/'set_parameter_filenames.csv')
        for key,rid in cfg['cases'][recipe].items():
            rule=cfg['rules'][rid]
            b=base.get(rule.get('copy_from',key),b'')
            if 'replace_lines' in rule:
                lines=b.decode().splitlines(keepends=True)
                for start,end,replace in reversed(rule['replace_lines']):
                    lines[start:end]=replace
                b=''.join(lines).encode()
            assert sha(b)==rule['sha256'],key
            (init/key).parent.mkdir(exist_ok=True,parents=True)
            (init/key).write_bytes(b)
    if name.startswith('history'):
        f=init/'input/setoptions.csv'
        put(f,unique(f.read_text(encoding='utf8'),'2,soil_heat_method',name[-1]+',soil_heat_method'))
    shutil.copytree(model/'src',init/'src')
    for f in ['SCOPE.m','soltir_tp7.m']:
        shutil.copyfile(model/f,init/f)
    patches=['S6']+(['S4','lite','net-soil'] if edition=='R' else [])
    if name.startswith('s2_'):patches.append('S2')
    if name.startswith('s3_'):patches.append('S3')
    if name.endswith('_patched'):patches.append('S8')
    if name in ('layered_batch','layered_single'):patches.append('S7')
    for p in patches:patch(init,'recipes/scripts/'+p+'.patch')
    ebal='src/fluxes/ebal.m'
    res='src/fluxes/resistances.m'
    text=(init/res).read_text(encoding='utf8')
    line=next(r for r in text.splitlines() if re.match(r'^rar\s*=',r))
    assert re.sub(r'\s','',line.split('%')[0])=='rar=1./(kappa*ustar).*((zr-h)/(zr-d))-phs_zr+phs_h;'
    if old is None:old=text
    assert old==text
    caseout=out/name
    caseout.mkdir()
    prior=inventory(init)
    writejson(caseout/'bare.json',prior)
    for arm in arms:
        cond=arm!='before'
        target=tmp/arm
        shutil.copytree(init,target)
        f=target/ebal
        code=f.read_text(encoding='utf8')
        anchor='    [resist_out]  = resistances(constants,soil,canopy,meteo);'
        code=unique(code,anchor,'    aeroLin = meteo.L;\n'+anchor)
        anchor='    CONT        = ( maxEBercu'
        put(f,unique(code,anchor,P('scripts/aero_trace.txt').read_text(encoding='utf8')+'\n'+anchor))
        t=text
        if arm!='before':
            i=5
            new="""if unst
    rar = 1./(kappa*ustar).*((zr-h)/(zr-d)).*(2./(sqrt(1-16*(zr-d)./L)+sqrt(1-16*(h-d)./L)));
elseif st
    rar = 1./(kappa*ustar).*((zr-h)/(zr-d)).*(1+2.5*((zr-d)+(h-d))./L);
else
    """+line+'\nend'
            t=unique(t,line,new)
            if i>=2:
                t=unique(t,'function pm = psim(z,L,unst,st,x)','function pm = psim(z,L,unst,st,x)\nif unst, x=(1-16*z./L).^.25; end')
            if i>=3:
                t=unique(t,'\nustar', '\npm0=psim(z0m,L,unst,st,x);\npm_z=pm_z-pm0;\npm_h=pm_h-pm0;\nustar')
            if i>=4:
                t=unique(t,'function ph = psih(z,L,unst,st,x)','function ph = psih(z,L,unst,st,x)\nif unst, x=(1-16*z./L).^.25; end')
            if i>=5:
                t=re.sub(r'(?m)^rac\s*=', 'Kh=resist_out.Kh;\nrac =',t)
                assert 'Kh=resist_out.Kh;' in t
            if cond:
                put(f,unique(f.read_text(encoding='utf8'),'meteo.L     = -1E6;', 'meteo.L     = -Inf;'))
                t=unique(unique(t,' & L>-500',''),' & L<500','')
            if arm!='dry':
                t=unique(t,'pm          = -5*z./L;', 'pm = -6.1*log(z/L+(1+(z/L)^2.5)^(1/2.5));')
                t=unique(t,'ph      = -5*z./L;', 'ph = -5.3*log(z/L+(1+(z/L)^1.1)^(1/1.1));')
                t=unique(t,'(1+2.5*((zr-d)+(h-d))./L)','cbmean((h-d)/L,(zr-d)/L)')
                t=unique(t,'Kh*(1+ 5*(h-d)./L  ).^-1','Kh/cbq((h-d)/L)')
                t+='\n'+P('scripts/cb.txt').read_text()
            if arm not in ('dry','cb','mask','ci'):
                t=unique(t,'max(0.3,meteo.u)','meteo.u')
                t=unique(t,'max(.001,kappa*u./(log((z-d)/z0m) - pm_z))','kappa*u./(log((z-d)/z0m) - pm_z)')
                t=unique(t,'max(ustar/kappa .* (log((h-d)/z0m) - pm_h     ),.01)','ustar/kappa*(log((h-d)/z0m)-pm_h)')
            put(target/res,t)
        bio='src/fluxes/biochemical.m'
        guard='src/supporting/fixedp_brent_ari.m'
        b=(target/bio).read_text(encoding='utf8')
        b=unique(b,'Kn./(Kn +Kp+Kf+Kd)','Kn./(Kn +Kpa+Kf+Kd)')
        if arm=='mask':
            fn=target/guard
            t0=fn.read_text(encoding='utf8')
            t0=re.sub(r'(?m)^(\s*(?:if|while) [~]?)any\(\s*(\w+)\s*\)',r'\1any(\2(:))',t0)
            t0=unique(t0,'all(abs(err_s) < tolFn)','all(abs(err_s(:)) < tolFn)')
            t0=unique(t0,'~all(use_secant | use_quad | use_bisection |  ~err_outside_tol)',"~all(use_secant | use_quad | use_bisection |  ~err_outside_tol,'all')")
            put(fn,t0)
        if arm not in ('dry','cb','mask'):
            original=next(l for l in b.splitlines() if l.lstrip().startswith('[Ci] = fixedp_brent_ari'))
            b=unique(b,original,'    '+P('scripts/ci.txt').read_text())
            gs=next(l for l in b.splitlines() if l.startswith('gs ') and 'Cs-Ci' in l)
            b=unique(b,gs,"""if all(BallBerry0==0)
    """+gs+"""
else
    gs=gsFun(Cs,RH,A.*ppm2bar,BallBerrySlope,BallBerry0);
    gBound=Ci<=minCi.*Cs;
    gs(gBound)=1.6*A(gBound).*ppm2bar./(Cs(gBound)-Ci(gBound));
end""")
        put(target/bio,b)
        c=f.read_text(encoding='utf8')
        if arm not in ('dry','cb','mask','ci'):
            c=unique(c,'\nwhile CONT ','''
nhm=numel(Tch); nlm=nhm+numel(Tcu); wz=sqrt(nlm);
histG=[]; histX=[]; zEff=meteo.z-canopy.d;
while CONT ''')
            vec='[Tch(:);Tcu(:);ech(:);ecu(:);.01*Cch(:);.01*Ccu(:);Ts(:);wz*asinh(zEff/meteo.L)]'
            c=unique(c,'    aeroLin = meteo.L;', '    stateIn='+vec+';\n    aeroLin = meteo.L;')
            c=unique(c,'    if ~CONT',"""    budget=Fs*EBers+aggregator(LAI,EBercu,EBerch,Fc,canopy,integr);
    CONT=(CONT || abs(budget)>maxEBer || abs(zEff/meteo.L-zEff/aeroLin)>1e-3) && counter<maxit+1;
    if ~CONT""")
            c=unique(c,'if counter==10, Wc = 0.8;  end','Wc=1;')
            c=unique(c,'if counter==20; Wc = 0.6;  end','')
            if arm in ('leaf','combo','sim','wet','back','scale','uneven','plus','minus','slope','mixing','final'):c=c.replace('4*leafbio.emis*sigmaSB*','8*leafbio.emis*sigmaSB*')
            if arm in ('soil','combo','sim','wet','back','scale','uneven','plus','minus','slope','mixing','final'):c=unique(c,'dG = 4*','dG = -4*')
            if arm in ('lambda','combo','sim','wet','back','scale','uneven','plus','minus','slope','mixing','final'):
                c=unique(c,'    Tch         = Tch +',"""    sh=sh-2361*lEch.*(rac+bch.rcw)./(rhoa*e_to_q*lambdah.^2);
    su=su-2361*lEcu.*(rac+bcu.rcw)./(rhoa*e_to_q*lambdau.^2);
    ss=ss-2361*lEs.*(ras+rss)./(rhoa*e_to_q*lambdas.^2);
    Tch         = Tch +""")
            m=P('scripts/mix.txt').read_text()
            if arm=='relax':m=m[:m.index('    m=0;')]+m[m.index('    Tch=reshape'):]
            c=unique(c,'Tch(abs(Tch)>100) = Ta;',m)
            c=unique(c,'Tcu(abs(Tcu)>100) = Ta;','')
        if arm!='combo':
            newbio=unique(b,P('scripts/ci.txt').read_text(),P('scripts/exchange.txt').read_text())
            x=newbio.index('    gs=gsFun(')
            y=newbio.index('\nend',x)
            newbio=newbio[:x]+'    gs=gb;'+newbio[y:]
            put(target/bio,newbio)
            start=c.index('    bch     = b(');end=c.index('\n',c.index('    bcu     = b(',start))
            block=c[start:end]
            c=c[:start]+c[end:]
            last='    ras     = (LAI+1)*(raa+raws);'
            c=unique(c,last,last+"""
    joint=options.Fluorescence_model~=1 && all(leafbio.BallBerry0>0);
    meteo_h.exchange=rac; meteo_u.exchange=rac;
"""+block)
            c=unique(c,'    Htot    = Hstot + Hctot;',"""    if joint
        meteo_h.Cs=Cch;meteo_u.Cs=Ccu;
        ech=ea+0*Tch;ecu=ea+0*Tcu;
        Cch=Ca+0*Tch;Ccu=Ca+0*Tcu;
    end
    Htot    = Hstot + Hctot;""")
            if arm!='sim':
                c=unique(c,'meteo.L     = Monin_Obukhov(constants,meteo,Htot);',"""Ewater=Fs*(lEs./lambdas)+aggregator(LAI,lEcu./lambdau,lEch./lambdah,Fc,canopy,integr);
        Hv=Htot+(Mair/MH2O-1)*cp*(Ta+273.15)*Ewater/(1+(Mair/MH2O-1)*e_to_q*ea);
        meteo.L     = Monin_Obukhov(constants,meteo,Hv);""")
            c=c.replace('ech(:);ecu(:);.01*Cch(:);.01*Ccu(:);','log(ech(:));log(ecu(:));log(Cch(:));log(Ccu(:));')
            c=unique(c,'    Ts=reshape(trial','    ech=exp(ech);ecu=exp(ecu);Cch=exp(Cch/100);Ccu=exp(Ccu/100);\n    Ts=reshape(trial')
            c=unique(c,'    if ~CONT',"""    if ~joint
        airGap=max([abs(Ccu(:)-meteo_u.Cs(:));abs(Cch(:)-meteo_h.Cs(:));10*abs(ech(:)-meteo_h.eb(:));10*abs(ecu(:)-meteo_u.eb(:))]);
        CONT=(CONT || airGap>.1) && counter<maxit+1;
    end
    if ~CONT""")
            c=unique(c,'size(histG,2)>5','size(histG,2)>10')
            if arm in ('back','scale','uneven','plus','minus','slope','mixing','final'):
                c=unique(c,'histG=[]; histX=[];', 'lastMerit=Inf; histG=[]; histX=[];')
                c=unique(c,'    trial=base;\n',"""    if norm(delta)>2*lastMerit
        trial=fallback;histG=[];histX=[];lastMerit=Inf;
    else
        lastMerit=norm(delta);fallback=base;
        trial=base;\n""")
                c=unique(c,'    Tch=reshape(trial', '    end\n    Tch=reshape(trial')
            if arm=='scale':
                c=unique(c,'wz=sqrt(nlm);','wz=4*sqrt(nlm);')
            if arm in ('uneven','plus','minus','slope','mixing','final'):
                c=unique(c,'    Tsold   = soil.Tsold;',"""    Tsold   = soil.Tsold;
    if ~isfield(soil,'durations'), soil.durations=1800*ones(11,1); end""")
                c=unique(c,'        G = GAM/sqrt(pi) * 2* sum(([Ts\'; Tsold(1:end-1,:)] - Tsold)/Deltat .* (sqrt(x) - sqrt(x-Deltat)));',"""        dt=[Deltat;soil.durations];
        tm=cumsum(dt);
        kernel=1./(sqrt(tm)+sqrt([0;tm(1:end-1)]));
        G=GAM/sqrt(pi)*2*sum(([Ts';Tsold(1:end-1,:)]-Tsold).*kernel);""")
                c=unique(c,'    soil.Tsold = Tsold;', '    soil.Tsold = Tsold;\n    soil.durations=dt(1:end-1);')
                if arm in ['plus','minus']:
                    c=unique(c,'    Tsold   = soil.Tsold;', '    Tsold   = soil.Tsold;\n    if k==13, Tsold(4,1)=Tsold(4,1)'+('+' if arm=='plus' else '-')+'0.01; soil.Tsold=Tsold; end')
        c=unique(c,'es*2.3026*7.5','es*log(10)*7.5')
        c=unique(c,'    stateIn=[','''    if options.Fluorescence_model~=1 && all(leafbio.BallBerry0>0)
        ech=ea+0*Tch;ecu=ea+0*Tcu;Cch=Ca+0*Tch;Ccu=Ca+0*Tcu;
        meteo_h.eb=ech;meteo_u.eb=ecu;meteo_h.Cs=Cch;meteo_u.Cs=Ccu;
    end
    stateIn=[''')
        if arm in ('mixing','final'):
            c=unique(c,'base=stateIn+0.5*delta;','base=stateIn+0.85*delta;')
            c=unique(c,'fallback=base;', 'fallback=stateIn+0.5*delta;')
        if arm=='final':
            c=unique(c,'>8*norm(delta)','>max(1,8*norm(delta))')
        put(f,c)
        now=inventory(target)
        assert set(prior)==set(now)
        assert {k for k in prior if prior[k]!=now[k]}==({ebal,res,bio}|({guard} if arm=='mask' else set()))
        writejson(caseout/(arm+'.json'),now)
        if name==next(iter(tests)):
            for key in [res,ebal,bio,guard]:
                before=(init/key).read_text(encoding='utf8')
                after=(target/key).read_text(encoding='utf8')
                put(out/(arm+P(key).stem+'.diff'),''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),'original',arm)))
    print(name,patches,len(prior))
