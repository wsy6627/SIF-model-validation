"""Second-stage controlled ablations. Same joint physical evaluations and stops."""
from joint_models import *
group,part=sys.argv[1].split('-')
stress=json.loads(rd('scripts/joint_cases.json'))[group]
variants={'cold':'root','jac':'root','robust':'root','early':'mixed','safe':'mixed','fine':'strict','other':'shift'}
if part=='hard':
    cfg=stress
    arms=list(variants)
elif part=='grid':
    cfg=[[i,2,n] for n in [1,2,4] for i in sorted(set(range(5,161,10))|{2,9,124})]
    arms=['robust','early','safe','fine','other']
else:
    cfg=[[i,u,1] for u in [.2,.5,1,2,5] for i in range(int(part)+1,161,4)]
    arms=['robust','early','safe','fine','other']
    i=(int(part)+2*(group=='spectrum'))%5
    arms=arms[i:]+arms[:i]
folder=generate(group)
src=folder/'exp4'
inputs(src,cfg)
for a in arms:
    dst=folder/a
    shutil.copytree(src,dst)
    solver(dst,variants[a])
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
    inv(dst)
plan(folder,cfg,arms,sys.argv[1])
