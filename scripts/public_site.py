"""Rebuild the high-frequency numerical test using only distributed SCOPE example inputs."""
from pathlib import Path as P
import datetime as dt,hashlib,json,sys
name=sys.argv[1]
p=P('cases')/('history'+name[-1])/'project'
ip=p/'input'
keys='t year Rin Rli Ta u p ea'.split()
obs={v:list(map(float,(ip/'dataset dat'/(v+'_.dat')).read_text().split())) for v in keys}
assert len(obs['year'])==216 and set(obs['year'])=={2006}
obs['year']=[2006]*len(obs['t'])
rows=[x for x in zip(*(obs[v] for v in keys)) if name.startswith('series') or x[0]>=169]
(ip/'dataset T07').mkdir()
(ip/'dataset T07/forcing.csv').write_text(','.join(keys)+'\n'+''.join(','.join(map(str,row))+'\n' for row in rows))
pairs=[]
f=ip/'filenames.csv'
for line in f.read_text().splitlines():
 k,_,v=line.partition(',')
 if k=='Dataset_dir':v='T07'
 if k=='meteo_ec_csv':v='forcing.csv'
 if k in keys:v=k
 if k in 'RH tts tto psi Cab Cca Cdm Cw Cs Cant N LAI LIDFa LIDFb Vcmax25 BallBerrySlope'.split():v=''
 pairs.append(k+','+v)
f.write_text('\n'.join(pairs+['year,year'])+'\n')
f=ip/'input_data_latin_hypercube.csv'
f.write_text(f.read_text().replace('startDOY,20060618','startDOY,20060101'))
tm=[dt.date(2006,1,1).toordinal()+1721424+x[0] for x in rows]
(p/'elapsed.txt').write_text('\n'.join(map(str,[1800]+[(s-r)*86400 for r,s in zip(tm,tm[1:])])))
f=p/'src/fluxes/ebal.m'
s=f.read_text(encoding='utf8')
a=s.index('    if k > 1',s.index('if SoilHeatMethod < 2'))
b=s.index('\n    x ',a)
s=s[:a]+"    durations_in=load('elapsed.txt');\n    Deltat=durations_in(k);"+s[b:]
helper=P('scripts/test_step.txt').read_text()
a=s.index('    delta=stateOut-stateIn;')
b=s.index('    Tch=reshape(trial',a)
s=s[:a]+helper.replace('ORIGINAL_STEP',s[a+len('    delta=stateOut-stateIn;'):b])+'\n'+s[b:]
s=s.replace('meteo.L     = -Inf;',"""variant=getenv('SCOPE_TEST');
meteo.L     = -Inf;""")
a=s.index("    aeroFid = fopen('aero.bin'")
b=s.index('    fclose(aeroFid);',a)+len('    fclose(aeroFid);')
s=s[:a]+"""    diag=fopen([variant 'summary.bin'],'a','ieee-le');
    fwrite(diag,[k,counter,max([maxEBercu,maxEBerch,maxEBers]),Fs*EBers+aggregator(LAI,EBercu,EBerch,Fc,canopy,integr),zEff/aeroLin,zEff/meteo.L,meteo.ustar,Htot,Fs*G,Ts(:)',GAM,Hv,Deltat],'double');fclose(diag);"""+s[b:]
assert 'variant=getenv' in s
s=s.replace('    m=0;','    best=base; bestRank=0;\n    guardLimit=max(abs(stateIn(end)),abs(stateIn(end)+delta(end)))+log(8)*wz;\n    guardRadius=max(1,8*norm(delta));\n    m=0;').replace("        trial=trial-(Qmix(:,m)'*delta)*Pmix(:,m);","        trial=trial-(Qmix(:,m)'*delta)*Pmix(:,m);\n        if abs(trial(end))<=guardLimit && norm(trial-stateIn)<=guardRadius\n            best=trial;bestRank=size(histG,2)-ix+1;\n        end")
assert 'best=trial' in s and 'best=base' in s
f.write_text(s,encoding='utf8')
out=P('analysis');out.mkdir()
board={q.relative_to(p).as_posix():hashlib.sha256(q.read_bytes().replace(b'\r\n',b'\n') if q.suffix not in ['.mat','.png'] else q.read_bytes()).hexdigest() for q in p.rglob('*') if q.is_file()}
(out/'meta.json').write_text(json.dumps(dict(group=name,focus=len(rows),inventory=board),sort_keys=True))
(out/'entry.txt').write_text(p.as_posix())
