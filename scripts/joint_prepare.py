"""Isolated exp4 copies. Only use public validation inputs by index and wind."""
from pathlib import Path as P
import json,csv,sys,hashlib,subprocess,shutil
def sub(t,a,b):
    assert t.count(a)==1,(a,t.count(a))
    return t.replace(a,b)
def wr(p,t):P(p).write_bytes(t.encode())
def rd(p):return P(p).read_text('utf8')
def dump(p,obj):wr(p,json.dumps(obj,indent=1)+'\n')
def generate(group):
    subprocess.run([sys.executable,'-B','scripts/exp_prepare.py',group,'coupled','main'],check=True)
    return P('cases')/('lhs-'+group)
def inputs(path,cfg):
    f=path/'input/input_data_latin_hypercube.csv'
    with f.open(newline='') as h:data=list(csv.reader(h))
    with f.open('w',newline='') as h:
        w=csv.writer(h,lineterminator='\n')
        for row in data:
            if row[0]=='u':w.writerow(['u']+[t[1] for t in cfg])
            elif not any(row[2:]):w.writerow(row[:2]+['']*(len(cfg)-1))
            else:w.writerow([row[0]]+[row[t[0]] for t in cfg])
    p=path/'SCOPE.m'
    flag='    nl              = canopy.nlayers;'
    mat=';'.join(' '.join(str(v) for v in row[2:]) for row in cfg)
    wr(p,sub(rd(p),flag,'    caseJ=['+mat+'];meteo.cfgJ=caseJ(k,:);\n    canopy.nlayers=canopy.nlayers*meteo.cfgJ(1);\n'+flag))
def inv(path):
    vals={f.relative_to(path).as_posix():hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(path.rglob('*')) if f.is_file()}
    dump(P('evidence')/path.parent.name/(path.name+'.raw.json'),vals)
def plan(folder,cfg,arms,tag):
    f=P('evidence/plan.json')
    obj=json.loads(rd(f))
    obj.update(arms=arms,tests=cfg,tag=tag)
    dump(f,obj)
    dest=P('evidence')/folder.name
    shutil.copyfile(folder/arms[0]/'input/input_data_latin_hypercube.csv',dest/'input.csv')
def scan(group,part):
    folder=generate(group)
    stress=json.loads(rd('scripts/joint_cases.json'))[group][part::2]
    cfg=[[*h,mode,z] for h in stress for mode,z in [(0,0),(1,0)]+[(2,z) for z in [-100,-10,-1,-.1,-.01,0,.01,.1,1,10,100,1000,1e4,1e5]]]
    path=folder/'exp4'
    inputs(path,cfg)
    p=path/'src/fluxes/ebal.m'
    t=rd(p)
    marker='while CONT                          % while energy balance does not close'
    t=sub(t,marker,"""modeJ=meteo.cfgJ(2);zFixJ=meteo.cfgJ(3);aJ=.85;
if modeJ>0,aJ=.5;end
if modeJ==2 && zFixJ~=0,meteo.L=zEff/zFixJ;end
recJ=zeros(101,29);
"""+marker)
    t=sub(t,'    if ~CONT\n',"""    assert(joint && options.MoninObukhov && SoilHeatMethod==2)
    zJ=zEff/aeroLin; tarJ=zEff/meteo.L;
    recJ(counter,1:23)=[k counter nl zJ tarJ tarJ-zJ meteo.ustar rac ras Htot Hv Ewater ...
        maxEBerch maxEBercu maxEBers budget min(Tch(:)) max(Tch(:)) min(Tcu(:)) max(Tcu(:)) Ts(:)' max(bcu.gs(:))];
    if modeJ==2
        CONT=max([maxEBerch,maxEBercu,maxEBers,abs(budget)])>1e-7 && counter<maxit+1;
        if CONT,meteo.L=aeroLin;end
    end
    if ~CONT
""")
    t=sub(t,'    base=stateIn+0.85*delta;',"""    recJ(counter,24:27)=[norm(delta) lastMerit size(histG,2) resumed];
    base=stateIn+aJ*delta;""")
    t=sub(t,'        trial=fallback;', '        recJ(counter,28)=1;trial=fallback;')
    t=sub(t,'        if size(histG,2)==2','        recJ(counter,28)=2;\n        if size(histG,2)==2')
    t=sub(t,'    if counter==floor(maxit/2) && 2*weakCount>counter','    if modeJ~=2 && counter==floor(maxit/2) && 2*weakCount>counter\n        recJ(counter,28)=3;')
    t=sub(t,'        trial=best;histG=delta;', '        recJ(counter,28)=4;trial=best;histG=delta;')
    t=sub(t,'    Tch=reshape(trial', "    recJ(counter,29)=sinh(trial(end)/wz);\n    Tch=reshape(trial")
    t=sub(t,'%% 2.2 emmissivity calculation',"""jf=fopen('trace.bin','a','ieee-le');fwrite(jf,recJ(1:counter,:)','double');fclose(jf);
%% 2.2 emmissivity calculation""")
    wr(p,t)
    inv(path)
    plan(folder,cfg,['exp4'],'scan')
if __name__=='__main__':
    group,part=sys.argv[1].split('-')
    scan(group,int(part))
