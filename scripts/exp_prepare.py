"""Use the existing R recipes for the current, centered and exponential full model."""
from pathlib import Path as P
import sys,csv,shutil,difflib,json,subprocess,hashlib
group,solver,phase=sys.argv[1:]
assert phase in ('main','grid','wind','bench')
assert solver in ('default','coupled')
def read(p): return P(p).read_text('utf8')
def write(p,t): P(p).write_bytes(t.encode('utf8'))
def replace(t,old,new):
    assert t.count(old)==1,(old,t.count(old))
    return t.replace(old,new)
def digest(p):
    b=p.read_bytes()
    return hashlib.sha256(b if p.suffix in ['.mat','.png'] else b.replace(b'\r\n',b'\n')).hexdigest()
src=read('scripts/rad_prepare.py')
src=replace(src,"plan.update(arms=arms,solver=solver)","arms=['clean','base','sym']\nplan.update(arms=arms,solver=solver)")
write('generate_exp.py',src)
subprocess.run([sys.executable,'-B','generate_exp.py',group,solver],check=True)
ev=P('evidence')
plan=json.loads((ev/'plan.json').read_bytes())
arms=plan['arms']+['exp4']
if phase=='grid':
    for mult in (2,4):
        arms.extend([a+str(mult) for a in ('base','sym','exp4')])
if phase=='bench': arms=['base','sym','exp4']
plan.update(phase=phase,arms=arms)
for name in plan['cases']:
    case=P('cases')/name
    target=case/'exp4'
    shutil.copytree(case/'sym',target)
    rt=target/'src/RTMs'
    p=rt/'RTMo.m'
    t=read(p)
    i=t.index('if studyCenter\n')
    j=t.index('rad.studyFactor=studyFactor;',i)
    t=t[:i]+read('scripts/exp_layer.txt')+'\n'+t[j:]
    t=replace(t,"studyMode = 'sym';","studyMode = 'exp4';")
    t=t.replace('"sym"','"exp4"')
    t=replace(t,'    E_         = .5*(Emin_(j,:) + Emin_(j+1,:)+ Eplu_(j,:)+ Eplu_(j+1,:));',
        "    E_ = L4(j,:).*(Emin_(j,:)+Eplu_(j+1,:))+W4(j,:).*(beam4(j)*Esun_');")
    write(p,t)
    for bulk in (True,False):
        p=rt/('RTMt_sb.m' if bulk else 'RTMt_planck.m')
        t=read(p)
        old='Hc(j)*iLAI/(1+0.5*iLAI*'+('epsc' if bulk else 'epsc(i)')+')'
        assert t.count(old)==2
        t=t.replace(old,'Hc(j)*iLAI*rad.iso4(j,'+('end' if bulk else 'i')+')')
        if bulk:
            t=replace(t,'%% 2. total net fluxes',"""%% 2. total net fluxes
mean4 = rad.iso4(:,end).*(Emin(1:nl)+Eplu(2:nl+1))+rad.heat4.*Hc;""")
            t=replace(t,'epsc*.5*(Emin(j)+Emin(j+1)+Eplu(j)+Eplu(j+1))','epsc*mean4(j)')
            q='epsc*.5*(Emin(1:end-1)+Emin(2:end)+Eplu(1:end-1)+Eplu(2:end))'
            assert t.count(q)==2
            t=t.replace(q,'epsc*mean4')
        write(p,t)
    for arm in arms:
        folder=case/arm
        if arm[-1] in '24' and arm!='exp4':
            shutil.copytree(case/arm[:-1],folder)
            p=folder/'SCOPE.m'
            line='    nl              = canopy.nlayers;'
            write(p,replace(read(p),line,'    canopy.nlayers = '+arm[-1]+'*canopy.nlayers;\n'+line))
        if phase!='main' and not (phase=='grid' and arm not in ['clean','base','sym','exp4']):
            p=folder/'input/input_data_latin_hypercube.csv'
            with p.open(newline='') as f:rows=list(csv.reader(f))
            assert all(len(r)==161 for r in rows)
            selected=sorted(set(range(5,161,10))|{2,9,124})
            if phase=='wind':
                winds=[.2,.5,1.,5.]
                selected=list(range(1,161))*len(winds)
                plan['winds']=winds
            if phase=='bench':
                selected=list(range(1,11))+list(range(3,161,5))
                plan['warmup']=10
            plan['selected']=selected
            with p.open('w',newline='') as f:
                w=csv.writer(f,lineterminator='\n')
                for r in rows:
                    if r[0]=='u' and phase=='wind':
                        w.writerow(['u']+[v for v in winds for _ in range(160)])
                    elif not any(r[2:]):w.writerow(r[:2]+['']*(len(selected)-1))
                    else:w.writerow([r[0]]+[r[i] for i in selected])
        if phase=='bench':
            # No optical or budget probes inside the timed calls.
            p=folder/'src/RTMs/RTMo.m'
            if arm=='base': shutil.copyfile(case/'clean/src/RTMs/RTMo.m',p)
            else:write(p,replace(read(p),read('scripts/rad_observe.txt'),''))
            shutil.copyfile(case/'clean/src/fluxes/ebal.m',folder/'src/fluxes/ebal.m')
            p=folder/'SCOPE.m'
            s=read(p)
            for before,after in [
                ('for k = 1:telmax','clock4=zeros(telmax,6);\nfor k = 1:telmax\n    t4=tic;'),
                ('[rad,gap,profiles]       = RTMo','topt4=tic;\n        [rad,gap,profiles]       = RTMo'),
                ('        %% energy balance','        clock4(k,1)=toc(topt4); teb4=tic;\n        %% energy balance'),
                ('        %% fluorescence radiative transfer model','        clock4(k,2)=toc(teb4); tpost4=tic;\n        %% fluorescence radiative transfer model'),
                ('    %% write output','    clock4(k,3:5)=[toc(tpost4),toc(t4),iter.counter];\n    %% write output'),
                ('    %% update input','    clock4(k,6)=toc(t4);\n    %% update input')]:
                s=replace(s,before,after)
            write(p,s)
        inv={p.relative_to(folder).as_posix():digest(p) for p in sorted(folder.rglob('*')) if p.is_file()}
        write(ev/name/(arm+'.sha.json'),json.dumps(inv,sort_keys=True))
        if name==next(iter(plan['cases'])) and (arm.startswith('exp4') or phase=='bench'):
            diff=''
            for key in sorted(inv):
                ref=case/'clean'/key
                if key.endswith('.m') and inv[key]!=digest(ref):
                    diff+=''.join(difflib.unified_diff(read(ref).splitlines(True),read(folder/key).splitlines(True),'clean/'+key,arm+'/'+key))
            write(ev/(arm+'.patch'),diff)
write(ev/'plan.json',json.dumps(plan,indent=1))
