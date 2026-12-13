"""Last controlled comparison. Keep the same 101 evaluations, try different handoffs."""
from joint_models import *
group,part=sys.argv[1].split('-')
stress=json.loads(rd('scripts/joint_cases.json'))[group]
if part=='hard':
    cfg=stress
else:
    cfg=[[i,u,1] for u in [.2,.5,1,2,5,.25,.75,3.5] for i in range(int(part)+1,161,4)]
    points=sorted(set(range(5,161,10))|{2,9,124})
    cfg+=[[i,2,n] for i in points[int(part)::4] for n in [2,4]]
arms=['keep','stage','gate','probe']
if part!='hard':
    j=int(part)
    arms=arms[j:]+arms[:j]
folder=generate(group)
src=folder/'exp4'
inputs(src,cfg)
for a in arms:
    dst=folder/a
    shutil.copytree(src,dst)
    if a=='keep':
        solver(dst,'keep');inv(dst);continue
    solver(dst,'strict' if a=='probe' else 'mixed')
    revised=True
    ep=dst/'src/fluxes/ebal.m'
    e=rd(ep)
    if a!='probe':
        e=sub(e,'keepJ=0;','keepJ=1;')
        e=sub(e,'switchJ=24;','switchJ=29;')
        if a=='gate':
            e=sub(e,'    if counter>switchJ',"""    if counter==30 && min(recJ(23:30,31))<=10
        switchJ=101;
    end
    if counter>switchJ""")
    if a=='probe':
        e=sub(e,'initJ=[Tch(:);','meteo.L=-zEff;\ninitJ=[Tch(:);')
    e=sub(e,'    if counter>switchJ',"""    if counter>switchJ
        outerJ.Tref=initJ;
        outerJ.cond=[rhoa*cp/rac*ones(2*nl,1);rhoa*cp/ras*ones(2,1)];
""")
    if a in ['gate','probe']:
        if a=='gate':e=sub(e,'meteo.L=-Inf;recJ(counter,28)=20;continue','meteo.L=-zEff;recJ(counter,28:29)=[20 -1];continue')
    wr(ep,e)
    fp=ep.parent/'joint_outer.m'
    t=rd(fp)
    t=sub(t,'-diag(s.dt);','-diag(max(s.cond,s.dt));')
    t=sub(t,'    s.it=0;s.phase=0;s.oldq=s.q;',"""    if s.move<-.25 && q<0
        next=s.Tref;
    end
    s.it=0;s.phase=0;s.oldq=s.q;""")
    t=sub(t,'tol=max(5e-10,min(s.inner,2e-5/max(1,gamma)));','')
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
    if a in ['gate','probe']:
        t=sub(t,'    s.move=q-s.q;',"""    if isempty(s.b) && s.q<0 && q>0
        q=0;
    end
    if isempty(s.a) && s.q<0 && q>0
        q=0;
    end
    if isempty(s.a) && abs(s.q)<1e-10 && q>0
        q=min(q,1);
    end
    s.move=q-s.q;""")
    wr(fp,t)
    inv(dst)
plan(folder,cfg,arms,sys.argv[1])
