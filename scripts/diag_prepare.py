"""Public full-model diagnostic of a stress input. All probes in disjoint copies."""
import csv,sys,subprocess,json,shutil,hashlib
from pathlib import Path as P
subprocess.run([sys.executable,'-B','scripts/exp_prepare.py','spectrum','coupled','main'],check=True)
def read(p):return p.read_text(encoding='utf8')
def put(p,t):p.write_bytes(t.encode())
def sub(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
ev=P('evidence')
plan=json.loads(read(ev/'plan.json'))
name,=plan['cases']
folder=P('cases')/name
tests=[]
def add(step=124,grid=1,mode='native',value=0):
    tests.append(dict(step=step,grid=grid,mode=mode,value=value))
for q in (1,2,4):
    for i in (124,135,55,2,9):add(i,q)
for z in [-1,-.3,-.1,-.01,.001,.01,.03,.05,.08,.09,.1,.11,.12,.14,.16,.2,.25,.3,.4,.5,.7,1,1.5,2,3,5,10]:
    add(mode='start',value=z)
for x in [.1,.2,.3,.4,.5,.6,.7,.75,.8,.825,.84,.845,.849,.851,.855,.86,.875,.9,.95,1]:
    add(mode='damp',value=x)
for x in [1,2,3,4,5,6,7,8,9,11,12,15]:add(mode='memory',value=x)
for x in [1,2,3,4,5,6,8,10,12,15,20,25,30,35,40,45,50,55,60]:
    add(mode='clear',value=x)
for x in [-.1,-.01,-.001,-.0001,.0001,.001,.01,.1]:add(mode='leaf',value=x)
for q in [2,4]:
    for x in [.3,.5,.6,.7,.75,.8,.84,.86,.9,1]:add(124,q,'damp',x)
for x in [.3,.5,.6,.7,.75,.8,.84,.86,.9,1]:add(135,4,'damp',x)
for x in [-3,-1,-.5,-.2,-.1,-.05,-.01,0,.01,.02,.03,.04,.05,.06,.07,.08,.09,.095,.098,.099,.1,.101,.102,.105,.11,.115,.12,.125,.13,.14,.15,.16,.17,.18,.19,.2,.21,.22,.23,.24,.25,.26,.28,.3,.35,.4,.45,.5,.6,.7,.8,.9,1,1.2,1.5,2,3,4,5,7,10,15,20,30]:
    add(mode='fixed',value=x)
for q in [1,2,4]:add(124,q,'warm')
modes=['native','start','damp','memory','clear','leaf','fixed','warm']
arms=['clean','base','sym','exp4','symHeat','expHeat']
plan.update(arms=arms,tests=tests,modes=modes)
put(ev/'plan.json',json.dumps(plan,indent=1))
for arm in arms:
    path=folder/arm
    mix=arm.endswith('Heat')
    if mix:
        outer,inner=('exp4','sym') if arm=='symHeat' else ('sym','exp4')
        shutil.copytree(folder/outer,path)
        # Restore the original generator output before instrumenting the hybrid.
        for rel in ['SCOPE.m','src/fluxes/ebal.m']:
            shutil.copyfile(folder/(outer+P(rel).name+'.txt'),path/rel)
        for mod in ['RTMt_sb.m','RTMt_planck.m']:
            shutil.copyfile(folder/inner/'src/RTMs'/mod,path/'src/RTMs'/mod)
        alt=read(folder/inner/'src/RTMs/RTMo.m')
        put(path/'src/RTMs/RTMoAlt.m',alt.replace('RTMo(','RTMoAlt(',1))
    elif arm in ['sym','exp4']:
        for rel in ['SCOPE.m','src/fluxes/ebal.m']:
            tmp=folder/(arm+P(rel).name+'.txt')
            shutil.copyfile(path/rel,tmp)
    p=path/'input/input_data_latin_hypercube.csv'
    src=folder/'project/input/input_data_latin_hypercube.csv'
    with src.open(newline='') as f:rows=list(csv.reader(f))
    with p.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        for r in rows:
            if not any(r[2:]):w.writerow(r[:2]+['']*(len(tests)-1))
            else:w.writerow([r[0]]+[r[t['step']] for t in tests])
    p=path/'SCOPE.m'
    t=read(p)
    matrix=';'.join('%s %s %.17g'%(v['grid'],modes.index(v['mode']),v['value']) for v in tests)
    anchor='    nl              = canopy.nlayers;'
    t=sub(t,anchor,'    matrixD=['+matrix+'];\n    canopy.nlayers=matrixD(k,1)*canopy.nlayers;\n    meteo.testD=matrixD(k,:);\n'+anchor)
    if mix:
        marker='        %% energy balance'
        t=sub(t,marker,"""        thermalD=RTMoAlt(spectral,atmo,soil,leafopt,canopy,angles,constants,meteo,options);
        for keyD={'Xdd','Xsd','R_dd','R_sd','rho_dd','tau_dd'}
            rad.(keyD{1})(:,spectral.IwlT)=thermalD.(keyD{1})(:,spectral.IwlT);
        end
        if isfield(thermalD,'iso4')
            rad.iso4=thermalD.iso4;rad.heat4=thermalD.heat4;
        end
"""+marker)
    put(p,t)
    p=path/'src/fluxes/ebal.m'
    t=read(p)
    marker='while CONT                          % while energy balance does not close'
    t=sub(t,marker,"""modeD=meteo.testD(2); paramD=meteo.testD(3);
assert(options.MoninObukhov && SoilHeatMethod==2);
traceD=zeros(101,32);dampD=.85;memD=10;
if modeD==1 || modeD==6
    if paramD~=0,meteo.L=zEff/paramD;end
elseif modeD==2
    dampD=paramD;
elseif modeD==3
    memD=paramD;
elseif modeD==5
    Tch=Tch+paramD;Tcu=Tcu+paramD;
elseif modeD==7
    warmD=fullfile('..','sym',sprintf('start%d.mat',meteo.testD(1)));
    if isfile(warmD)
        tmpD=load(warmD);
        Tch=tmpD.Tch;Tcu=tmpD.Tcu;Ts=tmpD.Ts;meteo.L=tmpD.aeroLin;
    end
end
"""+marker)
    marker='    if ~CONT\n'
    t=sub(t,marker,"""    assert(joint);
    zD=zEff/aeroLin; targetD=zEff/meteo.L;
    maxD=max([maxEBerch,maxEBercu,maxEBers]);
    traceD(counter,1:25)=[k counter nl zD targetD targetD-zD meteo.ustar rac ras Htot Hv Ewater ...
        maxD budget maxEBerch maxEBercu maxEBers min(Tch(:)) max(Tch(:)) min(Tcu(:)) max(Tcu(:)) Ts(:)' ...
        max(bcu.gs(:)) min(bcu.Ci(:))];
    if modeD==6
        CONT=max(maxD,abs(budget))>1e-7 && counter<maxit+1;
        if CONT,meteo.L=aeroLin;end
    end
"""+marker)
    t=sub(t,'    base=stateIn+0.85*delta;',"""    if modeD==4 && counter==paramD,histG=[];histX=[];lastMerit=Inf;end
    traceD(counter,26:29)=[norm(delta) lastMerit size(histG,2) resumed];
    base=stateIn+dampD*delta;""")
    t=sub(t,'    if norm(delta)>2*lastMerit','    if norm(delta)>2*lastMerit\n        traceD(counter,30)=1;')
    t=sub(t,'    if size(histG,2)>10,','    traceD(counter,31)=bestRank;\n    if size(histG,2)>memD,')
    t=sub(t,'    if norm(trial-stateIn)>max(1,8*norm(delta))','    if norm(trial-stateIn)>max(1,8*norm(delta))\n        traceD(counter,30)=2;')
    t=sub(t,'        resumed=true;trial=initialState;', '        traceD(counter,30)=3;\n        resumed=true;trial=initialState;')
    t=sub(t,'        trial=best;histG=delta;histX=base;', '        traceD(counter,30)=4;\n        trial=best;histG=delta;histX=base;')
    t=sub(t,'    Tch=reshape(trial', '    traceD(counter,32)=sinh(trial(end)/wz);\n    Tch=reshape(trial')
    marker='%% 2.2 emmissivity calculation'
    t=sub(t,marker,"""if (k==1 || k==6 || k==11)
    save(sprintf('start%d.mat',meteo.testD(1)),'Tch','Tcu','Ts','aeroLin');
end
fidD=fopen('trace.bin','a','ieee-le');fwrite(fidD,traceD(1:counter,:)','double');fclose(fidD);
"""+marker)
    put(p,t)
    inv={f.relative_to(path).as_posix():hashlib.sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest() for f in sorted(path.rglob('*')) if f.is_file()}
    put(ev/name/(arm+'.sha.json'),json.dumps(inv,sort_keys=True))
