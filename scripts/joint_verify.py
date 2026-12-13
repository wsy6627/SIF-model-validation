"""Independent solvers and changed starts. Separate from throughput jobs."""
from joint_models import *
group,part=sys.argv[1].split('-')
if part=='time':
    subprocess.run([sys.executable,'-B','scripts/joint_bench.py',sys.argv[1]],check=True)
elif part=='hard':
    stress=json.loads(rd('scripts/joint_cases.json'))[group]
    cfg=stress+[[i,2,1] for i in [1,3,42,55,97,159]]
    build(group,cfg,['raw','exp4','adapt','keep','both','root','mixed','strict','shift'],sys.argv[1])
else:
    j=int(part)
    cfg=[[i,u,1] for u in [.2,.5,1,2,5] for i in range(j+1,161,2)]
    arms=['aaRef','shift']
    build(group,cfg,arms,sys.argv[1])
    path=P('cases')/('lhs-'+group)/'aaRef'
    p=path/'src/fluxes/ebal.m'
    wr(p,sub(rd(p),'strictJ=0;switchJ=101;','strictJ=1;switchJ=101;'))
    inv(path)
