"""CC BY 4.0: Olli Peltola, Narasinha Shurpali, Janne Rinne & Petra Manninen,
Anttila grassland EC/biomet v1, https://doi.org/10.5281/zenodo.22194242 .
Reformat public drivers for a short simulation. No local field files are uploaded.
Time convention: reported half hour plus 15 minutes, UTC assumption. Negative SW
is flagged as absent in the history sensitivity. Confirm each source with its published MD5."""
from pathlib import Path as P
import csv,io,datetime as dt,urllib.request as web,hashlib,json,time,shutil,sys
digests={2022:('6588a0df6db82ef0dabb0b3bac45a60e','84205a462c1efe2e51cbfdbd74769ae0'),2024:('47c9c4645b4dc72f02d3047dd6181fa7','37efbb8b790526642309592bac71f3cc')}
def source(name,d):
 p=P('open')/name;p.parent.mkdir(exist_ok=True)
 if not p.exists():
  for u in [f'https://zenodo.org/records/22194242/files/{name}?download=1',f'https://zenodo.org/api/records/22194242/files/{name}/content']*2:
   try:
    b=web.urlopen(u,timeout=55).read()
    if hashlib.md5(b).hexdigest()==d:p.write_bytes(b);break
   except Exception as ex:print(name,str(ex)[:80])
   time.sleep(3)
 assert hashlib.md5(p.read_bytes()).hexdigest()==d
 with p.open(encoding='utf-8-sig') as f:
  return {r['Datetime']:r for r in csv.DictReader(f)}
def forcing(y):
 a=source('biomet_final_30min_FI-Ant_'+str(y)+'.csv',digests[y][0]);b=source('EC_flux_L2_final_FI-Ant_'+str(y)+'.csv',digests[y][1])
 vals={};omitted=[]
 for i in (range(1,54) if y==2024 else range(385,392)):
  t=dt.datetime(y,6,1)+dt.timedelta(minutes=30*(i-1));stamp=t.strftime('%Y-%m-%d %H:%M')
  m=a[stamp];ec=b[stamp]
  sw,lw,ta,pa,rh,smc=[float(m[k+'_1_1_1']) for k in ['SWIN','LWIN','TA','PA','RH','SWC']]
  u=float(ec['wind_speed'])
  if sw<0 or -9999 in [lw,ta,pa,rh,u]:omitted.append(i);continue
  t+=dt.timedelta(minutes=15)
  vals[i]=dict(t=t.timetuple().tm_yday+(t.hour+t.minute/60)/24,year=y,Rin=sw,Rli=lw,Ta=ta,u=u,p=pa*10,ea=6.107*10**(7.5*ta/(237.3+ta))*rh/100)
  if y==2024:vals[i]['SMC']=smc
 return vals,omitted
def setup(p,y,method):
 vals,omit=forcing(y)
 f=p/'input/filenames.csv'
 lines=[]
 for line in f.read_text().splitlines():
  k,_,v=line.partition(',')
  if k=='Dataset_dir':v='FI'
  if k=='meteo_ec_csv':v='site.csv'
  if k in next(iter(vals.values())):v=k
  if k in 'RH tts tto psi Cab Cca Cdm Cw Cs Cant N LAI LIDFa LIDFb Vcmax25 BallBerrySlope'.split():v=''
  lines.append(k+','+v)
 f.write_text('\n'.join(lines+['year,year'])+'\n')
 site=p/'input/dataset FI';site.mkdir()
 with (site/'site.csv').open('w',newline='') as g:
  w=csv.DictWriter(g,fieldnames=list(next(iter(vals.values()))),lineterminator='\n');w.writeheader();w.writerows(vals.values())
 f=p/'input/input_data_latin_hypercube.csv'
 params=dict(startDOY=20200101,endDOY=20291231,LAT=63.16347504,LON=27.23504448,timezn=0,z=2.2,hc=.35,LAI=3,Cab=40,Cca=8,N=1.5,Cdm=.008,Cw=.015,Cs=0,Cant=0,leafwidth=.02,Vcmax25=60,BallBerrySlope=9,SMC=.25,LIDFa=-.35,LIDFb=-.15)
 rows=[]
 for line in f.read_text().splitlines():
  k=line.split(',')[0]
  rows.append(k+','+str(params.pop(k)) if k in params else line)
 assert not params
 f.write_text('\n'.join(rows)+'\n')
 f=p/'input/setoptions.csv'
 f.write_text(f.read_text().replace('2,soil_heat_method',str(method)+',soil_heat_method'))
 return list(vals),omit
def customize(p,focus,history):
 f=p/'SCOPE.m';s=f.read_text(encoding='utf8')
 a='        %% energy balance'
 assert s.count(a)==1
 s=s.replace(a,a+"""
        if k==FOCUS
            save('initial.mat','constants','options','rad','gap','meteo','soil','canopy','leafbio','k','xyt','integr');
        end""".replace('FOCUS',str(focus)))
 f.write_text(s,encoding='utf8')
 f=p/'src/fluxes/ebal.m';s=f.read_text(encoding='utf8')
 if history:
  a=s.index('    if k > 1',s.index('if SoilHeatMethod < 2'))
  b=s.index('\n    x ',a)
  s=s[:a]+"""    durations_in=load('elapsed.txt');
    Deltat=durations_in(k);"""+s[b:]
 helper=P('scripts/test_step.txt').read_text()
 a=s.index('    delta=stateOut-stateIn;')
 b=s.index('    Tch=reshape(trial',a)
 body=s[a:b]
 body=body.replace('    delta=stateOut-stateIn;','    if counter==1\n        weakCount=0; resumed=false;\n        initialState=stateIn; initialState(end)=0;\n    end\n    sensitivity=constants.kappa*constants.g*zEff/(rhoa*cp*(meteo.Ta+273.15)*meteo.ustar^3);\n    if sensitivity>hypot(1,zEff/aeroLin),weakCount=weakCount+1;end\n    delta=stateOut-stateIn;\n    if selected && resumed\n        if counter==floor(maxit/2)+1\n            holding=true;\n            zWeight=.25;\n        end\n        if holding && (max([maxEBercu,maxEBerch,maxEBers,abs(budget)])<=1 || counter>floor(maxit/2)+10)\n            holding=false;histG=[];histX=[];lastMerit=Inf;\n            zWeight=1/max(4,1+sensitivity/hypot(1,zEff/meteo.L));\n        end\n        if holding\n            delta(end)=0;\n        elseif zWeight>=.25\n            delta(end)=.25*wz*asinh((zEff/meteo.L-zEff/aeroLin)/hypot(1,zEff/aeroLin));\n        else\n            delta(end)=zWeight*delta(end);\n        end\n    end')
 s=s[:a]+helper.replace('ORIGINAL_STEP',body).replace('FOCUS',str(focus))+s[b:]
 s=s.replace('meteo.L     = -Inf;',"""variant=getenv('SCOPE_TEST');
meteo.L     = -Inf;
if endsWith(lower(variant),'plus'),meteo.L=(meteo.z-canopy.d);end
if endsWith(lower(variant),'minus'),meteo.L=-(meteo.z-canopy.d);end""")
 s=s.replace('meteo.L     = Monin_Obukhov(constants,meteo,Hv);',"""if strcmp(variant,'dry'),Hv=Htot;end
        meteo.L     = Monin_Obukhov(constants,meteo,Hv);
        if strcmp(variant,'neutral'),meteo.L=-Inf;end""")
 s=s.replace("aeroFid = fopen('aero.bin'","aeroFid = fopen([variant 'aero.bin']")
 s=s.replace("    if ~CONT\n","""    if contains(variant,'tight')
        CONT=(max([maxEBercu,maxEBerch,maxEBers,abs(budget)])>1e-4 || abs(zEff/meteo.L-zEff/aeroLin)>1e-7) && counter<maxit+1;
    end
    diag=fopen([variant 'summary.bin'],'a','ieee-le');
    fwrite(diag,[k,counter,max([maxEBercu,maxEBerch,maxEBers]),budget,zEff/aeroLin,zEff/meteo.L,meteo.ustar,Htot,Fs*G,Ts(:)',GAM,Hv,double(CONT)],'double');fclose(diag);
    if ~CONT
""")
 assert 'diag=fopen' in s and 'variant=getenv' in s
 s=s.replace('    m=0;','    best=base; bestRank=0;\n    guardLimit=max(abs(stateIn(end)),abs(stateIn(end)+delta(end)))+log(8)*wz;\n    guardRadius=max(1,8*norm(delta));\n    m=0;').replace("        trial=trial-(Qmix(:,m)'*delta)*Pmix(:,m);","        trial=trial-(Qmix(:,m)'*delta)*Pmix(:,m);\n        if abs(trial(end))<=guardLimit && norm(trial-stateIn)<=guardRadius\n            best=trial;bestRank=size(histG,2)-ix+1;\n        end")
 assert 'best=trial' in s and 'best=base' in s
 f.write_text(s,encoding='utf8')
def main(group):
 p=P('cases')/('batch' if group=='X22' else 'timeseries')/'project'
 year=2022 if group=='Y22' else 2024
 ids,omit=(list(range(1,101)),[]) if group=='X22' else setup(p,year,2 if year==2022 else int(group[-1]))
 if group in ('M0','M1'):
  # Same difference of Julian day numbers as the serial time clock of the test.
  t0=dt.date(2024,6,1).toordinal()+1721425
  tm=[t0+(i-.5)/48 for i in ids]
  (p/'elapsed.txt').write_text('\n'.join(map(str,[1800+(tm[0]-(t0+.5/48))*86400]+[(s-r)*86400 for r,s in zip(tm,tm[1:])])))
 focus=ids.index({'X22':22,'Y22':388,'M0':53,'M1':53}[group])+1
 customize(p,focus,group in ('M0','M1'))
 if group=='X22':
  (p/'isbatch').touch()
 else:
  f=p/'input/dataset FI/site.csv'
  lines=list(csv.DictReader(f.open()))
  for arm in ['same','lwUp','lwDown','swUp','swDown','early','late']+(['speed5','dense'] if year==2024 else []):
   data=[r.copy() for r in lines]
   row=data[focus-1]
   if arm=='speed5':
    v=data[ids.index(5)]
    v['u']=str(.9*float(v['u']))
   if arm.startswith('lw'):row['Rli']=str(float(row['Rli'])+(5 if arm=='lwUp' else -5))
   if arm.startswith('sw'):row['Rin']=str(float(row['Rin'])*(1.05 if arm=='swUp' else .95))
   if arm in ('early','late'):
    for ix,r in zip(ids,data):r['t']=str(dt.date(year,6,1).timetuple().tm_yday+(ix-(1 if arm=='early' else 0))/48)
   with (p/(arm+'.csv')).open('w',newline='') as stream:
    w=csv.DictWriter(stream,fieldnames=list(lines[0]),lineterminator='\n');w.writeheader();w.writerows(data)
   assert len((p/(arm+'.csv')).read_text().splitlines())==len(ids)+1
   if year==2024:
    # Preserve the missing map and change only the long interval preceding step 50 in the clock experiment.
    off=0 if arm=='early' else 1 if arm=='late' else .5
    tm=[t0+(i-1+off)/48 for i in ids]
    spans=[1800+(tm[0]-(t0+off/48))*86400]+[(s-r)*86400 for r,s in zip(tm,tm[1:])]
    if arm=='dense':spans[ids.index(50)]=1800.
    (p/(arm+'.txt')).write_text('\n'.join(map(str,spans)))
 
 out=P('analysis');out.mkdir()
 board={q.relative_to(p).as_posix():hashlib.sha256(q.read_bytes().replace(b'\r\n',b'\n') if q.suffix not in ['.mat','.png'] else q.read_bytes()).hexdigest() for q in p.rglob('*') if q.is_file()}
 (out/'meta.json').write_text(json.dumps(dict(ids=ids,omitted=omit,group=group,focus=focus,inventory=board),sort_keys=True))
 (out/'entry.txt').write_text(p.as_posix())
 (out/'attribution.txt').write_text(__doc__)
if __name__=='__main__':main(sys.argv[1])
