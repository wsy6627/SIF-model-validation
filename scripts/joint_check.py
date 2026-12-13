"""Balanced timing for the refined arms plus unused wind combinations."""
from joint_models import *
group,tag=sys.argv[1].split('-')
arms=['exp4','keep','mixed','robust','early','safe']
cfg=[[i,w,1] for i in range(1,161) for w in [.25,.75,3.5]]
if tag=='time':
    cfg=[[i,2,1] for i in range(1,9)]+[[i,w,1] for i in [8,48,88,128] for w in [.2,.5,1,2,5]]
else:
    cfg=cfg[int(tag)::2]
    arms+=['fine','aaRef']
def revise(a,dst):
    revised=a not in ['cold','jac']
    ep=dst/'src/fluxes/ebal.m'
    e=rd(ep)
    if a in ['early','safe']:
        e=sub(e,'switchJ=24;','switchJ=17;')
        if a=='safe':e=sub(e,'keepJ=0;','keepJ=1;')
    e=sub(e,'    if counter>switchJ',"""    if counter>switchJ
        outerJ.Tref=initJ;
        outerJ.cond=[rhoa*cp/rac*ones(2*nl,1);rhoa*cp/ras*ones(2,1)];
""")
    wr(ep,e)
    fp=ep.parent/'joint_outer.m'
    t=rd(fp)
    if a!='cold':
        # Majorize only the numerical Jacobian. All physical fluxes are retained.
        t=sub(t,'-diag(s.dt);','-diag(max(s.cond,s.dt));')
    if a!='jac':
        t=sub(t,'    s.it=0;s.phase=0;s.oldq=s.q;',"""    if s.move<-.25 && q<0
        next=s.Tref;
    end
    s.it=0;s.phase=0;s.oldq=s.q;""")
    if revised:
        t=sub(t,'tol=max(5e-10,min(s.inner,2e-5/max(1,gamma)));',"""% Inexact intermediate solves. Only update the bracket when the sign
% scale dominates thermal error, or the thermal tolerance is already strict.
""")
        t=sub(t,'if s.merit<=tol',"""tol=max(6e-8,min(2e-4,.01*abs(s.v)));
if s.merit<=tol""")
        t=sub(t,'            if dq*way<=0,step=.5;end',"""            if dq*way<=0,step=.5;end
            if abs(s.v*gamma)>6
                step=min(5,asinh(abs(s.v*gamma)^.58));
            end""")
        t=sub(t,'            step=min(3,max(1.6*abs(s.move),1.15*abs(dq)));',"""            if abs(dq)<.8 && dq*way>0
                step=max(.001,1.15*abs(dq));
            else
                step=min(3,max(1.25*abs(s.move),1.15*abs(dq)));
            end""")
        t=sub(t,'        if merit>1.4*s.merit','        if merit>1.15*s.merit && norm(T-s.T,inf)>1e-6')
        t=sub(t,'    if s.it==0 || mod(s.it,6)==0','    if s.it==0 || mod(s.it,5)==0')
    wr(fp,t)
folder=generate(group)
src=folder/'exp4'
inputs(src,cfg)
for name in arms:
    if name!='exp4':shutil.copytree(src,folder/name)
for name in arms:
    path=folder/name
    variant={'robust':'root','early':'mixed','safe':'mixed','fine':'strict'}.get(name,name)
    solver(path,variant)
    if variant!=name:revise(name,path)
    if name=='aaRef':
        p=path/'src/fluxes/ebal.m'
        wr(p,sub(rd(p),'strictJ=0;switchJ=101;','strictJ=1;switchJ=101;'))
    inv(path)
plan(folder,cfg,arms,sys.argv[1])
if tag=='time':
    for a in arms:
        folder=P('cases')/('lhs-'+group)/a
        p=folder/'src/RTMs/RTMo.m'
        wr(p,sub(rd(p),rd('scripts/rad_observe.txt'),''))
        p=folder/'src/fluxes/ebal.m'
        t=rd(p)
        t=t[:t.index('mc = [EBerch')]+t[t.index('iter.counter    = counter;'):]
        t=sub(t,"jf=fopen('trace.bin','a','ieee-le');fwrite(jf,recJ(1:counter,:)','double');fclose(jf);","")
        t=t[:t.index('    recJ(counter,1:23)')]+t[t.index('    if strictJ\n'):]
        t=t.replace('    recJ(counter,24:27)=[norm(delta) lastMerit size(histG,2) resumed];','')
        wr(p,t)
        p=folder/'SCOPE.m'
        t=rd(p)
        t=sub(t,'for k = 1:telmax','clock4=zeros(telmax,6);\nfor k = 1:telmax')
        t=sub(t,'[rad,gap,profiles]       = RTMo','optJ=tic;\n        [rad,gap,profiles]       = RTMo')
        t=sub(t,'timerJ=tic;','opJ=toc(optJ);timerJ=tic;')
        t=sub(t,'timeJ=toc(timerJ);','timeJ=toc(timerJ);pj=tic;')
        t=t[:t.index('    measJ=[')]+'    clock4(k,1:5)=[opJ,timeJ,toc(pj),toc(coreJ),iter.counter];\n'+t[t.index('    %% write output'):]
        t=sub(t,'    %% update input','    clock4(k,6)=toc(coreJ);\n    %% update input')
        wr(p,t)
        inv(folder)
    obj=json.loads(rd('evidence/plan.json'))
    obj.update(selected=[i[0] for i in cfg],warmup=8)
    dump('evidence/plan.json',obj)
    t=rd('scripts/exp_time.m')
    t=sub(t,'function exp_time','function joint_time')
    t=sub(t,'order=[1 2 3;2 3 1;3 1 2;3 2 1;1 3 2;2 1 3];',"order=mod((0:5)'+[0 1 5 2 4 3],6)+1;")
    t=sub(t,'for slot=1:3','for slot=1:6')
    wr('scripts/joint_time.m',t)
