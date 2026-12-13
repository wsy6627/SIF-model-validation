from joint_models import *
group,part=sys.argv[1].split('-')
if part=='grid':
    points=sorted(set(range(5,161,10))|{2,9,124})
    cfg=[[i,2,n] for n in [1,2,4] for i in points]
    build(group,cfg,['raw','exp4','adapt','keep','both','root','mixed','strict','shift'],sys.argv[1])
else:
    main(sys.argv[1])
