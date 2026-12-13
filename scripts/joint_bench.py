from joint_models import *
group=sys.argv[1].split('-')[0]
# Warmup then a balanced set of public inputs and winds. Same cases each round.
cfg=[[i,2,1] for i in range(1,9)]
cfg+=[[i,w,1] for i in [8,48,88,128] for w in [.2,.5,1,2,5]]
arms=['exp4','adapt','keep','both','root','mixed']
build(group,cfg,arms,sys.argv[1])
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
